"""Consola R4 de NetEnforcer: panel de mando de Giovanni (R4) para inicio, revisiones y auditorías.

Uso:
    python r4.py                      → menú interactivo (pregunta QA o PRD al iniciar)
    python r4.py inicio [--json]      → inicio de sesión de solo lectura
    python r4.py ec2 | meraki [--json]

Etapa A (núcleo + inicio de sesión). Las demás opciones se agregan como módulos.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import click
from rich.table import Table

sys.path.insert(0, str(Path(__file__).resolve().parent))

from consola_r4 import inicio, preauditoria  # noqa: E402
from consola_r4.nucleo import (  # noqa: E402
    Contexto,
    GuardaError,
    Riesgo,
    cargar_config,
    consola,
    elegir_entorno,
    explicar,
    registrar,
    verificar_identidad_aws,
    verificar_rama,
)


@dataclass
class Opcion:
    """Entrada del menú: cada módulo registra las suyas."""

    clave: str
    titulo: str
    riesgo: Riesgo
    accion: Callable[[Contexto], None] | None  # None = próximamente


def _inicio(ctx: Contexto) -> None:
    explicar(
        "Inicio de sesión",
        "Trae los cambios de GitHub y muestra commits y mensajes nuevos, "
        "el estado de las EC2 y el de Meraki.",
        "Antes de trabajar hay que saber qué cambió el equipo "
        "y en qué estado está la infraestructura.",
        "git fetch · git log rama..origin/main · aws ec2 describe-instances · GET Meraki",
    )
    datos = inicio.resumen(ctx)
    inicio.mostrar(datos)
    registrar("inicio de sesión", ctx, "ok")


def _ec2(ctx: Contexto) -> None:
    explicar(
        "Estado de las EC2",
        "Muestra si QA y PRD están encendidas y quién hizo el último cambio.",
        "Para no apagar una instancia que otro rol está usando.",
        "aws ec2 describe-instances · aws cloudtrail lookup-events",
    )
    for e in inicio.ec2_estado(ctx.config):
        consola.print(
            f"  {e['entorno']} {e['nombre']}: [bold]{e['estado']}[/] · {e['ultimo_evento'] or '—'}"
        )


def _meraki(ctx: Contexto) -> None:
    explicar(
        "Estado de Meraki",
        "Licencia y equipos de la organización (solo lectura).",
        "La licencia vence y los equipos están en el DC de AFP UNO: "
        "hay que vigilarlos a distancia.",
        "GET /organizations/{id}/licenses/overview · GET /organizations/{id}/devices/statuses",
    )
    mk = inicio.meraki_estado(ctx.config)
    consola.print(
        mk
        if "error" in mk
        else f"  licencia: {mk['licencia']} · equipos online: "
        f"{sum(e['estado'] == 'online' for e in mk['equipos'])}/{len(mk['equipos'])}"
    )


def _preauditoria(ctx: Contexto) -> None:
    explicar(
        "Pre-auditoría de infraestructura",
        "Evalúa el catálogo de controles (línea base + normas) contra el entorno, AWS y Meraki.",
        "Mide las brechas antes de corregir o de fotografiar la SoT; la matriz es evidencia.",
        "aws ssm send-command (lectura) · aws ec2/iam/cloudtrail describe · GET Meraki",
    )
    filas = preauditoria.ejecutar_preauditoria(ctx)
    ruta = preauditoria.mostrar_y_guardar(filas, ctx)
    registrar(f"pre-auditoría ({sum(f['cumple'] for f in filas)}/{len(filas)})", ctx, str(ruta))


MENU: list[Opcion] = [
    Opcion("1", "Inicio de sesión (Git, mensajes, EC2, Meraki)", Riesgo.LECTURA, _inicio),
    Opcion("2", "Estado de las EC2", Riesgo.LECTURA, _ec2),
    Opcion("3", "Estado de Meraki", Riesgo.LECTURA, _meraki),
    Opcion(
        "4",
        "Pre-auditoría de infraestructura (matriz de cumplimiento)",
        Riesgo.LECTURA,
        _preauditoria,
    ),
    Opcion("5", "Carga de línea base de políticas (etapa B2)", Riesgo.COMPARTIDO, None),
    Opcion("6", "Auditoría formal y mensajes de corrección (etapa C)", Riesgo.LECTURA, None),
    Opcion("7", "Respaldo en Git: commit, push y PR (etapa A2)", Riesgo.COMPARTIDO, None),
    Opcion("8", "Cierre de sesión (etapa A2)", Riesgo.LECTURA, None),
]


def _contexto(entorno: str | None) -> Contexto:
    cfg = cargar_config()
    ctx = Contexto(entorno or elegir_entorno(), cfg)
    verificar_rama(cfg)
    arn = verificar_identidad_aws(cfg)
    consola.print(f"[green]Identidad AWS verificada:[/] {arn} · entorno [bold]{ctx.entorno}[/]")
    return ctx


def menu(ctx: Contexto) -> None:
    while True:
        t = Table(title=f"Consola R4 · entorno {ctx.entorno}", show_header=False)
        for o in MENU:
            estado = "" if o.accion else " [dim](próximamente)[/]"
            t.add_row(o.clave, o.titulo + estado, o.riesgo.value)
        t.add_row("E", "Cambiar de entorno (QA/PRD)", "")
        t.add_row("0", "Salir", "")
        consola.print(t)
        eleccion = consola.input("Opción: ").strip().upper()
        if eleccion == "0":
            return
        if eleccion == "E":
            ctx.entorno = elegir_entorno(ctx.entorno)
            continue
        opcion = next((o for o in MENU if o.clave == eleccion), None)
        if opcion is None:
            consola.print("[red]Opción inválida.[/]")
        elif opcion.accion is None:
            consola.print("[yellow]Esta opción llega en una etapa siguiente.[/]")
        else:
            opcion.accion(ctx)


@click.group(invoke_without_command=True)
@click.option(
    "--entorno", type=click.Choice(["QA", "PRD"]), default=None, help="Omite la pregunta inicial."
)
@click.pass_context
def cli(click_ctx: click.Context, entorno: str | None) -> None:
    """Consola R4 de NetEnforcer."""
    try:
        click_ctx.obj = _contexto(entorno) if click_ctx.invoked_subcommand is None else entorno
    except GuardaError as exc:
        consola.print(f"[bold red]Guarda:[/] {exc}")
        sys.exit(2)
    if click_ctx.invoked_subcommand is None:
        menu(click_ctx.obj)


@cli.command("inicio")
@click.option("--json", "como_json", is_flag=True, help="Salida JSON (para Claude o scripts).")
@click.option("--sin-fetch", is_flag=True, help="No consulta GitHub (más rápido).")
@click.pass_obj
def cmd_inicio(entorno: str | None, como_json: bool, sin_fetch: bool) -> None:
    """Inicio de sesión de solo lectura."""
    ctx = Contexto(entorno or "QA", cargar_config())
    datos = inicio.resumen(ctx, traer=not sin_fetch)
    if como_json:
        click.echo(inicio.como_json(datos))
    else:
        inicio.mostrar(datos)
    registrar("inicio de sesión (subcomando)", ctx, "ok")


@cli.command("ec2")
@click.option("--json", "como_json", is_flag=True)
def cmd_ec2(como_json: bool) -> None:
    """Estado de las dos EC2."""
    filas = inicio.ec2_estado(cargar_config())
    click.echo(
        inicio.como_json(filas)
        if como_json
        else "\n".join(
            f"{e['entorno']} {e['nombre']}: {e['estado']} · {e['ultimo_evento'] or '—'}"
            for e in filas
        )
    )


@cli.command("preauditoria")
@click.option("--json", "como_json", is_flag=True, help="Salida JSON de la matriz.")
@click.pass_obj
def cmd_preauditoria(entorno: str | None, como_json: bool) -> None:
    """Pre-auditoría de infraestructura (solo lectura)."""
    ctx = Contexto(entorno or "QA", cargar_config())
    filas = preauditoria.ejecutar_preauditoria(ctx)
    if como_json:
        click.echo(inicio.como_json(filas))
    else:
        preauditoria.mostrar_y_guardar(filas, ctx)
    registrar("pre-auditoría (subcomando)", ctx, f"{sum(f['cumple'] for f in filas)}/{len(filas)}")


@cli.command("meraki")
@click.option("--json", "como_json", is_flag=True)
def cmd_meraki(como_json: bool) -> None:
    """Licencia y equipos de Meraki (solo lectura)."""
    mk = inicio.meraki_estado(cargar_config())
    click.echo(inicio.como_json(mk))


if __name__ == "__main__":
    cli()
