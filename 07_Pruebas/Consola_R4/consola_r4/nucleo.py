"""Núcleo de la Consola R4: contexto QA/PRD, guardas, niveles de riesgo, registro y explicaciones.

Todo lo que es personal (perfil AWS, rama, IDs) vive en Local_NoGit/R4/consola/config.json.
Ningún secreto se guarda ni se muestra: la API key de Meraki se lee de la variable de usuario.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

RAIZ = Path(__file__).resolve().parents[3]
CONFIG = RAIZ / "Local_NoGit" / "R4" / "consola" / "config.json"
REGISTRO = RAIZ / "Local_NoGit" / "R4" / "consola" / "registro_acciones.jsonl"

consola = Console()


class Riesgo(Enum):
    """Nivel de riesgo de una acción: define qué confirmación se pide antes de ejecutarla."""

    LECTURA = "🟢 lectura"
    LOCAL = "🟡 cambio local o en tu rama"
    COMPARTIDO = "🔴 cambio compartido o en un equipo real"


class GuardaError(RuntimeError):
    """Una guarda de seguridad impidió continuar (perfil, rama, entorno)."""


class SesionAwsVencida(GuardaError):
    """Sesión AWS vencida o sin acceso: se recupera con `aws login`, sin cerrar la consola."""


def cargar_config(ruta: Path = CONFIG) -> dict[str, Any]:
    """Lee la configuración personal; falla con un mensaje claro si no existe."""
    if not ruta.exists():
        raise GuardaError(f"Falta la configuración personal: {ruta}")
    return json.loads(ruta.read_text(encoding="utf-8"))


@dataclass
class Contexto:
    """Entorno activo (QA o PRD) y configuración personal de la sesión."""

    entorno: str
    config: dict[str, Any] = field(default_factory=dict)
    arn: str | None = None  # None = sin sesión AWS (Giovanni eligió seguir sin AWS)

    @property
    def ec2(self) -> dict[str, str]:
        return self.config["ec2"][self.entorno]

    @property
    def es_prd(self) -> bool:
        return self.entorno == "PRD"


def elegir_entorno(predeterminado: str = "PRD") -> str:
    """Pregunta QA o PRD al iniciar. PRD exige escribir la palabra completa."""
    eleccion = Prompt.ask("Entorno de trabajo", choices=["QA", "PRD"], default=predeterminado)
    if eleccion == "PRD":
        consola.print("[bold red]PRD es el Laboratorio Productivo: lo usa todo el equipo.[/]")
        if Prompt.ask("Escribe PRD para confirmar") != "PRD":
            consola.print("Se queda en QA.")
            return "QA"
    return eleccion


# La CLI de AWS (Python) falla al imprimir caracteres como "→" si la consola de Windows no es UTF-8.
ENTORNO_UTF8 = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}


def ejecutar(
    cmd: list[str], timeout: int = 60, env: dict[str, str] | None = None
) -> tuple[int, str]:
    """Ejecuta un comando y devuelve (código, salida). Nunca usa shell."""
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            env={**os.environ, **ENTORNO_UTF8, **(env or {})},
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def ejecutar_vivo(cmd: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    """Como `ejecutar`, pero muestra cada línea mientras el comando corre (procesos largos)."""
    lineas = []
    try:
        with subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, **ENTORNO_UTF8, **(env or {})},
        ) as p:
            assert p.stdout is not None
            for linea in p.stdout:
                consola.print(f"  [dim]{linea.rstrip()}[/]", highlight=False)
                lineas.append(linea)
    except FileNotFoundError as exc:
        return 1, str(exc)
    return p.returncode, "".join(lineas)


def verificar_identidad_aws(cfg: dict[str, Any], salida: str | None = None) -> str:
    """Guarda: la identidad AWS debe ser el usuario IAM personal (nunca el perfil cursor).

    Args:
        cfg: Configuración personal.
        salida: Salida de `aws sts get-caller-identity` (tests); si es None, se consulta.

    Returns:
        ARN verificado.
    """
    if cfg["perfil_aws"] == "cursor":
        raise GuardaError("El perfil 'cursor' no se usa en la consola R4.")
    if salida is None:
        code, salida = ejecutar(
            [
                "aws",
                "sts",
                "get-caller-identity",
                "--profile",
                cfg["perfil_aws"],
                "--query",
                "Arn",
                "--output",
                "text",
            ],
            timeout=30,
        )
        if code != 0:
            raise SesionAwsVencida(
                f"Sesión AWS vencida o sin acceso. Ejecuta: aws login --profile {cfg['perfil_aws']}"
            )
    arn = salida.strip()
    if not arn.endswith(f":user/{cfg['usuario_iam']}"):
        raise GuardaError(f"Identidad AWS inesperada: {arn}")
    return arn


def aws_login(cfg: dict[str, Any]) -> int:
    """Ejecuta `aws login` en la misma terminal: abre el navegador y Giovanni completa el MFA."""
    try:
        return subprocess.run(
            ["aws", "login", "--profile", cfg["perfil_aws"]], check=False, timeout=600
        ).returncode
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        consola.print(f"[red]No se pudo ejecutar aws login: {exc}[/]")
        return 1


def asegurar_sesion_aws(
    cfg: dict[str, Any],
    preguntar: Callable[..., str] = Prompt.ask,
    login: Callable[[dict[str, Any]], int] = aws_login,
    verificar: Callable[[dict[str, Any]], str] = verificar_identidad_aws,
) -> str | None:
    """Verifica la sesión AWS y, si venció, ofrece `aws login` hasta recuperarla.

    Las guardas reales (perfil cursor, identidad ajena) se propagan: esas sí cierran la consola.

    Returns:
        ARN verificado, o None si Giovanni elige seguir sin AWS.
    """
    while True:
        try:
            return verificar(cfg)
        except SesionAwsVencida:
            consola.print(
                Panel(
                    f"La sesión del perfil [bold]{cfg['perfil_aws']}[/] venció (dura unas horas).\n"
                    "[bold]s[/]: ejecuto [cyan]aws login[/] aquí; se abre el navegador, completas "
                    "el inicio de sesión y el MFA, y vuelvo a verificar.\n"
                    "[bold]o[/]: sigo sin AWS (lo de EC2 queda sin datos hasta reconectar).",
                    title="Sesión AWS vencida",
                    border_style="yellow",
                )
            )
            if preguntar("¿Qué hago?", choices=["s", "o"], default="s") == "o":
                return None
            if login(cfg) != 0:
                consola.print("[yellow]aws login no terminó bien; vuelvo a verificar.[/]")


def verificar_rama(cfg: dict[str, Any], rama_actual: str | None = None) -> str:
    """Guarda: nunca trabajar en main; la rama esperada es la personal."""
    if rama_actual is None:
        _, rama_actual = ejecutar(["git", "-C", str(RAIZ), "branch", "--show-current"])
    rama = rama_actual.strip()
    if rama == "main":
        raise GuardaError("Estás en main: cambia a tu rama antes de trabajar.")
    if rama != cfg["rama"]:
        consola.print(f"[yellow]Aviso: rama actual '{rama}', se esperaba '{cfg['rama']}'.[/]")
    return rama


def explicar(titulo: str, que: str, por_que: str, comando: str) -> None:
    """Modo aprendizaje: qué hace, por qué y el comando real equivalente."""
    consola.print(
        Panel(
            f"[bold]Qué hace:[/] {que}\n[bold]Por qué:[/] {por_que}\n"
            f"[bold]Comando equivalente:[/] [cyan]{comando}[/]",
            title=titulo,
            border_style="blue",
        )
    )


def confirmar(riesgo: Riesgo, accion: str, ctx: Contexto, reversion: str = "") -> bool:
    """Pide la confirmación que corresponde al nivel de riesgo (y al entorno)."""
    if riesgo is Riesgo.LECTURA:
        return True
    consola.print(f"[bold]{riesgo.value}[/] · {accion} · entorno [bold]{ctx.entorno}[/]")
    if reversion:
        consola.print(f"Reversión: {reversion}")
    if riesgo is Riesgo.LOCAL:
        return Prompt.ask("¿Continuar?", choices=["s", "n"], default="n") == "s"
    palabra = "PRD" if ctx.es_prd else "CONFIRMO"
    return Prompt.ask(f"Acción en equipo real o compartido. Escribe {palabra}") == palabra


def registrar(accion: str, ctx: Contexto | None, resultado: str, registro: Path = REGISTRO) -> None:
    """Agrega la acción al registro (JSONL) para la nota de sesión y la bitácora."""
    registro.parent.mkdir(parents=True, exist_ok=True)
    fila = {
        "fecha_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entorno": ctx.entorno if ctx else None,
        "accion": accion,
        "resultado": resultado,
    }
    with registro.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def meraki_key() -> str | None:
    """API key de Meraki desde el entorno o la variable de usuario de Windows (nunca se muestra)."""
    key = os.environ.get("MERAKI_API_KEY")
    if key:
        return key
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return str(winreg.QueryValueEx(k, "MERAKI_API_KEY")[0])
    except (ImportError, OSError):
        return None
