"""Commit en ``prd/sot`` al actualizar la SoT (repositorios git locales, sin red)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.config.settings import Settings
from netenforcer.dashboard import actions
from netenforcer.sot.git_push import SotPushError, push_enabled, push_sot_file
from netenforcer.sot.promote import PromoteError

BRANCH = "prd/sot"
RELPATH = "frr/r1.conf"


def _git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def remote(tmp_path: Path) -> Path:
    """Repositorio «GitHub» local con la rama prd/sot y una SoT de r1."""
    bare = tmp_path / "remoto.git"
    _git("init", "-q", "--bare", str(bare))
    seed = tmp_path / "semilla"
    _git("init", "-q", "-b", BRANCH, str(seed))
    (seed / "04_Source_of_Truth" / "frr").mkdir(parents=True)
    (seed / "04_Source_of_Truth" / RELPATH).write_text("hostname r1\n", encoding="utf-8")
    (seed / "README.md").write_text("repo\n", encoding="utf-8")
    _git("add", ".", cwd=seed)
    _git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "inicial", cwd=seed)
    _git("push", "-q", str(bare), f"{BRANCH}:{BRANCH}", cwd=seed)
    return bare


def _settings(tmp_path: Path, remote: Path, branch: str = BRANCH) -> Settings:
    return Settings(
        sot_push_branch=branch,
        sot_push_repo=str(remote),
        sot_push_key="",
        state_dir=tmp_path / "estado",
    )


def test_apagado_por_defecto_no_hace_nada(tmp_path: Path, remote: Path) -> None:
    settings = _settings(tmp_path, remote, branch="")
    assert push_enabled(settings) is False
    assert push_sot_file(RELPATH, "x\n", message="m", author="a", settings=settings) is None


def test_commit_en_la_rama_con_autor_y_mensaje(tmp_path: Path, remote: Path) -> None:
    settings = _settings(tmp_path, remote)
    sha = push_sot_file(
        RELPATH,
        "hostname r1\ndescription nueva\n",
        message="sot(r1): SOT-r1-1\n\nAprobación de SO-1104-001",
        author="admin",
        settings=settings,
    )
    assert sha == _git("rev-parse", BRANCH, cwd=remote)
    assert _git("show", f"{BRANCH}:04_Source_of_Truth/{RELPATH}", cwd=remote).endswith("nueva")
    assert (
        _git("log", "-1", "--format=%an|%s", BRANCH, cwd=remote) == "admin (NOC)|sot(r1): SOT-r1-1"
    )
    # README fuera de la SoT no se toca (clon con solo 04_Source_of_Truth).
    assert _git("show", f"{BRANCH}:README.md", cwd=remote) == "repo"


def test_sin_cambios_no_crea_commit(tmp_path: Path, remote: Path) -> None:
    settings = _settings(tmp_path, remote)
    antes = _git("rev-parse", BRANCH, cwd=remote)
    sha = push_sot_file(RELPATH, "hostname r1\n", message="m", author="a", settings=settings)
    assert sha == antes == _git("rev-parse", BRANCH, cwd=remote)


def test_rama_inexistente_falla(tmp_path: Path, remote: Path) -> None:
    settings = _settings(tmp_path, remote, branch="no-existe")
    with pytest.raises(SotPushError):
        push_sot_file(RELPATH, "x\n", message="m", author="a", settings=settings)


def test_actualizar_sot_sin_commit_en_git_deshace_el_disco(tmp_path: Path) -> None:
    """Si el push falla, la SoT del disco vuelve a la anterior y la acción se rechaza."""
    sot = tmp_path / "04_Source_of_Truth"
    (sot / "frr").mkdir(parents=True)
    archivo = sot / RELPATH
    archivo.write_text("hostname r1\n", encoding="utf-8")
    settings = MagicMock(sot_root=sot, sot_push_branch=BRANCH)
    entry = MagicMock(relative_path=RELPATH)
    entry.resolve.return_value = archivo

    def promote(*_a: object, **_k: object) -> MagicMock:
        archivo.write_text("hostname r1\ndescription nueva\n", encoding="utf-8")
        return MagicMock(wrote=True, new_body="hostname r1\ndescription nueva\n", sot_path=archivo)

    body = {"confirm": "r1", "operator": "admin", "reason": "Actualizar SoT directo"}
    with (
        patch.object(actions, "get_entry", return_value=entry),
        patch.object(actions, "get_device", return_value=MagicMock(status="drift")),
        patch.object(actions, "sot_git_info", return_value={"commit": "local"}),
        patch.object(actions, "promote_host", side_effect=promote),
        patch.object(actions, "push_sot_file", side_effect=SotPushError("rechazado")),
    ):
        with pytest.raises(PromoteError, match="No se pudo guardar el cambio en Git"):
            actions.apply_sot_refresh("r1", body, settings=settings)
    assert archivo.read_text(encoding="utf-8") == "hostname r1\n"


def test_actualizar_sot_informa_el_commit_de_la_rama(tmp_path: Path) -> None:
    archivo = tmp_path / RELPATH
    archivo.parent.mkdir(parents=True)
    archivo.write_text("hostname r1\n", encoding="utf-8")
    settings = MagicMock(sot_root=tmp_path, sot_push_branch=BRANCH)
    entry = MagicMock(relative_path=RELPATH)
    entry.resolve.return_value = archivo
    body = {"confirm": "r1", "operator": "admin", "reason": "Actualizar SoT directo"}
    with (
        patch.object(actions, "get_entry", return_value=entry),
        patch.object(actions, "get_device", return_value=MagicMock(status="sync")),
        patch.object(actions, "sot_git_info", return_value={"commit": "local"}),
        patch.object(
            actions,
            "promote_host",
            return_value=MagicMock(wrote=True, new_body="x\n", sot_path=archivo),
        ),
        patch.object(actions, "push_sot_file", return_value="abc1234def") as push,
    ):
        res = actions.apply_sot_refresh("r1", body, settings=settings)
    assert res["current"]["commit"] == "abc1234def" and res["current"]["branch"] == BRANCH
    assert push.call_args.kwargs["author"] == "admin"
