"""Reglas de la línea base de seguridad: convierten los datos recolectados en hallazgos.

Cada regla indica severidad, evidencia, recomendación y sus referencias:
CIS Controls v8.1, NIST CSF 2.0, ISO/IEC 27002:2022 y la normativa chilena aplicable.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import replace
from datetime import date, datetime, timezone
from typing import Any

from .modelo import L21459, L21663, L21719, NCG278, Hallazgo

PUERTOS_ADMIN = {22, 23, 2375, 2376, 3306, 3389, 5432, 6379, 8000, 9200}
# Usuarios IAM adicionales de una persona (acuerdo del equipo: «Cursor» lo usa solo Cristian,
# además de su usuario propio). Ya no es compartido, pero sigue siendo una segunda identidad.
USUARIOS_ADICIONALES = {"cursor": "Cristian"}
DEBILES_IPSEC = re.compile(r"\b(des|3des|md5|sha1|group1|group2|group5)\b", re.IGNORECASE)
# Máximo de firmware por modelo (Meraki, "Product Firmware Version Restrictions").
MAX_FIRMWARE_MX = {"MX100": "MX 18.1"}
# Fin de soporte por modelo (Meraki, "End-of-Life Products and Dates"), revisado el 2026-10-27.
FIN_SOPORTE = {"MX100": "2027-02-01", "MR42": "2026-07-21", "MS120-24": "2030-03-28"}


def _nv(id_: str, comp: str, equipo: str, titulo: str, motivo: Any) -> Hallazgo:
    return Hallazgo(
        id_, comp, equipo, titulo, "no_verificable", "Info", f"No verificable: {motivo}"
    )


def _ok(id_: str, comp: str, equipo: str, titulo: str, evidencia: str, **refs) -> Hallazgo:
    return Hallazgo(id_, comp, equipo, titulo, "cumple", "Info", evidencia, **refs)


def _falla(id_, comp, equipo, titulo, sev, evidencia, recomendacion, **refs) -> Hallazgo:
    return Hallazgo(id_, comp, equipo, titulo, "falla", sev, evidencia, recomendacion, **refs)


def _info(id_: str, comp: str, equipo: str, titulo: str, evidencia: str) -> Hallazgo:
    return Hallazgo(id_, comp, equipo, titulo, "info", "Info", evidencia)


def _expuesto(local: str) -> bool:
    host = local.rsplit(":", 1)[0].strip("[]")
    host = host.split("%", 1)[0]
    return host not in ("127.0.0.1", "::1", "localhost") and not host.startswith("127.")


def _puerto(local: str) -> int | None:
    try:
        return int(local.rsplit(":", 1)[1])
    except (IndexError, ValueError):
        return None


# ======================================================================= EC2


def reglas_ec2(datos: dict, entorno: str) -> list[Hallazgo]:
    equipo = f"EC2 {entorno}"
    if "no_verificable" in datos:
        return [
            _nv("EC2-00", "ec2", equipo, "Servidor EC2 y contenedores", datos["no_verificable"])
        ]
    h = datos["host"]
    nombre = datos.get("meta", {}).get("instancia", {}).get("nombre", h.get("hostname", ""))
    equipo = f"EC2 {entorno} ({nombre})"
    out: list[Hallazgo] = [
        _info(
            "EC2-INV",
            "ec2",
            equipo,
            "Inventario del servidor",
            f"SO: {h.get('so')} · kernel {h.get('kernel')} · Docker {datos.get('docker_version')}"
            f" · agente SSM {h.get('ssm_agent') or '?'} · usuarios sudo: "
            f"{', '.join(h.get('usuarios_sudo', [])) or 'ninguno'}",
        )
    ]
    ref_parches = dict(cis="7.3", nist="PR.PS-02", iso="8.8", legal=[NCG278, L21663])
    n = h.get("parches_seguridad")
    if n is None:
        out.append(_nv("EC2-01", "ec2", equipo, "Parches de seguridad", "apt no disponible"))
    elif n > 0:
        out.append(
            _falla(
                "EC2-01",
                "ec2",
                equipo,
                "Parches de seguridad pendientes",
                "Alta",
                f"{n} parches de seguridad pendientes ({h.get('paquetes_pendientes')} "
                "actualizaciones en total, según la última lista de apt).",
                "Aplicar `apt update && apt upgrade` en una ventana avisada y reiniciar si "
                "corresponde.",
                **ref_parches,
            )
        )
    else:
        out.append(
            _ok(
                "EC2-01",
                "ec2",
                equipo,
                "Parches de seguridad",
                "Sin parches pendientes.",
                **ref_parches,
            )
        )

    if not h.get("actualizaciones_automaticas"):
        out.append(
            _falla(
                "EC2-02",
                "ec2",
                equipo,
                "Actualizaciones automáticas de seguridad desactivadas",
                "Media",
                "unattended-upgrades no está activo.",
                "Instalar y activar unattended-upgrades solo para el origen -security.",
                cis="7.3",
                nist="PR.PS-02",
                iso="8.8",
            )
        )

    ref_ssh = dict(cis="4.1, 5.2", nist="PR.AA-01", iso="8.5", legal=[NCG278])
    # Ubuntu 24.04 activa SSH por socket: el servicio figura detenido pero el puerto 22 escucha.
    ssh_22 = any(_expuesto(p["local"]) and _puerto(p["local"]) == 22 for p in h.get("puertos", []))
    cfg = h.get("ssh_config", {})
    if not h.get("ssh_activo") and not ssh_22:
        out.append(
            _ok(
                "EC2-03",
                "ec2",
                equipo,
                "Acceso SSH",
                "SSH desactivado; acceso solo por SSM.",
                **ref_ssh,
            )
        )
    elif not cfg:
        out.append(
            _falla(
                "EC2-03",
                "ec2",
                equipo,
                "SSH escuchando en el puerto 22 con configuración no verificable",
                "Alta",
                "El puerto 22 escucha en todas las interfaces (activación por socket) aunque el "
                "acceso se hace por SSM; no se pudo leer la configuración de sshd.",
                "Si no se usa: `systemctl disable --now ssh.socket ssh` y cerrar el 22 en el "
                "grupo de seguridad (ver AWS-01). Si se usa: sin root ni contraseñas.",
                **ref_ssh,
            )
        )
    else:
        malos = []
        if cfg.get("permitrootlogin") == "yes":
            malos.append("PermitRootLogin yes")
        if cfg.get("passwordauthentication") == "yes":
            malos.append("PasswordAuthentication yes")
        if malos:
            out.append(
                _falla(
                    "EC2-03",
                    "ec2",
                    equipo,
                    "SSH permite root o contraseñas",
                    "Alta",
                    "sshd: " + ", ".join(malos),
                    "PermitRootLogin no y PasswordAuthentication no; o desactivar SSH y usar solo "
                    "SSM.",
                    **ref_ssh,
                )
            )
        else:
            out.append(
                _ok(
                    "EC2-03",
                    "ec2",
                    equipo,
                    "Acceso SSH",
                    "SSH sin root ni contraseñas"
                    + (
                        " (escucha en el 22 por socket; si no se usa, desactivarlo y cerrar el "
                        "puerto: ver EC2-05 y AWS-01)."
                        if ssh_22
                        else "."
                    ),
                    **ref_ssh,
                )
            )

    ne = h.get("netenforcer", {})
    ref_tls = dict(cis="3.10", nist="PR.DS-02", iso="8.24", legal=[L21719, NCG278])
    if ne.get("nginx_instalado") and ne.get("nginx_escucha_80") and not ne.get("nginx_tls"):
        out.append(
            _falla(
                "EC2-04",
                "ec2",
                equipo,
                "Dashboard publicado por HTTP sin cifrar",
                "Alta",
                "nginx escucha en el puerto 80 sin certificado TLS: credenciales y datos viajan "
                "en claro.",
                "Publicar por HTTPS (443) con certificado y redirigir 80 → 443; restringir el "
                "origen.",
                **ref_tls,
            )
        )
    elif ne.get("nginx_tls"):
        out.append(
            _ok(
                "EC2-04",
                "ec2",
                equipo,
                "Dashboard con TLS",
                "nginx con certificado TLS.",
                **ref_tls,
            )
        )

    if ne.get("nginx_tls"):
        out.append(regla_certificado_noc(ne.get("nginx_cert"), equipo))
    out.extend(reglas_dashboard(ne.get("api_acciones_sin_sesion"), equipo))
    out.extend(
        reglas_noc_cuentas(
            ne.get("noc_usuarios"), equipo, por_rol=bool(ne.get("noc_step_up_por_rol"))
        )
    )
    out.extend(reglas_acceso(h.get("acceso_lab"), equipo))

    # Un hallazgo por puerto (EC2-05-tcp22): así un riesgo aceptado cubre solo ese puerto y uno
    # nuevo aparece como falla aparte, en vez de quedar tapado dentro de una lista.
    expuestos: dict[tuple[str, int | None], set[str]] = {}
    for p in h.get("puertos", []):
        puerto = _puerto(p["local"])
        if not _expuesto(p["local"]) or puerto in (80, 443):
            continue
        # udp/68: cliente DHCP de la propia EC2 (normal, no es un servicio)
        if p["proto"] == "udp" and puerto == 68:
            continue
        expuestos.setdefault((p["proto"], puerto), set()).add(p.get("proceso") or "?")
    ref_srv = dict(cis="4.8", nist="PR.PS-01", iso="8.20")
    for (proto, puerto), procesos in sorted(
        expuestos.items(), key=lambda x: (x[0][0], x[0][1] or 0)
    ):
        # IKE/NAT-T del túnel con el MX (strongSwan): es el servicio, no un riesgo. Solo si lo
        # atiende charon; cualquier otro proceso en esos puertos sigue siendo falla.
        if proto == "udp" and puerto in (500, 4500) and procesos <= IPSEC_PROCESOS:
            out.append(
                _ok(
                    f"EC2-05-{proto}{puerto}",
                    "ec2",
                    equipo,
                    "Servicio expuesto esperado (IPsec)",
                    f"{proto}/{puerto} ({', '.join(sorted(procesos))}): túnel IPsec con el MX; "
                    "el origen lo limita el grupo de seguridad (AWS-01).",
                    **ref_srv,
                )
            )
            continue
        out.append(
            _falla(
                f"EC2-05-{proto}{puerto}",
                "ec2",
                equipo,
                "Servicio escuchando en todas las interfaces",
                "Media",
                f"Abierto fuera de localhost: {proto}/{puerto} ({', '.join(sorted(procesos))})",
                "Cerrar o ligar a 127.0.0.1 lo que no deba ser público (el grupo de seguridad es "
                "la segunda barrera, no la única).",
                **ref_srv,
            )
        )
    if not expuestos:
        out.append(
            _ok(
                "EC2-05",
                "ec2",
                equipo,
                "Servicios expuestos",
                "Solo 80/443 fuera de localhost.",
                **ref_srv,
            )
        )

    ref_env = dict(cis="3.3", nist="PR.DS-01", iso="5.17", legal=[L21719])
    if ne.get("env_existe"):
        if ne.get("env_modo") in ("600", "400"):
            out.append(
                _ok(
                    "EC2-06",
                    "ec2",
                    equipo,
                    "Permisos de .env",
                    f"Modo {ne['env_modo']}.",
                    **ref_env,
                )
            )
        else:
            out.append(
                _falla(
                    "EC2-06",
                    "ec2",
                    equipo,
                    "Archivo .env con secretos legible por otros usuarios",
                    "Alta",
                    f"/opt/netenforcer/app/.env con modo {ne.get('env_modo')}.",
                    "chmod 600 /opt/netenforcer/app/.env (dueño: el usuario del servicio).",
                    **ref_env,
                )
            )

    ref_ntp = dict(cis="8.4", nist="PR.PS-04", iso="8.17", legal=[L21459, L21663])
    if h.get("hora_sincronizada"):
        out.append(
            _ok("EC2-07", "ec2", equipo, "Hora sincronizada", "NTP sincronizado.", **ref_ntp)
        )
    else:
        out.append(
            _falla(
                "EC2-07",
                "ec2",
                equipo,
                "Hora no sincronizada",
                "Alta",
                "timedatectl informa NTPSynchronized=no.",
                "Activar chrony o systemd-timesyncd con el servicio de hora de Amazon "
                "(169.254.169.123).",
                **ref_ntp,
            )
        )

    if not h.get("auditd_activo"):
        out.append(
            _falla(
                "EC2-08",
                "ec2",
                equipo,
                "Sin auditoría del sistema (auditd)",
                "Media",
                "auditd no está activo: no queda registro de quién ejecutó qué como root.",
                "Instalar auditd con reglas para sudo, docker y cambios en /etc.",
                cis="8.2, 8.5",
                nist="DE.CM-03",
                iso="8.15",
                legal=[NCG278, L21459],
            )
        )

    ufw = (h.get("ufw") or "").lower()
    if "active" not in ufw.replace("inactive", "") and "-P INPUT ACCEPT" in (
        h.get("iptables_input_policy") or ""
    ):
        out.append(
            _falla(
                "EC2-09",
                "ec2",
                equipo,
                "Sin firewall en el servidor",
                "Media",
                f"ufw: '{h.get('ufw') or 'no instalado'}'; política INPUT de iptables: ACCEPT.",
                "Activar un firewall de host que permita solo lo necesario (defensa en "
                "profundidad).",
                cis="4.4",
                nist="PR.IR-01",
                iso="8.20",
            )
        )

    todos = datos.get("contenedores", {}).get("lista", [])
    # Recolector v3 o anterior no informa "estado": solo listaba los que corrían.
    lista = [c for c in todos if c.get("estado", "running") == "running"]
    out.extend(reglas_contenedores_detenidos(todos, equipo))
    out.extend(reglas_ip_datos(datos.get("contenedores", {}), equipo))
    # Un hallazgo por contenedor (EC2-10-r1), por la misma razón que EC2-05.
    for nodo in sorted(c["nodo"] for c in lista if c.get("privilegiado")):
        out.append(
            _falla(
                f"EC2-10-{nodo}",
                "ec2",
                equipo,
                "Contenedor con privilegios completos",
                "Media",
                f"{nodo} corre con --privileged.",
                "Containerlab lo requiere en algunos nodos: documentar la justificación y "
                "quitarlo donde no haga falta (por ejemplo, en los hosts de prueba).",
                cis="4.1",
                nist="PR.PS-01",
                iso="8.2",
            )
        )
    sock = [c["nodo"] for c in lista if c.get("docker_sock")]
    if sock:
        out.append(
            _falla(
                "EC2-11",
                "ec2",
                equipo,
                "Contenedor con acceso al socket de Docker",
                "Alta",
                "Montan /var/run/docker.sock: " + ", ".join(sock),
                "Quitar el montaje: equivale a dar control total del servidor al contenedor.",
                cis="4.1",
                nist="PR.AA-05",
                iso="8.2",
            )
        )
    latest = sorted(
        {c["imagen"] for c in lista if ":" not in c["imagen"] or c["imagen"].endswith(":latest")}
    )
    if latest:
        out.append(
            _falla(
                "EC2-12",
                "ec2",
                equipo,
                "Imágenes sin versión fija (latest)",
                "Media",
                "Imágenes: " + ", ".join(latest),
                "Fijar una versión concreta en lab.clab.yml para que el lab sea reproducible y "
                "auditable.",
                cis="2.2, 16.4",
                nist="ID.AM-02",
                iso="8.19",
            )
        )
    for c in lista:
        out.extend(reglas_contenedor(c))
    return out


# Servicios de seguridad que deben estar siempre arriba en el lab (AAA y registro central).
SERVICIOS_SEGURIDAD = ("radius", "syslog")


def reglas_ip_datos(contenedores: dict, equipo: str) -> list[Hallazgo]:
    """EC2-15: cada interfaz declarada en netns-addr.conf tiene su IP en el contenedor.

    Sugerido por R1 (Mensaje 54, 02/11): tras un reinicio, el tramo fw1 ↔ RADIUS quedó sin IP y
    ninguna regla lo veía (las de FW y RAD revisan configuración, no conectividad).
    """
    declaradas = contenedores.get("netns_addr")
    if declaradas is None:
        return []  # recolector anterior a la v5 o archivo ausente: no se evalúa
    por_nodo = {c["nodo"]: c for c in contenedores.get("lista", [])}
    ref = dict(cis="12.2", nist="PR.IR-01", iso="8.20", legal=[NCG278])
    out: list[Hallazgo] = []
    for nodo, interfaz, direccion in declaradas:
        c = por_nodo.get(nodo)
        if c is None or c.get("estado", "running") != "running" or "ipv4" not in c:
            continue  # ausente o detenido: lo informa EC2-13
        if direccion in (c.get("ipv4") or {}).get(interfaz, []):
            continue
        out.append(
            _falla(
                f"EC2-15-{nodo}-{interfaz}",
                "ec2",
                equipo,
                "Interfaz de datos sin la IP declarada",
                "Media",
                f"{nodo} {interfaz} no tiene {direccion} (netns-addr.conf); tiene: "
                + (", ".join((c.get("ipv4") or {}).get(interfaz, [])) or "ninguna"),
                "Aplicar la IP desde la EC2 (nsenter) y corregir el arranque para que la "
                "vuelva a poner tras recrear el enlace.",
                **ref,
            )
        )
    if declaradas and not out:
        out.append(
            _ok(
                "EC2-15",
                "ec2",
                equipo,
                "Interfaces de datos con su IP",
                f"Las {len(declaradas)} interfaces de netns-addr.conf tienen su IP.",
                **ref,
            )
        )
    return out


def reglas_contenedores_detenidos(lista: list[dict], equipo: str) -> list[Hallazgo]:
    """EC2-13: nodos del lab detenidos o servicios de seguridad ausentes.

    Un contenedor detenido no se puede revisar por dentro: sin este control, sus reglas
    (RAD-*, SYS-*, FRR-*) simplemente no aparecerían en el informe.
    """
    if not lista:
        return []
    ref = dict(cis="8.2", nist="DE.CM-01", iso="8.16", legal=[NCG278, L21663])
    out: list[Hallazgo] = []
    for c in sorted(lista, key=lambda c: c["nodo"]):
        estado = c.get("estado", "running")
        if estado == "running" or not c.get("del_lab", True):
            continue
        seguridad = c.get("tipo") in SERVICIOS_SEGURIDAD
        out.append(
            _falla(
                f"EC2-13-{c['nodo']}",
                c.get("tipo") if seguridad else "ec2",
                equipo,
                "Servicio de seguridad detenido" if seguridad else "Nodo del lab detenido",
                "Alta" if seguridad else "Media",
                f"{c['nodo']} en estado '{estado}': sus controles no se pudieron revisar.",
                "Revisar `docker logs` del contenedor, corregir la causa y levantarlo; luego "
                "repetir la auditoría.",
                **ref,
            )
        )
    for tipo in SERVICIOS_SEGURIDAD:
        if not any(c.get("tipo") == tipo for c in lista):
            out.append(
                _falla(
                    f"EC2-13-{tipo}",
                    tipo,
                    equipo,
                    "Servicio de seguridad ausente",
                    "Alta",
                    f"No hay contenedor de {tipo} en el servidor.",
                    "Desplegar el servicio con la topología del lab y repetir la auditoría.",
                    **ref,
                )
            )
    return out


# El proyecto declara que el drift es un cambio de una persona AUTORIZADA, con su cuenta, fuera
# del control de cambios (Preinforme etapa 2, 1.2–1.3): para atribuirlo, todo acceso a un equipo
# del lab debe pasar por el login RADIUS (ne-acceso, PR #171) y dejar usuario en el syslog.
REF_ACCESO = dict(
    cis="5.3, 6.7, 8.5",
    nist="PR.AA-01, PR.AA-05, DE.CM-03",
    iso="5.16, 8.5, 8.15",
    legal=[NCG278, L21663, L21459],
)
# Cuentas que no identifican a una persona (se atribuye a la cuenta, no a quién la usó).
CUENTA_GENERICA = re.compile(
    r"^(operador\d*|operator\d*|admin\d*|administrador\d*|usuario\d*|user\d*|test\w*|prueba\w*|"
    r"demo\w*|guest|invitado|root|lab\d*)$",
    re.IGNORECASE,
)


def reglas_acceso(acc: dict | None, equipo: str) -> list[Hallazgo]:
    """AAA-01..03: login RADIUS instalado, CLI web por el login y uso real con usuario."""
    titulo1, titulo2, titulo3 = (
        "Login RADIUS para entrar a los equipos (ne-acceso)",
        "CLI web entra por el login RADIUS",
        "Cambios en los equipos con usuario identificado",
    )
    if acc is None:
        motivo = "sin datos de acceso (recolector v<6)"
        return [
            _nv("AAA-01", "ec2", equipo, titulo1, motivo),
            _nv("AAA-02", "ec2", equipo, titulo2, motivo),
            _nv("AAA-03", "ec2", equipo, titulo3, motivo),
        ]
    out: list[Hallazgo] = []
    if acc.get("ne_acceso"):
        extra = "" if acc.get("ne_acceso_sh") else " Sin modo --sh (la consola R4 no puede usarlo)."
        out.append(
            _ok("AAA-01", "ec2", equipo, titulo1, "ne-acceso instalado." + extra, **REF_ACCESO)
        )
    else:
        out.append(
            _falla(
                "AAA-01",
                "ec2",
                equipo,
                titulo1,
                "Alta",
                "No está /usr/local/bin/ne-acceso: se entra a los equipos sin autenticación "
                "propia y el cambio no queda atribuido a una persona.",
                "Instalar el login RADIUS (install-login-radius-ec2.sh) y entrar a los equipos "
                "solo con ne-acceso y un usuario personal.",
                **REF_ACCESO,
            )
        )
    if not acc.get("cli_web"):
        out.append(_info("AAA-02", "ec2", equipo, titulo2, "La CLI web no está instalada."))
    elif acc.get("cli_web_por_login"):
        out.append(
            _ok(
                "AAA-02",
                "ec2",
                equipo,
                titulo2,
                "Cada consola de la CLI web abre el login RADIUS.",
                **REF_ACCESO,
            )
        )
    else:
        out.append(
            _falla(
                "AAA-02",
                "ec2",
                equipo,
                titulo2,
                "Alta",
                "La CLI web abre los equipos con docker exec directo, sin login.",
                "Reinstalar la CLI web con install-cli-web-ec2.sh (cada ttyd entra por "
                "ne-auth-vtysh.sh).",
                **REF_ACCESO,
            )
        )
    equipos = acc.get("equipos") or {}
    if not acc.get("syslog_existe"):
        out.append(_nv("AAA-03", "ec2", equipo, titulo3, "no está el syslog del host"))
    elif not equipos:
        out.append(
            _falla(
                "AAA-03",
                "ec2",
                equipo,
                titulo3,
                "Media",
                "Ningún inicio de sesión por ne-acceso en las últimas "
                f"{acc.get('lineas_revisadas')} líneas del syslog: los cambios en los equipos no "
                "tienen usuario.",
                "Entrar a los equipos solo con ne-acceso (consola, CLI web y pruebas de drift de "
                "la consola R4) y dejar docker exec para la administración de la plataforma.",
                **REF_ACCESO,
            )
        )
    else:
        detalle = "; ".join(
            f"{eq}: {d['logins']} login(s), {d['cambios']} línea(s) cambiada(s) "
            f"[{', '.join(d['usuarios'])}]"
            for eq, d in sorted(equipos.items())
        )
        out.append(
            _ok(
                "AAA-03",
                "ec2",
                equipo,
                titulo3,
                f"Con login por ne-acceso en {len(equipos)} equipo(s): {detalle}.",
                **REF_ACCESO,
            )
        )
    return out


def regla_certificado_noc(cert: dict | None, equipo: str) -> Hallazgo:
    """DSH-06: el NOC presenta un certificado de una CA reconocida, no uno autofirmado.

    Con uno autofirmado el navegador marca «No es seguro» y el operador no puede comprobar que
    habla con el NOC verdadero (suplantación o intermediario). Hasta el 05/11 la auditoría solo
    revisaba que hubiera TLS (EC2-04), y el autofirmado pasaba como cumplido.
    """
    titulo = "Certificado del NOC emitido por una CA reconocida"
    ref = dict(cis="3.10", nist="PR.DS-02", iso="8.24", legal=[L21719, NCG278])
    if cert is None:
        return _nv(
            "DSH-06", "dashboard", equipo, titulo, "sin datos del certificado (recolector v<8)"
        )
    if not cert or cert.get("error"):
        return _nv("DSH-06", "dashboard", equipo, titulo, "no se pudo leer el certificado de nginx")
    if cert.get("autofirmado"):
        return _falla(
            "DSH-06",
            "dashboard",
            equipo,
            "Certificado del NOC autofirmado",
            "Media",
            "El certificado que publica nginx lo firma el propio servidor (emisor = sujeto): el "
            "navegador muestra «No es seguro» y no se puede verificar que el NOC sea el verdadero.",
            "Certificado de una CA reconocida para un nombre del NOC: por ejemplo, un subdominio "
            "gratuito (DuckDNS) que apunte a la IP elástica y Let's Encrypt con certbot "
            "(validación HTTP-01 por el puerto 80 y renovación automática). https-noc.sh lo usa "
            "si existe.",
            **ref,
        )
    return _ok(
        "DSH-06",
        "dashboard",
        equipo,
        titulo,
        f"Emitido por {cert.get('emisor') or '—'} · vence {cert.get('vence') or '—'}.",
        **ref,
    )


def reglas_dashboard(sondas: dict | None, equipo: str) -> list[Hallazgo]:
    """DSH-01: las acciones del NOC (Actualizar SoT, Rollback) exigen sesión en la propia API.

    Política acordada (R4, 30-10): Actualizar SoT solo el rol administrador, con MFA al entrar,
    aprobación de la solicitud del NOC con bitácora y MFA de nuevo antes de aplicar. La sonda
    verifica lo automatizable (que la API no acepte la acción sin sesión); el resto del flujo se
    revisa a mano en la auditoría.
    """
    ref = dict(cis="6.5, 6.8", nist="PR.AA-03, PR.AA-05", iso="5.15, 8.5", legal=[NCG278, L21663])
    titulo = "Acciones del NOC con sesión, rol administrador y MFA"
    if not sondas:
        return [
            _nv("DSH-01", "dashboard", equipo, titulo, "sin datos de la sonda (recolector v<3)")
        ]
    abiertas = [a for a, c in sondas.items() if c in (200, 400, 404, 422)]
    if not abiertas and not all(c in (401, 403) for c in sondas.values()):
        # None = la API no respondió; 503 = la base de usuarios no responde: no se puede afirmar.
        return [
            _nv(
                "DSH-01",
                "dashboard",
                equipo,
                titulo,
                "la API del NOC no dio una respuesta concluyente: "
                + ", ".join(f"{a} → {c}" for a, c in sorted(sondas.items())),
            )
        ]
    if abiertas:
        return [
            _falla(
                "DSH-01",
                "dashboard",
                equipo,
                "La API acepta Actualizar SoT o Rollback sin sesión",
                "Alta",
                "Llamadas directas a la API (sin nginx), sin sesión: "
                + ", ".join(f"{a} → HTTP {sondas[a]}" for a in sorted(abiertas))
                + ". El operador lo escribe el usuario en el formulario: el expediente no acredita "
                "quién hizo la acción.",
                "Sesión en la API (no solo auth_basic de nginx), con el operador tomado de la "
                "sesión. Actualizar SoT solo para el rol administrador: MFA al entrar, aviso de "
                "la solicitud pendiente del NOC, aprobación con bitácora y MFA de nuevo antes de "
                "aplicar (el drift desaparece en la siguiente corrida del pipeline).",
                **ref,
            )
        ]
    return [
        _ok(
            "DSH-01",
            "dashboard",
            equipo,
            titulo,
            "La API rechaza sin sesión: "
            + ", ".join(f"{a} → HTTP {c}" for a, c in sorted(sondas.items()))
            + ". Revisar a mano el rol administrador y el doble MFA.",
            **ref,
        )
    ]


def reglas_noc_cuentas(noc: dict | None, equipo: str, por_rol: bool = False) -> list[Hallazgo]:
    """DSH-02 a DSH-05: cuentas del NOC (tabla auth_users de db-sot, recolector v7).

    Un hallazgo por cuenta (DSH-02-admin): así un riesgo aceptado cubre solo esa cuenta y una
    nueva aparece como falla aparte. Las cuentas de la prueba de roles (gio.*) no cuentan.
    ``por_rol`` (recolector v9): el NOC instalado pide el segundo MFA a todo administrador por
    su rol (PR #194), así que la marca ``sot_step_up`` de cada cuenta ya no hace falta.
    """
    titulos = {
        "DSH-02": "Cuentas del NOC personales (sin cuentas genéricas)",
        "DSH-03": "Cuentas del NOC con MFA",
        "DSH-04": "Administradores del NOC con segundo MFA para Actualizar SoT",
        "DSH-05": "Cuentas del NOC sin uso",
    }
    if not noc or not noc.get("ok"):
        motivo = (noc or {}).get("error") or "sin datos de cuentas del NOC (recolector v<7)"
        return [_nv(i, "dashboard", equipo, t, motivo) for i, t in titulos.items()]
    activas = [
        u
        for u in noc.get("usuarios") or []
        if u.get("activa") and not str(u.get("usuario", "")).startswith("gio.")
    ]
    out: list[Hallazgo] = []

    def por_cuenta(id_: str, cuentas: list[dict], sev: str, texto: str, reco: str, ok: str):
        for u in cuentas:
            nombre = u["usuario"]
            out.append(
                _falla(
                    f"{id_}-{nombre}",
                    "dashboard",
                    equipo,
                    titulos[id_],
                    sev,
                    f"Cuenta «{nombre}» (rol {u.get('rol')}): {texto}",
                    reco,
                    **REF_ACCESO,
                )
            )
        if not cuentas:
            out.append(_ok(id_, "dashboard", equipo, titulos[id_], ok, **REF_ACCESO))

    por_cuenta(
        "DSH-02",
        [u for u in activas if CUENTA_GENERICA.match(str(u["usuario"]))],
        "Media",
        "genérica y activa. El NOC atribuye la acción a la cuenta, no a la persona.",
        "Desactivarla o asignarla a una persona; mientras exista, riesgo aceptado con plazo.",
        f"{len(activas)} cuenta(s) activa(s), ninguna genérica.",
    )
    por_cuenta(
        "DSH-03",
        [u for u in activas if not u.get("mfa")],
        "Media",
        "activa sin MFA registrado (nunca completó el primer ingreso con MFA).",
        "Registrar el MFA en el primer ingreso o desactivar la cuenta.",
        "Todas las cuentas activas tienen MFA.",
    )
    admins = [u for u in activas if u.get("rol") == "admin"]
    if por_rol:
        out.append(
            _ok(
                "DSH-04",
                "dashboard",
                equipo,
                titulos["DSH-04"],
                f"{len(admins)} administrador(es): el NOC pide el segundo MFA por rol "
                "(needs_step_up, PR #194).",
                **REF_ACCESO,
            )
        )
    elif any(u.get("segundo_mfa") is None for u in admins):
        out.append(
            _nv("DSH-04", "dashboard", equipo, titulos["DSH-04"], "base sin sot_step_up (PR #170)")
        )
    else:
        por_cuenta(
            "DSH-04",
            [u for u in admins if not u.get("segundo_mfa")],
            "Media",
            "administrador sin segundo MFA al Actualizar SoT (sot_step_up = false).",
            "Activar sot_step_up a todo administrador que pueda Actualizar SoT (lo asigna R3 "
            "por SQL; acordarlo con R4).",
            f"{len(admins)} administrador(es), todos con segundo MFA.",
        )
    por_cuenta(
        "DSH-05",
        [u for u in activas if not u.get("ultimo_ingreso")],
        "Baja",
        "activa y nunca ha entrado.",
        "Desactivar las cuentas sin uso (CIS 5.3).",
        "Todas las cuentas activas tienen uso.",
    )
    return out


def reglas_contenedor(c: dict) -> list[Hallazgo]:
    tipo = c.get("tipo")
    det = c.get("detalle", {})
    if tipo == "frr":
        if str(c["nodo"]).startswith("isp"):
            # Proveedores simulados (BGP de borde): fuera de la SoT y de la gestión de la AFP.
            return []
        return reglas_frr(c["nodo"], det, c.get("puertos", []), c.get("imagen", ""))
    if tipo == "fw":
        return reglas_fw(c["nodo"], det)
    if tipo == "radius":
        return reglas_radius(c["nodo"], det)
    if tipo == "syslog":
        return reglas_syslog(c["nodo"], det, c.get("montajes", []))
    if tipo == "host":
        return reglas_host(c["nodo"], det, c.get("puertos", []))
    return [
        _info(
            f"OTRO-{c['nodo']}", "otro", c["nodo"], "Contenedor no clasificado", c.get("imagen", "")
        )
    ]


# ======================================================================= FRR


def _bloques_interfaz(running: str) -> dict[str, list[str]]:
    bloques: dict[str, list[str]] = {}
    actual = None
    for linea in running.splitlines():
        if linea.startswith("interface "):
            actual = linea.split()[1]
            bloques[actual] = []
        elif actual and linea.startswith(" "):
            bloques[actual].append(linea.strip())
        else:
            actual = None
    return bloques


def reglas_frr(nodo: str, det: dict, puertos: list[dict], imagen: str = "") -> list[Hallazgo]:
    running = det.get("running") or ""
    if not running.strip() or "error" in running[:30].lower():
        return [_nv(f"FRR-00-{nodo}", "frr", nodo, "Configuración FRR", "vtysh no respondió")]
    out: list[Hallazgo] = []
    if not re.search(r"^interface ", running, re.M) and not re.search(r"^router ", running, re.M):
        out.append(
            _falla(
                f"FRR-08-{nodo}",
                "frr",
                nodo,
                "Router sin configuración aplicada",
                "Media",
                "La configuración activa no tiene interfaces ni OSPF "
                f"({(det.get('vecinos_ospf') or '').strip()[:60]}): el lab no está aprovisionado.",
                "Aplicar la configuración aprobada (SoT) al nodo antes de usar este entorno para "
                "pruebas.",
                cis="4.1",
                nist="PR.PS-01",
                iso="8.9",
            )
        )
    redes = [
        ipaddress.ip_network(n, strict=False)
        for n in re.findall(r"^\s*network (\S+) area", running, re.M)
    ]
    auth_area = bool(re.search(r"^\s*area \S+ authentication", running, re.M))
    pasivas_router = set(re.findall(r"^\s*passive-interface (\S+)", running, re.M))
    no_pasivas = set(re.findall(r"^\s*no passive-interface (\S+)", running, re.M))
    sin_auth: list[str] = []
    con_ospf: list[str] = []
    for nombre, lineas in _bloques_interfaz(running).items():
        # Pasivas y loopback no forman vecinos OSPF: no hay sesión que autenticar.
        pasiva = (
            "ip ospf passive" in lineas
            or nombre in pasivas_router
            or ("default" in pasivas_router and nombre not in no_pasivas)
        )
        if pasiva or nombre == "lo":
            continue
        ips = []
        for x in lineas:
            if x.startswith("ip address "):
                try:
                    ips.append(ipaddress.ip_interface(x.split()[2]).ip)
                except ValueError:
                    pass
        en_ospf = any(x.startswith("ip ospf area") for x in lineas) or any(
            ip in red for ip in ips for red in redes
        )
        con_auth = auth_area or any(x.startswith("ip ospf authentication") for x in lineas)
        if en_ospf:
            con_ospf.append(nombre)
            if not con_auth:
                sin_auth.append(nombre)
    ref_ospf = dict(cis="12.2, 12.3", nist="PR.IR-01", iso="8.20, 8.21", legal=[NCG278, L21663])
    if not con_ospf:
        out.append(
            _info(f"FRR-01-{nodo}", "frr", nodo, "Autenticación OSPF", "OSPF no configurado.")
        )
    elif sin_auth:
        out.append(
            _falla(
                f"FRR-01-{nodo}",
                "frr",
                nodo,
                "OSPF sin autenticación",
                "Alta",
                "Interfaces OSPF sin autenticación: " + ", ".join(sin_auth),
                "Configurar `ip ospf authentication message-digest` con clave por interfaz (o "
                "`area 0 authentication message-digest`) en todos los vecinos a la vez.",
                **ref_ospf,
            )
        )
    else:
        out.append(
            _ok(
                f"FRR-01-{nodo}",
                "frr",
                nodo,
                "Autenticación OSPF",
                "Todas las interfaces OSPF autenticadas.",
                **ref_ospf,
            )
        )

    ref_log = dict(cis="8.2, 8.9", nist="DE.CM-01", iso="8.15", legal=[NCG278, L21663, L21459])
    if re.search(r"^log (syslog|file|monitor)", running, re.M):
        out.append(
            _ok(
                f"FRR-02-{nodo}",
                "frr",
                nodo,
                "Registro de eventos",
                "Hay destino de logs configurado.",
                **ref_log,
            )
        )
    else:
        out.append(
            _falla(
                f"FRR-02-{nodo}",
                "frr",
                nodo,
                "Sin registro de eventos",
                "Alta",
                "No hay `log syslog` ni `log file`: los cambios y caídas de vecinos no quedan "
                "registrados.",
                "`log syslog informational` y reenvío al servidor syslog del lab.",
                **ref_log,
            )
        )

    if not re.search(r"^(password|enable password)\b", running, re.M):
        nota = (
            " r1 y r2 exigen RADIUS solo si se entra con ne-auth-vtysh.sh; `docker exec vtysh` "
            "lo salta (ver hallazgo H3 del catálogo de drift)."
            if nodo in ("r1", "r2")
            else ""
        )
        out.append(
            _falla(
                f"FRR-03-{nodo}",
                "frr",
                nodo,
                "vtysh sin contraseña local",
                "Media",
                "No hay `password` ni `enable password`." + nota,
                "Definir contraseñas (cifradas) o AAA, y restringir `docker exec` en el host.",
                cis="5.2, 6.7",
                nist="PR.AA-03",
                iso="8.5",
            )
        )
    elif not re.search(r"^service password-encryption", running, re.M):
        out.append(
            _falla(
                f"FRR-07-{nodo}",
                "frr",
                nodo,
                "Contraseñas sin cifrar en la configuración",
                "Baja",
                "Hay contraseñas pero falta `service password-encryption`.",
                "Agregar `service password-encryption`.",
                cis="3.11",
                iso="5.17",
            )
        )

    if not re.search(r"^banner motd", running + "\n" + (det.get("vtysh_conf") or ""), re.M):
        out.append(
            _falla(
                f"FRR-04-{nodo}",
                "frr",
                nodo,
                "Sin aviso legal de acceso",
                "Baja",
                "No hay `banner motd` (ni en la configuración ni en /etc/frr/vtysh.conf).",
                "Banner: acceso solo para personal autorizado, actividad registrada (apoya la "
                "persecución bajo la Ley 21.459).",
                iso="5.10",
                legal=[L21459],
            )
        )

    version = (
        det.get("version", "") + " " + (re.search(r"^frr version .*$", running, re.M) or [""])[0]
    )
    # Las imágenes oficiales (frr:10.0.0) también se identifican como "10.0_git":
    # solo es "desarrollo" si la imagen no tiene una versión publicada en su etiqueta.
    etiqueta = imagen.rsplit(":", 1)[1] if ":" in imagen else ""
    if re.fullmatch(r"\d+\.\d+(\.\d+)?", etiqueta):
        out.append(
            _falla(
                f"FRR-05-{nodo}",
                "frr",
                nodo,
                f"Revisar FRR {etiqueta} contra avisos de seguridad",
                "Baja",
                f"Imagen oficial {imagen}.",
                "Revisar los avisos de seguridad (CVE) de esa versión y planificar la "
                "actualización a la última estable, probando primero en QA.",
                cis="7.1, 7.4",
                nist="ID.RA-01",
                iso="8.8",
            )
        )
    elif "_git" in version or "dev" in version.lower():
        out.append(
            _falla(
                f"FRR-05-{nodo}",
                "frr",
                nodo,
                "FRR compilado desde rama de desarrollo",
                "Media",
                f"Versión: {version.strip()} (imagen {imagen or '?'})",
                "Usar una versión estable con soporte (imagen frr:<versión> publicada).",
                cis="2.2",
                nist="ID.AM-02",
                iso="8.8",
            )
        )

    vty = [
        f"{p['proto']}/{_puerto(p['local'])} ({p.get('proceso') or '?'})"
        for p in puertos
        if _expuesto(p["local"]) and (_puerto(p["local"]) or 0) in range(2600, 2700)
    ]
    if vty:
        out.append(
            _falla(
                f"FRR-06-{nodo}",
                "frr",
                nodo,
                "Puertos de administración de FRR expuestos",
                "Media",
                "Escuchan fuera de localhost: " + ", ".join(vty),
                "Ligar los demonios a 127.0.0.1 (opción -A 127.0.0.1 en daemons).",
                cis="4.8",
                nist="PR.PS-01",
                iso="8.20",
            )
        )
    return out


# ======================================================================= fw1


def _politicas(save: str | None) -> tuple[dict[str, str], list[str]]:
    if not save:
        return {}, []
    pol, reglas, en_filter = {}, [], False
    for linea in save.splitlines():
        linea = linea.strip()
        if linea == "*filter":
            en_filter = True
        elif linea.startswith("*"):
            en_filter = False
        elif en_filter and linea.startswith(":"):
            partes = linea[1:].split()
            pol[partes[0]] = partes[1]
        elif en_filter and linea.startswith("-A "):
            reglas.append(linea)
    return pol, reglas


def reglas_fw(nodo: str, det: dict) -> list[Hallazgo]:
    pol, reglas = _politicas(det.get("iptables_save"))
    sin_filter = ""
    if not pol:
        if not (det.get("iptables_save") or "").strip():
            return [_nv(f"FW-00-{nodo}", "fw", nodo, "Reglas iptables", "iptables no responde")]
        # iptables responde pero sin tabla filter: no hay ninguna regla cargada (todo ACCEPT).
        pol = {"INPUT": "ACCEPT", "FORWARD": "ACCEPT", "OUTPUT": "ACCEPT"}
        sin_filter = " La tabla filter no existe: no hay ninguna regla de filtrado cargada."
    reenvia = det.get("sysctl", {}).get("net.ipv4.ip_forward") == "1"
    out: list[Hallazgo] = []
    ref_fw = dict(cis="4.4, 13.4", nist="PR.IR-01", iso="8.20, 8.22", legal=[NCG278, L21663])
    if pol.get("FORWARD") != "DROP":
        out.append(
            _falla(
                f"FW-01-{nodo}",
                "fw",
                nodo,
                (
                    "El firewall deja pasar todo el tráfico"
                    if sin_filter
                    else "Política FORWARD permisiva"
                ),
                "Crítica",
                f"Política FORWARD: {pol.get('FORWARD')}.{sin_filter}"
                + (" El equipo reenvía tráfico (ip_forward = 1)." if reenvia else ""),
                "iptables -P FORWARD DROP y permitir solo lo necesario.",
                **ref_fw,
            )
        )
    else:
        out.append(
            _ok(
                f"FW-01-{nodo}",
                "fw",
                nodo,
                "Política FORWARD",
                "FORWARD en DROP (lista blanca).",
                **ref_fw,
            )
        )

    entrada = [r for r in reglas if r.startswith("-A INPUT")]
    bloquea = any(re.search(r"-j (DROP|REJECT)", r) for r in entrada)
    if pol.get("INPUT") == "ACCEPT" and not bloquea:
        out.append(
            _falla(
                f"FW-02-{nodo}",
                "fw",
                nodo,
                "El firewall no protege su propio acceso",
                "Alta",
                f"Política INPUT ACCEPT y {len(entrada)} reglas INPUT sin bloqueo.",
                "INPUT en DROP, permitiendo solo administración desde la red de gestión y "
                "ESTABLISHED,RELATED.",
                **ref_fw,
            )
        )

    ref_log = dict(
        cis="8.2, 13.6", nist="DE.CM-01", iso="8.15, 8.16", legal=[NCG278, L21663, L21459]
    )
    if any(re.search(r"-j (N?FLOG|LOG)\b", r) for r in reglas):
        out.append(
            _ok(
                f"FW-03-{nodo}",
                "fw",
                nodo,
                "Registro de tráfico bloqueado",
                "Hay reglas LOG.",
                **ref_log,
            )
        )
    else:
        out.append(
            _falla(
                f"FW-03-{nodo}",
                "fw",
                nodo,
                "No se registra el tráfico bloqueado",
                "Alta",
                "Ninguna regla con destino LOG/NFLOG.",
                'Agregar `-j LOG --log-prefix "FW1-DROP "` (con límite de tasa) antes de los '
                "DROP y enviar al syslog del lab.",
                **ref_log,
            )
        )

    sysctl = det.get("sysctl", {})
    v6_pol, v6_reglas = _politicas(det.get("ip6tables_save"))
    ref_v6 = dict(cis="4.4", nist="PR.IR-01", iso="8.20")
    if sysctl.get("net.ipv6.conf.all.disable_ipv6") == "1":
        out.append(_ok(f"FW-04-{nodo}", "fw", nodo, "IPv6", "IPv6 desactivado.", **ref_v6))
    elif det.get("ip6tables_save") is None or (
        v6_pol.get("FORWARD", "ACCEPT") == "ACCEPT" and not v6_reglas
    ):
        out.append(
            _falla(
                f"FW-04-{nodo}",
                "fw",
                nodo,
                "IPv6 activo sin filtrar",
                "Alta",
                "IPv6 habilitado y sin reglas ip6tables: vía para saltarse el filtrado IPv4.",
                "Desactivar IPv6 (sysctl disable_ipv6=1) o replicar la política en ip6tables.",
                **ref_v6,
            )
        )
    else:
        out.append(
            _ok(f"FW-04-{nodo}", "fw", nodo, "IPv6", "ip6tables con política o reglas.", **ref_v6)
        )

    if sysctl.get("net.ipv4.conf.all.rp_filter") == "0":
        out.append(
            _falla(
                f"FW-05-{nodo}",
                "fw",
                nodo,
                "Sin protección contra suplantación de IP",
                "Media",
                "net.ipv4.conf.all.rp_filter = 0",
                "rp_filter = 1 (estricto) o 2 (flexible si hay rutas asimétricas).",
                cis="13.4",
                nist="PR.IR-01",
                iso="8.20",
            )
        )
    if sysctl.get("net.ipv4.conf.all.accept_redirects") == "1":
        out.append(
            _falla(
                f"FW-06-{nodo}",
                "fw",
                nodo,
                "Acepta redirecciones ICMP",
                "Baja",
                "net.ipv4.conf.all.accept_redirects = 1",
                "accept_redirects = 0 en todas las interfaces.",
                cis="4.1",
                iso="8.20",
            )
        )
    salida = [r for r in reglas if r.startswith("-A OUTPUT")]
    if pol.get("OUTPUT") == "ACCEPT" and not salida:
        out.append(
            _falla(
                f"FW-07-{nodo}",
                "fw",
                nodo,
                "Sin control del tráfico saliente del firewall",
                "Baja",
                "Política OUTPUT ACCEPT sin reglas.",
                "Limitar la salida del propio firewall a DNS, NTP, syslog y RADIUS.",
                cis="13.4",
                iso="8.20",
            )
        )
    return out


# ======================================================================= RADIUS / syslog / hosts


def reglas_radius(nodo: str, det: dict) -> list[Hallazgo]:
    if not det.get("clients_conf"):
        return [
            _nv(
                f"RAD-00-{nodo}",
                "radius",
                nodo,
                "Configuración RADIUS",
                "clients.conf no encontrado",
            )
        ]
    out: list[Hallazgo] = [
        _info(
            f"RAD-INV-{nodo}",
            "radius",
            nodo,
            "Inventario RADIUS",
            f"{det.get('version')} · {det.get('clientes')} clientes",
        )
    ]
    ref_sec = dict(cis="4.7", nist="PR.AA-01", iso="5.17", legal=[NCG278])
    if det.get("secreto_por_defecto"):
        out.append(
            _falla(
                f"RAD-01-{nodo}",
                "radius",
                nodo,
                "Secreto compartido por defecto",
                "Alta",
                "clients.conf usa el secreto de ejemplo de FreeRADIUS (testing123).",
                "Generar un secreto largo y aleatorio por cliente y guardarlo fuera del "
                "repositorio.",
                **ref_sec,
            )
        )
    else:
        out.append(
            _ok(
                f"RAD-01-{nodo}",
                "radius",
                nodo,
                "Secreto compartido",
                "No usa el secreto de ejemplo.",
                **ref_sec,
            )
        )
    if (det.get("usuarios_texto_plano") or 0) > 0:
        out.append(
            _falla(
                f"RAD-02-{nodo}",
                "radius",
                nodo,
                "Contraseñas de usuarios en texto plano",
                "Alta",
                f"{det['usuarios_texto_plano']} usuarios con Cleartext-Password.",
                "Guardar hashes (por ejemplo, SSHA2-512-Password) o mover los usuarios a un "
                "directorio (LDAP).",
                cis="3.11, 5.2",
                nist="PR.DS-01",
                iso="5.17, 8.24",
                legal=[L21719, NCG278],
            )
        )
    usuarios = det.get("usuarios")
    if usuarios is not None:
        genericas = [u for u in usuarios if CUENTA_GENERICA.match(u)]
        if genericas:
            out.append(
                _falla(
                    f"AAA-04-{nodo}",
                    "radius",
                    nodo,
                    "Cuentas RADIUS personales (sin cuentas genéricas)",
                    "Media",
                    f"{len(genericas)} cuenta(s) genérica(s): {', '.join(genericas)}. El NOC "
                    "atribuye el cambio a la cuenta, no a la persona que la usó.",
                    "Crear un usuario RADIUS por persona y desactivar las cuentas genéricas (o "
                    "dejarlas solo para pruebas, con riesgo aceptado).",
                    **REF_ACCESO,
                )
            )
        else:
            out.append(
                _ok(
                    f"AAA-04-{nodo}",
                    "radius",
                    nodo,
                    "Cuentas RADIUS personales (sin cuentas genéricas)",
                    f"{len(usuarios)} cuenta(s), ninguna genérica.",
                    **REF_ACCESO,
                )
            )
    return out


def reglas_syslog(nodo: str, det: dict, montajes: list[str]) -> list[Hallazgo]:
    out: list[Hallazgo] = []
    ref_ret = dict(cis="8.9, 8.10", nist="PR.PS-04", iso="8.15", legal=[NCG278, L21663, L21459])
    if det.get("recibe_udp") and not det.get("tls"):
        out.append(
            _falla(
                f"SYS-01-{nodo}",
                "syslog",
                nodo,
                "Registros recibidos sin cifrar",
                "Media",
                "syslog-ng recibe por UDP/red sin TLS.",
                "Recibir por TCP con TLS (RFC 5425) desde los equipos que lo soporten.",
                cis="3.10, 8.9",
                nist="PR.DS-02",
                iso="8.24",
                legal=[L21459],
            )
        )
    host = det.get("logrotate_host") or {}
    if host and host.get("dias", 0) >= 90:
        out.append(
            _ok(
                f"SYS-02-{nodo}",
                "syslog",
                nodo,
                "Retención de registros",
                f"Rotación en el servidor ({host.get('archivo')}): {host.get('dias')} días "
                f"({host.get('periodo')}).",
                **ref_ret,
            )
        )
    elif host:
        out.append(
            _falla(
                f"SYS-02-{nodo}",
                "syslog",
                nodo,
                "Retención de registros bajo 90 días",
                "Media",
                f"Rotación en el servidor ({host.get('archivo')}): {host.get('dias')} días.",
                "Subir la retención a 90 días o más (CIS 8.10).",
                **ref_ret,
            )
        )
    elif not det.get("logrotate"):
        out.append(
            _falla(
                f"SYS-02-{nodo}",
                "syslog",
                nodo,
                "Sin retención definida de registros",
                "Alta",
                "No hay logrotate: los registros crecen sin control o se pierden.",
                "Definir rotación y retención mínima de 90 días (CIS 8.10), con respaldo fuera "
                "del contenedor.",
                **ref_ret,
            )
        )
    if not any(m.startswith("/var/log") for m in montajes):
        out.append(
            _falla(
                f"SYS-03-{nodo}",
                "syslog",
                nodo,
                "Registros sin almacenamiento persistente",
                "Alta",
                "/var/log vive dentro del contenedor: se pierde al recrear el lab.",
                "Montar /var/log en un volumen persistente del host y respaldarlo.",
                **ref_ret,
            )
        )
    modo = (det.get("messages") or "").split()
    if modo and modo[0][-1:] not in ("0", ""):
        out.append(
            _falla(
                f"SYS-04-{nodo}",
                "syslog",
                nodo,
                "Archivo de registros legible por todos",
                "Baja",
                f"/var/log/messages con modo {modo[0]}.",
                "chmod 640 y grupo de lectura restringido.",
                iso="8.15",
            )
        )
    return out


def reglas_host(nodo: str, det: dict, puertos: list[dict]) -> list[Hallazgo]:
    abiertos = sorted(
        {f"{p['proto']}/{_puerto(p['local'])}" for p in puertos if _expuesto(p["local"])}
    )
    out = [
        _info(
            f"HOST-INV-{nodo}",
            "host",
            nodo,
            "Usuarios con consola",
            # sync, shutdown y halt son cuentas de sistema de Alpine con "shell" especial
            ", ".join(
                u for u in det.get("usuarios_shell", []) if u not in ("sync", "shutdown", "halt")
            )
            or "ninguno",
        )
    ]
    if abiertos:
        out.append(
            _falla(
                f"HOST-01-{nodo}",
                "host",
                nodo,
                "Servicios abiertos en un equipo de prueba",
                "Media",
                "Escuchando: " + ", ".join(abiertos),
                "Cerrar los servicios que no se usen en las pruebas.",
                cis="4.8",
                iso="8.20",
            )
        )
    return out


# ======================================================================= AWS


def _err(bloque: dict | None) -> str | None:
    if not bloque:
        return "sin datos"
    return None if bloque.get("ok") else bloque.get("error", "error")


def reglas_aws(c: dict) -> list[Hallazgo]:
    eq = "Cuenta AWS"
    if "no_verificable" in c:
        return [_nv("AWS-00", "aws", eq, "Cuenta AWS", c["no_verificable"])]
    out: list[Hallazgo] = []

    if _err(c.get("grupos_seguridad")):
        out.append(_nv("AWS-01", "aws", eq, "Grupos de seguridad", _err(c.get("grupos_seguridad"))))
    else:
        abiertos = 0
        for sg in c["grupos_seguridad"]["datos"].get("SecurityGroups", []):
            for perm in sg.get("IpPermissions", []):
                rangos = [r.get("CidrIp") for r in perm.get("IpRanges", [])] + [
                    r.get("CidrIpv6") for r in perm.get("Ipv6Ranges", [])
                ]
                if not any(x in ("0.0.0.0/0", "::/0") for x in rangos):
                    continue
                abiertos += 1
                proto = perm.get("IpProtocol")
                desde, hasta = perm.get("FromPort", 0), perm.get("ToPort", 65535)
                texto = (
                    f"{sg['GroupId']} ({sg.get('GroupName')}): "
                    f"{proto} {desde}-{hasta} desde internet"
                )
                if proto == "-1":
                    sev, rec = "Crítica", "Eliminar la regla 'todo el tráfico' abierta a internet."
                elif proto == "tcp" and any(desde <= p <= hasta for p in PUERTOS_ADMIN):
                    sev, rec = (
                        "Crítica",
                        "Cerrar el puerto de administración; usar SSM o restringir el origen.",
                    )
                elif proto == "tcp" and desde == hasta == 80:
                    sev, rec = "Media", "Migrar a 443 con TLS; mantener 80 solo para redirigir."
                elif proto == "udp" and {desde, hasta} <= {500, 4500}:
                    sev, rec = (
                        "Media",
                        "Restringir IPsec al IP público del MX (único peer legítimo).",
                    )
                elif proto == "tcp" and desde == hasta == 443:
                    out.append(
                        _info(f"AWS-01-{abiertos}", "aws", sg["GroupId"], "HTTPS publicado", texto)
                    )
                    continue
                else:
                    sev, rec = "Alta", "Restringir el origen a las IP que realmente lo necesitan."
                out.append(
                    _falla(
                        f"AWS-01-{abiertos}",
                        "aws",
                        sg["GroupId"],
                        "Puerto abierto a todo internet",
                        sev,
                        texto,
                        rec,
                        cis="4.4, 12.2",
                        nist="PR.IR-01",
                        iso="8.20",
                        legal=[NCG278, L21663],
                        # Quien crea el SG lo administra (01-11-2026): el de QA es de R4 y el
                        # del lab (con el túnel IPsec) es de R1, que lo creó.
                        responsable=(
                            "R4 (Giovanni)"
                            if str(sg.get("GroupName", "")).endswith("-qa")
                            else "R1 (Constanza)"
                        ),
                    )
                )
        if not abiertos:
            out.append(
                _ok(
                    "AWS-01", "aws", eq, "Grupos de seguridad", "Ninguna regla abierta a 0.0.0.0/0."
                )
            )

    for res in (c.get("instancias") or {}).get("datos", {}).get("Reservations", []):
        for i in res.get("Instances", []):
            nombre = next(
                (t["Value"] for t in i.get("Tags", []) if t["Key"] == "Name"), i["InstanceId"]
            )
            tokens = i.get("MetadataOptions", {}).get("HttpTokens")
            ref = dict(cis="4.1", nist="PR.PS-01", iso="8.9")
            if tokens == "required":
                out.append(
                    _ok(f"AWS-02-{nombre}", "aws", nombre, "IMDSv2", "IMDSv2 obligatorio.", **ref)
                )
            else:
                out.append(
                    _falla(
                        f"AWS-02-{nombre}",
                        "aws",
                        nombre,
                        "IMDSv1 permitido (metadatos sin token)",
                        "Alta",
                        f"HttpTokens = {tokens}: una falla SSRF puede robar las credenciales del "
                        f"rol.",
                        "aws ec2 modify-instance-metadata-options --http-tokens required.",
                        **ref,
                    )
                )

    if not _err(c.get("volumenes")):
        sin_cifrar = [
            v["VolumeId"]
            for v in c["volumenes"]["datos"].get("Volumes", [])
            if not v.get("Encrypted")
        ]
        ref = dict(cis="3.11", nist="PR.DS-01", iso="8.24", legal=[L21719])
        if sin_cifrar:
            out.append(
                _falla(
                    "AWS-03",
                    "aws",
                    eq,
                    "Discos EBS sin cifrar",
                    "Alta",
                    "Sin cifrar: " + ", ".join(sin_cifrar),
                    "Activar cifrado EBS por defecto y migrar (snapshot cifrado → volumen nuevo).",
                    responsable="R4 (Giovanni)",  # acuerdo 22-10-2026 (SG de QA, IPsec y EBS)
                    **ref,
                )
            )
        else:
            out.append(_ok("AWS-03", "aws", eq, "Cifrado EBS", "Todos los discos cifrados.", **ref))

    ref_fl = dict(cis="8.2, 13.6", nist="DE.CM-01", iso="8.16", legal=[L21663])
    if _err(c.get("flow_logs")):
        out.append(_nv("AWS-04", "aws", eq, "VPC Flow Logs", _err(c.get("flow_logs"))))
    elif not c["flow_logs"]["datos"].get("FlowLogs"):
        out.append(
            _falla(
                "AWS-04",
                "aws",
                eq,
                "Sin registro de tráfico de red (VPC Flow Logs)",
                "Media",
                "La VPC de las EC2 no tiene Flow Logs.",
                "Activar Flow Logs (rechazados como mínimo) hacia CloudWatch o S3.",
                **ref_fl,
            )
        )
    else:
        out.append(_ok("AWS-04", "aws", eq, "VPC Flow Logs", "Flow Logs activos.", **ref_fl))

    ref_ct = dict(cis="8.2, 8.5", nist="DE.CM-09", iso="8.15", legal=[NCG278, L21663, L21459])
    if _err(c.get("cloudtrail")):
        out.append(_nv("AWS-05", "aws", eq, "CloudTrail", _err(c.get("cloudtrail"))))
    elif not any(c.get("cloudtrail_estado", {}).values()):
        out.append(
            _falla(
                "AWS-05",
                "aws",
                eq,
                "Sin registro de actividad de la cuenta (CloudTrail)",
                "Alta",
                "No hay trail activo: no queda evidencia de quién encendió, cambió o borró "
                "recursos.",
                "Crear un trail multirregión con validación de integridad de logs.",
                **ref_ct,
            )
        )
    else:
        out.append(_ok("AWS-05", "aws", eq, "CloudTrail", "Hay un trail registrando.", **ref_ct))

    ref_gd = dict(cis="13.1", nist="DE.CM-01", iso="8.16", legal=[L21663])
    gd_err = _err(c.get("guardduty"))
    if gd_err == "SubscriptionRequiredException":
        out.append(
            _falla(
                "AWS-06",
                "aws",
                eq,
                "Detección de amenazas no habilitada (GuardDuty)",
                "Media",
                "La cuenta no está suscrita a GuardDuty (SubscriptionRequiredException).",
                "Habilitar GuardDuty si el plan de créditos lo permite; si no, documentarlo como "
                "riesgo aceptado y compensar con CloudTrail y Flow Logs.",
                **ref_gd,
            )
        )
    elif gd_err:
        out.append(_nv("AWS-06", "aws", eq, "GuardDuty", gd_err))
    elif not c["guardduty"]["datos"].get("DetectorIds"):
        out.append(
            _falla(
                "AWS-06",
                "aws",
                eq,
                "Detección de amenazas desactivada (GuardDuty)",
                "Media",
                "No hay detector de GuardDuty.",
                "Activar GuardDuty (revisar el costo frente a los créditos).",
                **ref_gd,
            )
        )
    else:
        out.append(_ok("AWS-06", "aws", eq, "GuardDuty", "GuardDuty activo.", **ref_gd))

    pp = c.get("politica_contrasenas") or {}
    ref_pp = dict(cis="5.2", nist="PR.AA-01", iso="5.17")
    if pp.get("error") == "NoSuchEntity":
        out.append(
            _falla(
                "AWS-07",
                "aws",
                eq,
                "Sin política de contraseñas IAM",
                "Media",
                "La cuenta usa la política por defecto.",
                "Mínimo 14 caracteres, complejidad y sin reutilización.",
                **ref_pp,
            )
        )
    elif pp.get("ok"):
        pol = pp["datos"].get("PasswordPolicy", {})
        if pol.get("MinimumPasswordLength", 0) < 14:
            out.append(
                _falla(
                    "AWS-07",
                    "aws",
                    eq,
                    "Política de contraseñas débil",
                    "Baja",
                    f"Largo mínimo {pol.get('MinimumPasswordLength')}.",
                    "Subir a 14 caracteres como mínimo.",
                    **ref_pp,
                )
            )
        else:
            out.append(
                _ok("AWS-07", "aws", eq, "Política de contraseñas", "Largo mínimo ≥ 14.", **ref_pp)
            )
    else:
        out.append(_nv("AWS-07", "aws", eq, "Política de contraseñas", _err(pp)))

    resumen = c.get("resumen_cuenta") or {}
    ref_mfa = dict(cis="6.3, 6.5", nist="PR.AA-03", iso="8.5", legal=[NCG278])
    if resumen.get("ok"):
        if resumen["datos"].get("SummaryMap", {}).get("AccountMFAEnabled") == 1:
            out.append(_ok("AWS-08", "aws", eq, "MFA de la cuenta raíz", "Activado.", **ref_mfa))
        else:
            out.append(
                _falla(
                    "AWS-08",
                    "aws",
                    eq,
                    "Cuenta raíz sin MFA",
                    "Crítica",
                    "AccountMFAEnabled = 0.",
                    "Activar MFA en la cuenta raíz y no usarla en el día a día.",
                    **ref_mfa,
                )
            )
    else:
        out.append(_nv("AWS-08", "aws", eq, "MFA de la cuenta raíz", _err(resumen)))

    usuarios = c.get("usuarios_detalle", [])
    if _err(c.get("usuarios")):
        out.append(_nv("AWS-09", "aws", eq, "Usuarios IAM", _err(c.get("usuarios"))))
    else:
        sin_mfa = [u["usuario"] for u in usuarios if u.get("consola") and u.get("mfa") == 0]
        if sin_mfa:
            out.append(
                _falla(
                    "AWS-09",
                    "aws",
                    eq,
                    "Usuarios con consola sin MFA",
                    "Media",  # decisión de Giovanni (R4), 2026-10-28
                    "Sin MFA: " + ", ".join(sin_mfa),
                    "Exigir MFA a todo usuario con acceso a la consola.",
                    **ref_mfa,
                )
            )
        else:
            out.append(
                _ok(
                    "AWS-09",
                    "aws",
                    eq,
                    "MFA de usuarios",
                    "Todos los usuarios con consola tienen MFA.",
                    **ref_mfa,
                )
            )
        ahora = datetime.now(timezone.utc)
        viejas = []
        for u in usuarios:
            for k in u.get("keys", []):
                creada = datetime.fromisoformat(k["creada"].replace("Z", "+00:00"))
                if k["estado"] == "Active" and (ahora - creada).days > 90:
                    viejas.append(f"{u['usuario']} ({(ahora - creada).days} días)")
        if viejas:
            out.append(
                _falla(
                    "AWS-10",
                    "aws",
                    eq,
                    "Access keys con más de 90 días",
                    "Media",
                    "Keys activas antiguas: " + ", ".join(viejas),
                    "Rotar las keys o reemplazarlas por `aws login` / roles.",
                    cis="5.3",
                    nist="PR.AA-01",
                    iso="5.17",
                )
            )
        adicionales = [
            f"{u['usuario']} (segundo usuario de {USUARIOS_ADICIONALES[u['usuario'].lower()]})"
            for u in usuarios
            if u["usuario"].lower() in USUARIOS_ADICIONALES
        ]
        if adicionales:
            out.append(
                _falla(
                    "AWS-11",
                    "aws",
                    eq,
                    "Una persona con más de un usuario IAM",
                    "Media",  # ya no es compartido (decisión de Giovanni, R4, 2026-10-28)
                    "Usuario(s): "
                    + ", ".join(adicionales)
                    + ". No es compartido, pero dos identidades para una misma persona "
                    "dificultan la trazabilidad de sus acciones en CloudTrail.",
                    "Un solo usuario IAM (o identidad SSO) por persona: retirar el adicional o, "
                    "mientras exista, exigirle MFA y documentar su uso.",
                    cis="5.1, 6.1",
                    nist="PR.AA-01",
                    iso="5.16",
                    legal=[L21459, NCG278],
                )
            )
        out.append(_aws_13(usuarios, eq))

    pres = c.get("presupuestos") or {}
    if pres.get("ok") and not pres["datos"].get("Budgets"):
        out.append(
            _falla(
                "AWS-12",
                "aws",
                eq,
                "Sin alertas de presupuesto",
                "Baja",
                "No hay presupuestos definidos.",
                "Crear un presupuesto con alertas al 40 % y 80 % de los créditos.",
            )
        )
    elif pres.get("ok"):
        out.append(
            _ok(
                "AWS-12",
                "aws",
                eq,
                "Alertas de presupuesto",
                f"{len(pres['datos']['Budgets'])} presupuestos.",
            )
        )
    return out


IPSEC_PROCESOS = frozenset({"charon", "charon-systemd"})


def _redirige_a_https(http_80: Any) -> bool:
    """True si todas las rutas sondeadas del puerto 80 responden 301/308 hacia https://."""
    if not http_80:
        return False
    return all(
        r and r[0] in (301, 308) and str(r[1] or "").startswith("https://")
        for r in http_80.values()
    )


def _aws01_80_solo_redirige(hallazgos: list[Hallazgo], datos: dict) -> list[Hallazgo]:
    """AWS-01 tcp/80 cumple si el 80 de la EC2 auditada solo redirige a HTTPS (verificado por el
    recolector) y el SG pertenece a esa EC2. Abrir el 80 para redirigir es la práctica estándar
    (y lo exige HTTP-01 para el certificado)."""
    ec2 = datos.get("ec2") or {}
    http_80 = ((ec2.get("host") or {}).get("netenforcer") or {}).get("http_80")
    id_ec2 = ((ec2.get("meta") or {}).get("instancia") or {}).get("id")
    if not _redirige_a_https(http_80) or not id_ec2:
        return hallazgos
    sgs = {
        g["GroupId"]
        for res in (((datos.get("aws") or {}).get("instancias") or {}).get("datos") or {}).get(
            "Reservations", []
        )
        for i in res.get("Instances", [])
        if i.get("InstanceId") == id_ec2
        for g in i.get("SecurityGroups", [])
    }
    salida = []
    for h in hallazgos:
        if (
            h.id.startswith("AWS-01-")
            and h.estado == "falla"
            and h.equipo in sgs
            and "tcp 80-80 desde internet" in h.evidencia
        ):
            h = _ok(
                h.id,
                "aws",
                h.equipo,
                "Puerto 80 solo redirige a HTTPS",
                h.evidencia
                + ". Verificado en la EC2: "
                + ", ".join(f"{ruta} → {r[0]}" for ruta, r in sorted(http_80.items()))
                + " hacia https://.",
                cis="4.4, 12.2",
                nist="PR.IR-01",
                iso="8.20",
            )
        salida.append(h)
    return salida


ADMIN_TOTAL = "AdministratorAccess"


def _aws_13(usuarios: list[dict], eq: str) -> Hallazgo:
    """AWS-13: menor privilegio en IAM (NCG 278 D.5 a)). La evidencia va ordenada para que un
    riesgo aceptado con evidencia_igual deje de cubrir si cambia la lista de usuarios."""
    titulo = "Usuarios IAM con acceso de administrador total"
    if any(u.get("politicas") is None for u in usuarios):
        return _nv("AWS-13", "aws", eq, titulo, "no se pudieron leer las políticas de IAM")
    admins = sorted(
        u["usuario"]
        for u in usuarios
        if any(p.split(" (grupo ")[0] == ADMIN_TOTAL for p in u.get("politicas") or [])
    )
    ref = dict(cis="5.4, 6.8", nist="PR.AA-05", iso="8.2, 5.15", legal=[NCG278])
    if not admins:
        return _ok("AWS-13", "aws", eq, titulo, f"Ningún usuario con {ADMIN_TOTAL}.", **ref)
    return _falla(
        "AWS-13",
        "aws",
        eq,
        titulo,
        "Media",
        f"{ADMIN_TOTAL}: {', '.join(admins)}.",
        "Menor privilegio: un rol de administrador dedicado (con MFA y uso registrado) y "
        "permisos acotados por función para el trabajo diario.",
        **ref,
    )


# ======================================================================= Meraki


def _dato(m: dict, clave: str) -> Any:
    b = m.get(clave) or {}
    return b.get("datos") if b.get("ok") else None


def _fin_de_soporte(disp: list[dict], eq: str, hoy: date) -> list[Hallazgo]:
    """MRK-23: equipos sin soporte del fabricante (sin parches de seguridad) o a menos de un año."""
    ref = dict(cis="2.2", nist="ID.AM-08", iso="8.8", legal=[NCG278])
    out = []
    for modelo in sorted({str(d.get("model")) for d in disp if d.get("model") in FIN_SOPORTE}):
        fin = date.fromisoformat(FIN_SOPORTE[modelo])
        nombres = ", ".join(
            sorted(str(d.get("name") or d.get("serial")) for d in disp if d.get("model") == modelo)
        )
        dias = (fin - hoy).days
        hid = f"MRK-23-{modelo}"
        evidencia = f"{modelo} ({nombres}): fin de soporte {fin.isoformat()}"
        if dias < 0:
            out.append(
                _falla(
                    hid,
                    "meraki",
                    eq,
                    f"{modelo} sin soporte del fabricante",
                    "Alta",
                    f"{evidencia}, vencido hace {-dias} días.",
                    "Reemplazar por un modelo con soporte vigente; mientras tanto, aislarlo "
                    "de la red productiva.",
                    **ref,
                )
            )
        elif dias <= 365:
            out.append(
                _falla(
                    hid,
                    "meraki",
                    eq,
                    f"{modelo} pierde el soporte en menos de un año",
                    "Media",
                    f"{evidencia} (faltan {dias} días).",
                    "Planificar el reemplazo antes del fin de soporte.",
                    **ref,
                )
            )
        else:
            out.append(
                _ok(
                    hid,
                    "meraki",
                    eq,
                    f"Soporte del {modelo}",
                    f"{evidencia} (faltan {dias} días).",
                    **ref,
                )
            )
    return out


def reglas_meraki(m: dict) -> list[Hallazgo]:
    eq = f"Meraki {(m.get('org') or {}).get('nombre') or 'org'}"
    if "no_verificable" in m:
        return [_nv("MRK-00", "meraki", eq, "Organización Meraki", m["no_verificable"])]
    out: list[Hallazgo] = []
    ahora = datetime.now(timezone.utc)

    lic = m.get("licencias") or {}
    ref_lic = dict(nist="ID.AM-02", iso="5.30", legal=[NCG278])
    if lic.get("ok"):
        exp_txt = lic["datos"].get("expirationDate", "")
        try:
            exp = datetime.strptime(exp_txt.replace(" UTC", ""), "%b %d, %Y").replace(
                tzinfo=timezone.utc
            )
            dias = (exp - ahora).days
        except ValueError:
            dias = None
        estado = lic["datos"].get("status")
        if estado != "OK":
            # p. ej. "License Required" con vencimiento "N/A": la organización no tiene licencia.
            out.append(
                _falla(
                    "MRK-01",
                    "meraki",
                    eq,
                    "La organización Meraki no tiene una licencia válida",
                    "Crítica",
                    f"Estado de licencias: '{estado}'; vencimiento: {exp_txt or 'sin fecha'}.",
                    "Revisar Organization → License info en el Dashboard: aplicar o renovar la "
                    "licencia (sin ella los MX pueden dejar de operar y de recibir firmware). "
                    "Respaldar la configuración (SoT) y revisar los términos de Cisco antes de "
                    "registrar otra cuenta de prueba.",
                    **ref_lic,
                )
            )
        elif dias is None:
            out.append(
                _info("MRK-01", "meraki", eq, "Licencia", f"Estado {estado}, vence: {exp_txt}")
            )
        elif dias <= 7 or estado != "OK":
            out.append(
                _falla(
                    "MRK-01",
                    "meraki",
                    eq,
                    "Licencia por vencer o vencida",
                    "Crítica",
                    f"Estado {estado}; vence {exp_txt} ({dias} días).",
                    "Renovar o planificar la migración; respaldar la configuración (SoT) antes "
                    "del vencimiento.",
                    **ref_lic,
                )
            )
        elif dias <= 30:
            out.append(
                _falla(
                    "MRK-01",
                    "meraki",
                    eq,
                    "Licencia vence en menos de 30 días",
                    "Alta",
                    f"Vence {exp_txt} ({dias} días).",
                    "Planificar renovación o nueva prueba; revisar los términos de Cisco antes de "
                    "registrar otra cuenta.",
                    **ref_lic,
                )
            )
        else:
            out.append(
                _ok(
                    "MRK-01", "meraki", eq, "Licencia", f"Vence {exp_txt} ({dias} días).", **ref_lic
                )
            )
    else:
        out.append(
            _nv(
                "MRK-01",
                "meraki",
                eq,
                "Licencia",
                f"{lic.get('error')} (puede ser licenciamiento por dispositivo; revisar en el "
                f"Dashboard)",
            )
        )

    admins = _dato(m, "admins")
    ref_mfa = dict(cis="6.5", nist="PR.AA-03", iso="8.5", legal=[NCG278])
    if admins is None:
        out.append(
            _nv(
                "MRK-02",
                "meraki",
                eq,
                "2FA de administradores",
                (m.get("admins") or {}).get("error"),
            )
        )
    else:
        sin = [a["nombre"] for a in admins if not a.get("dos_factores")]
        if sin:
            out.append(
                _falla(
                    "MRK-02",
                    "meraki",
                    eq,
                    "Administradores sin 2FA",
                    "Alta",
                    f"{len(sin)} de {len(admins)} sin 2FA: " + ", ".join(sin),
                    "Activar 2FA en todas las cuentas y exigirlo a nivel de organización (MRK-03).",
                    **ref_mfa,
                )
            )
        else:
            out.append(
                _ok(
                    "MRK-02",
                    "meraki",
                    eq,
                    "2FA de administradores",
                    f"Los {len(admins)} administradores tienen 2FA.",
                    **ref_mfa,
                )
            )

    ls = _dato(m, "login_security")
    if ls is None:
        out.append(
            _nv(
                "MRK-03",
                "meraki",
                eq,
                "Seguridad de acceso al Dashboard",
                (m.get("login_security") or {}).get("error"),
            )
        )
    else:
        controles = [
            (
                "MRK-03",
                "enforceTwoFactorAuth",
                "2FA obligatorio para toda la organización",
                "Alta",
                ref_mfa,
            ),
            (
                "MRK-04",
                "enforceAccountLockout",
                "Bloqueo tras intentos fallidos",
                "Media",
                dict(cis="6.2", iso="8.5"),
            ),
            (
                "MRK-05",
                "enforceIdleTimeout",
                "Cierre de sesión por inactividad",
                "Media",
                dict(cis="4.3", iso="8.5"),
            ),
            (
                "MRK-06",
                "enforceStrongPasswords",
                "Contraseñas robustas obligatorias",
                "Baja",
                dict(cis="5.2", iso="5.17"),
            ),
            (
                "MRK-07",
                "enforceLoginIpRanges",
                "Acceso al Dashboard solo desde IP permitidas",
                "Baja",
                dict(cis="6.7", iso="8.5"),
            ),
        ]
        for id_, campo, titulo, sev, ref in controles:
            if ls.get(campo):
                out.append(_ok(id_, "meraki", eq, titulo, "Activado.", **ref))
            else:
                out.append(
                    _falla(
                        id_,
                        "meraki",
                        eq,
                        f"{titulo}: desactivado",
                        sev,
                        f"{campo} = false",
                        "Activarlo en Organization → Settings → Security.",
                        **ref,
                    )
                )

    fw = _dato(m, "firmware")
    if fw:
        mx = fw.get("products", {}).get("appliance", {})
        actual = mx.get("currentVersion") or {}
        nuevas = [
            v
            for v in mx.get("availableVersions", [])
            if v.get("releaseType") == "stable"
            and v.get("releaseDate", "") > actual.get("releaseDate", "")
        ]
        ref = dict(cis="7.4", nist="PR.PS-02", iso="8.8", legal=[NCG278])
        # La versión de la red es la que se pide; lo que protege es la que corre cada MX. Un MX
        # antiguo se queda en su máximo (p. ej. MX100 → MX 18.1) aunque la red esté al día.
        mx_eq = [
            d
            for d in (_dato(m, "dispositivos") or [])
            if str(d.get("model", "")).startswith("MX") and d.get("firmware")
        ]
        num_red = re.findall(r"\d+", str(actual.get("shortName", "")))
        atrasados = [d for d in mx_eq if re.findall(r"\d+", str(d["firmware"])) != num_red]
        if nuevas or actual.get("releaseType") not in (None, "stable"):
            out.append(
                _falla(
                    "MRK-08",
                    "meraki",
                    eq,
                    "Firmware del MX desactualizado o no estable",
                    "Alta",
                    f"Actual: {actual.get('shortName')} ({actual.get('releaseType')}); estables "
                    f"más nuevas: "
                    + (", ".join(v.get("shortName", "") for v in nuevas) or "ninguna"),
                    "Programar la actualización a la última versión estable en una ventana "
                    "avisada.",
                    **ref,
                )
            )
        elif num_red and atrasados:
            limites = sorted(
                {
                    f"{d.get('model')} admite hasta {MAX_FIRMWARE_MX[d.get('model')]}"
                    for d in atrasados
                    if d.get("model") in MAX_FIRMWARE_MX
                }
            )
            out.append(
                _falla(
                    "MRK-08",
                    "meraki",
                    eq,
                    "Los MX no corren la versión estable configurada en la red",
                    "Alta",
                    f"La red pide {actual.get('shortName')} (estable); los equipos corren: "
                    + ", ".join(f"{d.get('name')} {d.get('firmware')}" for d in atrasados)
                    + (f". Límite de hardware: {'; '.join(limites)}." if limites else "."),
                    "Si es límite de hardware, reemplazar el equipo por un modelo con soporte "
                    "(MX100 → MX95); si no, revisar por qué no se actualiza (licencia, conexión).",
                    **ref,
                )
            )
        else:
            out.append(
                _ok(
                    "MRK-08",
                    "meraki",
                    eq,
                    "Firmware del MX",
                    f"{actual.get('shortName')} (estable, al día)"
                    + (" y es la que corren los equipos." if mx_eq else "."),
                    **ref,
                )
            )

    l3 = _dato(m, "firewall_l3")
    if l3 is not None:
        reglas = l3.get("rules", [])
        deny = [r for r in reglas if r.get("policy") == "deny"]
        ref = dict(cis="4.4, 13.4", nist="PR.IR-01", iso="8.20, 8.22", legal=[NCG278, L21663])
        if not deny:
            out.append(
                _falla(
                    "MRK-09",
                    "meraki",
                    eq,
                    "Firewall L3 sin ninguna regla de bloqueo",
                    "Alta",
                    f"{len(reglas)} reglas, todas 'allow' (incluida la regla por defecto).",
                    "Segmentar: bloquear entre VLAN por defecto y permitir solo los flujos "
                    "necesarios.",
                    **ref,
                )
            )
        elif any(
            all(str(r.get(k, "any")).lower() == "any" for k in ("protocol", "srcCidr", "destCidr"))
            and str(r.get("destPort", "Any")).lower() == "any"
            for r in deny
        ):
            # Una regla "deny any → any" antes de la "Default rule" de Meraki deja la política
            # por defecto en denegar (lista blanca), aunque la regla por defecto diga allow.
            out.append(
                _ok(
                    "MRK-09",
                    "meraki",
                    eq,
                    "Firewall L3 con denegación explícita",
                    f"{len(deny)} reglas deny, incluida una 'deny any → any' antes de la regla "
                    "por defecto.",
                    **ref,
                )
            )
        else:
            out.append(
                _falla(
                    "MRK-09",
                    "meraki",
                    eq,
                    "Política por defecto del firewall L3 permite todo",
                    "Media",
                    f"{len(deny)} reglas deny, pero la regla final permite todo (lista negra).",
                    "Agregar una regla final 'deny any' y permitir explícitamente lo necesario.",
                    **ref,
                )
            )

    ids = m.get("ids_ips") or {}
    ref_ids = dict(cis="13.3, 13.8", nist="DE.CM-01", iso="8.16", legal=[L21663])
    if ids.get("ok"):
        modo = ids["datos"].get("mode")
        if modo == "prevention":
            out.append(_ok("MRK-10", "meraki", eq, "IDS/IPS", "Modo prevención.", **ref_ids))
        else:
            out.append(
                _falla(
                    "MRK-10",
                    "meraki",
                    eq,
                    f"IDS/IPS en modo '{modo}'",
                    "Alta" if modo == "disabled" else "Media",
                    f"Detección de intrusos: {modo}.",
                    "Activar IPS en modo prevención con el conjunto 'balanced'.",
                    **ref_ids,
                )
            )
    else:
        out.append(
            _nv(
                "MRK-10",
                "meraki",
                eq,
                "IDS/IPS",
                f"{ids.get('error')} (requiere licencia Advanced Security)",
            )
        )

    mal = _dato(m, "malware")
    if mal is None and (m.get("malware") or {}).get("error"):
        out.append(
            _nv(
                "MRK-11",
                "meraki",
                eq,
                "Protección antimalware",
                f"{m['malware']['error']} (requiere licencia Advanced Security)",
            )
        )
    elif mal is not None and mal.get("mode") != "enabled":
        out.append(
            _falla(
                "MRK-11",
                "meraki",
                eq,
                "Protección antimalware desactivada",
                "Media",
                f"AMP: {mal.get('mode')}.",
                "Activar Advanced Malware Protection.",
                cis="10.1",
                nist="DE.CM-01",
                iso="8.7",
            )
        )
    cf = _dato(m, "filtro_contenido")
    if cf is not None and not cf.get("blockedUrlCategories"):
        out.append(
            _falla(
                "MRK-12",
                "meraki",
                eq,
                "Sin filtro de contenido",
                "Baja",
                "No hay categorías bloqueadas.",
                "Bloquear categorías de malware, phishing y botnets.",
                cis="9.3",
                iso="8.23",
            )
        )

    sysl = _dato(m, "syslog")
    ref_sys = dict(cis="8.2, 8.9", nist="DE.CM-01", iso="8.15", legal=[NCG278, L21663, L21459])
    if sysl is not None:
        if sysl.get("servers"):
            out.append(
                _ok(
                    "MRK-13",
                    "meraki",
                    eq,
                    "Envío de registros a syslog",
                    f"{len(sysl['servers'])} servidor(es).",
                    **ref_sys,
                )
            )
        else:
            out.append(
                _falla(
                    "MRK-13",
                    "meraki",
                    eq,
                    "Los MX no envían registros a syslog",
                    "Alta",
                    "No hay servidores syslog configurados.",
                    "Enviar eventos de seguridad, flujos y URLs al syslog del lab (por el túnel).",
                    **ref_sys,
                )
            )

    snmp = _dato(m, "snmp_red") or {}
    snmp_org = _dato(m, "snmp_org") or {}
    if snmp.get("access") == "none" and not snmp_org.get("v2cEnabled"):
        out.append(
            _ok("MRK-14", "meraki", eq, "SNMP", "SNMP desactivado en la red y sin v2c en la org.")
        )
    elif snmp.get("access") == "community" or snmp_org.get("v2cEnabled"):
        out.append(
            _falla(
                "MRK-14",
                "meraki",
                eq,
                "SNMP v2c habilitado",
                "Media",
                "SNMP con comunidad (sin cifrado ni autenticación fuerte).",
                "Usar SNMPv3 o desactivarlo.",
                cis="4.6",
                iso="8.21",
            )
        )

    al = _dato(m, "alertas")
    if al is not None:
        dest = al.get("defaultDestinations", {})
        if not (
            dest.get("emails")
            or dest.get("allAdmins")
            or dest.get("httpServerIds")
            or dest.get("snmp")
        ):
            out.append(
                _falla(
                    "MRK-15",
                    "meraki",
                    eq,
                    "Alertas sin destinatarios",
                    "Media",
                    "Nadie recibe las alertas del Dashboard.",
                    "Enviar alertas a los administradores: la Ley 21.663 exige reportar "
                    "incidentes en 3 horas.",
                    cis="8.11",
                    nist="DE.AE-06",
                    iso="5.25",
                    legal=[L21663],
                )
            )

    ws = _dato(m, "warm_spare")
    if ws is not None and ws.get("enabled"):
        out.append(
            _ok(
                "MRK-16",
                "meraki",
                eq,
                "Alta disponibilidad entre los dos MX",
                f"Warm spare activo (principal {ws.get('primarySerial')}, respaldo "
                f"{ws.get('spareSerial')}).",
                nist="PR.IR-03",
                iso="8.14",
            )
        )
    elif ws is not None:
        out.append(
            _falla(
                "MRK-16",
                "meraki",
                eq,
                "Sin alta disponibilidad entre los dos MX",
                "Media",
                "Warm spare desactivado.",
                "Configurar el segundo MX como respaldo (warm spare).",
                nist="PR.IR-03",
                iso="8.14",
            )
        )

    peers = _dato(m, "vpn_terceros")
    for p in (peers or {}).get("peers", []):
        texto = f"{p.get('ikeVersion')} {p.get('ipsecPoliciesPreset')} {p.get('ipsecPolicies')}"
        if (
            str(p.get("ikeVersion")) == "1"
            or p.get("ipsecPoliciesPreset") == "default"
            or DEBILES_IPSEC.search(str(p.get("ipsecPolicies")))
        ):
            out.append(
                _falla(
                    f"MRK-17-{p.get('name')}",
                    "meraki",
                    eq,
                    "VPN IPsec con cifrado débil o IKEv1",
                    "Alta",
                    f"Peer {p.get('name')}: {texto}",
                    "IKEv2, AES-256-GCM, SHA-256 o superior y grupo DH 14 o mayor.",
                    cis="3.10",
                    nist="PR.DS-02",
                    iso="8.24",
                    legal=[L21719],
                )
            )
        else:
            out.append(
                _ok(
                    f"MRK-17-{p.get('name')}",
                    "meraki",
                    eq,
                    "Cifrado de la VPN IPsec",
                    f"Peer {p.get('name')}: IKEv{p.get('ikeVersion')}, sin algoritmos débiles.",
                    cis="3.10",
                    nist="PR.DS-02",
                    iso="8.24",
                    legal=[L21719],
                )
            )

    for clave, nombre in (("port_forwarding", "Redirección de puertos"), ("nat_1a1", "NAT 1:1")):
        reglas = (_dato(m, clave) or {}).get("rules", [])

        def _origenes(r: dict) -> list[str]:
            # Port forwarding: allowedIps en la regla. NAT 1:1: dentro de cada allowedInbound.
            ips = list(r.get("allowedIps", []))
            for entrada in r.get("allowedInbound", []):
                ips += entrada.get("allowedIps", [])
            return [str(x).lower() for x in ips]

        abiertas = [r for r in reglas if "any" in _origenes(r)]
        if abiertas:
            out.append(
                _falla(
                    f"MRK-18-{clave}",
                    "meraki",
                    eq,
                    f"{nombre} abierta a cualquier origen",
                    "Alta",
                    f"{len(abiertas)} reglas con allowedIps = any.",
                    "Restringir el origen.",
                    cis="4.4",
                    iso="8.20",
                )
            )

    aj = _dato(m, "ajustes_red") or {}
    if aj.get("remoteStatusPageEnabled"):
        out.append(
            _falla(
                "MRK-19",
                "meraki",
                eq,
                "Página de estado remota habilitada",
                "Media",
                "remoteStatusPageEnabled = true.",
                "Desactivarla.",
                cis="4.8",
                iso="8.20",
            )
        )
    auth_local = (aj.get("localStatusPage") or {}).get("authentication") or {}
    if aj.get("localStatusPageEnabled") and not (
        auth_local.get("enabled") and auth_local.get("passwordSet")
    ):
        out.append(
            _falla(
                "MRK-21",
                "meraki",
                eq,
                "Página de estado local sin contraseña propia",
                "Media",
                f"Página local activa; autenticación {auth_local.get('enabled')}, usuario "
                f"'{auth_local.get('username')}', contraseña propia definida: "
                f"{auth_local.get('passwordSet')}.",
                "Definir una contraseña robusta para la página local (Network-wide → General) o "
                "desactivarla si no se usa.",
                cis="4.7",
                nist="PR.AA-01",
                iso="5.17",
            )
        )

    disp = _dato(m, "dispositivos")
    if disp is not None:
        mx = [d for d in disp if str(d.get("model", "")).startswith("MX")]
        sin_red = [d.get("name") or d.get("serial") for d in mx if not d.get("networkId")]
        out.append(
            _info(
                "MRK-INV",
                "meraki",
                eq,
                "Inventario de MX",
                "; ".join(f"{d.get('name')} {d.get('model')} fw {d.get('firmware')}" for d in mx),
            )
        )
        actual = (
            (((_dato(m, "firmware") or {}).get("products") or {}).get("appliance") or {}).get(
                "currentVersion"
            )
            or {}
        ).get("shortName", "")
        reportan = sorted({str(d.get("firmware")) for d in mx if d.get("firmware")})
        # La red indica "MX 26.1.7.1" y el equipo "wired-26-1-7-1": se comparan solo los números.
        num = re.findall(r"\d+", actual)
        if num and reportan and any(re.findall(r"\d+", f) != num for f in reportan):
            out.append(
                _falla(
                    "MRK-22",
                    "meraki",
                    eq,
                    "Firmware de los MX distinto del configurado en la red",
                    "Baja",
                    f"La red indica {actual}; los equipos reportan: {', '.join(reportan)}.",
                    "Verificar en Organization → Firmware upgrades si la actualización está "
                    "pendiente (un equipo sin licencia o sin conexión no se actualiza).",
                    cis="7.4",
                    nist="PR.PS-02",
                    iso="8.8",
                )
            )
        out += _fin_de_soporte(disp, eq, ahora.date())
        if sin_red:
            out.append(
                _falla(
                    "MRK-20",
                    "meraki",
                    eq,
                    "MX sin asignar a una red",
                    "Media",
                    "Sin red: " + ", ".join(sin_red),
                    "Asignarlo a la red (por ejemplo, como warm spare).",
                    nist="ID.AM-01",
                    iso="5.9",
                )
            )
    return out


# ======================================================================= GitHub


def reglas_github(g: dict) -> list[Hallazgo]:
    eq = f"GitHub {g.get('repo', '')}"
    if "no_verificable" in g:
        return [_nv("GH-00", "github", eq, "Repositorio", g["no_verificable"])]
    out: list[Hallazgo] = []
    info = (g.get("repo_info") or {}).get("datos") or {}
    # Sin permiso de administrador GitHub responde 404 o esconde campos aunque estén activos.
    admin = bool((info.get("permissions") or {}).get("admin"))
    rama = (g.get("rama_info") or {}).get("datos") or {}
    prot = g.get("proteccion") or {}
    ref = dict(cis="16.1", nist="PR.PS-01", iso="8.4, 8.32", legal=[NCG278])
    if rama.get("protected") is False:
        out.append(
            _falla(
                "GH-01",
                "github",
                eq,
                f"La rama {rama.get('name', 'main')} no tiene protección",
                "Media",
                "Cualquiera con permiso de escritura puede subir directo o reescribir su historia. "
                "En repositorios privados, la protección de ramas requiere GitHub Pro/Team.",
                "Dueño del repositorio: activar GitHub Pro gratis con el Student Developer Pack "
                "(GitHub Education) y exigir PR con revisión y sin push forzado. Mientras, "
                "compensar con el acuerdo de PR cortas revisadas.",
                **ref,
            )
        )
    elif rama.get("protected") and not prot.get("ok"):
        out.append(
            _ok(
                "GH-01",
                "github",
                eq,
                "Protección de main",
                "La rama está protegida (el detalle requiere permisos de administrador).",
                **ref,
            )
        )
    elif prot.get("ok"):
        d = prot["datos"]
        revisiones = d.get("required_pull_request_reviews")
        forzar = (d.get("allow_force_pushes") or {}).get("enabled")
        if revisiones and not forzar:
            out.append(
                _ok(
                    "GH-01",
                    "github",
                    eq,
                    "Protección de main",
                    "PR con revisión obligatoria y sin push forzado.",
                    **ref,
                )
            )
        else:
            out.append(
                _falla(
                    "GH-01",
                    "github",
                    eq,
                    "Protección de main incompleta",
                    "Media",
                    f"Revisión obligatoria: {bool(revisiones)}; push forzado permitido: "
                    f"{bool(forzar)}.",
                    "Exigir PR con 1 revisión y bloquear el push forzado.",
                    **ref,
                )
            )
    elif prot.get("error") == "HTTP 403":
        out.append(
            _falla(
                "GH-01",
                "github",
                eq,
                "main sin protección (no disponible en el plan)",
                "Media",
                "La protección de ramas no está disponible para repositorios privados en el plan "
                "gratuito.",
                "Compensar con el acuerdo de PR cortas y revisión, o evaluar GitHub Pro/Education.",
                **ref,
            )
        )
    else:
        out.append(
            _falla(
                "GH-01",
                "github",
                eq,
                "main sin protección",
                "Alta",
                "Cualquiera con escritura puede subir directo a main o reescribir su historia.",
                "Activar protección de rama: PR obligatoria, revisión y sin push forzado.",
                **ref,
            )
        )

    sa = info.get("security_and_analysis") or {}
    escaneo = (sa.get("secret_scanning") or {}).get("status")
    if not sa and not admin:
        out.append(
            _nv("GH-02", "github", eq, "Escaneo de secretos", "requiere permisos de administrador")
        )
    elif escaneo != "enabled":
        out.append(
            _falla(
                "GH-02",
                "github",
                eq,
                "Escaneo de secretos de GitHub no activo",
                "Media",
                f"secret_scanning: {escaneo or 'no disponible'}.",
                "Activarlo si el plan lo permite; mientras, detect-secrets en el CI y antes de "
                "cada commit.",
                cis="16.12",
                nist="PR.DS-01",
                iso="5.17",
            )
        )
    alertas = g.get("alertas_vulnerabilidades") or {}
    if alertas.get("ok"):
        out.append(
            _ok("GH-03", "github", eq, "Alertas de dependencias vulnerables", "Dependabot activo.")
        )
    elif alertas.get("error") == "HTTP 404" and not admin:
        out.append(
            _nv(
                "GH-03",
                "github",
                eq,
                "Alertas de dependencias",
                "requiere permisos de administrador (GitHub responde 404 a los demás)",
            )
        )
    elif alertas.get("error") == "HTTP 404":
        out.append(
            _falla(
                "GH-03",
                "github",
                eq,
                "Alertas de dependencias vulnerables desactivadas",
                "Media",
                "Dependabot alerts desactivado"
                + (
                    ""
                    if g.get("archivos", {}).get(".github/dependabot.yml")
                    else "; sin dependabot.yml"
                ),
                "Activar Dependabot alerts y agregar .github/dependabot.yml para pip y GitHub "
                "Actions.",
                cis="7.4, 16.4",
                nist="ID.RA-01",
                iso="8.8",
            )
        )
    else:
        out.append(_nv("GH-03", "github", eq, "Alertas de dependencias", alertas.get("error")))

    colab = _dato(g, "colaboradores")
    if colab is not None:
        out.append(
            _info(
                "GH-04",
                "github",
                eq,
                "Colaboradores y permisos",
                ", ".join(f"{c['login']} ({c['permisos']})" for c in colab),
            )
        )

    ds = g.get("detect_secrets") or {}
    ref_ds = dict(cis="3.11", nist="PR.DS-01", iso="5.17, 8.4", legal=[L21719, NCG278])
    if not ds.get("ok"):
        out.append(_nv("GH-05", "github", eq, "Secretos en el repositorio", ds.get("error")))
    elif ds["hallazgos"]:
        # Las cadenas de alta entropía suelen ser falsos positivos (código en base64);
        # las coincidencias por palabra clave (password, secret...) casi siempre son reales.
        entropia = ("Base64 High Entropy String", "Hex High Entropy String")
        clave = [h for h in ds["hallazgos"] if h["tipo"] not in entropia]
        resto = [h for h in ds["hallazgos"] if h["tipo"] in entropia]

        def _archivos(lista: list[dict]) -> str:
            return ", ".join(sorted({h["archivo"].replace("\\", "/") for h in lista})[:15])

        if clave:
            out.append(
                _falla(
                    "GH-05",
                    "github",
                    eq,
                    "Secretos o contraseñas escritos en el repositorio",
                    "Alta",
                    f"{len(clave)} coincidencias por palabra clave en: {_archivos(clave)}",
                    "Sacar las contraseñas del repositorio (variables de entorno o plantillas "
                    "con marcadores), cambiarlas, y registrar los falsos positivos en "
                    ".secrets.baseline.",
                    **ref_ds,
                )
            )
        if resto:
            out.append(
                _falla(
                    "GH-08",
                    "github",
                    eq,
                    "Cadenas de alta entropía por revisar",
                    "Baja",
                    f"{len(resto)} cadenas (probables falsos positivos: código en base64) en: "
                    f"{_archivos(resto)}",
                    "Revisarlas una vez y registrarlas en .secrets.baseline para que no vuelvan "
                    "a aparecer.",
                    cis="3.11",
                    iso="5.17",
                )
            )
    else:
        out.append(
            _ok(
                "GH-05",
                "github",
                eq,
                "Secretos en el repositorio",
                "detect-secrets sin coincidencias fuera del baseline"
                + (
                    f" ({ds['registrados']} ya revisadas como falsos positivos en "
                    ".secrets.baseline, en: "
                    + ", ".join((ds.get("descontados") or [])[:12])
                    + "). Revisar que ninguno de esos archivos tenga un secreto real."
                    if ds.get("registrados")
                    else "."
                ),
                **ref_ds,
            )
        )

    archivos = g.get("archivos", {})
    if not (archivos.get(".github/CODEOWNERS") or archivos.get("CODEOWNERS")):
        out.append(
            _falla(
                "GH-06",
                "github",
                eq,
                "Sin CODEOWNERS",
                "Baja",
                "No hay dueños definidos por carpeta.",
                "Agregar .github/CODEOWNERS por rol (04_Source_of_Truth → R2, etc.).",
                iso="8.32",
            )
        )
    if g.get("gitignore_env"):
        out.append(_ok("GH-07", "github", eq, ".env excluido de Git", ".gitignore excluye .env."))
    else:
        out.append(
            _falla(
                "GH-07",
                "github",
                eq,
                ".env no está excluido de Git",
                "Alta",
                ".gitignore no ignora .env.",
                "Agregar .env y *.env a .gitignore.",
                cis="3.11",
                iso="5.17",
                legal=[L21719],
            )
        )
    return out


# ======================================================================= entrada


def evaluar(datos: dict) -> list[Hallazgo]:
    """Aplica todas las reglas a lo que se haya recolectado."""
    hallazgos: list[Hallazgo] = []
    entorno = datos.get("entorno", "QA")
    componentes = (
        ("ec2", "EC2", lambda d: reglas_ec2(d, entorno)),
        ("aws", "Cuenta AWS", reglas_aws),
        ("meraki", "Meraki", reglas_meraki),
        ("github", "GitHub", reglas_github),
    )
    for clave, equipo, regla in componentes:
        if clave not in datos:
            continue
        try:
            hallazgos += regla(datos[clave])
        except Exception as exc:  # noqa: BLE001 - un formato inesperado no detiene la auditoría
            hallazgos.append(
                _nv(
                    f"{clave.upper()}-ERR",
                    clave,
                    equipo,
                    "Error al evaluar las reglas",
                    f"{type(exc).__name__}: {exc}. Revisar datos.json y ajustar la regla.",
                )
            )
    hallazgos = _aws01_80_solo_redirige(hallazgos, datos)
    return _mrk13_con_llegada(hallazgos, datos.get("ec2"))


def _eventos_meraki_en_syslog(ec2: Any) -> dict | None:
    """Eventos de Meraki que el recolector contó en el syslog central (None si no hay datos)."""
    lista = ((ec2 or {}).get("contenedores") or {}).get("lista") or []
    for c in lista:
        if c.get("tipo") == "syslog":
            return (c.get("detalle") or {}).get("eventos_meraki")
    return None


def _mrk13_con_llegada(hallazgos: list[Hallazgo], ec2: Any) -> list[Hallazgo]:
    """MRK-13 no se cumple solo con configurar: exige eventos recientes en el registro central.

    Con syslog nativo y eventos → cumple; sin eventos → falla. Sin syslog nativo pero con eventos
    del recolector por API (M4) en las últimas 24 h → compensado (sin flujos ni URL).
    """
    i = next((k for k, h in enumerate(hallazgos) if h.id == "MRK-13"), None)
    if i is None:
        return hallazgos
    h = hallazgos[i]
    ev = _eventos_meraki_en_syslog(ec2)
    if ev is None:
        nota = " Llegada al registro central no verificable (sin datos de la EC2)."
        hallazgos[i] = replace(h, evidencia=h.evidencia + nota)
        return hallazgos
    horas = ev.get("horas_ultimo")
    recientes = bool(ev.get("lineas")) and horas is not None and horas <= 24
    llegada = (
        f"{ev['lineas']} eventos de Meraki en el registro central; el último hace {horas} h."
        if ev.get("lineas")
        else "Sin eventos de Meraki en el registro central."
    )
    if h.estado == "cumple" and not recientes:
        hallazgos[i] = replace(
            h,
            estado="falla",
            severidad="Alta",
            titulo="Syslog de los MX configurado, pero no llegan eventos",
            evidencia=f"{h.evidencia} {llegada}",
            recomendacion="Revisar el destino y el túnel: la configuración sola no es evidencia.",
        )
    elif h.estado == "falla" and recientes:
        hallazgos[i] = replace(
            h,
            estado="compensado",
            severidad="Baja",
            titulo="Sin syslog nativo en los MX; compensado por el recolector de la API",
            evidencia=f"Sin servidores syslog en Meraki. {llegada} (control M4, cada 5 min).",
            recomendacion="Configurar syslog nativo por el túnel al pasar a PRD: flujos y URL "
            "solo llegan por esa vía.",
        )
    else:
        hallazgos[i] = replace(h, evidencia=f"{h.evidencia} {llegada}")
    return hallazgos
