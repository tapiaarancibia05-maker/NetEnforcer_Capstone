"""Interfaz base del extractor de configuración."""

from __future__ import annotations

from abc import ABC, abstractmethod

from nornir.core.task import Task


class ConfigExtractor(ABC):
    """Contrato para extraer `running-config` de un dispositivo.

    Cada vendor implementa `extract` con el comando o API adecuados.
    """

    @abstractmethod
    def extract(self, nornir_task: Task) -> str:
        """Obtiene la configuración en ejecución como texto.

        Args:
            nornir_task: Tarea Nornir del host actual.

        Returns:
            Running-config completo.

        Raises:
            NotImplementedError: Si la subclase no implementa el método.
        """
