"""Inicio de sesión: Git, mensajes del equipo, EC2, Meraki, tablero y nota de sesión.

Equivale al comando /inicio de Claude Code, pero corre en el PC sin gastar créditos.
La recolección es de solo lectura y devuelve un dict (para --json); lo único que cambia algo es
`poner_al_dia` (main local y la rama personal), que se usa solo desde el menú y pide confirmación.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from consola_r4.nucleo import RAIZ, Contexto, Riesgo, confirmar, consola, ejecutar, meraki_key

SYNC = RAIZ / "Local_NoGit" / "R4" / "sync"
MENSAJES_EQUIPO = "09_Planificacion/Mensajes_Equipo"

_MENSAJE_RE = re.compile(r"^## (Mensaje \d+[^\n]*)$", re.M)
_CAMPO_RE = re.compile(
    r"^\|\s*\*\*(?P<campo>Fecha|De|Estado|Asunto)\*\*\s*\|\s*(?P<valor>.+?)\s*\|", re.M
)
_IA_RE = re.compile(
    r"^co-authored-by:.*(cursor|claude|anthropic|copilot|openai|chatgpt|gemini|kiro|codeium|"
    r"windsurf)",
    re.I | re.M,
)


def _git(*args: str, timeout: int = 60) -> tuple[int, str]:
    return ejecutar(["git", "-C", str(RAIZ), "--no-optional-locks", *args], timeout=timeout)


def parsear_log(texto: str) -> list[dict[str, Any]]:
    """Lee la salida de `git log --format=%h%x1f%an%x1f%s%x1f%p%x1f%b%x1e`."""
    commits = []
    for registro in texto.split("\x1e"):
        partes = registro.strip("\n").split("\x1f")
        if len(partes) < 5:
            continue
        h, autor, titulo, padres, cuerpo = partes[:5]
        commits.append(
            {
                "hash": h,
                "autor": autor,
                "titulo": titulo,
                "padres": padres.split(),
                "cuerpo": cuerpo,
            }
        )
    return commits


def alertas_commits(commits: list[dict[str, Any]], primer_padre: set[str]) -> list[dict[str, str]]:
    """Marca los commits que entraron a main sin PR o con atribución de IA.

    Un commit de la línea principal (primer padre) con un solo padre no es una fusión de PR:
    entró directo a main.
    """
    filas = []
    for c in commits:
        alertas = []
        if c["hash"] in primer_padre and len(c["padres"]) == 1:
            alertas.append("sin PR")
        if _IA_RE.search(c["cuerpo"]):
            alertas.append("atribución de IA")
        filas.append(
            {
                "hash": c["hash"],
                "autor": c["autor"],
                "titulo": c["titulo"],
                "alertas": ", ".join(alertas),
            }
        )
    return filas


def mensajes_en_diff(texto: str) -> list[dict[str, str]]:
    """Mensajes del equipo agregados en un diff (archivo, título, de quién y asunto)."""
    mensajes: list[dict[str, str]] = []
    archivo = ""
    for linea in texto.splitlines():
        if linea.startswith("+++ b/"):
            archivo = Path(linea[6:]).stem
        elif linea.startswith("+## Mensaje"):
            mensajes.append({"buzon": archivo, "titulo": linea[4:].strip(), "de": "", "asunto": ""})
        elif mensajes and linea.startswith("+|"):
            m = _CAMPO_RE.match(linea[1:])
            if m and m["campo"] in ("De", "Asunto"):
                mensajes[-1][m["campo"].lower()] = m["valor"].strip("` ")
    return mensajes


def git_estado(cfg: dict[str, Any], traer: bool = True) -> dict[str, Any]:
    """Commits nuevos en origin/main (con alertas), mensajes que traen y estado de la rama."""
    if traer:
        _git("fetch", "origin")
    rango_main = "main..origin/main"
    fmt = "--format=%h%x1f%an%x1f%s%x1f%p%x1f%b%x1e"
    _, todos = _git("log", fmt, rango_main)
    _, principal = _git("log", "--first-parent", "--format=%h", rango_main)
    commits = alertas_commits(parsear_log(todos), set(principal.split()))
    _, diff_msgs = _git("diff", f"{cfg['rama']}...origin/main", "--", MENSAJES_EQUIPO)
    _, cuenta = _git("rev-list", "--left-right", "--count", f"origin/main...{cfg['rama']}")
    _, cambios = _git("status", "--short")
    _, rama = _git("branch", "--show-current")
    atras, adelante = (cuenta.split() + ["?", "?"])[:2]
    return {
        "rama_actual": rama.strip(),
        "commits_nuevos_main": commits,
        "mensajes_en_commits_nuevos": mensajes_en_diff(diff_msgs),
        "rama_atras_de_main": atras,
        "rama_adelante_de_main": adelante,
        "cambios_sin_commit": [x for x in cambios.splitlines() if x.strip()],
    }


def poner_al_dia(
    cfg: dict[str, Any],
    ctx: Contexto,
    git: dict[str, Any],
    preguntar: Callable[..., str] = Prompt.ask,
) -> bool:
    """Pone al día main local y, tras revisar los mensajes, la rama personal (solo desde el menú).

    Returns:
        True si cambió algo (hay que volver a leer el estado de Git).
    """
    cambio = False
    if git["cambios_sin_commit"]:
        consola.print(
            "[yellow]Hay cambios sin commit: no se pone al día main ni tu rama. "
            "Haz commit o guárdalos (git stash) y vuelve a la opción 1.[/]"
        )
        return False
    if git["commits_nuevos_main"]:
        consola.print(
            "Poniendo al día main local con GitHub "
            "([cyan]git fetch origin main:main[/] = checkout main + pull --ff-only, sin salir "
            "de tu rama)."
        )
        code, out = _git("fetch", "origin", "main:main")
        consola.print("[green]main al día.[/]" if code == 0 else f"[red]No se pudo: {out}[/]")
        cambio = code == 0
    if git["rama_atras_de_main"] in ("0", "?"):
        return cambio
    if git["rama_actual"] != cfg["rama"]:
        consola.print(f"[yellow]Estás en '{git['rama_actual']}': no se toca tu rama.[/]")
        return cambio

    msgs = git["mensajes_en_commits_nuevos"]
    if msgs:
        t = Table(title="Mensajes del equipo que trae main (revísalos antes de traerlos)")
        for col in ("Buzón", "Mensaje", "De", "Asunto"):
            t.add_column(col)
        for m in msgs:
            t.add_row(m["buzon"], m["titulo"], m["de"], m["asunto"])
        consola.print(t)
        consola.print(
            f"Detalle: [cyan]git diff {cfg['rama']}...main -- {MENSAJES_EQUIPO}[/] "
            "(o pídele a Claude el resumen)."
        )
        if preguntar("¿Ya los revisaste?", choices=["s", "n"], default="n") != "s":
            consola.print("Tu rama queda como está. Revísalos y vuelve a la opción 1.")
            return cambio

    _, antes = _git("rev-parse", "--short", "HEAD")
    if not confirmar(
        Riesgo.LOCAL,
        f"poner al día {cfg['rama']} con main (git merge --ff-only main)",
        ctx,
        reversion=f"git reset --hard {antes.strip()}",
    ):
        return cambio
    code, out = _git("merge", "--ff-only", "main")
    if code == 0:
        consola.print(f"[green]{cfg['rama']} al día con main.[/]")
        return True
    consola.print(
        "[red]No se puede por avance directo: tu rama y main divergieron.[/] "
        "Hazlo con Claude (git merge main) para revisar los conflictos."
    )
    return cambio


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
    """Estado de las dos EC2 y quién las encendió o apagó por última vez (CloudTrail)."""
    filas = []
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]
    for entorno, datos in cfg["ec2"].items():
        code, estado = ejecutar(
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
        if code != 0:
            primera = next((x for x in estado.splitlines() if x.strip()), "sin detalle")
            filas.append(
                {
                    "entorno": entorno,
                    "nombre": datos["nombre"],
                    "estado": "error",
                    "ultimo_evento": primera.strip()[:90],
                }
            )
            continue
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
    """Licencia, equipos y consumo de la API de la org Meraki (GET, ≤ 4 solicitudes/s y
    reintento ante HTTP 429: la mayor parte del límite de la org queda para el pipeline)."""
    key = meraki_key()
    if not key:
        return {"error": "No existe la variable MERAKI_API_KEY"}
    base = f"https://api.meraki.com/api/v1/organizations/{cfg['meraki']['org_id']}"
    cab = {"X-Cisco-Meraki-API-Key": key}

    def get(ruta: str) -> Any:
        for intento in range(7):
            time.sleep(0.25)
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
        api = get("/apiRequests/overview?timespan=3600")
    except (requests.RequestException, RuntimeError) as exc:
        return {"error": str(exc)}
    codigos = {str(k): int(v) for k, v in (api.get("responseCodeCounts") or {}).items()}
    return {
        "api_1h": {"total": sum(codigos.values()), "429": codigos.get("429", 0)},
        "licencia": lic.get("status"),
        "expiracion": lic.get("expirationDate"),
        "equipos": [
            {
                "nombre": e.get("name"),
                "modelo": e.get("model"),
                "estado": e.get("status"),
                "ultimo_reporte": e.get("lastReportedAt"),
            }
            for e in equipos
        ],
    }


def notas_claudeai_pendientes(sesiones: Path, tablero: Path) -> list[str]:
    """Notas `claudeai_*.md` más nuevas que el tablero (Claude Code debe incorporarlas)."""
    if not sesiones.exists():
        return []
    limite = tablero.stat().st_mtime if tablero.exists() else 0
    return sorted(n.name for n in sesiones.glob("claudeai_*.md") if n.stat().st_mtime > limite)


_NOTA = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{4}\.md$")


def nota_vigente(sesiones: Path, tablero: Path, maximo: int = 5) -> dict[str, Any]:
    """Últimos puntos de la nota de sesión más reciente y si el tablero quedó atrás.

    El tablero se reescribe al cerrar la sesión; lo hecho después solo está en la nota. Se avisa
    cuando la nota empezó después de la última escritura del tablero y tiene puntos propios (las
    líneas que agrega la consola, «(consola R4 …)», no cuentan).
    """
    notas = (
        sorted(n for n in sesiones.glob("*.md") if _NOTA.match(n.name)) if sesiones.exists() else []
    )
    if not notas:
        return {}
    nota = notas[-1]
    texto = nota.read_text(encoding="utf-8")
    hecho = re.search(r"^## Qué se hizo\s*$(.*?)(?=^## |\Z)", texto, re.M | re.S)
    puntos = [
        _limpiar(p, 300)
        for p in re.findall(r"^- (.+)$", hecho.group(1) if hecho else "", re.M)
        if "(consola R4" not in p and p.strip()
    ]
    # «Pendientes y bloqueos» es lo que toca ahora: va primero en Inicio, antes del tablero.
    bloque = re.search(r"^## Pendientes y bloqueos\s*$(.*?)(?=^## |\Z)", texto, re.M | re.S)
    pendientes = [
        _limpiar(p, 300)
        for p in re.findall(r"^- (.+)$", bloque.group(1) if bloque else "", re.M)
        if p.strip()
    ]
    inicio_nota = datetime.strptime(nota.stem, "%Y-%m-%d_%H%M")
    hora_tablero = datetime.fromtimestamp(tablero.stat().st_mtime) if tablero.exists() else None
    return {
        "archivo": nota.name,
        "pendientes": pendientes,
        "puntos": puntos[-maximo:],
        "tablero_hora": hora_tablero.strftime("%d/%m %H:%M") if hora_tablero else "",
        "tablero_atrasado": bool(puntos) and (hora_tablero is None or inicio_nota > hora_tablero),
    }


def _limpiar(texto: str, largo: int = 150) -> str:
    texto = re.sub(r"\*\*|`", "", texto).strip()
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


def tablero_resumen(ruta: Path, maximo: int = 6) -> dict[str, Any]:
    """Última actualización, fase, plan vigente y pendientes abiertos del tablero."""
    if not ruta.exists():
        return {"error": f"No existe {ruta}"}
    texto = ruta.read_text(encoding="utf-8")

    def linea(prefijo: str) -> str:
        m = re.search(rf"^\*\*{prefijo}[^*]*:\*\*\s*(.+)$", texto, re.M)
        return _limpiar(m.group(1), 220) if m else ""

    seccion = re.search(r"^### 3\.0-bis.*?$(.*?)(?=^### )", texto, re.M | re.S)
    fuente = seccion.group(1) if seccion else texto
    pendientes = [_limpiar(p) for p in re.findall(r"^- \[ \] (.+)$", fuente, re.M)]
    # «0-hoy» es la foto del día que deja cada cierre: título y viñetas de primer nivel.
    hoy = re.search(r"^## 0-hoy\.?\s*(.*?)$(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return {
        "ultima_actualizacion": linea("Última actualización"),
        "fase": linea("Fase actual"),
        "plan": linea("Plan vigente"),
        "pendientes": pendientes[:maximo],
        "hoy_titulo": _limpiar(hoy.group(1), 120) if hoy else "",
        "hoy": (
            [_limpiar(v, 420) for v in re.findall(r"^- (.+)$", hoy.group(2), re.M)] if hoy else []
        ),
    }


def resumen(ctx: Contexto, traer: bool = True) -> dict[str, Any]:
    """Junta todo el inicio de sesión en un dict (base para --json y para la vista)."""
    cfg = ctx.config
    return {
        "entorno": ctx.entorno,
        "git": git_estado(cfg, traer),
        "mensajes_nuevos": mensajes_nuevos(RAIZ / cfg["buzon"]),
        "ec2": ec2_estado(cfg) if ctx.arn else [],
        "aws": ctx.arn or "sin sesión AWS",
        "meraki": meraki_estado(cfg),
        "notas_claudeai": notas_claudeai_pendientes(SYNC / "sesiones", SYNC / "TABLERO.md"),
        "tablero": tablero_resumen(SYNC / "TABLERO.md"),
    }


def mostrar_git(g: dict[str, Any]) -> None:
    t = Table(title="Git", show_header=False)
    t.add_row("Rama actual", g["rama_actual"])
    t.add_row("Commits nuevos en main", str(len(g["commits_nuevos_main"])))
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
        alerta = f" [bold red]⚠ {c['alertas']}[/]" if c["alertas"] else ""
        consola.print(f"  • {c['hash']} {c['autor']}: {c['titulo']}{alerta}")


def mostrar_resto(datos: dict[str, Any]) -> None:
    m = datos["mensajes_nuevos"]
    consola.print(f"\n[bold]Mensajes nuevos en tu buzón:[/] {len(m) or 'ninguno'}")
    for x in m:
        consola.print(
            f"  • {x['titulo']} · {x.get('Fecha', '')} · de {x.get('De', '')} · "
            f"{x.get('Asunto', '')}"
        )

    if not datos["ec2"]:
        consola.print("[yellow]EC2: sin sesión AWS (reconecta y usa la opción 2).[/]")
    else:
        t = Table(title="EC2")
        for col in ("Entorno", "Nombre", "Estado", "Último encendido/apagado"):
            t.add_column(col)
        for e in datos["ec2"]:
            color = {"running": "green", "error": "red"}.get(e["estado"], "dim")
            t.add_row(
                e["entorno"], e["nombre"], f"[{color}]{e['estado']}[/]", e["ultimo_evento"] or "—"
            )
        consola.print(t)

    mk = datos["meraki"]
    if "error" in mk:
        consola.print(f"[red]Meraki: {mk['error']}[/]")
    else:
        t = Table(title=f"Meraki · licencia: {mk['licencia']} · expiración: {mk['expiracion']}")
        for col in ("Equipo", "Modelo", "Estado", "Último reporte (UTC)"):
            t.add_column(col)
        for e in mk["equipos"]:
            t.add_row(
                e["nombre"] or "—",
                e["modelo"],
                "[green]online[/]" if e["estado"] == "online" else f"[red]{e['estado']}[/]",
                (e["ultimo_reporte"] or "—").replace("T", " ")[:19],
            )
        consola.print(t)

    if datos["notas_claudeai"]:
        consola.print(
            f"[yellow]Notas de claude.ai sin incorporar al tablero: "
            f"{', '.join(datos['notas_claudeai'])}. Pídele a Claude Code que las incorpore.[/]"
        )
    tb = datos["tablero"]
    if "error" in tb:
        consola.print(f"[red]Tablero: {tb['error']}[/]")
    else:
        cuerpo = (
            f"[bold]Última actualización:[/] {tb['ultima_actualizacion']}\n"
            f"[bold]Fase:[/] {tb['fase']}\n[bold]Plan vigente:[/] {tb['plan']}\n"
            "[bold]Pendientes abiertos:[/]\n" + "\n".join(f"  • {p}" for p in tb["pendientes"])
        )
        consola.print(Panel(cuerpo, title="Tablero: qué toca", border_style="cyan"))


def lineas_resumen(datos: dict[str, Any]) -> dict[str, str]:
    """Una línea por área (tabla final y nota de sesión)."""
    g = datos["git"]
    alertas = sum(1 for c in g["commits_nuevos_main"] if c["alertas"])
    git = (
        f"{len(g['commits_nuevos_main'])} commits nuevos en main"
        + (f" ({alertas} con alerta)" if alertas else "")
        + f"; {g['rama_actual']} {g['rama_atras_de_main']} atrás y "
        f"{g['rama_adelante_de_main']} adelante; {len(g['cambios_sin_commit'])} sin commit"
    )
    ec2 = (
        " · ".join(f"{e['entorno']} {e['estado']}" for e in datos["ec2"])
        if datos["ec2"]
        else "sin sesión AWS"
    )
    mk = datos["meraki"]
    meraki = (
        f"error: {mk['error']}"
        if "error" in mk
        else f"licencia {mk['licencia']}; "
        f"{sum(e['estado'] == 'online' for e in mk['equipos'])}/{len(mk['equipos'])} online; "
        f"API 1 h: {mk.get('api_1h', {}).get('total', '?')} solicitudes, "
        f"{mk.get('api_1h', {}).get('429', '?')} con 429"
    )
    return {
        "Git": git,
        "Mensajes": f"{len(datos['mensajes_nuevos'])} nuevos en el buzón",
        "EC2": ec2,
        "Meraki": meraki,
    }


def mostrar_final(datos: dict[str, Any]) -> None:
    t = Table(title="Resumen del inicio de sesión", show_header=False)
    for area, texto in lineas_resumen(datos).items():
        t.add_row(area, texto)
    consola.print(t)


def mostrar(datos: dict[str, Any]) -> None:
    """Vista completa del inicio de sesión, con alertas en color."""
    mostrar_git(datos["git"])
    mostrar_resto(datos)
    mostrar_final(datos)


def crear_nota(
    datos: dict[str, Any],
    sesiones: Path = SYNC / "sesiones",
    ahora: datetime | None = None,
) -> tuple[Path, bool]:
    """Agrega el resumen del inicio a la nota de hoy; si no hay, la crea con la plantilla.

    Returns:
        (ruta de la nota, True si se creó nueva).
    """
    ahora = ahora or datetime.now()
    lineas = [
        f"{ahora:%H:%M} inicio (consola R4, {datos['entorno']}) · {area}: {linea}"
        for area, linea in lineas_resumen(datos).items()
    ]
    return anotar(lineas, sesiones, ahora)


def anotar(
    lineas: list[str],
    sesiones: Path = SYNC / "sesiones",
    ahora: datetime | None = None,
    ec2_final: str | None = None,
) -> tuple[Path, bool]:
    """Agrega líneas al final de "Qué se hizo" de la nota de hoy (orden cronológico; la crea si
    no hay) y, si se indica, reemplaza la sección "Estado de las EC2 al cerrar"."""
    ahora = ahora or datetime.now()
    de_hoy = sorted(
        n for n in sesiones.glob(f"{ahora:%Y-%m-%d}_*.md") if not n.stem.endswith("_git")
    )
    nueva = not de_hoy
    ruta = de_hoy[-1] if de_hoy else sesiones / f"{ahora:%Y-%m-%d_%H%M}.md"
    if nueva:
        plantilla = sesiones / "_PLANTILLA.md"
        texto = (
            plantilla.read_text(encoding="utf-8")
            if plantilla.exists()
            else "# Sesión Claude Code — AAAA-MM-DD HH:MM\n\n## Qué se hizo\n- \n"
        )
        texto = texto.replace("AAAA-MM-DD HH:MM", f"{ahora:%Y-%m-%d %H:%M}")
    else:
        texto = ruta.read_text(encoding="utf-8")
    texto = texto.replace("\r\n", "\n")
    bloque = "".join(f"- {linea}\n" for linea in lineas)
    titulo = "## Qué se hizo\n"
    if titulo + "- \n" in texto:
        texto = texto.replace(titulo + "- \n", titulo + bloque, 1)
    elif titulo in texto:
        inicio = texto.index(titulo) + len(titulo)
        fin = texto.find("\n## ", inicio)
        fin = len(texto) if fin == -1 else fin + 1
        previo = texto[inicio:fin].rstrip("\n")
        separador = "\n" if fin < len(texto) else ""
        texto = (
            texto[:inicio] + (previo + "\n" if previo else "") + bloque + separador + texto[fin:]
        )
    else:
        texto += "\n" + titulo + bloque
    if ec2_final is not None:
        seccion = "## Estado de las EC2 al cerrar\n"
        nuevo = f"{seccion}- {ec2_final}\n"
        if seccion in texto:
            texto = re.sub(
                r"## Estado de las EC2 al cerrar\n(?:- .*\n?)*", lambda _: nuevo, texto, count=1
            )
        else:
            texto = texto.rstrip("\n") + "\n\n" + nuevo
    sesiones.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    return ruta, nueva


def como_json(datos: Any) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=1)
