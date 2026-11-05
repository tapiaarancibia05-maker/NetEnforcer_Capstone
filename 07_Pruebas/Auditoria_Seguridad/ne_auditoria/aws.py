"""Colector AWS: transporte SSM a la EC2 y lectura de la cuenta (solo lectura).

Usa la AWS CLI con el perfil indicado (por defecto el del integrante que audita).
Las únicas llamadas que escriben son `ssm send-command`, que ejecuta el
recolector de solo lectura en la EC2.
"""

from __future__ import annotations

import base64
import gzip
import json
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

INSTANCIAS = {
    "QA": {"nombre": "netenforcer-sandbox", "id": "i-030df5c146b501406"},
    "PRD": {"nombre": "netenforcer-lab", "id": "i-074bb42f940068d89"},
}
_CODIGO_ERROR = re.compile(r"An error occurred \((\w+)\)")
_MAX_TROZO = 20000  # SSM devuelve como máximo 24.000 caracteres de salida


class Aws:
    """Envoltorio mínimo de la AWS CLI."""

    def __init__(self, perfil: str, region: str) -> None:
        self.perfil = perfil
        self.region = region

    def ejecutar(self, *args: str, timeout: int = 60) -> tuple[bool, Any]:
        """Devuelve (ok, datos JSON) o (False, código de error)."""
        cmd = ["aws", *args, "--profile", self.perfil, "--region", self.region, "--output", "json"]
        try:
            p = subprocess.run(
                cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, f"{type(exc).__name__}"
        if p.returncode != 0:
            m = _CODIGO_ERROR.search(p.stderr)
            return False, m.group(1) if m else p.stderr.strip()[:200]
        if not p.stdout.strip():
            return True, {}
        try:
            return True, json.loads(p.stdout)
        except json.JSONDecodeError:
            return True, p.stdout.strip()

    # ---------------------------------------------------------- SSM

    def ssm(self, instancia: str, comandos: list[str], timeout: int = 180) -> tuple[str, str]:
        """Ejecuta comandos con AWS-RunShellScript. Devuelve (estado, salida)."""
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"commands": comandos}, f)
            ruta = f.name
        try:
            ok, r = self.ejecutar(
                "ssm",
                "send-command",
                "--instance-ids",
                instancia,
                "--document-name",
                "AWS-RunShellScript",
                "--timeout-seconds",
                str(timeout),
                "--parameters",
                f"file://{ruta}",
            )
        finally:
            Path(ruta).unlink(missing_ok=True)
        if not ok:
            return "ErrorEnvio", str(r)
        cid = r["Command"]["CommandId"]
        fin = time.time() + timeout + 30
        while time.time() < fin:
            time.sleep(3)
            ok, inv = self.ejecutar(
                "ssm", "get-command-invocation", "--command-id", cid, "--instance-id", instancia
            )
            if ok and inv.get("Status") in ("Success", "Failed", "Cancelled", "TimedOut"):
                salida = inv.get("StandardOutputContent", "")
                if inv["Status"] != "Success":
                    salida += "\n" + inv.get("StandardErrorContent", "")
                return inv["Status"], salida.strip()
        return "TimedOut", ""


def armar_comando_recolector(script: str) -> str:
    """Comprime el recolector y arma el comando que lo deja y ejecuta en la EC2."""
    b64 = base64.b64encode(gzip.compress(script.encode("utf-8"))).decode("ascii")
    return (
        "set -e; mkdir -p /tmp/ne-audit; "
        f"echo {b64} | base64 -d | gunzip > /tmp/ne-audit/recolector.py; "
        "python3 /tmp/ne-audit/recolector.py"
    )


def reconstruir(trozos: list[str]) -> dict:
    """Une los trozos base64 descargados y devuelve el JSON del recolector."""
    crudo = base64.b64decode("".join(t.strip() for t in trozos))
    return json.loads(gzip.decompress(crudo).decode("utf-8"))


def recolectar_ec2(aws: Aws, entorno: str, aviso=print) -> dict:
    """Ejecuta el recolector en la EC2 del entorno y descarga sus datos."""
    inst = INSTANCIAS[entorno]
    ok, d = aws.ejecutar(
        "ec2",
        "describe-instances",
        "--instance-ids",
        inst["id"],
        "--query",
        "Reservations[0].Instances[0].State.Name",
    )
    if not ok:
        return {"no_verificable": f"No se pudo consultar la instancia: {d}"}
    if d != "running":
        return {"no_verificable": f"{inst['nombre']} está '{d}'. Enciéndela para auditarla."}

    script = (Path(__file__).parent / "recolector_ec2.py").read_text(encoding="utf-8")
    aviso(f"  Ejecutando el recolector en {inst['nombre']} (1-3 min)...")
    estado, salida = aws.ssm(inst["id"], [armar_comando_recolector(script)], timeout=600)
    if estado != "Success" or not salida.startswith("OK"):
        return {"no_verificable": f"El recolector no terminó bien ({estado}): {salida[-300:]}"}

    estado, tam = aws.ssm(inst["id"], ["base64 -w0 /tmp/ne-audit/datos.json.gz | wc -c"])
    total = int(tam) if tam.isdigit() else 0
    trozos = []
    for inicio in range(1, total + 1, _MAX_TROZO):
        fin = inicio + _MAX_TROZO - 1
        _, t = aws.ssm(
            inst["id"], [f"base64 -w0 /tmp/ne-audit/datos.json.gz | cut -c {inicio}-{fin}"]
        )
        trozos.append(t)
    aviso(f"  Descargado ({total} caracteres en {len(trozos)} partes). Limpiando /tmp/ne-audit...")
    aws.ssm(inst["id"], ["rm -rf /tmp/ne-audit"])
    try:
        datos = reconstruir(trozos)
    except (ValueError, OSError) as exc:
        return {"no_verificable": f"No se pudo reconstruir la salida del recolector: {exc}"}
    datos["meta"]["instancia"] = inst
    return datos


# ---------------------------------------------------------- cuenta AWS


def recolectar_cuenta(aws: Aws) -> dict:
    """Lee la configuración de seguridad de la cuenta y de las dos EC2."""
    r: dict[str, Any] = {}

    def guardar(clave: str, *args: str) -> Any:
        ok, d = aws.ejecutar(*args)
        r[clave] = {"ok": ok, "datos": d} if ok else {"ok": False, "error": d}
        return d if ok else None

    ids = [i["id"] for i in INSTANCIAS.values()]
    inst = guardar("instancias", "ec2", "describe-instances", "--instance-ids", *ids)
    sgs, vols, vpcs = set(), set(), set()
    for res in (inst or {}).get("Reservations", []):
        for i in res.get("Instances", []):
            sgs.update(g["GroupId"] for g in i.get("SecurityGroups", []))
            vols.update(
                b["Ebs"]["VolumeId"] for b in i.get("BlockDeviceMappings", []) if "Ebs" in b
            )
            if i.get("VpcId"):
                vpcs.add(i["VpcId"])
    if sgs:
        guardar("grupos_seguridad", "ec2", "describe-security-groups", "--group-ids", *sorted(sgs))
    if vols:
        guardar("volumenes", "ec2", "describe-volumes", "--volume-ids", *sorted(vols))
    if vpcs:
        guardar(
            "flow_logs",
            "ec2",
            "describe-flow-logs",
            "--filter",
            f"Name=resource-id,Values={','.join(sorted(vpcs))}",
        )
    guardar("ips_elasticas", "ec2", "describe-addresses")
    trails = guardar("cloudtrail", "cloudtrail", "describe-trails")
    estados = {}
    for t in (trails or {}).get("trailList", []):
        ok, d = aws.ejecutar("cloudtrail", "get-trail-status", "--name", t["TrailARN"])
        estados[t["Name"]] = d.get("IsLogging") if ok else None
    r["cloudtrail_estado"] = estados
    guardar("guardduty", "guardduty", "list-detectors")
    guardar("politica_contrasenas", "iam", "get-account-password-policy")
    guardar("resumen_cuenta", "iam", "get-account-summary")
    usuarios = guardar("usuarios", "iam", "list-users")
    detalle = []
    politicas_grupo: dict[str, list[str] | None] = {}

    def politicas(nombre: str) -> list[str] | None:
        """Políticas administradas del usuario, directas y por sus grupos (AWS-13)."""
        ok, d = aws.ejecutar("iam", "list-attached-user-policies", "--user-name", nombre)
        okg, g = aws.ejecutar("iam", "list-groups-for-user", "--user-name", nombre)
        if not ok or not okg:
            return None
        nombres = [p["PolicyName"] for p in d.get("AttachedPolicies", [])]
        for grupo in (x["GroupName"] for x in g.get("Groups", [])):
            if grupo not in politicas_grupo:
                okp, p = aws.ejecutar("iam", "list-attached-group-policies", "--group-name", grupo)
                politicas_grupo[grupo] = (
                    [x["PolicyName"] for x in p.get("AttachedPolicies", [])] if okp else None
                )
            if politicas_grupo[grupo] is None:
                return None
            nombres.extend(f"{x} (grupo {grupo})" for x in politicas_grupo[grupo] or [])
        return nombres

    for u in (usuarios or {}).get("Users", []):
        nombre = u["UserName"]
        ok_mfa, mfa = aws.ejecutar("iam", "list-mfa-devices", "--user-name", nombre)
        ok_k, keys = aws.ejecutar("iam", "list-access-keys", "--user-name", nombre)
        ok_p, perfil = aws.ejecutar("iam", "get-login-profile", "--user-name", nombre)
        consola = True if ok_p else (False if perfil == "NoSuchEntity" else None)
        detalle.append(
            {
                "usuario": nombre,
                "consola": consola,
                "mfa": len(mfa.get("MFADevices", [])) if ok_mfa else None,
                "politicas": politicas(nombre),
                "keys": [
                    {"estado": k["Status"], "creada": k["CreateDate"]}
                    for k in (keys.get("AccessKeyMetadata", []) if ok_k else [])
                ],
            }
        )
    r["usuarios_detalle"] = detalle
    ok, ident = aws.ejecutar("sts", "get-caller-identity")
    if ok:
        r["auditor"] = ident.get("Arn")
        guardar("presupuestos", "budgets", "describe-budgets", "--account-id", ident["Account"])
    r["fecha_utc"] = datetime.now(timezone.utc).isoformat()
    return r
