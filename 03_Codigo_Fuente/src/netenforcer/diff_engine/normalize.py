"""Normalización de running-config / SoT para comparar líneas.

vtysh agrega encabezados (`Building configuration...`) que no son config
real. Se quitan para no marcarlos como drift.

iptables-save incluye timestamps, contadores y tablas nat/docker: se
filtran para comparar solo la tabla *filter* relevante del lab.
"""

from __future__ import annotations

import re

_SKIP_EXACT = {
    "building configuration...",
    "current configuration:",
    "end",
    "domainname localdomain",
    "no ipv6 forwarding",
}

# Secretos que FRR muestra en claro: se reemplazan por un marcador antes de comparar o guardar.
# La SoT guarda el marcador (``${OSPF_KEY}``); la clave real vive solo en la EC2.
_SECRETOS = (
    (re.compile(r"(ip ospf message-digest-key \d+ md5 )\S+"), r"\1${OSPF_KEY}"),
    (re.compile(r"(ip ospf authentication-key )\S+"), r"\1${OSPF_KEY}"),
    (re.compile(r"(neighbor \S+ password )\S+"), r"\1${BGP_PASSWORD}"),
)


def ocultar_secretos(text: str) -> str:
    """Reemplaza claves de OSPF/BGP por su marcador (para comparar, guardar y mostrar).

    Args:
        text: running-config o SoT de FRR.

    Returns:
        Texto sin secretos.
    """
    for patron, marcador in _SECRETOS:
        text = patron.sub(marcador, text)
    return text


_CHAIN_COUNTER = re.compile(r"^(:[A-Z]+)\s+(\S+)\s+\[\d+:\d+\]$")
_STATE_MODULE = re.compile(r"-m state --state (RELATED,ESTABLISHED|ESTABLISHED,RELATED)")
_TCP_MATCH = re.compile(r"-p tcp -m tcp --dport")
# Para comparar una línea suelta (syslog de ne-acceso ↔ diff): contadores al final y el
# módulo implícito del protocolo (iptables-save escribe «-p tcp -m tcp», la SoT no).
_COUNTERS_TAIL = re.compile(r"\s+\[\d+:\d+\]$")
_PROTO_MODULE = re.compile(r"-p (tcp|udp) -m \1 ")


def comparable_line(line: str | None) -> str:
    """Forma comparable de una línea de config, para cruzar evidencia con el diff.

    ``ne-acceso`` registra en syslog la línea cruda de ``iptables-save``
    (``-A INPUT -p tcp -m tcp --dport 22 -j ACCEPT``, ``:FORWARD DROP``) y el diff la
    normalizada (``-A INPUT -p tcp --dport 22 -j ACCEPT``, ``:FORWARD DROP [0:0]``). Ambas
    pasan por aquí antes de compararse. En líneas de FRR, L2 o Meraki no cambia nada.

    Args:
        line: Línea del syslog o del diff.

    Returns:
        Línea sin espacios repetidos, sin contadores ni módulo de protocolo implícito.
    """
    text = " ".join(str(line or "").split())
    text = _COUNTERS_TAIL.sub("", text)
    text = _STATE_MODULE.sub(r"-m conntrack --ctstate \1", text)
    return _PROTO_MODULE.sub(r"-p \1 ", text)


def normalize_config(text: str, *, kind: str = "frr") -> list[str]:
    """Devuelve líneas de config comparables.

    Args:
        text: Running-config, SoT o iptables-save.
        kind: ``frr`` (default), ``iptables``, ``l2switch`` o ``meraki``.

    Returns:
        Líneas no vacías listas para LCS.
    """
    if kind == "iptables":
        return normalize_iptables(text)
    if kind == "l2switch":
        return _normalize_l2switch(text)
    if kind == "meraki":
        return _normalize_meraki(text)
    return _normalize_frr(text)


def normalize_iptables(text: str) -> list[str]:
    """Normaliza salida de ``iptables-save -t filter`` para diff.

    Args:
        text: Texto crudo de iptables-save (puede incluir otras tablas).

    Returns:
        Líneas de la tabla filter, sin ruido de runtime.
    """
    cleaned = text.lstrip("\ufeff")
    in_filter = False
    lines: list[str] = []
    for raw in cleaned.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line or line.startswith("#"):
            continue
        if line == "*filter":
            in_filter = True
            lines.append(line)
            continue
        if not in_filter:
            continue
        if line == "COMMIT":
            lines.append(line)
            break
        if line.startswith("*"):
            break
        match = _CHAIN_COUNTER.match(line)
        if match:
            lines.append(f"{match.group(1)} {match.group(2)} [0:0]")
            continue
        line = _STATE_MODULE.sub(r"-m conntrack --ctstate \1", line)
        line = _TCP_MATCH.sub("-p tcp --dport", line)
        lines.append(line)
    return lines


def _normalize_l2switch(text: str) -> list[str]:
    """Líneas del switch L2 sin vacíos ni comentarios (la cabecera de la SoT es comentario).

    Args:
        text: SoT o extract de ``L2SwitchExtractor``.

    Returns:
        Una línea por dato, sin espacios sobrantes.
    """
    lines: list[str] = []
    for raw in text.lstrip("\ufeff").splitlines():
        line = " ".join(raw.split())
        if line and not line.startswith("#"):
            lines.append(line)
    return lines


def _normalize_meraki(text: str) -> list[str]:
    """Conserva la indentación del volcado Meraki y descarta vacíos/comentarios.

    Args:
        text: SoT o `latest.txt` generado por `snapshot_to_text`.

    Returns:
        Líneas comparables, con el espacio inicial de cada VLAN.
    """
    lines: list[str] = []
    for raw in text.lstrip("\ufeff").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("#"):
            continue
        lines.append(line)
    return lines


def _normalize_frr(text: str) -> list[str]:
    cleaned = ocultar_secretos(text.lstrip("\ufeff"))
    lines: list[str] = []
    for raw in cleaned.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line or line == "!":
            continue
        lowered = line.lower()
        if lowered in _SKIP_EXACT:
            continue
        if lowered.startswith("building configuration"):
            continue
        lines.append(line)
    return lines
