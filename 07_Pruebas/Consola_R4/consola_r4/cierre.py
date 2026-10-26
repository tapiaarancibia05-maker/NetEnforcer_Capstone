"""Cierre de sesión (opción 8): Git pendiente, apagado de las EC2 y nota de sesión.

Equivale al comando /cierre de Claude Code, salvo dos cosas que la consola no hace: el commit y el
push (opción 7, aún bloqueada) y el tablero, que solo escribe Claude Code (escritor único).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.prompt import Prompt
from rich.table import Table

from consola_r4.nucleo import REGISTRO, RAIZ, Contexto, consola, ejecutar


def git_pendiente(cfg: dict[str, Any]) -> dict[str, Any]:
    """Cambios sin commit, commits sin subir y distancia con main."""
    g = ["git", "-C", str(RAIZ), "--no-optional-locks"]
    _, rama = ejecutar(g + ["branch", "--show-current"])
    _, cambios = ejecutar(g + ["status", "--short"])
    code, sin_subir = ejecutar(g + ["rev-list", "--count", f"origin/{cfg['rama']}..{cfg['rama']}"])
    _, adelante = ejecutar(g + ["rev-list", "--count", f"origin/main..{cfg['rama']}"])
    return {
        "rama": rama.strip(),
        "cambios": [x for x in cambios.splitlines() if x.strip()],
        "sin_subir": sin_subir.strip() if code == 0 else "?",
        "adelante_de_main": adelante.strip() or "?",
    }


def quien_encendio(ultimo_evento: str) -> str | None:
    """Usuario del último StartInstances ('StartInstances Cursor 2026-…' → 'Cursor')."""
    partes = ultimo_evento.split()
    return partes[1] if len(partes) >= 2 and partes[0] == "StartInstances" else None


def palabra_para_apagar(entorno_instancia: str) -> str:
    """PRD exige escribir PRD; QA, CONFIRMO."""
    return "PRD" if entorno_instancia == "PRD" else "CONFIRMO"


def ofrecer_apagado(
    ctx: Contexto, ec2: list[dict[str, str]], preguntar: Any = Prompt.ask
) -> dict[str, str]:
    """Ofrece apagar cada EC2 encendida; devuelve el estado final por entorno."""
    cfg = ctx.config
    final = {e["entorno"]: e["estado"] for e in ec2}
    for e in ec2:
        if e["estado"] != "running":
            continue
        quien = quien_encendio(e["ultimo_evento"])
        if e["entorno"] == "PRD":
            # Regla del equipo: PRD no se toca desde la consola (ni para apagarlo).
            consola.print(
                f"[bold yellow]{e['nombre']} (PRD) está encendida"
                + (f" por {quien}" if quien else "")
                + ": la consola no apaga PRD. Acuérdalo con el equipo.[/]"
            )
            continue
        ajena = quien is not None and quien != cfg["usuario_iam"]
        if ajena:
            consola.print(
                f"[bold yellow]{e['nombre']} la encendió {quien}: puede estar trabajando. "
                "Pregúntale antes de apagarla.[/]"
            )
        defecto = "n" if ajena else "s"
        if (
            preguntar(
                f"¿Apagar {e['nombre']} ({e['entorno']})?", choices=["s", "n"], default=defecto
            )
            != "s"
        ):
            continue
        palabra = palabra_para_apagar(e["entorno"])
        if preguntar(f"Apagar es un cambio en AWS. Escribe {palabra}") != palabra:
            consola.print("No se apaga.")
            continue
        iid = cfg["ec2"][e["entorno"]]["id"]
        code, out = ejecutar(
            [
                "aws",
                "ec2",
                "stop-instances",
                "--profile",
                cfg["perfil_aws"],
                "--region",
                cfg["region"],
                "--instance-ids",
                iid,
                "--query",
                "StoppingInstances[0].CurrentState.Name",
                "--output",
                "text",
            ]
        )
        if code == 0:
            final[e["entorno"]] = out.strip() or "stopping"
            consola.print(f"[green]{e['nombre']}: {final[e['entorno']]}[/] (se apaga en ~1 min)")
        else:
            consola.print(f"[red]No se pudo apagar {e['nombre']}: {out.strip()}[/]")
    return final


def acciones_de_hoy(registro: Path = REGISTRO, hoy: str | None = None) -> list[dict[str, Any]]:
    """Acciones registradas hoy por la consola (fecha UTC del registro)."""
    hoy = hoy or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if not registro.exists():
        return []
    filas = []
    for linea in registro.read_text(encoding="utf-8").splitlines():
        try:
            fila = json.loads(linea)
        except ValueError:
            continue
        if str(fila.get("fecha_utc", "")).startswith(hoy):
            filas.append(fila)
    return filas


def mostrar_git(g: dict[str, Any]) -> None:
    t = Table(title="Git al cerrar", show_header=False)
    t.add_row("Rama", g["rama"])
    t.add_row(
        "Cambios sin commit",
        f"[yellow]{len(g['cambios'])}[/]" if g["cambios"] else "0",
    )
    t.add_row("Commits sin subir a GitHub", g["sin_subir"])
    t.add_row("Commits adelante de main (sin PR)", g["adelante_de_main"])
    consola.print(t)
    for c in g["cambios"][:15]:
        consola.print(f"  {c}")
    if len(g["cambios"]) > 15:
        consola.print(f"  … y {len(g['cambios']) - 15} más (git status para la lista completa)")
    if g["cambios"] or g["sin_subir"] not in ("0", "?"):
        consola.print(
            "[yellow]Para respaldarlos: en Claude Code, /pr (commit, push y PR con tus dos OK). "
            "La opción 7 de la consola sigue bloqueada.[/]"
        )


def linea_ec2(final: dict[str, str], cfg: dict[str, Any]) -> str:
    return " · ".join(f"{cfg['ec2'][e]['nombre']}: {estado}" for e, estado in final.items())
