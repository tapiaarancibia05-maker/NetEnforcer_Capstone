"""Auditoría formal y mensajes de corrección (opción 7).

Envuelve 07_Pruebas/Auditoria_Seguridad/auditoria.py (solo lectura) apuntando a la org Meraki
nueva, verifica que se auditó la org correcta, compara con la corrida anterior del mismo entorno
(corregido / sigue / nuevo) y deja los borradores de mensaje en la carpeta de la corrida, fuera de
Git. La consola no publica nada: los mensajes se revisan con Giovanni antes de subirlos.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from rich.table import Table

from consola_r4.nucleo import RAIZ, Contexto, consola, ejecutar_vivo, meraki_key

AUDITORIA = RAIZ / "07_Pruebas" / "Auditoria_Seguridad" / "auditoria.py"
RESULTADOS = RAIZ / "Local_NoGit" / "auditoria_resultados"
SEVERIDADES = ("Crítica", "Alta", "Media", "Baja", "Info")


def comando(ctx: Contexto, con_ec2: bool) -> list[str]:
    """Línea de comando de la auditoría para el entorno (PRD lleva --permitir-prd)."""
    cfg, mk = ctx.config, ctx.config["meraki"]
    cmd = [
        sys.executable,
        str(AUDITORIA),
        "--entorno",
        ctx.entorno,
        "--perfil",
        cfg["perfil_aws"],
        "--region",
        cfg["region"],
        "--meraki-org",
        mk.get("org_nombre", "Net_EnforcerDuoc_2"),
        "--meraki-red",
        mk.get("red_nombre", "Net_EnforcerDuoc_2"),
        "--salida",
        str(RESULTADOS),
    ]
    if not con_ec2:
        cmd += ["--componentes", "aws,meraki,github"]
    if ctx.es_prd:
        cmd.append("--permitir-prd")
    return cmd


def correr(ctx: Contexto, con_ec2: bool) -> Path | None:
    """Corre la auditoría mostrando su avance; devuelve la carpeta de la corrida."""
    key = meraki_key()
    code, salida = ejecutar_vivo(comando(ctx, con_ec2), env={"MERAKI_API_KEY": key or ""})
    m = re.search(r"^Informe: (.+informe\.html)\s*$", salida, re.M)
    if code != 0 or not m:
        consola.print(f"[red]La auditoría no terminó bien (código {code}).[/]")
        return None
    return Path(m.group(1).strip()).parent


def verificar_org(carpeta: Path, org_id: str) -> str | None:
    """None si se auditó la org esperada; si no, el motivo (para alertar)."""
    datos = json.loads((carpeta / "datos.json").read_text(encoding="utf-8"))
    mk = datos.get("meraki") or {}
    if "no_verificable" in mk:
        return str(mk["no_verificable"])
    auditada = str((mk.get("org") or {}).get("id"))
    return None if auditada == org_id else f"se auditó la org {auditada}, no la {org_id}"


def leer_fallas(carpeta: Path) -> dict[tuple[str, str], dict[str, str]]:
    """Fallas de una corrida (clave: id del hallazgo + equipo)."""
    return leer_estados(carpeta, ("falla",))


def leer_mitigados(carpeta: Path) -> dict[tuple[str, str], dict[str, str]]:
    """Hallazgos que dejaron de ser falla sin corregirse: compensados o riesgos aceptados."""
    return leer_estados(carpeta, ("compensado", "riesgo_aceptado"))


def leer_estados(carpeta: Path, estados: tuple[str, ...]) -> dict[tuple[str, str], dict[str, str]]:
    ruta = carpeta / "correcciones.csv"
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    # El equipo de Meraki lleva el nombre de la org (cambió de "Meraki DuocUC" a la org nueva):
    # se normaliza para que un cambio de etiqueta no parezca "corregido" + "nuevo".
    return {
        (r["id"], "Meraki" if r.get("componente") == "meraki" else r["equipo"]): r
        for r in filas
        if r.get("estado") in estados
    }


def corrida_anterior(carpeta: Path, entorno: str) -> Path | None:
    """La corrida anterior del mismo entorno (carpetas AAAA-MM-DD_HHMM_<entorno>)."""
    patron = re.compile(rf"^\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}_{entorno}$")
    previas = sorted(
        c
        for c in carpeta.parent.iterdir()
        if c.is_dir()
        and patron.match(c.name)
        and c.name < carpeta.name
        and (c / "correcciones.csv").exists()
    )
    return previas[-1] if previas else None


COMPONENTES = ("ec2", "aws", "meraki", "github")


def componentes_auditados(carpeta: Path) -> set[str]:
    """Componentes que la corrida recolectó (datos.json)."""
    datos = json.loads((carpeta / "datos.json").read_text(encoding="utf-8"))
    return {c for c in COMPONENTES if c in datos}


def componente_de(fila: dict[str, str]) -> str:
    """frr, fw, radius, syslog… salen del componente ec2 (contenedores del lab)."""
    c = fila.get("componente", "")
    return c if c in ("aws", "meraki", "github") else "ec2"


def solo(
    fallas: dict[tuple[str, str], dict[str, str]], componentes: set[str]
) -> dict[tuple[str, str], dict[str, str]]:
    return {k: v for k, v in fallas.items() if componente_de(v) in componentes}


def comparar(
    antes: dict[tuple[str, str], dict[str, str]],
    ahora: dict[tuple[str, str], dict[str, str]],
    mitigados: dict[tuple[str, str], dict[str, str]] | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Clasifica las fallas: corregido (estaba y ya no), sigue (en ambas) y nuevo.

    Una falla que pasó a compensada o a riesgo aceptado no está corregida (el riesgo sigue,
    reducido o asumido): va en su propia lista, con la fila de la corrida actual.
    Pasar solo los componentes auditados en ambas corridas (ver `solo`): si no, todo lo que la
    corrida anterior no revisó aparecería como "nuevo".
    """
    mitigados = mitigados or {}
    salieron = sorted(antes.keys() - ahora.keys())
    return {
        "corregido": [antes[k] for k in salieron if k not in mitigados],
        "compensado": [
            mitigados[k] for k in salieron if mitigados.get(k, {}).get("estado") == "compensado"
        ],
        "aceptado": [
            mitigados[k]
            for k in salieron
            if mitigados.get(k, {}).get("estado") == "riesgo_aceptado"
        ],
        "sigue": [ahora[k] for k in sorted(antes.keys() & ahora.keys())],
        "nuevo": [ahora[k] for k in sorted(ahora.keys() - antes.keys())],
    }


def mostrar_comparacion(
    comp: dict[str, list[dict[str, str]]], ahora: dict[tuple[str, str], dict[str, str]]
) -> None:
    t = Table(title="Fallas por severidad (corrida actual)")
    for col in ("Severidad", "Total", "Nuevas", "Siguen"):
        t.add_column(col)
    for s in SEVERIDADES:
        tot = sum(r["severidad"] == s for r in ahora.values())
        if tot or any(r["severidad"] == s for r in comp["corregido"]):
            t.add_row(
                s,
                str(tot),
                str(sum(r["severidad"] == s for r in comp["nuevo"])),
                str(sum(r["severidad"] == s for r in comp["sigue"])),
            )
    consola.print(t)
    consola.print(
        f"[green]Corregidas desde la corrida anterior: {len(comp['corregido'])}[/] · "
        f"compensadas: {len(comp.get('compensado', []))} · "
        f"aceptadas: {len(comp.get('aceptado', []))} · "
        f"[yellow]siguen: {len(comp['sigue'])}[/] · [red]nuevas: {len(comp['nuevo'])}[/]"
    )
    por_resp = Counter(r["responsable"] for r in ahora.values())
    if por_resp:
        consola.print(
            "Fallas por responsable: "
            + " · ".join(f"{r}: {n}" for r, n in sorted(por_resp.items()))
        )
    criticas = [r for r in ahora.values() if r["severidad"] in ("Crítica", "Alta")]
    if criticas:
        t = Table(title="Críticas y altas")
        for col in ("ID", "Equipo", "Hallazgo", "Severidad", "Responsable"):
            t.add_column(col)
        for r in criticas:
            t.add_row(r["id"], r["equipo"], r["titulo"], r["severidad"], r["responsable"])
        consola.print(t)


def resumen_md(
    carpeta: Path,
    anterior: Path | None,
    comp: dict[str, list[dict[str, str]]],
    ahora: dict[tuple[str, str], dict[str, str]],
) -> Path:
    """Resumen de la comparación en la carpeta de la corrida (evidencia; fuera de Git)."""
    conteo = Counter(r["severidad"] for r in ahora.values())
    lineas = [
        f"# Comparación de auditoría — {carpeta.name}",
        "",
        f"Corrida anterior: {anterior.name if anterior else 'ninguna (primera del entorno)'}",
        "",
        "Fallas actuales: "
        + (", ".join(f"{s} {conteo[s]}" for s in SEVERIDADES if conteo[s]) or "ninguna"),
        "",
    ]
    secciones = (
        ("corregido", "Corregido"),
        ("compensado", "Compensado (sin corregir: queda un riesgo residual)"),
        ("aceptado", "Pasó a riesgo aceptado (sin corregir: riesgo asumido)"),
        ("sigue", "Sigue"),
        ("nuevo", "Nuevo"),
    )
    for clave, titulo in secciones:
        filas = comp.get(clave, [])
        lineas += [f"## {titulo} ({len(filas)})", ""]
        lineas += [
            f"- {r['id']} · {r['equipo']} · {r['titulo']} · {r['severidad']} · {r['responsable']}"
            for r in filas
        ] or ["- (nada)"]
        lineas.append("")
    ruta = carpeta / "comparacion.md"
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    return ruta


def borradores(carpeta: Path) -> list[Path]:
    return sorted(carpeta.glob("mensaje_para_*.md"))


def resumen_corto(ahora: dict[tuple[str, str], dict[str, str]]) -> str:
    conteo = Counter(r["severidad"] for r in ahora.values())
    return ", ".join(f"{s} {conteo[s]}" for s in SEVERIDADES if conteo[s]) or "sin fallas"


def datos_meraki_ok(carpeta: Path) -> dict[str, Any]:
    """Nombre de la org y la red auditadas (para mostrar)."""
    mk = json.loads((carpeta / "datos.json").read_text(encoding="utf-8")).get("meraki") or {}
    return {"org": (mk.get("org") or {}).get("nombre"), "red": (mk.get("red") or {}).get("nombre")}
