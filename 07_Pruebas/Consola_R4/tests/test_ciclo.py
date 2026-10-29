"""Ciclo del motor: scripts remotos (pipeline ahora, modo demo, vuelta) y planes de la consola."""

from __future__ import annotations

import pytest

from consola_r4 import ciclo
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


# ------------------------------------------------------------------ scripts


def test_pipeline_ahora_usa_el_candado_del_cron():
    s = ciclo.script_pipeline_ahora()
    assert f"flock -w 900 {ciclo.CANDADO} {ciclo.PIPELINE}" in s
    assert "SEGUNDOS=" in s and "DRIFT=" in s
    assert ciclo.CRON not in s  # no toca el cron


def test_demo_programa_la_vuelta_antes_de_cambiar_el_cron():
    s = ciclo.script_demo_activar(30)
    assert s.index("systemd-run") < s.index("sed -i")
    assert "--on-active=30m" in s and f"--unit={ciclo.UNIDAD}" in s
    assert f"cp -p {ciclo.CRON} {ciclo.RESPALDO}" in s
    assert "/pipeline/ s#^\\*/[0-9]+ #* #" in s  # solo el minuto de la línea del pipeline


def test_demo_anota_la_hora_de_vuelta_en_hora_de_chile_y_la_borra_al_volver():
    s = ciclo.script_demo_activar(15)
    assert "TZ=America/Santiago date -d '+15 min'" in s and f"> {ciclo.VUELVE}" in s
    assert f"rm -f {ciclo.RESPALDO} {ciclo.VUELVE}" in s  # vuelta automática
    assert f"rm -f {ciclo.RESPALDO} {ciclo.VUELVE}" in ciclo.script_demo_volver()


def test_demo_no_pisa_un_respaldo_existente():
    s = ciclo.script_demo_activar(10)
    assert s.index(f"if [ -f {ciclo.RESPALDO} ]") < s.index(f"cp -p {ciclo.CRON} {ciclo.RESPALDO}")


@pytest.mark.parametrize("minutos", [0, 5, 120, 999])
def test_demo_rechaza_plazos_fuera_de_la_lista(minutos):
    with pytest.raises(ValueError):
        ciclo.script_demo_activar(minutos)


def test_volver_restaura_y_cancela_el_temporizador():
    s = ciclo.script_demo_volver()
    assert f"systemctl stop {ciclo.UNIDAD}.timer" in s
    assert f"cp -p {ciclo.RESPALDO} {ciclo.CRON}" in s


def test_leer_salida():
    d = ciclo.leer(
        "SEGUNDOS=11\nEQUIPOS=14\nDRIFT=r1,fwa\nDEMO=si\nVUELVE=Thu 2026-10-29 19:00:00 UTC\n"
        "ruido sin clave\nlinea=minuscula\n"
    )
    assert d["segundos"] == "11" and d["equipos"] == "14"
    assert d["drift"] == ["r1", "fwa"]
    assert d["demo"] is True
    assert "linea" not in d


def test_leer_sin_drift_da_lista_vacia():
    assert ciclo.leer("DRIFT=\nDEMO=no\n") == {"drift": [], "demo": False}


# ------------------------------------------------------------------ planes de la consola web


@pytest.fixture
def sesion(monkeypatch):
    s = acciones.Sesion(dict(CONFIG))
    s.arn = "arn:aws:iam::1:user/Giovanni"
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "running")
    monkeypatch.setattr(acciones, "registrar", lambda *a, **k: None)
    return s


def _ssm_falso(monkeypatch, salida: str, estado: str = "Success"):
    llamadas: list[str] = []

    def falso(ctx, script, intentos, comentario):
        llamadas.append(script)
        return estado, salida, ""

    monkeypatch.setattr(acciones.preauditoria, "ssm_ejecutar", falso)
    return llamadas


def test_plan_en_prd_pide_la_palabra_prd(sesion):
    sesion.entorno = "PRD"
    assert acciones.plan_pipeline_ahora(sesion).palabra == "PRD"
    assert acciones.plan_ciclo_demo(sesion, 30).palabra == "PRD"
    sesion.entorno = "QA"
    assert acciones.plan_ciclo_volver(sesion).palabra == "CONFIRMO"


def test_plan_exige_la_ec2_encendida(sesion, monkeypatch):
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "stopped")
    with pytest.raises(GuardaError):
        acciones.plan_pipeline_ahora(sesion)


def test_plan_demo_rechaza_plazo_no_permitido(sesion):
    with pytest.raises(GuardaError):
        acciones.plan_ciclo_demo(sesion, 5)


def test_pipeline_ahora_informa_drift(sesion, monkeypatch):
    _ssm_falso(monkeypatch, "SEGUNDOS=10\nEQUIPOS=14\nDRIFT=r1\n")
    t = tareas.Tarea("pipeline_ahora", "Pipeline")
    datos = acciones.plan_pipeline_ahora(sesion).ejecutar(t)
    assert datos["drift"] == ["r1"]


def test_demo_falla_si_el_cron_no_quedo_en_demo(sesion, monkeypatch):
    _ssm_falso(monkeypatch, "LINEA=*/5 * * * * root x pipeline\nDEMO=no\n")
    t = tareas.Tarea("ciclo_demo", "Modo demo")
    with pytest.raises(RuntimeError):
        acciones.plan_ciclo_demo(sesion, 30).ejecutar(t)


def test_error_remoto_se_informa(sesion, monkeypatch):
    _ssm_falso(monkeypatch, "ERROR=no existe /etc/cron.d/netenforcer-pipeline\n")
    t = tareas.Tarea("ciclo_demo", "Modo demo")
    with pytest.raises(RuntimeError, match="no existe"):
        acciones.plan_ciclo_demo(sesion, 30).ejecutar(t)
