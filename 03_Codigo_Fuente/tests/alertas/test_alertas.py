"""OE4: notificación de desviaciones (pieza A) y ventanas de mantenimiento (pieza B).

La CI nunca llama a Telegram ni a Teams: el canal es un doble en memoria o ``httpx.post``
reemplazado con ``monkeypatch``.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest

from netenforcer import alertas
from netenforcer.alertas import Notificador, canal_desde, severidad_de
from netenforcer.alertas.base import Aviso
from netenforcer.alertas.canales import CanalTeams, CanalTelegram
from netenforcer.alertas.formato import formatear, limpiar_linea
from netenforcer.alertas.mantenimiento import (
    Ventana,
    VentanaInvalida,
    cargar_ventanas,
    parse_ventana,
    ventana_vigente,
)
from netenforcer.config.settings import Settings
from netenforcer.dashboard import audit_log
from netenforcer.dashboard.audit_log import Finding, Snapshot
from tests.dashboard.test_audit_log import FakeStore

CHILE = timezone(timedelta(hours=-3))
T0 = datetime(2026, 11, 21, 5, 30, tzinfo=timezone.utc)  # sábado 02:30 en Chile
BGP = "neighbor 203.0.113.1 route-map RM-ISP-IN in"
DESC = "description enlace hacia acc2"  # severidad baja (frr)
REPO = Path(__file__).resolve().parents[3]


class CanalFalso:
    """Guarda los avisos; ``fallas`` envíos seguidos lanzan error antes de aceptar."""

    nombre = "falso"

    def __init__(self, fallas: int = 0) -> None:
        self.avisos: list[Aviso] = []
        self.fallas = fallas
        self.intentos = 0

    def enviar(self, aviso: Aviso) -> None:
        self.intentos += 1
        if self.fallas:
            self.fallas -= 1
            raise httpx.ConnectError("sin red")
        self.avisos.append(aviso)


def _settings(**kw: Any) -> Settings:
    base = {
        "alert_channel": "telegram",
        "telegram_bot_token": "token-de-prueba",
        "telegram_chat_id": "-100",
        "noc_public_url": "https://noc.example.org",
        "netenforcer_ambiente": "prd",
    }
    base.update(kw)
    return Settings(_env_file=None, **base)


def _drift(host: str, line: str, user: str | None = "giovanni", op: str = "removed") -> Finding:
    return Finding(
        key=f"drift|{host}|{op}|{line}",
        category="drift",
        host_id=host,
        description="Línea eliminada" if op == "removed" else "Línea agregada",
        operation=op,
        line=line,
        username=user,
        channel="ssh" if user else None,
        changed_at=T0,
    )


def _ronda(
    store: FakeStore,
    findings: list[Finding],
    canal: CanalFalso,
    *,
    notif: Notificador,
    settings: Settings | None = None,
    now: datetime = T0,
    ventanas: list[Ventana] | None = None,
    booting: bool = False,
) -> int:
    """Un barrido: ``sync`` y luego ``notificar``, como hace ``scan()``."""
    settings = settings or _settings()
    snap = Snapshot({f.key: f for f in findings}, {f.host_id for f in findings} | {"r1"}, True)
    nuevos: list[tuple[str, Finding, str | None]] = []
    audit_log.sync(store, snap, now, booting=booting, ventanas=ventanas or [], nuevos=nuevos)
    return notif.notificar(
        nuevos,
        settings,
        store,
        ventanas=ventanas or [],
        booting=booting,
        now=now,
        canal=canal,
    )


# --------------------------------------------------------------------------- pieza A


def test_drift_alto_nuevo_genera_un_aviso_con_el_texto_esperado() -> None:
    store, canal = FakeStore(), CanalFalso()
    assert _ronda(store, [_drift("r1", BGP)], canal, notif=Notificador()) == 1
    texto = formatear(canal.avisos[0])
    assert texto.splitlines()[0] == "⚠️ NetEnforcer · PRD — desviación ALTA en r1"
    assert f"➖ {BGP}" in texto
    # El ID lo pone la base con la fecha real del registro (DR-MMDD-NNN).
    assert re.search(r"Usuario: giovanni · 21/11 02:30 · DR-\d{4}-001", texto)
    assert "Ver en el NOC: https://noc.example.org (pestaña Historial)" in texto


def test_hallazgo_abierto_no_se_vuelve_a_avisar() -> None:
    store, canal, notif = FakeStore(), CanalFalso(), Notificador()
    _ronda(store, [_drift("r1", BGP)], canal, notif=notif)
    assert (
        _ronda(store, [_drift("r1", BGP)], canal, notif=notif, now=T0 + timedelta(seconds=20)) == 0
    )
    assert len(canal.avisos) == 1


def test_severidad_baja_no_se_avisa_y_el_minimo_se_configura() -> None:
    store, canal = FakeStore(), CanalFalso()
    assert _ronda(store, [_drift("r4", DESC)], canal, notif=Notificador()) == 0
    store2 = FakeStore()
    baja = _settings(alert_min_severity="low")
    assert _ronda(store2, [_drift("r4", DESC)], canal, notif=Notificador(), settings=baja) == 1


def test_lote_de_cinco_equipos_genera_un_mensaje_por_equipo() -> None:
    store, canal = FakeStore(), CanalFalso()
    lote = [_drift(h, BGP) for h in ("r1", "r2", "r3", "r4")]
    lote += [
        _drift("r1", "neighbor 203.0.113.1 remote-as 65010"),
        _drift("fwa", "-A FORWARD -j DROP"),
    ]
    assert _ronda(store, lote, canal, notif=Notificador()) == 5
    assert [a.host_id for a in canal.avisos] == ["fwa", "r1", "r2", "r3", "r4"]
    r1 = next(a for a in canal.avisos if a.host_id == "r1")
    assert len(r1.lineas) == 2 and len(r1.event_ids) == 2


def test_durante_el_arranque_no_se_avisa() -> None:
    store, canal = FakeStore(), CanalFalso()
    assert _ronda(store, [_drift("r1", BGP)], canal, notif=Notificador(), booting=True) == 0
    assert store.rows == []  # sync tampoco guarda hallazgos en el arranque


def test_sin_canal_configurado_no_se_envia_nada(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[Any] = []
    monkeypatch.setattr(httpx, "post", lambda *a, **k: llamadas.append(a))
    apagado = _settings(alert_channel="")
    assert canal_desde(apagado) is None
    store = FakeStore()
    snap = Snapshot({"k": _drift("r1", BGP)}, {"r1"}, True)
    nuevos: list[tuple[str, Finding, str | None]] = []
    audit_log.sync(store, snap, T0, nuevos=nuevos)
    assert Notificador().notificar(nuevos, apagado, store, now=T0) == 0
    assert llamadas == []


def test_canal_incompleto_queda_apagado_con_advertencia(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert canal_desde(_settings(telegram_bot_token="")) is None
    assert "sin configuración completa" in caplog.text


def test_si_el_canal_falla_se_registra_y_se_reintenta_una_vez(
    caplog: pytest.LogCaptureFixture,
) -> None:
    store, notif = FakeStore(), Notificador()
    canal = CanalFalso(fallas=1)
    with caplog.at_level(logging.WARNING):
        assert _ronda(store, [_drift("r1", BGP)], canal, notif=notif) == 0
    assert "se reintenta" in caplog.text and "token-de-prueba" not in caplog.text
    assert (
        _ronda(store, [_drift("r1", BGP)], canal, notif=notif, now=T0 + timedelta(seconds=20)) == 1
    )
    # Si el reintento también falla, se descarta (no se acumulan mensajes viejos).
    canal2, notif2 = CanalFalso(fallas=2), Notificador()
    _ronda(FakeStore(), [_drift("r2", BGP)], canal2, notif=notif2)
    _ronda(FakeStore(), [], canal2, notif=notif2)
    assert notif2.reintentos == [] and canal2.avisos == []


def test_el_aviso_espera_al_usuario_hasta_60_s() -> None:
    store, canal, notif = FakeStore(), CanalFalso(), Notificador()
    f = _drift("r1", BGP, user=None)
    assert _ronda(store, [f], canal, notif=notif) == 0  # sin usuario todavía
    # La atribución tardía completa el usuario en la base: el aviso sale con él.
    store.rows[0]["username"] = "constanza"
    assert _ronda(store, [f], canal, notif=notif, now=T0 + timedelta(seconds=20)) == 1
    assert canal.avisos[0].usuarios == ["constanza"]

    otro = _drift("r2", BGP, user=None)
    _ronda(store, [otro], canal, notif=notif, now=T0 + timedelta(seconds=40))
    assert _ronda(store, [otro], canal, notif=notif, now=T0 + timedelta(seconds=80)) == 0
    assert _ronda(store, [otro], canal, notif=notif, now=T0 + timedelta(seconds=100)) == 1
    assert "Usuario: en búsqueda" in formatear(canal.avisos[-1])


def test_enlace_caido_se_avisa_sin_esperar_usuario() -> None:
    store, canal = FakeStore(), CanalFalso()
    caido = Finding(
        key="enlace|l1|down",
        category="enlace",
        host_id="l1",
        state="down",
        description="Perimetral 1 (Port 2) ↔ NE-LAB-AP1-P1: enlace caído",
    )
    assert _ronda(store, [caido], canal, notif=Notificador()) == 1
    texto = formatear(canal.avisos[0])
    assert "enlace caído" in texto.splitlines()[0] and "Usuario" not in texto


def test_severidad_de_cada_tipo_de_hallazgo() -> None:
    s = _settings()
    assert severidad_de(_drift("r1", BGP), s) == "high"
    assert severidad_de(_drift("r4", DESC), s) == "low"
    assert severidad_de(_drift("meraki-q2dx-1", "vlan 40 name X"), s) == "medium"
    degradado = Finding(key="e", category="enlace", host_id="l", state="degraded", description="")
    assert severidad_de(degradado, s) == "medium"


def test_el_mensaje_no_lleva_secretos_ni_ip_publicas() -> None:
    assert (
        limpiar_linea("neighbor 10.0.0.2 password Sup3rClave") == "neighbor 10.0.0.2 password ****"
    )
    assert limpiar_linea("ip ospf message-digest-key 1 md5 abc123") == (
        "ip ospf message-digest-key 1 md5 ****"
    )
    assert limpiar_linea("vpn peer 8.8.8.8 psk xyz") == "vpn peer x.x.x.x psk ****"
    assert limpiar_linea(BGP) == BGP  # 203.0.113.0/24 es de documentación
    larga = limpiar_linea("route-map " + "x" * 300)
    assert len(larga) == 160 and larga.endswith("…")
    aviso = Aviso(
        "PRD", "r1", "high", [f"➖ {i}" for i in range(12)], event_ids=["a", "b", "c", "d"]
    )
    texto = formatear(aviso)
    assert "… y 2 más" in texto and "a, b, c (+1)" in texto


def test_canal_telegram_y_teams_arman_la_solicitud(monkeypatch: pytest.MonkeyPatch) -> None:
    vistos: list[tuple[str, dict[str, Any]]] = []

    def post(url: str, json: dict[str, Any], timeout: float) -> httpx.Response:
        vistos.append((url, json))
        return httpx.Response(200, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    aviso = Aviso("PRD", "r1", "high", [f"➖ {BGP}"], ["giovanni"], "21/11 02:30", ["DR-1"])
    CanalTelegram("T", "-100").enviar(aviso)
    CanalTeams("https://flujo.example.org/x").enviar(aviso)
    assert vistos[0][0] == "https://api.telegram.org/botT/sendMessage"
    assert vistos[0][1]["chat_id"] == "-100" and BGP in vistos[0][1]["text"]
    tarjeta = vistos[1][1]["attachments"][0]["content"]
    assert tarjeta["type"] == "AdaptiveCard" and len(tarjeta["body"]) == 3
    assert isinstance(canal_desde(_settings()), CanalTelegram)
    teams = _settings(alert_channel="teams", teams_workflow_url="https://flujo.example.org/x")
    assert isinstance(canal_desde(teams), CanalTeams)


def test_scan_termina_aunque_el_canal_falle(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    store = FakeStore()
    f = _drift("r1", BGP)
    monkeypatch.setattr(
        audit_log, "take_snapshot", lambda s=None: Snapshot({f.key: f}, {"r1"}, True)
    )
    monkeypatch.setattr(audit_log, "lab_boot_block_reason", lambda: None)
    monkeypatch.setattr(audit_log, "_late_attribution", lambda store, settings: 0)
    monkeypatch.setattr(audit_log, "ventanas_de", lambda settings: [])
    monkeypatch.setattr(audit_log, "notificador", Notificador())

    def falla(*a: Any, **k: Any) -> httpx.Response:
        raise httpx.ConnectError("sin red")

    monkeypatch.setattr(httpx, "post", falla)
    with caplog.at_level(logging.WARNING):
        stats = audit_log.scan(_settings(), store)
    assert stats is not None and stats["nuevos"] == 1 and stats["avisos"] == 0
    assert "no se pudo enviar por telegram" in caplog.text


# --------------------------------------------------------------------------- pieza B

CHG = {
    "ticket": "CHG-1234",
    "equipos": ["r1", "r2"],
    "desde": "2026-11-21T02:00:00-03:00",
    "hasta": "2026-11-21T04:00:00-03:00",
    "responsable": "constanza",
    "motivo": "Actualizar el filtro de prefijos hacia ISP1",
}


def test_los_cuatro_casos_de_la_ventana() -> None:
    ventanas = [parse_ventana(CHG)]
    store, canal, notif = FakeStore(), CanalFalso(), Notificador()
    # 1. r1 a las 02:30 dentro de CHG-1234: queda marcado y no hay aviso.
    assert _ronda(store, [_drift("r1", BGP)], canal, notif=notif, ventanas=ventanas) == 0
    assert store.rows[0]["maintenance_ticket"] == "CHG-1234"
    # 3. fwa a las 02:30: no está en el ticket, evento normal con aviso.
    fwa = _drift("fwa", "-A FORWARD -j DROP")
    assert _ronda(store, [_drift("r1", BGP), fwa], canal, notif=notif, ventanas=ventanas) == 1
    assert "maintenance_ticket" not in store.rows[1]
    # 2. r1 a las 04:30 (otra línea): la ventana terminó, evento normal y aviso.
    #    4. y como r1 sigue distinto con el ticket, llega el recordatorio.
    tarde = T0 + timedelta(hours=2)
    r1_tarde = _drift("r1", "neighbor 203.0.113.1 remote-as 65010")
    enviados = _ronda(
        store, [_drift("r1", BGP), fwa, r1_tarde], canal, notif=notif, now=tarde, ventanas=ventanas
    )
    assert enviados == 2
    textos = [formatear(a) for a in canal.avisos]
    assert "remote-as 65010" in textos[1]
    assert "recordatorio del mantenimiento CHG-1234" in textos[2]
    assert "Actualizar SoT" in textos[2]
    # El recordatorio sale una sola vez y la ventana no aprobó nada: el drift sigue abierto.
    siguen = [_drift("r1", BGP), fwa, r1_tarde]
    assert _ronda(store, siguen, canal, notif=notif, now=tarde, ventanas=ventanas) == 0
    assert not store.rows[0].get("resolved_at")


def test_recordatorio_de_una_ventana_meraki_alcanza_al_equipo_del_sitio() -> None:
    """Prueba PRD 16/11: la ventana dice «meraki» y el drift queda en ``meraki-<serial>``."""
    v = parse_ventana({**CHG, "equipos": ["meraki"]})
    store, canal, notif = FakeStore(), CanalFalso(), Notificador()
    sw = _drift("meraki-q2dx-1", "switch-port Perimetral 1 2 enabled name SCL01-AP-prueba")
    assert _ronda(store, [sw], canal, notif=notif, ventanas=[v]) == 0
    tarde = T0 + timedelta(hours=2)
    assert _ronda(store, [sw], canal, notif=notif, now=tarde, ventanas=[v]) == 1
    assert "recordatorio del mantenimiento CHG-1234" in formatear(canal.avisos[0])
    assert "meraki-q2dx-1" in formatear(canal.avisos[0])


def test_meraki_cubre_los_equipos_del_sitio_y_la_evidencia_lo_dice() -> None:
    v = parse_ventana({**CHG, "equipos": ["meraki"]})
    assert ventana_vigente("meraki-q2dx-1", T0, [v]) is v
    assert ventana_vigente("r1", T0, [v]) is None
    store = FakeStore()
    _ronda(
        store,
        [_drift("meraki-q2dx-1", "vlan 40 name X")],
        CanalFalso(),
        notif=Notificador(),
        ventanas=[v],
    )
    api = audit_log.to_api(store.rows[0])
    assert api["maintenanceTicket"] == "CHG-1234"
    texto = audit_log.evidence_text(
        store.rows, store=store, device=None, exporter="x", exporter_ip=""
    )
    assert "Mantenimiento: dentro de la ventana CHG-1234" in texto


@pytest.mark.parametrize(
    ("cambio", "error"),
    [
        ({"ticket": ""}, "sin ticket"),
        ({"hasta": "2026-11-21T11:00:00-03:00"}, "más de 8 h"),
        ({"desde": "2026-11-21T02:00:00"}, "zona horaria"),
        ({"hasta": "2026-11-21T01:00:00-03:00"}, "posterior"),
        ({"equipos": []}, "sin equipos"),
        ({"equipos": ["r9"]}, "fuera del inventario"),
        ({"desde": "mañana"}, "fecha ISO"),
    ],
)
def test_ventana_invalida_se_rechaza(cambio: dict[str, Any], error: str) -> None:
    with pytest.raises(VentanaInvalida, match=error):
        parse_ventana({**CHG, **cambio}, ["r1", "r2", "fwa", "meraki"])


def test_cargar_ventanas_omite_las_invalidas_y_sin_archivo_no_hay(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert cargar_ventanas(tmp_path / "no-existe.yaml") == []
    archivo = tmp_path / "mantenimientos.yaml"
    archivo.write_text(
        "- ticket: CHG-1\n  equipos: r1\n  desde: 2026-11-21T02:00:00-03:00\n"
        "  hasta: 2026-11-21T03:00:00-03:00\n"
        "- ticket: CHG-2\n  equipos: [r1]\n  desde: 2026-11-21T02:00:00\n"
        "  hasta: 2026-11-21T03:00:00\n",
        encoding="utf-8",
    )
    with caplog.at_level(logging.WARNING):
        ventanas = cargar_ventanas(archivo, ["r1"])
    assert [v.ticket for v in ventanas] == ["CHG-1"] and ventanas[0].equipos == ("r1",)
    assert "CHG-2" in caplog.text
    archivo.write_text("ticket: CHG-1\n", encoding="utf-8")
    assert cargar_ventanas(archivo) == []
    archivo.write_text("- [", encoding="utf-8")
    assert cargar_ventanas(archivo) == []


def test_ventanas_de_lee_el_archivo_configurado(tmp_path: Path) -> None:
    archivo = tmp_path / "m.yaml"
    archivo.write_text(
        "- ticket: CHG-9\n  equipos: [r1]\n  desde: 2026-11-21T02:00:00-03:00\n"
        "  hasta: 2026-11-21T03:00:00-03:00\n",
        encoding="utf-8",
    )
    assert [v.ticket for v in alertas.ventanas_de(_settings(maintenance_file=str(archivo)))] == [
        "CHG-9"
    ]
    assert _settings().maintenance_path.name == "mantenimientos.yaml"


def test_el_archivo_de_la_sot_es_valido() -> None:
    """La CI rechaza una ventana mal declarada en ``04_Source_of_Truth/mantenimientos.yaml``."""
    import yaml

    from netenforcer.config.sot_registry import iter_entries

    archivo = REPO / "04_Source_of_Truth" / "mantenimientos.yaml"
    data = yaml.safe_load(archivo.read_text(encoding="utf-8")) or []
    assert isinstance(data, list)
    validos = [e.host_id for e in iter_entries()]
    for raw in data:
        parse_ventana(raw, validos)
