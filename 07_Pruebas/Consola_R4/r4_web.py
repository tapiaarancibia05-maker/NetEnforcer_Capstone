"""Consola web R4: abre la interfaz gráfica en el navegador (solo en este PC).

Uso (desde la raíz del repositorio, con el venv de 03_Codigo_Fuente):

    python 07_Pruebas/Consola_R4/r4_web.py              → abre http://127.0.0.1:8765
    python 07_Pruebas/Consola_R4/r4_web.py --puerto 8800 --no-abrir

Cada arranque crea una llave nueva: la página solo funciona en la pestaña que abre este programa.
Para cerrar la consola, Ctrl+C en esta terminal.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import click

sys.path.insert(0, str(Path(__file__).resolve().parent))

from consola_r4.nucleo import GuardaError  # noqa: E402
from web import acciones, navegador, seguridad  # noqa: E402
from web.servidor import crear_app  # noqa: E402


class _SinResetDeWindows(logging.Filter):
    """Oculta el ConnectionResetError (WinError 10054) que asyncio registra en Windows cuando el
    navegador cierra una conexión: no es una falla de la consola."""

    def filter(self, record: logging.LogRecord) -> bool:
        exc = record.exc_info[1] if record.exc_info else None
        return not isinstance(exc, ConnectionResetError)


@click.command()
@click.option("--puerto", default=8765, show_default=True, help="Puerto local (127.0.0.1).")
@click.option("--no-abrir", is_flag=True, help="No abrir el navegador automáticamente.")
def main(puerto: int, no_abrir: bool) -> None:
    import uvicorn

    logging.getLogger("asyncio").addFilter(_SinResetDeWindows())
    try:
        # Desde el 04/11 se trabaja en PRD; igual se confirma PRD o QA al abrir la página.
        sesion = acciones.Sesion(entorno="PRD", confirmado=False)
    except GuardaError as exc:
        raise click.ClickException(str(exc)) from exc
    llave = seguridad.nueva_llave()
    app = crear_app(sesion, llave, puerto)
    url = f"http://127.0.0.1:{puerto}/?t={llave}"
    click.echo(f"Consola web R4 en http://127.0.0.1:{puerto} (solo este PC). Ctrl+C para cerrar.")
    if no_abrir:
        click.echo(f"Abre en Chrome, perfil de alumno ({navegador.CORREO_ALUMNO}): {url}")
    else:
        # Siempre en el perfil de alumno; si no se encuentra, no se abre otro perfil.
        try:
            carpeta = navegador.abrir(url)
            click.echo(f"Abierta en Chrome, perfil de alumno ({carpeta}).")
        except (navegador.SinPerfil, OSError) as exc:
            perfil = f"Chrome, perfil de alumno ({navegador.CORREO_ALUMNO})"
            click.echo(f"⚠️ {exc}. Abre a mano en {perfil}: {url}")
    uvicorn.run(app, host="127.0.0.1", port=puerto, log_level="warning")


if __name__ == "__main__":
    main()
