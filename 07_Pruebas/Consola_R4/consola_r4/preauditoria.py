"""Pre-auditoría de infraestructura (solo lectura): evalúa el catálogo de controles contra QA/PRD.

Recolecta hechos en una pasada (un comando SSM a la EC2, la CLI de AWS y GETs a Meraki), evalúa cada
control de 07_Pruebas/Linea_Base_Seguridad/controles.yaml y entrega la matriz de cumplimiento en
pantalla y en Local_NoGit/R4/auditoria/ (evidencia para el informe).
"""

from __future__ import annotations

import json
import tempfile
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
import yaml
from rich.panel import Panel
from rich.table import Table

from consola_r4.nucleo import RAIZ, Contexto, consola, ejecutar, meraki_key

CATALOGO = RAIZ / "07_Pruebas" / "Linea_Base_Seguridad" / "controles.yaml"
SALIDA = RAIZ / "Local_NoGit" / "R4" / "auditoria"

# Script que corre en la EC2 (solo lectura): devuelve los hechos del lab en JSON.
_REMOTO = r"""
import json, os, re, subprocess
X = "clab-netenforcer-dev"
def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout
def dx(n, c):
    return sh(f"docker exec {X}-{n} {c}")
f = {}
VIVOS = set(sh("docker ps --format '{{.Names}}'").split())
f["contenedores"] = sorted(n[len(X) + 1:] for n in VIVOS if n.startswith(X + "-"))
for n in ("fw1", "fwa", "fwb"):
    s = dx(n, "iptables -S")
    f[n] = {"politicas": dict(re.findall(r"^-P (INPUT|FORWARD|OUTPUT) (\w+)", s, re.M)),
            "log_drop": "LOG_DROP" in s and "-j LOG" in s,
            "ipv6_off": dx(n, "sysctl -n net.ipv6.conf.all.disable_ipv6").strip() == "1",
            "redirects_off": dx(n, "sysctl -n net.ipv4.conf.all.accept_redirects").strip() == "0",
            "rp_filter": dx(n, "sysctl -n net.ipv4.conf.all.rp_filter").strip()}
for n in ("r1", "r2", "r3", "r4", "fwa", "fwb"):
    rc = dx(n, "vtysh -c 'show running-config'")
    vc = dx(n, "cat /etc/frr/vtysh.conf")
    d = f.setdefault(n, {})
    d.update({"ospf_p2p": rc.count("ip ospf network point-to-point"),
              "ospf_auth": rc.count("ip ospf authentication message-digest"),
              "log_syslog": "log syslog" in rc,
              "syslog_remoto": "-R" in dx(n, "ps -o args"),
              "ospf_full": dx(n, "vtysh -c 'show ip ospf neighbor'").count("Full"),
              "vtysh_clave": bool(re.search(r"^(password|enable password)\b", rc, re.M)),
              # El aviso legal es de vtysh (vtysh.conf): no aparece en show running-config.
              "banner": bool(re.search(r"^banner motd", rc + "\n" + vc, re.M))})
    if n in ("r1", "r2"):
        d.update({"bgp_in": "route-map RM-ISP-IN in" in rc,
                  "bgp_out": "route-map RM-ISP-OUT out" in rc,
                  "bgp_gtsm": "ttl-security hops 1" in rc, "bgp_maxpref": "maximum-prefix" in rc,
                  "bgp_log": "log-neighbor-changes" in rc})
    if n in ("r3", "r4"):
        d["lan_pasivas"] = rc.count("ip ospf passive")
auth = open("/opt/netenforcer/lab/aaa/radius/authorize.lab").read()
f["radius"] = {"hash": len(re.findall(r"Crypt-Password", auth)),
               "texto_claro": len(re.findall(r"Cleartext-Password", auth))}
ng = open(os.path.realpath("/etc/nginx/sites-enabled/ne-dashboard")).read()
import urllib.error, urllib.request
import ssl
def http(ruta, cuerpo=None, base="http://127.0.0.1:8000", cab=None):
    # Directo a la API (sin nginx) salvo que se indique otra base. Las acciones van a un equipo
    # inexistente con una confirmación inválida: la API las rechaza antes de tocar nada.
    # X-Requested-With: la API la exige en toda escritura (CSRF).
    try:
        req = urllib.request.Request(base + ruta, data=cuerpo, headers={
            "Content-Type": "application/json", "X-Requested-With": "NetEnforcer", **(cab or {})})
        return urllib.request.urlopen(req, timeout=10,
                                      context=ssl._create_unverified_context()).status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:
        return None
def token_servicio():
    for env in ("/opt/netenforcer/app/.env", "/opt/netenforcer/app/03_Codigo_Fuente/.env"):
        try:
            m = re.search(r"^AUTH_SERVICE_TOKEN_FILE=(.+)$", open(env).read(), re.M)
            if m:
                return open(m.group(1).strip().strip('"')).read().strip()
        except OSError:
            pass
    return ""
SONDA = b'{"confirm": "no-coincide", "operator": "", "reason": ""}'
sin_sesion = {"lectura": http("/api/devices"),
              "sot": http("/api/devices/__auditoria_r4__/sot/refresh", SONDA),
              "rollback": http("/api/devices/__auditoria_r4__/rollback", SONDA)}
f["dashboard_sin_sesion"] = sin_sesion
# Token de servicio (solo con login): debe servir directo a la API y NO a través de nginx.
tok = token_servicio()
token = {"existe": bool(tok)}
if tok:
    token["directo"] = http("/api/devices", cab={"X-Service-Token": tok})
    token["nginx"] = http("/api/devices", base="https://127.0.0.1", cab={"X-Service-Token": tok})
f["dashboard_token"] = token  # solo códigos HTTP: el valor del token nunca sale de la EC2
# Inicio de sesión: auth_basic de nginx (provisorio) o sesión exigida por la propia API.
f["dashboard"] = {"https": "listen 443 ssl" in ng,
                  "auth": "auth_basic " in ng or all(c in (401, 403) for c in sin_sesion.values()),
                  "redirect": "return 301 https" in ng, "hsts": "Strict-Transport-Security" in ng,
                  "token_solo_local": not tok or (token["directo"] == 200
                                                  and token["nginx"] in (401, 403))}
# Incluye el archivo rotado anterior (messages.1 o, con dateext, messages-AAAAMMDD sin comprimir):
# justo después de la rotación el actual casi no tiene líneas.
LOGS = "/opt/netenforcer/lab/syslog/logs"
logs = sh(f"cd {LOGS} && cat $(ls -tr messages.1 messages-2* messages 2>/dev/null | grep -v gz "
          "| tail -n 2) 2>/dev/null | tail -n 20000")
f["syslog"] = {"origenes": sorted(set(re.findall(r"^\w{3}\s+\d+ [\d:]+ (\S+)", logs, re.M)))}
try:
    st = os.stat("/etc/netenforcer/secretos.env")
    f["secretos"] = {"permisos": oct(st.st_mode)[-3:], "root": st.st_uid == 0}
except OSError:
    f["secretos"] = {"permisos": None, "root": False}
f["meraki_m4"] = {"cron": os.path.exists("/etc/cron.d/netenforcer-meraki-eventos")}
# RADIUS: secreto de fábrica (testing123) en clients.conf, también después de un reinicio (RAD-01).
rad = next((n for n in sorted(VIVOS) if "radius" in n), "")
cli = sh(f"docker exec {rad} sh -c 'cat /etc/raddb/clients.conf /etc/freeradius/3.0/clients.conf "
         "/etc/freeradius/clients.conf 2>/dev/null'") if rad else ""
f["radius"]["secreto_fabrica"] = bool(re.search(r"^[^#]*secret\s*=\s*testing123", cli, re.M))
f["radius"]["leido"] = bool(cli)
# Switches L2 del lab (bridge Linux): mismo criterio que el extractor del motor (sin lo ni eth0).
L2 = ("for i in /sys/class/net/*; do n=$(basename $i); case $n in lo|eth0) continue;; esac; "
      "[ -d $i/bridge ] && continue; m=none; b=0; [ -e $i/master ] && "
      "m=$(basename $(readlink $i/master)) && b=$(cat /sys/class/net/$m/mtu); "
      "echo $n $(( $(cat $i/flags) & 1 )) $(cat $i/mtu) $m $b; done")
for n in ("acc1", "acc2", "acc3", "sw-transito-aaa"):
    filas = [l.split() for l in dx(n, "sh -c '" + L2 + "'").splitlines() if len(l.split()) == 5]
    # MTU: la del puerto debe ser la de su puente (el drift L2-03 cambia la de un solo puerto).
    f.setdefault(n, {})["l2"] = {"puertos": len(filas),
                                 "abajo": [p for p, a, _, _, _ in filas if a != "1"],
                                 "sin_puente": [p for p, _, _, m, _ in filas if m == "none"],
                                 "mtu": [p for p, _, mt, m, b in filas if m != "none" and mt != b]}
# Servidor (EC2): hora, auditd, firewall de host y la SoT que despliega el arranque del lab.
pol = re.search(r"^-P INPUT (\w+)", sh("iptables -S INPUT"), re.M)
env = sh("systemctl show netenforcer-lab-boot -p Environment --value")
sf = (re.search(r"SOT_FRR=(\S+)", env) or [None, "/opt/netenforcer/lab/sot/frr"])[1]
sot = os.path.dirname(sf)
f["host"] = {"ntp": sh("timedatectl show -p NTPSynchronized --value").strip() == "yes",
             "auditd": sh("systemctl is-active auditd").strip() == "active",
             "input": pol.group(1) if pol else None,
             "host_fw": sh("systemctl is-enabled netenforcer-host-fw").strip(),
             "sot": sot, "sot_frr_fijado": "SOT_FRR=" in env,
             "fw1_rules": os.path.exists(os.path.join(sot, "fw", "fw1.rules"))}
print(json.dumps(f))
"""


def estado_ec2(ctx: Contexto) -> str:
    """Estado de la EC2 del entorno (running, stopped, pending…) o 'error'."""
    cfg = ctx.config
    code, out = ejecutar(
        [
            "aws",
            "ec2",
            "describe-instances",
            "--profile",
            cfg["perfil_aws"],
            "--region",
            cfg["region"],
            "--instance-ids",
            ctx.ec2["id"],
            "--query",
            "Reservations[0].Instances[0].State.Name",
            "--output",
            "text",
        ],
        timeout=40,
    )
    return out.strip() if code == 0 else "error"


def encender_y_esperar(ctx: Contexto, minutos: int = 6) -> bool:
    """Enciende la EC2 del entorno y espera a que SSM la vea en línea (Online)."""
    cfg = ctx.config
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]
    iid = ctx.ec2["id"]
    if estado_ec2(ctx) == "stopped":
        code, out = ejecutar(["aws", "ec2", "start-instances", *base, "--instance-ids", iid])
        if code != 0:
            consola.print(f"[red]No se pudo encender: {out.strip()}[/]")
            return False
    consola.print("Esperando que la instancia quede en running…")
    ejecutar(["aws", "ec2", "wait", "instance-running", *base, "--instance-ids", iid], 300)
    consola.print("Esperando que el agente SSM quede en línea…")
    for _ in range(minutos * 6):
        _, ping = ejecutar(
            [
                "aws",
                "ssm",
                "describe-instance-information",
                *base,
                "--filters",
                f"Key=InstanceIds,Values={iid}",
                "--query",
                "InstanceInformationList[0].PingStatus",
                "--output",
                "text",
            ],
            timeout=40,
        )
        if ping.strip() == "Online":
            consola.print("[green]SSM en línea.[/]")
            return True
        time.sleep(10)
    consola.print("[red]SSM no quedó en línea a tiempo.[/]")
    return False


# Señales de que el lab terminó de levantar (el arranque tarda varios minutos después de SSM).
_LISTO = r"""
X=clab-netenforcer-dev
echo "uptime=$(cut -d. -f1 /proc/uptime)"
echo "ospf_r3=$(docker exec $X-r3 vtysh -c 'show ip ospf neighbor' 2>/dev/null | grep -c Full)"
P=$(for n in fw1 fwa fwb; do docker exec $X-$n iptables -S 2>/dev/null; done)
echo "fw_drop=$(echo "$P" | grep -c '^-P .* DROP')"
"""


def lab_listo(ctx: Contexto) -> dict[str, int]:
    """Señales de arranque del lab: segundos encendida, vecinos OSPF Full en r3 y políticas DROP."""
    salida = _ssm(ctx, _LISTO, intentos=20)
    datos = dict(x.split("=", 1) for x in salida.split() if "=" in x)
    return {k: int(v) if v.isdigit() else 0 for k, v in datos.items()}


ARRANQUE_MAX_S = 600  # el despliegue del lab termina en pocos minutos tras encender la EC2


def estado_arranque(s: dict[str, int]) -> str:
    """'listo' (señales OK) · 'arrancado' (pasó el tiempo de arranque: lo que falte es desviación
    real y la pre-auditoría debe mostrarlo) · 'arrancando' (hay que esperar)."""
    if s.get("ospf_r3", 0) >= 3 and s.get("fw_drop", 0) >= 9:
        return "listo"
    return "arrancado" if s.get("uptime", 0) >= ARRANQUE_MAX_S else "arrancando"


def esperar_lab(ctx: Contexto, minutos: int = 12) -> bool:
    """Espera el arranque del lab: r3 con 3 vecinos OSPF Full y 9 políticas DROP (3 firewalls),
    o 10 minutos encendida (después, las señales que falten son desviaciones a reportar)."""
    for _ in range(minutos * 4):
        s = lab_listo(ctx)
        estado = estado_arranque(s)
        if estado == "listo":
            consola.print(f"[green]Lab listo[/] (encendida hace {s.get('uptime', 0) // 60} min).")
            return True
        if estado == "arrancado":
            consola.print(
                f"[yellow]El lab ya arrancó ({s.get('uptime', 0) // 60} min) pero hay señales "
                f"fuera de la línea base (OSPF Full en r3: {s.get('ospf_r3', 0)}/3 · políticas "
                f"DROP: {s.get('fw_drop', 0)}/9): la pre-auditoría lo mostrará como falla.[/]"
            )
            return True
        consola.print(
            f"  lab arrancando: {s.get('uptime', 0) // 60} min encendida · OSPF Full en r3: "
            f"{s.get('ospf_r3', 0)}/3 · políticas DROP: {s.get('fw_drop', 0)}/9"
        )
        time.sleep(15)
    return False


class SsmDetenido(RuntimeError):
    """La espera de un comando SSM se cortó (Detener o tiempo agotado); el comando se canceló."""


def ssm_cancelar(ctx: Contexto, cid: str) -> None:
    """Cancela un comando SSM en la EC2, para que no siga corriendo cuando la consola lo suelta."""
    cfg = ctx.config
    ejecutar(
        [
            "aws",
            "ssm",
            "cancel-command",
            "--profile",
            cfg["perfil_aws"],
            "--region",
            cfg["region"],
            "--command-id",
            cid,
            "--instance-ids",
            ctx.ec2["id"],
        ],
        timeout=40,
    )


def ssm_en_curso(ctx: Contexto, prefijo: str = "R4") -> list[dict[str, str]]:
    """Comandos SSM de la consola (comentario `R4…`) que siguen corriendo en la EC2 del entorno."""
    cfg = ctx.config
    code, out = ejecutar(
        [
            "aws",
            "ssm",
            "list-commands",
            "--profile",
            cfg["perfil_aws"],
            "--region",
            cfg["region"],
            "--instance-id",
            ctx.ec2["id"],
            "--filters",
            "key=Status,value=InProgress",
            "--query",
            "Commands[].{id:CommandId,comentario:Comment,desde:RequestedDateTime}",
            "--output",
            "json",
        ],
        timeout=60,
    )
    if code != 0:
        raise RuntimeError(f"SSM no disponible: {out.strip()[-200:]}")
    try:
        filas = json.loads(out) or []
    except ValueError:
        return []
    return [f for f in filas if str(f.get("comentario") or "").startswith(prefijo)]


def ssm_ejecutar(
    ctx: Contexto,
    script: str,
    intentos: int = 60,
    comentario: str = "R4 consola",
    detener: Callable[[], bool] | None = None,
) -> tuple[str, str, str]:
    """Ejecuta un script bash por SSM en la EC2 del entorno: (estado, salida, errores).

    Si `detener()` se vuelve verdadero o se agotan los intentos, cancela el comando en la EC2
    (no queda corriendo solo, como en el incidente del 02/11) y lanza `SsmDetenido`.
    """
    cfg = ctx.config
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
        json.dump({"commands": [script]}, tmp)
    code, cid = ejecutar(
        [
            "aws",
            "ssm",
            "send-command",
            *base,
            "--instance-ids",
            ctx.ec2["id"],
            "--document-name",
            "AWS-RunShellScript",
            "--comment",
            comentario,
            "--parameters",
            f"file://{tmp.name}",
            "--query",
            "Command.CommandId",
            "--output",
            "text",
        ],
        timeout=60,
    )
    Path(tmp.name).unlink(missing_ok=True)
    if code != 0:
        raise RuntimeError(f"SSM no disponible: {cid.strip()}")
    for _ in range(intentos):
        time.sleep(3)
        if detener is not None and detener():
            ssm_cancelar(ctx, cid.strip())
            raise SsmDetenido("detenida desde la página: el comando SSM se canceló en la EC2")
        _, out = ejecutar(
            [
                "aws",
                "ssm",
                "get-command-invocation",
                *base,
                "--instance-id",
                ctx.ec2["id"],
                "--command-id",
                cid.strip(),
                "--query",
                "[Status,StandardOutputContent,StandardErrorContent]",
                "--output",
                "json",
            ],
            timeout=40,
        )
        try:
            estado, salida, errores = json.loads(out)
        except ValueError:
            continue
        if estado not in ("Pending", "InProgress", "Delayed"):
            return str(estado), str(salida), str(errores)
    ssm_cancelar(ctx, cid.strip())
    raise SsmDetenido("tiempo agotado: el comando SSM se canceló en la EC2")


def _ssm(ctx: Contexto, script: str, intentos: int = 60) -> str:
    """Script de solo lectura por SSM: devuelve la salida estándar."""
    return ssm_ejecutar(ctx, script, intentos, "R4 pre-auditoria (lectura)")[1]


def hechos_ec2(ctx: Contexto) -> dict[str, Any]:
    """Ejecuta el script remoto por SSM en la EC2 del entorno y devuelve sus hechos."""
    salida = _ssm(ctx, "python3 - <<'PY'\n" + _REMOTO + "\nPY\n")
    return dict(json.loads(salida.strip().splitlines()[-1]))


def hechos_aws(ctx: Contexto) -> dict[str, Any]:
    """SG de la EC2, cifrado de discos, CloudTrail y MFA de usuarios IAM (CLI, solo lectura)."""
    cfg = ctx.config
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]

    def aws(*args: str) -> Any:
        _, out = ejecutar(["aws", *args, *base, "--output", "json"], timeout=60)
        try:
            return json.loads(out)
        except ValueError:
            return None

    inst = aws("ec2", "describe-instances", "--instance-ids", ctx.ec2["id"])
    i = inst["Reservations"][0]["Instances"][0] if inst else {}
    sg_ids = [g["GroupId"] for g in i.get("SecurityGroups", [])]
    reglas = []
    for sg in sg_ids:
        d = aws("ec2", "describe-security-groups", "--group-ids", sg) or {"SecurityGroups": [{}]}
        reglas += d["SecurityGroups"][0].get("IpPermissions", [])
    vols_ids = [
        m["Ebs"]["VolumeId"]
        for e in cfg["ec2"].values()
        for m in (
            (aws("ec2", "describe-instances", "--instance-ids", e["id"]) or {})
            .get("Reservations", [{}])[0]
            .get("Instances", [{}])[0]
            .get("BlockDeviceMappings", [])
        )
    ]
    vols = (aws("ec2", "describe-volumes", "--volume-ids", *vols_ids) or {}).get("Volumes", [])
    trails = (aws("cloudtrail", "describe-trails") or {}).get("trailList", [])
    logging = any(
        (aws("cloudtrail", "get-trail-status", "--name", t["TrailARN"]) or {}).get("IsLogging")
        for t in trails
    )
    usuarios = []
    for u in (aws("iam", "list-users") or {}).get("Users", []):
        mfa = (aws("iam", "list-mfa-devices", "--user-name", u["UserName"]) or {}).get(
            "MFADevices", []
        )
        usuarios.append({"usuario": u["UserName"], "mfa": bool(mfa)})
    return {
        "sg_reglas": reglas,
        "volumenes": [{"id": v["VolumeId"], "cifrado": v["Encrypted"]} for v in vols],
        "cloudtrail": logging,
        "iam": usuarios,
    }


def hechos_meraki(ctx: Contexto) -> dict[str, Any]:
    """Seguridad de inicio de sesión, administradores, firewall L3 y firmware (GET)."""
    key = meraki_key()
    org, red = ctx.config["meraki"]["org_id"], ctx.config["meraki"]["red_id"]

    def get(ruta: str) -> Any:
        for intento in range(7):
            time.sleep(0.25)  # ≤ 4 req/s: deja la mayor parte del límite de la org al pipeline
            r = requests.get(
                f"https://api.meraki.com/api/v1{ruta}",
                headers={"X-Cisco-Meraki-API-Key": key or ""},
                timeout=20,
            )
            if r.status_code == 429:
                time.sleep(2 * (intento + 1))
                continue
            r.raise_for_status()
            return r.json()
        raise RuntimeError("Meraki 429 persistente")

    return {
        "login": get(f"/organizations/{org}/loginSecurity"),
        "admins": get(f"/organizations/{org}/admins"),
        "l3": get(f"/networks/{red}/appliance/firewall/l3FirewallRules")["rules"],
        "firmware": get(f"/networks/{red}/firmwareUpgrades"),
        "api": get(f"/organizations/{org}/apiRequests/overview?timespan=3600"),
    }


LIMITE_429 = 0.01  # más de 1 % de respuestas 429 en la última hora = la org está saturada


def consumo_api(overview: dict[str, Any]) -> tuple[bool, str]:
    """M7: consumo de la API de Meraki de la última hora bajo el límite de la org."""
    codigos = {int(k): int(v) for k, v in (overview.get("responseCodeCounts") or {}).items()}
    total = sum(codigos.values())
    saturadas = codigos.get(429, 0)
    proporcion = saturadas / total if total else 0.0
    return (
        proporcion <= LIMITE_429,
        f"{total} solicitudes en 1 h · {saturadas} con 429 ({proporcion:.1%})",
    )


# --- Verificaciones: (hechos, equipos) -> (cumple, evidencia) ---
Verif = Callable[[dict[str, Any], list[str]], tuple[bool, str]]


# Riesgos aceptados por Giovanni: no cuentan como falla, pero quedan a la vista en la evidencia.
ACEPTADOS: dict[str, dict[str, str]] = {
    "iam_mfa": {"Cursor": "riesgo aceptado 01/11: consola de Cristian hasta el paso a PRD"},
}
# Controles completos aceptados (riesgos_aceptados.yaml de la auditoría): cuentan como cumplidos.
CONTROL_ACEPTADO: dict[str, str] = {
    "frr_vtysh_clave": "riesgo aceptado 01/11 (FRR-03): docker exec no pediría la clave; "
    "compensa SSM con IAM y MFA",
}


def _aceptado(clave: str, resultado: tuple[bool, str]) -> tuple[bool, str]:
    cumple, evidencia = resultado
    if cumple or clave not in CONTROL_ACEPTADO:
        return cumple, evidencia
    return True, f"{evidencia} · {CONTROL_ACEPTADO[clave]}"


def _por_equipo(
    h: dict[str, Any], equipos: list[str], prueba: Callable[[dict], bool]
) -> tuple[bool, str]:
    vivos = h["ec2"].get("contenedores")  # None = recolector anterior: no se sabe

    def no_existe(e: str) -> bool:
        return vivos is not None and e not in vivos

    fallan = [
        f"{e} (no existe)" if no_existe(e) else e
        for e in equipos
        if no_existe(e) or not prueba(h["ec2"].get(e, {}))
    ]
    return not fallan, "todos cumplen" if not fallan else "fallan: " + ", ".join(fallan)


RIESGOS_AUDITORIA = RAIZ / "07_Pruebas" / "Auditoria_Seguridad" / "riesgos_aceptados.yaml"


def _sg_aceptadas(ruta: Path = RIESGOS_AUDITORIA) -> list[str]:
    """Evidencias de AWS-01 aceptadas en la auditoría (p. ej. «tcp 80-80 desde internet»)."""
    try:
        riesgos = (yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}).get("riesgos") or []
    except OSError:
        return []
    return [
        texto
        for r in riesgos
        if str(r.get("id")) == "AWS-01"
        for texto in (r.get("evidencia_contiene") or [])
    ]


def _sg_abierto(h: dict[str, Any], e: list[str]) -> tuple[bool, str]:
    """A1 con el criterio de la auditoría (AWS-01): 443 con login no es falla; IKE es T7; el 80
    que solo redirige a HTTPS cumple (desde el 05-11 lo resuelve la regla, no una aceptación); y
    lo aceptado en `riesgos_aceptados.yaml` tampoco."""
    aceptadas = _sg_aceptadas()
    redirige = bool(((h.get("ec2") or {}).get("dashboard") or {}).get("redirect"))
    abiertas, notas = [], []
    for p in h["aws"]["sg_reglas"]:
        if not any(r.get("CidrIp") == "0.0.0.0/0" for r in p.get("IpRanges", [])):
            continue
        proto, desde, hasta = p.get("IpProtocol"), p.get("FromPort"), p.get("ToPort")
        regla = f"{proto} {desde}-{hasta}"
        if proto == "tcp" and desde == hasta == 443:
            notas.append(f"{regla}: HTTPS publicado con inicio de sesión (A2)")
        elif proto == "udp" and {desde, hasta} <= {500, 4500}:
            notas.append(f"{regla}: IKE, riesgo aceptado T7 (WAN del MX dinámica)")
        elif proto == "tcp" and desde == hasta == 80 and redirige:
            notas.append(f"{regla}: solo redirige a HTTPS (return 301 en nginx)")
        elif any(a.startswith(f"{regla} ") for a in aceptadas):
            notas.append(f"{regla}: riesgo aceptado en la auditoría (AWS-01)")
        else:
            abiertas.append(regla)
    return not abiertas, (
        f"{len(h['aws']['sg_reglas'])} reglas de entrada · abiertas a internet: "
        + (", ".join(abiertas) or "ninguna fuera de lo aceptado")
        + (" · " + "; ".join(notas) if notas else "")
    )


def _l2_ok(d: dict[str, Any]) -> bool:
    l2 = d.get("l2") or {}
    return bool(l2.get("puertos")) and not (l2["abajo"] or l2["sin_puente"] or l2["mtu"])


def _iam_mfa(h: dict[str, Any], e: list[str]) -> tuple[bool, str]:
    aceptados = ACEPTADOS["iam_mfa"]
    sin = [u["usuario"] for u in h["aws"]["iam"] if not u["mfa"]]
    abiertos = [u for u in sin if u not in aceptados]
    nota = "; ".join(f"{u}: {aceptados[u]}" for u in sin if u in aceptados)
    return not abiertos, "sin MFA: " + (", ".join(abiertos) or "ninguno") + (
        f" · {nota}" if nota else ""
    )


VERIFICACIONES: dict[str, Verif] = {
    "fw_forward_drop": lambda h, e: _por_equipo(
        h, e, lambda d: d["politicas"].get("FORWARD") == "DROP"
    ),
    "fw_input_drop": lambda h, e: _por_equipo(
        h, e, lambda d: d["politicas"].get("INPUT") == "DROP"
    ),
    "fw_output_drop": lambda h, e: _por_equipo(
        h, e, lambda d: d["politicas"].get("OUTPUT") == "DROP"
    ),
    "fw_log_drop": lambda h, e: _por_equipo(h, e, lambda d: d["log_drop"]),
    "fw_ipv6_off": lambda h, e: _por_equipo(h, e, lambda d: d["ipv6_off"]),
    "fw_rp_filter": lambda h, e: _por_equipo(h, e, lambda d: d["rp_filter"] in ("1", "2")),
    "fw_redirects_off": lambda h, e: _por_equipo(h, e, lambda d: d["redirects_off"]),
    "ospf_auth": lambda h, e: _por_equipo(
        h, e, lambda d: d["ospf_p2p"] > 0 and d["ospf_auth"] == d["ospf_p2p"]
    ),
    "ospf_lan_pasivas": lambda h, e: _por_equipo(h, e, lambda d: d.get("lan_pasivas", 0) >= 3),
    "syslog_remoto": lambda h, e: _por_equipo(
        h, e, lambda d: d["log_syslog"] and d["syslog_remoto"]
    ),
    "ospf_full": lambda h, e: _por_equipo(h, e, lambda d: d["ospf_full"] >= 3),
    "bgp_filtros": lambda h, e: _por_equipo(h, e, lambda d: d["bgp_in"] and d["bgp_out"]),
    "bgp_protecciones": lambda h, e: _por_equipo(
        h, e, lambda d: d["bgp_gtsm"] and d["bgp_maxpref"] and d["bgp_log"]
    ),
    "radius_sin_texto_claro": lambda h, e: (
        h["ec2"]["radius"]["texto_claro"] == 0,
        f"{h['ec2']['radius']['hash']} con hash · "
        f"{h['ec2']['radius']['texto_claro']} en texto claro",
    ),
    "syslog_equipos": lambda h, e: (
        len(h["ec2"]["syslog"]["origenes"]) >= 5,
        f"{len(h['ec2']['syslog']['origenes'])} orígenes distintos en el registro reciente",
    ),
    "secretos_protegidos": lambda h, e: (
        h["ec2"]["secretos"]["permisos"] == "600" and h["ec2"]["secretos"]["root"],
        f"permisos {h['ec2']['secretos']['permisos']}",
    ),
    "dashboard_https": lambda h, e: (
        all(h["ec2"]["dashboard"].values()),
        ", ".join(k for k, v in h["ec2"]["dashboard"].items() if not v)
        + (
            " (API sin sesión: "
            + ", ".join(f"{k} {v}" for k, v in h["ec2"].get("dashboard_sin_sesion", {}).items())
            + ")"
            if not h["ec2"]["dashboard"].get("auth")
            else ""
        )
        + (
            " (token de servicio: "
            + ", ".join(f"{k} {v}" for k, v in h["ec2"].get("dashboard_token", {}).items())
            + ")"
            if not h["ec2"]["dashboard"].get("token_solo_local", True)
            else ""
        )
        or "HTTPS, login, 301 y HSTS",
    ),
    "sg_sin_0000": _sg_abierto,
    "sin_ssh_publico": lambda h, e: (
        not any(p.get("FromPort") == 22 for p in h["aws"]["sg_reglas"]),
        "sin puerto 22 abierto",
    ),
    "iam_mfa": _iam_mfa,
    "ebs_cifrado": lambda h, e: (
        all(v["cifrado"] for v in h["aws"]["volumenes"]),
        f"{sum(v['cifrado'] for v in h['aws']['volumenes'])}/{len(h['aws']['volumenes'])} cifrados",
    ),
    "cloudtrail_activo": lambda h, e: (
        h["aws"]["cloudtrail"],
        "registrando" if h["aws"]["cloudtrail"] else "sin registro",
    ),
    "meraki_2fa": lambda h, e: (
        h["meraki"]["login"].get("enforceTwoFactorAuth") is True,
        "2FA obligatorio · sin 2FA aún: "
        + (
            ", ".join(a["name"] for a in h["meraki"]["admins"] if not a.get("twoFactorAuthEnabled"))
            or "ninguno"
        ),
    ),
    "meraki_bloqueo": lambda h, e: (
        bool(
            h["meraki"]["login"].get("enforceAccountLockout")
            and h["meraki"]["login"].get("enforceIdleTimeout")
        ),
        f"{h['meraki']['login'].get('accountLockoutAttempts')} intentos · "
        f"{h['meraki']['login'].get('idleTimeoutMinutes')} min",
    ),
    "meraki_l3": lambda h, e: (
        any(
            r["policy"] == "deny" and r["srcCidr"] == "Any" and r["destCidr"] == "Any"
            for r in h["meraki"]["l3"]
            if r.get("comment") != "Default rule"
        ),
        f"{len(h['meraki']['l3']) - 1} reglas propias",
    ),
    "meraki_eventos": lambda h, e: (
        h["ec2"]["meraki_m4"]["cron"],
        "recolector por API activo" if h["ec2"]["meraki_m4"]["cron"] else "sin recolector",
    ),
    "meraki_api_sana": lambda h, e: consumo_api(h["meraki"]["api"]),
    # --- Desde el 01/11 (v0.5): FRR-03/04, RAD-01, switches L2, servidor y SoT de la topología ---
    "frr_vtysh_clave": lambda h, e: _aceptado(
        "frr_vtysh_clave", _por_equipo(h, e, lambda d: d["vtysh_clave"])
    ),
    "frr_banner": lambda h, e: _por_equipo(h, e, lambda d: d["banner"]),
    "radius_secreto": lambda h, e: (
        h["ec2"]["radius"]["leido"] and not h["ec2"]["radius"]["secreto_fabrica"],
        (
            "clients.conf no leído"
            if not h["ec2"]["radius"]["leido"]
            else (
                "secreto de fábrica (testing123)"
                if h["ec2"]["radius"]["secreto_fabrica"]
                else "sin secreto de fábrica"
            )
        ),
    ),
    "l2_puertos": lambda h, e: _por_equipo(h, e, _l2_ok),
    "ec2_ntp": lambda h, e: (
        h["ec2"]["host"]["ntp"],
        "hora sincronizada" if h["ec2"]["host"]["ntp"] else "NTPSynchronized=no",
    ),
    "ec2_auditd": lambda h, e: (
        h["ec2"]["host"]["auditd"],
        "auditd activo" if h["ec2"]["host"]["auditd"] else "auditd inactivo",
    ),
    "ec2_host_fw": lambda h, e: (
        h["ec2"]["host"]["input"] == "DROP",
        f"INPUT {h['ec2']['host']['input']} · netenforcer-host-fw {h['ec2']['host']['host_fw']}",
    ),
    "sot_topologia": lambda h, e: (
        h["ec2"]["host"]["sot_frr_fijado"] and h["ec2"]["host"]["fw1_rules"],
        f"SoT {h['ec2']['host']['sot']}"
        + ("" if h["ec2"]["host"]["sot_frr_fijado"] else " (por defecto: falta SOT_FRR)")
        + (" · fw1.rules ✓" if h["ec2"]["host"]["fw1_rules"] else " · sin fw1.rules"),
    ),
    "meraki_firmware": lambda h, e: (
        (
            h["meraki"]["firmware"]
            .get("products", {})
            .get("appliance", {})
            .get("currentVersion", {})
            .get("releaseType")
        )
        == "stable",
        "MX en versión estable",
    ),
}


# Verificaciones que leen hechos del lab (SSM): sin EC2 quedan no verificables.
USA_EC2 = {
    k for k in VERIFICACIONES if k.startswith(("fw_", "ospf_", "syslog_", "bgp_", "frr_", "ec2_"))
} | {
    "radius_sin_texto_claro",
    "radius_secreto",
    "l2_puertos",
    "sot_topologia",
    "secretos_protegidos",
    "dashboard_https",
    "meraki_eventos",
}


def evaluar(catalogo: list[dict[str, Any]], hechos: dict[str, Any]) -> list[dict[str, Any]]:
    """Evalúa cada control. Sin hechos de la EC2, sus controles quedan no verificables (None)."""
    filas = []
    for c in catalogo:
        if not hechos.get("ec2") and c["verificacion"] in USA_EC2:
            filas.append(
                {**c, "cumple": None, "evidencia": "no verificable: EC2 apagada (sin SSM)"}
            )
            continue
        try:
            cumple, evidencia = VERIFICACIONES[c["verificacion"]](hechos, c["equipos"])
        except (KeyError, TypeError, IndexError) as exc:
            cumple, evidencia = False, f"sin datos ({exc})"
        filas.append({**c, "cumple": cumple, "evidencia": evidencia})
    return filas


def ejecutar_preauditoria(ctx: Contexto, con_ec2: bool = True) -> list[dict[str, Any]]:
    """Recolecta hechos y evalúa el catálogo; con_ec2=False = parcial (solo AWS y Meraki)."""
    catalogo = yaml.safe_load(CATALOGO.read_text(encoding="utf-8"))["controles"]
    fuentes = "EC2 (SSM), AWS (CLI) y Meraki (API)" if con_ec2 else "AWS (CLI) y Meraki (API)"
    if con_ec2 and not esperar_lab(ctx):
        consola.print(
            "[bold yellow]El lab no terminó de levantar: los controles del lab pueden salir "
            "como fallas falsas. Repite la opción 4 en unos minutos.[/]"
        )
    consola.print(f"Recolectando hechos: {fuentes}…")
    hechos = {
        "ec2": hechos_ec2(ctx) if con_ec2 else {},
        "aws": hechos_aws(ctx),
        "meraki": hechos_meraki(ctx),
    }
    return evaluar(catalogo, hechos)


def guardar_completa(filas: list[dict[str, Any]], entorno: str) -> Path | None:
    """Guarda en JSON una medición completa (con datos del lab) como evidencia de la línea base."""
    if any(f["cumple"] is None for f in filas):
        return None
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / f"medicion_{entorno}_{datetime.now():%Y-%m-%d_%H%M}.json"
    ruta.write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
    return ruta


def ultima_completa(entorno: str) -> tuple[list[dict[str, Any]], str] | None:
    """La última medición completa guardada del entorno: (filas, fecha AAAA-MM-DD_HHMM)."""
    rutas = sorted(SALIDA.glob(f"medicion_{entorno}_*.json")) if SALIDA.exists() else []
    if not rutas:
        return None
    ruta = rutas[-1]
    return json.loads(ruta.read_text(encoding="utf-8")), ruta.stem.split("_", 2)[2]


def totales(filas: list[dict[str, Any]]) -> str:
    """Resumen: cumplen sobre verificados, normativos y no verificables."""
    verif = [f for f in filas if f["cumple"] is not None]
    ok = sum(f["cumple"] is True for f in verif)
    n_ok = sum(f["cumple"] is True for f in verif if f["nivel"] == "N")
    n_tot = sum(f["nivel"] == "N" for f in verif)
    sin = len(filas) - len(verif)
    return f"{ok}/{len(verif)} controles cumplen · normativos {n_ok}/{n_tot}" + (
        f" · {sin} no verificables" if sin else ""
    )


LEYENDA = [
    (
        "ID",
        "código único del control en el catálogo (controles.yaml). La letra es la familia: "
        "F firewalls · R routers y RADIUS · B borde BGP · L registros (syslog) · S secretos · "
        "A AWS · M Meraki. Los números que faltan (R5, A3, M5) no están en el catálogo actual.",
    ),
    ("Área", "parte de la infraestructura que se revisa."),
    ("Control", "qué se exige, en una frase."),
    (
        "Nivel",
        "N = normativo: lo exige una norma aplicable a una AFP (Ley 21.663, NCG 278 de la "
        "Superintendencia de Pensiones, Ley 21.719 o Ley 21.459). B = buena práctica "
        "internacional (CIS v8, ISO 27001, NIST CSF, MANRS): recomendable, no obligatorio.",
    ),
    (
        "Estado",
        "✅ cumple · ❌ no cumple · ⚪ no verificable (no hubo datos, por ejemplo con la EC2 "
        "apagada; no cuenta ni a favor ni en contra).",
    ),
    ("Evidencia", "lo que se observó en el equipo real; en los ❌ dice qué equipos fallan."),
    (
        "Normas",
        "artículos o controles de cada norma que respaldan el control (en la matriz "
        "guardada, MARCO_NORMATIVO.md).",
    ),
    (
        "Resultado",
        "X/Y = controles que cumplen sobre los verificados; 'normativos' cuenta solo "
        "los de nivel N, que son los obligatorios.",
    ),
]


def mostrar_y_guardar(filas: list[dict[str, Any]], ctx: Contexto) -> Path:
    """Tabla en pantalla y matriz Markdown en Local_NoGit (evidencia)."""
    t = Table(title=f"Pre-auditoría · entorno {ctx.entorno}")
    for col in ("ID", "Área", "Control", "Nivel", "Estado", "Evidencia"):
        t.add_column(col)
    vista = {True: "[green]✅ cumple[/]", False: "[red]❌ no cumple[/]", None: "⚪ no verificable"}
    icono = {True: "✅", False: "❌", None: "⚪"}
    for f in filas:
        t.add_row(f["id"], f["area"], f["control"], f["nivel"], vista[f["cumple"]], f["evidencia"])
    consola.print(t)
    resumen = totales(filas)
    consola.print(f"[bold]{resumen}[/]")
    consola.print(
        Panel(
            "\n".join(f"[bold]{k}:[/] {v}" for k, v in LEYENDA),
            title="Cómo leer la matriz",
            border_style="blue",
        )
    )
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / f"preauditoria_{ctx.entorno}_{datetime.now():%Y-%m-%d_%H%M}.md"
    lineas = [
        f"# Pre-auditoría de infraestructura — {ctx.entorno} — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"Resultado: **{resumen}**.",
        "",
        "| ID | Área | Control | Nivel | Normas | Estado | Evidencia |",
        "|---|---|---|---|---|---|---|",
    ]
    lineas += [
        f"| {f['id']} | {f['area']} | {f['control']} | {f['nivel']} | {'; '.join(f['normas'])} | "
        f"{icono[f['cumple']]} | {f['evidencia']} |"
        for f in filas
    ]
    lineas += ["", "## Cómo leer la matriz", ""] + [f"- **{k}:** {v}" for k, v in LEYENDA]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    consola.print(f"Matriz guardada: {ruta}")
    return ruta
