"""Prueba de roles del NOC (opción 10): DSH-01 completo y A4 del checklist QA→PRD.

Corre desde el PC de R4 contra el NOC por HTTPS. Con la cuenta de administrador de Giovanni crea
cuentas de prueba temporales (gio.lector, gio.auditor y gio.operador), registra su MFA (el secreto
lo entrega el propio enrolamiento y vive solo en memoria), prueba qué puede hacer cada rol y las
elimina al terminar, aunque algo falle. Las acciones de la matriz van a un equipo inexistente con
una confirmación inválida: si el rol tiene el permiso, la API las rechaza por validación (400)
antes de tocar nada; si no lo tiene, responde 403. Nada se escribe en los equipos.

La clave y el código MFA del administrador se piden en la consola y nunca se guardan ni viajan por
SSM (los parámetros de SSM quedan en el historial de comandos de AWS).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import struct
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

from consola_r4 import drift
from consola_r4.nucleo import RAIZ, Contexto, ejecutar

PREFIJO = "gio."
ROLES_PRUEBA = ("lector", "auditor", "operador")
SONDA_ID = "__auditoria_r4__"
# El motivo queda en «Eventos de auditoría» del NOC: así se distingue la prueba de R4. La
# confirmación no coincide con el equipo, de modo que la API la rechaza sin tocar nada.
MOTIVO_SONDA = "Prueba de auditoría R4 (sonda sin efecto)"
SONDA = {"confirm": "no-coincide", "operator": "", "reason": MOTIVO_SONDA}
CABECERA = {"X-Requested-With": "NetEnforcer"}  # la API la exige en toda escritura (CSRF)
SALIDA = RAIZ / "Local_NoGit" / "auditoria_resultados"
A4_ESCENARIOS = (
    "DRIFT-ACC2-L2-01",
    "DRIFT-MX-MRK-03",
)  # Rollback L2 y L7 desde el NOC como operador
Ssm = Callable[[str, int], tuple[str, str, str]]

# (acción, método, ruta, cuerpo, roles que la tienen permitida). Lo permitido debe responder
# distinto de 401/403 (la validación lo frena sin cambiar nada); lo denegado, 403.
MATRIZ: list[tuple[str, str, str, dict[str, Any] | None, frozenset[str]]] = [
    ("Ver el NOC", "GET", "/api/devices", None, frozenset(ROLES_PRUEBA) | {"admin"}),
    ("Listar usuarios", "GET", "/api/users", None, frozenset({"admin"})),
    (
        "Crear usuario",
        "POST",
        "/api/users",
        {"username": "x", "name": "x", "role": "lector"},  # usuario inválido: 400 si se permite
        frozenset({"admin"}),
    ),
    (
        "Rollback",
        "POST",
        f"/api/devices/{SONDA_ID}/rollback",
        SONDA,
        frozenset({"operador", "admin"}),
    ),
    (
        "Actualizar SoT",
        "POST",
        f"/api/devices/{SONDA_ID}/sot/refresh",
        SONDA,
        frozenset({"admin"}),
    ),
    (
        "Apagar el MFA",
        "POST",
        "/api/auth/mfa-switch",
        {"enabled": False, "reason": "", "otp": ""},  # sin motivo ni código: 400 si se permite
        frozenset({"admin"}),
    ),
    # Permisos nuevos de la PR #170 (eventos de auditoría y solicitudes de SoT). Separan al
    # auditor (revisar, exportar) del lector (solo ver). La sonda no existe: no cambia nada.
    (
        "Marcar revisado",
        "POST",
        f"/api/devices/{SONDA_ID}/review",
        {"reviewed": False},  # desmarcar un equipo que no existe: 0 filas
        frozenset({"auditor", "operador", "admin"}),
    ),
    (
        "Exportar evidencia",
        "GET",
        f"/api/devices/{SONDA_ID}/evidence",
        None,  # sin eventos: no marca nada como exportado
        frozenset({"auditor", "operador", "admin"}),
    ),
    (
        "Solicitar Actualizar SoT",
        "POST",
        f"/api/devices/{SONDA_ID}/sot-request",
        SONDA,  # la confirmación no coincide: 400 si se permite
        frozenset({"operador", "admin"}),
    ),
    (
        "Rechazar solicitud",
        "POST",
        f"/api/sot-requests/{SONDA_ID}/reject",
        {},  # solicitud inexistente: 404 si se permite
        frozenset({"admin"}),
    ),
]
# «Correr pipeline» (POST /api/pipeline, permiso acciones) queda fuera: sí ejecuta el pipeline.


def totp(secreto: str, momento: float | None = None, digitos: int = 6, paso: int = 30) -> str:
    """Código TOTP (RFC 6238, SHA-1, 30 s): el mismo que calcula la app de autenticación."""
    clave = base64.b32decode(secreto.upper() + "=" * (-len(secreto) % 8))
    contador = struct.pack(">Q", int((time.time() if momento is None else momento) // paso))
    h = hmac.new(clave, contador, hashlib.sha1).digest()
    o = h[-1] & 0x0F
    fin = o + 4
    return str((struct.unpack(">I", h[o:fin])[0] & 0x7FFFFFFF) % 10**digitos).zfill(digitos)


class Noc:
    """Una sesión del NOC (su cookie) contra la URL base, siempre con la cabecera anti CSRF."""

    def __init__(self, base: str, verificar_tls: bool, http: Any = None) -> None:
        self.base = base.rstrip("/")
        self.verificar = verificar_tls
        self.http = http or requests.Session()

    def pedir(self, metodo: str, ruta: str, cuerpo: dict[str, Any] | None = None) -> Any:
        return self.http.request(
            metodo,
            self.base + ruta,
            json=cuerpo,
            headers=CABECERA,
            timeout=30,
            verify=self.verificar,
        )

    def entrar(self, usuario: str, clave: str, otp: str = "") -> Any:
        cuerpo = {"username": usuario, "password": clave}
        if otp:
            cuerpo["otp"] = otp
        return self.pedir("POST", "/api/auth/login", cuerpo)


def entrar_por_primera_vez(noc: Noc, usuario: str, temporal: str) -> None:
    """Primer ingreso de una cuenta de prueba: enrola su MFA y cambia la clave temporal."""
    r = noc.entrar(usuario, temporal)
    datos = r.json() if r.status_code == 401 else {}
    secreto = datos.get("mfaSecret")
    if not secreto:
        raise RuntimeError(
            f"{usuario}: el NOC no entregó el enrolamiento del MFA ({r.status_code})"
        )
    r = noc.entrar(usuario, temporal, totp(secreto))
    if r.status_code != 200:
        raise RuntimeError(f"{usuario}: el código MFA no fue aceptado ({r.status_code})")
    nueva = secrets.token_urlsafe(18)  # nadie la conoce: la cuenta se elimina al terminar
    r = noc.pedir("POST", "/api/auth/password", {"currentPassword": temporal, "newPassword": nueva})
    if r.status_code != 204:
        raise RuntimeError(f"{usuario}: no se pudo cambiar la clave temporal ({r.status_code})")


@dataclass
class Informe:
    filas: list[dict[str, Any]] = field(default_factory=list)
    observaciones: list[str] = field(default_factory=list)
    creadas: list[str] = field(default_factory=list)
    eliminadas: list[str] = field(default_factory=list)
    a4: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""

    @property
    def fallas(self) -> list[dict[str, Any]]:
        return [f for f in self.filas if not f["ok"]]

    @property
    def limpio(self) -> bool:
        return set(self.creadas) == set(self.eliminadas)


def resumen(inf: Informe) -> str:
    """Texto del registro: un error que cortó la prueba no puede leerse como «0 fallas»."""
    if inf.error:
        return f"error: {inf.error}"
    return f"{len(inf.fallas)} fallas, A4 {len(inf.a4)}"


def matriz(sesiones: dict[str, Noc]) -> list[dict[str, Any]]:
    """Cada rol contra cada acción: esperado (permitido o denegado) frente a lo obtenido."""
    filas = []
    for rol, noc in sesiones.items():
        for accion, metodo, ruta, cuerpo, permitidos in MATRIZ:
            permitido = rol in permitidos
            if permitido and ruta.endswith("/sot/refresh") and _pide_segundo_mfa(noc):
                # Sin código, el NOC responde 403 y lo cuenta como intento fallido de MFA (puede
                # bloquear la cuenta; 05/11 quedó en rojo). El permiso se da por el rol y el
                # segundo MFA se confirma en /api/auth/me, sin enviar la acción.
                filas.append(
                    {
                        "rol": rol,
                        "accion": accion,
                        "esperado": "permitido (con segundo MFA)",
                        "codigo": "no enviado",
                        "ok": True,
                    }
                )
                continue
            codigo = noc.pedir(metodo, ruta, cuerpo).status_code
            ok = codigo not in (401, 403) if permitido else codigo == 403
            filas.append(
                {
                    "rol": rol,
                    "accion": accion,
                    "esperado": "permitido" if permitido else "denegado (403)",
                    "codigo": codigo,
                    "ok": ok,
                }
            )
    return filas


def _pide_segundo_mfa(noc: Noc) -> bool:
    """True si la cuenta de la sesión tiene el segundo MFA de Actualizar SoT (``sotStepUp``)."""
    r = noc.pedir("GET", "/api/auth/me")
    return r.status_code == 200 and bool(r.json().get("sotStepUp"))


# Cuentas que no identifican a una persona: en el NOC, la acción se atribuye a la cuenta.
CUENTA_GENERICA = re.compile(
    r"^(admin\d*|administrador\d*|operador\d*|operator\d*|usuario\d*|user\d*|test\w*|"
    r"prueba\w*|demo\w*|guest|invitado|root)$",
    re.IGNORECASE,
)


def revisar_cuentas(usuarios: list[dict[str, Any]]) -> list[str]:
    """Cuentas activas genéricas, sin MFA o sin uso (las de esta prueba, gio.*, no cuentan)."""
    activas = [
        u
        for u in usuarios
        if u.get("active", True) and not str(u.get("username", "")).startswith(PREFIJO)
    ]
    notas = []
    genericas = [u["username"] for u in activas if CUENTA_GENERICA.match(str(u.get("username")))]
    if genericas:
        notas.append(
            "Cuentas genéricas activas: " + ", ".join(genericas) + ". Una acción hecha con ellas "
            "no identifica a la persona: desactivarlas o asignarlas a alguien (DSH-02)."
        )
    sin_mfa = [u["username"] for u in activas if not u.get("mfa")]
    if sin_mfa:
        notas.append("Cuentas activas sin MFA: " + ", ".join(sin_mfa) + ".")
    sin_uso = [u["username"] for u in activas if not u.get("lastLogin")]
    if sin_uso:
        notas.append("Cuentas activas que nunca han entrado: " + ", ".join(sin_uso) + ".")
    return notas


def observar_doble_mfa(admin: Noc) -> str:
    """Segundo MFA de Actualizar SoT (PR #170): el NOC lo exige solo a las cuentas con
    ``sotStepUp``. Se lee de /api/auth/me, sin intentar la acción (no deja eventos)."""
    r = admin.pedir("GET", "/api/auth/me")
    if r.status_code != 200:
        return (
            f"No se pudo leer /api/auth/me (HTTP {r.status_code}): no se verificó el segundo "
            "MFA de Actualizar SoT."
        )
    if r.json().get("sotStepUp"):
        return ""
    return (
        "Tu cuenta de administrador no tiene activado el segundo MFA para Actualizar SoT "
        "(sotStepUp): el NOC solo lo exige a las cuentas que lo tienen. Acordarlo con R3 (DSH-04)."
    )


def rollback_como(noc: Noc, equipo: str, motivo: str) -> dict[str, Any]:
    """Rollback desde el NOC con la sesión dada (A4): el mismo pedido que hace el botón."""
    dispositivos = noc.pedir("GET", "/api/devices").json()
    ids = [d["id"] for d in dispositivos if d.get("status") == "drift"]
    dispositivo = equipo if equipo in ids else next((i for i in ids if i.startswith(equipo)), "")
    if not dispositivo:
        return {"equipo": equipo, "ok": False, "detalle": "el NOC no muestra ese equipo en drift"}
    detalle = noc.pedir("GET", f"/api/devices/{dispositivo}").json()
    cuerpo = {
        "operator": "",
        "reason": motivo,
        "confirm": dispositivo,
        "expectedLastCheck": detalle.get("lastCheck"),
    }
    simulado = ""
    if dispositivo.startswith("meraki"):  # protocolo del 31/10: simular antes del PUT real
        s = noc.pedir("POST", f"/api/devices/{dispositivo}/rollback", {**cuerpo, "simulate": True})
        simulado = f"simulación HTTP {s.status_code} · "
        if s.status_code != 200:
            return {
                "equipo": dispositivo,
                "ok": False,
                "codigo": s.status_code,
                "detalle": simulado,
            }
    r = noc.pedir("POST", f"/api/devices/{dispositivo}/rollback", cuerpo)
    datos = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    return {
        "equipo": dispositivo,
        "ok": r.status_code == 200,
        "codigo": r.status_code,
        "detalle": simulado
        + str(datos.get("verificationStatus") or datos.get("status") or datos)[:200],
    }


def prueba(
    base: str,
    verificar_tls: bool,
    admin: str,
    clave: str,
    otp: str,
    durante: Callable[[dict[str, Noc]], list[dict[str, Any]]] | None = None,
    http: Callable[[], Any] | None = None,
) -> Informe:
    """Crea las cuentas de prueba, mide la matriz (y A4 si se pide) y siempre las elimina."""
    nuevo = http or requests.Session
    inf = Informe()
    adm = Noc(base, verificar_tls, nuevo())
    r = adm.entrar(admin, clave, otp)
    if r.status_code != 200:
        inf.error = f"el administrador no pudo entrar (HTTP {r.status_code})"
        return inf
    sesiones: dict[str, Noc] = {}
    try:
        for rol in ROLES_PRUEBA:
            usuario = f"{PREFIJO}{rol}"
            r = adm.pedir(
                "POST", "/api/users", {"username": usuario, "name": f"Prueba R4 {rol}", "role": rol}
            )
            if r.status_code != 201:
                raise RuntimeError(f"no se pudo crear {usuario} (HTTP {r.status_code})")
            inf.creadas.append(usuario)
            noc = Noc(base, verificar_tls, nuevo())
            entrar_por_primera_vez(noc, usuario, r.json()["tempPassword"])
            sesiones[rol] = noc
        sesiones["admin"] = adm
        inf.filas = matriz(sesiones)
        nota = observar_doble_mfa(adm)
        if nota:
            inf.observaciones.append(nota)
        r = adm.pedir("GET", "/api/users")
        if r.status_code == 200:
            inf.observaciones.extend(revisar_cuentas(r.json()))
        if durante:
            inf.a4 = durante(sesiones)
    except Exception as exc:  # noqa: BLE001 — se informa y se limpia igual
        inf.error = str(exc)
    finally:
        for usuario in inf.creadas:
            if adm.pedir("DELETE", f"/api/users/{usuario}").status_code == 204:
                inf.eliminadas.append(usuario)
        quedan = [
            u.get("username")
            for u in adm.pedir("GET", "/api/users").json()
            if str(u.get("username", "")).startswith(PREFIJO)
        ]
        if quedan:
            inf.observaciones.append(
                "Quedaron cuentas de prueba sin eliminar: " + ", ".join(quedan)
            )
        adm.pedir("POST", "/api/auth/logout")
    return inf


def revisar_certificado(base: str, http: Callable[..., Any] | None = None) -> str:
    """ "" si el NOC presenta un certificado de una CA reconocida para ``base``; si no, el motivo.

    Solo lee la página de inicio. Un fallo de TLS no corta la prueba de roles: se informa como
    falla de este control y el resto sigue sin verificar el certificado.
    """
    get = http or requests.get
    try:
        get(base + "/", timeout=15, verify=True)
        return ""
    except requests.exceptions.SSLError as exc:
        texto = str(exc)
        if "self-signed" in texto or "self signed" in texto:
            return "certificado autofirmado (no lo emitió una CA reconocida)"
        if "IP address mismatch" in texto or "doesn't match" in texto or "mismatch" in texto:
            return "el certificado no corresponde al nombre o IP con que se entra"
        if "expired" in texto:
            return "certificado vencido"
        return "el certificado no se pudo verificar: " + texto[-160:]
    except requests.RequestException as exc:
        return f"no se pudo conectar para revisar el certificado: {type(exc).__name__}"


def ip_publica(ctx: Contexto) -> str:
    """IP pública de la EC2 del entorno (el NOC se publica por HTTPS en ella); "" si no tiene."""
    cfg = ctx.config
    _, out = ejecutar(
        [
            "aws", "ec2", "describe-instances", "--instance-ids", ctx.ec2["id"],
            "--query", "Reservations[0].Instances[0].PublicIpAddress", "--output", "text",
            "--profile", cfg["perfil_aws"], "--region", cfg["region"],
        ],
        timeout=60,
    )  # fmt: skip
    return out.strip() if out.strip() not in ("", "None") else ""


def dominio_noc(ctx: Contexto) -> str:
    """Nombre del NOC del entorno (``ec2.<entorno>.noc_dominio`` en la configuración); "" si no hay.

    Va por entorno: un certificado de una CA reconocida se emite para un nombre (DSH-06), y el
    nombre de PRD no debe usarse nunca en QA.
    """
    return str(ctx.ec2.get("noc_dominio") or "").strip().lower()


def resolver_ip(nombre: str) -> set[str]:
    """IPv4 a las que resuelve ``nombre`` (conjunto vacío si no resuelve)."""
    import socket

    try:
        return {str(info[4][0]) for info in socket.getaddrinfo(nombre, 443, socket.AF_INET)}
    except OSError:
        return set()


def host_noc(
    ctx: Contexto,
    ip_de: Callable[[Contexto], str] | None = None,
    resolver: Callable[[str], set[str]] | None = None,
) -> tuple[str, str]:
    """Host por el que se entra al NOC del entorno y una nota de cómo se eligió.

    Con nombre configurado, se usa solo si resuelve a la IP pública de la EC2 de ese entorno (así
    un nombre mal escrito o desactualizado nunca lleva al NOC de otro entorno). Sin nombre, o si
    no coincide, se entra por la IP pública. Devuelve ("", motivo) si la EC2 no tiene IP pública.
    """
    ip = (ip_de or ip_publica)(ctx)
    if not ip:
        return "", "la EC2 no tiene IP pública"
    nombre = dominio_noc(ctx)
    if not nombre:
        return ip, "por IP pública"
    ips = (resolver or resolver_ip)(nombre)
    if ip in ips:
        return nombre, f"por nombre ({nombre})"
    return ip, f"por IP pública: {nombre} no apunta a la EC2 de {ctx.entorno}"


def correr_a4(
    sesiones: dict[str, Noc],
    ssm: Ssm,
    cliente: Any,
    red: str,
    aviso: Callable[[str], None] = lambda texto: None,
    acceso: drift.Acceso | None = None,
) -> list[dict[str, Any]]:
    """A4: inyecta el drift L2 y el L7 del catálogo; cuando el NOC lo muestra, el operador de
    prueba aplica el Rollback por la API (como el botón). Al final la consola revierte igual.

    Con ``acceso``, el drift del lab entra con el login RADIUS personal: el NOC lo atribuye a la
    persona (sin él quedaba «sin usuario», visto el 05/11 en acc2).
    """
    catalogo = {e["id"]: e for e in drift.cargar()}
    salida: list[dict[str, Any]] = []
    for eid in A4_ESCENARIOS:
        e = catalogo[eid]

        def pausa(r: drift.Resultado, e: dict[str, Any] = e) -> None:
            if r.obtenido == "drift":
                res = rollback_como(
                    sesiones["operador"], e["equipo"], f"Prueba A4 de R4 ({e['id']}) como operador"
                )
                salida.append({**res, "escenario": e["id"]})
            else:
                salida.append(
                    {"escenario": e["id"], "equipo": e["equipo"], "ok": False,
                     "detalle": f"el NOC no mostró drift ({r.obtenido or '—'})"}
                )  # fmt: skip

        aviso(f"{eid} {e['equipo']}: {e['titulo']}")
        if e["tipo"] == "meraki":
            if cliente is None:
                salida.append(
                    {"escenario": eid, "equipo": e["equipo"], "ok": False,
                     "detalle": "sin MERAKI_API_KEY"}
                )  # fmt: skip
                continue
            r = drift.correr_meraki(e, cliente, red, ssm, pausa)
        else:
            r = drift.correr_lab(e, ssm, pausa, acceso=acceso)
        aviso(f"{eid}: {r.veredicto} · restaurado: {'sí' if r.restaurado else 'NO'}")
    return salida


def guardar(
    inf: Informe,
    entorno: str,
    ahora: datetime | None = None,
    eventos: list[dict[str, str]] | None = None,
) -> Path:
    """Informe en Markdown fuera de Git (sin claves, códigos ni IP)."""
    ahora = ahora or datetime.now()
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / f"roles_noc_{entorno}_{ahora:%Y-%m-%d_%H%M}.md"
    lineas = [
        f"# Prueba de roles del NOC — {entorno} ({ahora:%Y-%m-%d %H:%M})",
        "",
        "Consola R4, opción 10 (DSH-01 y A4). Cuentas de prueba temporales creadas por el "
        "administrador y eliminadas al terminar. Sin claves, códigos ni IP.",
        "",
        "| Rol | Acción | Esperado | HTTP | Resultado |",
        "|---|---|---|---|---|",
    ]
    lineas += [
        f"| {f['rol']} | {f['accion']} | {f['esperado']} | {f['codigo']} | "
        f"{'✅' if f['ok'] else '❌'} |"
        for f in inf.filas
    ]
    if inf.a4:
        lineas += ["", "## A4: Rollback desde el NOC como operador", ""]
        lineas += [
            f"- {a.get('escenario', '')} {a['equipo']}: {'✅' if a['ok'] else '❌'} {a['detalle']}"
            for a in inf.a4
        ]
    lineas += ["", "## Observaciones", ""] + [f"- {o}" for o in inf.observaciones or ["Ninguna."]]
    lineas += [
        "",
        f"Cuentas creadas: {', '.join(inf.creadas) or '—'} · eliminadas: "
        f"{', '.join(inf.eliminadas) or '—'}" + ("" if inf.limpio else " · ⚠️ revisar a mano"),
    ]
    if inf.error:
        lineas.append(f"\n**Error:** {inf.error}")
    if eventos is not None:
        lineas += ["", *drift.tabla_eventos_noc(eventos)]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta
