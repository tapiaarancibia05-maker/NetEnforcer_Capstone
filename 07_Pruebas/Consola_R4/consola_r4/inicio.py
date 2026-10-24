"""Inicio de sesión (solo lectura): Git, mensajes del equipo, EC2 y Meraki.

Equivale al comando /inicio de Claude Code, pero corre en el PC sin gastar créditos.
Cada función devuelve un dict (para --json) y la vista lo muestra con tablas.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import requests
from rich.table import Table

from consola_r4.nucleo import RAIZ, Contexto, consola, ejecutar, meraki_key

_MENSAJE_RE = re.compile(r"^## (Mensaje \d+[^\n]*)$", re.M)
_CAMPO_RE = re.compile(
    r"^\|\s*\*\*(?P<campo>Fecha|De|Estado|Asunto)\*\*\s*\|\s*(?P<valor>.+?)\s*\|", re.M
)


def git_estado(cfg: dict[str, Any], traer: bool = True) -> dict[str, Any]:
    """Commits nuevos en origin/main, mensajes que traen y estado de la rama personal."""
    g = ["git", "-C", str(RAIZ)]
    if traer:
        ejecutar(g + ["fetch", "origin"], timeout=60)
    _, nuevos = ejecutar(g + ["log", "--format=%h %an %s", f"{cfg['rama']}..origin/main"])
    _, msgs = ejecutar(
        g
        + [
            "diff",
            "--stat",
            f"{cfg['rama']}..origin/main",
            "--",
            "09_Planificacion/Mensajes_Equipo",
        ]
    )
    _, cuenta = ejecutar(
        g + ["rev-list", "--left-right", "--count", f"origin/main...{cfg['rama']}"]
    )
    _, cambios = ejecutar(g + ["--no-optional-locks", "status", "--short"])
    _, rama = ejecutar(g + ["branch", "--show-current"])
    atras, adelante = (cuenta.split() + ["?", "?"])[:2]
    return {
        "rama_actual": rama.strip(),
        "commits_nuevos_main": [x for x in nuevos.splitlines() if x.strip()],
        "mensajes_en_commits_nuevos": [x for x in msgs.splitlines() if "|" in x],
        "rama_atras_de_main": atras,
        "rama_adelante_de_main": adelante,
        "cambios_sin_commit": [x for x in cambios.splitlines() if x.strip()],
    }


def mensajes_nuevos(ruta: Path) -> list[dict[str, str]]:
    """Mensajes del buzón con estado `nuevo` (fecha, de, asunto)."""
    if not ruta.exists():
        return []
    texto = ruta.read_text(encoding="utf-8")
    partes = _MENSAJE_RE.split(texto)
    nuevos = []
    for titulo, cuerpo in zip(partes[1::2], partes[2::2]):
        campos = {m["campo"]: m["valor"].strip("` ") for m in _CAMPO_RE.finditer(cuerpo)}
        if campos.get("Estado", "").lower() == "nuevo":
            nuevos.append({"titulo": titulo, **campos})
    return nuevos


def ec2_estado(cfg: dict[str, Any]) -> list[dict[str, str]]:
    """Estado de las dos EC2 y quién las encendió por última vez (CloudTrail)."""
    filas = []
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]
    for entorno, datos in cfg["ec2"].items():
        _, estado = ejecutar(
            [
                "aws",
                "ec2",
                "describe-instances",
                *base,
                "--instance-ids",
                datos["id"],
                "--query",
                "Reservations[0].Instances[0].State.Name",
                "--output",
                "text",
            ],
            timeout=40,
        )
        _, quien = ejecutar(
            [
                "aws",
                "cloudtrail",
                "lookup-events",
                *base,
                "--max-results",
                "50",
                "--lookup-attributes",
                f"AttributeKey=ResourceName,AttributeValue={datos['id']}",
                "--query",
                "Events[?EventName=='StartInstances'||EventName=='StopInstances']"
                "|[0].[EventName,Username,EventTime]",
                "--output",
                "text",
            ],
            timeout=40,
        )
        filas.append(
            {
                "entorno": entorno,
                "nombre": datos["nombre"],
                "estado": estado.strip(),
                "ultimo_evento": "" if quien.strip() in ("", "None") else " ".join(quien.split()),
            }
        )
    return filas


def meraki_estado(cfg: dict[str, Any]) -> dict[str, Any]:
    """Licencia y equipos de la org Meraki (GET, con reintento ante HTTP 429)."""
    key = meraki_key()
    if not key:
        return {"error": "No existe la variable MERAKI_API_KEY"}
    base = f"https://api.meraki.com/api/v1/organizations/{cfg['meraki']['org_id']}"
    cab = {"X-Cisco-Meraki-API-Key": key}

    def get(ruta: str) -> Any:
        for intento in range(7):
            r = requests.get(base + ruta, headers=cab, timeout=20)
            if r.status_code == 429:
                time.sleep(max(int(r.headers.get("Retry-After", 0) or 0), 2 * (intento + 1)))
                continue
            r.raise_for_status()
            return r.json()
        raise RuntimeError("límite de solicitudes de Meraki (429) persistente")

    try:
        lic = get("/licenses/overview")
        equipos = get("/devices/statuses")
    except (requests.RequestException, RuntimeError) as exc:
        return {"error": str(exc)}
    return {
        "licencia": lic.get("status"),
        "equipos": [
            {"nombre": e.get("name"), "modelo": e.get("model"), "estado": e.get("status")}
            for e in equipos
        ],
    }


def resumen(ctx: Contexto, traer: bool = True) -> dict[str, Any]:
    """Junta todo el inicio de sesión en un dict (base para --json y para la vista)."""
    cfg = ctx.config
    return {
        "entorno": ctx.entorno,
        "git": git_estado(cfg, traer),
        "mensajes_nuevos": mensajes_nuevos(RAIZ / cfg["buzon"]),
        "ec2": ec2_estado(cfg),
        "meraki": meraki_estado(cfg),
    }


def mostrar(datos: dict[str, Any]) -> None:
    """Vista en tablas del inicio de sesión, con alertas en color."""
    g = datos["git"]
    t = Table(title="Git", show_header=False)
    t.add_row("Rama actual", g["rama_actual"])
    t.add_row("Commits nuevos en main", str(len(g["commits_nuevos_main"])) or "0")
    t.add_row(
        "Tu rama vs main",
        f"{g['rama_atras_de_main']} atrás · {g['rama_adelante_de_main']} adelante",
    )
    t.add_row(
        "Cambios sin commit",
        f"[yellow]{len(g['cambios_sin_commit'])}[/]" if g["cambios_sin_commit"] else "0",
    )
    consola.print(t)
    for c in g["commits_nuevos_main"]:
        consola.print(f"  • {c}")
    if g["mensajes_en_commits_nuevos"]:
        consola.print(
            "[bold yellow]Los commits nuevos traen mensajes del equipo: "
            "revísalos antes de traerlos.[/]"
        )

    m = datos["mensajes_nuevos"]
    consola.print(f"\n[bold]Mensajes nuevos en tu buzón:[/] {len(m) or 'ninguno'}")
    for x in m:
        consola.print(f"  • {x['titulo']} · {x.get('Fecha', '')} · de {x.get('De', '')}")

    t = Table(title="EC2")
    for col in ("Entorno", "Nombre", "Estado", "Último encendido/apagado"):
        t.add_column(col)
    for e in datos["ec2"]:
        color = "green" if e["estado"] == "running" else "dim"
        t.add_row(
            e["entorno"], e["nombre"], f"[{color}]{e['estado']}[/]", e["ultimo_evento"] or "—"
        )
    consola.print(t)

    mk = datos["meraki"]
    if "error" in mk:
        consola.print(f"[red]Meraki: {mk['error']}[/]")
        return
    t = Table(title=f"Meraki · licencia: {mk['licencia']}")
    for col in ("Equipo", "Modelo", "Estado"):
        t.add_column(col)
    for e in mk["equipos"]:
        t.add_row(
            e["nombre"] or "—",
            e["modelo"],
            "[green]online[/]" if e["estado"] == "online" else f"[red]{e['estado']}[/]",
        )
    consola.print(t)


def como_json(datos: dict[str, Any]) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=1)
