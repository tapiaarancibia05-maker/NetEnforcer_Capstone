"""Seguridad de la consola web: acceso solo local, llave de sesión y doble confirmación.

1. El servidor escucha solo en 127.0.0.1 (nadie más en la red llega a la página).
2. Cada arranque genera una llave aleatoria; el navegador la recibe una vez en la URL y la guarda
   en una cookie HttpOnly y SameSite=Strict. Sin ella, la API responde 401: otra página abierta en
   el navegador no puede ordenar acciones a la consola (CSRF = falsificación de solicitudes).
3. Se rechazan los encabezados Host y Origin que no sean 127.0.0.1 o localhost (DNS rebinding).
4. Toda acción que cambia algo pasa por un plan: el servidor lo arma (solo lectura), lo guarda con
   un código de un solo uso y lo ejecuta solo si la persona escribe la palabra que corresponde
   (CONFIRMO en QA o en Meraki, PRD en producción). La confirmación vence a los 10 minutos.
"""

from __future__ import annotations

import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from consola_r4.nucleo import Riesgo

COOKIE = "r4_llave"
VIGENCIA_PLAN_S = 600
# IPv4 que no es privada (RFC 1918) ni de loopback. No se toman las versiones de firmware de Meraki
# ("MX 26.1.7.1"), que tienen la misma forma.
_IP_PUBLICA = re.compile(
    r"(?<!MX )(?<!MS )(?<!MR )(?<![\w.-])"
    r"(?!10\.|127\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)(\d{1,3}(?:\.\d{1,3}){3})(?![\w.])"
)


def nueva_llave() -> str:
    return secrets.token_urlsafe(32)


def host_permitido(host: str | None, puerto: int) -> bool:
    return (host or "") in {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}


def origen_permitido(origen: str | None, puerto: int) -> bool:
    """Sin Origin (navegación normal) se acepta; si viene, debe ser la propia consola."""
    return origen is None or origen in {f"http://127.0.0.1:{puerto}", f"http://localhost:{puerto}"}


def llave_valida(recibida: str | None, esperada: str) -> bool:
    return bool(recibida) and secrets.compare_digest(str(recibida), esperada)


def tapar_ip_publicas(texto: str) -> str:
    """Para exportar resúmenes: oculta las IP públicas (las privadas del lab se mantienen)."""
    return _IP_PUBLICA.sub(lambda m: ".".join(m.group(1).split(".")[:2]) + ".x.x", texto)


def palabra_requerida(riesgo: Riesgo, entorno: str) -> str:
    """LOCAL: SI · COMPARTIDO: CONFIRMO, o PRD si la acción toca producción."""
    if riesgo is Riesgo.LECTURA:
        return ""
    if riesgo is Riesgo.LOCAL:
        return "SI"
    return "PRD" if entorno == "PRD" else "CONFIRMO"


@dataclass
class Plan:
    """Lo que se va a hacer, armado en modo lectura, a la espera de la confirmación."""

    accion: str
    titulo: str
    riesgo: Riesgo
    entorno: str
    resumen: list[str]
    reversion: str
    ejecutar: Callable[..., Any]
    datos: dict[str, Any] = field(default_factory=dict)
    palabra_fija: str = ""  # p. ej. "PRD" para una lectura en producción
    codigo: str = field(default_factory=lambda: secrets.token_urlsafe(16))
    creado: float = field(default_factory=time.time)

    @property
    def palabra(self) -> str:
        return self.palabra_fija or palabra_requerida(self.riesgo, self.entorno)

    def vista(self) -> dict[str, Any]:
        return {
            "codigo": self.codigo,
            "accion": self.accion,
            "titulo": self.titulo,
            "riesgo": self.riesgo.value,
            "entorno": self.entorno,
            "resumen": self.resumen,
            "reversion": self.reversion,
            "palabra": self.palabra,
            "datos": self.datos,
        }


class Confirmaciones:
    """Planes pendientes de confirmación: cada código sirve una sola vez."""

    def __init__(self, reloj: Callable[[], float] = time.time) -> None:
        self._planes: dict[str, Plan] = {}
        self._reloj = reloj

    def registrar(self, plan: Plan) -> Plan:
        self._limpiar()
        self._planes[plan.codigo] = plan
        return plan

    def consumir(self, codigo: str, palabra: str) -> Plan:
        """Devuelve el plan si la palabra es la correcta; si no, lo descarta igual."""
        self._limpiar()
        plan = self._planes.pop(codigo, None)
        if plan is None:
            raise PermissionError("El plan no existe o venció: vuelve a prepararlo.")
        if (palabra or "").strip() != plan.palabra:
            raise PermissionError(
                f"Confirmación incorrecta: había que escribir {plan.palabra}. "
                "No se ejecutó nada; vuelve a preparar el plan."
            )
        return plan

    def _limpiar(self) -> None:
        ahora = self._reloj()
        for c in [c for c, p in self._planes.items() if ahora - p.creado > VIGENCIA_PLAN_S]:
            del self._planes[c]
