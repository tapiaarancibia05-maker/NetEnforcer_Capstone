"""Colector GitHub: configuración de seguridad del repositorio (solo lectura).

Usa `gh api` con la sesión del integrante y `detect-secrets` sobre la copia local.
De detect-secrets solo se guarda el tipo de hallazgo, el archivo y la línea,
nunca el valor.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

_HTTP = re.compile(r"HTTP (\d{3})")


def _gh() -> str | None:
    return shutil.which("gh") or next(
        (str(p) for p in (Path("C:/Program Files/GitHub CLI/gh.exe"),) if p.is_file()),
        None,
    )


def gh_api(gh: str, ruta: str) -> tuple[bool, Any]:
    p = subprocess.run(
        [gh, "api", ruta], capture_output=True, encoding="utf-8", errors="replace", timeout=60
    )
    if p.returncode != 0:
        m = _HTTP.search(p.stderr)
        return False, f"HTTP {m.group(1)}" if m else p.stderr.strip()[:200]
    try:
        return True, json.loads(p.stdout) if p.stdout.strip() else {}
    except json.JSONDecodeError:
        return True, {}


def repo_desde_git(raiz: Path) -> str | None:
    p = subprocess.run(
        ["git", "-C", str(raiz), "remote", "get-url", "origin"],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    m = re.search(r"github\.com[:/](.+?/.+?)(\.git)?$", p.stdout.strip())
    return m.group(1) if m else None


def baseline_conocidos(raiz: Path) -> set[tuple[str, str]]:
    """(archivo, hash) de los falsos positivos ya revisados y registrados en .secrets.baseline."""
    try:
        datos = json.loads((raiz / ".secrets.baseline").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {
        (f.replace("\\", "/"), s.get("hashed_secret", ""))
        for f, lista in datos.get("results", {}).items()
        for s in lista
    }


def detect_secrets(raiz: Path, ejecutable: str | None) -> dict:
    """Escanea el repo y descuenta lo registrado en .secrets.baseline (ya revisado como falso
    positivo); el propio baseline no se escanea. Un secreto real no debe ir al baseline."""
    if not ejecutable:
        return {"ok": False, "error": "detect-secrets no instalado"}
    excluir = r"(^|/)(Local_NoGit|venv|\.venv|node_modules)/|(^|/)\.secrets\.baseline$"
    p = subprocess.run(
        [ejecutable, "scan", "--exclude-files", excluir],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=raiz,
        timeout=600,
    )
    try:
        resultados = json.loads(p.stdout).get("results", {})
    except json.JSONDecodeError:
        return {"ok": False, "error": p.stderr.strip()[:200]}
    conocidos = baseline_conocidos(raiz)
    hallazgos, registrados, descontados = [], 0, set()
    for f, lista in resultados.items():
        for s in lista:
            archivo = f.replace("\\", "/")
            if (archivo, s.get("hashed_secret", "")) in conocidos:
                registrados += 1
                descontados.add(archivo)
                continue
            hallazgos.append({"archivo": f, "tipo": s.get("type"), "linea": s.get("line_number")})
    # Los archivos descontados se informan: el baseline no debe esconder un secreto real.
    return {
        "ok": True,
        "hallazgos": hallazgos,
        "registrados": registrados,
        "descontados": sorted(descontados),
    }


def recolectar(raiz: Path, detect_secrets_exe: str | None = None) -> dict:
    gh = _gh()
    if not gh:
        return {"no_verificable": "GitHub CLI (gh) no está instalado."}
    repo = repo_desde_git(raiz)
    if not repo:
        return {"no_verificable": "No se pudo identificar el repositorio en GitHub."}
    r: dict[str, Any] = {"repo": repo}

    def guardar(clave: str, ruta: str) -> Any:
        ok, d = gh_api(gh, ruta)
        r[clave] = {"ok": ok, "datos": d} if ok else {"ok": False, "error": d}
        return d if ok else None

    info = guardar("repo_info", f"repos/{repo}") or {}
    rama = info.get("default_branch", "main")
    guardar("rama_info", f"repos/{repo}/branches/{rama}")
    guardar("proteccion", f"repos/{repo}/branches/{rama}/protection")
    guardar("alertas_vulnerabilidades", f"repos/{repo}/vulnerability-alerts")
    colab = guardar("colaboradores", f"repos/{repo}/collaborators?affiliation=all")
    if colab is not None:
        r["colaboradores"]["datos"] = [
            {"login": c.get("login"), "permisos": c.get("role_name")} for c in colab
        ]
    r["archivos"] = {
        nombre: (raiz / nombre).is_file()
        for nombre in (
            ".github/CODEOWNERS",
            "CODEOWNERS",
            ".github/dependabot.yml",
            ".gitignore",
            ".secrets.baseline",
        )
    }
    # Git decide si .env quedaría excluido (respeta todas las reglas de .gitignore).
    r["gitignore_env"] = (
        subprocess.run(["git", "-C", str(raiz), "check-ignore", "-q", ".env"]).returncode == 0
    )
    r["detect_secrets"] = detect_secrets(raiz, detect_secrets_exe)
    return r
