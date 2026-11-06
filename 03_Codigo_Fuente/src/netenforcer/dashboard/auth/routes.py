"""Rutas de acceso y usuarios, y validación de sesión y permisos de toda la API.

Sin ``AUTH_PROVIDER`` no se activa nada: la API queda como antes y ``/api/auth/*`` responde 404,
que es la señal del frontend para no pedir acceso.
"""

from __future__ import annotations

import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable

from pathlib import Path

from fastapi import APIRouter, Body, Request
from fastapi.responses import JSONResponse, Response

from netenforcer.config.settings import Settings, get_settings
from netenforcer.dashboard.auth import security
from netenforcer.dashboard.auth.providers import AuthProvider, ProviderUnavailable, get_provider
from netenforcer.dashboard.auth.store import AuthStore, StoreUnavailable

logger = logging.getLogger(__name__)

COOKIE = "ne_sesion"
COOKIE_DEVICE = "ne_dispositivo_"  # una por usuario: un PC compartido no mezcla cuentas
IDLE_MINUTES = 8 * 60  # 8 h para todos los roles (Mensaje 54, acordado el 06/11)
SESSION_HOURS = 8
MAX_FAILURES = 5
LOCK_MINUTES = 5
DEVICE_HOURS = 8
REMEMBER_ROLES = ("lector", "auditor")  # quienes cambian cosas escriben su código siempre
MIN_PASSWORD = 10
MFA_OFF_HOURS = 24
MIN_REASON = 10

PERMISSIONS = {
    "lector": ["ver"],
    "auditor": ["ver", "revisar", "exportar"],
    "operador": ["ver", "revisar", "exportar", "acciones"],
    "admin": ["ver", "revisar", "exportar", "acciones", "sot", "usuarios"],
}
USERNAME_RE = re.compile(r"^[a-z][a-z0-9._-]{2,31}$")
_ACTION_ROUTES = (
    (re.compile(r"^/api/devices/[^/]+/rollback$"), "acciones"),
    (re.compile(r"^/api/devices/[^/]+/sot/refresh$"), "sot"),
    (re.compile(r"^/api/pipeline$"), "acciones"),
    (re.compile(r"^/api/devices/[^/]+/review$"), "revisar"),
    (re.compile(r"^/api/devices/[^/]+/sot-request$"), "acciones"),
    (re.compile(r"^/api/sot-requests/[^/]+/reject$"), "sot"),
    (re.compile(r"^/api/devices/[^/]+/evidence$"), "exportar"),
    (re.compile(r"^/api/audit-events/[^/]+/evidence$"), "exportar"),
    (re.compile(r"^/api/auth/mfa-switch$"), "usuarios"),
)
_PUBLIC = {"/api/auth/login"}
_PASSWORD_CHANGE_ALLOWED = {"/api/auth/me", "/api/auth/logout", "/api/auth/password"}

router = APIRouter()


@dataclass
class Runtime:
    """Dependencias del acceso, armadas una vez desde la configuración."""

    provider: AuthProvider
    store: Any
    box: security.SecretBox
    cookie_secure: bool
    service_token: str = ""


_runtime: Runtime | None = None


def _read_service_token(path: str) -> str:
    """Token de servicio desde un archivo de root; sin archivo, la opción queda apagada."""
    if not path:
        return ""
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        logger.warning("No se pudo leer el token de servicio: queda desactivado")
        return ""


def build_runtime(settings: Settings) -> Runtime | None:
    """Arma el acceso; sin proveedor configurado devuelve None.

    Raises:
        ValueError: Si hay proveedor pero falta la base o la clave de cifrado.
    """
    if not settings.auth_provider:
        return None
    dsn = settings.auth_dsn or settings.sot_history_dsn
    if not dsn or not settings.auth_secret_key:
        raise ValueError("AUTH_PROVIDER requiere AUTH_SECRET_KEY y una base configurada")
    return Runtime(
        provider=get_provider(settings.auth_provider),
        store=AuthStore(dsn),
        box=security.SecretBox(settings.auth_secret_key),
        cookie_secure=settings.auth_cookie_secure,
        service_token=_read_service_token(settings.auth_service_token_file),
    )


def get_runtime() -> Runtime | None:
    global _runtime
    if _runtime is None:
        _runtime = build_runtime(get_settings())
    return _runtime


def set_runtime(runtime: Runtime | None) -> None:
    """Reemplaza las dependencias (pruebas)."""
    global _runtime
    _runtime = runtime


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _error(status: int, detail: str, **extra: Any) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": detail, **extra})


def _ip(request: Request) -> str:
    # nginx es el único que llega a la API; agrega la IP real al final de la cabecera.
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else ""


def request_ip(request: Request) -> str:
    """IP de origen de quien hace la solicitud (para los eventos de auditoría)."""
    return _ip(request)


def _audit(
    rt: Runtime, event: str, username: str, ip: str, actor: str = "", detail: str = ""
) -> None:
    rt.store.add_event(event, username, actor or None, ip, detail)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def needs_step_up(user: dict[str, Any] | None) -> bool:
    """Indica si el usuario debe dar un segundo MFA para Actualizar SoT (control DSH-04).

    Todo administrador lo pide por su rol. Si lo bajan a operador, deja de pedirlo: ese rol no
    tiene el permiso ``sot`` y solo puede crear solicitudes. ``sot_step_up`` queda como
    marca manual para casos puntuales.
    """
    if not user:
        return False
    return user.get("role") == "admin" or bool(user.get("sot_step_up"))


def _public(user: dict[str, Any], session: dict[str, Any]) -> dict[str, Any]:
    return {
        "username": user["username"],
        "name": user["display_name"],
        "role": user["role"],
        "permissions": PERMISSIONS[user["role"]],
        "mfa": bool(user.get("mfa_enrolled")),
        "sotStepUp": needs_step_up(user),
        "mustChangePassword": bool(user.get("must_change_password")),
        "idleMinutes": IDLE_MINUTES,
        "expiresAt": _iso(session["expires_at"]),
    }


def _card(user: dict[str, Any]) -> dict[str, Any]:
    """Vista para el portal de usuarios: sin hash ni secreto MFA."""
    locked = user.get("locked_until")
    return {
        "username": user["username"],
        "name": user["display_name"],
        "role": user["role"],
        "permissions": PERMISSIONS[user["role"]],
        "mfa": bool(user.get("mfa_enrolled")),
        "active": bool(user["active"]),
        "locked": bool(locked and locked > _now()),
        "createdAt": _iso(user.get("created_at")),
        "lastLogin": _iso(user.get("last_login_at")),
        "sessions": int(user.get("sessions") or 0),
        "trustedDevices": int(user.get("trusted_devices") or 0),
    }


def _user_card(rt: Runtime, username: str) -> dict[str, Any]:
    return next(_card(u) for u in rt.store.list_users() if u["username"] == username)


def _session_token(request: Request) -> str:
    return request.cookies.get(COOKIE, "")


def _set_cookie(
    rt: Runtime, response: Response, name: str, value: str, max_age: int, path: str = "/"
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        path=path,
        httponly=True,
        samesite="strict",
        secure=rt.cookie_secure,
    )


def resolve_session(rt: Runtime, token: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Usuario y sesión vigentes para el token; las sesiones vencidas se eliminan."""
    if not token:
        return None
    hashed = security.token_hash(token)
    session = rt.store.get_session(hashed)
    if not session:
        return None
    now = _now()
    idle_limit = session["last_activity_at"] + timedelta(minutes=IDLE_MINUTES)
    user = rt.store.get_user(session["username"])
    if session["expires_at"] <= now or idle_limit <= now or not user or not user["active"]:
        rt.store.delete_session(hashed)
        return None
    return user, session


def _client_host(request: Request) -> str:
    return request.client.host if request.client else ""


def is_service_read(rt: Runtime, request: Request) -> bool:
    """Lectura de un proceso local: GET, desde 127.0.0.1, directo a la API y con token válido.

    Detrás de nginx todo llega desde 127.0.0.1, así que exigir que no haya cabeceras de proxy es
    lo que deja fuera al tráfico externo. Nunca da acceso a usuarios ni a sesiones.
    """
    if not rt.service_token or request.method != "GET":
        return False
    path = request.url.path
    if path.startswith("/api/users") or path.startswith("/api/auth/"):
        return False
    if _client_host(request) != "127.0.0.1":
        return False
    if "x-forwarded-for" in request.headers or "x-real-ip" in request.headers:
        return False
    return secrets.compare_digest(
        request.headers.get("x-service-token", "").encode(), rt.service_token.encode()
    )


async def auth_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Exige sesión y permiso en toda ``/api/*``. Si algo falla, no deja pasar."""
    path = request.url.path
    if not path.startswith("/api/"):
        return await call_next(request)
    try:
        rt = get_runtime()
    except ValueError:
        logger.exception("Configuración de acceso inválida")
        return _error(503, "Acceso no disponible")
    if rt is None:
        if path.startswith("/api/auth/") or path.startswith("/api/users"):
            return _error(404, "Not Found")
        return await call_next(request)
    if request.method != "GET" and request.headers.get("x-requested-with") != "NetEnforcer":
        return _error(403, "Solicitud rechazada (origen no válido)")
    if path in _PUBLIC or is_service_read(rt, request):
        return await call_next(request)
    try:
        resolved = resolve_session(rt, _session_token(request))
        if not resolved:
            return _error(401, "Sesión no iniciada")
        user, session = resolved
        if user.get("must_change_password") and path not in _PASSWORD_CHANGE_ALLOWED:
            return _error(403, "Debes cambiar tu clave temporal", passwordChangeRequired=True)
        permissions = PERMISSIONS[user["role"]]
        needed = next((perm for regex, perm in _ACTION_ROUTES if regex.match(path)), None)
        if needed and needed not in permissions:
            _audit(rt, "denegado", user["username"], _ip(request), detail=path)
            return _error(403, f"Tu rol ({user['role']}) no permite esta acción")
        if path.startswith("/api/users") and "usuarios" not in permissions:
            _audit(rt, "denegado", user["username"], _ip(request), detail=path)
            return _error(403, "Solo un administrador puede gestionar usuarios")
        # El refresco automático del NOC son GET: solo cuenta como actividad lo que hace el usuario.
        if request.method != "GET":
            rt.store.touch_session(session["token_hash"])
    except StoreUnavailable:
        logger.exception("Base de usuarios no disponible")
        return _error(503, "Acceso no disponible")
    request.state.user = user
    request.state.session = session
    return await call_next(request)


def session_operator(request: Request, body: dict[str, Any]) -> dict[str, Any]:
    """Con acceso activo, el operador es el de la sesión, nunca el que envía el navegador."""
    user = getattr(request.state, "user", None)
    return {**body, "operator": user["username"]} if user else body


def verify_step_up(request: Request, otp: str, detail: str) -> str | None:
    """Segundo MFA (step-up) antes de Actualizar SoT, para todo administrador (``needs_step_up``).

    Pide un código TOTP nuevo aunque la sesión ya tenga MFA (control DSH-01). No se puede
    reutilizar el código del ingreso y cada error cuenta para el bloqueo por intentos.

    Returns:
        None si pasa o no aplica a ese usuario; el motivo del rechazo si no.
    """
    rt = get_runtime()
    user = getattr(request.state, "user", None)
    if rt is None or not needs_step_up(user):
        return None
    ip = _ip(request)
    encrypted = user.get("mfa_secret_enc")
    if not user.get("mfa_enrolled") or not encrypted:
        return "Debes tener tu MFA registrado para actualizar la SoT"
    step = security.totp_step(rt.box.decrypt(encrypted), otp, user.get("mfa_last_step"))
    if step is None:
        _register_failure(rt, user)
        _audit(rt, "mfa_erroneo", user["username"], ip, detail=detail)
        return "Código MFA incorrecto o ya usado: la SoT no se actualizó"
    rt.store.update_user(user["username"], mfa_last_step=step)
    _audit(rt, "mfa_segundo_ok", user["username"], ip, detail=detail)
    return None


def mfa_off_state(rt: Runtime) -> dict[str, Any] | None:
    """Datos del apagado del MFA; None si es obligatorio. Vencido el plazo, se reactiva solo."""
    row = rt.store.get_mfa_switch()
    if not row or row["mfa_required"]:
        return None
    if row["reactivate_at"] <= _now():
        rt.store.set_mfa_switch(True, None, None, None)
        _audit(rt, "mfa_reactivado", row["disabled_by"] or "", "", "sistema", "venció el plazo")
        return None
    return {
        "disabledBy": row["disabled_by"],
        "reason": row["reason"],
        "reactivateAt": _iso(row["reactivate_at"]),
    }


def _register_failure(rt: Runtime, user: dict[str, Any] | None) -> None:
    if not user:
        return
    failures = int(user.get("failed_attempts") or 0) + 1
    if failures >= MAX_FAILURES:
        rt.store.update_user(
            user["username"],
            failed_attempts=0,
            locked_until=_now() + timedelta(minutes=LOCK_MINUTES),
        )
    else:
        rt.store.update_user(user["username"], failed_attempts=failures)


def _enroll_payload(rt: Runtime, user: dict[str, Any]) -> dict[str, Any]:
    """Secreto pendiente de confirmar: mismo QR hasta que el usuario lo valide."""
    encrypted = user.get("mfa_secret_enc")
    secret = rt.box.decrypt(encrypted) if encrypted else security.new_mfa_secret()
    if not encrypted:
        rt.store.update_user(user["username"], mfa_secret_enc=rt.box.encrypt(secret))
    uri = security.otpauth_uri(secret, user["username"])
    return {"mfaSecret": secret, "mfaUri": uri, "mfaQr": security.qr_svg(uri)}


def _check_mfa(rt: Runtime, user: dict[str, Any], otp: str, ip: str) -> JSONResponse | None:
    """Valida el código o devuelve la respuesta que pide ingresarlo o enrolarlo."""
    enrolled = bool(user.get("mfa_enrolled"))
    if not otp:
        extra = {} if enrolled else {"mfaEnroll": True, **_enroll_payload(rt, user)}
        return _error(
            401,
            "Ingresa el código de verificación",
            mfaRequired=True,
            canRemember=user["role"] in REMEMBER_ROLES,
            **extra,
        )
    encrypted = user.get("mfa_secret_enc")
    step = None
    if encrypted:
        step = security.totp_step(rt.box.decrypt(encrypted), otp, user.get("mfa_last_step"))
    if step is None:
        _register_failure(rt, user)
        _audit(rt, "mfa_erroneo", user["username"], ip)
        extra = {} if enrolled else {"mfaEnroll": True, **_enroll_payload(rt, user)}
        return _error(
            401,
            "Código de verificación incorrecto",
            mfaRequired=True,
            canRemember=user["role"] in REMEMBER_ROLES,
            **extra,
        )
    rt.store.update_user(user["username"], mfa_last_step=step, mfa_enrolled=True)
    return None


@router.post("/api/auth/login")
def login(request: Request, body: dict[str, Any] = Body(...)) -> Response:
    """Clave y, según el rol, MFA. El primer ingreso enrola el MFA con un QR propio."""
    rt = get_runtime()
    assert rt is not None
    username = str(body.get("username") or "").strip().lower()
    password = str(body.get("password") or "")
    ip = _ip(request)
    try:
        user = rt.store.get_user(username)
        locked = user.get("locked_until") if user else None
        if locked and locked > _now():
            _audit(rt, "bloqueado", username, ip)
            return _error(423, "Cuenta bloqueada por intentos fallidos. Intenta más tarde.")
        if not rt.provider.verify(user, password):
            _register_failure(rt, user)
            _audit(rt, "clave_erronea", username, ip)
            # Mismo mensaje exista o no el usuario: no revela cuentas válidas.
            return _error(401, "Usuario o clave incorrectos")
        assert user is not None
        if not user["active"]:
            _audit(rt, "deshabilitado", username, ip)
            return _error(403, "Cuenta deshabilitada. Contacta al administrador.")
        cookies: list[tuple[str, str, int, str]] = []
        needs_mfa = mfa_off_state(rt) is None
        device_cookie = request.cookies.get(COOKIE_DEVICE + username, "")
        trusted = (
            needs_mfa
            and user["role"] in REMEMBER_ROLES
            and bool(user.get("mfa_enrolled"))
            and bool(device_cookie)
            and rt.store.device_valid(security.token_hash(device_cookie), username)
        )
        if needs_mfa and not trusted:
            denied = _check_mfa(rt, user, str(body.get("otp") or ""), ip)
            if denied:
                return denied
            if body.get("recordar") is True and user["role"] in REMEMBER_ROLES:
                device = security.new_token()
                rt.store.add_device(
                    security.token_hash(device), username, _now() + timedelta(hours=DEVICE_HOURS)
                )
                # Path acotado: el token solo viaja al iniciar sesión.
                cookies.append(
                    (COOKIE_DEVICE + username, device, DEVICE_HOURS * 3600, "/api/auth/login")
                )
        token = security.new_token()
        expires = _now() + timedelta(hours=SESSION_HOURS)
        rt.store.add_session(security.token_hash(token), username, expires)
        rt.store.update_user(username, failed_attempts=0, locked_until=None, last_login_at=_now())
        _audit(rt, "login_ok", username, ip, detail="dispositivo recordado" if trusted else "")
        fresh = rt.store.get_user(username) or user
    except StoreUnavailable:
        logger.exception("Base de usuarios no disponible")
        return _error(503, "Acceso no disponible")
    except ProviderUnavailable:
        logger.exception("Proveedor de acceso no disponible")
        return _error(503, "Acceso no disponible")
    response = JSONResponse(_public(fresh, {"expires_at": expires}))
    _set_cookie(rt, response, COOKIE, token, SESSION_HOURS * 3600)
    for name, value, max_age, path in cookies:
        _set_cookie(rt, response, name, value, max_age, path)
    return response


@router.post("/api/auth/logout")
def logout(request: Request) -> Response:
    rt = get_runtime()
    assert rt is not None
    rt.store.delete_session(request.state.session["token_hash"])
    _audit(rt, "logout", request.state.user["username"], _ip(request))
    response = Response(status_code=204)
    response.delete_cookie(COOKIE, path="/")
    return response


@router.get("/api/auth/me")
def me(request: Request) -> dict[str, Any]:
    rt = get_runtime()
    assert rt is not None
    return {
        **_public(request.state.user, request.state.session),
        "mfaOff": mfa_off_state(rt),
    }


@router.post("/api/auth/ping")
def ping() -> Response:
    """La validación de sesión ya registró la actividad."""
    return Response(status_code=204)


@router.post("/api/auth/password")
def change_password(request: Request, body: dict[str, Any] = Body(...)) -> Response:
    """Cambio de clave propia; es obligatorio tras recibir una temporal."""
    rt = get_runtime()
    assert rt is not None
    user = request.state.user
    new = str(body.get("newPassword") or "")
    if not rt.provider.verify(user, str(body.get("currentPassword") or "")):
        _register_failure(rt, user)
        _audit(rt, "clave_erronea", user["username"], _ip(request), detail="cambio de clave")
        return _error(400, "La clave actual no es correcta")
    if len(new) < MIN_PASSWORD:
        return _error(400, f"La clave nueva debe tener al menos {MIN_PASSWORD} caracteres")
    if rt.provider.verify(user, new):
        return _error(400, "La clave nueva debe ser distinta de la actual")
    rt.store.update_user(
        user["username"], password_hash=security.hash_password(new), must_change_password=False
    )
    rt.store.delete_user_sessions(user["username"], keep=request.state.session["token_hash"])
    rt.store.delete_devices(user["username"])
    _audit(rt, "clave_cambiada", user["username"], _ip(request))
    return Response(status_code=204)


@router.post("/api/auth/mfa-switch")
def mfa_switch(request: Request, body: dict[str, Any] = Body(...)) -> Response:
    """Interruptor del admin: apagar el MFA exige motivo y su código, y vence solo."""
    rt = get_runtime()
    assert rt is not None
    user = request.state.user
    ip = _ip(request)
    if body.get("enabled") is True:
        rt.store.set_mfa_switch(True, None, None, None)
        _audit(rt, "mfa_activado", user["username"], ip, user["username"])
        return JSONResponse({"mfaOff": None})
    reason = str(body.get("reason") or "").strip()
    if len(reason) < MIN_REASON:
        return _error(400, f"El motivo debe tener al menos {MIN_REASON} caracteres")
    encrypted = user.get("mfa_secret_enc")
    if not user.get("mfa_enrolled") or not encrypted:
        return _error(400, "Debes tener tu MFA registrado para apagarlo")
    step = security.totp_step(
        rt.box.decrypt(encrypted), str(body.get("otp") or ""), user.get("mfa_last_step")
    )
    if step is None:
        _register_failure(rt, user)
        _audit(rt, "mfa_erroneo", user["username"], ip, detail="interruptor")
        return _error(400, "Código de verificación incorrecto")
    rt.store.update_user(user["username"], mfa_last_step=step)
    rt.store.set_mfa_switch(
        False, user["username"], reason, _now() + timedelta(hours=MFA_OFF_HOURS)
    )
    _audit(rt, "mfa_desactivado", user["username"], ip, user["username"], reason)
    return JSONResponse({"mfaOff": mfa_off_state(rt)})


@router.get("/api/users")
def list_users() -> Any:
    rt = get_runtime()
    assert rt is not None
    return [_card(u) for u in rt.store.list_users()]


@router.post("/api/users")
def create_user(request: Request, body: dict[str, Any] = Body(...)) -> Response:
    """Alta con clave temporal; el MFA se enrola en el primer ingreso."""
    rt = get_runtime()
    assert rt is not None
    username = str(body.get("username") or "").strip().lower()
    name = str(body.get("name") or "").strip()
    role = body.get("role")
    if not USERNAME_RE.match(username):
        return _error(400, "Usuario: 3 a 32 caracteres en minúsculas; debe empezar con letra")
    if not 2 <= len(name) <= 60:
        return _error(400, "El nombre debe tener entre 2 y 60 caracteres")
    if role not in PERMISSIONS:
        return _error(400, "Rol no válido")
    if rt.store.get_user(username):
        return _error(409, f"El usuario «{username}» ya existe")
    password = security.temp_password()
    rt.store.create_user(username, name, str(role), security.hash_password(password))
    _audit(rt, "usuario_creado", username, _ip(request), request.state.user["username"], str(role))
    return JSONResponse(
        {"user": _user_card(rt, username), "tempPassword": password}, status_code=201
    )


@router.patch("/api/users/{username}")
def edit_user(request: Request, username: str, body: dict[str, Any] = Body(...)) -> Response:
    rt = get_runtime()
    assert rt is not None
    user = rt.store.get_user(username)
    if not user:
        return _error(404, "Usuario no encontrado")
    actor = request.state.user["username"]
    own = username == actor
    fields: dict[str, Any] = {}
    if "name" in body:
        name = str(body["name"] or "").strip()
        if not 2 <= len(name) <= 60:
            return _error(400, "El nombre debe tener entre 2 y 60 caracteres")
        fields["display_name"] = name
    if "role" in body and body["role"] != user["role"]:
        if body["role"] not in PERMISSIONS:
            return _error(400, "Rol no válido")
        if own:
            return _error(400, "No puedes cambiar tu propio rol")
        if user["role"] == "admin" and rt.store.active_admins(username) == 0:
            return _error(400, "Debe quedar al menos un administrador activo")
        fields["role"] = body["role"]
    if "active" in body and bool(body["active"]) != bool(user["active"]):
        if own:
            return _error(400, "No puedes deshabilitar tu propia cuenta")
        if not body["active"] and user["role"] == "admin" and rt.store.active_admins(username) == 0:
            return _error(400, "Debe quedar al menos un administrador activo")
        fields["active"] = bool(body["active"])
    if fields:
        rt.store.update_user(username, **fields)
        if fields.get("active") is False or "role" in fields:
            rt.store.delete_user_sessions(username)
    _audit(rt, "usuario_editado", username, _ip(request), actor, ", ".join(sorted(fields)))
    return JSONResponse({"user": _user_card(rt, username)})


@router.delete("/api/users/{username}")
def delete_user(request: Request, username: str) -> Response:
    rt = get_runtime()
    assert rt is not None
    user = rt.store.get_user(username)
    actor = request.state.user["username"]
    if not user:
        return _error(404, "Usuario no encontrado")
    if username == actor:
        return _error(400, "No puedes eliminar tu propia cuenta")
    if user["role"] == "admin" and rt.store.active_admins(username) == 0:
        return _error(400, "Debe quedar al menos un administrador activo")
    rt.store.delete_user(username)
    _audit(rt, "usuario_eliminado", username, _ip(request), actor)
    return Response(status_code=204)


@router.post("/api/users/{username}/{action}")
def user_action(request: Request, username: str, action: str) -> Response:
    """Restablecer clave o MFA, quitar bloqueo u olvidar dispositivos."""
    rt = get_runtime()
    assert rt is not None
    if not rt.store.get_user(username):
        return _error(404, "Usuario no encontrado")
    actor = request.state.user["username"]
    out: dict[str, Any] = {}
    own_token = request.state.session["token_hash"] if username == actor else None
    if action == "reset-password":
        password = security.temp_password()
        rt.store.update_user(
            username,
            password_hash=security.hash_password(password),
            must_change_password=True,
            failed_attempts=0,
            locked_until=None,
        )
        rt.store.delete_devices(username)
        rt.store.delete_user_sessions(username, keep=own_token)
        out["tempPassword"] = password
    elif action == "reset-mfa":
        # Se enrola de nuevo, con un QR propio, en su próximo ingreso.
        rt.store.update_user(username, mfa_secret_enc=None, mfa_enrolled=False, mfa_last_step=None)
        rt.store.delete_devices(username)
        rt.store.delete_user_sessions(username, keep=own_token)
    elif action == "unlock":
        rt.store.update_user(username, failed_attempts=0, locked_until=None)
    elif action == "forget-devices":
        rt.store.delete_devices(username)
    else:
        return _error(404, "Not Found")
    _audit(rt, "usuario_" + action.replace("-", "_"), username, _ip(request), actor)
    return JSONResponse({**out, "user": _user_card(rt, username)})
