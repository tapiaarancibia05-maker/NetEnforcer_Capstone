"""Consola web R4: abre la interfaz gráfica en el navegador (solo en este PC).

Uso (desde la raíz del repositorio, con el venv de 03_Codigo_Fuente):

    python 07_Pruebas/Consola_R4/r4_web.py              → abre http://127.0.0.1:8765
    python 07_Pruebas/Consola_R4/r4_web.py --puerto 8800 --no-abrir

Cada arranque crea una llave nueva: la página solo funciona en la pestaña que abre este programa.
Para cerrar la consola, Ctrl+C en esta terminal.
"""

from __future__ import annotations

import sys
import webbrowser
from pathlib import Path

import click

sys.path.insert(0, str(Path(__file__).resolve().parent))

from consola_r4.nucleo import GuardaError  # noqa: E402
from web import acciones, seguridad  # noqa: E402
from web.servidor import crear_app  # noqa: E402


@click.command()
@click.option("--puerto", default=8765, show_default=True, help="Puerto local (127.0.0.1).")
@click.option("--no-abrir", is_flag=True, help="No abrir el navegador automáticamente.")
def main(puerto: int, no_abrir: bool) -> None:
    import uvicorn

    try:
        sesion = acciones.Sesion()
    except GuardaError as exc:
        raise click.ClickException(str(exc)) from exc
    llave = seguridad.nueva_llave()
    app = crear_app(sesion, llave, puerto)
    url = f"http://127.0.0.1:{puerto}/?t={llave}"
    click.echo(f"Consola web R4 en http://127.0.0.1:{puerto} (solo este PC). Ctrl+C para cerrar.")
    if not no_abrir:
        webbrowser.open(url)
    else:
        click.echo(f"Abre: {url}")
    uvicorn.run(app, host="127.0.0.1", port=puerto, log_level="warning")


if __name__ == "__main__":
    main()
