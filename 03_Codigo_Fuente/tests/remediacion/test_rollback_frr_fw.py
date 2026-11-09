"""rollback_host para FRR e iptables: validaciones, aplicación y verificación posterior."""

from __future__ import annotations

import subprocess
from pathlib import Path, PurePath
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.config.sot_registry import SotEntry
from netenforcer.dashboard.service import DeviceDetail
from netenforcer.remediacion import rollback as rb
from netenforcer.remediacion.rollback import RollbackError, rollback_host

_FRR_SOT = (
    "hostname r4\n"
    "interface eth1\n"
    " ip address 10.1.24.4/24\n"
    "exit\n"
    "interface eth2\n"
    " shutdown\n"
    "exit\n"
)
_FRR_SOT_CON_MARCADOR = (
    "hostname r2\n" "interface eth1\n" " ip ospf message-digest-key 1 md5 ${OSPF_KEY}\n" "exit\n"
)
_FW_SOT = "*filter\n:INPUT DROP [0:0]\n-A INPUT -i lo -j ACCEPT\nCOMMIT\n"


def _device(host_id: str, status: str = "drift", last_check: str = "2026-10-28 10:00:00") -> Any:
    return DeviceDetail(
        id=host_id, ip="", type="frr", role="Router", status=status, last_check=last_check
    )


def _settings(tmp_path: Path) -> MagicMock:
    settings = MagicMock()
    settings.sot_root = tmp_path
    settings.extracted_configs_dir = tmp_path / "extracted"
    return settings


def _call(host_id: str, settings: Any, **kwargs: Any) -> Any:
    params = {
        "operator": "giovanni",
        "reason": "prueba de rollback en QA",
        "confirm": host_id,
        "settings": settings,
    }
    params.update(kwargs)
    return rollback_host(host_id, **params)


@pytest.fixture()
def tmp_redirect(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Los /tmp/ne-rollback-* del módulo quedan dentro de tmp_path (portátil)."""
    monkeypatch.setattr(rb, "Path", lambda p: tmp_path / PurePath(p).name)
    return tmp_path


# --- _git_sot_commit -------------------------------------------------------


def test_git_sot_commit_devuelve_hash(tmp_path: Path) -> None:
    with patch.object(rb.subprocess, "check_output", return_value="abc1234\n"):
        assert rb._git_sot_commit(tmp_path) == "abc1234"


def test_git_sot_commit_vacio_o_sin_git_es_local(tmp_path: Path) -> None:
    with patch.object(rb.subprocess, "check_output", return_value="  \n"):
        assert rb._git_sot_commit(tmp_path) == "local"
    with patch.object(rb.subprocess, "check_output", side_effect=OSError("sin git")):
        assert rb._git_sot_commit(tmp_path) == "local"
    error = subprocess.CalledProcessError(128, "git")
    with patch.object(rb.subprocess, "check_output", side_effect=error):
        assert rb._git_sot_commit(tmp_path) == "local"


# --- _frr_no_shutdown_cmds -------------------------------------------------


def test_no_shutdown_solo_para_ifaces_sin_shutdown() -> None:
    cmd = rb._frr_no_shutdown_cmds(_FRR_SOT)
    assert cmd.startswith("vtysh -c 'configure terminal'")
    assert "-c 'interface eth1' -c 'no shutdown'" in cmd
    assert "interface eth2" not in cmd
    assert cmd.endswith("-c 'end' -c 'write'")


def test_no_shutdown_iface_seguida_de_otra_y_al_final() -> None:
    texto = "interface eth1\n ip address 10.0.0.1/24\ninterface eth3\n description fin"
    cmd = rb._frr_no_shutdown_cmds(texto)
    assert "-c 'interface eth1'" in cmd
    assert "-c 'interface eth3'" in cmd


def test_no_shutdown_sin_interfaces_no_hace_nada() -> None:
    assert rb._frr_no_shutdown_cmds("hostname r1\nrouter ospf\n") == "true"


# --- _frr_purge_sticky_cmds -----------------------------------------------


def test_purge_quita_ospf_cost_si_la_sot_no_lo_declara() -> None:
    """Caso r2 eth1: cost 500 residual; SoT solo declara cost en eth2."""
    sot = (
        "interface eth1\n"
        "ip address 10.1.12.2/24\n"
        "ip ospf network point-to-point\n"
        "exit\n"
        "interface eth2\n"
        "ip address 10.3.1.13/30\n"
        "ip ospf cost 100\n"
        "exit\n"
    )
    cmd = rb._frr_purge_sticky_cmds(sot)
    assert "-c 'interface eth1' -c 'no ip ospf cost'" in cmd
    assert "-c 'interface eth2' -c 'no ip ospf cost'" not in cmd
    assert "-c 'interface eth1' -c 'no description'" in cmd


def test_purge_sin_interfaces_no_hace_nada() -> None:
    assert rb._frr_purge_sticky_cmds("hostname r1\nrouter ospf\n") == "true"


# --- _render_frr_sot_secrets / _apply_frr_sot -----------------------------


def test_render_frr_sustituye_marcadores(tmp_path: Path) -> None:
    secretos = tmp_path / "secretos.env"
    # Hex/password de prueba (no secretos reales) — GH-08 auditoría PRD.
    secretos.write_text(
        "OSPF_KEY=aabbccddeeff0011\nBGP_PASSWORD=bgp-lab\n",  # pragma: allowlist secret
        encoding="utf-8",
    )
    out = rb._render_frr_sot_secrets(_FRR_SOT_CON_MARCADOR, secrets_path=secretos)
    assert "${OSPF_KEY}" not in out
    assert "aabbccddeeff0011" in out


def test_render_frr_falla_sin_secreto(tmp_path: Path) -> None:
    secretos = tmp_path / "secretos.env"
    secretos.write_text("# vacio\n", encoding="utf-8")
    with pytest.raises(RollbackError, match="OSPF_KEY"):
        rb._render_frr_sot_secrets(_FRR_SOT_CON_MARCADOR, secrets_path=secretos)


def test_apply_frr_copia_recarga_y_borra_temporal(tmp_path: Path, tmp_redirect: Path) -> None:
    sot = tmp_path / "r4.conf"
    sot.write_text(_FRR_SOT, encoding="utf-8")
    with (
        patch.object(rb.subprocess, "check_call") as cp,
        patch.object(rb, "extract_via_docker", return_value="OK") as ex,
    ):
        rb._apply_frr_sot("r4", sot)
    assert cp.call_args[0][0][-1] == "clab-netenforcer-dev-r4:/etc/frr/frr.conf"
    script = ex.call_args[0][1][-1]
    assert "vtysh -b" in script and "no shutdown" in script
    # zebra (y mgmtd/staticd) se levanta antes de recargar y se verifica al final.
    assert script.index("for d in mgmtd zebra staticd") < script.index("vtysh -b")
    assert "vivo zebra || { echo 'ERROR: zebra" in script
    assert "pgrep -x" not in script
    assert "no ip ospf cost" in script or "no description" in script
    assert not (tmp_redirect / "ne-rollback-r4.conf").exists()


def test_apply_frr_renderiza_ospf_key_antes_de_copiar(tmp_path: Path, tmp_redirect: Path) -> None:
    sot = tmp_path / "r2.conf"
    sot.write_text(_FRR_SOT_CON_MARCADOR, encoding="utf-8")
    secretos = tmp_path / "secretos.env"
    secretos.write_text(
        "OSPF_KEY=deadbeefcafebabe\n",  # pragma: allowlist secret
        encoding="utf-8",
    )
    copied: list[str] = []

    def _cp(cmd: list[str], **_kwargs: Any) -> None:
        # docker cp <local> <container:remote>
        local = Path(cmd[2])
        copied.append(local.read_text(encoding="utf-8"))

    with (
        patch.object(rb.subprocess, "check_call", side_effect=_cp),
        patch.object(rb, "extract_via_docker", return_value="OK"),
    ):
        rb._apply_frr_sot("r2", sot, secrets_path=secretos)
    assert copied and "${OSPF_KEY}" not in copied[0]
    assert "deadbeefcafebabe" in copied[0]


def test_apply_iptables_restaura_y_borra_temporal(tmp_path: Path, tmp_redirect: Path) -> None:
    sot = tmp_path / "fw1.rules"
    sot.write_text(_FW_SOT, encoding="utf-8")
    with (
        patch.object(rb.subprocess, "check_call", side_effect=OSError("docker caído")),
        patch.object(rb, "extract_via_docker") as ex,
        pytest.raises(OSError),
    ):
        rb._apply_iptables_sot("fw1", sot)
    ex.assert_not_called()
    assert not (tmp_redirect / "ne-rollback-fw1.rules").exists()

    with (
        patch.object(rb.subprocess, "check_call") as cp,
        patch.object(rb, "extract_via_docker", return_value="OK") as ex,
    ):
        rb._apply_iptables_sot("fw1", sot)
    assert cp.call_args[0][0][-1] == "clab-netenforcer-dev-fw1:/etc/iptables.rules"
    assert "iptables-restore" in ex.call_args[0][1][-1]


# --- rollback_host: validaciones -------------------------------------------


@pytest.mark.parametrize(
    ("kwargs", "mensaje"),
    [
        ({"operator": "  "}, "operador"),
        ({"reason": "corta"}, "10 caracteres"),
    ],
)
def test_rollback_valida_operador_y_nota(
    tmp_path: Path, kwargs: dict[str, str], mensaje: str
) -> None:
    with pytest.raises(RollbackError, match=mensaje):
        _call("r4", _settings(tmp_path), **kwargs)


def test_rollback_sin_entrada_o_sin_archivo_sot(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    with patch.object(rb, "get_entry", return_value=None):
        with pytest.raises(RollbackError, match="sin entrada SoT"):
            _call("r9", settings)
    with patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "no-existe.conf")):
        with pytest.raises(RollbackError, match="No hay archivo SoT"):
            _call("r4", settings)


@pytest.mark.parametrize(
    ("device", "kwargs", "mensaje"),
    [
        (None, {}, "no encontrado"),
        (_device("r4", status="sync"), {}, "solo aplica a equipos con drift"),
    ],
)
def test_rollback_valida_estado_del_equipo(
    tmp_path: Path, device: Any, kwargs: dict[str, str], mensaje: str
) -> None:
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=device),
    ):
        with pytest.raises(RollbackError, match=mensaje):
            _call("r4", _settings(tmp_path), **kwargs)


def test_rollback_kind_no_soportado_y_meraki_sin_extract(tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("x\n", encoding="utf-8")
    settings = _settings(tmp_path)
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("srl1", "srlinux", "x.txt")),
        patch("netenforcer.dashboard.service.get_device", return_value=_device("srl1")),
    ):
        with pytest.raises(RollbackError, match="no soportado"):
            _call("srl1", settings)
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("meraki", "meraki", "x.txt")),
        patch(
            "netenforcer.dashboard.service.get_device",
            return_value=_device("meraki-q2dx-aaaa-bbbb"),
        ),
    ):
        with pytest.raises(RollbackError, match="Sin extract Meraki"):
            _call("meraki-q2dx-aaaa-bbbb", settings)


def test_rollback_traduce_fallo_tecnico_a_error_de_negocio(tmp_path: Path) -> None:
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=_device("r4")),
        patch.object(rb, "_apply_frr_sot", side_effect=RuntimeError("docker cp falló")),
    ):
        with pytest.raises(RollbackError, match="No se pudo aplicar la SoT: docker cp falló"):
            _call("r4", _settings(tmp_path))


# --- rollback_host: aplicación y verificación ------------------------------


def test_drift_fingerprint_ignora_unchanged_y_es_estable() -> None:
    line_rm = MagicMock(type="removed", text=" description vieja")
    line_ok = MagicMock(type="unchanged", text="hostname r4")
    fp1 = rb.drift_fingerprint([line_ok, line_rm])
    fp2 = rb.drift_fingerprint([line_rm])
    fp3 = rb.drift_fingerprint([{"type": "removed", "text": " description vieja"}])
    assert fp1 == fp2 == fp3
    assert len(fp1) == 16
    assert fp1 != rb.drift_fingerprint([MagicMock(type="added", text=" description nueva")])


def test_rollback_acepta_si_fingerprint_igual_aunque_last_check_cambie(tmp_path: Path) -> None:
    """Msg 35: el cron refresca mtime; misma huella de drift → no rechazar."""
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    device = _device("r4")
    device.diff = [MagicMock(type="removed", text=" description vieja")]
    fp = rb.drift_fingerprint(device.diff)
    settings = _settings(tmp_path)
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=device),
        patch.object(rb, "_apply_frr_sot"),
        patch.object(rb, "extract_via_docker", return_value=_FRR_SOT),
        patch.object(rb, "_git_sot_commit", return_value="abc1234"),
    ):
        result = _call(
            "r4",
            settings,
            expected_last_check="2026-10-27 09:00:00",
            expected_drift_fingerprint=fp,
        )
    assert result.status == "applied"


def test_rollback_rechaza_si_fingerprint_distinto(tmp_path: Path) -> None:
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    device = _device("r4")
    device.diff = [MagicMock(type="removed", text=" description vieja")]
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=device),
    ):
        with pytest.raises(RollbackError, match="El drift cambió"):
            _call(
                "r4",
                _settings(tmp_path),
                expected_last_check=device.last_check,
                expected_drift_fingerprint="deadbeefdeadbeef",
            )


def test_rollback_last_check_distinto_sin_fingerprint_es_aviso_suave(tmp_path: Path) -> None:
    """Sin huella, last_check viejo no tumba el Rollback (aviso en log)."""
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    device = _device("r4", last_check="2026-10-28 10:05:00")
    device.diff = [MagicMock(type="removed", text=" description vieja")]
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=device),
        patch.object(rb, "_apply_frr_sot"),
        patch.object(rb, "extract_via_docker", return_value=_FRR_SOT),
        patch.object(rb, "_git_sot_commit", return_value="abc1234"),
        patch.object(rb.logger, "warning") as warn,
    ):
        result = _call(
            "r4",
            _settings(tmp_path),
            expected_last_check="2026-10-28 10:00:00",
        )
    assert result.status == "applied"
    assert warn.called
    assert "expectedDriftFingerprint" in warn.call_args.args[0]


def test_rollback_frr_verifica_sync_y_guarda_extract(tmp_path: Path) -> None:
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    settings = _settings(tmp_path)
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=_device("r4")),
        patch.object(rb, "_apply_frr_sot") as apply,
        patch.object(rb, "extract_via_docker", return_value=_FRR_SOT),
        patch.object(rb, "_git_sot_commit", return_value="abc1234"),
    ):
        result = _call("r4", settings, expected_last_check="2026-10-28 10:00:00")
    apply.assert_called_once()
    assert result.status == "applied"
    assert result.verification_status == "sync"
    assert result.sot_commit == "abc1234"
    assert result.audit_id.startswith("RB-r4-")
    assert result.detail == "cambios_restantes=0"
    guardados = list(settings.extracted_configs_dir.glob("r4_*.txt"))
    assert len(guardados) == 1


def test_rollback_iptables_detecta_drift_restante(tmp_path: Path) -> None:
    (tmp_path / "fw1.rules").write_text(_FW_SOT, encoding="utf-8")
    running = _FW_SOT.replace("COMMIT", "-A INPUT -p tcp --dport 22 -j ACCEPT\nCOMMIT")
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("fw1", "iptables", "fw1.rules")),
        patch("netenforcer.dashboard.service.get_device", return_value=_device("fw1")),
        patch.object(rb, "_apply_iptables_sot") as apply,
        patch.object(rb, "extract_via_docker", return_value=running),
        patch.object(rb, "_git_sot_commit", return_value="abc1234"),
    ):
        result = _call("fw1", _settings(tmp_path))
    apply.assert_called_once()
    assert result.verification_status == "drift"
    assert result.detail.startswith("cambios_restantes=")
    assert result.detail != "cambios_restantes=0"


def test_rollback_verificacion_fallida_queda_unknown(tmp_path: Path) -> None:
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    settings = _settings(tmp_path)
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=_device("r4")),
        patch.object(rb, "_apply_frr_sot"),
        patch.object(rb, "extract_via_docker", side_effect=RuntimeError("timeout")),
        patch.object(rb, "_git_sot_commit", return_value="abc1234"),
    ):
        result = _call("r4", settings)
    assert result.verification_status == "unknown"
    assert result.detail == ""
    assert not settings.extracted_configs_dir.exists()


def test_rollback_no_falla_si_no_puede_guardar_extract(tmp_path: Path) -> None:
    (tmp_path / "r4.conf").write_text(_FRR_SOT, encoding="utf-8")
    settings = _settings(tmp_path)
    settings.extracted_configs_dir = tmp_path / "r4.conf"  # es un archivo: mkdir falla
    with (
        patch.object(rb, "get_entry", return_value=SotEntry("r4", "frr", "r4.conf")),
        patch("netenforcer.dashboard.service.get_device", return_value=_device("r4")),
        patch.object(rb, "_apply_frr_sot"),
        patch.object(rb, "extract_via_docker", return_value=_FRR_SOT),
        patch.object(rb, "_git_sot_commit", return_value="abc1234"),
    ):
        result = _call("r4", settings)
    assert result.status == "applied"
    assert result.verification_status == "sync"


# --- apply_sot_to_lab (arranque del lab) ------------------------------------


def test_apply_sot_to_lab_aplica_cada_tipo_y_sigue_ante_errores(tmp_path: Path) -> None:
    entries = (
        SotEntry("r1", "frr", "frr/r1.conf"),
        SotEntry("r2", "frr", "frr/r2.conf"),
        SotEntry("fw1", "iptables", "fw1/fw1.rules"),
        SotEntry("acc1", "l2switch", "l2/acc1.conf"),
        SotEntry("r3", "frr", "frr/r3.conf"),
        SotEntry("isp1", "frr", "frr/isp1.conf"),
        SotEntry("meraki", "meraki", "meraki/x.txt"),
    )
    for rel in ("frr/r1.conf", "frr/r2.conf", "fw1/fw1.rules", "l2/acc1.conf", "frr/isp1.conf"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x\n", encoding="utf-8")

    def _frr(host_id: str, _path: Path) -> None:
        if host_id == "r2":
            raise RuntimeError("vtysh caído")

    with (
        patch.object(rb, "iter_entries", return_value=entries),
        patch.object(rb, "_container_exists", side_effect=lambda h: h != "isp1"),
        patch.object(rb, "_apply_frr_sot", side_effect=_frr) as frr,
        patch.object(rb, "_apply_iptables_sot") as ipt,
        patch.object(rb, "apply_l2_sot") as l2,
    ):
        results = rb.apply_sot_to_lab(_settings(tmp_path))

    assert dict(results) == {
        "r1": "ok",
        "r2": "error: vtysh caído",
        "fw1": "ok",
        "acc1": "ok",
        "r3": "sin-sot",
        "isp1": "sin-contenedor",
    }
    assert [c.args[0] for c in frr.call_args_list] == ["r1", "r2"]
    ipt.assert_called_once()
    l2.assert_called_once_with("acc1", "x\n")


def test_container_exists_usa_docker_inspect() -> None:
    with patch.object(rb.subprocess, "run", return_value=MagicMock(returncode=0)) as run:
        assert rb._container_exists("r1") is True
    assert run.call_args[0][0] == ["docker", "inspect", "clab-netenforcer-dev-r1"]
    with patch.object(rb.subprocess, "run", return_value=MagicMock(returncode=1)):
        assert rb._container_exists("r9") is False
