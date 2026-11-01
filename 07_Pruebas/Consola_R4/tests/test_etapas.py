"""Pruebas de las opciones 5 (línea base), 6 (auditoría formal) y 8 (cierre), sin AWS ni Meraki."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import r4  # noqa: E402
from consola_r4 import auditoria_formal, cierre, inicio, linea_base, nucleo  # noqa: E402

CFG = {
    "perfil_aws": "r4-giovanni",
    "usuario_iam": "Giovanni",
    "region": "us-east-1",
    "rama": "r4/giovanni",
    "ec2": {
        "QA": {"nombre": "netenforcer-sandbox", "id": "i-qa"},
        "PRD": {"nombre": "netenforcer-lab", "id": "i-prd"},
    },
    "meraki": {"org_id": "1799265", "red_id": "L_1"},
}


def _fila(id_: str, verif: str, cumple: bool | None, evidencia: str, equipos: list[str]) -> dict:
    return {
        "id": id_,
        "area": "x",
        "control": f"control {id_}",
        "nivel": "N",
        "normas": [],
        "verificacion": verif,
        "equipos": equipos,
        "cumple": cumple,
        "evidencia": evidencia,
    }


FILAS = [
    _fila("F1", "fw_forward_drop", False, "fallan: fwa", ["fw1", "fwa", "fwb"]),
    _fila("F3", "fw_log_drop", False, "fallan: fw1, fwa", ["fw1", "fwa", "fwb"]),
    _fila("R2", "ospf_auth", False, "fallan: r3", ["r1", "r3"]),
    _fila("S1", "secretos_protegidos", False, "permisos 644", ["ec2-qa"]),
    _fila("A5", "iam_mfa", False, "sin MFA: Cursor", ["iam"]),
    _fila("A6", "ebs_cifrado", True, "2/2", ["ec2-qa"]),
    _fila("M4", "meraki_eventos", None, "no verificable", ["org"]),
]


# --- Opción 5 -------------------------------------------------------------------------------


def test_plan_solo_fallas_con_equipos_de_la_evidencia() -> None:
    items = linea_base.plan(FILAS)
    assert [i["id"] for i in items] == ["F1", "F3", "R2", "S1", "A5"]
    assert items[1]["equipos_fallan"] == ["fw1", "fwa"]
    assert items[4]["remediacion"].automatica is False  # MFA: manual (cada persona)


def test_scripts_por_grupo_y_solo_equipos_que_fallan() -> None:
    scripts = linea_base.scripts_para(linea_base.plan(FILAS), "L_1")
    assert set(scripts) == {"firewalls", "frr", "secretos"}
    assert "for n in fw1 fwa; do" in scripts["firewalls"]
    assert "for n in r3; do" in scripts["frr"]
    for s in scripts.values():
        assert "RESPALDO=" in s and "REVERSION=" in s


@pytest.mark.skipif(not shutil.which("bash"), reason="sin bash")
@pytest.mark.parametrize(
    "script",
    [
        linea_base.script_firewalls(["fw1", "fwa"]),
        linea_base.script_frr(["r1"]),
        linea_base.script_syslog(["r1"]),
        linea_base.script_secretos(),
        linea_base.script_dashboard(),
        linea_base.script_meraki_m4("L_1"),
    ],
    ids=["firewalls", "frr", "syslog", "secretos", "dashboard", "meraki_m4"],
)
def test_scripts_bash_validos(script: str) -> None:
    r = subprocess.run(["bash", "-n"], input=script.encode("utf-8"), capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")


def test_reversion_frr_queda_con_variables_escapadas() -> None:
    s = linea_base.script_frr(["r1"])
    assert "docker cp $R/\\$n.conf $X-\\$n:/etc/frr/frr.conf" in s  # \$n se expande al revertir
    assert 'sed "s|\\${OSPF_KEY}|$K|g"' in s  # la clave real solo existe en la EC2


def test_leer_resultado() -> None:
    salida = "RESPALDO=/root/respaldo-lb-fw-1\n  fw1: ok\nREVERSION=/root/rollback-lb-fw-1.sh\n"
    assert linea_base.leer_resultado(salida) == {
        "RESPALDO": "/root/respaldo-lb-fw-1",
        "REVERSION": "/root/rollback-lb-fw-1.sh",
    }


def test_paquete_prd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(linea_base, "PAQUETES", tmp_path)
    ctx = nucleo.Contexto("QA", CFG)
    ruta = linea_base.paquete_prd(
        FILAS, ctx, {"firewalls": {"REVERSION": "/root/rb.sh"}}, datetime(2026, 10, 24, 18, 0)
    )
    texto = ruta.read_text(encoding="utf-8")
    assert ruta.name == "PAQUETE_LINEA_BASE_2026-10-24_1800.md"
    assert "| F1 | control F1 | N | ❌ | R4 (Giovanni) |" in texto
    assert "| M4 | control M4 | N | ⚪ |" in texto and "/root/rb.sh" in texto


# --- Opción 6 -------------------------------------------------------------------------------


def _corrida(base: Path, nombre: str, fallas: list[tuple[str, str, str]]) -> Path:
    c = base / nombre
    c.mkdir()
    lineas = ["id;componente;equipo;titulo;estado;severidad;responsable"]
    lineas += [f"{i};x;{e};t {i};falla;{s};R4 (Giovanni)" for i, e, s in fallas]
    (c / "correcciones.csv").write_text("\n".join(lineas), encoding="utf-8-sig")
    return c


def test_comparar_corridas(tmp_path: Path) -> None:
    vieja = _corrida(tmp_path, "2026-10-17_0021_QA", [("A", "fw1", "Alta"), ("B", "r1", "Media")])
    _corrida(tmp_path, "2026-10-17_0021_PRD", [("Z", "x", "Baja")])
    nueva = _corrida(tmp_path, "2026-10-24_1800_QA", [("B", "r1", "Media"), ("C", "r2", "Baja")])
    assert auditoria_formal.corrida_anterior(nueva, "QA") == vieja
    comp = auditoria_formal.comparar(
        auditoria_formal.leer_fallas(vieja), auditoria_formal.leer_fallas(nueva)
    )
    assert [[r["id"] for r in comp[k]] for k in ("corregido", "sigue", "nuevo")] == [
        ["A"],
        ["B"],
        ["C"],
    ]


def test_verificar_org(tmp_path: Path) -> None:
    (tmp_path / "datos.json").write_text(json.dumps({"meraki": {"org": {"id": "1795736"}}}))
    assert "1795736" in (auditoria_formal.verificar_org(tmp_path, "1799265") or "")
    (tmp_path / "datos.json").write_text(json.dumps({"meraki": {"org": {"id": "1799265"}}}))
    assert auditoria_formal.verificar_org(tmp_path, "1799265") is None


def test_comando_prd_lleva_permiso_y_parcial_sin_ec2() -> None:
    cmd = auditoria_formal.comando(nucleo.Contexto("PRD", CFG), con_ec2=False)
    assert "--permitir-prd" in cmd and cmd[cmd.index("--componentes") + 1] == "aws,meraki,github"
    assert cmd[cmd.index("--meraki-org") + 1] == "Net_EnforcerDuoc_2"
    assert "--permitir-prd" not in auditoria_formal.comando(nucleo.Contexto("QA", CFG), True)


# --- Opción 8 -------------------------------------------------------------------------------


def test_quien_encendio_y_palabra() -> None:
    assert cierre.quien_encendio("StartInstances Cursor 2026-10-21T10:54") == "Cursor"
    assert cierre.quien_encendio("StopInstances Giovanni 2026") is None
    assert (cierre.palabra_para_apagar("PRD"), cierre.palabra_para_apagar("QA")) == (
        "PRD",
        "CONFIRMO",
    )


def test_apagado_pide_palabra_y_respeta_instancia_ajena(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[list[str]] = []
    monkeypatch.setattr(
        cierre, "ejecutar", lambda cmd, **k: llamadas.append(cmd) or (0, "stopping\n")
    )
    ec2 = [
        {"entorno": "QA", "nombre": "sandbox", "estado": "running", "ultimo_evento": ""},
        {
            "entorno": "PRD",
            "nombre": "lab",
            "estado": "running",
            "ultimo_evento": "StartInstances cristian 2026",
        },
    ]
    respuestas: dict[str, str] = {}

    def preguntar(texto: str, **k: Any) -> str:
        respuestas[texto] = k.get("default", "")
        return "s" if "sandbox" in texto else ("CONFIRMO" if "CONFIRMO" in texto else k["default"])

    final = cierre.ofrecer_apagado(nucleo.Contexto("QA", CFG), ec2, preguntar)
    assert final == {"QA": "stopping", "PRD": "running"}
    assert not any("PRD" in t for t in respuestas)  # PRD no se toca: ni siquiera se pregunta
    assert len(llamadas) == 1 and "i-qa" in llamadas[0]


def test_qa_encendida_por_otra_persona_por_defecto_no_se_apaga(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cierre, "ejecutar", lambda cmd, **k: pytest.fail("no debe apagar"))
    ec2 = [
        {
            "entorno": "QA",
            "nombre": "sandbox",
            "estado": "running",
            "ultimo_evento": "StartInstances Cursor 2026",
        }
    ]
    defectos: list[str] = []

    def preguntar(texto: str, **k: Any) -> str:
        defectos.append(k.get("default", ""))
        return str(k.get("default", ""))

    assert cierre.ofrecer_apagado(nucleo.Contexto("QA", CFG), ec2, preguntar) == {"QA": "running"}
    assert defectos == ["n"]


def test_acciones_de_hoy(tmp_path: Path) -> None:
    reg = tmp_path / "r.jsonl"
    reg.write_text(
        '{"fecha_utc": "2026-10-24T18:00:00Z", "accion": "a"}\nbasura\n'
        '{"fecha_utc": "2026-10-23T18:00:00Z", "accion": "b"}\n',
        encoding="utf-8",
    )
    assert [f["accion"] for f in cierre.acciones_de_hoy(reg, "2026-10-24")] == ["a"]


def test_anotar_reemplaza_estado_ec2(tmp_path: Path) -> None:
    nota = tmp_path / "2026-10-24_1355.md"
    nota.write_text(
        "## Qué se hizo\n- previo\n\n## Estado de las EC2 al cerrar\n"
        "- netenforcer-lab: · netenforcer-sandbox:\n",
        encoding="utf-8",
    )
    inicio.anotar(["cierre"], tmp_path, datetime(2026, 10, 24, 19, 0), "lab: stopped · qa: stopped")
    texto = nota.read_text(encoding="utf-8")
    assert "- previo\n- cierre\n\n## Estado" in texto  # al final de la sección (cronológico)
    assert texto.endswith("## Estado de las EC2 al cerrar\n- lab: stopped · qa: stopped\n")


# --- Menú -----------------------------------------------------------------------------------


def test_menu_opcion_8_visible_y_bloqueada() -> None:
    op = {o.clave: o for o in r4.MENU}
    assert [o.clave for o in r4.MENU] == [str(n) for n in range(1, 11)]  # 10: roles del NOC
    assert op["8"].accion is None and "bloqueada" in op["8"].bloqueo
    assert all(op[k].accion is not None for k in ("1", "2", "3", "4", "5", "6", "7", "9"))
    assert "drift" in op["6"].titulo.lower() and "Cierre" in op["9"].titulo


def test_arranque_no_confunde_desviacion_con_lab_arrancando() -> None:
    from consola_r4 import preauditoria

    assert preauditoria.estado_arranque({"uptime": 60, "ospf_r3": 3, "fw_drop": 9}) == "listo"
    assert preauditoria.estado_arranque({"uptime": 60, "ospf_r3": 0, "fw_drop": 0}) == "arrancando"
    # 81 min encendida con fw1 en ACCEPT: es desviación real, no arranque (no se espera)
    assert preauditoria.estado_arranque({"uptime": 4860, "ospf_r3": 2, "fw_drop": 8}) == "arrancado"


def test_borradores_por_rol(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(linea_base, "BORRADORES", tmp_path)
    rutas = linea_base.borradores_por_rol(FILAS, datetime(2026, 10, 24, 18, 0))
    nombres = sorted(r.name for r in rutas)
    assert nombres == [
        "Constanza_R1_linea_base_PRD_2026-10-24.md",
        "Giovanni_R4_linea_base_PRD_2026-10-24.md",
    ]
    texto = (tmp_path / nombres[0]).read_text(encoding="utf-8")
    assert "### Hola Constanza" in texto and "| R2 |" in texto and "| S1 |" in texto
    assert (
        "no toqué nada" in texto
        and "OSPF = Open Shortest Path First" in texto
        and "| **Estado** | `nuevo` |" in texto
    )


def test_comparacion_solo_componentes_comunes() -> None:
    ahora = {
        ("MRK-02", "Meraki"): {"componente": "meraki", "id": "MRK-02"},
        ("FRR-03-r1", "r1"): {"componente": "frr", "id": "FRR-03-r1"},
    }
    filtrado = auditoria_formal.solo(ahora, {"meraki"})
    assert list(filtrado) == [("MRK-02", "Meraki")]  # frr sale del componente ec2
    assert auditoria_formal.componente_de({"componente": "radius"}) == "ec2"


def test_medicion_completa_se_guarda_y_la_parcial_no(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from consola_r4 import preauditoria

    monkeypatch.setattr(preauditoria, "SALIDA", tmp_path)
    completa = [f for f in FILAS if f["cumple"] is not None]
    assert preauditoria.guardar_completa(FILAS, "QA") is None  # M4 ⚪: parcial
    assert preauditoria.guardar_completa(completa, "QA") is not None
    filas, fecha = preauditoria.ultima_completa("QA") or ([], "")
    assert [f["id"] for f in filas] == [f["id"] for f in completa] and fecha.startswith("20")


def test_m7_consumo_api_meraki() -> None:
    from consola_r4 import preauditoria

    # 24-10-2026: 20 623 OK y 5 051 con 429 en una hora (paginación en ciclo) → no cumple
    assert preauditoria.consumo_api({"responseCodeCounts": {"200": 20623, "429": 5051}})[0] is False
    ok, evidencia = preauditoria.consumo_api({"responseCodeCounts": {"200": 400, "429": 2}})
    assert ok and "2 con 429" in evidencia
    assert preauditoria.consumo_api({})[0] is True  # sin tráfico: nada saturado


# --- A2: inicio de sesión del dashboard (auth_basic provisorio o sesión en la propia API)


def test_remoto_de_la_preauditoria_es_python_valido() -> None:
    from consola_r4 import preauditoria

    compile(preauditoria._REMOTO, "remoto", "exec")
    assert "__auditoria_r4__" in preauditoria._REMOTO  # sondas sin efecto, no equipos reales


def test_a2_cumple_sin_auth_basic_si_la_api_exige_sesion() -> None:
    from consola_r4 import preauditoria

    v = preauditoria.VERIFICACIONES["dashboard_https"]
    base = {"https": True, "redirect": True, "hsts": True}
    ok, txt = v({"ec2": {"dashboard": {**base, "auth": True}}}, "QA")
    assert ok and txt == "HTTPS, login, 301 y HSTS"
    abierta = {"lectura": 200, "sot": 400, "rollback": 400}
    ok, txt = v(
        {"ec2": {"dashboard": {**base, "auth": False}, "dashboard_sin_sesion": abierta}}, "QA"
    )
    assert not ok and "auth" in txt and "lectura 200" in txt and "sot 400" in txt


def test_a2_token_de_servicio_no_debe_servir_por_nginx() -> None:
    from consola_r4 import preauditoria

    v = preauditoria.VERIFICACIONES["dashboard_https"]
    base = {"https": True, "auth": True, "redirect": True, "hsts": True}
    malo = {"existe": True, "directo": 200, "nginx": 200}
    ok, txt = v(
        {"ec2": {"dashboard": {**base, "token_solo_local": False}, "dashboard_token": malo}}, "QA"
    )
    assert not ok and "token_solo_local" in txt and "nginx 200" in txt
    ok, _ = v({"ec2": {"dashboard": {**base, "token_solo_local": True}}}, "QA")
    assert ok
    assert "X-Requested-With" in preauditoria._REMOTO and "X-Service-Token" in preauditoria._REMOTO
