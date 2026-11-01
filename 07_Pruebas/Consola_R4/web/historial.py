"""Historial en disco de la consola web: tareas terminadas y cambios con su reversión.

Las tarjetas de la página viven en memoria y se pierden al reiniciar la consola; esto queda en
Local_NoGit/R4/consola y sobrevive. Cada cambio aplicado (Meraki o lab de QA) se anota con lo
necesario para revertirlo; al revertirlo se agrega otra línea con el mismo id (solo se agrega,
nunca se borra). También deja borradores de bitácora para revisarlos antes de pasarlos a Git.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from consola_r4 import meraki_lb, nucleo
from consola_r4.nucleo import RAIZ

CARPETA = RAIZ / "Local_NoGit" / "R4" / "consola"
CAMBIOS = CARPETA / "cambios.jsonl"
TAREAS = CARPETA / "tareas.jsonl"
BORRADORES = RAIZ / "Local_NoGit" / "R4" / "borradores"
_LAB = re.compile(r"^línea base (\w+) \(web\)$")
_REVERSION_LAB = re.compile(r"^/root/rollback-lb-[\w.-]+\.sh$")


def _ahora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _agregar(ruta: Path, fila: dict[str, Any]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def _leer(ruta: Path) -> list[dict[str, Any]]:
    if not ruta.exists():
        return []
    filas = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        try:
            filas.append(json.loads(linea))
        except ValueError:
            continue
    return filas


# ------------------------------------------------------------------ tareas


def anotar_tarea(vista: dict[str, Any]) -> None:
    """Guarda el resumen de una tarea terminada (sin el registro detallado)."""
    res = vista.get("resultado")
    claves = ("carpeta", "paquete", "borrador", "totales", "cambio")
    resumen = {k: res[k] for k in claves if isinstance(res, dict) and k in res}
    _agregar(
        TAREAS,
        {
            "fecha": _ahora(),
            "nombre": vista.get("nombre"),
            "titulo": vista.get("titulo"),
            "estado": vista.get("estado"),
            "etiqueta": vista.get("etiqueta", ""),
            "inicio": vista.get("inicio"),
            "fin": vista.get("fin"),
            "error": str(vista.get("error") or "")[:300],
            "resultado": resumen,
        },
    )


def tareas_recientes(n: int = 30) -> list[dict[str, Any]]:
    return list(reversed(_leer(TAREAS)))[:n]


# ------------------------------------------------------------------ cambios


def registrar_cambio(
    tipo: str,
    titulo: str,
    ref: str,
    detalle: str = "",
    estado: str = "aplicado",
    entorno: str = "",
) -> str:
    """Anota un cambio aplicado; `ref` es la carpeta de respaldo (Meraki) o el script (lab).

    `entorno` (QA o PRD) queda en su propio campo: `detalle` se reemplaza al revertir.
    """
    cid = f"{tipo}-{datetime.now():%Y%m%d%H%M%S}-{len(_leer(CAMBIOS)) + 1}"
    _agregar(
        CAMBIOS,
        {
            "id": cid,
            "fecha": _ahora(),
            "tipo": tipo,
            "titulo": titulo,
            "ref": ref,
            "estado": estado,
            "detalle": detalle,
            **({"entorno": entorno} if entorno else {}),
        },
    )
    return cid


def marcar(cid: str, estado: str, detalle: str = "") -> None:
    actual = buscar(cid)
    if actual is None:
        raise KeyError(cid)
    fila = {k: v for k, v in actual.items() if k != "revertible"}
    _agregar(CAMBIOS, {**fila, "estado": estado, "detalle": detalle, "actualizado": _ahora()})


def _fecha_local(fecha: str) -> str:
    """Todas las fechas en hora de Chile (las del registro vienen en UTC)."""
    if not fecha.endswith(" UTC"):
        return fecha
    utc = datetime.strptime(fecha[:-4], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return utc.astimezone().strftime("%Y-%m-%d %H:%M:%S")


def _grupo(c: dict[str, Any]) -> str:
    """Cambios que se apilan sobre lo mismo: una etapa de Meraki o un grupo del lab."""
    if c["tipo"] == "meraki":
        return "meraki-" + c["ref"].rsplit("_lb_", 1)[-1]
    m = re.match(r"/root/rollback-lb-([a-z0-9_]+)-\d", c["ref"])
    return "lab-" + (m.group(1) if m else c["ref"])


def cambios() -> list[dict[str, Any]]:
    """Estado vigente de cada cambio (la última línea de su id), el más reciente primero.

    `revertible` solo en el último cambio aplicado de cada grupo: cada reversión vuelve a la
    foto tomada antes de ese cambio, así que se revierte como una pila (del más nuevo al más
    antiguo). Revertir uno antiguo borraría también lo que se hizo después.
    """
    if not CAMBIOS.exists():
        sembrar()
    vigentes: dict[str, dict[str, Any]] = {}
    for fila in _leer(CAMBIOS):
        vigentes[fila["id"]] = {**fila, "fecha": _fecha_local(str(fila.get("fecha", "")))}
    lista = sorted(vigentes.values(), key=lambda f: f["fecha"], reverse=True)
    tope: set[str] = set()
    for c in lista:
        grupo = _grupo(c)
        c["revertible"] = c["estado"] == "aplicado" and grupo not in tope
        if c["estado"] == "aplicado":
            tope.add(grupo)
    return lista


def buscar(cid: str) -> dict[str, Any] | None:
    return next((c for c in cambios() if c["id"] == cid), None)


def buscar_por_ref(tipo: str, ref: str) -> dict[str, Any] | None:
    return next((c for c in cambios() if c["tipo"] == tipo and c["ref"] == ref), None)


def sembrar() -> None:
    """Primera vez: recupera los cambios previos desde los respaldos Meraki y el registro."""
    registro = _leer(nucleo.REGISTRO)
    filas: list[dict[str, Any]] = []
    base = meraki_lb.RESPALDOS
    for rev in sorted(base.glob("*_lb_*/reversion.json")) if base.exists() else []:
        carpeta = rev.parent.name
        revertida = any(f"revertida ({carpeta}" in a.get("accion", "") for a in registro)
        fecha = datetime.strptime(carpeta[:17], "%Y-%m-%d_%H%M%S").strftime("%Y-%m-%d %H:%M:%S")
        filas.append(
            {
                "id": f"meraki-{carpeta}",
                "fecha": fecha,
                "tipo": "meraki",
                "titulo": f"Línea base Meraki, etapa {carpeta.rsplit('_lb_', 1)[-1]}",
                "ref": carpeta,
                "estado": "revertido" if revertida else "aplicado",
                "detalle": "recuperado de los respaldos",
            }
        )
    for a in registro:
        m = _LAB.match(a.get("accion", ""))
        ref = str(a.get("resultado", ""))
        if m and _REVERSION_LAB.match(ref):
            filas.append(
                {
                    "id": f"lab-{ref.rsplit('/', 1)[-1]}",
                    "fecha": str(a.get("fecha_utc", "")).replace("T", " ").rstrip("Z") + " UTC",
                    "tipo": "lab",
                    "titulo": f"Línea base del lab: {m.group(1)}",
                    "ref": ref,
                    "estado": "aplicado",
                    "detalle": "recuperado del registro",
                }
            )
    CAMBIOS.parent.mkdir(parents=True, exist_ok=True)
    CAMBIOS.write_text(
        "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas), encoding="utf-8"
    )


def reversion_lab_valida(ref: str) -> bool:
    return bool(_REVERSION_LAB.match(ref))


# ------------------------------------------------------------------ bitácora


def borrador_bitacora(titulo: str, que: str, por_que: str, archivos: str) -> Path:
    """Borrador de entrada de BITACORA.md (plantilla del equipo) para revisar antes de subirlo."""
    BORRADORES.mkdir(parents=True, exist_ok=True)
    ahora = datetime.now()
    ruta = BORRADORES / f"bitacora_{ahora:%Y-%m-%d_%H%M%S}.md"
    ruta.write_text(
        "<!-- Borrador de la consola R4: se revisa con Claude Code antes de pasarlo a "
        "09_Planificacion/BITACORA.md -->\n\n"
        f"### {ahora:%Y-%m-%d} — {titulo}\n"
        "- **Fase:** Fase 2 — Diseño e Implementación (línea base de seguridad en QA)\n"
        f"- **Qué:** {que}\n"
        f"- **Por qué:** {por_que}\n"
        f"- **Archivos:** {archivos}; bitácora.\n",
        encoding="utf-8",
    )
    return ruta
