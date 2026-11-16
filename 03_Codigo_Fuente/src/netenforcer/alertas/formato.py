"""Texto de los avisos, común a todos los canales.

El mensaje sale a un servicio externo: nunca lleva claves, PSK, comunidades SNMP ni IP públicas
reales. Las líneas se limpian aquí antes de armar el texto (regla 7 del diseño del OE4).
"""

from __future__ import annotations

import ipaddress
import re

from netenforcer.alertas.base import Aviso

SEVERIDAD_TEXTO = {"high": "ALTA", "medium": "MEDIA", "low": "BAJA"}
_ICONO = {"high": "⚠️", "medium": "🔶", "low": "ℹ️"}
#: Máximo de líneas por mensaje; el resto se resume («… y N más»).
MAX_LINEAS = 10
_MAX_LARGO_LINEA = 160

# Palabra clave seguida del valor secreto (uno o dos tokens: «md5 <clave>», «key 7 <clave>»).
_SECRETO = re.compile(
    r"(?i)\b(password|passwd|secret|psk|pre-shared-key|key-string|md5|community|token|"
    r"authentication-key|message-digest-key\s+\d+\s+md5|key)\b(\s+)(\d\s+)?(\S+)"
)
_IPV4 = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")


def _ocultar_ip(m: re.Match[str]) -> str:
    texto = m.group(1)
    try:
        ip = ipaddress.ip_address(texto)
    except ValueError:
        return texto
    # Privadas, de documentación (203.0.113.0/24) y del lab se conservan; las públicas no.
    return "x.x.x.x" if ip.is_global else texto


def limpiar_linea(linea: str) -> str:
    """Quita secretos e IP públicas de una línea de configuración y la acorta."""
    texto = _SECRETO.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3) or ''}****", linea)
    texto = _IPV4.sub(_ocultar_ip, texto.strip())
    if len(texto) > _MAX_LARGO_LINEA:
        texto = texto[: _MAX_LARGO_LINEA - 1] + "…"
    return texto


def linea_drift(operacion: str | None, linea: str | None) -> str:
    """``➕ …`` o ``➖ …`` según la operación del drift."""
    signo = "➕" if operacion == "added" else "➖"
    return f"{signo} {limpiar_linea(linea or '')}"


def formatear(aviso: Aviso) -> str:
    """Texto plano del aviso (sin Markdown, para no escapar caracteres de la configuración)."""
    sev = SEVERIDAD_TEXTO.get(aviso.severidad, aviso.severidad.upper())
    titulo = aviso.titulo or f"desviación {sev} en {aviso.host_id}"
    icono = _ICONO.get(aviso.severidad, "⚠️")
    partes = [f"{icono} NetEnforcer · {aviso.ambiente} — {titulo}"]
    lineas = aviso.lineas[:MAX_LINEAS]
    partes.extend(lineas)
    if len(aviso.lineas) > MAX_LINEAS:
        partes.append(f"… y {len(aviso.lineas) - MAX_LINEAS} más")
    detalle = []
    if aviso.usuarios or aviso.event_ids:
        quien = ", ".join(aviso.usuarios) if aviso.usuarios else "en búsqueda"
        detalle.append(f"Usuario: {quien}")
    if aviso.hora_chile:
        detalle.append(aviso.hora_chile)
    if aviso.event_ids:
        ids = aviso.event_ids
        detalle.append(", ".join(ids[:3]) + (f" (+{len(ids) - 3})" if len(ids) > 3 else ""))
    if detalle:
        partes.append(" · ".join(detalle))
    if aviso.enlace_noc:
        partes.append(f"Ver en el NOC: {aviso.enlace_noc} (pestaña Historial)")
    return "\n".join(partes)
