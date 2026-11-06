"""Acceso al dashboard: login, MFA, roles y protección de la API (datos simulados)."""

from __future__ import annotations

import sys
import types
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

import pyotp
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from netenforcer.config.settings import Settings
from netenforcer.dashboard import api as api_module
from netenforcer.dashboard.auth import bootstrap, routes, security
from netenforcer.dashboard.auth.providers import LocalProvider, RadiusProvider, get_provider
from netenforcer.dashboard.auth.store import AuthStore, StoreUnavailable

HEADERS = {"X-Requested-With": "NetEnforcer"}
PASSWORD = "clave-de-prueba-1"  # pragma: allowlist secret


def _now() -> datetime:
    return datetime.now(timezone.utc)


class FakeStore:
    """Reemplaza a Postgres en las pruebas."""

    def __init__(self) -> None:
        self.users: dict[str, dict[str, Any]] = {}
        self.sessions: dict[str, dict[str, Any]] = {}
        self.devices: dict[str, dict[str, Any]] = {}
        self.events: list[tuple[str, str]] = []
        self.down = False
        self.switch: dict[str, Any] | None = None

    def _check(self) -> None:
        if self.down:
            raise StoreUnavailable("caida")

    def get_user(self, username: str) -> dict[str, Any] | None:
        self._check()
        user = self.users.get(username)
        return dict(user) if user else None

    def list_users(self) -> list[dict[str, Any]]:
        return [
            {
                **u,
                "sessions": sum(s["username"] == n for s in self.sessions.values()),
                "trusted_devices": sum(d["username"] == n for d in self.devices.values()),
            }
            for n, u in sorted(self.users.items())
        ]

    def create_user(self, username: str, name: str, role: str, password_hash: str) -> None:
        self.users[username] = {
            "username": username,
            "display_name": name,
            "role": role,
            "password_hash": password_hash,
            "mfa_secret_enc": None,
            "mfa_enrolled": False,
            "mfa_last_step": None,
            "active": True,
            "failed_attempts": 0,
            "locked_until": None,
            "created_at": _now(),
            "last_login_at": None,
            "must_change_password": True,
        }

    def update_user(self, username: str, **fields: Any) -> None:
        self.users[username].update(fields)

    def delete_user(self, username: str) -> None:
        self.users.pop(username)

    def active_admins(self, excluding: str) -> int:
        return sum(
            u["role"] == "admin" and u["active"] and n != excluding for n, u in self.users.items()
        )

    def get_mfa_switch(self) -> dict[str, Any] | None:
        return self.switch

    def set_mfa_switch(self, required: bool, by: Any, reason: Any, reactivate_at: Any) -> None:
        self.switch = {
            "mfa_required": required,
            "disabled_by": by,
            "reason": reason,
            "reactivate_at": reactivate_at,
        }

    def add_session(self, token_hash: str, username: str, expires_at: Any) -> None:
        self.sessions[token_hash] = {
            "token_hash": token_hash,
            "username": username,
            "expires_at": expires_at,
            "last_activity_at": _now(),
        }

    def get_session(self, token_hash: str) -> dict[str, Any] | None:
        self._check()
        return self.sessions.get(token_hash)

    def touch_session(self, token_hash: str) -> None:
        self.sessions[token_hash]["last_activity_at"] = _now()

    def delete_session(self, token_hash: str) -> None:
        self.sessions.pop(token_hash, None)

    def delete_user_sessions(self, username: str, keep: str | None = None) -> None:
        for key in [k for k, s in self.sessions.items() if s["username"] == username and k != keep]:
            self.sessions.pop(key)

    def add_device(self, token_hash: str, username: str, expires_at: Any) -> None:
        self.devices[token_hash] = {"username": username, "expires_at": expires_at}

    def device_valid(self, token_hash: str, username: str) -> bool:
        device = self.devices.get(token_hash)
        return bool(device and device["username"] == username and device["expires_at"] > _now())

    def delete_devices(self, username: str) -> None:
        for key in [k for k, d in self.devices.items() if d["username"] == username]:
            self.devices.pop(key)

    def add_event(self, event: str, username: str, actor: Any, ip: Any, detail: str = "") -> None:
        self.events.append((event, username))


@pytest.fixture
def store() -> Iterator[FakeStore]:
    fake = FakeStore()
    routes.set_runtime(
        routes.Runtime(
            provider=LocalProvider(),
            store=fake,
            box=security.SecretBox(Fernet.generate_key().decode()),
            cookie_secure=False,
        )
    )
    yield fake
    routes.set_runtime(None)


@pytest.fixture
def client() -> TestClient:
    return TestClient(api_module.app)


def _add(store: FakeStore, username: str, role: str, must_change: bool = False) -> None:
    store.create_user(username, username.title(), role, security.hash_password(PASSWORD))
    store.users[username]["must_change_password"] = must_change


def _code(store: FakeStore, username: str, offset: int = 0) -> str:
    box = routes.get_runtime().box  # type: ignore[union-attr]
    secret = box.decrypt(store.users[username]["mfa_secret_enc"])
    totp = pyotp.TOTP(secret)
    return totp.at(_now().timestamp() + offset * totp.interval)


def _login(client: TestClient, username: str, **extra: Any) -> Any:
    body = {"username": username, "password": PASSWORD, **extra}
    return client.post("/api/auth/login", json=body, headers=HEADERS)


def _enter(client: TestClient, store: FakeStore, username: str) -> None:
    """Sesión iniciada, enrolando el MFA si el rol lo exige."""
    response = _login(client, username)
    if response.status_code == 401:
        response = _login(client, username, otp=_code(store, username))
    assert response.status_code == 200


def test_sin_proveedor_la_api_queda_como_antes(client: TestClient) -> None:
    routes.set_runtime(None)
    assert client.get("/api/auth/me").status_code == 404
    assert client.get("/api/users").status_code == 404
    assert client.get("/api/sot").status_code == 200


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/devices"),
        ("GET", "/api/topology"),
        ("GET", "/api/change-control"),
        ("GET", "/api/users"),
        ("POST", "/api/devices/r1/rollback"),
        ("POST", "/api/devices/r1/sot/refresh"),
        ("POST", "/api/pipeline"),
        ("POST", "/api/devices/r1/review"),
    ],
)
def test_sin_sesion_responde_401(
    store: FakeStore, client: TestClient, method: str, path: str
) -> None:
    kwargs = {"headers": HEADERS, "json": {}} if method == "POST" else {}
    assert client.request(method, path, **kwargs).status_code == 401


def test_post_sin_cabecera_del_noc_se_rechaza(store: FakeStore, client: TestClient) -> None:
    # Sin X-Requested-With: debe ser 403. pragma en la misma línea (GH-05).
    response = client.post(
        "/api/auth/login", json={"username": "x", "password": "y"}  # pragma: allowlist secret
    )
    assert response.status_code == 403


def test_clave_incorrecta_no_revela_si_existe(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    existe = client.post(
        "/api/auth/login",
        json={"username": "lector1", "password": "mala"},  # pragma: allowlist secret
        headers=HEADERS,
    )
    no_existe = client.post(
        "/api/auth/login",
        json={"username": "nadie", "password": "mala"},  # pragma: allowlist secret
        headers=HEADERS,
    )
    assert existe.status_code == no_existe.status_code == 401
    assert existe.json() == no_existe.json()


def test_lector_usa_mfa_y_ve_pero_no_actua(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    assert _login(client, "lector1").json()["mfaRequired"] is True
    _enter(client, store, "lector1")
    assert client.get("/api/auth/me").json()["permissions"] == ["ver"]
    assert client.get("/api/sot").status_code == 200
    assert client.get("/api/users").status_code == 403
    rollback = client.post("/api/devices/r1/rollback", json={}, headers=HEADERS)
    assert rollback.status_code == 403
    pipeline = client.post("/api/pipeline", json={}, headers=HEADERS)
    assert pipeline.status_code == 403
    review = client.post("/api/devices/r1/review", json={"reviewed": True}, headers=HEADERS)
    assert client.get("/api/devices/r1/evidence").status_code == 403
    assert client.post("/api/devices/r1/sot-request", json={}, headers=HEADERS).status_code == 403
    assert review.status_code == 403
    assert ("denegado", "lector1") in store.events


def test_primer_ingreso_enrola_mfa_propio_con_qr(store: FakeStore, client: TestClient) -> None:
    _add(store, "ana", "admin")
    _add(store, "beto", "admin")
    ana = _login(client, "ana").json()
    beto = _login(client, "beto").json()
    assert ana["mfaEnroll"] and "<svg" in ana["mfaQr"] and ana["mfaUri"].startswith("otpauth://")
    assert ana["mfaSecret"] != beto["mfaSecret"]
    assert ana["mfaSecret"] not in store.users["ana"]["mfa_secret_enc"]
    assert _login(client, "ana").json()["mfaSecret"] == ana["mfaSecret"]
    assert _login(client, "ana", otp="000000").status_code == 401
    assert _login(client, "ana", otp=_code(store, "ana")).status_code == 200
    assert store.users["ana"]["mfa_enrolled"]
    assert "mfaEnroll" not in _login(client, "ana").json()


def test_codigo_mfa_no_se_puede_reutilizar(store: FakeStore, client: TestClient) -> None:
    _add(store, "ana", "admin")
    _login(client, "ana")
    code = _code(store, "ana")
    assert _login(client, "ana", otp=code).status_code == 200
    assert _login(client, "ana", otp=code).status_code == 401


def test_cinco_fallos_bloquean_y_admin_desbloquea(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    bad = {"username": "lector1", "password": "mala"}  # pragma: allowlist secret
    for _ in range(routes.MAX_FAILURES):
        client.post("/api/auth/login", json=bad, headers=HEADERS)
    assert _login(client, "lector1").status_code == 423
    _add(store, "ana", "admin")
    _enter(client, store, "ana")
    assert client.get("/api/users").json()[1]["locked"] is True
    assert client.post("/api/users/lector1/unlock", headers=HEADERS).status_code == 200
    assert store.users["lector1"]["locked_until"] is None


@pytest.mark.parametrize("role", ["admin", "operador"])
def test_quien_cambia_cosas_no_recuerda_dispositivo(
    store: FakeStore, client: TestClient, role: str
) -> None:
    _add(store, "ana", role)
    assert _login(client, "ana").json()["canRemember"] is False
    response = _login(client, "ana", otp=_code(store, "ana"), recordar=True)
    assert response.status_code == 200 and not store.devices
    assert not any(routes.COOKIE_DEVICE in c for c in response.headers.get_list("set-cookie"))
    store.add_device(security.token_hash("viejo"), "ana", _now() + timedelta(hours=1))
    client.cookies.set(routes.COOKIE_DEVICE + "ana", "viejo", path="/api/auth/login")
    assert _login(client, "ana").json().get("mfaRequired")


def test_dispositivo_recordado_por_usuario(store: FakeStore, client: TestClient) -> None:
    _add(store, "ana", "lector")
    _add(store, "beto", "auditor")
    assert _login(client, "ana").json()["canRemember"] is True
    response = _login(client, "ana", otp=_code(store, "ana"), recordar=True)
    cookie = next(
        c
        for c in response.headers.get_list("set-cookie")
        if c.startswith(routes.COOKIE_DEVICE + "ana=")
    )
    assert all(x in cookie for x in ("Max-Age=28800", "HttpOnly", "Path=/api/auth/login"))
    token = cookie.split(";")[0].split("=", 1)[1]
    fresh = TestClient(api_module.app)
    fresh.cookies.set(routes.COOKIE_DEVICE + "ana", token, path="/api/auth/login")
    assert _login(fresh, "ana").status_code == 200
    bad = {"username": "ana", "password": "mala"}  # pragma: allowlist secret
    assert fresh.post("/api/auth/login", json=bad, headers=HEADERS).status_code == 401
    other = TestClient(api_module.app)
    other.cookies.set(routes.COOKIE_DEVICE + "beto", token, path="/api/auth/login")
    assert _login(other, "beto").json().get("mfaRequired")
    next(iter(store.devices.values()))["expires_at"] = _now() - timedelta(seconds=1)
    assert _login(fresh, "ana").json().get("mfaRequired")


def test_clave_temporal_obliga_a_cambiarla(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector", must_change=True)
    _login(client, "lector1")
    assert _login(client, "lector1", otp=_code(store, "lector1")).json()["mustChangePassword"]
    assert client.get("/api/devices").json()["passwordChangeRequired"] is True
    change = "/api/auth/password"
    assert (
        client.post(
            change,
            json={"currentPassword": "mala", "newPassword": "x" * 12},  # pragma: allowlist secret
            headers=HEADERS,
        ).status_code
        == 400
    )
    corta = {"currentPassword": PASSWORD, "newPassword": "corta"}  # pragma: allowlist secret
    assert client.post(change, json=corta, headers=HEADERS).status_code == 400
    igual = {"currentPassword": PASSWORD, "newPassword": PASSWORD}
    assert client.post(change, json=igual, headers=HEADERS).status_code == 400
    ok = {
        "currentPassword": PASSWORD,
        "newPassword": "una-clave-nueva-1",  # pragma: allowlist secret
    }
    assert client.post(change, json=ok, headers=HEADERS).status_code == 204
    assert client.get("/api/sot").status_code == 200


def test_operador_hace_rollback_con_su_sesion_pero_no_actualiza_sot(
    store: FakeStore, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add(store, "op1", "operador")
    _enter(client, store, "op1")
    seen: dict[str, Any] = {}
    monkeypatch.setattr(
        api_module, "apply_rollback", lambda device_id, body: seen.update(body) or {"ok": True}
    )
    body = {"operator": "otra-persona", "confirm": "r1", "reason": "motivo de prueba"}
    assert client.post("/api/devices/r1/rollback", json=body, headers=HEADERS).status_code == 200
    assert seen["operator"] == "op1"
    assert client.post("/api/devices/r1/sot/refresh", json=body, headers=HEADERS).status_code == 403
    reject = client.post("/api/sot-requests/SO-1/reject", json=body, headers=HEADERS)
    assert reject.status_code == 403


def test_admin_actualiza_sot_con_su_sesion(
    store: FakeStore, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add(store, "ana", "admin")
    _enter(client, store, "ana")
    seen: dict[str, Any] = {}
    monkeypatch.setattr(
        api_module, "apply_sot_refresh", lambda device_id, body: seen.update(body) or {"ok": True}
    )
    body = {
        "operator": "otra-persona",
        "confirm": "r1",
        "reason": "motivo de prueba",
        "otp": _code(store, "ana", offset=1),
    }
    assert client.post("/api/devices/r1/sot/refresh", json=body, headers=HEADERS).status_code == 200
    assert seen["operator"] == "ana"


def test_gestion_de_usuarios_y_sus_limites(store: FakeStore, client: TestClient) -> None:
    _add(store, "ana", "admin")
    _enter(client, store, "ana")
    new = {"username": "nuevo", "name": "Nuevo", "role": "operador"}
    created = client.post("/api/users", json=new, headers=HEADERS)
    assert created.status_code == 201 and created.json()["tempPassword"]
    assert "password_hash" not in created.json()["user"]
    assert client.post("/api/users", json=new, headers=HEADERS).status_code == 409
    for bad in (
        {"username": "X", "name": "Nn", "role": "lector"},
        {"username": "valido", "name": "N", "role": "lector"},
        {"username": "valido", "name": "Nn", "role": "jefe"},
    ):
        assert client.post("/api/users", json=bad, headers=HEADERS).status_code == 400
    assert (
        client.patch("/api/users/ana", json={"role": "lector"}, headers=HEADERS).status_code == 400
    )
    assert (
        client.patch("/api/users/ana", json={"active": False}, headers=HEADERS).status_code == 400
    )
    assert client.delete("/api/users/ana", headers=HEADERS).status_code == 400
    assert client.patch("/api/users/nadie", json={}, headers=HEADERS).status_code == 404
    edit = client.patch(
        "/api/users/nuevo",
        json={"name": "Otro", "role": "auditor", "active": False},
        headers=HEADERS,
    )
    assert edit.json()["user"]["name"] == "Otro" and edit.json()["user"]["active"] is False
    assert client.post("/api/users/nuevo/explotar", headers=HEADERS).status_code == 404
    reset = client.post("/api/users/nuevo/reset-password", headers=HEADERS)
    assert reset.json()["tempPassword"] and store.users["nuevo"]["must_change_password"]
    store.users["nuevo"]["mfa_enrolled"] = True
    assert client.post("/api/users/nuevo/reset-mfa", headers=HEADERS).json()["user"]["mfa"] is False
    assert client.post("/api/users/nuevo/forget-devices", headers=HEADERS).status_code == 200
    assert client.delete("/api/users/nuevo", headers=HEADERS).status_code == 204
    assert client.delete("/api/users/nuevo", headers=HEADERS).status_code == 404


def test_logout_cierra_la_sesion_y_vence_por_inactividad(
    store: FakeStore, client: TestClient
) -> None:
    _add(store, "lector1", "lector")
    _enter(client, store, "lector1")
    assert client.post("/api/auth/ping", headers=HEADERS).status_code == 204
    session = next(iter(store.sessions.values()))
    session["last_activity_at"] = _now() - timedelta(hours=7)
    assert client.get("/api/auth/me").status_code == 200
    session["last_activity_at"] = _now() - timedelta(hours=8, minutes=1)
    assert client.get("/api/auth/me").status_code == 401
    assert _login(client, "lector1", otp=_code(store, "lector1", 1)).status_code == 200
    assert client.post("/api/auth/logout", headers=HEADERS).status_code == 204
    assert not store.sessions


def test_refresco_automatico_no_cuenta_como_actividad(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    _enter(client, store, "lector1")
    session = next(iter(store.sessions.values()))
    antes = _now() - timedelta(minutes=5)
    session["last_activity_at"] = antes
    assert client.get("/api/sot").status_code == 200
    assert session["last_activity_at"] == antes
    assert client.post("/api/auth/ping", headers=HEADERS).status_code == 204
    assert session["last_activity_at"] > antes


def test_interruptor_mfa_con_resguardos(store: FakeStore, client: TestClient) -> None:
    _add(store, "ana", "admin")
    _add(store, "lector1", "lector")
    _enter(client, store, "ana")
    url = "/api/auth/mfa-switch"
    corto = {"enabled": False, "reason": "corto", "otp": _code(store, "ana", 1)}
    assert client.post(url, json=corto, headers=HEADERS).status_code == 400
    malo = {"enabled": False, "reason": "todos registran su app", "otp": "000000"}
    assert client.post(url, json=malo, headers=HEADERS).status_code == 400
    assert store.switch is None
    ok = {"enabled": False, "reason": "todos registran su app", "otp": _code(store, "ana", 1)}
    apagado = client.post(url, json=ok, headers=HEADERS).json()["mfaOff"]
    assert apagado["disabledBy"] == "ana" and apagado["reason"] == ok["reason"]
    assert client.post(url, json=ok, headers=HEADERS).status_code == 400  # código ya usado
    assert ("mfa_desactivado", "ana") in store.events
    assert client.get("/api/auth/me").json()["mfaOff"]["disabledBy"] == "ana"
    otro = TestClient(api_module.app)
    assert _login(otro, "lector1").status_code == 200
    assert otro.post(url, json=ok, headers=HEADERS).status_code == 403
    store.switch["reactivate_at"] = _now() - timedelta(seconds=1)  # type: ignore[index]
    nuevo = TestClient(api_module.app)
    assert _login(nuevo, "ana").json()["mfaRequired"] is True
    assert store.switch["mfa_required"] is True  # type: ignore[index]
    assert ("mfa_reactivado", "ana") in store.events
    store.set_mfa_switch(False, "ana", "motivo de prueba", _now() + timedelta(hours=1))
    assert client.post(url, json={"enabled": True}, headers=HEADERS).status_code == 200
    assert store.switch["mfa_required"] is True  # type: ignore[index]


def test_interruptor_exige_mfa_registrado(store: FakeStore, client: TestClient) -> None:
    _add(store, "ana", "admin")
    store.set_mfa_switch(False, "otro", "motivo de prueba", _now() + timedelta(hours=1))
    assert _login(client, "ana").status_code == 200
    body = {"enabled": False, "reason": "motivo de prueba", "otp": "123456"}
    assert client.post("/api/auth/mfa-switch", json=body, headers=HEADERS).status_code == 400


def test_cuenta_deshabilitada_no_entra(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    store.users["lector1"]["active"] = False
    assert _login(client, "lector1").status_code == 403


def test_base_caida_no_deja_pasar(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    _enter(client, store, "lector1")
    store.down = True
    assert client.get("/api/devices").status_code == 503
    assert _login(client, "lector1").status_code == 503


def test_radius_aun_no_concede_acceso(store: FakeStore, client: TestClient) -> None:
    _add(store, "lector1", "lector")
    routes.get_runtime().provider = RadiusProvider()  # type: ignore[union-attr]
    response = _login(client, "lector1")
    assert response.status_code == 503 and response.json()["detail"] == "Acceso no disponible"


def test_token_de_servicio_solo_lectura_local(
    store: FakeStore, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(routes, "_client_host", lambda _request: "127.0.0.1")
    # pragma: allowlist secret — token de servicio de prueba (GH-05)
    token = "token-de-prueba"  # pragma: allowlist secret
    routes.get_runtime().service_token = token  # type: ignore[union-attr]
    local = client
    ok = {"X-Service-Token": token}
    assert local.get("/api/sot", headers=ok).status_code == 200
    assert local.get("/api/sot").status_code == 401
    assert local.get("/api/sot", headers={"X-Service-Token": "otro"}).status_code == 401
    assert local.get("/api/users", headers=ok).status_code == 401
    assert local.get("/api/auth/me", headers=ok).status_code == 401
    post = local.post("/api/devices/r1/rollback", json={}, headers={**ok, **HEADERS})
    assert post.status_code == 401
    proxied = local.get("/api/sot", headers={**ok, "X-Forwarded-For": "203.0.113.5"})
    assert proxied.status_code == 401
    assert local.get("/api/sot", headers={**ok, "X-Real-IP": "203.0.113.5"}).status_code == 401
    monkeypatch.setattr(routes, "_client_host", lambda _request: "203.0.113.5")
    assert local.get("/api/sot", headers=ok).status_code == 401


def test_token_de_servicio_apagado_sin_archivo(
    store: FakeStore, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(routes, "_client_host", lambda _request: "127.0.0.1")
    assert routes.get_runtime().service_token == ""  # type: ignore[union-attr]
    assert client.get("/api/sot", headers={"X-Service-Token": ""}).status_code == 401


def test_token_de_servicio_se_lee_del_archivo(tmp_path: Any) -> None:
    archivo = tmp_path / "token"
    archivo.write_text("desde-archivo\n", encoding="utf-8")
    assert routes._read_service_token(str(archivo)) == "desde-archivo"
    assert routes._read_service_token(str(tmp_path / "no-existe")) == ""
    assert routes._read_service_token("") == ""


def test_configuracion_de_proveedor() -> None:
    assert routes.build_runtime(Settings(auth_provider="", _env_file=None)) is None
    with pytest.raises(ValueError):
        routes.build_runtime(Settings(auth_provider="local", sot_history_dsn="", _env_file=None))
    with pytest.raises(ValueError):
        get_provider("otro")
    runtime = routes.build_runtime(
        Settings(
            auth_provider="local",
            auth_dsn="postgresql://x",
            auth_secret_key=Fernet.generate_key().decode(),
            _env_file=None,
        )
    )
    assert runtime is not None and runtime.provider.name == "local" and runtime.cookie_secure


def test_configuracion_invalida_no_deja_pasar(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    routes.set_runtime(None)
    monkeypatch.setattr(
        routes, "get_settings", lambda: Settings(auth_provider="local", _env_file=None)
    )
    assert client.get("/api/devices").status_code == 503
    routes.set_runtime(None)


def test_bootstrap_crea_y_no_sobrescribe(
    store: FakeStore, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(bootstrap, "build_runtime", lambda _settings: routes.get_runtime())
    assert bootstrap.main(["isidora", "Isidora", "admin"]) == 0
    assert "clave temporal" in capsys.readouterr().out
    assert store.users["isidora"]["must_change_password"] is True
    assert bootstrap.main(["isidora", "Isidora", "admin"]) == 1


class _Cursor:
    description = ("x",)

    def __init__(self, log: list[tuple[str, Any]], rows: list[dict[str, Any]]) -> None:
        self.log, self.rows = log, rows

    def __enter__(self) -> "_Cursor":
        return self

    def __exit__(self, *_: Any) -> None:
        return None

    def execute(self, sql: str, params: Any) -> None:
        self.log.append((sql, params))

    def fetchall(self) -> list[dict[str, Any]]:
        return self.rows


class _Conn(_Cursor):
    def cursor(self) -> _Cursor:
        return _Cursor(self.log, self.rows)


def _fake_psycopg(monkeypatch: pytest.MonkeyPatch, connect: Any) -> None:
    rows = types.ModuleType("psycopg.rows")
    rows.dict_row = object()  # type: ignore[attr-defined]
    module = types.ModuleType("psycopg")
    module.connect = connect  # type: ignore[attr-defined]
    module.rows = rows  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "psycopg", module)
    monkeypatch.setitem(sys.modules, "psycopg.rows", rows)


def test_store_usa_parametros_y_rechaza_campos_ajenos(monkeypatch: pytest.MonkeyPatch) -> None:
    log: list[tuple[str, Any]] = []
    _fake_psycopg(monkeypatch, lambda *_a, **_k: _Conn(log, [{"n": 2, "ok": 1}]))
    store = AuthStore("postgresql://x")
    assert store.get_user("o'brien") == {"n": 2, "ok": 1}
    assert store.list_users() and store.active_admins("x") == 2
    assert store.get_session("h") and store.device_valid("h", "u")
    store.create_user("u", "U", "lector", "hash")
    store.update_user("u", active=False)
    store.delete_user("u")
    assert store.get_mfa_switch()
    store.set_mfa_switch(True, None, None, None)
    store.add_session("h", "u", _now())
    store.touch_session("h")
    store.delete_session("h")
    store.delete_user_sessions("u")
    store.add_device("h", "u", _now())
    store.delete_devices("u")
    store.add_event("e", "u", None, None)
    assert all("o'brien" not in sql for sql, _ in log)
    with pytest.raises(ValueError):
        store.update_user("u", secreto="otro")  # pragma: allowlist secret


def test_store_sin_base_informa_no_disponible(monkeypatch: pytest.MonkeyPatch) -> None:
    def falla(*_a: Any, **_k: Any) -> None:
        raise OSError("sin red")

    _fake_psycopg(monkeypatch, falla)
    with pytest.raises(StoreUnavailable):
        AuthStore("postgresql://x").get_user("u")


def test_admin_del_sitio_actualiza_sot_solo_con_segundo_mfa(
    store: FakeStore, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DSH-01/DSH-04: todo administrador confirma Actualizar SoT con un código MFA nuevo."""
    from netenforcer.dashboard import audit_log

    monkeypatch.setattr(audit_log, "get_store", lambda settings=None: None)
    seen: list[dict[str, Any]] = []
    monkeypatch.setattr(
        api_module, "apply_sot_refresh", lambda device_id, body: seen.append(body) or {}
    )
    _add(store, "admin", "admin")
    store.users["admin"]["sot_step_up"] = True
    _enter(client, store, "admin")
    assert client.get("/api/auth/me").json()["sotStepUp"] is True
    body = {"reason": "Incorporar el cambio aprobado en r1", "confirm": "r1"}
    url = "/api/devices/r1/sot/refresh"
    sin_codigo = client.post(url, json=body, headers=HEADERS)
    assert sin_codigo.status_code == 403 and "MFA" in sin_codigo.json()["detail"]
    assert not seen and ("mfa_erroneo", "admin") in store.events
    con_codigo = {**body, "otp": _code(store, "admin", offset=1)}
    assert client.post(url, json=con_codigo, headers=HEADERS).status_code == 200
    assert len(seen) == 1 and "otp" not in seen[0] and seen[0]["operator"] == "admin"
    # El mismo código no sirve dos veces.
    assert client.post(url, json=con_codigo, headers=HEADERS).status_code == 403

    # DSH-04: todo administrador lo pide por su rol, aunque no tenga la marca sot_step_up.
    client.cookies.clear()
    _add(store, "equipo1", "admin")
    _enter(client, store, "equipo1")
    assert client.get("/api/auth/me").json()["sotStepUp"] is True
    assert client.post(url, json=body, headers=HEADERS).status_code == 403
    con_codigo = {**body, "otp": _code(store, "equipo1", offset=1)}
    assert client.post(url, json=con_codigo, headers=HEADERS).status_code == 200

    # Bajado a operador: no pide segundo MFA porque no puede Actualizar SoT (solo solicitudes).
    client.cookies.clear()
    _add(store, "equipo2", "operador")
    _enter(client, store, "equipo2")
    assert client.get("/api/auth/me").json()["sotStepUp"] is False
    assert client.post(url, json=body, headers=HEADERS).status_code == 403
    assert len(seen) == 2
