"""Tests del CLI `netenforcer` (Click), sin equipos, sin AWS y sin API de Meraki.

Cada comando se ejecuta con `CliRunner` y sus dependencias externas (Nornir,
docker exec, Dashboard API) se reemplazan por dobles de prueba.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from netenforcer import main as cli_main
from netenforcer.config.settings import Settings
from netenforcer.extractor.meraki import MerakiApiError
from netenforcer.sot.promote import PromoteError

SOT_R1 = "hostname r1\ninterface eth1\nip address 10.1.12.1/24\nexit\n"
DRIFT_R1 = SOT_R1 + "interface eth9\ndescription NO_AUTORIZADO\nexit\n"


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Árbol temporal con SoT de r1 y fw1; el CLI usa estos ajustes."""
    sot_root = tmp_path / "04_Source_of_Truth"
    (sot_root / "frr").mkdir(parents=True)
    (sot_root / "frr" / "r1.conf").write_text(SOT_R1, encoding="utf-8")
    (sot_root / "frr" / "r2.conf").write_text("hostname r2\n", encoding="utf-8")
    extracts = tmp_path / "extracted_configs"
    extracts.mkdir()
    s = Settings(
        sot_root=sot_root,
        extracted_configs_dir=extracts,
        nornir_inventory_dir=tmp_path / "inventory",
        state_dir=tmp_path / "state",
        meraki_api_key="",
    )
    monkeypatch.setattr(cli_main, "get_settings", lambda: s)
    return s


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


class _FakeNornir:
    """Inventario Nornir mínimo: solo expone los nombres de host."""

    def __init__(self, hosts: list[str]) -> None:
        self.inventory = type("Inv", (), {"hosts": {h: object() for h in hosts}})()


@pytest.fixture
def fake_nornir(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Reemplaza InitNornir y extract_hosts; registra qué hosts se pidieron."""
    calls: dict[str, Any] = {"hosts": None, "saved": None}

    monkeypatch.setattr(cli_main, "InitNornir", lambda **_kw: _FakeNornir(["r1", "r2", "sw1"]))

    def fake_extract(host_ids: list[str], _settings: Settings) -> list[str]:
        calls["hosts"] = host_ids
        return host_ids if calls["saved"] is None else calls["saved"]

    monkeypatch.setattr(cli_main, "extract_hosts", fake_extract)
    return calls


# --- extract ----------------------------------------------------------------


def test_extract_requires_an_option(runner: CliRunner, settings: Settings) -> None:
    result = runner.invoke(cli_main.cli, ["extract"])
    assert result.exit_code == 2
    assert "--host" in result.output


def test_extract_single_host(
    runner: CliRunner, settings: Settings, fake_nornir: dict[str, Any]
) -> None:
    result = runner.invoke(cli_main.cli, ["extract", "--host", "r1"])
    assert result.exit_code == 0, result.output
    assert fake_nornir["hosts"] == ["r1"]


def test_extract_unknown_host(
    runner: CliRunner, settings: Settings, fake_nornir: dict[str, Any]
) -> None:
    result = runner.invoke(cli_main.cli, ["extract", "--host", "r99"])
    assert result.exit_code == 1
    assert "Host no encontrado: r99" in result.output


def test_extract_all_uses_full_inventory(
    runner: CliRunner, settings: Settings, fake_nornir: dict[str, Any]
) -> None:
    result = runner.invoke(cli_main.cli, ["extract", "--all"])
    assert result.exit_code == 0, result.output
    assert fake_nornir["hosts"] == ["r1", "r2", "sw1"]


def test_extract_monitored_uses_sot_registry(
    runner: CliRunner, settings: Settings, fake_nornir: dict[str, Any]
) -> None:
    result = runner.invoke(cli_main.cli, ["extract", "--monitored"])
    assert result.exit_code == 0, result.output
    assert fake_nornir["hosts"] == [
        "r1",
        "r2",
        "r3",
        "r4",
        "isp1",
        "isp2",
        "fw1",
        "fwa",
        "fwb",
        "acc1",
        "acc2",
        "acc3",
        "sw-transito-aaa",
        "meraki",
    ]


def test_extract_fails_when_nothing_saved(
    runner: CliRunner, settings: Settings, fake_nornir: dict[str, Any]
) -> None:
    fake_nornir["saved"] = []
    result = runner.invoke(cli_main.cli, ["extract", "--monitored"])
    assert result.exit_code == 1
    assert "No se guardo ningun extract" in result.output


# --- diff -------------------------------------------------------------------


def _write_extract(settings: Settings, host: str, text: str) -> None:
    path = settings.extracted_configs_dir / f"{host}_20261012T100000Z.txt"
    path.write_text(text, encoding="utf-8")


def test_diff_requires_an_option(runner: CliRunner, settings: Settings) -> None:
    result = runner.invoke(cli_main.cli, ["diff"])
    assert result.exit_code == 2


def test_diff_unknown_host(runner: CliRunner, settings: Settings) -> None:
    result = runner.invoke(cli_main.cli, ["diff", "--host", "r99"])
    assert result.exit_code == 1
    assert "Sin SoT registrada para: r99" in result.output


def test_diff_host_in_sync(runner: CliRunner, settings: Settings) -> None:
    _write_extract(settings, "r1", SOT_R1)
    result = runner.invoke(cli_main.cli, ["diff", "--host", "r1"])
    assert result.exit_code == 0, result.output


def test_diff_host_with_drift_exits_1(runner: CliRunner, settings: Settings) -> None:
    """Exit 1 es la señal de drift para el cron y para el CI."""
    _write_extract(settings, "r1", DRIFT_R1)
    result = runner.invoke(cli_main.cli, ["diff", "--host", "r1"])
    assert result.exit_code == 1


def test_diff_all_skips_hosts_without_sot_or_extract(runner: CliRunner, settings: Settings) -> None:
    """r2 tiene SoT pero no extract; r3–meraki no tienen SoT en este árbol."""
    _write_extract(settings, "r1", SOT_R1)
    result = runner.invoke(cli_main.cli, ["diff", "--all"])
    assert result.exit_code == 0, result.output


def test_diff_missing_lines_count_as_drift(runner: CliRunner, settings: Settings) -> None:
    _write_extract(settings, "r1", "hostname r1\n")
    result = runner.invoke(cli_main.cli, ["diff", "--all"])
    assert result.exit_code == 1


# --- informe ----------------------------------------------------------------

LOGIN_OK = (
    "Oct 12 10:00:00 r1 device-auth: user=operador1 result=success " "at=2026-10-12T10:00:00Z"
)
CONFIG_CHANGE = "Oct 12 10:05:00 r1 device-config: by=operador1 at=2026-10-12T10:05:00Z"


def test_informe_requires_a_syslog_source(runner: CliRunner, settings: Settings) -> None:
    result = runner.invoke(cli_main.cli, ["informe"])
    assert result.exit_code == 2
    assert "--syslog-file" in result.output


def test_informe_rejects_both_sources(
    runner: CliRunner, settings: Settings, tmp_path: Path
) -> None:
    log = tmp_path / "syslog.txt"
    log.write_text("", encoding="utf-8")
    result = runner.invoke(cli_main.cli, ["informe", "--syslog-file", str(log), "--syslog-docker"])
    assert result.exit_code == 2
    assert "Usa solo uno" in result.output


def test_informe_from_file_with_drift(
    runner: CliRunner, settings: Settings, tmp_path: Path
) -> None:
    """Con drift: imprime el usuario, guarda el JSON y sale con código 1."""
    _write_extract(settings, "r1", DRIFT_R1)
    log = tmp_path / "syslog.txt"
    log.write_text(f"{LOGIN_OK}\n{CONFIG_CHANGE}\n", encoding="utf-8")
    out = tmp_path / "informe.json"

    result = runner.invoke(
        cli_main.cli,
        ["informe", "--syslog-file", str(log), "--host", "r1", "--json-out", str(out)],
    )

    assert result.exit_code == 1
    assert "Usuario: operador1" in result.output
    assert out.is_file()


def test_informe_from_docker_without_drift(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """--syslog-docker lee del contenedor; sin drift guarda en la ruta por defecto."""
    from netenforcer.atribucion import syslog_lab

    _write_extract(settings, "r1", SOT_R1)
    monkeypatch.setattr(syslog_lab, "fetch_lab_syslog", lambda _s: LOGIN_OK)

    result = runner.invoke(cli_main.cli, ["informe", "--syslog-docker"])

    assert result.exit_code == 0, result.output
    assert "sin drift" in result.output
    assert settings.attribution_json_path.is_file()


# --- meraki -----------------------------------------------------------------


@dataclass
class _MerakiReport:
    text: str
    has_changes: bool
    output_path: Path = field(default_factory=Path)


def test_meraki_without_changes(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from netenforcer.extractor import meraki

    captured: dict[str, int] = {}

    def fake_pull(_s: Settings, timespan_seconds: int) -> _MerakiReport:
        captured["timespan"] = timespan_seconds
        return _MerakiReport("Meraki: sin cambios", False)

    monkeypatch.setattr(meraki, "pull_and_diff", fake_pull)
    result = runner.invoke(cli_main.cli, ["meraki", "--timespan", "3600"])

    assert result.exit_code == 0, result.output
    assert "sin cambios" in result.output
    assert captured["timespan"] == 3600


def test_meraki_with_changes_exits_1(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from netenforcer.extractor import meraki

    monkeypatch.setattr(
        meraki, "pull_and_diff", lambda _s, timespan_seconds: _MerakiReport("CAMBIO", True)
    )
    result = runner.invoke(cli_main.cli, ["meraki"])
    assert result.exit_code == 1
    assert "CAMBIO" in result.output


def test_meraki_api_error(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from netenforcer.extractor import meraki

    def api_down(_s: Settings, timespan_seconds: int) -> None:
        raise MerakiApiError("HTTP 429: rate limit")

    monkeypatch.setattr(meraki, "pull_and_diff", api_down)
    result = runner.invoke(cli_main.cli, ["meraki"])
    assert result.exit_code == 1
    assert "HTTP 429" in result.output


# --- pipeline ---------------------------------------------------------------


@pytest.mark.parametrize(("any_drift", "code"), [(True, 1), (False, 0)])
def test_pipeline_exit_code_follows_drift(
    runner: CliRunner,
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    any_drift: bool,
    code: int,
) -> None:
    from netenforcer.pipeline import run as pipeline_run

    monkeypatch.setattr(pipeline_run, "run_pipeline", lambda: {"diff": {"any_drift": any_drift}})
    result = runner.invoke(cli_main.cli, ["pipeline"])
    assert result.exit_code == code


# --- sot promote ------------------------------------------------------------


def test_sot_promote_dry_run_shows_changes(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dry-run real (sin dobles): muestra el diff y no escribe la SoT."""
    import netenforcer.sot as sot_pkg
    from netenforcer.sot.promote import promote_host

    _write_extract(settings, "r1", DRIFT_R1)

    def promote_with_settings(*args: Any, **kwargs: Any) -> Any:
        return promote_host(*args, settings=settings, **kwargs)

    monkeypatch.setattr(sot_pkg, "promote_host", promote_with_settings)
    result = runner.invoke(
        cli_main.cli, ["sot", "promote", "r1", "--ticket", "CHG-TEST", "--dry-run"]
    )

    assert result.exit_code == 0, result.output
    assert "NO_AUTORIZADO" in result.output
    assert "Dry-run: no se escribió disco." in result.output
    assert (settings.sot_root / "frr" / "r1.conf").read_text(encoding="utf-8") == SOT_R1


@dataclass
class _Change:
    operation: str
    line: str
    severity: str = "medium"


@dataclass
class _Diff:
    has_drift: bool
    changes: list[_Change]


@dataclass
class _PromoteResult:
    host_id: str
    kind: str
    diff_before: _Diff
    extract_path: Path
    sot_path: Path
    new_body: str
    commit_hint: str


def _fake_promote(monkeypatch: pytest.MonkeyPatch, result: Any) -> None:
    import netenforcer.sot as sot_pkg

    def fake(host: str, ticket: str, *, dry_run: bool, force: bool) -> Any:
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(sot_pkg, "promote_host", fake)


def test_sot_promote_writes_and_truncates_long_diffs(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Más de 20 cambios: muestra 20 y un resumen; luego indica el commit sugerido."""
    changes = [_Change("insert" if i % 2 else "delete", f"linea {i}") for i in range(25)]
    body = "\n".join(f"linea {i}" for i in range(30))
    _fake_promote(
        monkeypatch,
        _PromoteResult(
            "r1",
            "frr",
            _Diff(True, changes),
            tmp_path / "r1.txt",
            tmp_path / "r1.conf",
            body,
            "chore(sot): promote r1 (CHG-1)",
        ),
    )

    result = runner.invoke(cli_main.cli, ["sot", "promote", "r1", "--ticket", "CHG-1"])

    assert result.exit_code == 0, result.output
    assert "25 cambio(s)" in result.output
    assert "… y 5 más" in result.output
    assert "falta en equipo" in result.output and "extra en equipo" in result.output
    assert "SoT escrita" in result.output
    assert "chore(sot): promote r1 (CHG-1)" in result.output


def test_sot_promote_dry_run_long_body_preview(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Sin drift y con un cuerpo largo, el dry-run recorta la vista previa."""
    body = "\n".join(f"linea {i}" for i in range(40))
    _fake_promote(
        monkeypatch,
        _PromoteResult("r1", "frr", _Diff(False, []), tmp_path / "e", tmp_path / "s", body, "hint"),
    )

    result = runner.invoke(cli_main.cli, ["sot", "promote", "r1", "--ticket", "CHG-2", "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "0 drift" in result.output
    assert "linea 24" in result.output and "linea 25" not in result.output
    assert "…" in result.output


def test_sot_promote_error(
    runner: CliRunner, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_promote(monkeypatch, PromoteError("meraki está bloqueado (demo)"))
    result = runner.invoke(cli_main.cli, ["sot", "promote", "meraki", "--ticket", "CHG-3"])
    assert result.exit_code == 1
    assert "bloqueado" in result.output


def test_sot_promote_requires_ticket(runner: CliRunner, settings: Settings) -> None:
    result = runner.invoke(cli_main.cli, ["sot", "promote", "r1"])
    assert result.exit_code == 2


# --- meraki-remote-ip -------------------------------------------------------


@pytest.fixture
def fake_meraki_ip(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Reemplaza el cliente de Meraki y la consulta de IP pública."""
    from netenforcer.extractor import meraki

    state: dict[str, Any] = {"ip": "192.0.2.10", "error": None, "args": None}

    monkeypatch.setattr(meraki, "MerakiDashboard", lambda _key: object())

    def fake_fetch(_client: object, *, organization_id: str, network_id: str) -> str | None:
        state["args"] = (organization_id, network_id)
        if state["error"]:
            raise state["error"]
        return state["ip"]

    monkeypatch.setattr(meraki, "fetch_mx_public_ip", fake_fetch)
    return state


def test_meraki_remote_ip_prints_ip(
    runner: CliRunner, settings: Settings, fake_meraki_ip: dict[str, Any]
) -> None:
    """Usa una IP de documentación (RFC 5737), nunca la real del MX."""
    result = runner.invoke(
        cli_main.cli, ["meraki-remote-ip", "--org-id", "ORG", "--network-id", "NET"]
    )
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "192.0.2.10"
    assert fake_meraki_ip["args"] == ("ORG", "NET")


def test_meraki_remote_ip_without_public_ip(
    runner: CliRunner, settings: Settings, fake_meraki_ip: dict[str, Any]
) -> None:
    fake_meraki_ip["ip"] = None
    result = runner.invoke(cli_main.cli, ["meraki-remote-ip"])
    assert result.exit_code == 1
    assert "no reporta publicIp" in result.output


def test_meraki_remote_ip_api_error(
    runner: CliRunner, settings: Settings, fake_meraki_ip: dict[str, Any]
) -> None:
    fake_meraki_ip["error"] = MerakiApiError("HTTP 401: key inválida")
    result = runner.invoke(cli_main.cli, ["meraki-remote-ip"])
    assert result.exit_code == 1
    assert "HTTP 401" in result.output


# --- sot aplicar ------------------------------------------------------------


def test_sot_aplicar_lista_resultados_y_falla_si_hay_error(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    from netenforcer.remediacion import rollback as rb

    monkeypatch.setattr(rb, "apply_sot_to_lab", lambda: [("r1", "ok"), ("isp1", "sin-contenedor")])
    result = runner.invoke(cli_main.cli, ["sot", "aplicar"])
    assert result.exit_code == 0
    assert "r1" in result.output and "sin-contenedor" in result.output

    monkeypatch.setattr(rb, "apply_sot_to_lab", lambda: [("r1", "ok"), ("r2", "error: x")])
    result = runner.invoke(cli_main.cli, ["sot", "aplicar"])
    assert result.exit_code == 1
