"""Ventanas de mantenimiento declaradas en la SoT (``04_Source_of_Truth/mantenimientos.yaml``).

Una ventana dice, **antes** del cambio, qué equipos se pueden modificar, entre qué horas y con qué
ticket. Un drift que nace dentro de una ventana vigente se guarda marcado con el ticket y no genera
aviso. La ventana **no aprueba** el cambio: al terminar, el operador igual decide con Actualizar SoT
o Rollback, y si el equipo sigue distinto se envía un recordatorio.

Formato::

    - ticket: CHG-1234
      equipos: [r1, r2]          # «meraki» cubre todos los equipos del sitio Meraki
      desde: 2026-11-21T02:00:00-03:00
      hasta: 2026-11-21T04:00:00-03:00
      responsable: constanza
      motivo: Actualizar el filtro de prefijos hacia ISP1
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

import yaml

logger = logging.getLogger(__name__)

#: Una ventana más larga anularía el control: se rechaza.
DURACION_MAXIMA = timedelta(hours=8)
ARCHIVO = "mantenimientos.yaml"


class VentanaInvalida(ValueError):
    """Una entrada del archivo no cumple las reglas (ticket, fechas, duración o equipos)."""


@dataclass(frozen=True)
class Ventana:
    """Un mantenimiento programado y autorizado."""

    ticket: str
    equipos: tuple[str, ...]
    desde: datetime
    hasta: datetime
    responsable: str = ""
    motivo: str = ""

    def cubre(self, host_id: str) -> bool:
        """True si el equipo está en el ticket (``meraki`` cubre ``meraki-<serial>``)."""
        if host_id in self.equipos:
            return True
        return host_id.startswith("meraki-") and "meraki" in self.equipos

    def vigente(self, cuando: datetime) -> bool:
        return self.desde <= cuando < self.hasta


def _fecha(valor: Any, campo: str, ticket: str) -> datetime:
    if isinstance(valor, datetime):
        fecha = valor
    else:
        try:
            fecha = datetime.fromisoformat(str(valor).strip())
        except ValueError as exc:
            raise VentanaInvalida(f"{ticket}: «{campo}» no es una fecha ISO") from exc
    if fecha.tzinfo is None:
        raise VentanaInvalida(f"{ticket}: «{campo}» debe llevar zona horaria (p. ej. -03:00)")
    return fecha


def parse_ventana(raw: Any, equipos_validos: Iterable[str] | None = None) -> Ventana:
    """Valida una entrada del archivo y la convierte en ``Ventana``.

    Raises:
        VentanaInvalida: si falta el ticket, las fechas no tienen zona horaria, ``hasta`` no es
            posterior a ``desde``, dura más de 8 h o nombra un equipo fuera del inventario.
    """
    if not isinstance(raw, dict):
        raise VentanaInvalida("cada ventana debe ser un mapa con ticket, equipos, desde y hasta")
    ticket = str(raw.get("ticket") or "").strip()
    if not ticket:
        raise VentanaInvalida("ventana sin ticket")
    equipos = raw.get("equipos") or []
    if isinstance(equipos, str):
        equipos = [equipos]
    equipos = tuple(str(e).strip() for e in equipos if str(e).strip())
    if not equipos:
        raise VentanaInvalida(f"{ticket}: sin equipos")
    if equipos_validos is not None:
        validos = set(equipos_validos)
        fuera = [e for e in equipos if e not in validos]
        if fuera:
            raise VentanaInvalida(f"{ticket}: equipos fuera del inventario: {', '.join(fuera)}")
    desde = _fecha(raw.get("desde"), "desde", ticket)
    hasta = _fecha(raw.get("hasta"), "hasta", ticket)
    if hasta <= desde:
        raise VentanaInvalida(f"{ticket}: «hasta» debe ser posterior a «desde»")
    if hasta - desde > DURACION_MAXIMA:
        raise VentanaInvalida(f"{ticket}: dura más de 8 h")
    return Ventana(
        ticket=ticket,
        equipos=equipos,
        desde=desde,
        hasta=hasta,
        responsable=str(raw.get("responsable") or ""),
        motivo=str(raw.get("motivo") or ""),
    )


def cargar_ventanas(path: Path, equipos_validos: Iterable[str] | None = None) -> list[Ventana]:
    """Lee el archivo; sin archivo no hay ventanas. Una entrada inválida se omite con aviso."""
    if not path.is_file():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    except (OSError, yaml.YAMLError):
        logger.warning("Mantenimientos: no se pudo leer %s", path, exc_info=True)
        return []
    if not isinstance(data, list):
        logger.warning("Mantenimientos: %s debe ser una lista de ventanas", path)
        return []
    validos = list(equipos_validos) if equipos_validos is not None else None
    ventanas = []
    for raw in data:
        try:
            ventanas.append(parse_ventana(raw, validos))
        except VentanaInvalida as exc:
            logger.warning("Mantenimientos: ventana omitida: %s", exc)
    return ventanas


def ventana_vigente(host_id: str, cuando: datetime, ventanas: Iterable[Ventana]) -> Ventana | None:
    """La ventana que cubre a ese equipo en ese momento, o None."""
    return next((v for v in ventanas if v.cubre(host_id) and v.vigente(cuando)), None)
