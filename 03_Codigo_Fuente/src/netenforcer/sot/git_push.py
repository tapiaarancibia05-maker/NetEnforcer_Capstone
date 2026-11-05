"""Commit en la rama de la SoT de PRD (``prd/sot``) al actualizar la SoT desde el NOC.

En PRD la carpeta ``04_Source_of_Truth`` no es un repositorio: el sync la reemplaza cada 5 min con
la rama ``prd/sot``. Por eso, al aceptar una actualización, el archivo nuevo también se guarda como
commit en esa rama con la deploy key de escritura (Msg 51 de R2). Pasar de ``prd/sot`` a ``main``
sigue siendo por PR (GH-01).

Se activa solo si ``SOT_PUSH_BRANCH`` está definido; sin él no hace nada.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from netenforcer.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)

SOT_DIR = "04_Source_of_Truth"
_COMMITTER = ("NetEnforcer NOC", "noc@netenforcer.local")


class SotPushError(Exception):
    """No se pudo guardar el cambio de la SoT en la rama de Git."""


def push_enabled(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool((settings.sot_push_branch or "").strip())


def _env(settings: Settings) -> dict[str, str]:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    key = (settings.sot_push_key or "").strip()
    if key:
        known = settings.state_dir / "ssh" / "known_hosts"
        known.parent.mkdir(parents=True, exist_ok=True)
        env["GIT_SSH_COMMAND"] = (
            f"ssh -i {key} -o IdentitiesOnly=yes -o BatchMode=yes"
            f" -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile={known}"
        )
    return env


def _git(args: list[str], cwd: Path | None, env: dict[str, str]) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=90
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip().splitlines()
        raise SotPushError(detail[-1] if detail else f"git {args[0]} falló")
    return proc.stdout.strip()


def push_sot_file(
    relative_path: str,
    body: str,
    *,
    message: str,
    author: str,
    settings: Settings | None = None,
) -> str | None:
    """Escribe ``04_Source_of_Truth/<relative_path>`` en la rama y hace commit + push.

    Args:
        relative_path: Ruta del archivo bajo ``04_Source_of_Truth`` (p. ej. ``frr/r1.conf``).
        body: Contenido nuevo del archivo (el mismo que se escribió en el disco de PRD).
        message: Mensaje del commit (ID de la acción, solicitud y nota).
        author: Usuario del NOC que aplicó el cambio (queda como autor del commit).
        settings: Lee ``sot_push_branch``, ``sot_push_repo`` y ``sot_push_key``.

    Returns:
        SHA del commit en la rama (el último si no había nada que cambiar), o None si el
        commit en Git está apagado.

    Raises:
        SotPushError: Si falla el clone, el commit o el push.
    """
    settings = settings or get_settings()
    branch = (settings.sot_push_branch or "").strip()
    if not branch:
        return None
    repo = (settings.sot_push_repo or "").strip()
    env = _env(settings)
    try:
        return _commit_and_push(repo, branch, relative_path, body, message, author, env)
    except SotPushError:
        # Otro commit pudo llegar a la rama entre el clone y el push: se repite una vez desde cero.
        logger.warning("Primer intento de guardar la SoT en %s falló; se reintenta", branch)
        return _commit_and_push(repo, branch, relative_path, body, message, author, env)


def _commit_and_push(
    repo: str,
    branch: str,
    relative_path: str,
    body: str,
    message: str,
    author: str,
    env: dict[str, str],
) -> str:
    work = Path(tempfile.mkdtemp(prefix="ne-sot-push-"))
    try:
        # Clon liviano: solo la última versión de la rama y solo la carpeta de la SoT.
        _git(
            ["clone", "--depth", "1", "--branch", branch, "--no-checkout", repo, str(work)],
            None,
            env,
        )
        _git(["sparse-checkout", "set", SOT_DIR], work, env)
        _git(["checkout", branch], work, env)
        target = work / SOT_DIR / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        _git(["add", f"{SOT_DIR}/{relative_path}"], work, env)
        if not _git(["status", "--porcelain"], work, env):
            return _git(["rev-parse", "HEAD"], work, env)  # la rama ya tenía este contenido
        name, email = _COMMITTER
        _git(
            [
                "-c",
                f"user.name={name}",
                "-c",
                f"user.email={email}",
                "commit",
                "-q",
                "-m",
                message,
                "--author",
                f"{author or 'desconocido'} (NOC) <{email}>",
            ],
            work,
            env,
        )
        _git(["push", "-q", "origin", f"HEAD:{branch}"], work, env)
        sha = _git(["rev-parse", "HEAD"], work, env)
        logger.info("SoT guardada en %s: %s (%s)", branch, relative_path, sha[:7])
        return sha
    finally:
        shutil.rmtree(work, ignore_errors=True)
