"""Tipos comunes de las alertas: el aviso que se envía y el contrato de un canal."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Aviso:
    """Un mensaje para el equipo de redes: un equipo y lo nuevo de un barrido.

    Attributes:
        ambiente: ``PRD`` o ``QA``.
        host_id: Equipo (``r1``) o enlace afectado.
        severidad: La más alta de las líneas (``high``, ``medium`` o ``low``).
        lineas: Líneas ya formateadas (``➖ neighbor … in``), sin datos sensibles.
        usuarios: Quién hizo el cambio; vacío si aún no se identifica.
        hora_chile: Hora del primer evento, en hora de Chile (``13/11 17:30``).
        event_ids: IDs del historial del NOC (``DR-1113-047``).
        enlace_noc: URL pública del NOC (sin IP pública).
        titulo: Texto del encabezado; vacío = «desviación <SEVERIDAD> en <equipo>».
    """

    ambiente: str
    host_id: str
    severidad: str
    lineas: list[str]
    usuarios: list[str] = field(default_factory=list)
    hora_chile: str = ""
    event_ids: list[str] = field(default_factory=list)
    enlace_noc: str = ""
    titulo: str = ""


class Canal(Protocol):
    """Un destino de los avisos (Telegram, Teams…). Lanza una excepción si el envío falla."""

    nombre: str

    def enviar(self, aviso: Aviso) -> None: ...
