#!/usr/bin/env python3
"""Recolector de auditoría NetEnforcer: se ejecuta en la EC2 (como root, vía SSM).

Solo lectura: usa comandos de consulta (show, -save, inspect, stat, grep). La única excepción
es la sonda de las acciones del NOC: un POST a un equipo inexistente con una confirmación
inválida, que la API rechaza antes de tocar nada; solo se guarda el código HTTP.
Nunca devuelve secretos: los reemplaza por <oculto> o informa solo si existen.
Solo biblioteca estándar, compatible con Python 3.6+ (Ubuntu de la EC2).

Salida: /tmp/ne-audit/datos.json.gz
"""

import calendar
import gzip
import json
import os
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request

VERSION = "9"  # v9 (06/11): segundo MFA del NOC por rol en el código (DSH-04, PR #194)
PREFIJO_CLAB = "clab-netenforcer-dev-"
SALIDA = "/tmp/ne-audit/datos.json.gz"

_SECRETO = re.compile(
    r"\b(password|secret|md5|authentication-key|key-string|community)(\s+)(\d+\s+)?\S+",
    re.IGNORECASE,
)


def ocultar(texto):
    """Reemplaza el valor de contraseñas y claves por <oculto>."""

    def _rep(m):
        return m.group(1) + m.group(2) + (m.group(3) or "") + "<oculto>"

    return _SECRETO.sub(_rep, texto or "")


def run(cmd, timeout=25):
    """Ejecuta un comando y devuelve (código, salida). Nunca lanza excepción."""
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            timeout=timeout,
        )
        return p.returncode, p.stdout.strip()
    except Exception as exc:  # noqa: BLE001 - el recolector no debe caerse
        return 127, "error: {}".format(exc)


def certificado_nginx(nginx):
    """Emisor, sujeto y vencimiento del certificado que publica nginx (DSH-06, recolector v8).

    Autofirmado = el emisor es el mismo sujeto: nadie de confianza lo respalda. No se guarda el
    certificado ni la clave; solo esos tres datos.
    """
    m = re.search(r"^\s*ssl_certificate\s+([^;\s]+);", nginx, re.MULTILINE)
    if not m:
        return {}
    ruta = m.group(1)
    rc, out = run(["openssl", "x509", "-noout", "-issuer", "-subject", "-enddate", "-in", ruta])
    if rc != 0:
        return {"ruta": ruta, "error": out[-160:]}
    campos = dict(linea.split("=", 1) for linea in out.splitlines() if "=" in linea)
    emisor = campos.get("issuer", "").strip()
    sujeto = campos.get("subject", "").strip()
    return {
        "ruta": ruta,
        "emisor": emisor,
        "vence": campos.get("notAfter", "").strip(),
        "autofirmado": bool(emisor) and emisor == sujeto,
    }


def sh(comando, timeout=25):
    return run(["sh", "-c", comando], timeout)


def dexec(contenedor, comando, timeout=25):
    return run(["docker", "exec", contenedor, "sh", "-c", comando], timeout)


def os_release(texto):
    for linea in texto.splitlines():
        if linea.startswith("PRETTY_NAME="):
            return linea.split("=", 1)[1].strip().strip('"')
    return ""


def parse_puertos(texto):
    """Interpreta la salida de `ss -tulpn` o `netstat -tulpn`."""
    puertos = []
    for linea in texto.splitlines():
        partes = linea.split()
        if len(partes) < 4 or partes[0] not in ("tcp", "udp", "tcp6", "udp6"):
            continue
        # ss: Netid State Recv Send Local Peer [Process] ; netstat: Proto Recv Send Local ...
        local = partes[4] if partes[1] in ("LISTEN", "UNCONN") else partes[3]
        if partes[0].startswith("udp") or "LISTEN" in partes or "UNCONN" in partes:
            proceso = ""
            m = re.search(r'users:\(\("([^"]+)"', linea) or re.search(r"\d+/(\S+)", linea)
            if m:
                proceso = m.group(1)
            puertos.append({"proto": partes[0][:3], "local": local, "proceso": proceso})
    return puertos


def puertos_host():
    rc, out = sh("ss -H -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null")
    return parse_puertos(out)


def puertos_contenedor(c):
    _, out = dexec(c, "ss -H -tulpn 2>/dev/null || netstat -tulpn 2>/dev/null")
    return parse_puertos(out)


def leer(ruta):
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


# ------------------------------------------------------------------ host EC2


API_NOC = "http://127.0.0.1:8000"
EQUIPO_SONDA = "__auditoria_r4__"


def sonda_accion_noc(accion, base=API_NOC):
    """Código HTTP de una acción del NOC llamada sin sesión, directo a la API (sin nginx).

    Sin efecto: el equipo no existe y la confirmación no coincide, así que la API la rechaza
    antes de tocar nada. 401/403 = exige sesión; 400/404/422 = la acción no exige sesión.
    """
    cuerpo = json.dumps({"confirm": "no-coincide", "operator": "", "reason": ""}).encode()
    pedido = urllib.request.Request(
        "{}/api/devices/{}/{}".format(base, EQUIPO_SONDA, accion),
        data=cuerpo,
        # X-Requested-With: la API exige esta cabecera en toda escritura (CSRF); sin ella el 403
        # no probaría que falta la sesión.
        headers={"Content-Type": "application/json", "X-Requested-With": "NetEnforcer"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:  # noqa: BLE001 — API caída o sin red: no verificable
        return None


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401 — no seguir: interesa el 301
        return None


def sonda_http_80(rutas=("/", "/api/devices"), base="http://127.0.0.1"):
    """Respuesta del puerto 80 sin seguir redirecciones (AWS-01 tcp/80).

    Devuelve {ruta: [código, Location]}; None si no responde. Solo GET, sin cuerpo.
    """
    abridor = urllib.request.build_opener(_SinRedireccion)
    salida = {}
    for ruta in rutas:
        try:
            with abridor.open(base + ruta, timeout=10) as r:
                salida[ruta] = [r.status, r.headers.get("Location")]
        except urllib.error.HTTPError as exc:
            salida[ruta] = [exc.code, exc.headers.get("Location") if exc.headers else None]
        except Exception:  # noqa: BLE001 — nginx caído o sin red: no verificable
            salida[ruta] = None
    return salida


# Cuentas del NOC (DSH-02 a DSH-05): solo columnas sin secretos (nunca el hash ni el secreto MFA).
_NOC_COLUMNAS = (
    "'usuario', username, 'rol', role, 'activa', active, 'mfa', mfa_enrolled, "
    "'ultimo_ingreso', to_char(last_login_at, 'YYYY-MM-DD')"
)


def _consulta_noc(segundo_mfa):
    extra = ", 'segundo_mfa', sot_step_up" if segundo_mfa else ""
    return (
        "SELECT coalesce(json_agg(json_build_object({}{}) ORDER BY username), '[]') "
        "FROM auth_users".format(_NOC_COLUMNAS, extra)
    )


def noc_usuarios(contenedor=PREFIJO_CLAB + "db-sot"):
    """Cuentas del NOC leídas de auth_users (PostgreSQL de db-sot), solo con SELECT.

    Si la base es anterior a la PR #170 (sin sot_step_up), repite sin esa columna y lo marca
    como None (no verificable). Devuelve {"ok", "usuarios" | "error"}.
    """
    base = ["docker", "exec", contenedor, "psql", "-U", "netenforcer", "-d", "sot_history", "-At"]
    rc, salida = run(base + ["-c", _consulta_noc(True)])
    if rc != 0 and "sot_step_up" in salida:
        rc, salida = run(base + ["-c", _consulta_noc(False)])
    if rc != 0:
        return {"ok": False, "error": salida.splitlines()[-1][:200] if salida else "sin salida"}
    try:
        usuarios = json.loads(salida or "[]")
    except ValueError:
        return {"ok": False, "error": "respuesta no es JSON"}
    for u in usuarios:
        u.setdefault("segundo_mfa", None)
    return {"ok": True, "usuarios": usuarios}


RUTAS_NOC = "/opt/netenforcer/app/03_Codigo_Fuente/src/netenforcer/dashboard/auth/routes.py"
# PR #194: el segundo MFA de Actualizar SoT lo pide todo administrador por su rol.
_STEP_UP_POR_ROL = re.compile(
    r"def needs_step_up\(.*?return[^\n]*role[\"']\)\s*==\s*[\"']admin[\"']", re.DOTALL
)


def step_up_por_rol(ruta=RUTAS_NOC):
    """True si el NOC instalado pide el segundo MFA a todo administrador (None: no se leyó)."""
    texto = leer(ruta)
    if texto is None:
        return None
    return bool(_STEP_UP_POR_ROL.search(texto))


def recolectar_host():
    datos = {"hostname": socket.gethostname()}
    datos["so"] = os_release(leer("/etc/os-release") or "")
    datos["kernel"] = run(["uname", "-r"])[1]

    rc, out = sh("apt list --upgradable 2>/dev/null")
    if rc == 0:
        lineas = [x for x in out.splitlines() if "/" in x]
        datos["paquetes_pendientes"] = len(lineas)
        datos["parches_seguridad"] = len([x for x in lineas if "-security" in x])
    else:
        datos["paquetes_pendientes"] = None
        datos["parches_seguridad"] = None
    auto = leer("/etc/apt/apt.conf.d/20auto-upgrades") or ""
    datos["actualizaciones_automaticas"] = (
        bool(re.search(r'Unattended-Upgrade\s+"1"', auto))
        and run(["dpkg", "-s", "unattended-upgrades"])[0] == 0
    )

    # Ubuntu 24.04 activa SSH por socket (ssh.socket): el servicio puede figurar inactivo.
    ssh_activo = sh(
        "systemctl is-active ssh; systemctl is-active sshd; systemctl is-active ssh.socket"
    )[1].splitlines()
    datos["ssh_activo"] = "active" in ssh_activo
    claves = ("permitrootlogin", "passwordauthentication")
    rc, out = run(["sshd", "-T"])
    cfg = {}
    if rc == 0:
        for linea in out.splitlines():
            partes = linea.split(None, 1)
            if len(partes) == 2 and partes[0] in claves:
                cfg[partes[0]] = partes[1]
    else:
        # sshd -T falla si el servicio nunca arrancó (/run/sshd): se leen los archivos.
        # sshd usa el primer valor que encuentra; los .d se leen antes que el principal.
        _, texto = sh("cat /etc/ssh/sshd_config.d/*.conf /etc/ssh/sshd_config 2>/dev/null")
        for linea in texto.splitlines():
            partes = linea.strip().split(None, 1)
            if len(partes) == 2 and partes[0].lower() in claves and partes[0].lower() not in cfg:
                cfg[partes[0].lower()] = partes[1].strip().lower()
        if cfg:
            cfg["fuente"] = "archivos"
    datos["ssh_config"] = cfg

    datos["puertos"] = puertos_host()
    datos["ufw"] = sh("ufw status 2>/dev/null | head -1")[1]
    datos["iptables_input_policy"] = sh("iptables -S INPUT 2>/dev/null | head -1")[1]
    datos["hora_sincronizada"] = sh("timedatectl show -p NTPSynchronized --value")[1] == "yes"
    datos["auditd_activo"] = sh("systemctl is-active auditd")[1] == "active"
    sudo = sh("getent group sudo | cut -d: -f4")[1]
    datos["usuarios_sudo"] = [u for u in sudo.split(",") if u]
    datos["ssm_agent"] = sh(
        "snap list amazon-ssm-agent 2>/dev/null | tail -1 | awk '{print $2}' "
        "|| amazon-ssm-agent --version 2>/dev/null"
    )[1]

    env = "/opt/netenforcer/app/.env"
    ne = {"env_existe": os.path.isfile(env)}
    if ne["env_existe"]:
        ne["env_modo"] = oct(os.stat(env).st_mode & 0o777)[2:]
        ne["meraki_key_presente"] = bool(
            re.search(r"^MERAKI_API_KEY=.{8,}", leer(env) or "", re.MULTILINE)
        )
    ne["cron_pipeline"] = os.path.isfile("/etc/cron.d/netenforcer-pipeline")
    rc, nginx = run(["nginx", "-T"])
    ne["nginx_instalado"] = rc == 0
    ne["nginx_escucha_80"] = bool(re.search(r"listen\s+(\[::\]:)?80\b", nginx))
    ne["nginx_tls"] = "ssl_certificate" in nginx and bool(re.search(r"listen\s+\S*443", nginx))
    ne["nginx_cert"] = certificado_nginx(nginx) if ne["nginx_tls"] else {}
    ne["api_acciones_sin_sesion"] = {
        accion: sonda_accion_noc(accion) for accion in ("sot/refresh", "rollback")
    }
    ne["noc_usuarios"] = noc_usuarios()
    ne["noc_step_up_por_rol"] = step_up_por_rol()
    ne["http_80"] = sonda_http_80() if ne["nginx_escucha_80"] else {}
    datos["netenforcer"] = ne
    datos["inventario"] = inventario_host()
    datos["acceso_lab"] = recolectar_acceso()
    return datos


# Login RADIUS de los equipos del lab (PR #171): quién entra y si el cambio queda atribuido.
NE_ACCESO = "/usr/local/bin/ne-acceso"
CLI_WEB = "/opt/netenforcer/cli-web/start-cli-web.sh"
SYSLOG_HOST = "/opt/netenforcer/lab/syslog/logs/messages"
LINEAS_SYSLOG = 20000
_LOGIN = re.compile(r"device-auth: login success user=(\S+) host=(\S+).*source=ne-acceso")
_CAMBIO = re.compile(r"device-config: config change by=(\S+) host=(\S+).*source=ne-acceso")


def contar_accesos(texto):
    """Por equipo: inicios de sesión y líneas cambiadas con usuario (solo nombres de cuenta)."""
    equipos = {}
    for linea in texto.splitlines():
        m = _LOGIN.search(linea)
        clave = "logins"
        if not m:
            m = _CAMBIO.search(linea)
            clave = "cambios"
        if not m:
            continue
        usuario, equipo = m.group(1), m.group(2)
        e = equipos.setdefault(equipo, {"logins": 0, "cambios": 0, "usuarios": []})
        e[clave] += 1
        if usuario not in e["usuarios"]:
            e["usuarios"].append(usuario)
    return equipos


def recolectar_acceso():
    script = leer(NE_ACCESO) or ""
    cli = leer(CLI_WEB)
    _, syslog = sh("tail -n {} {} 2>/dev/null".format(LINEAS_SYSLOG, SYSLOG_HOST), 40)
    return {
        "ne_acceso": bool(script),
        "ne_acceso_sh": 'MODE="sh"' in script,
        "cli_web": cli is not None,
        "cli_web_por_login": bool(cli) and ("ne-auth-vtysh.sh" in cli or "ne-acceso" in cli),
        "syslog_existe": os.path.isfile(SYSLOG_HOST),
        "lineas_revisadas": LINEAS_SYSLOG,
        "equipos": contar_accesos(syslog),
    }


def _unidades(comando):
    """Nombres de unidades de un listado de systemctl (salta la marca ● de las fallidas)."""
    rc, out = sh(comando + " --plain --no-legend --no-pager 2>/dev/null")
    nombres = set()
    for linea in out.splitlines():
        unidad = next((t for t in linea.split() if "." in t), None)
        if unidad:
            nombres.add(unidad)
    return sorted(nombres)


def inventario_host():
    """Lo que corre o está instalado en el servidor, para compararlo con lo declarado (EC2-14)."""
    cron_d = (
        sorted(n for n in os.listdir("/etc/cron.d") if not n.startswith("."))
        if (os.path.isdir("/etc/cron.d"))
        else []
    )
    spool = "/var/spool/cron/crontabs"
    crontabs = sorted(os.listdir(spool)) if os.path.isdir(spool) else []
    return {
        "servicios_activos": _unidades("systemctl list-units --type=service --state=running"),
        "servicios_habilitados": _unidades(
            "systemctl list-unit-files --type=service --state=enabled"
        ),
        "timers": _unidades("systemctl list-units --type=timer --all"),
        "cron_d": cron_d,
        "crontabs_usuarios": crontabs,
        "paquetes": sorted(
            p for p in sh("dpkg-query -W -f='${Package}\\n' 2>/dev/null")[1].split() if p
        ),
    }


# ------------------------------------------------------------------ contenedores


def tipo_contenedor(nodo, imagen):
    imagen = imagen.lower()
    if "frr" in imagen:
        return "frr"
    if nodo.startswith("fw"):
        return "fw"
    if "radius" in imagen:
        return "radius"
    if "syslog" in imagen:
        return "syslog"
    if nodo.startswith("host"):
        return "host"
    return "otro"


def recolectar_frr(c):
    return {
        "version": dexec(c, "vtysh -c 'show version' | head -1")[1],
        "running": ocultar(dexec(c, "vtysh -c 'show running-config'", 40)[1]),
        "vecinos_ospf": dexec(c, "vtysh -c 'show ip ospf neighbor'")[1],
        # El aviso legal (banner motd) es de vtysh: vive en vtysh.conf, no en show running-config.
        "vtysh_conf": ocultar(dexec(c, "cat /etc/frr/vtysh.conf")[1]),
    }


def recolectar_fw(c):
    sysctl = {}
    for clave in (
        "net.ipv4.ip_forward",
        "net.ipv4.conf.all.rp_filter",
        "net.ipv4.conf.all.accept_redirects",
        "net.ipv4.conf.all.log_martians",
        "net.ipv6.conf.all.disable_ipv6",
    ):
        ruta = "/proc/sys/" + clave.replace(".", "/")
        sysctl[clave] = dexec(c, "cat {} 2>/dev/null".format(ruta))[1]
    rc6, v6 = dexec(c, "ip6tables-save 2>/dev/null")
    return {
        "iptables_save": dexec(c, "iptables-save 2>/dev/null")[1],
        "ip6tables_save": v6 if rc6 == 0 else None,
        "sysctl": sysctl,
    }


def recolectar_radius(c):
    clientes = (
        "for f in /etc/raddb/clients.conf /etc/freeradius/3.0/clients.conf "
        "/etc/freeradius/clients.conf; do [ -f $f ] && echo $f && break; done"
    )
    usuarios = (
        "for f in /etc/raddb/mods-config/files/authorize /etc/freeradius/3.0/mods-config/files/"
        "authorize /etc/raddb/users; do [ -f $f ] && echo $f && break; done"
    )
    f_cli = dexec(c, clientes)[1]
    f_usr = dexec(c, usuarios)[1]
    datos = {
        "version": dexec(c, "(radiusd -v || freeradius -v) 2>/dev/null | head -1")[1],
        "clients_conf": f_cli,
    }
    if f_cli:
        datos["secreto_por_defecto"] = (
            dexec(c, "grep -Eq '^[^#]*secret\\s*=\\s*testing123' {}".format(f_cli))[0] == 0
        )
        datos["clientes"] = int(
            dexec(c, "grep -Ec '^\\s*client\\s' {} || true".format(f_cli))[1] or 0
        )
    if f_usr:
        datos["usuarios_texto_plano"] = int(
            dexec(c, "grep -Ec '^[^#]*Cleartext-Password' {} || true".format(f_usr))[1] or 0
        )
        # Solo el nombre de cada cuenta (primera palabra de la línea), nunca su clave o hash.
        nombres = dexec(
            c,
            "grep -E '^[A-Za-z0-9._-]+[[:space:]]' {} | awk '{{print $1}}' | sort -u".format(f_usr),
        )[1]
        datos["usuarios"] = [n for n in nombres.splitlines() if re.match(r"^[A-Za-z0-9._-]+$", n)]
    return datos


# Eventos de los MX y MS en el registro central (syslog nativo o recolector M4 por la API).
MERAKI_EN_SYSLOG = "meraki-[^ ]+ meraki-(appliance|switch|seguridad):"


def horas_desde_ultimo(lineas, ahora=None):
    """Horas desde la línea syslog más reciente (encabezado 'Oct 28 17:32:43', sin año)."""
    ahora = time.time() if ahora is None else ahora
    anio = time.gmtime(ahora).tm_year
    edades = []
    for linea in lineas:
        try:
            t = calendar.timegm(
                time.strptime("{} {}".format(anio, linea[:15]), "%Y %b %d %H:%M:%S")
            )
        except ValueError:
            continue
        if t > ahora + 86400:  # diciembre leído en enero: es del año anterior
            t = calendar.timegm(
                time.strptime("{} {}".format(anio - 1, linea[:15]), "%Y %b %d %H:%M:%S")
            )
        edades.append((ahora - t) / 3600)
    return round(min(edades), 1) if edades else None


def eventos_meraki_syslog(c):
    """Cuántos eventos de Meraki hay en los dos últimos archivos del registro y su antigüedad."""
    archivos = "cd /var/log && cat $(ls -t messages messages-2* 2>/dev/null | grep -v gz | head -2)"
    salida = dexec(c, "{} 2>/dev/null | grep -E '{}'".format(archivos, MERAKI_EN_SYSLOG))[1]
    lineas = [x for x in salida.splitlines() if x.strip()]
    return {"lineas": len(lineas), "horas_ultimo": horas_desde_ultimo(lineas)}


PERIODOS = {"daily": 1, "weekly": 7, "monthly": 30, "yearly": 365}


def retencion_logrotate(texto):
    """Días que conserva una configuración de logrotate (rotate N × período)."""
    m = re.search(r"^\s*rotate\s+(\d+)", texto, re.M)
    periodo = next((p for p in PERIODOS if re.search(r"^\s*" + p + r"\b", texto, re.M)), "daily")
    return (int(m.group(1)) if m else 0) * PERIODOS[periodo], periodo


def logrotate_host(carpeta, base="/etc/logrotate.d"):
    """Configuración de logrotate del host que rota `carpeta` (None si no hay)."""
    if not carpeta or not os.path.isdir(base):
        return None
    for nombre in sorted(os.listdir(base)):
        texto = leer(os.path.join(base, nombre)) or ""
        if carpeta.rstrip("/") + "/" in texto:
            dias, periodo = retencion_logrotate(texto)
            return {"archivo": os.path.join(base, nombre), "dias": dias, "periodo": periodo}
    return None


def recolectar_syslog(c):
    conf = "/etc/syslog-ng/syslog-ng.conf"
    return {
        "recibe_udp": dexec(c, "grep -Eq 'udp\\(|transport\\(\"?udp|network\\(' {}".format(conf))[0]
        == 0,
        "tls": dexec(c, "grep -q 'tls(' {}".format(conf))[0] == 0,
        "logrotate": dexec(c, "command -v logrotate >/dev/null && ls /etc/logrotate.d")[0] == 0,
        "messages": dexec(c, "stat -c '%a %s' /var/log/messages 2>/dev/null")[1],
        "eventos_meraki": eventos_meraki_syslog(c),
    }


def recolectar_host_lab(c):
    return {
        "usuarios_shell": [
            u
            for u in dexec(c, "grep -Ev '(nologin|false)$' /etc/passwd | cut -d: -f1")[1].split()
            if u
        ]
    }


NETNS_ADDR = "/opt/netenforcer/app/05_Laboratorio/dev/propuesta_ha/netns-addr.conf"


def ipv4_contenedor(pid):
    """Interfaz → IPv4/prefijo del contenedor, leído desde el host con nsenter (algunos nodos no
    traen la herramienta ip). Solo lectura."""
    if not pid:
        return {}
    rc, out = run(["nsenter", "-t", str(pid), "-n", "ip", "-4", "-o", "addr", "show"])
    ips = {}
    for linea in out.splitlines() if rc == 0 else []:
        partes = linea.split()
        if len(partes) >= 4 and partes[2] == "inet":
            ips.setdefault(partes[1].split("@")[0], []).append(partes[3])
    return ips


def leer_netns_addr(ruta=NETNS_ADDR):
    """IP de datos declaradas para el lab: [(nodo, interfaz, dirección/prefijo)]; None si falta."""
    texto = leer(ruta)
    if texto is None:
        return None
    filas = []
    for linea in texto.splitlines():
        partes = linea.split("#", 1)[0].split()
        if len(partes) >= 3:
            filas.append(partes[:3])
    return filas


def recolectar_contenedores():
    # -a: un contenedor detenido (p. ej. RADIUS caído) no debe desaparecer de la auditoría.
    rc, out = run(["docker", "ps", "-a", "--format", "{{.Names}}|{{.Image}}|{{.State}}"])
    if rc != 0:
        return {"error": out, "lista": []}
    lista = []
    for linea in out.splitlines():
        if "|" not in linea:
            continue
        nombre, imagen, estado = (linea.split("|", 2) + ["running"])[:3]
        nodo = nombre.replace(PREFIJO_CLAB, "", 1) if nombre.startswith(PREFIJO_CLAB) else nombre
        tipo = tipo_contenedor(nodo, imagen)
        c = {
            "nombre": nombre,
            "nodo": nodo,
            "imagen": imagen,
            "tipo": tipo,
            "estado": estado,
            "del_lab": nombre.startswith(PREFIJO_CLAB),
        }
        origen = {}  # destino → carpeta del host de cada montaje
        pid = 0
        rc, ins = run(["docker", "inspect", nombre])
        if rc == 0:
            try:
                info = json.loads(ins)[0]
                pid = int((info.get("State") or {}).get("Pid") or 0)
                hc = info.get("HostConfig", {})
                c["privilegiado"] = bool(hc.get("Privileged"))
                c["red"] = hc.get("NetworkMode", "")
                c["cap_add"] = hc.get("CapAdd") or []
                c["montajes"] = [m.get("Destination", "") for m in info.get("Mounts", [])]
                origen = {m.get("Destination"): m.get("Source") for m in info.get("Mounts", [])}
                c["docker_sock"] = any(
                    "docker.sock" in (m.get("Source", "") or "") for m in info.get("Mounts", [])
                )
            except (ValueError, IndexError):
                pass
        if estado != "running":
            # Detenido: no se puede entrar con docker exec; las reglas lo informan (EC2-13).
            lista.append(c)
            continue
        c["so"] = os_release(dexec(nombre, "cat /etc/os-release 2>/dev/null")[1])
        c["puertos"] = puertos_contenedor(nombre)
        c["ipv4"] = ipv4_contenedor(pid)
        detalle = {
            "frr": recolectar_frr,
            "fw": recolectar_fw,
            "radius": recolectar_radius,
            "syslog": recolectar_syslog,
            "host": recolectar_host_lab,
        }.get(tipo)
        if detalle:
            c["detalle"] = detalle(nombre)
        if tipo == "syslog" and c.get("detalle") is not None:
            # Los registros viven en una carpeta del host montada en /var/log: su rotación se
            # configura en el host (logrotate del contenedor no aplica a esa carpeta).
            c["detalle"]["logrotate_host"] = logrotate_host(origen.get("/var/log"))
        lista.append(c)
    return {"lista": lista, "netns_addr": leer_netns_addr()}


def main():
    inicio = time.time()
    datos = {
        "meta": {
            "recolector_version": VERSION,
            "fecha_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
        "host": recolectar_host(),
        "docker_version": run(["docker", "version", "--format", "{{.Server.Version}}"])[1],
        "contenedores": recolectar_contenedores(),
    }
    datos["meta"]["duracion_s"] = round(time.time() - inicio, 1)
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with gzip.open(SALIDA, "wt", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    print("OK {}".format(os.path.getsize(SALIDA)))


if __name__ == "__main__":
    main()
