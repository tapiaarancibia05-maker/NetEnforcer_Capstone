"""D3: cambio al MX de respaldo y vuelta, con un Meraki simulado (nunca toca el MX real)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from consola_r4 import failover
from consola_r4.nucleo import GuardaError
from web import acciones, tareas

CONFIG = {
    "perfil_aws": "r4-giovanni",
    "usuario_iam": "Giovanni",
    "region": "us-east-1",
    "rama": "r4/giovanni",
    "buzon": "09_Planificacion/Mensajes_Equipo/Giovanni_R4.md",
    "ec2": {"QA": {"nombre": "sandbox", "id": "i-qa"}, "PRD": {"nombre": "lab", "id": "i-prd"}},
    "meraki": {"org_id": "1", "red_id": "L_1", "org_nombre": "o", "red_nombre": "r"},
}
P, S = "MX-P", "MX-S"


class MerakiFalso:
    """Par de MX en warm spare: cada swap intercambia los roles; `fallar_en` simula un error."""

    def __init__(self, en_linea: bool = True, fallar_en: int | None = None) -> None:
        self.primario, self.respaldo = P, S
        self.en_linea = en_linea
        self.swaps = 0
        self.fallar_en = fallar_en

    def get(self, ruta: str) -> Any:
        if ruta.endswith("/appliance/warmSpare"):
            return {"enabled": True, "primarySerial": self.primario, "spareSerial": self.respaldo}
        if "uplink/statuses" in ruta:
            return [
                {
                    "serial": s,
                    "highAvailability": {"enabled": True, "role": rol},
                    "uplinks": [{"interface": "wan1", "status": "active"}],
                }
                for s, rol in ((self.primario, "primary"), (self.respaldo, "spare"))
            ]
        if "devices/statuses" in ruta:
            estado = "online" if self.en_linea else "offline"
            return [
                {"serial": P, "name": "MX100_PRIMARIO", "status": estado},
                {"serial": S, "name": "MX100_RESPALDO", "status": "online"},
            ]
        raise AssertionError(ruta)

    def post(self, ruta: str, cuerpo: Any) -> Any:
        assert ruta == "/networks/L_1/appliance/warmSpare/swap"
        self.swaps += 1
        if self.fallar_en == self.swaps:
            raise RuntimeError("Meraki HTTP 500")
        self.primario, self.respaldo = self.respaldo, self.primario
        return {}


# ------------------------------------------------------------------ módulo


def test_leer_estado_y_principal_listo():
    e = failover.leer_estado(MerakiFalso(), "1", "L_1")  # type: ignore[arg-type]
    assert (e.primario, e.respaldo) == (P, S) and e.roles == {P: "primary", S: "spare"}
    assert e.principal_listo(P) and not e.principal_listo(S)
    assert "MX100_PRIMARIO" in e.resumen()


def test_principal_no_listo_si_un_mx_esta_fuera_de_linea():
    e = failover.leer_estado(MerakiFalso(en_linea=False), "1", "L_1")  # type: ignore[arg-type]
    assert not e.principal_listo(P)


def test_esperar_principal_mide_y_respeta_el_limite():
    m = MerakiFalso()
    reloj = iter(range(0, 10_000, 10))

    def leer() -> failover.EstadoHA:
        return failover.leer_estado(m, "1", "L_1")  # type: ignore[arg-type]

    listo, seg, _ = failover.esperar_principal(
        leer, S, limite_s=30, reloj=lambda: next(reloj), dormir=lambda s: None
    )
    assert not listo and seg > 30  # nunca cambió: se agota el tiempo
    m.post("/networks/L_1/appliance/warmSpare/swap", {})
    listo, _, _ = failover.esperar_principal(leer, S, reloj=lambda: 0, dormir=lambda s: None)
    assert listo


def test_script_tunel_solo_lee():
    s = failover.script_tunel(60, ya_s=15)
    assert "'swanctl', '--list-sas', '--ike', 'meraki-mx'" in s and "TUNEL=" in s
    assert "--initiate" not in s and "restart" not in s
    assert "time.time() - T0 + 15" in s and "def evaluar_sas" in s


def _sa(hace_s: int, paquetes_in: int, hijo: bool = True) -> str:
    sa = (
        "meraki-mx: #4, ESTABLISHED, IKEv2, 1a2b_i* 3c4d_r\n"
        "  local  'lab' @ 10.0.0.1[4500]\n"
        "  remote 'mx' @ 192.0.2.1[4500]\n"
        "  AES_CBC-256/HMAC_SHA2_256_128/PRF_HMAC_SHA2_256/MODP_2048\n"
        f"  established {hace_s}s ago, rekeying in 13000s\n"
    )
    if hijo:
        sa += (
            "  meraki-mx: #9, reqid 1, INSTALLED, TUNNEL-in-UDP, ESP:AES_CBC-256\n"
            f"    installed {hace_s}s ago, rekeying in 3000s, expires in 3600s\n"
            f"    in  c1a2b3c4,   {paquetes_in * 84} bytes,    {paquetes_in} packets,     2s ago\n"
            "    out c5d6e7f8,   840 bytes,    10 packets,     1s ago\n"
        )
    return sa


def test_evaluar_sas_no_cuenta_la_sesion_de_antes_del_cambio():
    # H7 de la D3: la sesión vieja sigue listada como ESTABLISHED justo después del cambio.
    assert failover.evaluar_sas(_sa(hace_s=900, paquetes_in=50), desde_s=20) == "down"


def test_evaluar_sas_sesion_nueva_con_datos():
    assert failover.evaluar_sas(_sa(hace_s=12, paquetes_in=5), desde_s=20) == "up"


def test_evaluar_sas_sesion_nueva_sin_datos_o_sin_hijo():
    # Hallazgo de la #236: el túnel negociaba pero no pasaban datos.
    assert failover.evaluar_sas(_sa(hace_s=12, paquetes_in=0), desde_s=20) == "sin_datos"
    assert failover.evaluar_sas(_sa(hace_s=12, paquetes_in=0, hijo=False), 20) == "down"


def test_evaluar_sas_elige_la_nueva_entre_varias():
    texto = _sa(hace_s=900, paquetes_in=50) + _sa(hace_s=8, paquetes_in=3)
    assert failover.evaluar_sas(texto, desde_s=20) == "up"
    assert failover.evaluar_sas("", desde_s=20) == "down"


# ------------------------------------------------------------------ plan de la consola


@pytest.fixture
def sesion(monkeypatch, tmp_path: Path):
    s = acciones.Sesion(dict(CONFIG))
    s.arn = "arn:aws:iam::1:user/Giovanni"
    s.entorno = "PRD"
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "running")
    monkeypatch.setattr(acciones, "registrar", lambda *a, **k: None)
    monkeypatch.setattr(acciones, "_revisar_restos", lambda t, s: {"limpio": True})
    monkeypatch.setattr(
        acciones.preauditoria,
        "ssm_ejecutar",
        lambda ctx, script, intentos, comentario, detener=None: (
            "Success",
            "TUNEL=up\nSEGUNDOS=40\n",
            "",
        ),
    )
    monkeypatch.setattr(failover, "RESULTADOS", tmp_path)
    # La pausa para mirar el NOC no espera en las pruebas (sí respeta «Detener»).
    monkeypatch.setattr(
        tareas.Tarea, "pausa", lambda self, texto, segundos_max=0: self.revisar_cancelacion()
    )
    return s


def _plan(sesion, monkeypatch, meraki: MerakiFalso):
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: meraki)
    return acciones.plan_d3(sesion, True)


def test_d3_exige_a_isidora_disponible(sesion):
    with pytest.raises(GuardaError, match="Isidora"):
        acciones.plan_d3(sesion, False)


def test_d3_no_parte_si_el_par_no_esta_sano(sesion, monkeypatch):
    with pytest.raises(GuardaError, match="no está sano"):
        _plan(sesion, monkeypatch, MerakiFalso(en_linea=False))


def test_d3_pide_escribir_d3(sesion, monkeypatch):
    assert _plan(sesion, monkeypatch, MerakiFalso()).palabra == "D3"


def test_d3_ida_y_vuelta(sesion, monkeypatch):
    m = MerakiFalso()
    plan = _plan(sesion, monkeypatch, m)
    t = tareas.Tarea("d3", "D3")
    t.continuar()  # la pausa no espera
    r = plan.ejecutar(t)
    assert r["veredicto"] == "OK" and m.swaps == 2 and m.primario == P
    assert [c["nombre"] for c in r["cambios"]] == ["ida", "vuelta"]
    assert r["cambios"][0]["tunel"] == "up" and r["cambios"][0]["tunel_s"] == 40


def test_d3_vuelve_al_principal_aunque_se_pulse_detener(sesion, monkeypatch):
    m = MerakiFalso()
    plan = _plan(sesion, monkeypatch, m)
    t = tareas.Tarea("d3", "D3")
    t.cancelar()  # Detener antes de la pausa: la vuelta corre igual
    r = plan.ejecutar(t)
    assert m.primario == P and r["veredicto"] in ("OK", "SIN CONMUTACIÓN")


def test_d3_falla_si_no_puede_volver(sesion, monkeypatch):
    m = MerakiFalso(fallar_en=2)  # el segundo swap (la vuelta) falla
    plan = _plan(sesion, monkeypatch, m)
    t = tareas.Tarea("d3", "D3")
    t.continuar()
    with pytest.raises(RuntimeError, match="Isidora"):
        plan.ejecutar(t)
    assert m.primario == S  # quedó en el respaldo: hay que revisarlo en el DC


# ------------------------------------------------------------------ etiqueta de la prueba de roles


class _Informe:
    def __init__(self, error: str = "", fallas: int = 0, limpio: bool = True) -> None:
        self.error, self.fallas, self.limpio = error, fallas, limpio


def test_etiqueta_roles_certificado_no_es_falla():
    assert acciones.etiqueta_roles(_Informe(), "") == "verificada"
    assert acciones.etiqueta_roles(_Informe(), "autofirmado") == "verificada · certificado sin CA"


def test_etiqueta_roles_falla_por_permisos_error_o_cuentas():
    assert acciones.etiqueta_roles(_Informe(fallas=1), "") == "falla"
    assert acciones.etiqueta_roles(_Informe(error="x"), "autofirmado") == "falla"
    assert acciones.etiqueta_roles(_Informe(limpio=False), "") == "falla"
