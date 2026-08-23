"""Configuración centralizada de logging con Rich.

Nota pedagógica: `logging.getLogger(__name__)` crea un logger por módulo.
Así se ve de dónde sale cada mensaje. `RichHandler` formatea en consola
sin usar `print`.
"""

from __future__ import annotations

import logging

from rich.logging import RichHandler


def setup_logging(level: int = logging.INFO) -> None:
    """Configura el logging raíz del proceso.

    Args:
        level: Nivel mínimo (DEBUG, INFO, WARNING, ERROR).
    """
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True, show_path=False)],
        force=True,
    )
