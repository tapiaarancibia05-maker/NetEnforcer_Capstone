"""Riesgos aceptados: fallas que no se pueden corregir en el laboratorio y quedan documentadas.

Una falla aceptada no desaparece del informe: pasa a "riesgo_aceptado", conserva su severidad y
muestra la justificación, la compensación, quién la aprobó y hasta cuándo vale. Al vencer la fecha
de revisión vuelve a ser falla, para que nadie la olvide.

Solo vale la aceptación firmada por el auditor (R4): si la firma otra persona (por ejemplo, el
responsable del propio hallazgo), la falla se mantiene con la nota "aceptación sin firma del
auditor", para que nadie acepte su propio riesgo sin que se note.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from .modelo import Hallazgo

RIESGOS = Path(__file__).resolve().parents[1] / "riesgos_aceptados.yaml"
FIRMA_AUDITOR = "(R4)"  # rol que firma las aceptaciones (acuerdo del equipo, 28-10-2026)
CAMPOS = ("id", "justificacion", "compensacion", "aprobado_por", "fecha", "revisar_antes")


def cargar(ruta: Path = RIESGOS) -> list[dict[str, Any]]:
    """Lee la lista de riesgos aceptados y verifica que cada uno tenga todos sus campos."""
    if not ruta.is_file():
        return []
    riesgos = (yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}).get("riesgos") or []
    for r in riesgos:
        faltan = [c for c in CAMPOS if not r.get(c)]
        if faltan:
            raise ValueError(f"Riesgo aceptado {r.get('id', '?')} sin: {', '.join(faltan)}")
    return riesgos


def _calza(riesgo: dict[str, Any], h: Hallazgo) -> bool:
    # "MRK-23" cubre también "MRK-23-<equipo>"; "equipo" (opcional) lo limita a uno.
    # "evidencia_igual" y "evidencia_contiene" (opcionales) lo limitan a esa evidencia: así una
    # aceptación no tapa un hallazgo nuevo con el mismo id (otro usuario, otro puerto).
    # "id" puede ser una lista: una misma justificación para varios hallazgos con nombre propio.
    ids = riesgo["id"] if isinstance(riesgo["id"], list) else [riesgo["id"]]
    mismo_id = any(h.id == str(rid) or h.id.startswith(f"{rid}-") for rid in ids)
    igual = riesgo.get("evidencia_igual")
    contiene = riesgo.get("evidencia_contiene") or []
    return (
        mismo_id
        and (not riesgo.get("equipo") or riesgo["equipo"] == h.equipo)
        and (igual is None or h.evidencia == igual)
        and (not contiene or any(c in h.evidencia for c in contiene))
    )


def aplicar(
    hallazgos: list[Hallazgo], riesgos: list[dict[str, Any]], hoy: date | None = None
) -> list[Hallazgo]:
    """Marca como riesgo aceptado las fallas cubiertas por una aceptación vigente."""
    hoy = hoy or date.today()
    salida = []
    for h in hallazgos:
        riesgo = next((r for r in riesgos if h.estado == "falla" and _calza(r, h)), None)
        if riesgo is None:
            salida.append(h)
            continue
        revisar = date.fromisoformat(str(riesgo["revisar_antes"]))
        texto = (
            f"{riesgo['justificacion']} Compensación: {riesgo['compensacion']} "
            f"Aprobado por {riesgo['aprobado_por']} el {riesgo['fecha']}; "
            f"revisar antes del {revisar.isoformat()}."
        )
        if FIRMA_AUDITOR not in str(riesgo["aprobado_por"]):
            salida.append(replace(h, aceptacion=f"Aceptación sin firma del auditor (R4): {texto}"))
        elif revisar < hoy:
            salida.append(replace(h, aceptacion=f"Aceptación VENCIDA: {texto}"))
        else:
            salida.append(replace(h, estado="riesgo_aceptado", aceptacion=texto))
    return salida
