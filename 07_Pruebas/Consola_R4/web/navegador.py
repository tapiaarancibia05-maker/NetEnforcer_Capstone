"""Abre la consola en Chrome con el perfil de alumno de Giovanni, nunca en otro perfil.

La carpeta del perfil («Profile 1», etc.) se busca por el correo en el archivo «Local State» de
Chrome, así que sigue funcionando aunque Chrome renumere los perfiles. Si no se encuentra Chrome o
el perfil, no se abre otro navegador: la consola muestra el enlace para abrirlo a mano.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

CORREO_ALUMNO = "gi.borzone@duocuc.cl"
CHROMES = (
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
)
LOCAL_STATE = (
    Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "User Data" / "Local State"
)


class SinPerfil(RuntimeError):
    """No se encontró Chrome o el perfil de alumno."""


def carpeta_perfil(correo: str = CORREO_ALUMNO, local_state: Path = LOCAL_STATE) -> str | None:
    """Carpeta del perfil de Chrome con sesión iniciada en `correo` (p. ej. «Profile 1»)."""
    try:
        datos = json.loads(local_state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    perfiles = datos.get("profile", {}).get("info_cache", {})
    for carpeta, info in perfiles.items():
        if str(info.get("user_name", "")).strip().lower() == correo.lower():
            return str(carpeta)
    return None


def comando(
    url: str,
    correo: str = CORREO_ALUMNO,
    local_state: Path = LOCAL_STATE,
    chromes: tuple[Path, ...] = CHROMES,
) -> list[str]:
    """Línea de comando que abre `url` en Chrome con el perfil de `correo`."""
    chrome = next((c for c in chromes if c.exists()), None)
    if chrome is None:
        raise SinPerfil("No encontré Chrome instalado")
    carpeta = carpeta_perfil(correo, local_state)
    if carpeta is None:
        raise SinPerfil(f"Chrome no tiene un perfil con la sesión de {correo}")
    return [str(chrome), f"--profile-directory={carpeta}", url]


def abrir(url: str) -> str:
    """Abre `url` en el perfil de alumno y devuelve la carpeta del perfil usada."""
    linea = comando(url)
    subprocess.Popen(linea, close_fds=True)  # noqa: S603 (ruta fija de Chrome, sin shell)
    return linea[1].split("=", 1)[1]
