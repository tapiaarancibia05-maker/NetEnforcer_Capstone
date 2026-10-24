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
for n in ("fw1", "fwa", "fwb"):
    s = dx(n, "iptables -S")
    f[n] = {"politicas": dict(re.findall(r"^-P (INPUT|FORWARD|OUTPUT) (\w+)", s, re.M)),
            "log_drop": "LOG_DROP" in s and "-j LOG" in s,
            "ipv6_off": dx(n, "sysctl -n net.ipv6.conf.all.disable_ipv6").strip() == "1",
            "redirects_off": dx(n, "sysctl -n net.ipv4.conf.all.accept_redirects").strip() == "0",
            "rp_filter": dx(n, "sysctl -n net.ipv4.conf.all.rp_filter").strip()}
for n in ("r1", "r2", "r3", "r4", "fwa", "fwb"):
    rc = dx(n, "vtysh -c 'show running-config'")
    d = f.setdefault(n, {})
    d.update({"ospf_p2p": rc.count("ip ospf network point-to-point"),
              "ospf_auth": rc.count("ip ospf authentication message-digest"),
              "log_syslog": "log syslog" in rc,
              "syslog_remoto": "-R" in dx(n, "ps -o args"),
              "ospf_full": dx(n, "vtysh -c 'show ip ospf neighbor'").count("Full")})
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
f["dashboard"] = {"https": "listen 443 ssl" in ng, "auth": "auth_basic " in ng,
                  "redirect": "return 301 https" in ng, "hsts": "Strict-Transport-Security" in ng}
logs = sh("tail -n 4000 /opt/netenforcer/lab/syslog/logs/messages")
f["syslog"] = {"origenes": sorted(set(re.findall(r"^\w{3}\s+\d+ [\d:]+ (\S+)", logs, re.M)))}
try:
    st = os.stat("/etc/netenforcer/secretos.env")
    f["secretos"] = {"permisos": oct(st.st_mode)[-3:], "root": st.st_uid == 0}
except OSError:
    f["secretos"] = {"permisos": None, "root": False}
f["meraki_m4"] = {"cron": os.path.exists("/etc/cron.d/netenforcer-meraki-eventos")}
print(json.dumps(f))
"""


def hechos_ec2(ctx: Contexto) -> dict[str, Any]:
    """Ejecuta el script remoto por SSM en la EC2 del entorno y devuelve sus hechos."""
    cfg = ctx.config
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]
    cmd = "python3 - <<'PY'\n" + _REMOTO + "\nPY\n"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tmp:
        json.dump({"commands": [cmd]}, tmp)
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
            "R4 pre-auditoria (lectura)",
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
    for _ in range(60):
        time.sleep(3)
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
                "[Status,StandardOutputContent]",
                "--output",
                "json",
            ],
            timeout=40,
        )
        try:
            estado, salida = json.loads(out)
        except ValueError:
            continue
        if estado not in ("Pending", "InProgress"):
            return json.loads(salida.strip().splitlines()[-1])
    raise RuntimeError("la consulta SSM no terminó a tiempo")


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
    }


# --- Verificaciones: (hechos, equipos) -> (cumple, evidencia) ---
Verif = Callable[[dict[str, Any], list[str]], tuple[bool, str]]


def _por_equipo(
    h: dict[str, Any], equipos: list[str], prueba: Callable[[dict], bool]
) -> tuple[bool, str]:
    fallan = [e for e in equipos if not prueba(h["ec2"].get(e, {}))]
    return not fallan, "todos cumplen" if not fallan else "fallan: " + ", ".join(fallan)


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
        or "HTTPS, login, 301 y HSTS",
    ),
    "sg_sin_0000": lambda h, e: (
        not any(
            r.get("CidrIp") == "0.0.0.0/0"
            for p in h["aws"]["sg_reglas"]
            for r in p.get("IpRanges", [])
        ),
        f"{len(h['aws']['sg_reglas'])} reglas de entrada",
    ),
    "sin_ssh_publico": lambda h, e: (
        not any(p.get("FromPort") == 22 for p in h["aws"]["sg_reglas"]),
        "sin puerto 22 abierto",
    ),
    "iam_mfa": lambda h, e: (
        all(u["mfa"] for u in h["aws"]["iam"]),
        "sin MFA: "
        + (", ".join(u["usuario"] for u in h["aws"]["iam"] if not u["mfa"]) or "ninguno"),
    ),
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


def ejecutar_preauditoria(ctx: Contexto) -> list[dict[str, Any]]:
    """Recolecta hechos, evalúa el catálogo y devuelve las filas de la matriz."""
    catalogo = yaml.safe_load(CATALOGO.read_text(encoding="utf-8"))["controles"]
    consola.print("Recolectando hechos: EC2 (SSM), AWS (CLI) y Meraki (API)…")
    hechos = {"ec2": hechos_ec2(ctx), "aws": hechos_aws(ctx), "meraki": hechos_meraki(ctx)}
    filas = []
    for c in catalogo:
        try:
            cumple, evidencia = VERIFICACIONES[c["verificacion"]](hechos, c["equipos"])
        except (KeyError, TypeError, IndexError) as exc:
            cumple, evidencia = False, f"sin datos ({exc})"
        filas.append({**c, "cumple": cumple, "evidencia": evidencia})
    return filas


def mostrar_y_guardar(filas: list[dict[str, Any]], ctx: Contexto) -> Path:
    """Tabla en pantalla y matriz Markdown en Local_NoGit (evidencia)."""
    t = Table(title=f"Pre-auditoría · entorno {ctx.entorno}")
    for col in ("ID", "Área", "Control", "Nivel", "Estado", "Evidencia"):
        t.add_column(col)
    for f in filas:
        estado = "[green]✅ cumple[/]" if f["cumple"] else "[red]❌ no cumple[/]"
        t.add_row(f["id"], f["area"], f["control"], f["nivel"], estado, f["evidencia"])
    consola.print(t)
    ok = sum(f["cumple"] for f in filas)
    n_ok = sum(f["cumple"] for f in filas if f["nivel"] == "N")
    n_tot = sum(f["nivel"] == "N" for f in filas)
    consola.print(f"[bold]{ok}/{len(filas)} controles cumplen · normativos {n_ok}/{n_tot}[/]")
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / f"preauditoria_{ctx.entorno}_{datetime.now():%Y-%m-%d_%H%M}.md"
    lineas = [
        f"# Pre-auditoría de infraestructura — {ctx.entorno} — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"Resultado: **{ok}/{len(filas)} controles cumplen** (normativos {n_ok}/{n_tot}).",
        "",
        "| ID | Área | Control | Nivel | Normas | Estado | Evidencia |",
        "|---|---|---|---|---|---|---|",
    ]
    lineas += [
        f"| {f['id']} | {f['area']} | {f['control']} | {f['nivel']} | {'; '.join(f['normas'])} | "
        f"{'✅' if f['cumple'] else '❌'} | {f['evidencia']} |"
        for f in filas
    ]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    consola.print(f"Matriz guardada: {ruta}")
    return ruta
