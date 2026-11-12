"""Prueba de roles del NOC (opción 10) contra un NOC simulado con las reglas de la API real."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from consola_r4 import roles

SECRETO_ADMIN = "JBSWY3DPEHPK3PXP"  # pragma: allowlist secret (base32 de ejemplo, no es real)
PERMISOS = {  # dashboard/auth/routes.py
    "lector": {"ver"},
    "auditor": {"ver", "revisar", "exportar"},
    "operador": {"ver", "revisar", "exportar", "acciones"},
    "admin": {"ver", "revisar", "exportar", "acciones", "sot", "usuarios"},
}


class Resp:
    def __init__(self, codigo: int, datos: Any = None) -> None:
        self.status_code = codigo
        self._datos = datos if datos is not None else {}
        self.headers = {"content-type": "application/json"}
        self.text = str(self._datos)

    def json(self) -> Any:
        return self._datos


class NocFalso:
    """Estado compartido del servidor: usuarios, secretos MFA y equipos."""

    def __init__(self, sot_pide_mfa: bool = False, falla_al_crear: str = "") -> None:
        self.usuarios: dict[str, dict[str, Any]] = {
            "giovanni": {"rol": "admin", "clave": "k", "secreto": SECRETO_ADMIN, "temp": False}
        }
        self.sot_pide_mfa = sot_pide_mfa
        self.falla_al_crear = falla_al_crear
        self.rollbacks: list[dict[str, Any]] = []
        self.sot_refresh: list[str] = []
        self.dispositivos = [{"id": "acc2", "status": "drift", "lastCheck": "t1"}]

    def sesion(self) -> SesionFalsa:
        return SesionFalsa(self)


class SesionFalsa:
    def __init__(self, srv: NocFalso) -> None:
        self.srv = srv
        self.usuario = ""

    def request(
        self, metodo: str, url: str, json: Any = None, headers: Any = None, **_: Any
    ) -> Resp:
        assert headers == roles.CABECERA
        ruta = url.split("://", 1)[1].split("/", 1)[1]
        ruta = "/" + ruta
        srv, cuerpo = self.srv, json or {}
        if ruta == "/api/auth/login":
            u = srv.usuarios.get(cuerpo["username"])
            if not u or u["clave"] != cuerpo["password"]:
                return Resp(401)
            if not cuerpo.get("otp"):
                u.setdefault("secreto", "JBSWY3DPEHPK3PXQ")
                return Resp(
                    401, {"mfaRequired": True, "mfaEnroll": True, "mfaSecret": u["secreto"]}
                )
            if cuerpo["otp"] != roles.totp(u["secreto"]):
                return Resp(401)
            self.usuario = cuerpo["username"]
            return Resp(200)
        if not self.usuario:
            return Resp(401)
        u = srv.usuarios[self.usuario]
        if ruta == "/api/auth/password":
            u["clave"], u["temp"] = cuerpo["newPassword"], False
            return Resp(204)
        if ruta == "/api/auth/logout":
            return Resp(204)
        if u["temp"]:
            return Resp(403)
        permisos = PERMISOS[u["rol"]]
        if ruta == "/api/auth/me":
            sot_step_up = u["rol"] == "admin" and srv.sot_pide_mfa
            return Resp(200, {"username": self.usuario, "sotStepUp": sot_step_up})
        if ruta.startswith("/api/users"):
            if "usuarios" not in permisos:
                return Resp(403)
            if metodo == "GET":
                # Como el NOC real: activa, con MFA y último ingreso (sin hash ni secreto).
                return Resp(
                    200,
                    [
                        {"username": n, "active": True, "mfa": True, "lastLogin": "2026-11-04"}
                        for n in srv.usuarios
                    ],
                )
            if metodo == "DELETE":
                srv.usuarios.pop(ruta.rsplit("/", 1)[1], None)
                return Resp(204)
            if cuerpo["username"] == "x" or cuerpo["username"] == srv.falla_al_crear:
                return Resp(400)
            srv.usuarios[cuerpo["username"]] = {"rol": cuerpo["role"], "clave": "tmp", "temp": True}
            return Resp(201, {"tempPassword": "tmp"})  # pragma: allowlist secret
        if ruta == "/api/auth/mfa-switch":
            return Resp(400) if "usuarios" in permisos else Resp(403)
        if ruta.endswith("/rollback"):
            if "acciones" not in permisos:
                return Resp(403)
            if cuerpo.get("confirm") != ruta.split("/")[3]:
                return Resp(400)
            srv.rollbacks.append({"por": self.usuario, **cuerpo})
            return Resp(200, {"verificationStatus": "sync"})
        if ruta.endswith("/sot/refresh"):
            if "sot" not in permisos:
                return Resp(403)
            srv.sot_refresh.append(self.usuario)
            if srv.sot_pide_mfa and not cuerpo.get("otp"):
                # Como verify_step_up: 403 y un intento fallido más para el bloqueo.
                return Resp(403, {"detail": "Código MFA incorrecto o ya usado"})
            return Resp(400, {"detail": "x"})
        # Permisos de la PR #170 (dashboard/auth/routes.py, _RULES).
        if ruta.endswith("/review"):
            return Resp(200, {"updated": 0}) if "revisar" in permisos else Resp(403)
        if ruta.endswith("/evidence"):
            return Resp(200, "") if "exportar" in permisos else Resp(403)
        if ruta.endswith("/sot-request"):
            return Resp(400) if "acciones" in permisos else Resp(403)
        if ruta.startswith("/api/sot-requests/") and ruta.endswith("/reject"):
            return Resp(404) if "sot" in permisos else Resp(403)
        if ruta == "/api/devices":
            return Resp(200, srv.dispositivos)
        if ruta.startswith("/api/devices/"):
            return Resp(200, srv.dispositivos[0])
        return Resp(404)


def _prueba(srv: NocFalso, **kw: Any) -> roles.Informe:
    otp = roles.totp(srv.usuarios["giovanni"]["secreto"])
    return roles.prueba("https://noc", False, "giovanni", "k", otp, http=srv.sesion, **kw)


def test_totp_vector_rfc6238() -> None:
    # RFC 6238, anexo B (SHA-1, T = 59 s): 94287082 en 8 dígitos.
    assert roles.totp("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 59, digitos=8) == "94287082"


def test_matriz_completa_y_cuentas_eliminadas() -> None:
    srv = NocFalso()
    inf = _prueba(srv)
    assert not inf.error and not inf.fallas
    assert len(inf.filas) == len(roles.MATRIZ) * 4
    assert inf.creadas == ["gio.lector", "gio.auditor", "gio.operador"] and inf.limpio
    assert set(srv.usuarios) == {"giovanni"}  # ninguna cuenta de prueba queda viva
    assert any("no tiene activado el segundo MFA" in o for o in inf.observaciones)
    # La revisión del segundo MFA lee /api/auth/me: solo la fila de la matriz toca sot/refresh.
    assert srv.sot_refresh == ["giovanni"]


def test_matriz_separa_lector_de_auditor() -> None:
    inf = _prueba(NocFalso())
    por = {(f["rol"], f["accion"]): f for f in inf.filas}
    for accion in ("Marcar revisado", "Exportar evidencia"):
        assert por[("lector", accion)]["esperado"] == "denegado (403)"
        assert por[("auditor", accion)]["esperado"] == "permitido"
    assert por[("auditor", "Solicitar Actualizar SoT")]["esperado"] == "denegado (403)"
    assert por[("operador", "Solicitar Actualizar SoT")]["esperado"] == "permitido"
    assert por[("operador", "Rechazar solicitud")]["esperado"] == "denegado (403)"
    assert por[("admin", "Rechazar solicitud")]["ok"]
    assert all(f["ok"] for f in inf.filas)


def test_detecta_permiso_de_mas() -> None:
    """Si el NOC dejara exportar al lector, la matriz lo marca como falla."""
    srv = NocFalso()
    PERMISOS["lector"].add("exportar")
    try:
        inf = _prueba(srv)
    finally:
        PERMISOS["lector"].discard("exportar")
    assert [(f["rol"], f["accion"]) for f in inf.fallas] == [("lector", "Exportar evidencia")]


def test_sin_observacion_si_actualizar_sot_pide_mfa() -> None:
    assert not _prueba(NocFalso(sot_pide_mfa=True)).observaciones


def test_un_permiso_de_mas_se_reporta_como_falla(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(PERMISOS, "lector", {"ver", "acciones"})
    fallas = _prueba(NocFalso()).fallas
    # «acciones» cubre Rollback y, desde la PR #170, Solicitar Actualizar SoT.
    assert [(f["rol"], f["accion"]) for f in fallas] == [
        ("lector", "Rollback"),
        ("lector", "Solicitar Actualizar SoT"),
    ]


def test_si_falla_a_mitad_se_eliminan_las_ya_creadas() -> None:
    srv = NocFalso(falla_al_crear="gio.operador")
    inf = _prueba(srv)
    assert "gio.operador" in inf.error and not inf.filas
    assert inf.eliminadas == ["gio.lector", "gio.auditor"] and set(srv.usuarios) == {"giovanni"}


def test_admin_con_codigo_malo_no_crea_nada() -> None:
    srv = NocFalso()
    inf = roles.prueba("https://noc", False, "giovanni", "k", "000000", http=srv.sesion)
    assert "no pudo entrar" in inf.error and not inf.creadas
    assert roles.resumen(inf).startswith("error: ")  # el registro no dice «0 fallas»


def test_resumen_sin_error_cuenta_fallas() -> None:
    assert roles.resumen(roles.Informe()) == "0 fallas, A4 0"


def test_a4_rollback_como_operador_queda_a_su_nombre() -> None:
    srv = NocFalso()

    def a4(sesiones: dict[str, roles.Noc]) -> list[dict[str, Any]]:
        return [roles.rollback_como(sesiones["operador"], "acc2", "Prueba A4 de R4 como operador")]

    inf = _prueba(srv, durante=a4)
    assert inf.a4 == [{"equipo": "acc2", "ok": True, "codigo": 200, "detalle": "sync"}]
    assert srv.rollbacks[0]["por"] == "gio.operador" and srv.rollbacks[0]["confirm"] == "acc2"


def test_informe_sin_claves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(roles, "SALIDA", tmp_path)
    inf = _prueba(NocFalso())
    texto = roles.guardar(inf, "QA").read_text(encoding="utf-8")
    assert "| lector | Rollback | denegado (403) | 403 | ✅ |" in texto
    assert SECRETO_ADMIN not in texto and "tmp" not in texto


# --- Consola web (pestaña 10) ------------------------------------------------------------


def _sesion_web(monkeypatch: pytest.MonkeyPatch, entorno: str = "QA") -> Any:
    from web import acciones

    config = {
        "perfil_aws": "r4-giovanni",
        "region": "us-east-1",
        "ec2": {"QA": {"nombre": "sandbox", "id": "i-qa"}, "PRD": {"nombre": "lab", "id": "i-p"}},
        "meraki": {"org_id": "1", "red_id": "L_1"},
    }
    sesion = acciones.Sesion(config)
    sesion.entorno = entorno
    monkeypatch.setattr(sesion, "requiere_aws", lambda: None)
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "running")
    return sesion


def test_plan_web_no_devuelve_la_clave_ni_el_codigo(monkeypatch: pytest.MonkeyPatch) -> None:
    from web import acciones

    plan = acciones.plan_roles(
        _sesion_web(monkeypatch), "giovanni", "S3cr3t0!", "123456", True, False
    )
    vista = str(plan.vista())
    assert "S3cr3t0!" not in vista and "123456" not in vista
    assert plan.palabra == "CONFIRMO" and any("A4" in x for x in plan.resumen)
    plan_prd = acciones.plan_roles(
        _sesion_web(monkeypatch, "PRD"), "giovanni", "k", "123456", False, True
    )
    assert plan_prd.palabra == "PRD"


def test_plan_web_exige_datos_completos(monkeypatch: pytest.MonkeyPatch) -> None:
    from consola_r4.nucleo import GuardaError
    from web import acciones

    with pytest.raises(GuardaError, match="6 dígitos"):
        acciones.plan_roles(_sesion_web(monkeypatch), "giovanni", "k", "12ab", False, False)


def test_plan_web_corre_y_usa_los_secretos_una_sola_vez(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from web import acciones
    from web.tareas import Tarea

    srv = NocFalso()
    otp = roles.totp(srv.usuarios["giovanni"]["secreto"])
    monkeypatch.setattr(roles, "ip_publica", lambda ctx: "203.0.113.10")
    monkeypatch.setattr(roles, "SALIDA", tmp_path)
    real = roles.prueba
    monkeypatch.setattr(roles, "prueba", lambda *a, **k: real(*a, **{**k, "http": srv.sesion}))
    plan = acciones.plan_roles(_sesion_web(monkeypatch), "giovanni", "k", otp, False, False)
    t = Tarea("roles", plan.titulo)
    r = plan.ejecutar(t)
    assert (
        t.etiqueta == "verificada" and not r["error"] and len(r["filas"]) == len(roles.MATRIZ) * 4
    )
    assert r["creadas"] == r["eliminadas"] and "203.0.113.10" not in str(r)
    with pytest.raises(KeyError):  # la clave y el código ya no existen en el plan
        plan.ejecutar(Tarea("roles", plan.titulo))


def test_revisar_cuentas_marca_genericas_sin_mfa_y_sin_uso():
    from consola_r4 import roles

    usuarios = [
        {"username": "admin", "mfa": True, "active": True, "lastLogin": "2026-11-04T10:00:00"},
        {"username": "usuario1", "mfa": False, "active": True, "lastLogin": None},
        {"username": "giovanni", "mfa": True, "active": True, "lastLogin": "2026-11-04T10:00:00"},
        {"username": "usuario9", "mfa": False, "active": False, "lastLogin": None},  # inactiva
        {"username": "gio.lector", "mfa": False, "active": True, "lastLogin": None},  # la prueba
    ]
    notas = roles.revisar_cuentas(usuarios)
    assert any("genéricas activas: admin, usuario1" in n for n in notas)
    assert any("sin MFA: usuario1." in n for n in notas)
    assert any("nunca han entrado: usuario1." in n for n in notas)
    assert roles.revisar_cuentas([usuarios[2]]) == []


def test_las_sondas_llevan_el_motivo_de_la_prueba_r4() -> None:
    srv = NocFalso()
    _prueba(srv)
    cuerpos = [c for c in roles.MATRIZ if c[3] is roles.SONDA]
    assert cuerpos and all(c[3]["reason"] == roles.MOTIVO_SONDA for c in cuerpos)
    assert len(roles.MOTIVO_SONDA) >= 10  # el NOC exige notas de al menos 10 caracteres


def test_revisar_certificado_no_corta_y_explica_el_motivo():
    import requests

    def autofirmado(*a, **k):
        raise requests.exceptions.SSLError("certificate verify failed: self-signed certificate")

    def nombre_distinto(*a, **k):
        raise requests.exceptions.SSLError("certificate verify failed: IP address mismatch")

    assert roles.revisar_certificado("https://x", autofirmado).startswith("certificado autofirmado")
    assert "no corresponde" in roles.revisar_certificado("https://x", nombre_distinto)
    assert roles.revisar_certificado("https://x", lambda *a, **k: None) == ""


def test_actualizar_sot_con_segundo_mfa_no_gasta_un_intento() -> None:
    """05/11 PRD: el admin con segundo MFA recibía 403 y cada corrida sumaba un MFA erróneo."""
    srv = NocFalso(sot_pide_mfa=True)
    inf = _prueba(srv)
    fila = next(f for f in inf.filas if (f["rol"], f["accion"]) == ("admin", "Actualizar SoT"))
    assert fila["ok"] and fila["esperado"] == "permitido (con segundo MFA)"
    assert srv.sot_refresh == []  # no se envió la acción sin código
    assert not inf.fallas
    # Los demás roles siguen probándose de verdad (403 por rol, no por MFA).
    otros = [f for f in inf.filas if f["accion"] == "Actualizar SoT" and f["rol"] != "admin"]
    assert otros and all(f["codigo"] == 403 and f["ok"] for f in otros)


def _ctx(entorno: str, dominio: str = "") -> Any:
    from consola_r4.nucleo import Contexto

    ec2 = {"QA": {"id": "i-qa"}, "PRD": {"id": "i-prd"}}
    if dominio:
        ec2["PRD"]["noc_dominio"] = dominio
    return Contexto(entorno, {"ec2": ec2})


def test_host_noc_entra_por_el_nombre_si_apunta_a_la_ec2() -> None:
    ctx = _ctx("PRD", " NOC.Ejemplo.org ")
    host, como = roles.host_noc(ctx, lambda c: "203.0.113.10", lambda n: {"203.0.113.10"})
    assert host == "noc.ejemplo.org" and "por nombre" in como


def test_host_noc_vuelve_a_la_ip_si_el_nombre_no_apunta_a_la_ec2() -> None:
    ctx = _ctx("PRD", "noc.ejemplo.org")
    host, como = roles.host_noc(ctx, lambda c: "203.0.113.10", lambda n: {"198.51.100.7"})
    assert host == "203.0.113.10" and "no apunta" in como


def test_host_noc_nunca_usa_el_nombre_de_prd_en_qa() -> None:
    ctx = _ctx("QA", "noc.ejemplo.org")
    resolvio: list[str] = []
    host, como = roles.host_noc(
        ctx, lambda c: "203.0.113.20", lambda n: resolvio.append(n) or {"203.0.113.20"}
    )
    assert roles.dominio_noc(ctx) == "" and host == "203.0.113.20" and not resolvio


def test_host_noc_sin_ip_publica() -> None:
    host, como = roles.host_noc(_ctx("PRD", "noc.ejemplo.org"), lambda c: "", lambda n: set())
    assert host == "" and "IP pública" in como


def test_plan_web_con_nombre_verifica_el_certificado(monkeypatch: pytest.MonkeyPatch) -> None:
    from web import acciones

    sesion = _sesion_web(monkeypatch, "PRD")
    sesion.ctx.config["ec2"]["PRD"]["noc_dominio"] = "noc.ejemplo.org"
    plan = acciones.plan_roles(sesion, "giovanni", "k", "123456", False, False)
    texto = " ".join(plan.resumen)
    assert "noc.ejemplo.org" in texto and "CA reconocida" in texto
