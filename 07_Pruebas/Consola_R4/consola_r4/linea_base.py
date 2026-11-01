"""Carga de línea base de políticas (opción 5): corrige en el lab los controles que fallan.

Fuente de la línea base: la SoT de la topología en la EC2 (reglas y sysctl de los firewalls, FRR con
el marcador ${OSPF_KEY} y el destino del syslog). La carpeta no se asume: la fija SOT_FRR en el
servicio netenforcer-lab-boot (en QA, propuesta_ha/frr) y se lee en la propia EC2 antes de aplicar.
Cada corrección automática guarda un respaldo y deja un script de reversión en /root de la EC2.
Desde el paso QA→PRD (01/11) también se aplica en PRD, solo con la palabra PRD.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.table import Table

from consola_r4.nucleo import RAIZ, Contexto, consola

PAQUETES = RAIZ / "Local_NoGit" / "R4" / "paquetes_prd"
X = "clab-netenforcer-dev"
SOT = "/opt/netenforcer/lab/propuesta_ha"  # la de QA; solo como referencia en el paquete PRD
SOT_FRR_POR_DEFECTO = "/opt/netenforcer/lab/sot/frr"  # la que usa el despliegue sin SOT_FRR
# Lee en la EC2 la SoT que usa el arranque del lab; si la carpeta no existe, no aplica nada.
_SOT_EC2 = (
    "SF=$(systemctl show netenforcer-lab-boot -p Environment --value 2>/dev/null "
    "| tr ' ' '\\n' | sed -n 's/^SOT_FRR=//p')\n"
    f'SOT=$(dirname "${{SF:-{SOT_FRR_POR_DEFECTO}}}")\n'
    '[ -d "$SOT/fw" ] || { echo "FALTA=$SOT/fw"; exit 3; }\n'
    'echo "SOT=$SOT"\n'
)


@dataclass(frozen=True)
class Remediacion:
    """Cómo se corrige un control: grupo automático en QA (o manual) y quién lo lleva a PRD."""

    grupo: str  # firewalls · frr · syslog · secretos · dashboard · meraki_m4 · manual
    responsable: str
    como: str  # qué hacer, en palabras simples (va al paquete PRD)

    @property
    def automatica(self) -> bool:
        return self.grupo != "manual"


_FW = "Reaplicar la política iptables y sysctl de la línea base (propuesta_ha/fw/<equipo>.rules)."
_FRR = (
    "Reaplicar la configuración FRR de la SoT (propuesta_ha/frr/<equipo>.conf, con la clave OSPF "
    "inyectada desde /etc/netenforcer/secretos.env) con frr-reload, sin reiniciar el router."
)
REMEDIACIONES: dict[str, Remediacion] = {
    **{
        v: Remediacion("firewalls", "R4 (Giovanni)", _FW)
        for v in (
            "fw_forward_drop",
            "fw_input_drop",
            "fw_output_drop",
            "fw_log_drop",
            "fw_ipv6_off",
            "fw_rp_filter",
            "fw_redirects_off",
        )
    },
    **{
        v: Remediacion("frr", "R1 (Constanza)", _FRR)
        for v in ("ospf_auth", "ospf_lan_pasivas", "ospf_full", "bgp_filtros", "bgp_protecciones")
    },
    "syslog_remoto": Remediacion(
        "syslog",
        "R2 (Cristian)",
        "Reiniciar el reenvío de syslog de cada equipo hacia el servidor central "
        "(syslogd -R <destino de propuesta_ha/syslog-remoto>) y el 'log syslog' de FRR.",
    ),
    "syslog_equipos": Remediacion(
        "syslog",
        "R2 (Cristian)",
        "Igual que R4: si un equipo no aparece en el registro central, reactivar su reenvío.",
    ),
    "secretos_protegidos": Remediacion(
        "secretos",
        "R1 (Constanza)",
        "Dejar /etc/netenforcer/secretos.env con dueño root y permisos 600.",
    ),
    "dashboard_https": Remediacion(
        "dashboard",
        "R3 (Isidora)",
        "Reaplicar HTTPS + inicio de sesión (https-qa.sh) y el override de systemd que lo "
        "reaplica en cada arranque. En PRD: certificado de una CA real, no autofirmado.",
    ),
    "meraki_eventos": Remediacion(
        "meraki_m4",
        "R4 (Giovanni)",
        "Reinstalar el cron del recolector de eventos de Meraki por API hacia el syslog central.",
    ),
    "radius_sin_texto_claro": Remediacion(
        "manual",
        "R2 (Cristian)",
        "Cambiar Cleartext-Password por Crypt-Password (hash SHA-512) en authorize.lab; reiniciar "
        "RADIUS y recrear el enlace fw1↔radius (el reinicio lo borra).",
    ),
    "sg_sin_0000": Remediacion(
        "manual", "R2 (Cristian)", "Quitar del SG las entradas 0.0.0.0/0 (salvo IKE desde el MX)."
    ),
    "sin_ssh_publico": Remediacion(
        "manual", "R2 (Cristian)", "Cerrar el puerto 22 en el SG; administrar solo por SSM."
    ),
    "iam_mfa": Remediacion(
        "manual",
        "Cada persona",
        "Cada persona registra su MFA en IAM. Cursor (segundo usuario de Cristian, con consola "
        "y sin MFA) es riesgo aceptado hasta el paso a PRD (01/11): no se corrige.",
    ),
    "ebs_cifrado": Remediacion(
        "manual",
        "R4 (Giovanni)",
        "Migrar a disco cifrado en ventana avisada (snapshot → copia cifrada → cambio de raíz).",
    ),
    "cloudtrail_activo": Remediacion(
        "manual", "R2 (Cristian)", "Reactivar el trail multirregión con validación."
    ),
    "meraki_2fa": Remediacion(
        "manual",
        "R4 (Giovanni)",
        "Exigir 2FA en Organization → Settings (script m1m2.py en Local_NoGit, lo ejecuta "
        "Giovanni). Cambia el equipo real: afecta QA y PRD a la vez.",
    ),
    "meraki_bloqueo": Remediacion(
        "manual",
        "R4 (Giovanni)",
        "Bloqueo por intentos e inactividad (m1m2.py, lo ejecuta Giovanni; equipo real).",
    ),
    "meraki_l3": Remediacion(
        "manual",
        "R4 (Giovanni)",
        "Firewall L3 con segmentación y denegación explícita (m3.py, con vigilancia y reversión "
        "automática; lo ejecuta Giovanni; equipo real).",
    ),
    "meraki_api_sana": Remediacion(
        "manual",
        "R2 (Cristian)",
        "Un solo pipeline a la vez (candado flock), cliente Meraki con ritmo limitado y corte de "
        "paginación repetida; revisar en API Analytics qué aplicación satura la org.",
    ),
    "meraki_firmware": Remediacion(
        "manual", "R4 (Giovanni)", "Programar la actualización a la versión estable en el panel."
    ),
    # --- v0.5 (01/11) ---
    "frr_vtysh_clave": Remediacion(
        "manual",
        "R1 (Constanza) + R2 (Cristian)",
        "Riesgo aceptado el 01/11 (FRR-03): docker exec no pediría la clave; compensa el acceso "
        "a la EC2 solo por SSM con IAM y MFA. En AFP UNO: AAA (TACACS+ o RADIUS).",
    ),
    "frr_banner": Remediacion(
        "manual",
        "R1 (Constanza) + R2 (Cristian)",
        "banner motd en propuesta_ha/vtysh.conf (la copia el arranque del lab); se verifica en "
        "/etc/frr/vtysh.conf de cada router (FRR-04, Ley 21.459).",
    ),
    "radius_secreto": Remediacion(
        "manual",
        "R2 (Cristian)",
        "Secreto largo y aleatorio por cliente fuera de Git, reaplicado en cada arranque "
        "(harden-radius en lab-boot, PR #77).",
    ),
    "l2_puertos": Remediacion(
        "manual",
        "R2 (Cristian)",
        "Rollback L2 desde el NOC o la CLI (apply_l2_sot, PR #99): puertos arriba, en su puente y "
        "con MTU 1500 según la SoT.",
    ),
    "ec2_ntp": Remediacion(
        "manual", "R1 (Constanza)", "chrony con el servicio de hora de Amazon (EC2-07)."
    ),
    "ec2_auditd": Remediacion(
        "manual", "R1 (Constanza)", "auditd con reglas para sudo, docker y /etc (EC2-08)."
    ),
    "ec2_host_fw": Remediacion(
        "manual",
        "R1 (Constanza)",
        "Instalar y habilitar netenforcer-host-fw (05_Laboratorio/Scripts_Setup, EC2-09); se "
        "deshace con systemctl stop netenforcer-host-fw.",
    ),
    "sot_topologia": Remediacion(
        "manual",
        "R1 (Constanza)",
        "Instalar qa_ec2/netenforcer-lab-boot.service.d/sot-ha.conf (SOT_FRR de la topología HA), "
        "confirmar ${SOT_FW}/fw1.rules y reiniciar una vez (fw1/PERSISTENCIA.md).",
    ),
}


def plan(filas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Controles que fallan, con su corrección y los equipos que fallan (de la evidencia)."""
    salida = []
    for f in filas:
        if f["cumple"] is not False:
            continue
        rem = REMEDIACIONES.get(f["verificacion"], Remediacion("manual", "—", "Sin guía aún."))
        m = re.match(r"fallan: (.+)", f["evidencia"])
        equipos = [e.strip() for e in m.group(1).split(",")] if m else list(f["equipos"])
        salida.append({**f, "remediacion": rem, "equipos_fallan": equipos})
    return salida


def _nodos(items: list[dict[str, Any]], grupo: str, validos: set[str]) -> list[str]:
    nodos = {e for i in items if i["remediacion"].grupo == grupo for e in i["equipos_fallan"]}
    return sorted(nodos & validos)


# --- Scripts bash (corren en la EC2 por SSM). Cada uno imprime RESPALDO= y REVERSION=. ---


def _encabezado(grupo: str, con_sot: bool = False) -> str:
    return (
        "set -eu\n"
        f"X={X}\n" + (_SOT_EC2 if con_sot else "") + "TS=$(date +%Y%m%d-%H%M%S)\n"
        f"R=/root/respaldo-lb-{grupo}-$TS; RB=/root/rollback-lb-{grupo}-$TS.sh\n"
        "mkdir -p $R; chmod 700 $R\n"
        'echo "RESPALDO=$R"\n'
    )


def script_firewalls(nodos: list[str]) -> str:
    n = " ".join(nodos)
    return (
        _encabezado("fw", con_sot=True) + f"for n in {n}; do\n"
        "  C=$X-$n\n"
        "  docker exec $C iptables-save > $R/$n.rules\n"
        "  docker exec $C sh -c 'for k in net.ipv4.conf.all.rp_filter "
        "net.ipv4.conf.all.accept_redirects net.ipv6.conf.all.disable_ipv6; do "
        'echo "$k = $(sysctl -n $k)"; done\' > $R/$n.sysctl\n'
        "  docker cp $SOT/fw/$n.rules $C:/etc/iptables.rules\n"
        "  docker exec $C sh -c 'iptables-restore < /etc/iptables.rules'\n"
        "  if [ -f $SOT/fw/sysctl-$n.conf ]; then\n"
        "    docker cp $SOT/fw/sysctl-$n.conf $C:/etc/sysctl-ne.conf\n"
        "    docker exec $C sysctl -q -p /etc/sysctl-ne.conf\n"
        "  fi\n"
        '  echo "  $n: política de la línea base aplicada"\n'
        "done\n"
        "cat > $RB <<EOF\n"
        "#!/bin/bash\n"
        "# Revierte la carga de línea base de firewalls ($TS) con el respaldo $R\n"
        "set -eu\n"
        f"for n in {n}; do\n"
        "  docker cp $R/\\$n.rules $X-\\$n:/tmp/rb.rules\n"
        "  docker exec $X-\\$n sh -c 'iptables-restore < /tmp/rb.rules'\n"
        "  docker cp $R/\\$n.sysctl $X-\\$n:/tmp/rb.sysctl\n"
        "  docker exec $X-\\$n sysctl -q -p /tmp/rb.sysctl\n"
        "done\n"
        "echo revertido\n"
        "EOF\n"
        'chmod 700 $RB; echo "REVERSION=$RB"\n'
    )


def script_frr(nodos: list[str]) -> str:
    n = " ".join(nodos)
    return (
        _encabezado("frr", con_sot=True)
        + "K=$(sed -n 's/^OSPF_KEY=//p' /etc/netenforcer/secretos.env)\n"
        f"for n in {n}; do\n"
        "  C=$X-$n\n"
        "  docker exec $C vtysh -c 'show running-config' "
        "| grep -v -E '^(Building configuration|Current configuration:)' > $R/$n.conf\n"
        "  chmod 600 $R/$n.conf\n"
        '  (umask 077; sed "s|\\${OSPF_KEY}|$K|g" $SOT/frr/$n.conf > /tmp/frr-$n.conf)\n'
        "  docker cp /tmp/frr-$n.conf $C:/etc/frr/frr.conf; rm -f /tmp/frr-$n.conf\n"
        "  docker exec $C chown frr:frr /etc/frr/frr.conf\n"
        "  docker exec $C python3 /usr/lib/frr/frr-reload.py --reload /etc/frr/frr.conf "
        "> /dev/null\n"
        '  echo "  $n: FRR de la SoT recargado"\n'
        "done\n"
        "cat > $RB <<EOF\n"
        "#!/bin/bash\n"
        "# Revierte la carga de FRR ($TS): vuelve a la configuración en ejecución respaldada\n"
        "set -eu\n"
        f"for n in {n}; do\n"
        "  docker cp $R/\\$n.conf $X-\\$n:/etc/frr/frr.conf\n"
        "  docker exec $X-\\$n chown frr:frr /etc/frr/frr.conf\n"
        "  docker exec $X-\\$n python3 /usr/lib/frr/frr-reload.py --reload /etc/frr/frr.conf "
        "> /dev/null\n"
        "done\n"
        "echo revertido\n"
        "EOF\n"
        'chmod 700 $RB; echo "REVERSION=$RB"\n'
    )


def script_syslog(nodos: list[str]) -> str:
    n = " ".join(nodos)
    return (
        _encabezado("syslog", con_sot=True) + "DEST=$(head -1 $SOT/syslog-remoto)\n"
        f"for n in {n}; do\n"
        "  docker exec $X-$n sh -c 'ps -o args | grep -m1 \"^syslogd\" || true' > $R/$n.args\n"
        '  docker exec $X-$n sh -c "pkill syslogd 2>/dev/null; syslogd -R $DEST -L"\n'
        '  echo "  $n: syslog → $DEST"\n'
        "done\n"
        "# Prueba activa: cada equipo envía un mensaje y se verifica que llegue al central.\n"
        "M=ne-prueba-$TS; sleep 1\n"
        f'for n in {n}; do docker exec $X-$n logger -t $M "prueba de reenvío R4"; done\n'
        "sleep 3\n"
        "L=$(grep -c $M /opt/netenforcer/lab/syslog/logs/messages 2>/dev/null || true)\n"
        f'echo "  prueba activa: ${{L:-0}} de {len(nodos)} equipos llegaron al syslog central"\n'
        "cat > $RB <<EOF\n"
        "#!/bin/bash\n"
        "# Revierte el reenvío de syslog ($TS) a los argumentos anteriores\n"
        f"for n in {n}; do\n"
        "  A=\\$(cat $R/\\$n.args)\n"
        '  docker exec $X-\\$n sh -c "pkill syslogd 2>/dev/null; \\${A:-true}"\n'
        "done\n"
        "echo revertido\n"
        "EOF\n"
        'chmod 700 $RB; echo "REVERSION=$RB"\n'
    )


def script_secretos() -> str:
    return (
        _encabezado("secretos") + "F=/etc/netenforcer/secretos.env\n"
        "stat -c '%a %U:%G' $F > $R/estado\n"
        "chown root:root $F; chmod 600 $F\n"
        'echo "  secretos.env: root:root 600"\n'
        "cat > $RB <<EOF\n"
        "#!/bin/bash\n"
        "set -eu\n"
        "read M D < $R/estado; chmod \\$M $F; chown \\$D $F; echo revertido\n"
        "EOF\n"
        'chmod 700 $RB; echo "REVERSION=$RB"\n'
    )


def script_dashboard() -> str:
    return (
        _encabezado("dashboard") + "H=/opt/netenforcer/dashboard/https-qa.sh\n"
        "D=/etc/systemd/system/netenforcer-dashboard.service.d\n"
        '[ -x $H ] || { echo "FALTA=$H (ver /root/rollback-https-boot.sh)"; exit 3; }\n'
        "cp -a /etc/nginx/sites-available/ne-dashboard $R/\n"
        "mkdir -p $D\n"
        "printf '[Service]\\nExecStartPost=%s\\n' $H > $D/https-qa.conf\n"
        "systemctl daemon-reload\n"
        "$H\n"
        "cat > $RB <<EOF\n"
        "#!/bin/bash\n"
        "set -eu\n"
        "cp -a $R/ne-dashboard /etc/nginx/sites-available/ne-dashboard\n"
        "nginx -t && systemctl reload nginx; echo revertido\n"
        "EOF\n"
        'chmod 700 $RB; echo "REVERSION=$RB"\n'
    )


def script_meraki_m4(red_id: str) -> str:
    return (
        _encabezado("m4") + "F=/etc/cron.d/netenforcer-meraki-eventos\n"
        "[ -f $F ] && cp -a $F $R/ || true\n"
        "[ -f /opt/netenforcer/meraki-eventos-syslog.py ] || "
        '{ echo "FALTA=/opt/netenforcer/meraki-eventos-syslog.py"; exit 3; }\n'
        "cat > $F <<'CRON'\n"
        "# Eventos de Meraki por API → syslog central (R4, M4 en QA sin túnel).\n"
        "2-59/5 * * * * root /usr/bin/python3 /opt/netenforcer/meraki-eventos-syslog.py "
        f"--red {red_id} >> /var/log/netenforcer/meraki-eventos.log 2>&1\n"
        "CRON\n"
        "chmod 644 $F\n"
        "cat > $RB <<EOF\n"
        "#!/bin/bash\n"
        "if [ -f $R/netenforcer-meraki-eventos ]; then cp -a $R/netenforcer-meraki-eventos $F; "
        "else rm -f $F; fi; echo revertido\n"
        "EOF\n"
        'chmod 700 $RB; echo "REVERSION=$RB"\n'
    )


GRUPOS_NODOS = {
    "firewalls": {"fw1", "fwa", "fwb"},
    "frr": {"r1", "r2", "r3", "r4", "fwa", "fwb"},
    "syslog": {"r1", "r2", "r3", "r4", "fwa", "fwb"},
}
TITULOS = {
    "firewalls": "Firewalls (iptables + sysctl)",
    "frr": "Routers FRR (OSPF, BGP)",
    "syslog": "Reenvío de syslog",
    "secretos": "Permisos de secretos",  # pragma: allowlist secret (etiqueta, no es un secreto)
    "dashboard": "Dashboard HTTPS + inicio de sesión",
    "meraki_m4": "Recolector de eventos de Meraki (cron)",
}


def scripts_para(items: list[dict[str, Any]], red_id: str) -> dict[str, str]:
    """Un script por grupo automático con los equipos que fallan (L1 sin equipos = todos)."""
    grupos = {i["remediacion"].grupo for i in items if i["remediacion"].automatica}
    salida: dict[str, str] = {}
    for g in sorted(grupos):
        if g in GRUPOS_NODOS:
            nodos = _nodos(items, g, GRUPOS_NODOS[g]) or sorted(GRUPOS_NODOS[g])
            salida[g] = {"firewalls": script_firewalls, "frr": script_frr}.get(g, script_syslog)(
                nodos
            )
        elif g == "secretos":
            salida[g] = script_secretos()
        elif g == "dashboard":
            salida[g] = script_dashboard()
        elif g == "meraki_m4":
            salida[g] = script_meraki_m4(red_id)
    return salida


def leer_resultado(salida: str) -> dict[str, str]:
    """Extrae RESPALDO=, REVERSION= y FALTA= de la salida de un script."""
    return dict(m.groups() for m in re.finditer(r"^(RESPALDO|REVERSION|FALTA)=(\S+)", salida, re.M))


def mostrar_plan(items: list[dict[str, Any]]) -> None:
    t = Table(title="Plan de carga de línea base (controles que fallan)")
    for col in ("ID", "Control", "Equipos", "Corrección", "Responsable en PRD"):
        t.add_column(col)
    for i in items:
        r = i["remediacion"]
        tipo = (
            f"🟢 automática en QA ({TITULOS[r.grupo]})"
            if r.automatica
            else "✋ manual (ver paquete PRD)"
        )
        t.add_row(i["id"], i["control"], ", ".join(i["equipos_fallan"]), tipo, r.responsable)
    consola.print(t)


BORRADORES = RAIZ / "Local_NoGit" / "R4" / "borradores"
BUZON = {
    "R1 (Constanza)": "Constanza_R1",
    "R2 (Cristian)": "Cristian_R2",
    "R3 (Isidora)": "Isidora_R3",
    "R4 (Giovanni)": "Giovanni_R4",
}


# Regla del equipo: cada sigla se desarrolla en su primera aparición (el glosario va al Informe).
SIGLAS = {
    "AWS": "Amazon Web Services",
    "CA": "Certificate Authority, autoridad certificadora",
    "EBS": "Elastic Block Store, discos de AWS",
    "FRR": "Free Range Routing, software de enrutamiento del lab",
    "HTTPS": "HTTP seguro, con cifrado TLS",
    "IAM": "Identity and Access Management, usuarios y permisos de AWS",
    "IKE": "Internet Key Exchange, negociación del túnel VPN",
    "MFA": "Multi-Factor Authentication, verificación en dos pasos",
    "OSPF": "Open Shortest Path First, enrutamiento interno",
    "BGP": "Border Gateway Protocol, enrutamiento con los proveedores",
    "RADIUS": "Remote Authentication Dial-In User Service, autenticación centralizada",
    "SG": "Security Group, firewall de la instancia en AWS",
    "SHA": "Secure Hash Algorithm",
    "SoT": "Source of Truth, fuente única de verdad",
    "SSH": "Secure Shell",
    "SSM": "Systems Manager, acceso remoto de AWS sin SSH",
    "GTSM": "Generalized TTL Security Mechanism, protección de sesiones BGP",
    "2FA": "autenticación de dos factores",
    "L3": "capa 3, firewall por direcciones IP",
    "MX": "equipo de seguridad Meraki del DC de AFP UNO",
    "VPN": "Virtual Private Network, red privada virtual",
}


def _siglas_en(texto: str) -> list[str]:
    return [s for s in SIGLAS if re.search(rf"(?<![\w-]){re.escape(s)}(?!\w)", texto)]


def borradores_por_rol(filas: list[dict[str, Any]], ahora: datetime | None = None) -> list[Path]:
    """Un borrador de mensaje por responsable con sus filas del paquete PRD (no se publica).

    El número del mensaje queda como N: se fija al revisarlo con Giovanni (/mensaje).
    """
    ahora = ahora or datetime.now()
    por_rol: dict[str, list[tuple[dict[str, Any], Remediacion]]] = {}
    for f in filas:
        r = REMEDIACIONES.get(f["verificacion"])
        if r and r.responsable in BUZON:
            por_rol.setdefault(r.responsable, []).append((f, r))
    BORRADORES.mkdir(parents=True, exist_ok=True)
    rutas = []
    for rol, items in por_rol.items():
        nombre = rol.split("(")[-1].rstrip(")")
        lineas = [
            "## Mensaje N — Línea base de seguridad: opciones para llevar a PRD",
            "",
            "| Campo | Valor |",
            "|-------|-------|",
            f"| **Fecha** | {ahora:%Y-%m-%d} |",
            "| **De** | Giovanni (R4) |",
            "| **Estado** | `nuevo` |",
            f"| **Asunto** | {len(items)} "
            f"{'control' if len(items) == 1 else 'controles'} de la línea base a tu cargo, "
            "ya probados en QA |",
            "",
            f"### Hola {nombre}",
            "",
            "En la sandbox (QA = Quality Assurance, ambiente de pruebas) apliqué y verifiqué la "
            "línea base de seguridad (normativa chilena para una AFP, Administradora de Fondos de "
            "Pensiones, y buenas prácticas internacionales). **En el lab (PRD = producción) no "
            "toqué nada.** Te dejo las opciones para tus equipos, para que las lleves al lab "
            "**cuando lo acordemos como equipo**.",
            "",
            "Antes de PRD hay una decisión común: si adoptamos la topología de QA (par de "
            "firewalls, núcleo con VRRP = Virtual Router Redundancy Protocol, respaldo entre "
            "routers, y el módulo AAA = Authentication, Authorization and Accounting detrás del "
            "núcleo) o adaptamos los cambios a la topología actual del lab.",
            "",
            "| ID | Control | Estado en QA | Qué hacer en PRD |",
            "|----|---------|--------------|------------------|",
        ]
        icono = {True: "✅", False: "❌", None: "⚪"}
        lineas += [
            f"| {f['id']} | {f['control']} | {icono[f['cumple']]} | {r.como.replace('|', '/')} |"
            for f, r in items
        ]
        lineas += [
            "",
            "### Cómo verificar y cómo revertir",
            "",
            "1. Antes y después del cambio: pre-auditoría en PRD (la corro con la consola R4 "
            "o la corremos juntos).",
            "2. Cada cambio deja un respaldo y un script de reversión; te ayudo a prepararlo.",
            "3. Si algo no te calza, lo conversamos antes de aplicar.",
            "",
        ]
        siglas = _siglas_en("\n".join(lineas))
        if siglas:
            lineas += ["**Siglas:** " + " · ".join(f"{s} = {SIGLAS[s]}" for s in siglas), ""]
        lineas += [
            "---",
            "",
            "*Fin del mensaje N.*",
            "",
        ]
        ruta = BORRADORES / f"{BUZON[rol]}_linea_base_PRD_{ahora:%Y-%m-%d}.md"
        ruta.write_text("\n".join(lineas), encoding="utf-8")
        rutas.append(ruta)
    return rutas


def paquete_prd(
    filas: list[dict[str, Any]],
    ctx: Contexto,
    aplicado: dict[str, dict[str, str]] | None = None,
    ahora: datetime | None = None,
) -> Path:
    """Paquete de cambio para PRD: todos los controles, con qué hacer, verificación y reversión."""
    ahora = ahora or datetime.now()
    aplicado = aplicado or {}
    PAQUETES.mkdir(parents=True, exist_ok=True)
    ruta = PAQUETES / f"PAQUETE_LINEA_BASE_{ahora:%Y-%m-%d_%H%M}.md"
    icono = {True: "✅", False: "❌", None: "⚪"}
    lineas = [
        f"# Paquete de cambio para PRD — línea base de seguridad ({ahora:%Y-%m-%d %H:%M})",
        "",
        f"Preparado por R4 (Giovanni) desde la consola R4. Estado medido en **{ctx.entorno}**. "
        "Documento interno (fuera de Git): sin secretos ni IP reales.",
        "",
        "**Cómo se usa:** cada responsable toma sus filas y las aplica en PRD durante el paso "
        "QA→PRD (`09_Planificacion/CHECKLIST_QA_A_PRD.md`), verifica con la pre-auditoría (consola "
        "R4, opción 4, entorno PRD) y deja la reversión a mano. En QA ya está aplicado y "
        "verificado lo marcado ✅. Las cargas automáticas de la consola también corren en PRD, "
        "solo con la palabra PRD.",
        "",
        "**Requisito previo (fase B del checklist):** PRD adopta la topología HA de QA (par "
        "fwa/fwb, núcleo r3/r4 con VRRP, BGP de borde y AAA detrás del núcleo). La línea base vive "
        "en la SoT de esa topología, que el arranque del lab toma de `SOT_FRR`:",
        "",
        "1. Llevar al lab el override `netenforcer-lab-boot.service.d/sot-ha.conf` "
        "(`Environment=SOT_FRR=/opt/netenforcer/lab/propuesta_ha/frr`). **Sin él, el despliegue "
        f"usa `{SOT_FRR_POR_DEFECTO}`** y fw1 arranca con la política de respaldo, sin la línea "
        "base (ver `07_Pruebas/Linea_Base_Seguridad/fw1/PERSISTENCIA.md`).",
        "2. Confirmar que existe `${SOT_FW}/fw1.rules` y reiniciar una vez: FW-01 a FW-07 en "
        "`cumple`.",
        "3. Llevar también `pipeline-candado.conf` y `pipeline-con-candado.sh` (candado del "
        "pipeline), `https-qa.sh` con su override del dashboard, y el firewall de host de la EC2 "
        "(`netenforcer-host-fw`, EC2-09).",
        "",
        "| ID | Control | Nivel | Estado en QA | Responsable en PRD | Qué hacer en PRD |",
        "|---|---|---|---|---|---|",
    ]
    for f in filas:
        r = REMEDIACIONES.get(f["verificacion"], Remediacion("manual", "—", "Sin guía aún."))
        lineas.append(
            f"| {f['id']} | {f['control']} | {f['nivel']} | {icono[f['cumple']]} | "
            f"{r.responsable} | {r.como} |"
        )
    lineas += [
        "",
        "## Cómo se aplicó en QA (para repetirlo en PRD)",
        "",
        f"- Fuente de la línea base: `{SOT}` en la EC2 de QA (SoT de QA, rama `qa/sot`); la "
        "consola la lee en cada EC2 desde `SOT_FRR` del servicio `netenforcer-lab-boot`.",
        "- Firewalls: `docker cp <equipo>.rules` → `iptables-restore`; `sysctl -p` con "
        "`sysctl-<equipo>.conf`.",
        "- FRR: la clave OSPF se inyecta desde `/etc/netenforcer/secretos.env` (nunca en Git) y "
        "se recarga con `frr-reload.py --reload`, sin reiniciar el router.",
        "- Dashboard: `https-qa.sh` + override `netenforcer-dashboard.service.d/https-qa.conf` "
        "(sin él, `bind-dashboard.sh` deja nginx solo en HTTP en cada arranque).",
        "- Cada carga dejó un respaldo `/root/respaldo-lb-<grupo>-<fecha>` y su reversión "
        "`/root/rollback-lb-<grupo>-<fecha>.sh`.",
        "",
        "## Verificación",
        "",
        "Antes y después del cambio en PRD: consola R4, opción 4 (pre-auditoría) en entorno PRD. "
        "El resultado esperado es el mismo de QA.",
    ]
    if aplicado:
        lineas += ["", "## Cargas hechas en QA en esta corrida", ""]
        for g, res in aplicado.items():
            lineas.append(
                f"- {TITULOS.get(g, g)}: respaldo `{res.get('RESPALDO', '—')}` · "
                f"reversión `{res.get('REVERSION', '—')}`"
            )
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta
