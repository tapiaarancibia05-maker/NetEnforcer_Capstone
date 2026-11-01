"""Paso QA→PRD (01-11-2026): línea base y reversión también corren en PRD, con la palabra PRD."""

from __future__ import annotations

import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from consola_r4 import linea_base, nucleo
from consola_r4.nucleo import GuardaError
from web import acciones, historial

CONFIG = {
    "perfil_aws": "r4-giovanni",
    "usuario_iam": "Giovanni",
    "region": "us-east-1",
    "rama": "r4/giovanni",
    "buzon": "09_Planificacion/Mensajes_Equipo/Giovanni_R4.md",
    "ec2": {"QA": {"nombre": "sandbox", "id": "i-qa"}, "PRD": {"nombre": "lab", "id": "i-prd"}},
    "meraki": {"org_id": "1", "red_id": "L_1", "org_nombre": "o", "red_nombre": "r"},
}
FALLA_FW = {
    "id": "F1",
    "control": "FORWARD en DROP",
    "nivel": "N",
    "cumple": False,
    "verificacion": "fw_forward_drop",
    "evidencia": "fallan: fw1",
    "equipos": ["fw1"],
}


def _sesion(entorno: str, medido_en: str | None) -> acciones.Sesion:
    sesion = acciones.Sesion(dict(CONFIG))
    sesion.entorno = entorno
    if medido_en:
        sesion.medicion_lab = {
            "filas": [FALLA_FW],
            "con_ec2": True,
            "fecha": "2026-11-01T18:00:00",
            "entorno": medido_en,
        }
    return sesion


def test_la_sot_se_lee_en_la_ec2_y_no_se_asume() -> None:
    s = linea_base.script_firewalls(["fw1"])
    assert "systemctl show netenforcer-lab-boot -p Environment" in s
    assert linea_base.SOT_FRR_POR_DEFECTO in s  # lo que usaría el despliegue sin SOT_FRR
    assert 'echo "FALTA=$SOT/fw"; exit 3' in s  # sin la SoT de la topología no aplica nada
    assert "SOT=/opt/netenforcer/lab/propuesta_ha" not in s  # ya no queda fija la de QA


def test_solo_los_scripts_que_usan_la_sot_la_leen() -> None:
    for script in (linea_base.script_frr(["r1"]), linea_base.script_syslog(["r1"])):
        assert "netenforcer-lab-boot" in script
    for script in (linea_base.script_secretos(), linea_base.script_dashboard()):
        assert "netenforcer-lab-boot" not in script


@pytest.mark.skipif(not shutil.which("bash"), reason="sin bash")
def test_lectura_de_la_sot_falla_sin_carpeta() -> None:
    """Sin systemctl ni la SoT por defecto, el encabezado se detiene (FALTA=) sin tocar nada.

    Ruta de estilo Linux y sin exigir el código exacto: en Windows, `bash` puede ser Git Bash o el
    de WSL (este último no entiende rutas C:\\ y devuelve 1 en vez de 3).
    """
    script = "set -eu\n" + linea_base._SOT_EC2.replace(
        linea_base.SOT_FRR_POR_DEFECTO, "/no-existe-ne-r4/sot/frr"
    )
    script += 'echo "NO DEBIO LLEGAR AQUI"\n'
    r = subprocess.run(["bash"], input=script.encode("utf-8"), capture_output=True)
    assert r.returncode != 0 and b"FALTA=/no-existe-ne-r4/sot/fw" in r.stdout
    assert b"NO DEBIO LLEGAR" not in r.stdout


def test_carga_en_prd_pide_la_palabra_prd() -> None:
    plan = acciones.plan_lb_lab(_sesion("PRD", "PRD"))
    assert plan.palabra == "PRD" and plan.entorno == "PRD"
    assert plan.titulo.endswith("lab de PRD")


def test_no_se_carga_en_prd_lo_medido_en_qa() -> None:
    with pytest.raises(GuardaError, match="mide de nuevo en PRD"):
        acciones.plan_lb_lab(_sesion("PRD", "QA"))


def test_reversion_solo_en_el_entorno_donde_se_hizo() -> None:
    qa = historial.registrar_cambio("lab", "Línea base", "/root/rollback-lb-fw-1.sh", "QA")
    prd = historial.registrar_cambio("lab", "Línea base", "/root/rollback-lb-frr-2.sh", "PRD")
    with pytest.raises(GuardaError, match="se hizo en QA y la sesión está en PRD"):
        acciones.plan_revertir_cambio(_sesion("PRD", None), qa)
    with pytest.raises(GuardaError, match="se hizo en PRD y la sesión está en QA"):
        acciones.plan_revertir_cambio(_sesion("QA", None), prd)
    plan = acciones.plan_revertir_cambio(_sesion("PRD", None), prd)
    assert plan.palabra == "PRD" and "EC2 de PRD" in plan.resumen[0]


def test_ec2_de_prd_sigue_sin_encenderse_desde_la_consola(monkeypatch: pytest.MonkeyPatch) -> None:
    sesion = _sesion("PRD", None)
    monkeypatch.setattr(sesion, "requiere_aws", lambda: None)
    with pytest.raises(GuardaError, match="no se enciende ni se apaga"):
        acciones.plan_ec2(sesion, "PRD", "encender")


def test_paquete_prd_exige_la_sot_ha_en_el_arranque(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(linea_base, "PAQUETES", tmp_path)
    ruta = linea_base.paquete_prd(
        [FALLA_FW], nucleo.Contexto("QA", CONFIG), {}, datetime(2026, 11, 1)
    )
    texto = ruta.read_text(encoding="utf-8")
    assert "sot-ha.conf" in texto and linea_base.SOT_FRR_POR_DEFECTO in texto
    assert "netenforcer-host-fw" in texto and "fw1.rules" in texto


# --- Catálogo v0.5: controles nuevos y riesgos aceptados -----------------------------------


def _evaluar(verificacion: str, equipos: list[str], ec2: dict, aws: dict | None = None) -> dict:
    from consola_r4 import preauditoria

    c = {"id": "X", "nivel": "N", "verificacion": verificacion, "equipos": equipos}
    return preauditoria.evaluar([c], {"ec2": ec2, "aws": aws or {}, "meraki": {}})[0]


def test_cursor_sin_mfa_es_riesgo_aceptado_y_otro_usuario_no() -> None:
    solo_cursor = {"iam": [{"usuario": "Cursor", "mfa": False}, {"usuario": "a", "mfa": True}]}
    fila = _evaluar("iam_mfa", [], {"x": 1}, solo_cursor)
    assert fila["cumple"] is True and "Cursor: riesgo aceptado" in fila["evidencia"]
    otro = {"iam": [{"usuario": "Cursor", "mfa": False}, {"usuario": "nuevo", "mfa": False}]}
    fila = _evaluar("iam_mfa", [], {"x": 1}, otro)
    assert fila["cumple"] is False and fila["evidencia"].startswith("sin MFA: nuevo")


def test_contenedor_que_no_existe_se_informa_como_tal() -> None:
    ec2 = {"contenedores": ["r1"], "r1": {"banner": True}, "fwa": {"banner": True}}
    fila = _evaluar("frr_banner", ["r1", "fwa"], ec2)
    assert fila["cumple"] is False and fila["evidencia"] == "fallan: fwa (no existe)"


def test_switch_l2_conforme_y_con_drift() -> None:
    ok = {"puertos": 3, "abajo": [], "sin_puente": [], "mtu": []}
    mal = {"puertos": 3, "abajo": ["eth3"], "sin_puente": [], "mtu": []}
    vacio = {"puertos": 0, "abajo": [], "sin_puente": [], "mtu": []}
    ec2 = {"acc1": {"l2": ok}, "acc2": {"l2": mal}, "acc3": {"l2": vacio}}
    fila = _evaluar("l2_puertos", ["acc1", "acc2", "acc3"], ec2)
    assert fila["evidencia"] == "fallan: acc2, acc3"  # sin puertos leídos tampoco cumple


def test_sot_de_la_topologia_exige_sot_frr_y_fw1_rules() -> None:
    base = {"ntp": True, "auditd": True, "input": "DROP", "host_fw": "enabled"}
    bien = {**base, "sot": "/x/propuesta_ha", "sot_frr_fijado": True, "fw1_rules": True}
    mal = {**base, "sot": "/opt/netenforcer/lab/sot", "sot_frr_fijado": False, "fw1_rules": False}
    assert _evaluar("sot_topologia", ["ec2"], {"host": bien})["cumple"] is True
    fila = _evaluar("sot_topologia", ["ec2"], {"host": mal})
    assert fila["cumple"] is False and "falta SOT_FRR" in fila["evidencia"]
    assert (
        _evaluar("ec2_host_fw", ["ec2"], {"host": {**base, "input": "ACCEPT"}})["cumple"] is False
    )


def test_catalogo_v05_completo_y_con_remediacion() -> None:
    import yaml

    from consola_r4 import preauditoria

    controles = yaml.safe_load(preauditoria.CATALOGO.read_text(encoding="utf-8"))["controles"]
    ids = [c["id"] for c in controles]
    assert len(ids) == len(set(ids)) and {"R5", "R7", "R8", "W1", "E1", "E2", "E3", "E4"} <= set(
        ids
    )
    for c in controles:
        assert c["verificacion"] in preauditoria.VERIFICACIONES
        assert c["verificacion"] in linea_base.REMEDIACIONES, c["id"]
        if c["id"] != "A6":  # A6 revisa a propósito los discos de las dos EC2
            assert not any(e.endswith(("-qa", "-prd")) for e in c["equipos"]), c["id"]


def test_sg_443_con_login_e_ike_t7_no_son_falla_y_otro_puerto_si() -> None:
    todo = [{"CidrIp": "0.0.0.0/0"}]
    reglas = [
        {"IpProtocol": "tcp", "FromPort": 443, "ToPort": 443, "IpRanges": todo},
        {"IpProtocol": "udp", "FromPort": 500, "ToPort": 500, "IpRanges": todo},
        {
            "IpProtocol": "udp",
            "FromPort": 4500,
            "ToPort": 4500,
            "IpRanges": [{"CidrIp": "1.2.3.4/32"}],
        },
    ]
    fila = _evaluar("sg_sin_0000", ["sg"], {"x": 1}, {"sg_reglas": reglas})
    assert fila["cumple"] is True and "T7" in fila["evidencia"]
    reglas.append({"IpProtocol": "tcp", "FromPort": 8080, "ToPort": 8080, "IpRanges": todo})
    fila = _evaluar("sg_sin_0000", ["sg"], {"x": 1}, {"sg_reglas": reglas})
    assert fila["cumple"] is False and "tcp 8080-8080" in fila["evidencia"]


def test_el_entorno_del_cambio_no_se_pierde_al_marcarlo() -> None:
    cid = historial.registrar_cambio(
        "lab", "Línea base", "/root/rollback-lb-fw-9.sh", "PRD", entorno="PRD"
    )
    historial.marcar(cid, "fallido", "33/36 controles cumplen")  # pisa `detalle`
    assert historial.buscar(cid)["entorno"] == "PRD"
