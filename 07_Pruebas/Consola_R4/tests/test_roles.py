"""Prueba de roles del NOC (opción 10) contra un NOC simulado con las reglas de la API real."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from consola_r4 import roles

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
            "giovanni": {"rol": "admin", "clave": "k", "secreto": "JBSWY3DPEHPK3PXP", "temp": False}
        }
        self.sot_pide_mfa = sot_pide_mfa
        self.falla_al_crear = falla_al_crear
        self.rollbacks: list[dict[str, Any]] = []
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
        if ruta.startswith("/api/users"):
            if "usuarios" not in permisos:
                return Resp(403)
            if metodo == "GET":
                return Resp(200, [{"username": n} for n in srv.usuarios])
            if metodo == "DELETE":
                srv.usuarios.pop(ruta.rsplit("/", 1)[1], None)
                return Resp(204)
            if cuerpo["username"] == "x" or cuerpo["username"] == srv.falla_al_crear:
                return Resp(400)
            srv.usuarios[cuerpo["username"]] = {"rol": cuerpo["role"], "clave": "tmp", "temp": True}
            return Resp(201, {"tempPassword": "tmp"})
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
            return Resp(400, {"detail": "pide otp"} if srv.sot_pide_mfa else {"detail": "x"})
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
    assert any("no pide un segundo MFA" in o for o in inf.observaciones)


def test_sin_observacion_si_actualizar_sot_pide_mfa() -> None:
    assert not _prueba(NocFalso(sot_pide_mfa=True)).observaciones


def test_un_permiso_de_mas_se_reporta_como_falla(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(PERMISOS, "lector", {"ver", "acciones"})
    fallas = _prueba(NocFalso()).fallas
    assert [(f["rol"], f["accion"]) for f in fallas] == [("lector", "Rollback")]


def test_si_falla_a_mitad_se_eliminan_las_ya_creadas() -> None:
    srv = NocFalso(falla_al_crear="gio.operador")
    inf = _prueba(srv)
    assert "gio.operador" in inf.error and not inf.filas
    assert inf.eliminadas == ["gio.lector", "gio.auditor"] and set(srv.usuarios) == {"giovanni"}


def test_admin_con_codigo_malo_no_crea_nada() -> None:
    srv = NocFalso()
    inf = roles.prueba("https://noc", False, "giovanni", "k", "000000", http=srv.sesion)
    assert "no pudo entrar" in inf.error and not inf.creadas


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
    assert "JBSWY3DP" not in texto and "tmp" not in texto
