"""Auditoría de seguridad automatizada de NetEnforcer (solo lectura).

Uso (desde la raíz del repositorio, con el venv de 03_Codigo_Fuente):

    python 07_Pruebas/Auditoria_Seguridad/auditoria.py --entorno QA --perfil r4-giovanni
    python 07_Pruebas/Auditoria_Seguridad/auditoria.py --componentes aws,meraki,github
    python 07_Pruebas/Auditoria_Seguridad/auditoria.py --desde-json resultados/.../datos.json

Regla del equipo: primero QA (sandbox). PRD solo con --permitir-prd.
Los resultados quedan en Local_NoGit/auditoria_resultados/ (fuera de Git).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))

from ne_auditoria import __version__  # noqa: E402
from ne_auditoria import aws as col_aws  # noqa: E402
from ne_auditoria import github as col_github  # noqa: E402
from ne_auditoria import meraki as col_meraki  # noqa: E402
from ne_auditoria.informe import borradores_mensajes, escribir_csv, escribir_html  # noqa: E402
from ne_auditoria import inventario, riesgos  # noqa: E402
from ne_auditoria.modelo import SEVERIDADES  # noqa: E402
from ne_auditoria.reglas import evaluar  # noqa: E402

COMPONENTES = ("ec2", "aws", "meraki", "github")


def argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Auditoría de seguridad NetEnforcer (solo lectura)")
    p.add_argument("--entorno", choices=("QA", "PRD"), default="QA")
    p.add_argument("--permitir-prd", action="store_true", help="Necesario para auditar PRD")
    p.add_argument("--perfil", default=os.environ.get("NE_AWS_PROFILE", "r4-giovanni"))
    p.add_argument("--region", default="us-east-1")
    p.add_argument("--componentes", default=",".join(COMPONENTES))
    p.add_argument("--meraki-env", default="MERAKI_API_KEY", help="Variable con la API key")
    org = os.environ.get("MERAKI_ORG_NOMBRE", "Net_EnforcerDuoc_2")
    p.add_argument("--meraki-org", default=org)
    p.add_argument("--meraki-red", default=os.environ.get("MERAKI_RED_NOMBRE", org))
    p.add_argument("--salida", type=Path, default=RAIZ / "Local_NoGit" / "auditoria_resultados")
    p.add_argument("--desde-json", type=Path, help="Reanaliza datos ya recolectados (sin red)")
    return p.parse_args(argv)


def detect_secrets_exe() -> str | None:
    for candidato in (
        shutil.which("detect-secrets"),
        RAIZ / "Local_NoGit" / "R4" / "venv-ci" / "Scripts" / "detect-secrets.exe",
        RAIZ / "03_Codigo_Fuente" / "venv" / "Scripts" / "detect-secrets.exe",
    ):
        if candidato and Path(candidato).is_file():
            return str(candidato)
    return None


def _meraki(args: argparse.Namespace) -> dict:
    key = os.environ.get(args.meraki_env, "")
    if not key:
        return {"no_verificable": f"Variable {args.meraki_env} no definida"}
    cliente = col_meraki.MerakiLectura(key)
    return col_meraki.recolectar(cliente, args.meraki_org, args.meraki_red)


def recolectar(args: argparse.Namespace) -> dict:
    pedidos = [c.strip() for c in args.componentes.split(",") if c.strip()]
    datos: dict = {"entorno": args.entorno, "version": __version__}
    aws = col_aws.Aws(args.perfil, args.region)
    tareas = (
        (
            "ec2",
            f"[EC2 {args.entorno}] servidor y contenedores del lab",
            lambda: col_aws.recolectar_ec2(aws, args.entorno),
        ),
        (
            "aws",
            "[AWS] cuenta, grupos de seguridad, IAM, registros",
            lambda: col_aws.recolectar_cuenta(aws),
        ),
        ("meraki", "[Meraki] organización y MX (solo GET)", lambda: _meraki(args)),
        (
            "github",
            "[GitHub] repositorio y detect-secrets",
            lambda: col_github.recolectar(RAIZ, detect_secrets_exe()),
        ),
    )
    for clave, titulo, tarea in tareas:
        if clave not in pedidos:
            continue
        print(titulo, flush=True)
        try:
            datos[clave] = tarea()
        except Exception as exc:  # noqa: BLE001 - un componente que falla no detiene el resto
            # El mensaje nunca incluye la API key: solo el tipo de error y su texto.
            print(f"  ERROR en {clave}: {type(exc).__name__}: {exc}", flush=True)
            datos[clave] = {"no_verificable": f"Error al recolectar: {type(exc).__name__}: {exc}"}
    return datos


def main(argv: list[str] | None = None) -> int:
    args = argumentos(argv)
    if args.entorno == "PRD" and not args.permitir_prd and not args.desde_json:
        print("PRD bloqueado: las pruebas se validan primero en QA (sandbox).")
        print("Si Giovanni lo autorizó, repite con --permitir-prd.")
        return 2
    if args.desde_json:
        datos = json.loads(args.desde_json.read_text(encoding="utf-8"))
        carpeta = args.desde_json.parent
    else:
        datos = recolectar(args)
        sello = datetime.now().strftime("%Y-%m-%d_%H%M")
        carpeta = args.salida / f"{sello}_{args.entorno}"
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "datos.json").write_text(
            json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8"
        )

    # Las fallas del hardware del laboratorio que no se pueden corregir quedan como riesgo
    # aceptado (riesgos_aceptados.yaml): siguen en el informe, pero no van a los mensajes.
    # EC2-14 (solo PRD): lo no declarado en inventario_prd.yaml se retira de PRD o se justifica.
    hallazgos = riesgos.aplicar(evaluar(datos) + inventario.evaluar(datos), riesgos.cargar())
    fecha = datetime.now().strftime("%Y-%m-%d")
    meta = {
        "Entorno": datos.get("entorno"),
        "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Auditor": (datos.get("aws") or {}).get("auditor", args.perfil),
        "Versión": datos.get("version"),
    }
    escribir_html(hallazgos, carpeta / "informe.html", "Auditoría de seguridad NetEnforcer", meta)
    escribir_csv(hallazgos, carpeta / "correcciones.csv")
    buzones = RAIZ / "09_Planificacion" / "Mensajes_Equipo"
    mensajes = borradores_mensajes(hallazgos, fecha, datos.get("entorno", "QA"), buzones)
    for archivo, texto in mensajes.items():
        (carpeta / f"mensaje_para_{archivo}").write_text(texto, encoding="utf-8")

    fallas = Counter(h.severidad for h in hallazgos if h.estado == "falla")
    print(
        "\nResumen de fallas: "
        + (", ".join(f"{s} {fallas[s]}" for s in SEVERIDADES if fallas[s]) or "ninguna")
    )
    print(f"No verificables: {sum(h.estado == 'no_verificable' for h in hallazgos)}")
    print(f"Riesgos aceptados: {sum(h.estado == 'riesgo_aceptado' for h in hallazgos)}")
    print(f"Compensados: {sum(h.estado == 'compensado' for h in hallazgos)}")
    print(f"Informe: {carpeta / 'informe.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
