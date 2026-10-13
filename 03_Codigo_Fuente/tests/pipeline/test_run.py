"""Tests del pipeline completo (extract + diff + atribución), sin equipos reales.

El extract por Nornir, el syslog del contenedor y la API de Meraki se reemplazan
por dobles de prueba: el CI no depende del lab, del túnel IPsec ni de secretos.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from netenforcer.config.settings import Settings
from netenforcer.extractor.meraki import MerakiApiError
from netenforcer.pipeline import run as pipeline_run

SOT_R1 = "hostname r1\ninterface eth1\nip address 10.1.12.1/24\nexit\n"
LOGIN_OK = (
    "Oct 12 10:00:00 r1 device-auth: user=operador1 result=success " "at=2026-10-12T10:00:00Z"
)
CONFIG_CHANGE = "Oct 12 10:05:00 r1 device-config: by=operador1 at=2026-10-12T10:05:00Z"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """SoT con r1 (FRR) y fw1 (iptables); sin key de Meraki."""
    sot_root = tmp_path / "04_Source_of_Truth"
    (sot_root / "frr").mkdir(parents=True)
    (sot_root / "fw1").mkdir()
    (sot_root / "frr" / "r1.conf").write_text(SOT_R1, encoding="utf-8")
    (sot_root / "fw1" / "fw1.rules").write_text(
        "*filter\n:FORWARD DROP [0:0]\nCOMMIT\n", encoding="utf-8"
    )
    extracts = tmp_path / "extracted_configs"
    extracts.mkdir()
    return Settings(
        sot_root=sot_root,
        extracted_configs_dir=extracts,
        state_dir=tmp_path / "state",
        meraki_api_key="",
    )


def _fake_extract(settings: Settings, running: dict[str, str]):
    """Devuelve un extract_hosts falso que escribe los textos indicados."""

    def fake(host_names: list[str], _settings: Settings) -> list[str]:
        saved = []
        for host, text in running.items():
            if host in host_names:
                path = settings.extracted_configs_dir / f"{host}_20261012T100000Z.txt"
                path.write_text(text, encoding="utf-8")
                saved.append(host)
        return saved

    return fake


def test_pipeline_detects_drift_and_writes_state(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Drift en r1: queda en el resumen, en diff/latest.json y en el informe de atribución."""
    drift = SOT_R1 + "interface eth9\ndescription NO_AUTORIZADO\nexit\n"
    monkeypatch.setattr(pipeline_run, "extract_hosts", _fake_extract(settings, {"r1": drift}))
    monkeypatch.setattr(
        pipeline_run, "fetch_lab_syslog", lambda _s: f"{LOGIN_OK}\n{CONFIG_CHANGE}\n"
    )

    result = pipeline_run.run_pipeline(settings)

    assert result["extracted_hosts"] == ["r1"]
    diff = result["diff"]
    assert diff["any_drift"] is True
    hosts = {h["host"]: h for h in diff["hosts"]}
    assert hosts["r1"]["status"] == "drift"
    assert hosts["fw1"]["status"] == "no-data"
    assert "r2" not in hosts  # sin SoT en este árbol: se omite

    state = settings.state_dir
    assert json.loads((state / "diff" / "latest.json").read_text(encoding="utf-8"))["any_drift"]
    attribution = json.loads(settings.attribution_json_path.read_text(encoding="utf-8"))
    assert attribution["hosts"][0]["attribution"]["user"] == "operador1"
    assert result["attribution_path"] == str(settings.attribution_json_path)
    assert (state / "pipeline" / "last_run.json").is_file()


def test_pipeline_in_sync_without_syslog(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sin drift y con syslog vacío: no hay informe de atribución, pero el ciclo termina."""
    monkeypatch.setattr(pipeline_run, "extract_hosts", _fake_extract(settings, {"r1": SOT_R1}))
    monkeypatch.setattr(pipeline_run, "fetch_lab_syslog", lambda _s: "   \n")

    result = pipeline_run.run_pipeline(settings)

    assert result["diff"]["any_drift"] is False
    assert result["attribution_path"] is None


def test_pipeline_survives_syslog_container_down(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si docker exec falla, el pipeline registra el aviso y sigue."""

    def broken(_s: Settings) -> str:
        raise RuntimeError("contenedor syslog apagado")

    monkeypatch.setattr(pipeline_run, "extract_hosts", _fake_extract(settings, {"r1": SOT_R1}))
    monkeypatch.setattr(pipeline_run, "fetch_lab_syslog", broken)

    result = pipeline_run.run_pipeline(settings)

    assert result["attribution_path"] is None


def test_extract_meraki_skipped_without_key(settings: Settings) -> None:
    """Sin MERAKI_API_KEY no se llama a la API."""
    assert pipeline_run._extract_meraki(settings) is False


def test_extract_meraki_ok_and_api_error(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con key: True si la API responde; False (sin cortar el pipeline) si falla."""
    from netenforcer.extractor import meraki

    dummy = "x" * 8  # valor de relleno, no es una key
    with_key = settings.model_copy(update={"meraki_api_key": dummy})

    class Report:
        has_changes = True

    monkeypatch.setattr(meraki, "pull_and_diff", lambda _s: Report())
    assert pipeline_run._extract_meraki(with_key) is True

    def api_down(_s: Settings) -> None:
        raise MerakiApiError("HTTP 429")

    monkeypatch.setattr(meraki, "pull_and_diff", api_down)
    assert pipeline_run._extract_meraki(with_key) is False


def test_pipeline_includes_meraki_when_extracted(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Si Meraki se extrae, aparece en la lista de hosts del ciclo."""
    monkeypatch.setattr(pipeline_run, "extract_hosts", lambda _h, _s: [])
    monkeypatch.setattr(pipeline_run, "_extract_meraki", lambda _s: True)
    monkeypatch.setattr(pipeline_run, "fetch_lab_syslog", lambda _s: "")

    result = pipeline_run.run_pipeline(settings)

    assert result["extracted_hosts"] == ["meraki"]
