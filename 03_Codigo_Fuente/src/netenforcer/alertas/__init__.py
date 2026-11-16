"""Notificación de desviaciones (OE4): avisa al equipo de redes sin que tenga el NOC abierto.

Se conecta al barrido del NOC (``dashboard/audit_log.scan``) **después** de ``sync()``:

1. Solo se avisa lo **nuevo** (un evento ``drift`` o ``enlace`` recién guardado).
2. Severidad mínima configurable (``ALERT_MIN_SEVERITY``, por defecto ``medium``).
3. Un mensaje por equipo y barrido, con todas sus líneas.
4. El aviso espera al usuario del cambio hasta ``ALERT_WAIT_SECONDS`` (60 s); después sale con
   «usuario: en búsqueda».
5. Nada durante el arranque del lab ni para drift dentro de una ventana de mantenimiento vigente.
   Al terminar la ventana, si el equipo sigue distinto de la SoT, se envía un recordatorio.
6. Si el canal falla se registra con ``logger.warning`` y el barrido sigue; se reintenta una vez
   en el barrido siguiente.

Con ``ALERT_CHANNEL`` vacío no se envía nada: la mejora se despliega apagada.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Iterable

from netenforcer.alertas.base import Aviso, Canal
from netenforcer.alertas.canales import CanalTeams, CanalTelegram
from netenforcer.alertas.formato import limpiar_linea, linea_drift
from netenforcer.alertas.mantenimiento import Ventana, cargar_ventanas
from netenforcer.config.settings import Settings

if TYPE_CHECKING:  # pragma: no cover
    from netenforcer.dashboard.audit_log import AuditStore, Finding

logger = logging.getLogger(__name__)

__all__ = [
    "Aviso",
    "Canal",
    "Notificador",
    "canal_desde",
    "notificador",
    "severidad_de",
    "ventanas_de",
]

_ORDEN = {"low": 0, "medium": 1, "high": 2}
#: Recordatorio de una ventana que terminó: se busca hasta este tiempo después de su cierre.
_RECORDATORIO_HASTA = timedelta(hours=1)

try:
    from zoneinfo import ZoneInfo

    _CHILE = ZoneInfo("America/Santiago")
except Exception:  # noqa: BLE001 — sin tzdata se usa UTC
    _CHILE = timezone.utc


def canal_desde(settings: Settings) -> Canal | None:
    """El canal configurado en el ``.env``, o None si las alertas están apagadas."""
    canal = (settings.alert_channel or "").strip().lower()
    if canal == "telegram" and settings.telegram_bot_token and settings.telegram_chat_id:
        return CanalTelegram(settings.telegram_bot_token, settings.telegram_chat_id)
    if canal == "teams" and settings.teams_workflow_url:
        return CanalTeams(settings.teams_workflow_url)
    if canal:
        logger.warning("Alertas: canal «%s» sin configuración completa; no se envía", canal)
    return None


def ventanas_de(settings: Settings) -> list[Ventana]:
    """Ventanas del archivo de la SoT (o ``MAINTENANCE_FILE``), validadas contra el inventario."""
    from netenforcer.config.sot_registry import iter_entries

    path = settings.maintenance_path
    return cargar_ventanas(path, [e.host_id for e in iter_entries(settings)])


def severidad_de(finding: "Finding", settings: Settings | None = None) -> str:
    """Severidad de un hallazgo: la del clasificador para drift; caído = alta, degradado = media."""
    if finding.category == "enlace":
        return "high" if finding.state == "down" else "medium"
    from netenforcer.config.sot_registry import get_entry
    from netenforcer.diff_engine.classify import classify_line

    host = finding.host_id
    entry = get_entry("meraki" if host.startswith("meraki-") else host, settings)
    return classify_line(finding.line or "", kind=entry.kind if entry else "frr")


def _hora(valor: Any) -> str:
    if not isinstance(valor, datetime):
        return ""
    valor = valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(_CHILE).strftime("%d/%m %H:%M")


@dataclass
class _Pendiente:
    event_id: str
    finding: "Finding"
    severidad: str
    visto: datetime


@dataclass
class Notificador:
    """Estado entre barridos: eventos que esperan su usuario y envíos por reintentar."""

    pendientes: dict[str, _Pendiente] = field(default_factory=dict)
    reintentos: list[Aviso] = field(default_factory=list)
    recordados: set[str] = field(default_factory=set)

    def notificar(
        self,
        nuevos: Iterable[tuple[str, "Finding", str | None]],
        settings: Settings,
        store: "AuditStore",
        *,
        ventanas: Iterable[Ventana] = (),
        booting: bool = False,
        now: datetime | None = None,
        canal: Canal | None = None,
    ) -> int:
        """Encola lo nuevo, envía lo listo y los recordatorios. Devuelve cuántos mensajes salieron.

        Args:
            nuevos: ``(event_id, Finding, ticket_de_mantenimiento)`` de este barrido.
            canal: para pruebas; por defecto, el del ``.env``.
        """
        canal = canal or canal_desde(settings)
        if canal is None:
            self.pendientes.clear()
            self.reintentos.clear()
            return 0
        now = now or datetime.now(timezone.utc)
        minima = _ORDEN.get((settings.alert_min_severity or "medium").strip().lower(), 1)
        for event_id, f, ticket in nuevos:
            if ticket or f.category not in ("drift", "enlace"):
                continue
            sev = severidad_de(f, settings)
            if _ORDEN.get(sev, 0) < minima:
                continue
            self.pendientes[event_id] = _Pendiente(event_id, f, sev, now)

        enviados = 0
        reintentar, self.reintentos = self.reintentos, []
        for aviso in reintentar:
            enviados += self._enviar(canal, aviso, reintento=True)
        if booting:
            return enviados
        for aviso in self._listos(settings, store, now):
            enviados += self._enviar(canal, aviso, reintento=False)
        for aviso in self._recordatorios(settings, store, list(ventanas), now):
            enviados += self._enviar(canal, aviso, reintento=False)
        return enviados

    def _enviar(self, canal: Canal, aviso: Aviso, *, reintento: bool) -> int:
        try:
            canal.enviar(aviso)
            return 1
        except Exception as exc:  # noqa: BLE001 — una falla del canal nunca corta el barrido
            # Sin exc_info: la URL de Telegram lleva el token y no debe quedar en el log.
            logger.warning(
                "Alertas: no se pudo enviar por %s (%s): %s",
                getattr(canal, "nombre", "canal"),
                type(exc).__name__,
                "se descarta" if reintento else "se reintenta en el barrido siguiente",
            )
            if not reintento:
                self.reintentos.append(aviso)
            return 0

    def _listos(self, settings: Settings, store: "AuditStore", now: datetime) -> list[Aviso]:
        espera = timedelta(seconds=max(0, settings.alert_wait_seconds))
        por_host: dict[str, list[tuple[_Pendiente, str | None]]] = {}
        for p in list(self.pendientes.values()):
            usuario = p.finding.username
            if not usuario and p.finding.category == "drift":
                row = store.get(p.event_id) or {}
                usuario = row.get("username") or None
            if usuario or p.finding.category == "enlace" or now - p.visto >= espera:
                por_host.setdefault(p.finding.host_id, []).append((p, usuario))
                del self.pendientes[p.event_id]
        return [self._aviso(host, items, settings) for host, items in sorted(por_host.items())]

    def _aviso(
        self, host: str, items: list[tuple[_Pendiente, str | None]], settings: Settings
    ) -> Aviso:
        items.sort(key=lambda x: x[0].event_id)
        sev = max((p.severidad for p, _ in items), key=lambda s: _ORDEN.get(s, 0))
        primero = items[0][0].finding
        if primero.category == "enlace":
            titulo = f"enlace {'caído' if primero.state == 'down' else 'degradado'}"
            lineas = [limpiar_linea(p.finding.description) for p, _ in items]
        else:
            titulo = ""
            lineas = [linea_drift(p.finding.operation, p.finding.line) for p, _ in items]
        usuarios = sorted({u for _, u in items if u})
        cuando = primero.changed_at or items[0][0].visto
        return Aviso(
            ambiente=_ambiente(settings),
            host_id=host,
            severidad=sev,
            lineas=lineas,
            usuarios=usuarios,
            hora_chile=_hora(cuando),
            event_ids=[p.event_id for p, _ in items] if primero.category == "drift" else [],
            enlace_noc=settings.noc_public_url,
            titulo=titulo,
        )

    def _recordatorios(
        self, settings: Settings, store: "AuditStore", ventanas: list[Ventana], now: datetime
    ) -> list[Aviso]:
        out = []
        for v in ventanas:
            if v.ticket in self.recordados or not (v.hasta <= now < v.hasta + _RECORDATORIO_HASTA):
                continue
            self.recordados.add(v.ticket)
            # Se recorren los drift abiertos con la misma regla de la ventana (``cubre``): así
            # «meraki» alcanza a los equipos ``meraki-<serial>`` del sitio (prueba PRD 16/11).
            hosts_abiertos = sorted(
                {
                    str(r["host_id"])
                    for r in store.open_findings()
                    if r.get("category") == "drift" and v.cubre(str(r["host_id"]))
                }
            )
            abiertos: list[dict[str, Any]] = []
            for host in hosts_abiertos:
                abiertos += [
                    r for r in store.open_drift(host) if r.get("maintenance_ticket") == v.ticket
                ]
            if not abiertos:
                continue
            hosts = sorted({str(r["host_id"]) for r in abiertos})
            out.append(
                Aviso(
                    ambiente=_ambiente(settings),
                    host_id=", ".join(hosts),
                    severidad="medium",
                    lineas=[
                        f"{v.ticket} terminó y {', '.join(hosts)} sigue distinto de la fuente "
                        "de verdad: aprobar con Actualizar SoT o revertir con Rollback."
                    ],
                    hora_chile=_hora(v.hasta),
                    enlace_noc=settings.noc_public_url,
                    titulo=f"recordatorio del mantenimiento {v.ticket}",
                )
            )
        return out


def _ambiente(settings: Settings) -> str:
    return (settings.netenforcer_ambiente or "prd").strip().upper()


#: Estado compartido por el barrido del NOC (un proceso de API = un notificador).
notificador = Notificador()
