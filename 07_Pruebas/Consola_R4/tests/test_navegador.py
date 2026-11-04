"""La consola se abre en Chrome con el perfil de alumno, buscado por correo (sin abrir Chrome)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from web import navegador


def _local_state(tmp_path: Path, perfiles: dict[str, str]) -> Path:
    ruta = tmp_path / "Local State"
    cache = {carpeta: {"user_name": correo} for carpeta, correo in perfiles.items()}
    ruta.write_text(json.dumps({"profile": {"info_cache": cache}}), encoding="utf-8")
    return ruta


def _chrome(tmp_path: Path) -> tuple[Path, ...]:
    exe = tmp_path / "chrome.exe"
    exe.write_text("", encoding="utf-8")
    return (tmp_path / "no-existe.exe", exe)


def test_busca_el_perfil_por_correo_sin_importar_mayusculas(tmp_path):
    ls = _local_state(tmp_path, {"Default": "otro@gmail.com", "Profile 7": "Gi.Borzone@duocuc.cl"})
    assert navegador.carpeta_perfil("gi.borzone@duocuc.cl", ls) == "Profile 7"


def test_comando_abre_chrome_con_la_carpeta_del_perfil(tmp_path):
    ls = _local_state(tmp_path, {"Default": "otro@gmail.com", "Profile 1": "gi.borzone@duocuc.cl"})
    linea = navegador.comando(
        "http://127.0.0.1:8765/?t=x", local_state=ls, chromes=_chrome(tmp_path)
    )
    assert linea[1:] == ["--profile-directory=Profile 1", "http://127.0.0.1:8765/?t=x"]
    assert linea[0].endswith("chrome.exe")


def test_sin_el_perfil_de_alumno_no_abre_otro(tmp_path):
    ls = _local_state(tmp_path, {"Default": "gioborga@gmail.com"})
    with pytest.raises(navegador.SinPerfil, match="gi.borzone@duocuc.cl"):
        navegador.comando("u", local_state=ls, chromes=_chrome(tmp_path))


def test_sin_chrome_o_sin_local_state(tmp_path):
    with pytest.raises(navegador.SinPerfil, match="Chrome"):
        navegador.comando("u", chromes=(tmp_path / "no.exe",))
    assert navegador.carpeta_perfil("x@y.cl", tmp_path / "no-existe") is None
