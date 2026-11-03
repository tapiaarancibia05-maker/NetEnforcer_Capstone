"""Tareas en segundo plano de la consola web: cada opción corre en un hilo y la página la sigue.

Una tarea guarda sus pasos (con estado: pendiente, corriendo, ok, falla, aviso), las líneas que
imprimen los módulos de `consola_r4` (capturadas de la consola `rich`) y su resultado final.
La página lee los eventos con Server-Sent Events (SSE = eventos enviados por el servidor).

Solo una tarea que imprime corre a la vez (los módulos comparten una consola `rich`); las
consultas de estado de solo lectura no imprimen y corren en paralelo, fuera de este motor.
"""

from __future__ import annotations

import io
import itertools
import json
import re
import threading
import time
import traceback
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from consola_r4 import nucleo

from . import historial

ESTADOS_PASO = ("pendiente", "corriendo", "ok", "falla", "aviso", "aceptado")
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_contador = itertools.count(1)
_bloqueo = threading.Lock()  # una tarea a la vez sobre la consola compartida


class Cancelada(RuntimeError):
    """La persona detuvo la tarea desde la página."""


@dataclass
class Tarea:
    """Una ejecución de una opción, con su avance y su resultado."""

    nombre: str
    titulo: str
    id: str = field(default_factory=lambda: f"t{next(_contador)}")
    estado: str = "pendiente"  # pendiente (en fila) · corriendo · ok · falla · cancelada
    # Qué quedó en el equipo, verificado: aplicada · sin cambios · revertida · revertida por caída.
    etiqueta: str = ""
    inicio: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    fin: str = ""
    pasos: list[dict[str, Any]] = field(default_factory=list)
    resultado: Any = None
    error: str = ""
    esperando: str = ""  # texto de la pausa en curso (la página muestra "Continuar")
    _eventos: list[dict[str, Any]] = field(default_factory=list, repr=False)
    _cambio: threading.Condition = field(default_factory=threading.Condition, repr=False)
    _seguir: threading.Event = field(default_factory=threading.Event, repr=False)
    _cancelar: threading.Event = field(default_factory=threading.Event, repr=False)

    # --- lo que usan las acciones mientras corren ---

    def paso(
        self,
        clave: str,
        texto: str,
        estado: str = "corriendo",
        detalle: str = "",
        cancelable: bool = True,
    ) -> None:
        """Crea o actualiza un paso (clave única dentro de la tarea).

        `cancelable=False` para pasos que no deben cortarse a medias (p. ej., la vigilancia
        posterior a una escritura en Meraki, que revierte sola si un equipo se cae).
        """
        if estado not in ESTADOS_PASO:
            raise ValueError(f"estado de paso inválido: {estado}")
        if cancelable:
            self.revisar_cancelacion()
        p = next((x for x in self.pasos if x["clave"] == clave), None)
        if p is None:
            p = {"clave": clave, "texto": texto, "estado": estado, "detalle": detalle}
            self.pasos.append(p)
        else:
            p.update(texto=texto or p["texto"], estado=estado, detalle=detalle or p["detalle"])
        self._emitir("paso", dict(p))

    def log(self, linea: str) -> None:
        limpia = _ANSI.sub("", linea).rstrip()
        if limpia:
            self._emitir("log", {"linea": limpia})

    def pausa(self, texto: str, segundos_max: int = 1800) -> None:
        """Espera a que la persona pulse "Continuar" en la página (o se cumpla el máximo)."""
        self.esperando = texto
        self._seguir.clear()
        self._emitir("pausa", {"texto": texto})
        self._seguir.wait(segundos_max)
        self.esperando = ""
        self._emitir("pausa", {"texto": ""})
        self.revisar_cancelacion()

    def revisar_cancelacion(self) -> None:
        if self._cancelar.is_set():
            raise Cancelada("detenida desde la página")

    def cancelada(self) -> bool:
        """True si la persona pulsó «Detener» (para cortar esperas largas, como las de SSM)."""
        return self._cancelar.is_set()

    # --- lo que usa el servidor ---

    def continuar(self) -> None:
        self._seguir.set()

    def cancelar(self) -> None:
        self._cancelar.set()
        self._seguir.set()

    def vista(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "titulo": self.titulo,
            "estado": self.estado,
            "etiqueta": self.etiqueta,
            "inicio": self.inicio,
            "fin": self.fin,
            "pasos": self.pasos,
            "resultado": self.resultado,
            "error": self.error,
            "esperando": self.esperando,
        }

    def eventos(self, desde: int = 0, espera: float = 15.0) -> Iterator[tuple[int, dict]]:
        """Eventos a partir del índice `desde`; bloquea hasta que haya nuevos o termine."""
        i = desde
        while True:
            with self._cambio:
                if i >= len(self._eventos) and self.estado in ("pendiente", "corriendo"):
                    self._cambio.wait(espera)
                nuevos = self._eventos[i:]
            for ev in nuevos:
                yield i, ev
                i += 1
            if not nuevos:
                if self.estado not in ("pendiente", "corriendo"):
                    return
                yield i, {"tipo": "latido"}

    def _emitir(self, tipo: str, datos: dict[str, Any]) -> None:
        with self._cambio:
            self._eventos.append({"tipo": tipo, **datos})
            self._cambio.notify_all()


class _SalidaTarea(io.TextIOBase):
    """Archivo falso para la consola `rich`: cada línea impresa va al log de la tarea."""

    def __init__(self, tarea: Tarea) -> None:
        self._tarea = tarea
        self._buffer = ""

    def write(self, s: str) -> int:
        self._buffer += s
        while "\n" in self._buffer:
            linea, self._buffer = self._buffer.split("\n", 1)
            self._tarea.log(linea)
        return len(s)

    def flush(self) -> None:
        if self._buffer:
            self._tarea.log(self._buffer)
            self._buffer = ""


TAREAS: dict[str, Tarea] = {}


def activas() -> list[Tarea]:
    """Tareas en fila o corriendo: la página se vuelve a enganchar a ellas al recargar."""
    return [t for t in TAREAS.values() if t.estado in ("pendiente", "corriendo")]


def en_curso(nombre: str) -> Tarea | None:
    """La tarea con ese nombre que está en fila o corriendo (para no lanzarla dos veces)."""
    return next(
        (
            t
            for t in TAREAS.values()
            if t.nombre == nombre and t.estado in ("pendiente", "corriendo")
        ),
        None,
    )


def lanzar(nombre: str, titulo: str, funcion: Callable[[Tarea], Any]) -> Tarea:
    """Crea la tarea y la corre en un hilo; la consola `rich` imprime en su log mientras dure."""
    tarea = Tarea(nombre, titulo)
    TAREAS[tarea.id] = tarea

    def correr() -> None:
        with _bloqueo:
            original, ancho = nucleo.consola.file, nucleo.consola.width
            nucleo.consola.file = _SalidaTarea(tarea)
            nucleo.consola.width = 150  # las tablas de rich no se cortan en el registro
            tarea.estado = "corriendo"
            tarea._emitir("estado", {"estado": "corriendo"})
            final = "ok"
            try:
                tarea.resultado = funcion(tarea)
            except Cancelada as exc:
                final, tarea.error = "cancelada", str(exc)
            except Exception as exc:  # noqa: BLE001 — el error se muestra en la página
                final, tarea.error = "falla", f"{type(exc).__name__}: {exc}"
                tarea.log(traceback.format_exc(limit=3))
            finally:
                nucleo.consola.file.flush()
                nucleo.consola.file, nucleo.consola.width = original, ancho
                tarea.fin = datetime.now().strftime("%H:%M:%S")
                for p in tarea.pasos:
                    if p["estado"] == "corriendo":
                        p["estado"] = "ok" if final == "ok" else "falla"
                try:  # el historial en disco sobrevive a un reinicio de la consola
                    historial.anotar_tarea(_serializable({**tarea.vista(), "estado": final}))
                except OSError:
                    pass
                # El estado final va al último: quien espera la tarea ya ve los pasos cerrados
                # y su línea en el historial.
                tarea.estado = final
                tarea._emitir("fin", {"tarea": _serializable(tarea.vista())})

    threading.Thread(target=correr, name=f"tarea-{tarea.id}", daemon=True).start()
    return tarea


def _serializable(datos: Any) -> Any:
    return json.loads(json.dumps(datos, default=str, ensure_ascii=False))


def sse(tarea: Tarea, desde: int = 0) -> Iterator[str]:
    """Formato SSE: `id:` + `data:` JSON por evento."""
    for i, ev in tarea.eventos(desde):
        if ev.get("tipo") == "latido":
            yield ": latido\n\n"
            continue
        yield f"id: {i + 1}\ndata: {json.dumps(_serializable(ev), ensure_ascii=False)}\n\n"


def esperar(tarea: Tarea, segundos: float = 30) -> Tarea:
    """Para pruebas: espera a que la tarea termine."""
    limite = time.time() + segundos
    while tarea.estado in ("pendiente", "corriendo") and time.time() < limite:
        time.sleep(0.05)
    return tarea
