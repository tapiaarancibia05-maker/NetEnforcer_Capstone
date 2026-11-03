"""EC2-14: lo que corre o está instalado en PRD y no está declarado en inventario_prd.yaml.

PRD debe correr solo lo que el proyecto usa. Lo que quedó de pruebas o de otra etapa (un servicio,
un contenedor, una tarea programada, un paquete) se informa para retirarlo de PRD o justificarlo.
QA no se compara: es el ambiente de pruebas.
"""

from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import yaml

from .modelo import L21663, NCG278, Hallazgo

INVENTARIO = Path(__file__).resolve().parents[1] / "inventario_prd.yaml"
RECOMENDACION = (
    "Retirar de PRD (dejar solo en QA si se usa) o justificarlo para declararlo en "
    "inventario_prd.yaml con acuerdo de R1 y R4."
)
REF = dict(cis="2.3, 4.8", nist="ID.AM-01, PR.PS-01", iso="5.9, 8.19", legal=[NCG278, L21663])


def cargar(ruta: Path = INVENTARIO) -> dict[str, Any]:
    if not ruta.is_file():
        return {}
    return yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}


def _declarado(nombre: str, patrones: list[str]) -> bool:
    return any(fnmatch(nombre, p) for p in patrones)


def _grupo(declarado: dict[str, Any], clave: str) -> list[str]:
    valor = declarado.get(clave) or []
    if isinstance(valor, dict):  # servicios y timers: proyecto + base
        return [p for lista in valor.values() for p in (lista or [])]
    return list(valor)


def _falla(id_: str, equipo: str, titulo: str, sev: str, evidencia: str) -> Hallazgo:
    return Hallazgo(id_, "ec2", equipo, titulo, "falla", sev, evidencia, RECOMENDACION, **REF)


def evaluar(datos: dict, declarado: dict[str, Any] | None = None) -> list[Hallazgo]:
    """Compara el inventario de la EC2 de PRD con lo declarado."""
    entorno = datos.get("entorno", "QA")
    ec2 = datos.get("ec2")
    if entorno != "PRD" or not isinstance(ec2, dict) or "no_verificable" in ec2:
        return []
    h = ec2.get("host") or {}
    nombre = ec2.get("meta", {}).get("instancia", {}).get("nombre", h.get("hostname", ""))
    equipo = f"EC2 {entorno} ({nombre})"
    inv = h.get("inventario")
    declarado = cargar() if declarado is None else declarado
    if not inv:
        return [
            Hallazgo(
                "EC2-14",
                "ec2",
                equipo,
                "Componentes no declarados en PRD",
                "no_verificable",
                "Info",
                "No verificable: datos de un recolector anterior a la versión 4 (sin inventario).",
            )
        ]
    if not declarado:
        return [
            Hallazgo(
                "EC2-14",
                "ec2",
                equipo,
                "Componentes no declarados en PRD",
                "no_verificable",
                "Info",
                "No verificable: falta inventario_prd.yaml.",
            )
        ]

    out: list[Hallazgo] = []
    contenedores = _grupo(declarado, "contenedores")
    for c in (ec2.get("contenedores") or {}).get("lista", []):
        if _declarado(c["nombre"], contenedores):
            continue
        estado = c.get("estado", "running")
        corre = estado == "running"
        out.append(
            _falla(
                f"EC2-14-contenedor-{c['nombre']}",
                equipo,
                "Contenedor no declarado en PRD",
                "Media" if corre else "Baja",
                f"{c['nombre']} ({c.get('imagen', '?')}) en estado '{estado}'"
                + ("" if corre else ": detenido, pero conserva imagen y datos."),
            )
        )

    servicios = _grupo(declarado, "servicios")
    activos = set(inv.get("servicios_activos") or [])
    for s in sorted(activos | set(inv.get("servicios_habilitados") or [])):
        if _declarado(s, servicios):
            continue
        corre = s in activos
        out.append(
            _falla(
                f"EC2-14-servicio-{s.removesuffix('.service')}",
                equipo,
                "Servicio no declarado en PRD",
                "Media" if corre else "Baja",
                f"{s} " + ("está corriendo." if corre else "arranca con el sistema (habilitado)."),
            )
        )

    timers = _grupo(declarado, "timers")
    for t in inv.get("timers") or []:
        if not _declarado(t, timers):
            out.append(
                _falla(
                    f"EC2-14-timer-{t.removesuffix('.timer')}",
                    equipo,
                    "Tarea programada no declarada en PRD",
                    "Media",
                    f"Timer {t}.",
                )
            )

    cron = _grupo(declarado, "cron")
    for archivo in inv.get("cron_d") or []:
        if not _declarado(archivo, cron):
            out.append(
                _falla(
                    f"EC2-14-cron-{archivo}",
                    equipo,
                    "Tarea programada no declarada en PRD",
                    "Media",
                    f"/etc/cron.d/{archivo}.",
                )
            )
    usuarios = _grupo(declarado, "crontabs_usuarios")
    for u in inv.get("crontabs_usuarios") or []:
        if not _declarado(u, usuarios):
            out.append(
                _falla(
                    f"EC2-14-crontab-{u}",
                    equipo,
                    "Tarea programada no declarada en PRD",
                    "Media",
                    f"Crontab propio del usuario {u}.",
                )
            )

    prohibidos = _grupo(declarado, "paquetes_prohibidos")
    for p in inv.get("paquetes") or []:
        if _declarado(p, prohibidos):
            out.append(
                _falla(
                    f"EC2-14-paquete-{p}",
                    equipo,
                    "Paquete que no corresponde en PRD",
                    "Baja",
                    f"Paquete {p} instalado.",
                )
            )

    if not out:
        out.append(
            Hallazgo(
                "EC2-14",
                "ec2",
                equipo,
                "Componentes declarados en PRD",
                "cumple",
                "Info",
                "Todo lo que corre o está instalado en PRD está declarado.",
                **REF,
            )
        )
    return out
