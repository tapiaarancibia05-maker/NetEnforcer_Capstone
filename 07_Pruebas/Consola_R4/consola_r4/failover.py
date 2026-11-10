"""D3: prueba del cambio al MX de respaldo (warm spare) por la Dashboard API, con vuelta atrás.

Sin tocar la WAN ni cables: `POST /networks/{red}/appliance/warmSpare/swap` intercambia los roles
de los dos MX100. La prueba hace dos cambios: el primero pasa el tráfico al MX de respaldo y el
segundo lo devuelve al principal, de modo que la red queda como estaba. En cada cambio se mide:

- conmutación: segundos hasta que el MX que debe quedar como principal reporta el rol `primary`
  con un enlace `active`, y los dos MX siguen `online`;
- túnel IPsec del lab: segundos hasta que `meraki-mx` tiene una sesión nueva (posterior al cambio),
  instalada y con datos (si la IP pública del MX cambia, el timer `netenforcer-peer-ip` la
  actualiza cada ~5 min; ver Mensaje 52 de Cristian).

El motor no guarda en la SoT qué MX es el principal (solo lo usa para elegir la IP del peer), así
que el cambio no debería verse como drift. Primera prueba real: lunes 09/11 18:00, con Isidora en
el centro de datos por si un MX no vuelve.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from consola_r4.meraki_lb import Cliente
from consola_r4.nucleo import RAIZ

RESULTADOS = RAIZ / "Local_NoGit" / "R4" / "drift_resultados" / "d3"
LIMITE_CONMUTACION_S = 600
LIMITE_TUNEL_S = 420
INTERVALO_S = 10


@dataclass
class EstadoHA:
    """Foto del par de MX: quién es principal según la configuración y según cada equipo."""

    primario: str
    respaldo: str
    roles: dict[str, str]  # serial → primary / spare (lo que reporta cada MX)
    enlace_activo: dict[str, bool]  # serial → algún uplink `active`
    en_linea: dict[str, bool]  # serial → status `online`
    nombres: dict[str, str] = field(default_factory=dict)

    def principal_listo(self, serial: str) -> bool:
        """El MX `serial` ya es el principal: configurado, con rol primary y enlace activo,
        y los dos MX en línea (el respaldo sigue disponible para volver)."""
        return (
            self.primario == serial
            and self.roles.get(serial) == "primary"
            and self.enlace_activo.get(serial, False)
            and all(self.en_linea.get(s, False) for s in (self.primario, self.respaldo))
        )

    def resumen(self) -> str:
        n = self.nombres
        return (
            f"principal {n.get(self.primario, self.primario)} · respaldo "
            f"{n.get(self.respaldo, self.respaldo)} · en línea "
            + ", ".join(f"{n.get(s, s)}={'sí' if v else 'NO'}" for s, v in self.en_linea.items())
        )


def leer_estado(cliente: Cliente, org: str, red: str) -> EstadoHA:
    """Solo GET: configuración del warm spare, rol y enlaces de cada MX, y si están en línea."""
    ws = cliente.get(f"/networks/{red}/appliance/warmSpare")
    if not ws.get("enabled"):
        raise RuntimeError("El warm spare no está activo en la red: no hay MX de respaldo.")
    enlaces = cliente.get(f"/organizations/{org}/appliance/uplink/statuses?networkIds[]={red}")
    estados = cliente.get(
        f"/organizations/{org}/devices/statuses?networkIds[]={red}&productTypes[]=appliance"
    )
    roles, activo = {}, {}
    for d in enlaces or []:
        s = d.get("serial")
        roles[s] = str((d.get("highAvailability") or {}).get("role") or "").lower()
        activo[s] = any(str(u.get("status")).lower() == "active" for u in d.get("uplinks") or [])
    en_linea = {d["serial"]: d.get("status") == "online" for d in estados or []}
    nombres = {d["serial"]: d.get("name") or d["serial"] for d in estados or []}
    return EstadoHA(ws["primarySerial"], ws["spareSerial"], roles, activo, en_linea, nombres)


def esperar_principal(
    leer: Callable[[], EstadoHA],
    serial: str,
    limite_s: int = LIMITE_CONMUTACION_S,
    detener: Callable[[], bool] = lambda: False,
    reloj: Callable[[], float] = time.time,
    dormir: Callable[[float], None] = time.sleep,
) -> tuple[bool, int, EstadoHA]:
    """Consulta cada INTERVALO_S hasta que `serial` sea el principal listo o se agote el tiempo.

    Devuelve (listo, segundos, último estado). `detener` corta la espera (no la vuelta atrás).
    """
    t0 = reloj()
    estado = leer()
    while not estado.principal_listo(serial):
        if detener() or reloj() - t0 > limite_s:
            return False, int(reloj() - t0), estado
        dormir(INTERVALO_S)
        estado = leer()
    return True, int(reloj() - t0), estado


def evaluar_sas(texto: str, desde_s: float) -> str:
    """Estado del túnel `meraki-mx` según `swanctl --list-sas`: up, sin_datos o down.

    Cuenta solo una sesión IKE (Internet Key Exchange) establecida hace a lo más ``desde_s``
    segundos, es decir, después del cambio de MX: justo después del cambio el lab todavía lista la
    sesión vieja como ESTABLISHED hasta que nota que el otro extremo no responde (H7 de la D3).
    ``up`` exige además un CHILD_SA instalado que ya recibió paquetes (pasan datos, no solo la
    negociación: hallazgo de la #236). Se ejecuta en la EC2: solo usa la biblioteca estándar.
    """
    import re as _re

    mejor = "down"
    for bloque in _re.split(r"(?m)^(?=\S)", texto):
        if "ESTABLISHED" not in bloque.split("\n", 1)[0]:
            continue
        hace = _re.search(r"established (\d+)s ago", bloque)
        if not hace or int(hace.group(1)) > desde_s:
            continue  # la sesión de antes del cambio
        if "INSTALLED" not in bloque:
            continue
        entrada = _re.search(r"(?m)^\s*in\s+\S+,\s*\d+ bytes,\s*(\d+) packets", bloque)
        if entrada and int(entrada.group(1)) > 0:
            return "up"
        mejor = "sin_datos"
    return mejor


def script_tunel(limite_s: int = LIMITE_TUNEL_S, ya_s: int = 0) -> str:
    """Solo lectura en la EC2: espera una sesión `meraki-mx` nueva, instalada y con datos.

    ``ya_s``: segundos que pasaron desde el cambio de MX hasta que corre este script. Imprime
    TUNEL=up|sin_datos|down y SEGUNDOS= (desde el inicio del script). No reinicia nada: si la IP
    del MX cambió, la actualiza el timer `netenforcer-peer-ip` del lab.
    """
    import inspect

    fuente = inspect.getsource(evaluar_sas)
    return (
        "python3 - <<'EOP'\n"
        "import subprocess, time\n"
        f"{fuente}\n"
        "T0 = time.time(); E = 'down'\n"
        f"while time.time() - T0 <= {int(limite_s)}:\n"
        "    r = subprocess.run(['swanctl', '--list-sas', '--ike', 'meraki-mx'],\n"
        "                       capture_output=True, text=True)\n"
        f"    E = evaluar_sas(r.stdout, time.time() - T0 + {int(ya_s)})\n"
        "    if E == 'up':\n"
        "        break\n"
        f"    time.sleep({INTERVALO_S})\n"
        "print('TUNEL=' + E); print('SEGUNDOS=%d' % (time.time() - T0))\n"
        "EOP\n"
    )


@dataclass
class Cambio:
    """Un intercambio de roles: hacia el respaldo («ida») o de vuelta al principal («vuelta»)."""

    nombre: str
    hacia: str
    conmutacion_s: int | None = None
    listo: bool = False
    tunel: str = ""
    tunel_s: int | None = None
    estado_final: str = ""


@dataclass
class ResultadoD3:
    inicio: str
    antes: str
    cambios: list[Cambio] = field(default_factory=list)
    restaurado: bool = False
    error: str = ""

    @property
    def veredicto(self) -> str:
        if self.error and not self.restaurado:
            return "REVISAR EN EL DC"
        ida = next((c for c in self.cambios if c.nombre == "ida"), None)
        if not (ida and ida.listo):
            return "SIN CONMUTACIÓN" if self.restaurado else "REVISAR EN EL DC"
        return "OK" if self.restaurado else "NO RESTAURADO"


def guardar(r: ResultadoD3, base: Path = RESULTADOS) -> Path:
    base.mkdir(parents=True, exist_ok=True)
    ruta = base / f"{datetime.now():%Y-%m-%d_%H%M%S}_d3.json"
    datos = {**asdict(r), "veredicto": r.veredicto}
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    return ruta
