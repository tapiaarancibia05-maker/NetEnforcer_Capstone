"""Mejoras del 28-10-2026: nada de adorno, toda acción termina en un estado verificado."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from consola_r4 import auditoria_formal, inicio, meraki_lb, nucleo
from consola_r4.nucleo import GuardaError
from web import acciones, historial, seguridad, tareas
from web.servidor import crear_app

CONFIG = {
    "perfil_aws": "r4-giovanni",
    "usuario_iam": "Giovanni",
    "region": "us-east-1",
    "rama": "r4/giovanni",
    "buzon": "09_Planificacion/Mensajes_Equipo/Giovanni_R4.md",
    "ec2": {"QA": {"nombre": "sandbox", "id": "i-qa"}, "PRD": {"nombre": "lab", "id": "i-prd"}},
    "meraki": {"org_id": "1", "red_id": "L_1", "org_nombre": "o", "red_nombre": "r"},
}
DHCP = meraki_lb.Cambio("C", "DHCP guard", "block", "PUT", "/networks/L_1/switch/dhcp", {}, {})
STORM = meraki_lb.Cambio("C", "Tormentas", "30 %", "PUT", "/networks/L_1/switch/storm", {}, {})


@pytest.fixture(autouse=True)
def sin_tareas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tareas, "TAREAS", {})


def _meraki_falso(monkeypatch: pytest.MonkeyPatch, fotos: list[list[meraki_lb.Cambio]]) -> None:
    """Cada llamada a `foto` es una foto nueva; sus brechas son las de esa posición en `fotos`."""
    tomadas = iter(range(len(fotos)))
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: object())
    monkeypatch.setattr(meraki_lb, "cargar", lambda: {"etapas": {"C": {"titulo": "L2"}}})
    monkeypatch.setattr(meraki_lb, "foto", lambda c, r, o: {"n": next(tomadas)})
    monkeypatch.setattr(meraki_lb, "brechas", lambda f, lb, etapas=None: fotos[f["n"]])


# ------------------------------------------------------------------ 1 · foto justo antes


def test_etapa_ya_aplicada_termina_sin_cambios_y_sin_escribir(monkeypatch, tmp_path):
    _meraki_falso(monkeypatch, [[DHCP], []])  # al preparar había brecha; al ejecutar, no
    escrito = []
    monkeypatch.setattr(meraki_lb, "aplicar", lambda *a, **k: escrito.append(a))
    plan = acciones.plan_lb_meraki(acciones.Sesion(dict(CONFIG)), "C")
    t = tareas.esperar(tareas.lanzar(plan.accion, plan.titulo, plan.ejecutar))
    assert t.estado == "ok" and t.etiqueta == "sin cambios"
    assert t.resultado["sin_cambios"] and not escrito
    assert not list(meraki_lb.RESPALDOS.glob("*")) if meraki_lb.RESPALDOS.exists() else True


def test_aplica_solo_lo_que_sigue_pendiente_y_anota_el_historial(monkeypatch):
    _meraki_falso(monkeypatch, [[DHCP, STORM], [STORM], []])  # DHCP ya se aplicó en otra carga
    usados: list[Any] = []

    def aplicar(cliente, cambios, carpeta, org, reconsultar=None, avance=None):
        usados.extend(cambios)
        avance(0, 2, {"MX": "online"}, 30)
        avance(2, 2, {"MX": "online"}, 30)
        return meraki_lb.Resultado(aplicados=list(cambios))

    monkeypatch.setattr(meraki_lb, "aplicar", aplicar)
    plan = acciones.plan_lb_meraki(acciones.Sesion(dict(CONFIG)), "C")
    t = tareas.esperar(tareas.lanzar(plan.accion, plan.titulo, plan.ejecutar))
    assert t.estado == "ok" and t.etiqueta == "aplicada" and usados == [STORM]
    pasos = {p["clave"]: p for p in t.pasos}
    assert "1 ya aplicados" in pasos["foto"]["detalle"]
    assert pasos["vigilar"]["estado"] == "ok"
    cambio = historial.buscar(t.resultado["cambio"])
    assert cambio["estado"] == "aplicado" and cambio["tipo"] == "meraki"
    assert (historial.BORRADORES / t.resultado["borrador"]).read_text(encoding="utf-8")
    assert "qa/sot" in t.resultado["siguiente"]


# ------------------------------------------------------------------ 3 · vigilancia visible


def test_aplicar_informa_cada_ronda_de_vigilancia(tmp_path):
    class Cliente:
        def get(self, ruta: str) -> Any:
            return [{"name": "MX", "status": "online"}]

        def put(self, ruta: str, cuerpo: Any) -> None:
            pass

    rondas: list[tuple[int, int]] = []
    meraki_lb.aplicar(
        Cliente(),
        [DHCP],
        tmp_path,
        "1",
        rondas=3,
        espera=0,
        dormir=lambda s: None,
        avance=lambda r, n, e, s: rondas.append((r, n)),
    )
    assert rondas == [(0, 3), (1, 3), (2, 3), (3, 3)]


# ------------------------------------------------------------------ 2 · no lanzar dos veces


def test_una_accion_no_se_lanza_dos_veces(monkeypatch):
    monkeypatch.setattr(acciones, "_rama", lambda s: "r4/giovanni")
    app = crear_app(acciones.Sesion(dict(CONFIG)), "llave", 8765)
    cliente = TestClient(app, base_url="http://127.0.0.1:8765")
    cliente.cookies.set(seguridad.COOKIE, "llave")
    previa = tareas.Tarea("auditoria", "Auditoría formal", estado="corriendo")
    tareas.TAREAS[previa.id] = previa
    r = cliente.post("/api/tareas/auditoria", json={"con_ec2": True})
    assert r.status_code == 409 and "ya está corriendo" in r.json()["error"]


# ------------------------------------------------------------------ 4 · elegir brecha por brecha


def test_plan_meraki_solo_con_las_brechas_elegidas(monkeypatch):
    _meraki_falso(monkeypatch, [[DHCP, STORM]])
    plan = acciones.plan_lb_meraki(acciones.Sesion(dict(CONFIG)), "C", [acciones._clave(STORM)])
    assert plan.resumen[0].startswith("Tormentas") and not any("DHCP" in x for x in plan.resumen)


def test_plan_lab_solo_con_los_grupos_elegidos(monkeypatch):
    sesion = acciones.Sesion(dict(CONFIG))
    sesion.medicion_lab = {"filas": [], "con_ec2": True}
    monkeypatch.setattr(acciones.linea_base, "plan", lambda filas: ["x"])
    monkeypatch.setattr(
        acciones.linea_base, "scripts_para", lambda items, red: {"syslog": "s", "frr": "f"}
    )
    plan = acciones.plan_lb_lab(sesion, ["syslog"])
    assert plan.resumen[0] == "Reenvío de syslog en QA" and len(plan.resumen) == 2
    with pytest.raises(GuardaError, match="no elegiste"):
        acciones.plan_lb_lab(sesion, ["firewalls"])


# ------------------------------------------------------------------ 5 · historial en disco


def test_historial_anota_marca_y_sobrevive(tmp_path):
    cid = historial.registrar_cambio("lab", "Línea base del lab: syslog", "/root/rollback-lb-x.sh")
    historial.marcar(cid, "revertido", "medición 26/28")
    vigente = historial.buscar(cid)
    assert vigente["estado"] == "revertido" and vigente["ref"] == "/root/rollback-lb-x.sh"
    assert len(historial.cambios()) == 1  # una fila por cambio aunque tenga dos líneas


def test_historial_se_siembra_con_los_respaldos_y_el_registro():
    carpeta = meraki_lb.RESPALDOS / "2026-10-28_164322_lb_C"
    carpeta.mkdir(parents=True)
    (carpeta / "reversion.json").write_text("[]", encoding="utf-8")
    nucleo.registrar("línea base syslog (web)", None, "/root/rollback-lb-syslog-1.sh")
    nucleo.registrar("otra cosa (web)", None, "/root/rollback-lb-x.sh")
    filas = {c["tipo"]: c for c in historial.cambios()}
    assert filas["meraki"]["ref"] == "2026-10-28_164322_lb_C" and filas["meraki"]["estado"] == (
        "aplicado"
    )
    assert filas["lab"]["ref"] == "/root/rollback-lb-syslog-1.sh"
    assert len(historial.cambios()) == 2


def test_tareas_terminadas_quedan_en_disco():
    t = tareas.esperar(tareas.lanzar("x", "Tarea de prueba", lambda t: {"carpeta": "c1"}))
    assert t.estado == "ok"
    guardada = historial.tareas_recientes()[0]
    assert guardada["titulo"] == "Tarea de prueba" and guardada["resultado"] == {"carpeta": "c1"}


def test_revertir_cambio_exige_estado_y_formato():
    sesion = acciones.Sesion(dict(CONFIG))
    cid = historial.registrar_cambio("lab", "Línea base del lab", "/root/otra-cosa.sh")
    with pytest.raises(GuardaError, match="formato"):
        acciones.plan_revertir_cambio(sesion, cid)
    historial.marcar(cid, "revertido")
    with pytest.raises(GuardaError, match="ya está revertido"):
        acciones.plan_revertir_cambio(sesion, cid)
    bueno = historial.registrar_cambio("lab", "Línea base del lab", "/root/rollback-lb-s-1.sh")
    sesion.entorno = "PRD"
    with pytest.raises(GuardaError, match="PRD"):
        acciones.plan_revertir_cambio(sesion, bueno)


# ------------------------------------------------------------------ 8 · nota en orden


def test_nota_agrega_al_final_de_que_se_hizo(tmp_path: Path):
    from datetime import datetime

    nota = tmp_path / "2026-10-28_1428.md"
    nota.write_text("# S\n\n## Qué se hizo\n- 14:28 primero\n\n## Decisiones\n- d\n", "utf-8")
    inicio.anotar(["16:27 después"], tmp_path, datetime(2026, 10, 28, 16, 27))
    texto = nota.read_text(encoding="utf-8")
    assert "- 14:28 primero\n- 16:27 después\n\n## Decisiones" in texto


# ------------------------------------------------------------------ 12 · PDF


def test_pdf_de_auditoria_en_modo_impresion(monkeypatch, tmp_path):
    monkeypatch.setattr(auditoria_formal, "RESULTADOS", tmp_path)
    corrida = tmp_path / "2026-10-28_1706_QA"
    corrida.mkdir()
    (corrida / "informe.html").write_text("<html></html>", encoding="utf-8")
    llamadas: list[list[str]] = []

    def chrome(cmd: list[str], **kw: Any) -> None:
        llamadas.append(cmd)
        destino = next(x for x in cmd if x.startswith("--print-to-pdf="))
        Path(destino.split("=", 1)[1]).write_bytes(b"%PDF-1.7")

    monkeypatch.setattr(acciones.subprocess, "run", chrome)
    nav = tmp_path / "chrome.exe"
    nav.write_text("")
    pdf = acciones.pdf_auditoria("2026-10-28_1706_QA", (nav,))
    assert pdf.read_bytes().startswith(b"%PDF") and llamadas[0][-1].endswith("#imprimir")
    assert any(x.startswith("--user-data-dir=") for x in llamadas[0])  # no toca la sesión abierta
    acciones.pdf_auditoria("2026-10-28_1706_QA", (nav,))
    assert len(llamadas) == 1  # el HTML no cambió: no se regenera
    with pytest.raises(GuardaError):
        acciones.pdf_auditoria("../../fuera", (nav,))


def test_informe_tiene_modo_impresion(tmp_path):
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Auditoria_Seguridad"))
    from ne_auditoria.informe import escribir_html

    ruta = tmp_path / "informe.html"
    escribir_html([], ruta, "Auditoría", {"entorno": "QA"})
    html = ruta.read_text(encoding="utf-8")
    assert "#imprimir" in html and "@media print" in html
    assert json.loads(html.split('type="application/json">')[1].split("</script>")[0]) == []


REV_C = [{"metodo": "PUT", "ruta": "/networks/L_1/switch/stormControl", "cuerpo": {}}]
REV_A = [{"metodo": "DELETE", "ruta": "/networks/L_1/appliance/vlans/40", "cuerpo": None}]


def _carga(carpeta: str, ops: list[dict[str, Any]], despues: dict[str, Any]) -> None:
    ruta = meraki_lb.RESPALDOS / carpeta
    ruta.mkdir(parents=True)
    (ruta / "reversion.json").write_text(json.dumps(ops), encoding="utf-8")
    (ruta / "foto_despues.json").write_text(json.dumps(despues), encoding="utf-8")


def test_no_se_revierte_si_meraki_cambio_despues_de_la_carga(monkeypatch):
    sesion = acciones.Sesion(dict(CONFIG))
    _carga("2026-10-26_185701_lb_A", REV_A, {"vlans": [{"id": 40, "name": "Usuarios"}]})
    _carga("2026-10-28_164745_lb_C", REV_C, {"storm": {"broadcastThreshold": 30}})
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: object())
    actual = {"vlans": [{"id": 40, "name": "WiFi-prueba"}], "storm": {"broadcastThreshold": 30}}
    monkeypatch.setattr(meraki_lb, "foto", lambda c, r, o: actual)
    por_ref = {c["ref"]: c for c in historial.cambios()}
    with pytest.raises(GuardaError, match="cambió después de esa carga en vlans"):
        acciones.plan_revertir_cambio(sesion, por_ref["2026-10-26_185701_lb_A"]["id"])
    plan = acciones.plan_revertir_cambio(sesion, por_ref["2026-10-28_164745_lb_C"]["id"])
    assert plan.titulo.endswith("164745_lb_C")  # storm no cambió: se puede revertir


def test_solo_se_revierte_el_cambio_mas_nuevo_de_cada_lugar(monkeypatch):
    sesion = acciones.Sesion(dict(CONFIG))
    for carpeta in ("2026-10-26_185701_lb_A", "2026-10-28_164322_lb_C", "2026-10-28_164745_lb_C"):
        _carga(carpeta, REV_C, {"storm": {}})
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: object())
    monkeypatch.setattr(meraki_lb, "foto", lambda c, r, o: {"storm": {}})
    por_ref = {c["ref"]: c for c in historial.cambios()}
    assert por_ref["2026-10-28_164745_lb_C"]["revertible"]
    assert not por_ref["2026-10-28_164322_lb_C"]["revertible"]  # hay uno más nuevo en la etapa C
    assert por_ref["2026-10-26_185701_lb_A"]["revertible"]  # el único de la etapa A
    with pytest.raises(GuardaError, match="más nuevos"):
        acciones.plan_revertir_cambio(sesion, por_ref["2026-10-28_164322_lb_C"]["id"])
    assert acciones.plan_lb_meraki_revertir(sesion).titulo.endswith("164745_lb_C")
    historial.marcar(por_ref["2026-10-28_164745_lb_C"]["id"], "revertido")
    assert historial.buscar(por_ref["2026-10-28_164322_lb_C"]["id"])["revertible"]


def test_fechas_del_registro_quedan_en_hora_local():
    nucleo.registrar("línea base syslog (web)", None, "/root/rollback-lb-syslog-1.sh")
    fila = historial.cambios()[0]
    assert not fila["fecha"].endswith("UTC") and len(fila["fecha"]) == 19


def test_compensado_y_aceptado_no_cuentan_como_corregido():
    fila = {"id": "", "equipo": "Meraki", "titulo": "t", "severidad": "Alta", "responsable": "R4"}
    antes = {(i, "Meraki"): {**fila, "id": i, "estado": "falla"} for i in ("MRK-13", "MRK-08", "X")}
    ahora: dict = {}
    mitigados = {
        ("MRK-13", "Meraki"): {**fila, "id": "MRK-13", "estado": "compensado", "severidad": "Baja"},
        ("MRK-08", "Meraki"): {**fila, "id": "MRK-08", "estado": "riesgo_aceptado"},
    }
    comp = auditoria_formal.comparar(antes, ahora, mitigados)
    assert [r["id"] for r in comp["corregido"]] == ["X"]
    assert [r["id"] for r in comp["compensado"]] == ["MRK-13"]
    assert [r["id"] for r in comp["aceptado"]] == ["MRK-08"]
