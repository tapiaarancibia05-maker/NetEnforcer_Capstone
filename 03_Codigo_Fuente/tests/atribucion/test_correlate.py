"""Tests de la atribución: cruce del drift con el syslog del lab (quién y cuándo).

Sin Docker, sin EC2 y sin red: el syslog y los extracts son textos de prueba.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from netenforcer.atribucion.correlate import (
    attach_api_source_ips,
    build_reports,
    correlate_host,
    correlate_meraki_host,
    default_attribution_hosts,
    diff_hosts,
    latest_extract,
    parse_syslog,
    render_text,
    write_json_report,
)
from netenforcer.config.settings import Settings
from netenforcer.diff_engine.compare import DiffResult, compare_configs

SOT_R1 = "hostname r1\ninterface eth1\nip address 10.1.12.1/24\nexit\n"
RUNNING_R1_DRIFT = SOT_R1 + "interface eth9\ndescription NO_AUTORIZADO\nexit\n"

LOGIN_OK = (
    "Oct 12 10:00:00 r1 device-auth: user=operador1 result=success " "at=2026-10-12T10:00:00Z"
)
LOGIN_FAIL = (
    "Oct 12 09:59:00 r1 device-auth: user=intruso result=failure " "at=2026-10-12T09:59:00Z"
)
CONFIG_CHANGE = (
    "Oct 12 10:05:00 r1 device-config: by=operador1 cmd=interface " "at=2026-10-12T10:05:00Z"
)
CONFIG_WITH_LINE = (
    "Oct 12 10:05:00 r1 device-config: by=operador1 "
    "cmd='description NO_AUTORIZADO' from=10.2.10.10 at=2026-10-12T10:05:00Z"
)
LOGIN_WITH_IP = (
    "Oct 12 10:00:00 r1 device-auth: user=operador1 result=success "
    "from=10.2.10.10 at=2026-10-12T10:00:00Z"
)


@pytest.fixture
def workspace(tmp_path: Path) -> Settings:
    """SoT y extracts temporales para r1 y r2."""
    sot_root = tmp_path / "04_Source_of_Truth"
    (sot_root / "frr").mkdir(parents=True)
    (sot_root / "frr" / "r1.conf").write_text(SOT_R1, encoding="utf-8")
    (sot_root / "frr" / "r2.conf").write_text("hostname r2\n", encoding="utf-8")
    extracts = tmp_path / "extracted_configs"
    extracts.mkdir()
    return Settings(
        sot_root=sot_root,
        extracted_configs_dir=extracts,
        state_dir=tmp_path / "state",
    )


def _diff(running: str = RUNNING_R1_DRIFT) -> DiffResult:
    return compare_configs("r1", SOT_R1, running, kind="frr")


# --- latest_extract ---------------------------------------------------------


def test_latest_extract_prefers_aws_files(tmp_path: Path) -> None:
    """Si hay extracts del lab EC2 (*_aws.txt), gana el más reciente de esos."""
    (tmp_path / "r1_20261001T000000Z_aws.txt").write_text("a", encoding="utf-8")
    (tmp_path / "r1_20261002T000000Z_aws.txt").write_text("b", encoding="utf-8")
    (tmp_path / "r1_20261009T000000Z.txt").write_text("c", encoding="utf-8")

    assert latest_extract(tmp_path, "r1") == tmp_path / "r1_20261002T000000Z_aws.txt"


def test_latest_extract_falls_back_to_plain_files(tmp_path: Path) -> None:
    """Sin *_aws.txt usa el extract local más reciente."""
    (tmp_path / "r2_20261001T000000Z.txt").write_text("a", encoding="utf-8")
    (tmp_path / "r2_20261005T000000Z.txt").write_text("b", encoding="utf-8")

    assert latest_extract(tmp_path, "r2") == tmp_path / "r2_20261005T000000Z.txt"


def test_latest_extract_meraki_uses_latest_txt(tmp_path: Path) -> None:
    """Meraki guarda su snapshot vigente en meraki/latest.txt."""
    (tmp_path / "meraki").mkdir()
    latest = tmp_path / "meraki" / "latest.txt"
    latest.write_text("device MX", encoding="utf-8")

    assert latest_extract(tmp_path, "meraki") == latest


def test_latest_extract_returns_none_without_files(tmp_path: Path) -> None:
    """Sin extracts no inventa una ruta."""
    assert latest_extract(tmp_path, "r3") is None
    assert latest_extract(tmp_path, "meraki") is None


# --- parse_syslog -----------------------------------------------------------


def test_parse_syslog_keeps_only_attribution_lines() -> None:
    """Ignora líneas vacías, tags ajenos y líneas que no calzan con el formato."""
    text = "\n".join(
        [
            "",
            LOGIN_OK,
            "Oct 12 10:01:00 r1 sshd: Accepted password for root",
            "device-config sin formato syslog",
            CONFIG_CHANGE,
            "Oct 12 10:06:00 fw1 fw1-config: by=operador2 at=2026-10-12T10:06:00Z",
        ]
    )

    events = parse_syslog(text)

    assert [e.tag for e in events] == ["device-auth", "device-config", "fw1-config"]
    login, change, fw = events
    assert login.host == "r1"
    assert login.user == "operador1"
    assert login.ts_iso == "2026-10-12T10:00:00Z"
    assert login.fields["result"] == "success"
    assert change.user == "operador1"  # sale de by= cuando no hay user=
    assert fw.host == "fw1"


# --- correlate_host ---------------------------------------------------------


def test_correlate_high_confidence_with_login_and_config() -> None:
    """Login RADIUS + device-config del mismo usuario = confianza alta."""
    events = parse_syslog("\n".join([LOGIN_FAIL, LOGIN_OK, CONFIG_CHANGE]))

    report = correlate_host("r1", _diff(), events)

    att = report.attribution
    assert report.has_drift is True
    assert att["user"] == "operador1"
    assert att["confidence"] == "high"
    assert att["login_log"] == LOGIN_OK
    assert att["config_log"] == CONFIG_CHANGE
    assert att["failed_logins_recent"] == 1
    assert "Usuario identificado" in att["notes"]
    assert report.diff["changes"][0]["operation"] == "insert"
    # T4: hereda usuario del host en cada línea (syslog genérico sin cmd exacto).
    assert att["changes"]
    assert all(c["operation"] == "added" for c in att["changes"])
    assert all(c["user"] == "operador1" for c in att["changes"])
    assert all(c["channel"] == "ssh" for c in att["changes"])


def test_correlate_line_match_raises_confidence_and_source_ip() -> None:
    """Si device-config menciona la línea, confidence=high y trae sourceIp."""
    events = parse_syslog("\n".join([LOGIN_WITH_IP, CONFIG_WITH_LINE]))

    report = correlate_host("r1", _diff(), events)

    line_rows = report.attribution["changes"]
    hit = next(c for c in line_rows if "NO_AUTORIZADO" in c["line"])
    assert hit["confidence"] == "high"
    assert hit["sourceIp"] == "10.2.10.10"
    assert hit["ts"] == "2026-10-12 10:05:00"
    assert hit["evidence"] == CONFIG_WITH_LINE


def test_correlate_skips_login_after_change_and_other_users() -> None:
    """Un login posterior al cambio o de otro usuario no explica el drift."""
    later_login = (
        "Oct 12 10:30:00 r1 device-auth: user=operador1 result=success " "at=2026-10-12T10:30:00Z"
    )
    other_user = (
        "Oct 12 10:02:00 r1 device-auth: user=operador2 result=success " "at=2026-10-12T10:02:00Z"
    )
    events = parse_syslog("\n".join([LOGIN_OK, other_user, CONFIG_CHANGE, later_login]))

    report = correlate_host("r1", _diff(), events)

    assert report.attribution["login_log"] == LOGIN_OK
    assert report.attribution["confidence"] == "high"


def test_correlate_uses_last_login_when_none_matches() -> None:
    """Si ningún login cuadra con el cambio, usa el último login exitoso."""
    later_login = (
        "Oct 12 10:30:00 r1 device-auth: user=operador1 result=success " "at=2026-10-12T10:30:00Z"
    )
    events = parse_syslog("\n".join([CONFIG_CHANGE, later_login]))

    report = correlate_host("r1", _diff(), events)

    assert report.attribution["login_log"] == later_login
    assert report.attribution["confidence"] == "high"


def test_correlate_medium_confidence_with_config_only() -> None:
    """Solo device-config, sin login: se conoce al usuario pero no hay correlación completa."""
    events = parse_syslog(CONFIG_CHANGE)

    report = correlate_host("r1", _diff(), events)

    assert report.attribution["user"] == "operador1"
    assert report.attribution["login_log"] is None
    assert report.attribution["confidence"] == "medium"
    assert "Correlacion parcial" in report.attribution["notes"]


def test_correlate_login_only_with_drift() -> None:
    """Drift sin device-config: el último login exitoso es el sospechoso (medio)."""
    events = parse_syslog(LOGIN_OK)

    report = correlate_host("r1", _diff(), events)

    assert report.attribution["user"] == "operador1"
    assert report.attribution["confidence"] == "medium"


def test_correlate_login_without_user_is_low() -> None:
    """Un login sin usuario identificable deja la confianza en baja."""
    anonymous = "Oct 12 10:00:00 r1 device-auth: result=success at=2026-10-12T10:00:00Z"
    events = parse_syslog(anonymous)

    report = correlate_host("r1", _diff(), events)

    assert report.attribution["user"] is None
    assert report.attribution["confidence"] == "low"


def test_correlate_without_drift_does_not_blame_anyone() -> None:
    """Sin drift no se busca responsable aunque haya logins."""
    events = parse_syslog(LOGIN_OK)

    report = correlate_host("r1", _diff(running=SOT_R1), events)

    assert report.has_drift is False
    assert report.attribution["user"] is None
    assert report.attribution["confidence"] == "none"
    assert report.attribution["notes"].startswith("Sin drift")


def test_correlate_ignores_unparseable_timestamps() -> None:
    """Timestamps inválidos no rompen la correlación."""
    bad_login = "Oct 12 10:00:00 r1 device-auth: user=operador1 result=success at=ayer"
    bad_change = "Oct 12 10:05:00 r1 device-config: by=operador1 at=no-es-fecha"
    events = parse_syslog("\n".join([bad_login, bad_change]))

    report = correlate_host("r1", _diff(), events)

    assert report.attribution["confidence"] == "high"


# --- diff_hosts / build_reports ---------------------------------------------


def test_diff_hosts_skips_unknown_missing_sot_and_missing_extract(workspace: Settings) -> None:
    """Solo compara hosts registrados, con SoT y con extract."""
    extracts = workspace.extracted_configs_dir
    (extracts / "r1_20261012T100000Z.txt").write_text(RUNNING_R1_DRIFT, encoding="utf-8")
    (extracts / "r3_20261012T100000Z.txt").write_text("hostname r3\n", encoding="utf-8")

    results = diff_hosts(["r1", "r2", "r3", "no-existe"], workspace)

    assert [host for host, _ in results] == ["r1"]
    assert results[0][1].has_drift is True


def test_build_reports_end_to_end(workspace: Settings) -> None:
    """Syslog + SoT + extract producen un informe por host comparado."""
    extracts = workspace.extracted_configs_dir
    (extracts / "r1_20261012T100000Z.txt").write_text(RUNNING_R1_DRIFT, encoding="utf-8")
    (extracts / "r2_20261012T100000Z.txt").write_text("hostname r2\n", encoding="utf-8")
    (workspace.sot_root / "meraki").mkdir()
    (workspace.sot_root / "meraki" / "netenforcer_duoc.txt").write_text(
        "organization demo\n", encoding="utf-8"
    )
    (extracts / "meraki").mkdir()
    (extracts / "meraki" / "latest.txt").write_text("organization demo\n", encoding="utf-8")
    (extracts / "meraki" / "latest.json").write_text(
        json.dumps({"organizations": [{"configuration_changes": []}]}),
        encoding="utf-8",
    )

    reports = build_reports(
        "\n".join([LOGIN_OK, CONFIG_CHANGE]),
        default_attribution_hosts(),
        workspace,
    )

    by_host = {r.host: r for r in reports}
    assert {"r1", "r2", "meraki"} <= set(by_host)
    assert by_host["r1"].attribution["confidence"] == "high"
    assert by_host["r2"].has_drift is False
    assert by_host["meraki"].has_drift is False


def test_default_attribution_hosts_son_todos_los_equipos_con_sot() -> None:
    """Login RADIUS en todos los equipos (Msg 49 de R1): atribución para cada equipo con SoT."""
    from netenforcer.config.sot_registry import iter_entries

    hosts = default_attribution_hosts()
    assert hosts == [e.host_id for e in iter_entries()]
    assert {"r1", "r3", "fwa", "acc1", "sw-transito-aaa", "meraki"} <= set(hosts)


def test_correlate_meraki_matches_change_log_to_line() -> None:
    """Change log Meraki → changes[] con channel=meraki y adminEmail."""
    sot = "organization demo\nvlan 10\n name CORP\n"
    running = sot + "vlan 66\n name LAB\n"
    diff = compare_configs("meraki", sot, running, kind="meraki")
    events = [
        {
            "ts": "2026-10-28T20:00:00.000000Z",
            "adminEmail": "gio@example.com",
            "page": "VLANs",
            "label": "Added VLAN 66 LAB",
            "newValue": "66",
        }
    ]

    report = correlate_meraki_host(diff, change_events=events)

    assert report.has_drift is True
    assert report.attribution["user"] == "gio@example.com"
    rows = report.attribution["changes"]
    assert rows
    assert all(c["channel"] == "meraki" for c in rows)
    hit = next(c for c in rows if "66" in c["line"] or "LAB" in c["line"])
    assert hit["user"] == "gio@example.com"
    assert hit["confidence"] == "high"
    assert hit["sourceIp"] is None
    assert hit["ts"] == "2026-10-28 20:00:00"


_L7_PATH = "/api/v1/networks/N_1/appliance/firewall/l7FirewallRules"


def _cambio_api(ts: str, admin: str = "A1") -> dict:
    """Cambio «via API» tal como lo trae configurationChanges en PRD (12/11)."""
    return {
        "ts": ts,
        "adminId": admin,
        "adminEmail": "r4@example.org",
        "page": "via API",
        "label": f"PUT {_L7_PATH}",
    }


def _solicitud(ts: str, ip: str, admin: str = "A1", code: int = 200) -> dict:
    return {
        "ts": ts,
        "adminId": admin,
        "method": "PUT",
        "path": _L7_PATH,
        "responseCode": code,
        "sourceIp": ip,
    }


def test_meraki_cambio_por_api_toma_la_ip_de_apirequests() -> None:
    """Msg 54 de R4: el change log no trae la IP; su solicitud en apiRequests sí (~15 ms)."""
    cambio = _cambio_api("2026-11-12T15:04:45.850301Z")
    n = attach_api_source_ips(
        [cambio],
        [
            _solicitud("2026-11-12T15:04:31.904654Z", "203.0.113.50"),  # otro cambio, 14 s antes
            _solicitud("2026-11-12T15:04:45.864782Z", "198.51.100.7"),
        ],
    )
    assert n == 1 and cambio["sourceIp"] == "198.51.100.7"


def test_meraki_puerto_de_switch_por_api_toma_la_ip_por_serial() -> None:
    """El label de un puerto de switch es «Perimetral 2 / 15», no la ruta (PRD 12/11, 6 casos)."""
    cambio = {
        "ts": "2026-11-12T14:57:27.255Z",
        "adminId": "A1",
        "page": "via API",
        "label": "Perimetral 2 / 15",
    }
    otro_puerto = {**cambio, "label": "Perimetral 2 / 16"}
    solicitud = {
        **_solicitud("2026-11-12T14:57:27.325Z", "198.51.100.7"),
        "path": "/api/v1/devices/Q2XX-AAAA-0002/switch/ports/15",
    }
    devices = [
        {"serial": "Q2XX-AAAA-0001", "name": "Perimetral 1"},
        {"serial": "Q2XX-AAAA-0002", "name": "Perimetral 2"},
    ]
    assert attach_api_source_ips([cambio, otro_puerto], [solicitud], devices) == 1
    assert cambio["sourceIp"] == "198.51.100.7" and "sourceIp" not in otro_puerto
    # Sin la lista de equipos no hay cómo saber qué switch es: sin IP.
    sin_equipos = {**cambio}
    sin_equipos.pop("sourceIp")
    assert attach_api_source_ips([sin_equipos], [solicitud]) == 0


def test_meraki_sin_solicitud_que_calce_queda_sin_ip() -> None:
    """Otro admin, error HTTP, más de 10 s o cambio en el Dashboard web: nunca se adivina."""
    otro_admin = _cambio_api("2026-11-12T15:04:45Z", admin="A2")
    lejos = _cambio_api("2026-11-12T15:10:00Z")
    web = {"ts": "2026-11-12T15:04:45Z", "adminId": "A1", "page": "VLANs", "label": "Edited VLAN"}
    fallida = _cambio_api("2026-11-12T16:00:00Z")
    solicitudes = [
        _solicitud("2026-11-12T15:04:45.010Z", "198.51.100.7"),
        _solicitud("2026-11-12T16:00:00.010Z", "198.51.100.8", code=400),
    ]
    assert attach_api_source_ips([otro_admin, lejos, web, fallida], solicitudes) == 0
    assert not any("sourceIp" in c for c in (otro_admin, lejos, web, fallida))


def test_meraki_ip_llega_a_la_fila_y_al_informe(tmp_path: Path) -> None:
    """El snapshot guarda api_requests; la fila de drift y el informe muestran la IP."""
    old = (
        '{"l7FirewallRules":[{"policy":"deny","type":"applicationCategory",'
        '"value":{"id":"meraki:layer7/category/8"}}]}'
    )
    cambio = {
        **_cambio_api("2026-11-12T15:04:45.850301Z"),
        "oldValue": old,
        "newValue": '{"l7FirewallRules":[]}',
    }
    snap = {
        "organizations": [
            {
                "configuration_changes": [cambio],
                "api_requests": [_solicitud("2026-11-12T15:04:45.864782Z", "198.51.100.7")],
            }
        ]
    }
    (tmp_path / "meraki").mkdir()
    (tmp_path / "meraki" / "latest.json").write_text(json.dumps(snap), encoding="utf-8")
    sot = "firewall-l7 deny applicationCategory meraki:layer7/category/8\n"
    diff = compare_configs("meraki", sot, "", kind="meraki")

    report = correlate_meraki_host(diff, extract_dir=tmp_path)

    hit = next(c for c in report.attribution["changes"] if c["user"])
    assert hit["user"] == "r4@example.org" and hit["sourceIp"] == "198.51.100.7"
    assert report.attribution["source_ip"] == "198.51.100.7"


def test_meraki_switch_port_no_cruza_appliance_ports() -> None:
    """Msg 27 / DRIFT-AP1-MRK-05: switch-port no hereda un PUT appliance/ports/{n} anterior."""
    from netenforcer.atribucion.correlate import _line_attribution_meraki
    from netenforcer.diff_engine.compare import DiffResult, LineChange

    line = "switch-port Perimetral 1 2 disabled trunk vlan 100 voice None allowed all"
    diff = DiffResult(
        host="meraki",
        has_drift=True,
        equal_count=10,
        changes=[
            LineChange(operation="insert", line=line, severity="high"),
        ],
    )
    events = [
        {
            "ts": "2026-10-30T03:02:00.000000Z",
            "adminEmail": "otra@example.com",
            "page": "PUT /networks/N/appliance/ports/2",
            "label": "Updated appliance port 2",
        },
        {
            "ts": "2026-10-30T22:51:00.000000Z",
            "adminEmail": "r4@example.com",
            "page": "PUT /devices/Q2DX-XLMJ-7GGD/switch/ports/2",
            "label": "Updated switch port 2 on Perimetral 1",
        },
    ]

    rows = _line_attribution_meraki(diff, events)
    assert len(rows) == 1
    assert rows[0]["user"] == "r4@example.com"
    assert rows[0]["confidence"] == "high"
    assert "switch/ports/2" in (rows[0]["evidence"] or "")

    # Solo el evento del MX: no atribuir (mejor «No identificado»).
    rows_solo_mx = _line_attribution_meraki(diff, events[:1])
    assert rows_solo_mx[0]["user"] is None
    assert rows_solo_mx[0]["confidence"] == "none"

    report = correlate_meraki_host(diff, change_events=events[:1])
    assert report.attribution["user"] is None
    assert report.attribution["confidence"] == "none"


def test_meraki_label_switch_y_puerto_toma_el_mas_reciente() -> None:
    """Change log del Dashboard: «Perimetral 1 / 2»; gana el cambio más reciente."""
    from netenforcer.atribucion.correlate import _line_attribution_meraki
    from netenforcer.diff_engine.compare import DiffResult, LineChange

    line = "switch-port Perimetral 1 2 disabled trunk vlan 100 voice None allowed 40,50,100"
    diff = DiffResult(
        host="meraki",
        has_drift=True,
        equal_count=10,
        changes=[LineChange(operation="insert", line=line, severity="high")],
    )
    events = [
        {
            "ts": "2026-11-04T14:55:07.160681Z",
            "adminName": "ISIDORA",
            "page": "Switch ports",
            "label": "Perimetral 1 / 2",
            "oldValue": '{"Port":"enabled"}',
            "newValue": '{"Port":"disabled"}',
        },
        {
            "ts": "2026-11-04T02:45:32.058769Z",
            "adminName": "Giovanni",
            "page": "via API",
            "label": "Perimetral 1 / 2",
            "newValue": '{"portId":"2","vlan":100}',
        },
        {
            "ts": "2026-11-04T15:00:00.000000Z",
            "adminName": "Otro",
            "page": "Switch ports",
            "label": "Perimetral 2 / 2",
        },
    ]
    rows = _line_attribution_meraki(diff, events)
    assert rows[0]["user"] == "ISIDORA"
    assert rows[0]["confidence"] == "high"


# --- render_text / write_json_report ----------------------------------------


def test_render_text_variants() -> None:
    """El informe de consola distingue usuario confirmado, probable y desconocido."""
    high = correlate_host("r1", _diff(), parse_syslog("\n".join([LOGIN_OK, CONFIG_CHANGE])))
    medium = correlate_host("r2", _diff(), parse_syslog(CONFIG_CHANGE.replace(" r1 ", " r2 ")))
    unknown = correlate_host("r3", _diff(), [])

    text = render_text([high, medium, unknown])

    assert "Usuario: operador1" in text
    assert "Usuario probable: operador1" in text
    assert "Usuario: no identificado en syslog" in text
    assert "EXTRA en equipo" in text
    assert "Login:" in text and "Cambio:" in text
    assert "Resumen: hay drift" in text


def test_render_text_without_drift() -> None:
    """Sin drift el resumen lo dice explícitamente."""
    ok = correlate_host("r1", _diff(running=SOT_R1), [])

    text = render_text([ok])

    assert "Estado: OK" in text
    assert "Resumen: sin drift" in text


def test_render_text_marks_missing_lines() -> None:
    """Una línea de la SoT que ya no está en el equipo se informa como FALTA."""
    missing = compare_configs("r1", SOT_R1, "hostname r1\n", kind="frr")

    text = render_text([correlate_host("r1", missing, [])])

    assert "FALTA en equipo" in text


def test_write_json_report_creates_parent_dirs(tmp_path: Path) -> None:
    """El JSON queda en disco con el esquema esperado por la API del dashboard."""
    report = correlate_host("r1", _diff(), parse_syslog("\n".join([LOGIN_OK, CONFIG_CHANGE])))
    out = tmp_path / "attribution" / "latest.json"

    write_json_report([report], out)

    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["schema"] == "netenforcer.attribution_report.v1"
    assert payload["hosts"][0]["host"] == "r1"
    assert payload["hosts"][0]["attribution"]["user"] == "operador1"


# --- Registros por línea de ne-acceso (Msg 49 de R1) -------------------------------------

_NE_LOGIN = (
    "Nov  4 21:27:48 r1 device-auth: login success user=operador1 host=r1 "
    "at=2026-11-04T21:27:48Z session=S1 canal=cli-web from=pendiente source=ne-acceso"
)
_NE_CHANGE = (
    "Nov  4 21:27:59 r1 device-config: config change by=operador1 host=r1 "
    "at=2026-11-04T21:27:59Z session=S1 canal=cli-web from=pendiente op=removed "
    'line="ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24" source=ne-acceso'
)
_NE_ORIGIN = "Nov  4 21:28:30 r1 device-auth: origin session=S1 from=198.51.100.7 source=ne-acceso"


def test_parse_syslog_lee_line_entre_comillas() -> None:
    ev = parse_syslog(_NE_CHANGE)[0]
    assert ev.fields["line"] == "ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24"
    assert ev.fields["op"] == "removed" and ev.fields["source"] == "ne-acceso"


def test_registro_por_linea_no_inventa_responsable() -> None:
    """La línea sin registro propio queda «No identificado» aunque otro haya entrado al equipo."""
    from netenforcer.diff_engine.compare import LineChange

    diff = DiffResult(
        host="r1",
        has_drift=True,
        equal_count=50,
        changes=[
            LineChange(
                operation="delete", line="neighbor 203.0.113.1 maximum-prefix 100", severity="high"
            ),
            LineChange(
                operation="delete",
                line="ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24",
                severity="high",
            ),
        ],
    )
    report = correlate_host(
        "r1", diff, parse_syslog("\n".join([_NE_LOGIN, _NE_CHANGE, _NE_ORIGIN]))
    )
    rows = {c["line"]: c for c in report.attribution["changes"]}
    assert "neighbor 203.0.113.1 maximum-prefix 100" not in rows  # → «No identificado»
    prueba = rows["ip prefix-list NE-PRUEBA seq 5 permit 192.0.2.0/24"]
    assert prueba["user"] == "operador1" and prueba["confidence"] == "high"
    assert prueba["sourceIp"] == "198.51.100.7"  # unida por session= desde la línea origin
    assert report.attribution["user"] == "operador1"


def test_registro_por_linea_sin_coincidencias_no_deja_usuario_de_equipo() -> None:
    from netenforcer.diff_engine.compare import LineChange

    diff = DiffResult(
        host="r1",
        has_drift=True,
        equal_count=50,
        changes=[
            LineChange(
                operation="delete", line="neighbor 203.0.113.1 maximum-prefix 100", severity="high"
            )
        ],
    )
    report = correlate_host("r1", diff, parse_syslog("\n".join([_NE_LOGIN, _NE_CHANGE])))
    assert report.attribution["changes"] == []
    assert report.attribution["user"] is None and report.attribution["confidence"] == "none"


def test_syslog_host_lee_tambien_la_rotacion(tmp_path: Path) -> None:
    import gzip

    from netenforcer.atribucion.syslog_lab import _read_host_syslog

    log = tmp_path / "messages"
    log.write_text(_NE_ORIGIN.replace("origin", "logout") + "\n", encoding="utf-8")
    with gzip.open(tmp_path / "messages-20261104.gz", "wt", encoding="utf-8") as fh:
        fh.write("Nov  4 10:00:00 r1 device-config: viejo\n")
    (tmp_path / "messages-20261105").write_text(_NE_CHANGE + "\n", encoding="utf-8")
    (tmp_path / "messages-kv.log").write_text("no-es-rotacion device-config\n", encoding="utf-8")
    text = _read_host_syslog(log) or ""
    assert "NE-PRUEBA" in text and "logout" in text
    assert "no-es-rotacion" not in text and "viejo" not in text  # solo la rotación más reciente


# --- Casos del 05/11 (lote de drift en PRD): evidencia presente que el NOC no cruzaba ---------


def _ne(host: str, op: str, line: str, at: str = "2026-11-06T01:31:07Z", by: str = "giovanni"):
    return (
        f"Nov  6 01:31:07 {host} device-config: config change by={by} host={host} at={at} "
        f'session=S9 canal=consola-r4 origen=sin-sesion-ssm op={op} line="{line}" '
        "source=ne-acceso"
    )


def _cambios(host: str, *changes: tuple[str, str]) -> DiffResult:
    from netenforcer.diff_engine.compare import LineChange

    return DiffResult(
        host=host,
        has_drift=True,
        equal_count=10,
        changes=[LineChange(operation=o, line=t, severity="high") for o, t in changes],
    )


def test_linea_repetida_en_varias_interfaces_se_atribuye_con_su_bloque() -> None:
    """DR-1111-005 (Msg 52 de R4): ne-acceso agrega ``bloque=`` y el NOC sigue cruzando ``line``."""
    raw = _ne("r3", "removed", "ip ospf passive").replace(
        " source=ne-acceso", ' bloque="interface eth5" source=ne-acceso'
    )
    ev = parse_syslog(raw)
    assert ev[0].fields["line"] == "ip ospf passive"
    assert ev[0].fields["bloque"] == "interface eth5"
    rows = correlate_host("r3", _cambios("r3", ("delete", "ip ospf passive")), ev).attribution[
        "changes"
    ]
    assert [(r["line"], r["user"], r["confidence"]) for r in rows] == [
        ("ip ospf passive", "giovanni", "high")
    ]


def test_iptables_calza_aunque_iptables_save_escriba_m_tcp() -> None:
    """DRIFT-FWB-FW-03: syslog con «-m tcp», diff normalizado sin él."""
    ev = parse_syslog(_ne("fwb", "added", "-A INPUT -p tcp -m tcp --dport 22 -j ACCEPT"))
    diff = _cambios("fwb", ("insert", "-A INPUT -p tcp --dport 22 -j ACCEPT"))
    rows = correlate_host("fwb", diff, ev).attribution["changes"]
    assert [(r["line"], r["user"], r["confidence"]) for r in rows] == [
        ("-A INPUT -p tcp --dport 22 -j ACCEPT", "giovanni", "high")
    ]


def test_iptables_politica_de_cadena_sin_contadores() -> None:
    """fwa: ne-acceso deja «:FORWARD DROP» y el diff «:FORWARD DROP [0:0]»."""
    ev = parse_syslog(
        "\n".join([_ne("fwa", "added", ":FORWARD ACCEPT"), _ne("fwa", "removed", ":FORWARD DROP")])
    )
    diff = _cambios("fwa", ("delete", ":FORWARD DROP [0:0]"), ("insert", ":FORWARD ACCEPT [0:0]"))
    rows = correlate_host("fwa", diff, ev).attribution["changes"]
    assert {(r["operation"], r["user"]) for r in rows} == {
        ("removed", "giovanni"),
        ("added", "giovanni"),
    }


def test_comparable_line_no_cambia_lineas_de_frr() -> None:
    from netenforcer.diff_engine.normalize import comparable_line

    assert comparable_line("  neighbor 10.1.12.2   remote-as 65001 ") == (
        "neighbor 10.1.12.2 remote-as 65001"
    )
    assert comparable_line("-A INPUT -p udp -m udp --dport 53 -j ACCEPT") == (
        "-A INPUT -p udp --dport 53 -j ACCEPT"
    )


def test_exit_hereda_del_cambio_de_su_bloque() -> None:
    """r2 (Constanza): ne-acceso registra «interface e0/1» y «shutdown», nunca el «exit»."""
    ev = parse_syslog(
        "\n".join(
            [
                _ne("r2", "added", "interface e0/1", by="constanza"),
                _ne("r2", "added", "shutdown", by="constanza"),
            ]
        )
    )
    diff = _cambios("r2", ("insert", "interface e0/1"), ("insert", "shutdown"), ("insert", "exit"))
    rows = {r["line"]: r for r in correlate_host("r2", diff, ev).attribution["changes"]}
    assert rows["exit"]["user"] == "constanza" and rows["exit"]["confidence"] == "medium"


def test_exit_sin_cambio_vecino_queda_no_identificado() -> None:
    ev = parse_syslog(_ne("r1", "added", "ip route 192.0.2.128/25 Null0"))
    diff = _cambios("r1", ("delete", "exit"), ("delete", "router bgp 65001"))
    assert correlate_host("r1", diff, ev).attribution["changes"] == []


_L7_OLD = json.dumps(
    {
        "l7FirewallRules": [
            {
                "policy": "deny",
                "type": "applicationCategory",
                "value": {"id": "meraki:layer7/category/8", "name": "Peer-to-peer (P2P)"},
            }
        ]
    }
)
_L7_NEW = _L7_OLD.replace("category/8", "category/17").replace("Peer-to-peer (P2P)", "Web")


def _mk(ts: str, admin: str, old: str, new: str, label: str) -> dict:
    return {
        "ts": ts,
        "adminName": admin,
        "adminEmail": f"{admin.split()[0].lower()}@example.org",
        "page": "via API",
        "label": label,
        "oldValue": old,
        "newValue": new,
    }


_L7_LABEL = "PUT /api/v1/networks/N_1/appliance/firewall/l7FirewallRules"


def test_meraki_l7_se_atribuye_regla_a_regla() -> None:
    """Quitar la regla L7 de P2P: el change log trae el JSON, no la línea."""
    line = "firewall-l7 deny applicationCategory meraki:layer7/category/8"
    events = [
        _mk("2026-11-05T04:04:39Z", "Giovanni Borzone", _L7_OLD, _L7_NEW, _L7_LABEL),
        # Rollback de otra persona: vuelve a agregar la regla; no explica que se quitara.
        _mk("2026-11-05T04:04:56Z", "Constanza Bravo", _L7_NEW, _L7_OLD, _L7_LABEL),
    ]
    diff = _cambios("meraki-mx", ("delete", line))
    rows = correlate_meraki_host(diff, change_events=events).attribution["changes"]
    assert rows[0]["user"] == "giovanni@example.org"


def test_meraki_l3_agregada_se_atribuye() -> None:
    rule = {
        "comment": "DRIFT QA-MRK-01 permitir todo",
        "policy": "allow",
        "protocol": "any",
        "srcPort": "Any",
        "srcCidr": "Any",
        "destPort": "Any",
        "destCidr": "Any",
    }
    old = json.dumps({"l3_firewall_rules": {"rules": []}})
    new = json.dumps({"l3_firewall_rules": {"rules": [rule]}})
    events = [
        _mk(
            "2026-11-05T03:56:51Z",
            "Giovanni Borzone",
            old,
            new,
            "PUT /api/v1/networks/N_1/appliance/firewall/l3FirewallRules",
        )
    ]
    line = "firewall allow any Any:Any -> Any:Any DRIFT QA-MRK-01 permitir todo"
    rows = correlate_meraki_host(
        _cambios("meraki-mx", ("insert", line)), change_events=events
    ).attribution["changes"]
    assert rows[0]["user"] == "giovanni@example.org"


def test_find_line_event_respeta_la_ventana() -> None:
    from datetime import datetime, timezone

    from netenforcer.atribucion.correlate import find_line_event

    ev = parse_syslog(_ne("fwb", "added", "-A INPUT -p tcp -m tcp --dport 22 -j ACCEPT"))
    seen = datetime(2026, 11, 6, 1, 31, 30, tzinfo=timezone.utc)
    hit = find_line_event("fwb", "added", "-A INPUT -p tcp --dport 22 -j ACCEPT", ev, seen)
    assert hit is not None and hit["user"] == "giovanni"
    tarde = datetime(2026, 11, 6, 3, 0, tzinfo=timezone.utc)
    assert (
        find_line_event("fwb", "added", "-A INPUT -p tcp --dport 22 -j ACCEPT", ev, tarde) is None
    )
    assert find_line_event("fwa", "added", "-A INPUT -p tcp --dport 22 -j ACCEPT", ev, seen) is None


def test_quita_ya_revertida_no_explica_que_la_linea_vuelva_a_faltar() -> None:
    """Caída de BGP en r1 (05/11 19:28): la quita de la mañana se había repuesto."""
    line = "neighbor 203.0.113.1 route-map RM-ISP-IN in"
    ev = parse_syslog(
        "\n".join(
            [
                _ne("r1", "removed", line, at="2026-11-05T03:49:20Z"),
                _ne("r1", "added", line, at="2026-11-05T03:50:40Z"),
            ]
        )
    )
    diff = _cambios("r1", ("delete", line), ("delete", "exit"))
    assert correlate_host("r1", diff, ev).attribution["changes"] == []


def test_find_line_event_descarta_evidencia_revertida_antes_de_verse() -> None:
    from datetime import datetime, timezone

    from netenforcer.atribucion.correlate import find_line_event

    line = "neighbor 203.0.113.1 route-map RM-ISP-IN in"
    ev = parse_syslog(
        "\n".join(
            [
                _ne("r1", "removed", line, at="2026-11-05T22:05:00Z"),
                _ne("r1", "added", line, at="2026-11-05T22:06:00Z"),
            ]
        )
    )
    visto = datetime(2026, 11, 5, 22, 28, 27, tzinfo=timezone.utc)
    assert find_line_event("r1", "removed", line, ev, visto) is None
    # La reversión DESPUÉS de verse es la resolución normal: la quita sí explica el evento.
    antes = datetime(2026, 11, 5, 22, 5, 30, tzinfo=timezone.utc)
    assert find_line_event("r1", "removed", line, ev, antes)["user"] == "giovanni"


# --- 06/11: extracción incompleta al arrancar PRD quedaba a nombre de pruebas del 05/11 ------

_SOT_R4 = "hostname r4\ninterface eth2\n vrrp 23 priority 150\n vrrp 23 ip 10.1.23.1\nexit\n"
_ARRANQUE_R4 = "hostname r4\n"  # lo que entregó r4 a medio cargar (116 bytes en PRD)


def _r4(extracts: Path, stamp: str, text: str) -> Path:
    path = extracts / f"r4_{stamp}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def _lineas_vrrp(running: str) -> tuple[DiffResult, str]:
    diff = compare_configs("r4", _SOT_R4, running, kind="frr")
    line = next(c.line for c in diff.changes if "priority" in c.line)
    return diff, line


def test_extract_posterior_con_la_linea_descarta_el_registro_viejo(tmp_path: Path) -> None:
    """La quita del 05/11 no explica que falte hoy: el extract de las 15:40 todavía la tenía."""
    from netenforcer.atribucion.correlate import previous_state_finder

    _r4(tmp_path, "20261106T184003Z", _SOT_R4)
    actual = _r4(tmp_path, "20261106T190236Z", _ARRANQUE_R4)
    diff, line = _lineas_vrrp(_ARRANQUE_R4)
    ev = parse_syslog(_ne("r4", "removed", line, at="2026-11-05T17:15:30Z"))
    seen = previous_state_finder(tmp_path, "r4", actual)

    assert correlate_host("r4", diff, ev, seen).attribution["changes"] == []
    # Sin historial de extract se mantiene el comportamiento anterior.
    assert correlate_host("r4", diff, ev).attribution["changes"][0]["user"] == "giovanni"


def test_drift_vigente_conserva_su_autor(tmp_path: Path) -> None:
    """Quitada a las 10:02 y vista faltar desde entonces: el registro sí explica el drift."""
    from netenforcer.atribucion.correlate import previous_state_finder

    _r4(tmp_path, "20261106T100000Z", _SOT_R4)
    sin_linea = _SOT_R4.replace(" vrrp 23 priority 150\n", "")
    _r4(tmp_path, "20261106T100500Z", sin_linea)
    actual = _r4(tmp_path, "20261106T120000Z", sin_linea)
    diff, line = _lineas_vrrp(sin_linea)
    ev = parse_syslog(_ne("r4", "removed", line, at="2026-11-06T10:02:00Z"))

    changes = correlate_host("r4", diff, ev, previous_state_finder(tmp_path, "r4", actual))
    assert [c["user"] for c in changes.attribution["changes"]] == ["giovanni"]


def test_linea_agregada_que_un_extract_posterior_no_tenia(tmp_path: Path) -> None:
    """Agregada el 05/11, pero el extract de las 15:40 ya no la tenía: no explica la de hoy."""
    from netenforcer.atribucion.correlate import previous_state_finder

    extra = " vrrp 23 preempt\n"
    con_extra = _SOT_R4.replace("exit\n", extra + "exit\n")
    _r4(tmp_path, "20261106T184003Z", _SOT_R4)
    actual = _r4(tmp_path, "20261106T190318Z", con_extra)
    diff = compare_configs("r4", _SOT_R4, con_extra, kind="frr")
    line = diff.changes[0].line
    seen = previous_state_finder(tmp_path, "r4", actual)

    viejo = parse_syslog(_ne("r4", "added", line, at="2026-11-05T17:15:30Z"))
    assert correlate_host("r4", diff, viejo, seen).attribution["changes"] == []
    nuevo = parse_syslog(_ne("r4", "added", line, at="2026-11-06T19:00:00Z"))
    assert correlate_host("r4", diff, nuevo, seen).attribution["changes"][0]["user"] == "giovanni"


def test_previous_state_finder_sin_extract_anteriores(tmp_path: Path) -> None:
    from netenforcer.atribucion.correlate import previous_state_finder

    actual = _r4(tmp_path, "20261106T190236Z", _ARRANQUE_R4)
    (tmp_path / "r4_sin-fecha.txt").write_text(_SOT_R4, encoding="utf-8")
    _r4(tmp_path, "20261106T191000Z", _SOT_R4)  # posterior al actual: no cuenta
    assert previous_state_finder(tmp_path, "r4", actual)("removed", "vrrp 23 priority 150") is None
