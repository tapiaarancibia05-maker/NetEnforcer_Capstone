"""Acciones de la consola web: las 9 opciones de la consola R4, con pasos visibles y planes.

Reutiliza los módulos de `consola_r4` (los mismos de la terminal). Cada acción de lectura corre
como tarea con pasos; cada acción que cambia algo se arma primero como `Plan` (solo lectura) y se
ejecuta solo tras la confirmación escrita (ver `seguridad.py`). Las reglas del equipo se mantienen:
nunca trabajar en main, PRD (el lab) no se enciende ni se apaga desde la consola, Meraki con
respaldo y reversión, y Git solo después de revisar los mensajes del equipo. Desde el paso QA→PRD
(01/11) la línea base, su reversión y el drift también corren en PRD, siempre con la palabra PRD.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from consola_r4 import (
    auditoria_formal,
    cierre,
    ciclo,
    drift,
    failover,
    inicio,
    linea_base,
    meraki_lb,
    preauditoria,
    roles,
)
from consola_r4.nucleo import (
    RAIZ,
    Contexto,
    GuardaError,
    Riesgo,
    SesionAwsVencida,
    cargar_config,
    ejecutar,
    meraki_key,
    registrar,
    verificar_identidad_aws,
)

from . import historial
from .seguridad import Plan
from .tareas import Tarea

PYTHON = Path(sys.executable)
CODIGO = RAIZ / "03_Codigo_Fuente"
CONSOLA = RAIZ / "07_Pruebas" / "Consola_R4"
# Inicio del aviso de «nada que traer» al poner al día: la página lo muestra como aviso,
# no como falla.
AL_DIA = "Ya está al día:"
AUDITORIA_DIR = RAIZ / "07_Pruebas" / "Auditoria_Seguridad"
_CONVENCIONAL = re.compile(
    r"^(feat|fix|test|docs|chore|ci|refactor|style|perf|build)(\([\w./-]+\))?!?: \S"
)
_ATRIBUCION_IA = re.compile(
    r"co-authored-by:.*(cursor|claude|anthropic|copilot|openai|chatgpt|gemini|kiro|codeium|"
    r"windsurf)|generated with|generado con (claude|ia|chatgpt|copilot)",
    re.I,
)


class Sesion:
    """Estado de la consola web: entorno activo, identidad AWS y fotos de trabajo."""

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        entorno: str = "QA",
        confirmado: bool = True,
    ) -> None:
        self.config = config if config is not None else cargar_config()
        self.entorno = entorno
        # La consola real arranca sin confirmar: nada corre hasta escribir PRD o QA.
        self.entorno_confirmado = confirmado
        self.arn: str | None = None
        self.foto_meraki: dict[str, Any] | None = None
        self.medicion_lab: dict[str, Any] | None = None

    @property
    def ctx(self) -> Contexto:
        return Contexto(self.entorno, self.config, self.arn)

    def verificar_aws(self) -> dict[str, Any]:
        try:
            self.arn = verificar_identidad_aws(self.config)
            return {"ok": True, "arn": self.arn}
        except SesionAwsVencida as exc:
            self.arn = None
            return {"ok": False, "vencida": True, "mensaje": str(exc)}
        except GuardaError as exc:
            self.arn = None
            return {"ok": False, "vencida": False, "mensaje": str(exc)}

    def requiere_aws(self) -> None:
        if not self.arn and not self.verificar_aws()["ok"]:
            raise GuardaError(
                f"Sin sesión AWS: ejecuta aws login --profile {self.config['perfil_aws']} "
                "(botón «Iniciar sesión AWS» arriba)."
            )


def _git(*args: str, timeout: int = 120) -> tuple[int, str]:
    return ejecutar(["git", "-C", str(RAIZ), "--no-optional-locks", *args], timeout=timeout)


def _git_escribe(*args: str, timeout: int = 180) -> tuple[int, str]:
    """Git que escribe (commit, merge, push): sin --no-optional-locks."""
    return ejecutar(["git", "-C", str(RAIZ), *args], timeout=timeout)


def _rama(sesion: Sesion) -> str:
    _, rama = _git("branch", "--show-current")
    return rama.strip()


def _exigir_rama_personal(sesion: Sesion) -> str:
    rama = _rama(sesion)
    if rama == "main":
        raise GuardaError("Estás en main: cambia a tu rama antes de trabajar.")
    if rama != sesion.config["rama"]:
        raise GuardaError(
            f"Rama actual '{rama}': la consola trabaja solo en {sesion.config['rama']}."
        )
    return rama


# ============================================================== estado (solo lectura, sin tarea)


def estado_sesion(sesion: Sesion) -> dict[str, Any]:
    cfg = sesion.config
    return {
        "entorno": sesion.entorno,
        "entorno_confirmado": sesion.entorno_confirmado,
        "aws": {"perfil": cfg["perfil_aws"], "arn": sesion.arn},
        "rama": _rama(sesion),
        "rama_esperada": cfg["rama"],
        "meraki_key": bool(meraki_key()),
        "ec2": cfg["ec2"],
        "meraki": {k: v for k, v in cfg["meraki"].items()},
    }


def estado_ec2(sesion: Sesion) -> list[dict[str, Any]]:
    sesion.requiere_aws()
    cfg = sesion.config
    # Una consulta por instancia, en paralelo (cada una son 2 llamadas a la CLI de AWS).
    with ThreadPoolExecutor(max_workers=len(cfg["ec2"])) as grupo:
        partes = grupo.map(
            lambda e: inicio.ec2_estado({**cfg, "ec2": {e: cfg["ec2"][e]}}), list(cfg["ec2"])
        )
    filas = [f for parte in partes for f in parte]
    for f in filas:
        f["quien"] = cierre.quien_encendio(f.get("ultimo_evento", "")) or ""
        f["id"] = sesion.config["ec2"][f["entorno"]]["id"]
    return filas


def _cliente_meraki() -> meraki_lb.Cliente:
    key = meraki_key()
    if not key:
        raise GuardaError("No existe la variable de usuario MERAKI_API_KEY.")
    return meraki_lb.Cliente(key)


# Fin del período de gracia de la licencia: la API responde expirationDate "N/A" porque la org
# nunca tuvo licencia; la fecha solo aparece en el panel web (verificada con captura el 26/10/2026).
# Se puede sobrescribir en la configuración personal: meraki.gracia_licencia {hasta, fuente}.
GRACIA_LICENCIA = {"hasta": "2027-02-12", "fuente": "panel de Meraki, verificado el 26/10/2026"}


def gracia_licencia(mk: dict[str, Any], hoy: Any = None) -> dict[str, Any]:
    g = {**GRACIA_LICENCIA, **(mk.get("gracia_licencia") or {})}
    try:
        hasta = datetime.strptime(g["hasta"], "%Y-%m-%d").date()
    except (KeyError, ValueError):
        return {}
    dias = (hasta - (hoy or datetime.now().date())).days
    return {
        "gracia_hasta": hasta.strftime("%d/%m/%Y"),
        "gracia_fuente": g["fuente"],
        "gracia_dias": dias,
    }


def estado_meraki(sesion: Sesion) -> dict[str, Any]:
    """Licencia, los 6 equipos, WAN, warm spare, SSID y consumo de la API (solo GET)."""
    mk = sesion.config["meraki"]
    c = _cliente_meraki()
    org, red = f"/organizations/{mk['org_id']}", f"/networks/{mk['red_id']}"
    lic = c.get(f"{org}/licenses/overview")
    equipos = {d["serial"]: d for d in c.get(f"{red}/devices")}
    estados = {d["serial"]: d for d in c.get(f"{org}/devices/statuses")}
    uplinks = c.get(f"{org}/appliance/uplink/statuses")
    ws = c.get(f"{red}/appliance/warmSpare")
    ssids = c.get(f"{red}/wireless/ssids")
    api = c.get(f"{org}/apiRequests/overview?timespan=3600")
    codigos = {str(k): int(v) for k, v in (api.get("responseCodeCounts") or {}).items()}
    filas = []
    for serial, d in sorted(
        equipos.items(), key=lambda x: (x[1].get("model", ""), x[1].get("name", ""))
    ):
        e = estados.get(serial, {})
        filas.append(
            {
                "nombre": d.get("name") or serial,
                "modelo": d.get("model"),
                "serial": serial,
                "estado": e.get("status", "desconocido"),
                "ip_gestion": d.get("lanIp") or e.get("lanIp") or "",
                "firmware": d.get("firmware", ""),
                "ultimo_reporte": e.get("lastReportedAt", ""),
            }
        )
    wan = []
    for u in uplinks:
        for x in u.get("uplinks", []):
            wan.append(
                {
                    "serial": u.get("serial"),
                    "rol": (u.get("highAvailability") or {}).get("role", ""),
                    "interfaz": x.get("interface"),
                    "estado": x.get("status"),
                    "asignacion": x.get("ipAssignedBy") or "",
                }
            )
    return {
        "licencia": {
            "estado": lic.get("status"),
            "vence": lic.get("expirationDate"),
            **gracia_licencia(mk),
        },
        "equipos": filas,
        "wan": wan,
        "warm_spare": {
            "activo": ws.get("enabled"),
            "primario": ws.get("primarySerial"),
            "respaldo": ws.get("spareSerial"),
        },
        "ssids": [
            {
                "numero": s["number"],
                "nombre": s["name"],
                "activo": s["enabled"],
                "oculto": not s.get("visible", True),
                "banda": s.get("bandSelection"),
                "vlan": s.get("defaultVlanId") if s.get("useVlanTagging") else None,
                "auth": s.get("authMode"),
            }
            for s in ssids
            if s["enabled"] or not s["name"].startswith("Unconfigured")
        ],
        "api_1h": {"total": sum(codigos.values()), "429": codigos.get("429", 0)},
        "solicitudes": c.solicitudes,
    }


def estado_git(sesion: Sesion) -> dict[str, Any]:
    """Rama, cambios, distancia con main, mensajes nuevos, PR abiertas y CI de main."""
    cfg = sesion.config
    g = inicio.git_estado(cfg, traer=False)
    _, porcelana = _git("status", "--porcelain=v1", "--untracked-files=all")
    cambios = []
    for linea in porcelana.splitlines():
        if len(linea) > 3:
            ruta = linea[3:].strip().strip('"')
            if " -> " in ruta:
                ruta = ruta.split(" -> ", 1)[1]
            cambios.append({"codigo": linea[:2], "ruta": ruta})
    _, stat = _git("diff", "--stat", "HEAD")
    _, sin_subir = _git("rev-list", "--count", f"origin/{cfg['rama']}..{cfg['rama']}")
    code, prs = ejecutar(
        ["gh", "pr", "list", "--state", "open", "--json", "number,title,author,headRefName,url"],
        timeout=40,
    )
    code_ci, ci = ejecutar(
        [
            "gh",
            "run",
            "list",
            "--branch",
            "main",
            "--limit",
            "1",
            "--json",
            "conclusion,status,headSha,displayTitle,createdAt",
        ],
        timeout=40,
    )
    return {
        **g,
        "cambios": cambios,
        "diff_stat": stat.strip(),
        "sin_subir": sin_subir.strip() or "?",
        "buzon_nuevos": inicio.mensajes_nuevos(RAIZ / cfg["buzon"]),
        "prs": json.loads(prs) if code == 0 and prs.strip().startswith("[") else [],
        "ci_main": (
            (json.loads(ci) or [{}])[0] if code_ci == 0 and ci.strip().startswith("[") else {}
        ),
    }


def diff_archivo(ruta: str) -> str:
    """Diff de un archivo de la lista de cambios (o su contenido si es nuevo)."""
    destino = (RAIZ / ruta).resolve()
    if RAIZ.resolve() not in destino.parents:
        raise GuardaError("Ruta fuera del repositorio.")
    _, conocido = _git("ls-files", "--error-unmatch", ruta)
    if "error" in conocido.lower() and destino.is_file():
        texto = destino.read_text(encoding="utf-8", errors="replace")
        return "".join(f"+{x}\n" for x in texto.splitlines())[:200_000]
    _, d = _git("diff", "HEAD", "--", ruta)
    return d[:200_000]


# ================================================================= 1 · inicio de sesión


def tarea_inicio(t: Tarea, sesion: Sesion, traer: bool = True) -> dict[str, Any]:
    cfg = sesion.config
    t.paso("aws", "Sesión AWS")
    aws = sesion.verificar_aws()
    t.paso("aws", "Sesión AWS", "ok" if aws["ok"] else "aviso", aws.get("arn") or aws["mensaje"])
    t.paso("git", "Git: traer cambios de GitHub y revisar main")
    git = inicio.git_estado(cfg, traer)
    alertas = [c for c in git["commits_nuevos_main"] if c["alertas"]]
    t.paso(
        "git",
        "Git: traer cambios de GitHub y revisar main",
        "aviso" if alertas or git["rama_atras_de_main"] not in ("0", "?") else "ok",
        f"{len(git['commits_nuevos_main'])} commits nuevos en main ({len(alertas)} con alerta) · "
        f"{git['rama_actual']}: {git['rama_atras_de_main']} atrás, "
        f"{git['rama_adelante_de_main']} adelante · {len(git['cambios_sin_commit'])} sin commit",
    )
    t.paso("mensajes", "Mensajes del equipo")
    buzon = inicio.mensajes_nuevos(RAIZ / cfg["buzon"])
    en_main = git["mensajes_en_commits_nuevos"]
    t.paso(
        "mensajes",
        "Mensajes del equipo",
        "aviso" if buzon or en_main else "ok",
        f"{len(buzon)} nuevos en tu buzón · {len(en_main)} en los commits nuevos de main",
    )
    ec2: list[dict[str, Any]] = []
    t.paso("ec2", "EC2 (QA y PRD)")
    if sesion.arn:
        ec2 = estado_ec2(sesion)
        t.paso(
            "ec2", "EC2 (QA y PRD)", "ok", " · ".join(f"{e['entorno']} {e['estado']}" for e in ec2)
        )
    else:
        t.paso("ec2", "EC2 (QA y PRD)", "aviso", "sin sesión AWS")
    t.paso("meraki", "Meraki")
    try:
        mk = estado_meraki(sesion)
        en_linea = sum(e["estado"] == "online" for e in mk["equipos"])
        t.paso(
            "meraki",
            "Meraki",
            "ok" if en_linea == len(mk["equipos"]) else "aviso",
            f"licencia {mk['licencia']['estado']} · {en_linea}/{len(mk['equipos'])} en línea",
        )
    except (GuardaError, RuntimeError) as exc:
        mk = {"error": str(exc)}
        t.paso("meraki", "Meraki", "falla", str(exc))
    t.paso("tablero", "Tablero y notas de claude.ai")
    tablero = inicio.tablero_resumen(inicio.SYNC / "TABLERO.md")
    notas = inicio.notas_claudeai_pendientes(inicio.SYNC / "sesiones", inicio.SYNC / "TABLERO.md")
    nota = inicio.nota_vigente(inicio.SYNC / "sesiones", inicio.SYNC / "TABLERO.md")
    t.paso(
        "tablero",
        "Tablero y notas de claude.ai",
        "aviso" if notas or nota.get("tablero_atrasado") else "ok",
        tablero.get("ultima_actualizacion", "")
        + (f" · {len(notas)} notas por incorporar" if notas else "")
        + (
            f" · hay avances más nuevos en {nota['archivo']}"
            if nota.get("tablero_atrasado")
            else ""
        ),
    )
    datos = {
        "entorno": sesion.entorno,
        "git": git,
        "mensajes_nuevos": buzon,
        "ec2": [{k: e[k] for k in ("entorno", "nombre", "estado", "ultimo_evento")} for e in ec2],
        "aws": sesion.arn or "sin sesión AWS",
        "meraki": _meraki_para_nota(mk),
        "notas_claudeai": notas,
        "tablero": tablero,
        "nota_vigente": nota,
    }
    t.paso("nota", "Nota de sesión")
    ruta, nueva = inicio.crear_nota(datos)
    t.paso("nota", "Nota de sesión", "ok", f"{'creada' if nueva else 'actualizada'}: {ruta.name}")
    registrar("inicio de sesión (web)", sesion.ctx, str(ruta))
    return {**datos, "meraki_detalle": mk, "ec2_detalle": ec2}


def _meraki_para_nota(mk: dict[str, Any]) -> dict[str, Any]:
    if "error" in mk:
        return mk
    return {
        "licencia": mk["licencia"]["estado"],
        "equipos": [{"estado": e["estado"]} for e in mk["equipos"]],
        "api_1h": mk["api_1h"],
    }


def plan_poner_al_dia(sesion: Sesion, revisados: bool) -> Plan:
    cfg = sesion.config
    g = inicio.git_estado(cfg, traer=True)
    if g["rama_actual"] != cfg["rama"]:
        raise GuardaError(f"Estás en '{g['rama_actual']}': no se toca tu rama.")
    pasos = []
    if g["commits_nuevos_main"]:
        pasos.append(f"git fetch origin main:main ({len(g['commits_nuevos_main'])} commits nuevos)")
    if g["rama_atras_de_main"] not in ("0", "?") or g["commits_nuevos_main"]:
        pasos.append(f"git merge --ff-only main en {cfg['rama']}")
    # Primero se dice si no hay nada que traer: con 0 atrás y sin commits nuevos, los cambios sin
    # commit no importan (antes salía ese error aunque la rama estuviera al día).
    if not pasos:
        raise GuardaError(
            f"{AL_DIA} {cfg['rama']} no está atrás de main y main no trae commits nuevos."
        )
    if g["cambios_sin_commit"]:
        raise GuardaError("Hay cambios sin commit: haz commit (pestaña Git) antes de poner al día.")
    if g["mensajes_en_commits_nuevos"] and not revisados:
        raise GuardaError("Main trae mensajes del equipo: revísalos y marca «Ya los revisé».")
    _, antes = _git("rev-parse", "--short", "HEAD")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("main", "Poner al día main local")
        code, out = _git_escribe("fetch", "origin", "main:main")
        t.paso(
            "main", "Poner al día main local", "ok" if code == 0 else "falla", out.strip()[-300:]
        )
        if code != 0:
            raise GuardaError(out.strip())
        t.paso("rama", f"Avance directo de {cfg['rama']}")
        code, out = _git_escribe("merge", "--ff-only", "main")
        if code != 0:
            t.paso(
                "rama",
                f"Avance directo de {cfg['rama']}",
                "falla",
                "Tu rama y main divergieron: hazlo con Claude Code (git merge main).",
            )
            raise GuardaError("no se pudo por avance directo")
        t.paso("rama", f"Avance directo de {cfg['rama']}", "ok", out.strip()[-300:])
        registrar("rama al día con main (web)", sesion.ctx, "ok")
        return {"ok": True}

    return Plan(
        "poner_al_dia",
        f"Poner al día {cfg['rama']} con main",
        Riesgo.LOCAL,
        sesion.entorno,
        pasos,
        f"git reset --hard {antes.strip()}",
        ejecutar_plan,
    )


# ================================================================= 2 · EC2


def plan_ec2(sesion: Sesion, entorno: str, accion: str) -> Plan:
    sesion.requiere_aws()
    cfg = sesion.config
    if entorno not in cfg["ec2"] or accion not in ("encender", "apagar"):
        raise GuardaError("Pedido inválido.")
    if entorno == "PRD":
        raise GuardaError(
            "PRD (el lab) no se enciende ni se apaga desde la consola: se acuerda con el equipo."
        )
    datos = cfg["ec2"][entorno]
    fila = next(e for e in estado_ec2(sesion) if e["entorno"] == entorno)
    if accion == "encender" and fila["estado"] != "stopped":
        raise GuardaError(f"{datos['nombre']} está {fila['estado']}: no se puede encender ahora.")
    if accion == "apagar" and fila["estado"] != "running":
        raise GuardaError(f"{datos['nombre']} está {fila['estado']}: no se puede apagar ahora.")
    resumen = [f"{accion} {datos['nombre']} ({datos['id']}) en {entorno}"]
    if accion == "apagar" and fila["quien"] and fila["quien"] != cfg["usuario_iam"]:
        resumen.append(
            f"⚠️ La encendió {fila['quien']}: puede estar trabajando. Pregúntale antes de apagarla."
        )
    if accion == "encender":
        resumen.append("Consume créditos de AWS: apágala al terminar (pestaña Cierre).")
    base = ["--profile", cfg["perfil_aws"], "--region", cfg["region"]]

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        ctx = Contexto(entorno, cfg, sesion.arn)
        if accion == "encender":
            t.paso("encender", f"Encender {datos['nombre']} y esperar a SSM")
            ok = preauditoria.encender_y_esperar(ctx)
            t.paso(
                "encender", f"Encender {datos['nombre']} y esperar a SSM", "ok" if ok else "falla"
            )
            registrar(f"encendida {datos['nombre']} (web)", ctx, "ok" if ok else "falla")
            return {"ok": ok}
        t.paso("apagar", f"Apagar {datos['nombre']}")
        code, out = ejecutar(
            [
                "aws",
                "ec2",
                "stop-instances",
                *base,
                "--instance-ids",
                datos["id"],
                "--query",
                "StoppingInstances[0].CurrentState.Name",
                "--output",
                "text",
            ]
        )
        t.paso("apagar", f"Apagar {datos['nombre']}", "ok" if code == 0 else "falla", out.strip())
        registrar(f"apagada {datos['nombre']} (web)", ctx, out.strip())
        return {"ok": code == 0, "estado": out.strip()}

    return Plan(
        "ec2",
        f"{accion.capitalize()} {datos['nombre']}",
        Riesgo.COMPARTIDO,
        entorno,
        resumen,
        f"aws ec2 {'stop' if accion == 'encender' else 'start'}-instances "
        f"--instance-ids {datos['id']}",
        ejecutar_plan,
    )


# ================================================================= 3 · Meraki: SSID


def plan_ssid(sesion: Sesion, numero: int, activar: bool) -> Plan:
    mk = sesion.config["meraki"]
    c = _cliente_meraki()
    ruta = f"/networks/{mk['red_id']}/wireless/ssids/{int(numero)}"
    actual = c.get(ruta)
    if bool(actual["enabled"]) == activar:
        raise GuardaError(
            f"El SSID '{actual['name']}' ya está {'encendido' if activar else 'apagado'}."
        )
    resumen = [
        f"{'Encender' if activar else 'Apagar'} el SSID {numero} '{actual['name']}' "
        f"({'oculto' if not actual.get('visible', True) else 'visible'}, "
        f"{actual.get('bandSelection')}, "
        f"VLAN {actual.get('defaultVlanId') if actual.get('useVlanTagging') else 'sin etiqueta'})",
        "Meraki no tiene QA: el cambio se aplica al instante en el sitio real.",
    ]

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("ssid", resumen[0])
        r = c.put(ruta, {"enabled": activar})
        ok = bool(r.get("enabled")) == activar
        t.paso("ssid", resumen[0], "ok" if ok else "falla", f"enabled={r.get('enabled')}")
        registrar(
            f"SSID {numero} {'encendido' if activar else 'apagado'} (web)", sesion.ctx, str(ok)
        )
        return {"ok": ok}

    return Plan(
        "ssid",
        f"{'Encender' if activar else 'Apagar'} SSID {actual['name']}",
        Riesgo.COMPARTIDO,
        "MERAKI",
        resumen,
        f'PUT {ruta} {{"enabled": {str(not activar).lower()}}}',
        ejecutar_plan,
    )


# ================================================================= 4 · pre-auditoría


def _ec2_lista(sesion: Sesion, con_ec2: bool) -> bool:
    if not con_ec2:
        return False
    sesion.requiere_aws()
    estado = preauditoria.estado_ec2(sesion.ctx)
    if estado != "running":
        raise GuardaError(
            f"La EC2 de {sesion.entorno} está {estado}: enciéndela (pestaña EC2) o corre en modo "
            "parcial (sin el lab)."
        )
    return True


def _filas_vista(filas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "id": f["id"],
            "area": f["area"],
            "control": f["control"],
            "nivel": f["nivel"],
            "normas": f.get("normas", []),
            "equipos": f.get("equipos", []),
            "cumple": f["cumple"],
            "evidencia": f["evidencia"],
        }
        for f in filas
    ]


def tarea_preauditoria(t: Tarea, sesion: Sesion, con_ec2: bool) -> dict[str, Any]:
    sesion.requiere_aws()
    con = _ec2_lista(sesion, con_ec2)
    t.paso("medir", "Recolectar hechos y evaluar el catálogo de controles")
    filas = preauditoria.ejecutar_preauditoria(sesion.ctx, con_ec2=con)
    t.paso(
        "medir",
        "Recolectar hechos y evaluar el catálogo de controles",
        "ok",
        preauditoria.totales(filas),
    )
    t.paso("guardar", "Guardar la matriz (Local_NoGit)")
    ruta = preauditoria.mostrar_y_guardar(filas, sesion.ctx)
    preauditoria.guardar_completa(filas, sesion.entorno)
    t.paso("guardar", "Guardar la matriz (Local_NoGit)", "ok", ruta.name)
    registrar(f"pre-auditoría web ({preauditoria.totales(filas)})", sesion.ctx, str(ruta))
    return {
        "filas": _filas_vista(filas),
        "totales": preauditoria.totales(filas),
        "ruta": str(ruta.relative_to(RAIZ)),
        "leyenda": preauditoria.LEYENDA,
        "parcial": not con,
    }


# ================================================================= 5 · línea base


def tarea_lb_meraki_foto(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    mk = sesion.config["meraki"]
    lb = meraki_lb.cargar()
    t.paso("foto", "Foto de Meraki (solo lectura)")
    c = _cliente_meraki()
    foto = meraki_lb.foto(c, mk["red_id"], mk["org_id"])
    sesion.foto_meraki = foto
    t.paso("foto", "Foto de Meraki (solo lectura)", "ok", f"{c.solicitudes} solicitudes GET")
    t.paso("brechas", "Comparar con linea_base_meraki.yaml")
    pendientes = meraki_lb.brechas(foto, lb)
    t.paso(
        "brechas",
        "Comparar con linea_base_meraki.yaml",
        "ok" if not pendientes else "aviso",
        f"{len(pendientes)} brechas" if pendientes else "cumple la línea base",
    )
    previa = meraki_lb.ultima_reversion()
    return {
        "etapas": {
            e: {"titulo": d["titulo"], "riesgo": d["riesgo"]} for e, d in lb["etapas"].items()
        },
        "brechas": [
            {
                "etapa": x.etapa,
                "recurso": x.recurso,
                "detalle": x.detalle,
                "metodo": x.metodo,
                "ruta": x.ruta,
                "clave": _clave(x),
            }
            for x in pendientes
        ],
        "ultima_reversion": previa.parent.name if previa else "",
        "version": _version_lb(),
    }


def _version_lb() -> str:
    primera = meraki_lb.LINEA_BASE.read_text(encoding="utf-8").splitlines()[0]
    m = re.search(r"v\d+\.\d+", primera)
    return m.group(0) if m else ""


def _clave(c: meraki_lb.Cambio) -> str:
    """Identifica una brecha dentro de su etapa (para elegirlas una por una en la página)."""
    return f"{c.recurso}|{c.ruta}"


def plan_lb_meraki(sesion: Sesion, etapa: str, claves: list[str] | None = None) -> Plan:
    mk = sesion.config["meraki"]
    lb = meraki_lb.cargar()
    if etapa not in lb["etapas"]:
        raise GuardaError(f"Etapa desconocida: {etapa}")
    c = _cliente_meraki()
    foto = meraki_lb.foto(c, mk["red_id"], mk["org_id"])
    elegida = set(claves or [])
    cambios = [
        x
        for x in meraki_lb.brechas(foto, lb)
        if x.etapa == etapa and (not elegida or _clave(x) in elegida)
    ]
    if not cambios:
        raise GuardaError(f"La etapa {etapa} no tiene brechas: no hay nada que aplicar.")
    resumen = [f"{x.recurso}: {x.detalle} ({x.metodo} {x.ruta})" for x in cambios]
    resumen.append("Justo antes de escribir se toma otra foto: lo que ya esté aplicado se omite.")
    resumen.append("Meraki no tiene QA: cada cambio se aplica al instante en el sitio real.")
    resumen.append("Vigilancia de 4 minutos: si un equipo en línea se cae, se revierte todo solo.")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        # La foto del plan puede estar vieja (otra carga en fila, cambios en el panel): se repite.
        t.paso("foto", "Foto de Meraki justo antes de aplicar (solo lectura)")
        actual = meraki_lb.foto(c, mk["red_id"], mk["org_id"])
        vigentes = [
            x
            for x in meraki_lb.brechas(actual, lb)
            if x.etapa == etapa and (not elegida or _clave(x) in elegida)
        ]
        if not vigentes:
            t.paso("foto", "Foto de Meraki justo antes de aplicar", "ok", "ya estaba aplicada")
            t.etiqueta = "sin cambios"
            registrar(f"línea base Meraki {etapa}: sin cambios (web)", sesion.ctx, "ya aplicada")
            return {"ok": True, "sin_cambios": True, "aplicados": 0}
        omitidos = len(cambios) - len(vigentes)
        t.paso(
            "foto",
            "Foto de Meraki justo antes de aplicar",
            "ok",
            f"{len(vigentes)} por aplicar" + (f" · {omitidos} ya aplicados" if omitidos else ""),
        )
        carpeta = meraki_lb.carpeta_nueva(etapa, meraki_lb.RESPALDOS)
        meraki_lb.guardar(carpeta, "foto_antes.json", actual)
        t.paso("aplicar", f"Aplicar la etapa {etapa} ({len(vigentes)} cambios)")

        def reconsultar() -> list[meraki_lb.Cambio]:
            return meraki_lb.brechas(meraki_lb.foto(c, mk["red_id"], mk["org_id"]), lb, [etapa])

        def avance(ronda: int, rondas: int, estados: dict[str, str], espera: float) -> None:
            if ronda == 0:
                t.paso("aplicar", f"Aplicar la etapa {etapa}", "ok", "escrituras hechas")
            quedan = int((rondas - ronda) * espera)
            en_linea = sum(s == "online" for s in estados.values())
            t.paso(
                "vigilar",
                "Vigilando los equipos (si uno se cae, se revierte todo solo)",
                "corriendo",
                f"ronda {ronda}/{rondas} · {en_linea}/{len(estados)} en línea · "
                f"quedan {quedan // 60}:{quedan % 60:02d}",
                cancelable=False,
            )

        res = meraki_lb.aplicar(
            c,
            vigentes,
            carpeta,
            mk["org_id"],
            reconsultar=None if elegida else reconsultar,
            avance=avance,
        )
        if res.error or res.caidos:
            motivo = res.error or f"equipos fuera de línea: {', '.join(res.caidos)}"
            estado = "revertido" if res.revertido else "REVERSIÓN INCOMPLETA"
            clave_paso = "vigilar" if res.caidos else "aplicar"
            t.paso(clave_paso, f"Aplicar la etapa {etapa}", "falla", f"{motivo} · {estado}")
            t.etiqueta = "revertida por caída" if res.revertido else "falla"
            historial.registrar_cambio(
                "meraki",
                f"Línea base Meraki, etapa {etapa}",
                carpeta.name,
                f"{motivo} · {estado}",
                estado="revertido" if res.revertido else "aplicado",
            )
            registrar(f"línea base Meraki {etapa} FALLÓ (web)", sesion.ctx, f"{motivo} · {estado}")
            return {"ok": False, "motivo": motivo, "estado": estado, "carpeta": carpeta.name}
        t.paso("vigilar", "Vigilancia de los equipos", "ok", "sin caídas en 4 minutos")
        t.paso("verificar", "Foto después y brechas restantes")
        despues = meraki_lb.foto(c, mk["red_id"], mk["org_id"])
        meraki_lb.guardar(carpeta, "foto_despues.json", despues)
        quedan = meraki_lb.brechas(despues, lb)
        de_la_etapa = [x for x in quedan if x.etapa == etapa]
        t.paso(
            "verificar",
            "Foto después y brechas restantes",
            "ok" if not de_la_etapa else "aviso",
            f"etapa {etapa}: {len(de_la_etapa)} brechas · total: {len(quedan)} · "
            f"respaldo {carpeta.name}",
        )
        t.etiqueta = "aplicada"
        cid = historial.registrar_cambio(
            "meraki",
            f"Línea base Meraki, etapa {etapa}",
            carpeta.name,
            f"{len(res.aplicados)} cambios",
        )
        borrador = historial.borrador_bitacora(
            f"Línea base Meraki: etapa {etapa} aplicada",
            "; ".join(f"{x.recurso}: {x.detalle}" for x in res.aplicados)
            + ". Vigilancia de 4 min sin caídas; brechas restantes de la etapa: "
            + f"{len(de_la_etapa)}.",
            "Línea base de seguridad de Meraki (NCG 278 y buenas prácticas); "
            "reversión guardada antes de cada escritura.",
            f"Local_NoGit/R4/respaldo_meraki/{carpeta.name} (fuera de Git)",
        )
        registrar(
            f"línea base Meraki {etapa} ({len(res.aplicados)} cambios, web)",
            sesion.ctx,
            str(carpeta),
        )
        return {
            "ok": True,
            "aplicados": len(res.aplicados),
            "quedan": len(quedan),
            "carpeta": carpeta.name,
            "cambio": cid,
            "borrador": borrador.name,
            "siguiente": "Actualizar la SoT de QA (qa/sot) con el nuevo estado de Meraki, con "
            "acuerdo del equipo (el motor solo vigila lo que está en la SoT).",
        }

    return Plan(
        "lb_meraki",
        f"Aplicar la etapa {etapa} de la línea base Meraki",
        Riesgo.COMPARTIDO,
        "MERAKI",
        resumen,
        "Automática si un equipo se cae; manual con «Revertir» en el historial de cambios "
        "(reversion.json en Local_NoGit/R4/respaldo_meraki).",
        ejecutar_plan,
        datos={"cambios": len(cambios)},
    )


def _revertir_meraki(t: Tarea, sesion: Sesion, carpeta: str) -> dict[str, Any]:
    """Revierte una carga Meraki y verifica que las brechas de su etapa vuelvan a estar."""
    ruta = meraki_lb.RESPALDOS / carpeta
    ops = json.loads((ruta / "reversion.json").read_text(encoding="utf-8"))
    t.paso("previo", "Comprobar que nada cambió después de la carga (solo lectura)")
    cambiadas = _cambios_posteriores(sesion, carpeta, ops)
    if cambiadas:
        t.paso(
            "previo", "Comprobar que nada cambió después de la carga", "falla", ", ".join(cambiadas)
        )
        t.etiqueta = "falla"
        return {"ok": False, "cambiadas": cambiadas, "carpeta": carpeta}
    t.paso(
        "previo", "Comprobar que nada cambió después de la carga", "ok", "sin cambios posteriores"
    )
    t.paso("revertir", f"Revertir {carpeta}")
    errores = meraki_lb.revertir_cambios(_cliente_meraki(), ops)
    t.paso(
        "revertir",
        f"Revertir {carpeta}",
        "falla" if errores else "ok",
        "; ".join(errores) or f"{len(ops)} operaciones",
    )
    mk = sesion.config["meraki"]
    etapa = carpeta.rsplit("_lb_", 1)[-1]
    t.paso("verificar", "Foto después de revertir")
    despues = meraki_lb.foto(_cliente_meraki(), mk["red_id"], mk["org_id"])
    meraki_lb.guardar(ruta, "foto_revertida.json", despues)
    vueltas = [x for x in meraki_lb.brechas(despues, meraki_lb.cargar()) if x.etapa == etapa]
    plan = ruta / "plan.json"
    corregidas = len(json.loads(plan.read_text(encoding="utf-8"))) if plan.exists() else None
    completo = not errores and (corregidas is None or len(vueltas) >= corregidas)
    t.paso(
        "verificar",
        "Foto después de revertir",
        "ok" if completo else "aviso",
        f"brechas de la etapa {etapa} de vuelta: {len(vueltas)}"
        + (f" (la carga había corregido {corregidas})" if corregidas is not None else ""),
    )
    t.etiqueta = "revertida" if not errores else "falla"
    previo = historial.buscar_por_ref("meraki", carpeta)
    if previo and not errores:
        historial.marcar(previo["id"], "revertido", f"{len(ops)} operaciones")
    borrador = historial.borrador_bitacora(
        f"Línea base Meraki: etapa {etapa} revertida",
        f"Se revirtió la carga {carpeta} ({len(ops)} operaciones); brechas de la etapa de "
        f"vuelta: {len(vueltas)}.",
        "Reversión pedida desde la consola R4 (cambio no acordado o prueba terminada).",
        f"Local_NoGit/R4/respaldo_meraki/{carpeta} (fuera de Git)",
    )
    registrar(f"línea base Meraki revertida ({carpeta}, web)", sesion.ctx, str(errores))
    return {"ok": not errores, "errores": errores, "carpeta": carpeta, "borrador": borrador.name}


def plan_lb_meraki_revertir(sesion: Sesion) -> Plan:
    """La carga Meraki más reciente que sigue aplicada (según el historial)."""
    ultima = next(
        (c for c in historial.cambios() if c["tipo"] == "meraki" and c.get("revertible")), None
    )
    if ultima is None:
        raise GuardaError("No hay una carga Meraki aplicada que revertir.")
    return _plan_revertir_meraki(sesion, ultima["ref"])


# Qué parte de la foto de Meraki toca cada ruta de una reversión.
_SECCIONES = (
    ("/appliance/vlans", "vlans"),
    ("/siteToSiteVpn", "vpn"),
    ("/l3FirewallRules", "l3"),
    ("/l7FirewallRules", "l7"),
    ("/alerts/settings", "alertas"),
    ("/appliance/ports", "mx_puertos"),
    ("/switch/ports", "ms_puertos"),
    ("/dhcpServerPolicy", "dhcp_guard"),
    ("/stormControl", "storm"),
)


def _cambios_posteriores(sesion: Sesion, carpeta: str, ops: list[dict[str, Any]]) -> list[str]:
    """Partes de Meraki que cambiaron después de la carga (por la consola o por fuera).

    La reversión vuelve a la foto previa a la carga: si después alguien cambió esas mismas
    partes, revertir también borraría ese trabajo (p. ej., la VLAN 40 del Wi-Fi de prueba).
    """
    despues = meraki_lb.RESPALDOS / carpeta / "foto_despues.json"
    if not despues.exists():
        return ["sin foto posterior a la carga para comparar"]
    guardada = json.loads(despues.read_text(encoding="utf-8"))
    mk = sesion.config["meraki"]
    actual = meraki_lb.foto(_cliente_meraki(), mk["red_id"], mk["org_id"])
    tocadas = {s for o in ops for patron, s in _SECCIONES if patron in o["ruta"]}

    def igual(a: Any, b: Any) -> bool:
        return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)

    return sorted(s for s in tocadas if not igual(guardada.get(s), actual.get(s)))


def _plan_revertir_meraki(sesion: Sesion, carpeta: str) -> Plan:
    rev = meraki_lb.RESPALDOS / carpeta / "reversion.json"
    if not rev.exists():
        raise GuardaError(f"No hay reversion.json en {carpeta}.")
    ops = json.loads(rev.read_text(encoding="utf-8"))
    cambiadas = _cambios_posteriores(sesion, carpeta, ops)
    if cambiadas:
        raise GuardaError(
            f"No se revierte {carpeta}: Meraki cambió después de esa carga en "
            f"{', '.join(cambiadas)}. La reversión borraría ese trabajo; revísalo con "
            "Claude Code y el equipo antes."
        )
    resumen = [f"{o['metodo']} {o['ruta']}" for o in reversed(ops)] or ["(sin operaciones)"]
    resumen.append("Después se toma otra foto y se verifica que la etapa quedó como antes.")
    return Plan(
        "lb_meraki_revertir",
        f"Revertir la carga {carpeta}",
        Riesgo.COMPARTIDO,
        "MERAKI",
        resumen,
        "Volver a aplicar la etapa (el plan queda en la misma carpeta).",
        lambda t: _revertir_meraki(t, sesion, carpeta),
    )


def plan_revertir_cambio(sesion: Sesion, cid: str) -> Plan:
    """Revierte un cambio del historial (Meraki o lab de QA), con verificación posterior."""
    cambio = historial.buscar(cid)
    if cambio is None:
        raise GuardaError("Ese cambio no está en el historial.")
    if cambio["estado"] != "aplicado":
        raise GuardaError(f"El cambio ya está {cambio['estado']}.")
    if not cambio.get("revertible"):
        raise GuardaError(
            "Revierte primero los cambios más nuevos sobre lo mismo: cada reversión vuelve a la "
            "foto previa a su carga y borraría lo que se hizo después."
        )
    if cambio["tipo"] == "meraki":
        return _plan_revertir_meraki(sesion, cambio["ref"])
    entorno = sesion.entorno
    # El entorno va en su propio campo (antes del 01/11 iba en `detalle`, que se pisa al revertir).
    origen = cambio.get("entorno") or (
        cambio["detalle"] if cambio.get("detalle") in ("QA", "PRD") else "QA"
    )
    if origen != entorno:
        raise GuardaError(
            f"Ese cambio se hizo en {origen} y la sesión está en {entorno}: el script de reversión "
            f"vive en la EC2 de {origen}. Cambia de entorno para revertirlo."
        )
    script = cambio["ref"]
    if not historial.reversion_lab_valida(script):
        raise GuardaError("La reversión del lab no tiene el formato esperado.")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        sesion.requiere_aws()
        t.paso("revertir", f"Ejecutar {script} en la EC2 de {entorno}")
        estado, salida, errores = preauditoria.ssm_ejecutar(
            sesion.ctx, f"bash {script}", comentario=f"R4 revertir linea base {entorno}"
        )
        for linea in salida.splitlines():
            t.log(linea)
        ok = estado == "Success" and "revertido" in salida
        t.paso(
            "revertir",
            f"Ejecutar {script}",
            "ok" if ok else "falla",
            "revertido" if ok else errores.strip()[-300:] or estado,
        )
        if not ok:
            t.etiqueta = "falla"
            return {"ok": False}
        t.paso("verificar", "Medir de nuevo los controles del lab")
        filas = preauditoria.ejecutar_preauditoria(sesion.ctx, con_ec2=True)
        sesion.medicion_lab = {
            "filas": filas,
            "con_ec2": True,
            "fecha": datetime.now().isoformat(),
            "entorno": entorno,
        }
        totales = preauditoria.totales(filas)
        t.paso("verificar", "Medir de nuevo los controles del lab", "ok", totales)
        historial.marcar(cid, "revertido", totales)
        t.etiqueta = "revertida"
        borrador = historial.borrador_bitacora(
            f"{cambio['titulo']}: revertida en {entorno}",
            f"Se ejecutó {script} en {sesion.ctx.ec2['nombre']}; medición posterior: {totales}.",
            "Reversión pedida desde la consola R4.",
            f"EC2 de {entorno} (fuera de Git)",
        )
        registrar(f"línea base del lab revertida ({script}, web)", sesion.ctx, "ok")
        return {"ok": True, "totales": totales, "borrador": borrador.name}

    return Plan(
        "revertir_cambio",
        f"Revertir: {cambio['titulo']}",
        Riesgo.COMPARTIDO,
        entorno,
        [
            f"bash {script} en la EC2 de {entorno}",
            "Después se miden de nuevo los controles del lab.",
        ],
        "Volver a cargar la línea base desde «Medir».",
        ejecutar_plan,
    )


def estado_historial() -> dict[str, Any]:
    return {"cambios": historial.cambios(), "tareas": historial.tareas_recientes()}


def _items_vista(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "id": i["id"],
            "control": i["control"],
            "equipos": i["equipos_fallan"],
            "grupo": i["remediacion"].grupo,
            "automatica": i["remediacion"].automatica,
            "como": i["remediacion"].como,
            "responsable": i["remediacion"].responsable,
        }
        for i in items
    ]


def tarea_lb_lab_medir(t: Tarea, sesion: Sesion, con_ec2: bool) -> dict[str, Any]:
    sesion.requiere_aws()
    con = _ec2_lista(sesion, con_ec2)
    t.paso("medir", "Medir los controles del lab")
    filas = preauditoria.ejecutar_preauditoria(sesion.ctx, con_ec2=con)
    t.paso("medir", "Medir los controles del lab", "ok", preauditoria.totales(filas))
    items = linea_base.plan(filas)
    scripts = linea_base.scripts_para(items, sesion.config["meraki"]["red_id"]) if items else {}
    sesion.medicion_lab = {
        "filas": filas,
        "con_ec2": con,
        "fecha": datetime.now().isoformat(),
        "entorno": sesion.entorno,
    }
    preauditoria.guardar_completa(filas, sesion.entorno)
    return {
        "totales": preauditoria.totales(filas),
        "items": _items_vista(items),
        "grupos": {g: linea_base.TITULOS[g] for g in scripts},
        "aplicable": bool(scripts) and con,
        "parcial": not con,
    }


def plan_lb_lab(sesion: Sesion, grupos: list[str] | None = None) -> Plan:
    entorno = sesion.entorno
    if not sesion.medicion_lab or not sesion.medicion_lab["con_ec2"]:
        raise GuardaError(f"Primero mide el lab con la EC2 de {entorno} encendida.")
    if sesion.medicion_lab.get("entorno", "QA") != entorno:
        raise GuardaError(
            f"La última medición es de {sesion.medicion_lab.get('entorno', 'QA')}: mide de nuevo "
            f"en {entorno} antes de cargar (el plan depende del lab medido)."
        )
    items = linea_base.plan(sesion.medicion_lab["filas"])
    scripts = linea_base.scripts_para(items, sesion.config["meraki"]["red_id"])
    if grupos:  # solo las brechas que se eligieron en la página
        scripts = {g: s for g, s in scripts.items() if g in grupos}
    if not scripts:
        raise GuardaError("No hay correcciones automáticas pendientes (o no elegiste ninguna).")
    resumen = [f"{linea_base.TITULOS[g]} en {entorno}" for g in scripts]
    resumen.append(
        f"Cada carga deja /root/rollback-lb-<grupo>-<fecha>.sh en la EC2 de {entorno}. La SoT se "
        "lee en la EC2 (SOT_FRR del arranque del lab); si no existe, no se aplica nada."
    )

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        ctx = sesion.ctx
        aplicado: dict[str, dict[str, str]] = {}
        for grupo, script in scripts.items():
            t.paso(grupo, linea_base.TITULOS[grupo])
            estado, salida, errores = preauditoria.ssm_ejecutar(
                ctx, script, comentario=f"R4 carga linea base {entorno} ({grupo})"
            )
            res = linea_base.leer_resultado(salida)
            for linea in salida.splitlines():
                t.log(linea)
            if estado == "Success":
                aplicado[grupo] = res
                t.paso(
                    grupo,
                    linea_base.TITULOS[grupo],
                    "ok",
                    f"reversión: {res.get('REVERSION', '—')}",
                )
                registrar(f"línea base {grupo} (web)", ctx, res.get("REVERSION", ""))
                if historial.reversion_lab_valida(res.get("REVERSION", "")):
                    historial.registrar_cambio(
                        "lab",
                        f"Línea base del lab: {linea_base.TITULOS[grupo]}",
                        res["REVERSION"],
                        entorno,
                        entorno=entorno,
                    )
            else:
                falta = f" (falta {res['FALTA']})" if "FALTA" in res else ""
                t.paso(
                    grupo, linea_base.TITULOS[grupo], "falla", f"{falta} {errores.strip()[-300:]}"
                )
                registrar(f"línea base {grupo} FALLÓ (web)", ctx, errores.strip()[-200:])
        filas = sesion.medicion_lab["filas"]
        if aplicado:
            t.paso("verificar", "Medir de nuevo después de la carga")
            filas = preauditoria.ejecutar_preauditoria(ctx, con_ec2=True)
            sesion.medicion_lab = {
                "filas": filas,
                "con_ec2": True,
                "fecha": datetime.now().isoformat(),
                "entorno": entorno,
            }
            t.paso(
                "verificar", "Medir de nuevo después de la carga", "ok", preauditoria.totales(filas)
            )
        registrar("carga de línea base (web)", ctx, preauditoria.totales(filas))
        t.etiqueta = (
            "aplicada" if len(aplicado) == len(scripts) else "falla" if not aplicado else ""
        )
        resultado: dict[str, Any] = {
            "aplicado": list(aplicado),
            "totales": preauditoria.totales(filas),
        }
        if aplicado:
            titulos = ", ".join(linea_base.TITULOS[g] for g in aplicado)
            resultado["borrador"] = historial.borrador_bitacora(
                f"Línea base en {entorno}: {titulos}",
                f"Carga en {ctx.ec2['nombre']}: {titulos}. Medición posterior: "
                f"{preauditoria.totales(filas)}. Reversión: "
                + ", ".join(r.get("REVERSION", "—") for r in aplicado.values())
                + ".",
                f"Cerrar brechas de la línea base de seguridad en {entorno}.",
                f"EC2 de {entorno}",
            ).name
            resultado["siguiente"] = (
                "Que el arreglo sea permanente: llevarlo al script de arranque o a la SoT de "
                f"{entorno} (si no, se pierde en el próximo redespliegue)."
            )
        return resultado

    return Plan(
        "lb_lab",
        f"Cargar la línea base en el lab de {entorno}",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        resumen,
        "«Revertir» en el historial de cambios (scripts /root/rollback-lb-*.sh en la EC2 de "
        f"{entorno}).",
        ejecutar_plan,
    )


# ================================================================= 6 · auditoría formal


def _filas_auditoria(carpeta: Path) -> list[dict[str, str]]:
    with (carpeta / "correcciones.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _correr_auditoria(t: Tarea, sesion: Sesion, con_ec2: bool) -> dict[str, Any]:
    ctx = sesion.ctx
    con = _ec2_lista(sesion, con_ec2)
    if con:
        t.paso("lab", "Esperar a que el lab esté listo")
        listo = preauditoria.esperar_lab(ctx)
        t.paso("lab", "Esperar a que el lab esté listo", "ok" if listo else "aviso")
    t.paso("correr", "Correr la auditoría (solo lectura)")
    carpeta = auditoria_formal.correr(ctx, con)
    if carpeta is None:
        t.paso("correr", "Correr la auditoría (solo lectura)", "falla")
        raise GuardaError("La auditoría no terminó bien: revisa el registro.")
    t.paso("correr", "Correr la auditoría (solo lectura)", "ok", carpeta.name)
    t.paso("org", "Verificar la organización Meraki auditada")
    problema = auditoria_formal.verificar_org(carpeta, sesion.config["meraki"]["org_id"])
    t.paso(
        "org",
        "Verificar la organización Meraki auditada",
        "falla" if problema else "ok",
        problema or "org correcta",
    )
    t.paso("comparar", "Comparar con la corrida anterior")
    ahora = auditoria_formal.leer_fallas(carpeta)
    anterior = auditoria_formal.corrida_anterior(carpeta, ctx.entorno)
    comunes = auditoria_formal.componentes_auditados(carpeta) & (
        auditoria_formal.componentes_auditados(anterior) if anterior else set()
    )
    comp = auditoria_formal.comparar(
        auditoria_formal.solo(auditoria_formal.leer_fallas(anterior), comunes) if anterior else {},
        auditoria_formal.solo(ahora, comunes),
        auditoria_formal.solo(auditoria_formal.leer_mitigados(carpeta), comunes),
    )
    auditoria_formal.resumen_md(carpeta, anterior, comp, ahora)
    t.paso(
        "comparar",
        "Comparar con la corrida anterior",
        "ok",
        f"corregidas {len(comp['corregido'])} · compensadas {len(comp['compensado'])} · "
        f"aceptadas {len(comp['aceptado'])} · siguen {len(comp['sigue'])} · "
        f"nuevas {len(comp['nuevo'])} (anterior: {anterior.name if anterior else 'ninguna'})",
    )
    registrar(f"auditoría formal web ({auditoria_formal.resumen_corto(ahora)})", ctx, str(carpeta))
    return {
        "carpeta": carpeta.name,
        "filas": _filas_auditoria(carpeta),
        "comparacion": {
            k: [
                {
                    "id": r["id"],
                    "equipo": r["equipo"],
                    "titulo": r["titulo"],
                    "severidad": r["severidad"],
                }
                for r in v
            ]
            for k, v in comp.items()
        },
        "anterior": anterior.name if anterior else "",
        "componentes_comparados": sorted(comunes),
        "borradores": [b.name for b in auditoria_formal.borradores(carpeta)],
        "org_problema": problema or "",
        "parcial": not con,
    }


def tarea_auditoria(t: Tarea, sesion: Sesion, con_ec2: bool) -> dict[str, Any]:
    if sesion.ctx.es_prd:
        raise GuardaError("En PRD la auditoría se confirma escribiendo PRD (usa el plan).")
    sesion.requiere_aws()
    return _correr_auditoria(t, sesion, con_ec2)


def plan_auditoria_prd(sesion: Sesion, con_ec2: bool) -> Plan:
    if not sesion.ctx.es_prd:
        raise GuardaError("Este plan es solo para PRD.")
    sesion.requiere_aws()
    return Plan(
        "auditoria_prd",
        "Auditar PRD (solo lectura)",
        Riesgo.LECTURA,
        "PRD",
        [
            "Auditoría de solo lectura del Laboratorio Productivo (PRD), con --permitir-prd.",
            "No cambia nada, pero PRD lo usa todo el equipo: se confirma escribiendo PRD.",
        ],
        "No aplica (solo lectura).",
        lambda t: _correr_auditoria(t, sesion, con_ec2),
        palabra_fija="PRD",
    )


def ultima_auditoria(sesion: Sesion) -> dict[str, Any] | None:
    """La corrida más reciente del entorno, para verla sin volver a correrla."""
    patron = re.compile(rf"^\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}_{sesion.entorno}$")
    base = auditoria_formal.RESULTADOS
    corridas = (
        sorted(
            c
            for c in base.iterdir()
            if c.is_dir() and patron.match(c.name) and (c / "correcciones.csv").exists()
        )
        if base.exists()
        else []
    )
    if not corridas:
        return None
    c = corridas[-1]
    return {
        "carpeta": c.name,
        "filas": _filas_auditoria(c),
        "borradores": [b.name for b in auditoria_formal.borradores(c)],
    }


NAVEGADORES = (
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)


def pdf_auditoria(carpeta: str, navegadores: tuple[Path, ...] = NAVEGADORES) -> Path:
    """informe.pdf de una corrida (para WhatsApp): el informe en modo impresión, con el detalle
    de cada hallazgo abierto. Usa Chrome o Edge sin ventana y con un perfil temporal (no toca
    la sesión abierta del navegador). Se regenera solo si el informe HTML es más nuevo."""
    base = auditoria_formal.RESULTADOS.resolve()
    dir_ = (base / carpeta).resolve()
    if dir_.parent != base or not (dir_ / "informe.html").is_file():
        raise GuardaError("Esa corrida de auditoría no existe.")
    html, pdf = dir_ / "informe.html", dir_ / "informe.pdf"
    if pdf.exists() and pdf.stat().st_mtime >= html.stat().st_mtime:
        return pdf
    nav = next((n for n in navegadores if n.exists()), None) or (
        Path(p) if (p := shutil.which("chrome") or shutil.which("msedge")) else None
    )
    if nav is None:
        raise GuardaError("No encontré Chrome ni Edge para generar el PDF.")
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run(
            [
                str(nav),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--user-data-dir={perfil}",
                "--virtual-time-budget=5000",
                f"--print-to-pdf={pdf}",
                html.as_uri() + "#imprimir",
            ],
            capture_output=True,
            timeout=120,
            check=False,
        )
    if not pdf.exists() or pdf.stat().st_size == 0 or pdf.stat().st_mtime < html.stat().st_mtime:
        raise RuntimeError("El navegador no generó el PDF.")
    return pdf


# ================================================================= 7 · Git


def tarea_revisiones(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    """Las mismas revisiones que la CI, más las pruebas de la consola y de la auditoría."""
    py = str(PYTHON)
    revisiones = [
        (
            "black",
            "black (formato)",
            [py, "-m", "black", "--check", "--line-length", "100", "src", "tests"],
            CODIGO,
        ),
        (
            "flake8",
            "flake8 (estilo y errores)",
            [py, "-m", "flake8", "--max-line-length", "100", "src", "tests"],
            CODIGO,
        ),
        ("pytest", "pytest del motor (CI, cobertura ≥ 80 %)", [py, "-m", "pytest", "-q"], CODIGO),
        (
            "consola",
            "pytest de la consola R4",
            [py, "-m", "pytest", "-q", "-o", "addopts="],
            CONSOLA,
        ),
        (
            "auditoria",
            "pytest de la auditoría",
            [py, "-m", "pytest", "-q", "-o", "addopts=", "tests"],
            AUDITORIA_DIR,
        ),
    ]
    resultado = {}
    for clave, titulo, cmd, cwd in revisiones:
        t.paso(clave, titulo)
        r = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
            check=False,
        )
        salida = (r.stdout or "") + (r.stderr or "")
        ultima = next((x for x in reversed(salida.strip().splitlines()) if x.strip()), "")
        if clave == "black" and r.returncode != 0:
            ultima = "; ".join(
                x.replace("would reformat ", "")
                for x in salida.splitlines()
                if x.startswith("would reformat")
            )
        if r.returncode != 0:
            # Qué falló, en el registro detallado: sin esto la página solo muestra el total.
            for linea in salida.splitlines():
                if linea.startswith(("FAILED", "ERROR", "E  ")) or ".py:" in linea[:120]:
                    t.log(f"[{clave}] {linea[:300]}")
        t.paso(clave, titulo, "ok" if r.returncode == 0 else "falla", ultima[-400:])
        resultado[clave] = {"ok": r.returncode == 0, "resumen": ultima[-400:]}
    return resultado


def validar_mensaje_commit(mensaje: str) -> None:
    primera = mensaje.strip().splitlines()[0] if mensaje.strip() else ""
    if not _CONVENCIONAL.match(primera):
        raise GuardaError(
            "El mensaje debe seguir Conventional Commits: feat:, fix:, test:, docs:, chore: o ci: "
            "(por ejemplo «docs: mensaje al equipo»)."
        )
    if len(primera) > 100:
        raise GuardaError("La primera línea del mensaje supera los 100 caracteres.")
    if _ATRIBUCION_IA.search(mensaje):
        raise GuardaError(
            "El mensaje tiene atribución de IA: está prohibida por la regla del equipo."
        )


def plan_commit(sesion: Sesion, archivos: list[str], mensaje: str) -> Plan:
    _exigir_rama_personal(sesion)
    validar_mensaje_commit(mensaje)
    disponibles = {c["ruta"] for c in estado_git(sesion)["cambios"]}
    elegidos = [a for a in archivos if a in disponibles]
    if not elegidos or len(elegidos) != len(archivos):
        raise GuardaError("Elige archivos de la lista de cambios (y solo de ella).")
    sensibles = [a for a in elegidos if re.search(r"(^|/)(\.env|Local_NoGit/)|\.pem$|\.key$", a)]
    if sensibles:
        raise GuardaError(f"Archivos sensibles no se suben: {', '.join(sensibles)}")
    _, antes = _git("rev-parse", "--short", "HEAD")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("add", f"git add ({len(elegidos)} archivos)")
        code, out = _git_escribe("add", "--", *elegidos)
        t.paso(
            "add",
            f"git add ({len(elegidos)} archivos)",
            "ok" if code == 0 else "falla",
            out.strip(),
        )
        if code != 0:
            raise GuardaError(out.strip())
        t.paso("commit", "git commit")
        code, out = _git_escribe("commit", "-m", mensaje.strip())
        t.paso(
            "commit",
            "git commit",
            "ok" if code == 0 else "falla",
            out.strip().splitlines()[0] if out.strip() else "",
        )
        if code != 0:
            raise GuardaError(out.strip()[-400:])
        registrar(f"commit (web): {mensaje.strip().splitlines()[0]}", sesion.ctx, "ok")
        return {"ok": True}

    return Plan(
        "commit",
        "Commit en tu rama",
        Riesgo.LOCAL,
        sesion.entorno,
        [f"Archivos: {', '.join(elegidos)}", f"Mensaje: {mensaje.strip().splitlines()[0]}"],
        f"git reset --soft {antes.strip()} (deshace el commit y deja los cambios)",
        ejecutar_plan,
    )


def _exigir_mensajes_revisados(sesion: Sesion, revisados: bool) -> None:
    g = inicio.git_estado(sesion.config, traer=True)
    if (
        g["mensajes_en_commits_nuevos"] or inicio.mensajes_nuevos(RAIZ / sesion.config["buzon"])
    ) and not revisados:
        raise GuardaError(
            "Mensajes primero: hay mensajes del equipo sin revisar (en main o en tu buzón). "
            "Revísalos y marca «Ya los revisé»."
        )


def plan_push(sesion: Sesion, revisados: bool) -> Plan:
    rama = _exigir_rama_personal(sesion)
    _exigir_mensajes_revisados(sesion, revisados)
    _, n = _git("rev-list", "--count", f"origin/{rama}..{rama}")
    if n.strip() in ("", "0"):
        raise GuardaError("No hay commits sin subir.")
    _, lista = _git("log", "--format=%h %s", f"origin/{rama}..{rama}")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("push", f"git push origin {rama}")
        code, out = _git_escribe("push", "origin", rama)
        t.paso(
            "push", f"git push origin {rama}", "ok" if code == 0 else "falla", out.strip()[-300:]
        )
        registrar(f"push {rama} (web)", sesion.ctx, "ok" if code == 0 else out.strip()[-200:])
        return {"ok": code == 0}

    return Plan(
        "push",
        f"Subir {rama} a GitHub",
        Riesgo.COMPARTIDO,
        "GITHUB",
        [f"{n.strip()} commits:"] + lista.strip().splitlines(),
        "Un push no se deshace: si algo está mal, se corrige con un commit nuevo.",
        ejecutar_plan,
    )


def plan_pr(sesion: Sesion, titulo: str, cuerpo: str, revisados: bool) -> Plan:
    rama = _exigir_rama_personal(sesion)
    _exigir_mensajes_revisados(sesion, revisados)
    validar_mensaje_commit(titulo)
    if _ATRIBUCION_IA.search(cuerpo):
        raise GuardaError(
            "La descripción tiene atribución de IA: está prohibida por la regla del equipo."
        )
    _, adelante = _git("rev-list", "--count", f"origin/main..origin/{rama}")
    if adelante.strip() in ("", "0"):
        raise GuardaError(
            "Tu rama en GitHub no tiene commits nuevos respecto de main: haz push primero."
        )

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("pr", "gh pr create")
        code, out = ejecutar(
            [
                "gh",
                "pr",
                "create",
                "--base",
                "main",
                "--head",
                rama,
                "--title",
                titulo.strip(),
                "--body",
                cuerpo.strip(),
            ],
            timeout=90,
        )
        url = out.strip().splitlines()[-1] if out.strip() else ""
        t.paso("pr", "gh pr create", "ok" if code == 0 else "falla", url)
        registrar(f"PR creada (web): {titulo.strip()}", sesion.ctx, url)
        return {"ok": code == 0, "url": url}

    return Plan(
        "pr",
        "Abrir la PR hacia main",
        Riesgo.COMPARTIDO,
        "GITHUB",
        [
            f"Título: {titulo.strip()}",
            f"{adelante.strip()} commits de {rama} → main",
            "Descripción:",
            *cuerpo.strip().splitlines()[:20],
        ],
        "gh pr close <número> (la PR se cierra sin fusionar).",
        ejecutar_plan,
    )


def plan_merge(sesion: Sesion, numero: int, revisados: bool) -> Plan:
    rama = _exigir_rama_personal(sesion)
    _exigir_mensajes_revisados(sesion, revisados)
    code, info = ejecutar(
        [
            "gh",
            "pr",
            "view",
            str(int(numero)),
            "--json",
            "number,title,headRefName,state,mergeable,statusCheckRollup",
        ],
        timeout=40,
    )
    if code != 0:
        raise GuardaError(f"No se encontró la PR #{numero}.")
    pr = json.loads(info)
    if pr["headRefName"] != rama or pr["state"] != "OPEN":
        raise GuardaError(f"La PR #{numero} no es una PR abierta de {rama}.")
    checks = [
        f"{c.get('name')}: {c.get('conclusion') or c.get('status')}"
        for c in pr.get("statusCheckRollup") or []
    ]

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("merge", f"gh pr merge {numero} --merge")
        code, out = ejecutar(["gh", "pr", "merge", str(int(numero)), "--merge"], timeout=120)
        t.paso(
            "merge",
            f"gh pr merge {numero} --merge",
            "ok" if code == 0 else "falla",
            out.strip()[-300:],
        )
        if code != 0:
            raise GuardaError(out.strip()[-300:])
        t.paso("main", "Poner al día main local")
        code, out = _git_escribe("fetch", "origin", "main:main")
        t.paso("main", "Poner al día main local", "ok" if code == 0 else "falla")
        t.paso("rama", f"Avance directo de {rama} y push")
        c1, o1 = _git_escribe("merge", "--ff-only", "main")
        c2, o2 = _git_escribe("push", "origin", rama) if c1 == 0 else (1, "")
        t.paso(
            "rama",
            f"Avance directo de {rama} y push",
            "ok" if c1 == 0 and c2 == 0 else "aviso",
            (o1 + o2).strip()[-300:],
        )
        registrar(f"PR #{numero} fusionada (web)", sesion.ctx, "ok")
        return {"ok": True}

    return Plan(
        "merge",
        f"Fusionar la PR #{numero}",
        Riesgo.COMPARTIDO,
        "GITHUB",
        [
            f"#{numero} {pr['title']}",
            f"Fusionable: {pr.get('mergeable')}",
            "CI: " + (", ".join(checks) or "sin revisiones"),
        ],
        "git revert -m 1 <commit de fusión> en una PR nueva.",
        ejecutar_plan,
    )


# ================================================================= 8 · cierre


def tarea_cierre_estado(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    t.paso("git", "Git pendiente")
    g = cierre.git_pendiente(sesion.config)
    t.paso(
        "git",
        "Git pendiente",
        "aviso" if g["cambios"] or g["sin_subir"] not in ("0", "?") else "ok",
        f"{len(g['cambios'])} sin commit · {g['sin_subir']} sin subir · "
        f"{g['adelante_de_main']} adelante de main",
    )
    ec2: list[dict[str, Any]] = []
    t.paso("ec2", "EC2")
    if sesion.verificar_aws()["ok"]:
        ec2 = estado_ec2(sesion)
        encendidas = [e for e in ec2 if e["estado"] == "running"]
        t.paso(
            "ec2",
            "EC2",
            "aviso" if encendidas else "ok",
            " · ".join(
                f"{e['nombre']} {e['estado']}" + (f" ({e['quien']})" if e["quien"] else "")
                for e in ec2
            ),
        )
    else:
        t.paso("ec2", "EC2", "aviso", "sin sesión AWS")
    acciones = cierre.acciones_de_hoy()
    t.paso("acciones", "Acciones registradas hoy", "ok", f"{len(acciones)} acciones")
    return {"git": g, "ec2": ec2, "acciones": acciones}


def tarea_cierre_nota(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    t.paso("nota", "Completar la nota de sesión")
    g = cierre.git_pendiente(sesion.config)
    final = {}
    if sesion.verificar_aws()["ok"]:
        final = {e["entorno"]: e["estado"] for e in inicio.ec2_estado(sesion.config)}
    acciones = cierre.acciones_de_hoy()
    lineas = [
        f"{datetime.now():%H:%M} cierre (consola web R4): Git {len(g['cambios'])} sin commit, "
        f"{g['sin_subir']} sin subir, {g['adelante_de_main']} adelante de main; "
        f"{len(acciones)} acciones registradas hoy en la consola."
    ]
    ruta, _ = inicio.anotar(
        lineas, ec2_final=cierre.linea_ec2(final, sesion.config) if final else None
    )
    t.paso("nota", "Completar la nota de sesión", "ok", ruta.name)
    registrar("cierre de sesión (web)", sesion.ctx, str(ruta))
    return {
        "nota": ruta.name,
        "siguiente": [
            "En Claude Code: /cierre (tablero y glosario: solo Claude Code los escribe).",
            "En claude.ai: «actualiza tu memoria».",
        ],
    }


# ================================================================= 9 · drift


def catalogo_drift() -> list[dict[str, Any]]:
    return [
        {
            **{
                k: e.get(k, "")
                for k in ("id", "equipo", "tipo", "titulo", "esperado", "referencia")
            },
            "noc": drift.puede_noc(e),
            # Escenarios lentos (AP: ~10 min) no entran en «Todo»; se eligen a mano.
            "lento": int(e.get("limite") or 0) > drift.LENTO_S,
            "minutos": round(int(e["limite"]) / 60) if e.get("limite") else None,
        }
        for e in drift.cargar()
    ]


def _acceso(sesion: Sesion, modo: str) -> drift.Acceso | None:
    """«radius»: usuario personal de la configuración; «plataforma»: docker exec (sin usuario)."""
    if modo == "plataforma":
        return None
    if modo != "radius":
        raise GuardaError(f"Acceso desconocido: {modo}")
    try:
        acceso = drift.acceso_desde_config(sesion.config)
    except ValueError as exc:
        raise GuardaError(f"Configuración RADIUS no válida: {exc}") from exc
    if acceso is None:
        raise GuardaError(
            "Falta tu usuario RADIUS en Local_NoGit/R4/consola/config.json "
            '("radius": {"usuario": …, "parametro": "/netenforcer/radius/<usuario>"}). '
            "Mientras no exista, elige «Acceso de plataforma» (queda sin usuario en el NOC)."
        )
    return acceso


def _texto_acceso(acceso: drift.Acceso | None) -> str:
    if acceso:
        return (
            f"Acceso a los equipos del lab: login RADIUS como «{acceso.usuario}» (ne-acceso). "
            "El NOC atribuye cada drift a esa cuenta; la clave la lee la EC2 de "
            f"{acceso.parametro} y no pasa por el comando."
        )
    return (
        "Acceso de PLATAFORMA (docker exec directo): el drift queda SIN usuario en el NOC. "
        "Úsalo solo si el login RADIUS no está disponible; no sirve como evidencia de atribución."
    )


def tarea_drift_acceso(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    """Prueba el login RADIUS de la consola (ne-acceso --check en r1); no cambia configuración."""
    _exigir_ec2_encendida(sesion)
    acceso = _acceso(sesion, "radius")
    assert acceso is not None
    t.paso("acceso", f"Login RADIUS como {acceso.usuario} (ne-acceso --check en r1)", "corriendo")
    _, salida, errores = preauditoria.ssm_ejecutar(
        sesion.ctx, drift.script_probar_acceso(acceso), 30, f"R4 probar acceso {sesion.entorno}"
    )
    datos = drift.leer_salida(salida)[0]
    ok = datos.get("AUTH") == "ok"
    motivo = datos.get("NO_INYECTADO") or (errores or salida).strip()[-200:] or "sin respuesta"
    t.paso(
        "acceso",
        f"Login RADIUS como {acceso.usuario} (ne-acceso --check en r1)",
        "ok" if ok else "falla",
        "aceptado: la consola puede inyectar con tu usuario" if ok else motivo,
    )
    return {"ok": ok, "usuario": acceso.usuario, "motivo": "" if ok else motivo}


def _correr_escenarios(
    t: Tarea,
    sesion: Sesion,
    elegidos: list[dict[str, Any]],
    forzar: bool,
    pausar: bool,
    noc: bool,
    parar: bool,
    cliente: Any,
    nombres: dict[str, str] | None = None,
    esperar: bool = True,
    acceso: drift.Acceso | None = None,
    instrucciones: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Corre los escenarios en orden; con `parar`, se detiene al primero que no termine bien.

    ``instrucciones`` reemplaza, por escenario, el texto «Aplica Rollback…» que se muestra
    mientras se espera al NOC (p. ej. «Actualizar SoT» en el video).

    «Detener» en la página corta la inyección o la espera (el comando SSM se cancela en la EC2),
    pero nunca la reversión del escenario en curso. Con `noc` y sin `esperar`, cada drift
    detectado queda abierto en Pendientes y se pasa al siguiente (no cuenta como error).
    """
    acumular = noc and not esperar
    ctx, entorno = sesion.ctx, sesion.entorno
    nombres = nombres or {}

    def texto(e: dict[str, Any]) -> str:
        return nombres.get(e["id"], drift.texto_escenario(e))

    for e in elegidos:
        t.paso(e["id"], texto(e), "pendiente")

    def ssm(script: str, intentos: int, cancelable: bool = True) -> tuple[str, str, str]:
        return preauditoria.ssm_ejecutar(
            ctx,
            script,
            intentos,
            f"R4 prueba de drift {entorno}",
            t.cancelada if cancelable else None,
        )

    resultados = []
    inicio_prueba = time.time()
    for i, e in enumerate(elegidos):
        t.paso(e["id"], texto(e), "corriendo", "inyectando…")
        inicio = time.time()

        def pausa(r: drift.Resultado, e: dict[str, Any] = e) -> None:
            if noc and r.obtenido == "drift":
                t.paso(
                    e["id"],
                    "",
                    "corriendo",
                    f"NOC: drift en {r.deteccion_s} s. "
                    + (
                        f"Queda abierto en {e['equipo']} para el Rollback del NOC; sigue con el "
                        "siguiente."
                        if acumular
                        else (instrucciones or {}).get(
                            e["id"],
                            f"Aplica Rollback a {e['equipo']} en el NOC; la consola espera a "
                            "ver «sync».",
                        )
                    ),
                )
                return
            t.paso(e["id"], "", "corriendo", f"NOC: {r.obtenido or '—'} en {r.deteccion_s} s")
            if pausar:
                t.pausa(
                    f"{e['id']}: el NOC muestra «{r.obtenido or '—'}». Míralo y pulsa "
                    "Continuar para revertir."
                )

        if e["tipo"] == "meraki":
            assert cliente is not None
            r = drift.correr_meraki(
                e,
                cliente,
                sesion.config["meraki"]["red_id"],
                ssm,
                pausa,
                forzar,
                noc=noc,
                entorno=entorno,
                esperar=esperar,
                evento=True,
            )
        else:
            r = drift.correr_lab(
                e,
                ssm,
                pausa,
                forzar,
                noc=noc,
                entorno=entorno,
                esperar=esperar,
                acceso=acceso,
                evento=True,
            )
        ok = r.veredicto.startswith("OK") and r.restaurado
        # Al acumular, un drift detectado que queda abierto a propósito no es un error.
        sigue = ok or (acumular and bool(r.pendiente))
        t.paso(
            e["id"],
            "",
            "ok" if ok else "aviso" if r.pendiente else "falla",
            f"{r.veredicto} · detección {r.deteccion_s} s · restaurado "
            f"{'sí' if r.restaurado else 'NO'} ({r.restauracion_s} s"
            + (f", por {r.resuelto_por}" if r.resuelto_por else "")
            + f") · escena {int(time.time() - inicio)} s"
            + (f" · acceso: {r.acceso}" if r.acceso else "")
            + (f" · {r.syslog_lineas} línea(s) en syslog" if r.syslog_lineas is not None else "")
            + (" · queda en Pendientes" if r.pendiente else "")
            + (f" · {r.error}" if r.error else ""),
            cancelable=False,  # el resultado se anota aunque se haya pulsado «Detener»
        )
        resultados.append(r)
        registrar(f"drift {e['id']}: {r.veredicto} (web)", ctx, r.carpeta)
        if t.cancelada() or (parar and not sigue):
            motivo = "detenida desde la página" if t.cancelada() else "se detuvo al primer error"
            siguiente = i + 1
            for resto in elegidos[siguiente:]:
                t.paso(
                    resto["id"], texto(resto), "aviso", f"no se corrió ({motivo})", cancelable=False
                )
            break
    modo = ("pipeline forzado" if forzar else "cron (5 min)") + (
        " · acumulados para el NOC (sin esperar)"
        if acumular
        else " · resuelto desde el NOC" if noc else ""
    )
    # Aunque se haya pulsado «Detener»: el informe se guarda igual (cancelable=False).
    t.paso(
        "eventos",
        "Eventos que dejó la prueba en el historial del NOC",
        "corriendo",
        cancelable=False,
    )
    eventos = _eventos_noc(sesion, inicio_prueba)
    sin_usuario = [
        x["id"] for x in eventos or [] if x["categoria"] in ("drift", "accion") and not x["usuario"]
    ]
    t.paso(
        "eventos",
        "Eventos que dejó la prueba en el historial del NOC",
        "aviso" if eventos is None or sin_usuario else "ok",
        (
            "no se pudieron leer"
            if eventos is None
            else f"{len(eventos)} eventos"
            + (
                f" · sin usuario: {', '.join(sin_usuario)}"
                if sin_usuario
                else " · todos con usuario"
            )
        ),
        cancelable=False,
    )
    carpeta = drift.guardar(resultados, modo, entorno=entorno, eventos=eventos)
    corridos = len(resultados)
    return {
        "eventos_noc": eventos or [],
        "metricas": drift.metricas(resultados),
        "escenarios": [{**asdict(r), "veredicto": r.veredicto} for r in resultados],
        "carpeta": carpeta.name,
        "sin_restaurar": [
            r.id for r in resultados if r.inyectado and not r.restaurado and not r.pendiente
        ],
        "pendientes": [r.id for r in resultados if r.pendiente],
        "no_inyectados": [r.id for r in resultados if not r.inyectado],
        "no_corridos": [e["id"] for e in elegidos[corridos:]],
    }


def filtrar_para_noc(
    elegidos: list[dict[str, Any]], noc: bool, acumular: bool
) -> tuple[list[dict[str, Any]], list[str]]:
    """Deja fuera, con su motivo, lo que no sirve al dejar el drift para el NOC.

    Antes el plan se rechazaba entero (con «Todo»); ahora se quitan solos: los negativos y el AP
    (el Rollback no aplica: no hay drift de configuración) y, al acumular, los que repiten equipo.
    """
    excluidos: list[str] = []
    if noc:
        fuera = [e["id"] for e in elegidos if not drift.puede_noc(e)]
        if fuera:
            excluidos.append(
                "Quedan fuera (el Rollback del NOC no aplica: controles negativos sin drift o el "
                "AP, que se vigila por estado): " + ", ".join(fuera) + "."
            )
            elegidos = [e for e in elegidos if drift.puede_noc(e)]
    if acumular:
        vistos: set[str] = set()
        uno: list[dict[str, Any]] = []
        repetidos: list[str] = []
        for e in elegidos:
            objetivo = drift.objetivo_lote(e)
            if objetivo in vistos:
                repetidos.append(e["id"])
            else:
                vistos.add(objetivo)
                uno.append(e)
        if repetidos:
            excluidos.append(
                "Quedan fuera (mismo equipo que otro ya elegido; al acumular va uno por equipo): "
                + ", ".join(repetidos)
                + "."
            )
        elegidos = uno
    return elegidos, excluidos


def plan_drift(
    sesion: Sesion,
    ids: list[str],
    forzar: bool,
    pausar: bool,
    noc: bool = False,
    parar: bool = True,
    esperar: bool = True,
    acceso_modo: str = "radius",
) -> Plan:
    entorno = sesion.entorno
    acumular = noc and not esperar
    sesion.requiere_aws()
    if preauditoria.estado_ec2(sesion.ctx) != "running":
        raise GuardaError(
            f"Se necesita la EC2 de {entorno} encendida (el NOC y el pipeline viven ahí)."
        )
    catalogo = drift.cargar()
    elegidos = [e for e in catalogo if e["id"] in set(ids)]
    if not elegidos:
        raise GuardaError("Elige al menos un escenario del catálogo.")
    elegidos, excluidos = filtrar_para_noc(elegidos, noc, acumular)
    if not elegidos:
        raise GuardaError(
            "Ninguno de los escenarios elegidos sirve para este modo. " + " ".join(excluidos)
        )
    hay_meraki = any(e["tipo"] == "meraki" for e in elegidos)
    hay_lab = any(e["tipo"] != "meraki" for e in elegidos)
    acceso = _acceso(sesion, acceso_modo) if hay_lab else None
    cliente = _cliente_meraki() if hay_meraki else None
    resumen = [
        f"{e['id']} · {e['equipo']} · {e['titulo']} (esperado: {e['esperado']})" for e in elegidos
    ]
    resumen += excluidos
    resumen.append(
        f"Modo: {'pipeline forzado (segundos)' if forzar else 'cron (métrica real, hasta 5 min)'}"
        + (" · pausa para mirar el NOC antes de revertir" if pausar and not noc else "")
        + f" · máximo {drift.limite(forzar) // 60} min por espera"
        + (" · se detiene al primer error" if parar else " · sigue aunque uno falle")
    )
    if hay_lab:
        resumen.append(_texto_acceso(acceso))
    if hay_meraki:
        resumen.append(
            "Meraki: el cambio va por la API con tu API key personal; el change log de Meraki lo "
            "registra a tu nombre."
        )
    if not forzar:
        # Con cron, cada espera (detección y vuelta a sync) puede tomar hasta un ciclo de 5 min.
        esperas = sum(1 if (noc and not esperar) else 2 for _ in elegidos)
        resumen.append(
            f"Duración estimada con cron: hasta ~{esperas * 5} min ({len(elegidos)} escenarios, "
            "cada espera hasta 5 min)."
            + (" Es largo: considera «Pipeline forzado» o menos escenarios." if esperas > 6 else "")
        )
    lentos = [
        f"{e['id']} (~{int(e['limite']) // 60} min)"
        for e in elegidos
        if int(e.get("limite") or 0) > drift.LENTO_S
    ]
    if lentos:
        resumen.append("Escenarios lentos: " + ", ".join(lentos) + ".")
    resumen.append(
        "Solo inyecta si el equipo está en sync en el NOC. «Detener» corta la inyección o la "
        "espera (cancela el comando en la EC2), nunca la reversión."
    )
    if acumular:
        resumen.append(
            "Dejar para el NOC sin esperar: cada drift detectado queda abierto en el NOC y en "
            "Pendientes con su reversión, y la consola pasa al siguiente. Resuélvelos con Rollback "
            "y luego «Verificar todos en el NOC» (los no resueltos se revierten desde Pendientes)."
        )
    elif noc:
        resumen.append(
            "Dejar para el NOC: tras la detección, aplica Rollback desde el NOC. La consola espera "
            f"hasta {drift.LIMITE_NOC_S // 60} min a ver «sync»; si no llega, queda en Pendientes "
            "con su reversión (no revierte sola)."
        )
    if hay_meraki:
        resumen.append("Incluye Meraki: el sitio real (no tiene QA).")
    if entorno == "PRD":
        resumen.append("PRD: el Laboratorio Productivo (fase D del paso QA→PRD y el video).")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        return _correr_escenarios(
            t, sesion, elegidos, forzar, pausar, noc, parar, cliente, esperar=esperar, acceso=acceso
        )

    return Plan(
        "drift",
        f"Inyectar {len(elegidos)} escenarios de drift en {entorno}"
        + (" (acumulados para el NOC)" if acumular else ""),
        Riesgo.COMPARTIDO,
        entorno,
        resumen,
        (
            "Desde el NOC (botón Rollback). Si no se aplica, queda en Pendientes con su "
            "reversión: /root/drift/<id>-<fecha>/revertir.sh o el PUT Meraki guardado en disco."
            if noc
            else "Automática al final de cada escenario; en la EC2 queda "
            "/root/drift/<id>-<fecha>/revertir.sh."
        ),
        ejecutar_plan,
        datos={"escenarios": len(elegidos)},
    )


def pendientes_drift(sesion: Sesion) -> list[dict[str, Any]]:
    """Drift dejados abiertos para el NOC que aún no se cierran."""
    return drift.listar_pendientes()


def _revisar_restos(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    """Lo que pudo quedar de una prueba anterior: pendientes, comandos SSM vivos y drift en el NOC.

    Solo lectura. Es el aviso al abrir la pestaña Drift y la primera revisión del modo video.
    """
    abiertos = [p["id"] for p in drift.listar_pendientes() if p["entorno"] == sesion.entorno]
    t.paso(
        "pendientes",
        "Drift abiertos en Pendientes",
        "aviso" if abiertos else "ok",
        ", ".join(abiertos) or "ninguno",
    )
    datos: dict[str, Any] = {"pendientes": abiertos, "ssm": [], "drift": [], "demo": None}
    estado_ec2 = preauditoria.estado_ec2(sesion.ctx)
    if estado_ec2 == "stopped":
        t.paso("ec2", f"EC2 de {sesion.entorno}", "aviso", "apagada: no hay nada corriendo ahí")
        datos["limpio"] = not abiertos
        return datos
    if estado_ec2 != "running":
        # «error» = no se pudo leer (p. ej., sesión AWS vencida): no se da por limpio.
        t.paso("ec2", f"EC2 de {sesion.entorno}", "falla", f"estado «{estado_ec2}»")
        raise RuntimeError(
            f"No se pudo confirmar el estado de la EC2 ({estado_ec2}): revisa la sesión AWS."
        )
    vivos = preauditoria.ssm_en_curso(sesion.ctx)
    datos["ssm"] = vivos
    t.paso(
        "ssm",
        "Comandos de la consola aún corriendo en la EC2",
        "aviso" if vivos else "ok",
        " · ".join(f"{v['comentario']} (desde {str(v['desde'])[11:19]})" for v in vivos)
        or "ninguno",
    )
    leido = _ciclo_ssm(
        t, sesion, "noc", "Drift en el NOC (última corrida)", ciclo.script_ultima_corrida()
    )
    datos["drift"], datos["demo"] = leido.get("drift", []), leido.get("demo")
    t.paso(
        "noc",
        "Drift en el NOC (última corrida)",
        "aviso" if datos["drift"] else "ok",
        (", ".join(datos["drift"]) or "0 drift")
        + f" · {leido.get('equipos', '?')} equipos · {_detalle_ciclo(leido)}",
    )
    # «0 drift» solo vale si la corrida es reciente: el 02/11 el pipeline estuvo caído 1 h 25 min
    # y la revisión mostraba 0 drift con el resultado de la última corrida buena.
    antiguedad = _segundos_desde(leido.get("termino"))
    tope = PIPELINE_VIGENTE_DEMO_S if leido.get("demo") else PIPELINE_VIGENTE_S
    viejo = antiguedad is None or antiguedad > tope
    datos["pipeline_s"] = antiguedad
    t.paso(
        "pipeline",
        "Última corrida del pipeline",
        "falla" if viejo else "ok",
        (
            f"hace {int(antiguedad // 60)} min {int(antiguedad % 60)} s"
            if antiguedad is not None
            else "sin fecha de término"
        )
        + (f": más de {tope // 60} min, ¿el pipeline está caído?" if viejo else ""),
        cancelable=False,
    )
    datos["limpio"] = not (abiertos or vivos or datos["drift"] or viejo)
    return datos


# Una corrida es vigente si terminó hace menos de ~2 ciclos (cron de 5 min, o 1 min en modo demo).
PIPELINE_VIGENTE_S = 12 * 60
PIPELINE_VIGENTE_DEMO_S = 5 * 60


def _segundos_desde(iso: str | None, ahora: datetime | None = None) -> float | None:
    """Segundos desde una fecha ISO con zona horaria (la de last_run.json); None si no se lee."""
    try:
        fin = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return None
    if fin.tzinfo is None:
        return None
    return ((ahora or datetime.now(timezone.utc)) - fin).total_seconds()


def tarea_drift_restos(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    sesion.requiere_aws()
    return _revisar_restos(t, sesion)


# Video (guion v4, 13/11): (1) drift en lote reducido, uno por tipo de equipo, revertido desde la
# consola; (2) un drift de enlace con ping en vivo, resuelto con el Rollback del NOC; (3) un
# cambio autorizado que se acepta con «Actualizar SoT»; (4) el historial con usuario e IP.
LOTE_VIDEO = (
    "DRIFT-R1-BGP-01",  # router de borde (BGP)
    "DRIFT-R3-RUTA-01",  # núcleo (ruta a Null0)
    "DRIFT-FWA-FW-01",  # firewall (crítico)
    "DRIFT-ACC3-L2-02",  # switch L2
    "DRIFT-MS-MRK-02",  # Meraki real, por la API (usuario e IP al instante)
)
ROLLBACK_VIDEO = "DRIFT-ACC2-L2-01"  # apaga el puerto de host2: corta el ping host1 → host2
# Cambio autorizado (documentación del enlace r4 → acc2): no está en el catálogo para que «Todo»
# no lo corra; en el video se acepta con «Actualizar SoT» (ticket + Admin PRD + segundo MFA).
SOT_VIDEO: dict[str, Any] = {
    "id": "SOT-R4-DESC-01",
    "equipo": "r4",
    "tipo": "frr",
    "titulo": "Cambio autorizado: describir el enlace de r4 hacia acc2 (LAN B)",
    "referencia": "Control de cambios: cambio aprobado con ticket entra a la línea base",
    "inyectar": ("vtysh -c 'conf t' -c 'interface eth6' -c 'description Enlace a acc2 (LAN B)'"),
    "esperado": "drift",
    "linea": "description Enlace a acc2 (LAN B)",
}
ESCENAS_VIDEO = (
    ("lote", f"Escena 1 · drift en lote ({len(LOTE_VIDEO)} equipos), revertido desde la consola"),
    (ROLLBACK_VIDEO, "Escena 2 · enlace: se apaga el puerto de host2 (ping host1 → host2 cae)"),
    (SOT_VIDEO["id"], "Escena 3 · cambio autorizado en r4: «Actualizar SoT» en el NOC"),
    ("historial", "Escena 4 · historial del NOC con usuario e IP de origen"),
)
INSTRUCCION_SOT = (
    "Haz «Actualizar SoT» en el NOC para r4 (ticket + Admin PRD + segundo MFA). NO uses Rollback: "
    "la consola espera a ver «sync»."
)
INSTRUCCION_PING = (
    "Mira el ping en vivo: debe decir SIN RESPUESTA. Aplica Rollback a acc2 en el NOC; la consola "
    "espera a ver «sync» y el ping vuelve a responder."
)
#: Cuánto se espera a que el historial tenga usuario e IP en todos los eventos del video.
LIMITE_HISTORIAL_S = 480


def plan_d3(sesion: Sesion, isidora_disponible: bool) -> Plan:
    """D3: ida al MX de respaldo y vuelta al principal por la API, midiendo cada cambio."""
    if not isidora_disponible:
        raise GuardaError(
            "D3 cambia el MX que lleva el tráfico del sitio real: confirma que Isidora está "
            "disponible en el centro de datos por si un MX no vuelve."
        )
    _exigir_ec2_encendida(sesion)
    mk = sesion.config["meraki"]
    org, red = mk["org_id"], mk["red_id"]
    cliente = _cliente_meraki()
    antes = failover.leer_estado(cliente, org, red)
    principal, respaldo = antes.primario, antes.respaldo
    if not antes.principal_listo(principal):
        raise GuardaError(f"El par de MX no está sano antes de empezar: {antes.resumen()}.")
    nombre = antes.nombres

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        r = failover.ResultadoD3(datetime.now().isoformat(timespec="seconds"), antes.resumen())
        restos = _revisar_restos(t, sesion)
        if not restos["limpio"]:
            raise RuntimeError(
                "El ambiente no está limpio (ver los pasos de arriba): no se cambia el MX."
            )

        def leer() -> failover.EstadoHA:
            return failover.leer_estado(cliente, org, red)

        def tunel(clave: str, desde_cambio: float) -> tuple[str, int | None]:
            t.paso(
                clave,
                "Túnel IPsec del lab (meraki-mx)",
                "corriendo",
                "esperando una sesión nueva, instalada y con datos…",
                cancelable=False,
            )
            _, salida, _ = preauditoria.ssm_ejecutar(
                sesion.ctx,
                failover.script_tunel(ya_s=int(time.monotonic() - desde_cambio) + 1),
                failover.LIMITE_TUNEL_S // 3 + 30,
                f"R4 D3 tunel {sesion.entorno}",
            )
            datos, _ = drift.leer_salida(salida)
            seg = int(datos["SEGUNDOS"]) if "SEGUNDOS" in datos else None
            estado = datos.get("TUNEL", "sin respuesta")
            t.paso(
                clave,
                "Túnel IPsec del lab (meraki-mx)",
                "ok" if estado == "up" else "aviso",
                {
                    "up": f"sesión nueva con datos en {seg} s",
                    "sin_datos": f"sesión nueva sin datos tras {seg} s",
                    "down": f"sin sesión nueva tras {seg} s",
                }.get(estado, estado),
                cancelable=False,
            )
            return estado, seg

        def cambio(nombre_cambio: str, hacia: str, cancelable: bool) -> failover.Cambio:
            c = failover.Cambio(nombre_cambio, hacia)
            texto = f"Cambio de roles: {nombre.get(hacia, hacia)} pasa a principal"
            t.paso(nombre_cambio, texto, "corriendo", "POST warmSpare/swap", cancelable=cancelable)
            inicio_cambio = time.monotonic()
            cliente.post(f"/networks/{red}/appliance/warmSpare/swap", {})
            c.listo, c.conmutacion_s, fin = failover.esperar_principal(
                leer, hacia, detener=t.cancelada if cancelable else (lambda: False)
            )
            c.estado_final = fin.resumen()
            t.paso(
                nombre_cambio,
                texto,
                "ok" if c.listo else "falla",
                f"conmutación {c.conmutacion_s} s · {c.estado_final}",
                cancelable=False,
            )
            if c.listo:
                c.tunel, c.tunel_s = tunel(f"{nombre_cambio}-tunel", inicio_cambio)
            r.cambios.append(c)
            return c

        try:
            ida = cambio("ida", respaldo, cancelable=True)
            if ida.listo and not t.cancelada():
                t.pausa(
                    f"El tráfico va por {nombre.get(respaldo, respaldo)}. Míralo en el NOC y pulsa "
                    "Continuar para volver al principal (vuelve solo a los 10 min).",
                    segundos_max=600,
                )
        except Exception as exc:  # noqa: BLE001 — la vuelta corre igual
            r.error = str(exc)
        finally:
            # La vuelta siempre: si la ida alcanzó a cambiar los roles, se deshace.
            try:
                if leer().primario != principal:
                    vuelta = cambio("vuelta", principal, cancelable=False)
                    r.restaurado = vuelta.listo
                else:
                    r.restaurado = leer().principal_listo(principal)
                    t.paso(
                        "vuelta",
                        "Vuelta al principal",
                        "ok",
                        "no hizo falta: el principal no cambió",
                        cancelable=False,
                    )
            except Exception as exc:  # noqa: BLE001
                r.error = (r.error + f" · vuelta: {exc}").strip(" ·")
            ruta = failover.guardar(r)
            registrar(f"D3 failover: {r.veredicto} (web)", sesion.ctx, ruta.name)
        if not r.restaurado:
            raise RuntimeError(
                f"El MX principal no quedó como al inicio ({r.veredicto}): avisa a Isidora para "
                "revisarlo en el centro de datos."
            )
        return {
            "veredicto": r.veredicto,
            "cambios": [asdict(c) for c in r.cambios],
            "archivo": ruta.name,
        }

    return Plan(
        "d3",
        "D3: cambio al MX de respaldo y vuelta (sitio Meraki real)",
        Riesgo.COMPARTIDO,
        "MERAKI",
        [
            f"Hoy: {antes.resumen()}.",
            f"Ida: POST warmSpare/swap → {nombre.get(respaldo, respaldo)} pasa a principal; "
            "se mide la conmutación y el regreso del túnel IPsec del lab.",
            "Pausa para mirarlo en el NOC (máximo 10 min).",
            f"Vuelta: segundo swap → {nombre.get(principal, principal)} vuelve a principal. "
            "La vuelta corre siempre, aunque algo falle o se pulse «Detener».",
            "Antes: revisa que no haya drift, pendientes ni comandos vivos. "
            "Sin tocar la WAN ni cables.",
        ],
        f"Segundo POST warmSpare/swap (deja a {nombre.get(principal, principal)} como principal); "
        "si un MX no vuelve, Isidora lo revisa en el centro de datos.",
        ejecutar_plan,
        datos={"principal": principal, "respaldo": respaldo},
        palabra_fija="D3",
    )


def _esperar_historial(
    t: Tarea, sesion: Sesion, desde: float, limite_s: int = LIMITE_HISTORIAL_S
) -> dict[str, Any]:
    """Espera (solo lectura) a que cada drift del video tenga usuario e IP en el historial.

    En el lab la IP llega a los 1–3 min (CloudTrail publica el SendCommand y `ne-acceso` la
    deja después); en Meraki por la API llega al instante. Así se sabe cuándo grabar la escena.
    """
    texto = "Historial del NOC: usuario e IP de origen en cada drift del video"
    t.paso("historial", texto, "corriendo", "leyendo el historial cada 20 s…")
    inicio = time.time()
    while True:
        eventos = [
            x for x in (_eventos_noc(sesion, desde) or []) if x["categoria"] in ("drift", "accion")
        ]
        faltan = [x["id"] for x in eventos if not x["usuario"] or not x.get("ip_origen")]
        if eventos and not faltan:
            t.paso(
                "historial",
                texto,
                "ok",
                f"{len(eventos)} eventos, todos con usuario e IP: ya se puede grabar el Historial",
            )
            return {"eventos": len(eventos), "faltan": []}
        if time.time() - inicio > limite_s or t.cancelada():
            t.paso(
                "historial",
                texto,
                "aviso",
                f"tras {int(time.time() - inicio)} s faltan: {', '.join(faltan) or 'eventos'}",
            )
            return {"eventos": len(eventos), "faltan": faltan}
        t.paso(
            "historial",
            texto,
            "corriendo",
            f"{len(eventos) - len(faltan)}/{len(eventos)} completos; esperando la IP de "
            f"{len(faltan)} ({int(time.time() - inicio)} s)",
        )
        time.sleep(20)


def plan_video(sesion: Sesion, acceso_modo: str = "radius") -> Plan:
    """Guion v4 (13/11): lote reducido, su reversión, enlace con ping y Rollback del NOC,
    «Actualizar SoT» e historial con usuario e IP. Entre escenas pausa para grabar.

    Por defecto entra a los equipos con login RADIUS: el video debe mostrar el drift atribuido
    a una persona, que es lo que el proyecto promete. Meraki va siempre por la API (usuario e
    IP de origen en el historial).
    """
    _exigir_ec2_encendida(sesion)
    acceso = _acceso(sesion, acceso_modo)
    catalogo = {e["id"]: e for e in drift.cargar()}
    _lote_catalogo(LOTE_VIDEO)  # valida el lote reducido antes de pedir la confirmación
    rollback = catalogo.get(ROLLBACK_VIDEO)
    if rollback is None or not drift.puede_noc(rollback):
        raise GuardaError(f"El catálogo no tiene (o el NOC no restaura): {ROLLBACK_VIDEO}")
    abiertos = [p["id"] for p in drift.listar_pendientes() if p["entorno"] == sesion.entorno]
    if abiertos:
        raise GuardaError(
            "Hay drift abiertos en Pendientes (" + ", ".join(abiertos) + "): resuélvelos antes."
        )
    nombres = dict(ESCENAS_VIDEO)
    ping = drift.PING_VIDEO

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        restos = _revisar_restos(t, sesion)
        if not restos["limpio"]:
            raise RuntimeError(
                "El ambiente no está limpio (ver los pasos de arriba): resuélvelo antes de grabar."
            )
        if not restos.get("demo"):
            t.paso(
                "demo",
                "Motor apurado (modo demo)",
                "aviso",
                "el pipeline corre cada 5 min: tras el Rollback, el NOC puede tardar en mostrar "
                "«sync». Usa «Preparar grabación» antes.",
            )
        t.paso("meraki", "Meraki: equipos en línea", "corriendo")
        mk = estado_meraki(sesion)
        caidos = [e["nombre"] for e in mk["equipos"] if e["estado"] != "online"]
        if caidos:
            t.paso(
                "meraki",
                "Meraki: equipos en línea",
                "falla",
                "fuera de línea: " + ", ".join(caidos),
            )
            raise RuntimeError("Hay equipos Meraki fuera de línea: no se graba.")
        t.paso("meraki", "Meraki: equipos en línea", "ok", f"{len(mk['equipos'])} en línea")
        desde = time.time()
        # Escena 1: lote reducido, todos al NOC en una corrida; luego se revierte desde la consola.
        t.pausa("Escena 1 · lote: empieza a grabar el NOC y pulsa Continuar para inyectar.")
        lote = plan_drift_lote(sesion, LOTE_VIDEO).ejecutar(t)
        t.pausa(
            "Escena 1 · el NOC muestra los equipos en drift con su usuario. Graba la lista y un "
            "detalle; pulsa Continuar para revertir el lote desde la consola."
        )
        revertido = plan_drift_lote_revertir(sesion).ejecutar(t)
        # Escena 2: enlace caído con ping en vivo y Rollback desde el NOC (registro «Resuelto por»).
        t.pausa(
            f"Escena 2 · abre «Ping en vivo» ({ping['origen']} → {ping['destino']}) y comprueba "
            "que responde; pulsa Continuar para apagar el puerto de host2 en acc2."
        )
        escena2 = _correr_escenarios(
            t,
            sesion,
            [rollback],
            True,
            False,
            True,
            True,
            None,
            nombres,
            acceso=acceso,
            instrucciones={ROLLBACK_VIDEO: INSTRUCCION_PING},
        )
        # Escena 3: cambio autorizado que se acepta con «Actualizar SoT».
        t.pausa(
            "Escena 3 · entra al NOC con la cuenta de custodia (Admin PRD) y ten el ticket a mano; "
            "pulsa Continuar para hacer el cambio autorizado en r4."
        )
        escena3 = _correr_escenarios(
            t,
            sesion,
            [SOT_VIDEO],
            True,
            False,
            True,
            True,
            None,
            nombres,
            acceso=acceso,
            instrucciones={SOT_VIDEO["id"]: INSTRUCCION_SOT},
        )
        # Escena 4: historial completo (en el lab la IP llega a los 1–3 min).
        historial = _esperar_historial(t, sesion, desde)
        r = {
            "lote": lote.get("metricas"),
            "lote_revertido": revertido,
            "escena2": escena2.get("metricas"),
            "escena3": escena3.get("metricas"),
            "historial": historial,
            "pendientes": escena2.get("pendientes", []) + escena3.get("pendientes", []),
        }
        registrar("video v4 (web)", sesion.ctx, json.dumps(r, default=str)[:900])
        return r

    return Plan(
        "video",
        f"Video v4 en {sesion.entorno}: lote, enlace con ping, «Actualizar SoT» e historial",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        [
            *(texto for _, texto in ESCENAS_VIDEO),
            "Lote: " + ", ".join(LOTE_VIDEO) + " (Meraki por la API: usuario e IP al instante).",
            _texto_acceso(acceso),
            "Antes: revisa que no haya drift, pendientes ni comandos vivos, y Meraki en línea.",
            "Entre escenas la consola se detiene («Continuar») para que grabes cada parte.",
            "Escena 3 deja el cambio de r4 en la SoT (prd/sot) al aceptarlo: es documentación "
            "real del enlace; si no se acepta en 15 min, queda en Pendientes con su reversión.",
            "Se detiene al primer error; «Detener» corta la espera, nunca una reversión.",
        ],
        "Lote: se revierte desde la consola. Escena 2: Rollback del NOC. Escena 3: «Actualizar "
        f"SoT»; si no se hace en {drift.LIMITE_NOC_S // 60} min, queda en Pendientes con su "
        "reversión.",
        ejecutar_plan,
        datos={"escenas": len(ESCENAS_VIDEO)},
    )


def abrir_ping_vivo(sesion: Sesion) -> dict[str, Any]:
    """Abre una ventana con el ping host1 → host2 en vivo (sesión interactiva de SSM).

    Solo lectura: un ping por segundo desde el contenedor host1. Se cierra con Ctrl+C o
    cerrando la ventana.
    """
    _exigir_ec2_encendida(sesion)
    ping = drift.PING_VIDEO
    comando = drift.comando_ping_vivo(ping["origen"], ping["destino"], ping["ip"])
    ruta = Path(tempfile.gettempdir()) / "netenforcer-ping-vivo.json"
    ruta.write_text(json.dumps({"command": [comando]}), encoding="utf-8")
    cfg = sesion.config
    aws = (
        f"aws ssm start-session --profile {cfg['perfil_aws']} --region {cfg['region']} "
        f"--target {sesion.ctx.ec2['id']} --document-name AWS-StartInteractiveCommand "
        f"--parameters file://{ruta.as_posix()}"
    )
    titulo = f"Ping en vivo {ping['origen']} - {ping['destino']}"
    subprocess.Popen(  # noqa: S603 S607 — comando fijo, sin datos de la página
        ["cmd", "/c", "start", titulo, "powershell", "-NoExit", "-Command", aws],
        close_fds=True,
    )
    registrar(f"ping en vivo abierto ({ping['origen']} → {ping['destino']})", sesion.ctx, "")
    return {"ok": True, "origen": ping["origen"], "destino": ping["destino"], "ip": ping["ip"]}


def _pendiente(sesion: Sesion, archivo: str) -> dict[str, Any]:
    p = next((x for x in drift.listar_pendientes() if x["archivo"] == archivo), None)
    if p is None:
        raise GuardaError("Ese pendiente ya no existe (quizá se cerró).")
    if p["entorno"] != sesion.entorno:
        raise GuardaError(f"Ese pendiente es de {p['entorno']}: cambia de entorno para tratarlo.")
    return p


def tarea_drift_verificar_todos(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    """Verifica en el NOC todos los pendientes del entorno; cierra los que ya están en `sync`."""
    _exigir_ec2_encendida(sesion)
    abiertos = [p for p in drift.listar_pendientes() if p["entorno"] == sesion.entorno]
    if not abiertos:
        t.paso("noc", f"Pendientes de {sesion.entorno}", "ok", "no hay drift abiertos")
        return {"cerrados": [], "abiertos": []}
    cerrados, siguen = [], []
    for p in abiertos:
        clave = f"noc-{p['archivo']}"
        r = tarea_drift_verificar(t, sesion, p["archivo"], clave)
        (cerrados if r["cerrado"] else siguen).append(p["id"])
    return {"cerrados": cerrados, "abiertos": siguen}


def tarea_drift_verificar(
    t: Tarea, sesion: Sesion, archivo: str, clave: str = "noc"
) -> dict[str, Any]:
    """Lee el estado del equipo en el NOC; si está en `sync`, cierra el pendiente."""
    p = _pendiente(sesion, archivo)
    _exigir_ec2_encendida(sesion)
    texto = f"{p['id']} · estado de {p['equipo']} en el NOC"
    t.paso(clave, texto, "corriendo")
    _, salida, _ = preauditoria.ssm_ejecutar(
        sesion.ctx,
        drift.script_esperar(p["equipo"], "sync", 0, False, 0),
        30,
        f"R4 verificar drift {sesion.entorno}",
    )
    estado = drift.leer_salida(salida)[0].get("ESTADO", "sin respuesta")
    if estado == "sync":
        drift.cerrar_pendiente(archivo, "NOC")
        registrar(f"drift {p['id']}: resuelto por el NOC (web)", sesion.ctx, archivo)
        t.paso(clave, texto, "ok", "sync: cerrado (lo resolvió el NOC)")
    else:
        t.paso(clave, texto, "aviso", f"{estado}: sigue abierto")
    return {"estado": estado, "cerrado": estado == "sync"}


def plan_drift_revertir(sesion: Sesion, archivo: str) -> Plan:
    """Revierte desde la consola un drift que quedó abierto (si el Rollback del NOC no sirvió)."""
    p = _pendiente(sesion, archivo)
    _exigir_ec2_encendida(sesion)
    rev = p["reversion"]
    es_meraki = p["tipo"] == "meraki"
    cliente = _cliente_meraki() if es_meraki else None

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        t.paso("revertir", f"Revertir {p['id']} en {p['equipo']}", "corriendo")

        def ssm(script: str, intentos: int) -> tuple[str, str, str]:
            return preauditoria.ssm_ejecutar(
                sesion.ctx, script, intentos, f"R4 revertir drift {sesion.entorno}"
            )

        if es_meraki:
            assert cliente is not None
            t0 = time.time()
            cliente.put(rev["ruta"], rev["cuerpo"])
            _, salida, _ = ssm(drift.script_esperar("meraki", "sync", t0, True, 720), 60)
        else:
            _, salida, _ = ssm(drift.script_revertir(rev["carpeta"], p["equipo"], True), 60)
        estado = drift.leer_salida(salida)[0].get("ESTADO", "sin respuesta")
        if estado != "sync":
            t.paso("revertir", f"Revertir {p['id']} en {p['equipo']}", "falla", estado)
            raise RuntimeError(f"Tras revertir, el NOC muestra «{estado}»: revisa a mano.")
        drift.cerrar_pendiente(archivo, "consola")
        registrar(f"drift {p['id']}: revertido desde la consola (web)", sesion.ctx, archivo)
        t.paso("revertir", f"Revertir {p['id']} en {p['equipo']}", "ok", "sync")
        return {"estado": estado}

    return Plan(
        "drift_revertir",
        f"Revertir desde la consola el drift abierto {p['id']} ({sesion.entorno})",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        [
            f"{p['id']} · {p['equipo']} · {p['titulo']} (abierto desde {p['creado']})",
            (
                f"PUT {rev['ruta']} con el estado previo guardado en disco."
                if es_meraki
                else f"bash {rev['carpeta']}/revertir.sh en la EC2 y pipeline forzado."
            ),
        ],
        "Vuelve al estado previo a la inyección; para repetir la prueba, inyéctalo de nuevo.",
        ejecutar_plan,
    )


# ----------------------------------------------------------------- 6 · drift en lote (video)


def _eventos_noc(sesion: Sesion, desde: float) -> list[dict[str, str]] | None:
    """Eventos que la prueba dejó en el historial del NOC (None si no se pudieron leer)."""
    try:
        _, salida, _ = preauditoria.ssm_ejecutar(
            sesion.ctx,
            drift.script_eventos_noc(desde - 5),
            30,
            f"R4 lectura eventos del NOC {sesion.entorno}",
        )
    except Exception:  # noqa: BLE001 — el informe dice que no se pudo leer
        return None
    return drift.leer_eventos_noc(salida)


def _estado_noc(sesion: Sesion) -> dict[str, str]:
    """Estado de cada equipo en el NOC (solo lectura, por SSM)."""
    _, salida, _ = preauditoria.ssm_ejecutar(
        sesion.ctx, drift.script_estado_noc(), 30, f"R4 lote drift: estado del NOC {sesion.entorno}"
    )
    return drift.estados_noc(salida)


def _lote_catalogo(ids: tuple[str, ...] | list[str] | None = None) -> list[dict[str, Any]]:
    """El lote del catálogo; con ``ids``, solo esos (deben estar marcados «lote»)."""
    try:
        lote = drift.del_lote(drift.cargar())
        if ids is not None:
            faltan = [i for i in ids if i not in {e["id"] for e in lote}]
            if faltan:
                raise ValueError("no están marcados «lote» en el catálogo: " + ", ".join(faltan))
            lote = [e for e in lote if e["id"] in set(ids)]
        drift.validar_lote(lote)
    except ValueError as exc:
        raise GuardaError(f"Lote no válido: {exc}") from exc
    return lote


def _plan_meraki_lote(
    cliente: Any, red: str, mk: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], str, Any, Any, list[str]]]:
    """Por escenario Meraki: ruta, cuerpo nuevo, estado previo y los ids del NOC que toca (GET)."""
    if not mk:
        return []
    equipos_red = cliente.get(f"/networks/{red}/devices")
    filas = []
    for e in mk:
        ruta, nuevo, antes = drift.MUTACIONES[e["mutacion"]](cliente, red)
        filas.append((e, ruta, nuevo, antes, drift.ids_noc_meraki(ruta, equipos_red)))
    return filas


def plan_drift_lote(sesion: Sesion, ids: tuple[str, ...] | list[str] | None = None) -> Plan:
    """Todos los drift del lote a la vez, para el video: quedan abiertos para el Rollback del NOC.

    Revisa antes (solo lectura) que todo el NOC esté en sync. Si una inyección falla, el lote
    entero se revierte. El acceso a los equipos del lab es siempre con login RADIUS personal:
    sin usuario no hay evidencia de atribución. Con ``ids`` corre solo esos escenarios (el
    lote reducido del video).
    """
    entorno = sesion.entorno
    _exigir_ec2_encendida(sesion)
    lote = _lote_catalogo(ids)
    acceso = _acceso(sesion, "radius")
    assert acceso is not None
    lab = [e for e in lote if e["tipo"] != "meraki"]
    mk = [e for e in lote if e["tipo"] == "meraki"]
    cliente = _cliente_meraki() if mk else None
    red = sesion.config["meraki"]["red_id"]
    previo_mk = _plan_meraki_lote(cliente, red, mk)
    ids_lab = [e["equipo"] for e in lab]
    # El estado del NOC se lee una sola vez, justo antes de inyectar (no al armar el plan): así
    # la ventana de confirmación aparece en segundos y el resguardo usa la lectura más reciente.
    resumen = [f"{e['id']} · {e['equipo']} · {e['titulo']}" for e in lab]
    resumen += [
        f"{e['id']} · Meraki ({', '.join(ids)}) · {e['titulo']}" for e, *_, ids in previo_mk
    ]
    resumen += [
        "Justo antes de inyectar, lee el NOC (solo lectura): si hay un drift abierto de "
        "cualquiera o un equipo fuera de sync, no toca nada y lo dice.",
        _texto_acceso(acceso),
        "Meraki: PUT por la API con tu API key (el change log lo registra a tu nombre); el estado "
        "previo queda en disco antes de cada PUT.",
        f"Lab, en tres pasos que se ven avanzar: (1) respaldo, revertir.sh e inyección de los "
        f"{len(lab)} equipos con tu login RADIUS; (2) el pipeline UNA vez y la detección en el "
        "NOC; (3) el usuario en el historial. Si una inyección falla, revierte las anteriores y "
        "el lote se cancela entero (también Meraki).",
        "Luego lee en el NOC que cada equipo esté en drift y que el evento guardado en la base del "
        f"NOC tenga tu usuario (hasta {drift.LIMITE_ATRIBUCION_S} s).",
        "Al terminar, cada drift queda abierto en el NOC y en Pendientes con su reversión: "
        "resuélvelos con Rollback y «Verificar todos en el NOC», o «Revertir el lote».",
    ]
    if entorno == "PRD":
        resumen.append("PRD: el Laboratorio Productivo. Avísale al equipo antes (NOC con drift abiertos).")

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        ctx = sesion.ctx
        ahora = datetime.now()
        sello = f"{ahora:%Y%m%d-%H%M%S}"
        carpeta_lote = f"/root/drift/lote-{sello}"
        carpetas = {e["id"]: f"/root/drift/{e['id']}-{sello}" for e in lab}
        for e in lote:
            t.paso(e["id"], drift.texto_escenario(e), "pendiente")
        t.paso("previo", "NOC en sync justo antes de inyectar", "corriendo")
        filas_mk = _plan_meraki_lote(cliente, red, mk)
        ids_mk_ya = [i for *_, ids in filas_mk for i in ids]
        motivos = drift.revisar_previo_lote(_estado_noc(sesion), ids_lab + ids_mk_ya)
        if motivos:
            t.paso("previo", "NOC en sync justo antes de inyectar", "falla", "; ".join(motivos))
            raise RuntimeError("No se inyectó nada: " + "; ".join(motivos))
        t.paso("previo", "NOC en sync justo antes de inyectar", "ok", "sin drift abiertos")
        hechos_mk: list[tuple[dict[str, Any], dict[str, Any], list[str]]] = []

        def revertir_meraki() -> None:
            for e, rev, _ in reversed(hechos_mk):
                try:
                    assert cliente is not None
                    cliente.put(rev["ruta"], rev["cuerpo"])
                    t.paso(e["id"], "", "aviso", "revertido por la API (lote cancelado)")
                except Exception as exc:  # noqa: BLE001 — queda en disco para revertir a mano
                    t.paso(e["id"], "", "falla", f"NO se pudo revertir: {exc}")

        t0 = time.time()
        # Tres fases, cada una en su comando SSM, para que la lista avance a la vista: antes era
        # un solo comando y la consola no mostraba nada hasta el final (05/11: 2 min «pegada»
        # con el NOC ya en drift, esperando el usuario de fwb).
        t.paso("lab", f"Lab: {len(lab)} inyecciones con login RADIUS", "pendiente")
        t.paso("deteccion", "Una corrida del pipeline y detección en el NOC", "pendiente")
        t.paso("atribucion", "Usuario de cada cambio en el historial del NOC", "pendiente")
        try:
            for e, ruta, nuevo, antes, _ids in filas_mk:
                assert cliente is not None
                rev = {"metodo": "PUT", "ruta": ruta, "cuerpo": antes}
                drift._escribir_json(
                    drift.MERAKI_ANTES, f"{ahora:%Y-%m-%d_%H%M%S}_{e['id']}.json", rev
                )
                cliente.put(ruta, nuevo)
                hechos_mk.append((e, rev, _ids))
                t.paso(e["id"], "", "corriendo", "PUT hecho por la API; esperando el NOC")
            t.paso("lab", "", "corriendo", "respaldos, revertir.sh e inyecciones")
            estado, salida, errores = preauditoria.ssm_ejecutar(
                ctx,
                drift.script_lote_inyectar(lab, carpetas, acceso, carpeta_lote),
                drift.intentos_para(drift.LIMITE_FORZADO_S),
                f"R4 lote drift {entorno}: inyectar",
                detener=t.cancelada,
            )
        except Exception:
            revertir_meraki()
            raise
        datos, _ = drift.leer_salida(salida)
        filas = drift.leer_lote(salida)
        inyectados = {f[1]: f[2] if len(f) > 2 else "" for f in filas if f[0] == "INYECTADO"}
        fallo = next((f for f in filas if f[0] == "FALLO"), None)
        if "NO_INYECTADO" in datos or fallo:
            detalle = f"{fallo[1]}: {' '.join(fallo[2:])}" if fallo else "sin detalle"
            motivo = datos.get("NO_INYECTADO") or detalle
            revertir_meraki()
            revertidos = [f[1] for f in filas if f[0] == "REVERTIDO"]
            t.paso("lab", "", "falla", f"{motivo} · lab revertido: {len(revertidos)}")
            registrar("drift en lote CANCELADO (web)", ctx, motivo)
            raise RuntimeError(f"El lote se canceló y se revirtió: {motivo}")
        t_remoto = drift.leer_t0(salida)
        if len(inyectados) != len(lab) or t_remoto is None:
            # El comando se cortó sin informar (SSM): todo queda en Pendientes con su reversión.
            t.paso(
                "lab",
                "",
                "falla",
                f"SSM {estado}: solo {len(inyectados)}/{len(lab)} confirmados; todo queda en "
                "Pendientes para revertir",
                cancelable=False,
            )
        else:
            t.paso(
                "lab",
                "",
                "ok",
                f"{len(lab)} inyectados con login RADIUS {acceso.usuario}",
                cancelable=False,
            )
        for e in lab:
            if e["id"] in inyectados:
                lineas = inyectados[e["id"]] or "?"
                t.paso(
                    e["id"],
                    "",
                    "corriendo",
                    f"inyectado ({lineas} línea(s) en syslog); esperando el NOC",
                    cancelable=False,
                )
        objetivos = [(e, [e["equipo"]], {"carpeta": carpetas[e["id"]]}) for e in lab] + [
            (e, ids, rev) for e, rev, ids in hechos_mk
        ]
        ids_todos = ids_lab + ids_mk_ya
        t_lote = t_remoto or int(t0)
        # Desde aquí lo inyectado ya está en los equipos: un corte (Detener o SSM) no impide
        # guardar cada drift en Pendientes con su reversión; se informa y se relanza al final.
        cortado: Exception | None = None
        filas_det: list[list[str]] = []
        t.paso("deteccion", "", "corriendo", "esperando que cada equipo quede en drift", False)
        try:
            _, salida_det, _ = preauditoria.ssm_ejecutar(
                ctx,
                drift.script_lote_detectar(ids_todos, carpeta_lote, t_lote),
                drift.intentos_para(2 * drift.LIMITE_FORZADO_S),
                f"R4 lote drift {entorno}: detectar",
                detener=t.cancelada,
            )
            filas_det = drift.leer_lote(salida_det)
        except Exception as exc:  # noqa: BLE001 — se guarda igual en Pendientes
            cortado = exc
            t.paso("deteccion", "", "falla", f"{exc}; todo queda en Pendientes", False)
        noc = {f[1]: (f[2], f[3] if len(f) > 3 else "") for f in filas_det if f[0] == "NOC"}
        diffs: dict[str, list[str]] = {}
        for f in filas_det:
            if f[0] == "DIFF" and len(f) > 2:
                diffs.setdefault(f[1], []).append(f[2])
        en_drift = [i for i in ids_todos if noc.get(i, ("", ""))[0] == "drift"]
        if cortado is None:
            seg = [int(noc[i][1]) for i in en_drift if noc[i][1].isdigit()]
            t.paso(
                "deteccion",
                "",
                "ok" if len(en_drift) == len(ids_todos) else "aviso",
                f"{len(en_drift)}/{len(ids_todos)} equipos en drift"
                + (f" en {max(seg)} s" if seg else ""),
                False,
            )
        for e, ids, _ in objetivos:
            visto = [noc.get(i, ("sin-respuesta", ""))[0] for i in ids]
            texto = (
                "NOC: drift; leyendo el usuario en el historial"
                if all(s == "drift" for s in visto)
                else f"NOC: {visto[0]}"
            )
            t.paso(e["id"], "", "corriendo", texto, cancelable=False)
        atrib: dict[str, tuple[str, str]] = {}
        if cortado is None and en_drift:
            t.paso("atribucion", "", "corriendo", f"hasta {drift.LIMITE_ATRIBUCION_S} s", False)
            try:
                _, salida_at, _ = preauditoria.ssm_ejecutar(
                    ctx,
                    drift.script_lote_atribucion(en_drift, t_lote),
                    drift.intentos_para(drift.LIMITE_ATRIBUCION_S),
                    f"R4 lote drift {entorno}: atribucion",
                    detener=t.cancelada,
                )
                for f in drift.leer_lote(salida_at):
                    if f[0] == "ATRIB":
                        atrib[f[1]] = (f[2], f[3] if len(f) > 3 else "")
                sin = [i for i in en_drift if not atrib.get(i, ("0", ""))[1]]
                t.paso(
                    "atribucion",
                    "",
                    "aviso" if sin else "ok",
                    f"SIN usuario: {', '.join(sin)}" if sin else "todos con usuario",
                    False,
                )
            except Exception as exc:  # noqa: BLE001 — se guarda igual en Pendientes
                cortado = exc
                t.paso("atribucion", "", "falla", str(exc), False)
        else:
            motivo = "corte anterior" if cortado else "ningún equipo quedó en drift"
            t.paso("atribucion", "", "aviso", f"no se leyó ({motivo})", False)
        resultados: list[drift.Resultado] = []
        atribucion: list[dict[str, Any]] = []
        for e, ids, reversion in objetivos:
            r = drift.Resultado(e["id"], ids[0], e["titulo"], "drift")
            r.acceso = acceso.etiqueta if e["tipo"] != "meraki" else "API Meraki (tu API key)"
            r.carpeta = reversion.get("carpeta") or f"API {reversion.get('ruta')}"
            estados = [noc.get(i, ("sin-respuesta", ""))[0] for i in ids]
            r.obtenido = "drift" if all(s == "drift" for s in estados) else estados[0]
            segundos = [int(noc[i][1]) for i in ids if i in noc and noc[i][1].isdigit()]
            r.deteccion_s = max(segundos) if segundos else None
            r.diff = [d for i in ids for d in diffs.get(i, [])]
            if e.get("linea") and r.obtenido == "drift":
                r.linea_encontrada = any(e["linea"] in d for d in r.diff)
            if inyectados.get(e["id"], "").isdigit():
                r.syslog_lineas = int(inyectados[e["id"]])
            usuarios = sorted({u for i in ids for u in atrib.get(i, ("0", ""))[1].split(",") if u})
            eventos = sum(int(atrib.get(i, ("0", ""))[0] or 0) for i in ids)
            r.pendiente = drift.guardar_pendiente(
                r,
                {**e, "equipo": ids[0]},
                entorno,
                reversion,
                extra={"lote": sello, "ids_noc": ids},
            ).name
            resultados.append(r)
            esperado = acceso.usuario if e["tipo"] != "meraki" else None
            ok_atrib = bool(usuarios) and (esperado is None or esperado in usuarios)
            atribucion.append(
                {
                    "id": e["id"],
                    "equipos": ids,
                    "eventos": eventos,
                    "usuarios": usuarios,
                    "ok": ok_atrib,
                }
            )
            t.paso(
                e["id"],
                "",
                "ok" if r.obtenido == "drift" and ok_atrib else "aviso",
                f"NOC: {r.obtenido} en {r.deteccion_s} s · "
                + (
                    f"atribuido a {', '.join(usuarios)}"
                    if usuarios
                    else f"SIN usuario en la base del NOC ({eventos} evento(s))"
                )
                + " · queda abierto para el Rollback",
                cancelable=False,
            )
            registrar(f"drift en lote {e['id']}: {r.obtenido} (web)", ctx, r.carpeta)
        total = int(time.time() - t0)
        eventos_noc = _eventos_noc(sesion, t0)
        carpeta = drift.guardar(
            resultados,
            "lote (una corrida del pipeline) · abiertos para el NOC",
            entorno=entorno,
            eventos=eventos_noc,
        )
        registrar(
            f"drift en lote: {sum(r.obtenido == 'drift' for r in resultados)}/{len(resultados)} "
            f"en el NOC en {total} s (web)",
            ctx,
            carpeta.name,
        )
        if cortado is not None:
            # Ya quedó todo en Pendientes con su reversión: ahora sí se informa el corte.
            raise RuntimeError(
                f"Lote inyectado y guardado en Pendientes, pero la lectura se cortó: {cortado}"
            ) from cortado
        return {
            "metricas": drift.metricas(resultados),
            "escenarios": [{**asdict(r), "veredicto": r.veredicto} for r in resultados],
            "carpeta": carpeta.name,
            "sin_restaurar": [],
            "pendientes": [r.id for r in resultados],
            "no_inyectados": [],
            "no_corridos": [],
            "atribucion": atribucion,
            "segundos_total": total,
            "eventos_noc": eventos_noc or [],
        }

    return Plan(
        "drift_lote",
        f"Drift en lote para el video: {len(lote)} escenarios en {entorno}",
        Riesgo.COMPARTIDO,
        entorno,
        resumen,
        "Rollback en el NOC (por equipo) o «Revertir el lote» en la consola: cada equipo del lab "
        "tiene /root/drift/<id>-<fecha>/revertir.sh y Meraki su estado previo en disco.",
        ejecutar_plan,
        datos={"escenarios": len(lote)},
    )


def plan_drift_lote_revertir(sesion: Sesion) -> Plan:
    """Revierte lo que siga abierto del lote (lo que el NOC ya resolvió se cierra como «NOC»)."""
    entorno = sesion.entorno
    _exigir_ec2_encendida(sesion)
    abiertos = [p for p in drift.listar_pendientes() if p["entorno"] == entorno and p.get("lote")]
    if not abiertos:
        raise GuardaError("No hay drift del lote abiertos en Pendientes.")
    hay_meraki = any(p["tipo"] == "meraki" for p in abiertos)
    cliente = _cliente_meraki() if hay_meraki else None

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        antes = _estado_noc(sesion)
        ids_todos: list[str] = []
        lab: dict[str, str] = {}
        for p in abiertos:
            ids = p.get("ids_noc") or [p["equipo"]]
            ids_todos += ids
            abierto = any(antes.get(i) != "sync" for i in ids)
            t.paso(
                p["archivo"],
                f"{p['id']} · {', '.join(ids)}",
                "corriendo",
                "abierto: se revierte" if abierto else "ya en sync (lo resolvió el NOC)",
            )
            if p["tipo"] == "meraki":
                if abierto:
                    assert cliente is not None
                    cliente.put(p["reversion"]["ruta"], p["reversion"]["cuerpo"])
            else:
                lab[ids[0]] = p["reversion"]["carpeta"]
        _, salida, _ = preauditoria.ssm_ejecutar(
            sesion.ctx,
            drift.script_lote_revertir(
                lab, ids_todos, f"/root/drift/lote-revertir-{datetime.now():%Y%m%d-%H%M%S}"
            ),
            drift.intentos_para(drift.LIMITE_FORZADO_S),
            f"R4 revertir lote drift {entorno}",
            None,
        )
        despues = {f[1]: f[2] for f in drift.leer_lote(salida) if f[0] == "NOC"}
        cerrados, siguen = [], []
        for p in abiertos:
            ids = p.get("ids_noc") or [p["equipo"]]
            if all(despues.get(i) == "sync" for i in ids):
                como = "NOC" if all(antes.get(i) == "sync" for i in ids) else "consola"
                drift.cerrar_pendiente(p["archivo"], como)
                registrar(f"drift {p['id']}: cerrado ({como}) (web)", sesion.ctx, p["archivo"])
                t.paso(p["archivo"], "", "ok", f"sync · cerrado ({como})", cancelable=False)
                cerrados.append(p["id"])
            else:
                estados = ", ".join(f"{i}={despues.get(i, '—')}" for i in ids)
                t.paso(p["archivo"], "", "falla", f"sigue abierto: {estados}", cancelable=False)
                siguen.append(p["id"])
        if siguen:
            raise RuntimeError("Siguen abiertos: " + ", ".join(siguen) + ". Revisa a mano.")
        return {"cerrados": cerrados, "abiertos": siguen}

    return Plan(
        "drift_lote_revertir",
        f"Revertir el lote de drift en {entorno} ({len(abiertos)} abiertos)",
        Riesgo.COMPARTIDO,
        entorno,
        [f"{p['id']} · {', '.join(p.get('ids_noc') or [p['equipo']])}" for p in abiertos]
        + [
            "Primero lee el NOC: lo que ya está en sync (Rollback del NOC) no se toca y se cierra "
            "como «NOC».",
            "Lo abierto: Meraki con PUT del estado previo; el lab con su revertir.sh (login "
            "RADIUS) en un solo comando y una corrida del pipeline; luego espera sync.",
        ],
        "Para repetir la prueba, vuelve a inyectar el lote.",
        ejecutar_plan,
    )


# ================================================================= 9 · ciclo del motor


def _exigir_ec2_encendida(sesion: Sesion) -> None:
    sesion.requiere_aws()
    if preauditoria.estado_ec2(sesion.ctx) != "running":
        raise GuardaError(
            f"La EC2 de {sesion.entorno} está apagada: el pipeline y su cron viven ahí."
        )


def _ciclo_ssm(t: Tarea, sesion: Sesion, clave: str, texto: str, script: str) -> dict[str, Any]:
    """Corre un script de `ciclo` por SSM como un paso de la tarea y devuelve sus CLAVE=valor."""
    t.paso(clave, texto, "corriendo", sesion.ctx.ec2["nombre"])
    estado, salida, errores = preauditoria.ssm_ejecutar(
        sesion.ctx, script, 120, f"R4 ciclo del motor {sesion.entorno}"
    )
    datos = ciclo.leer(salida)
    if estado != "Success" or "error" in datos:
        t.paso(clave, texto, "falla", datos.get("error") or errores[-300:] or estado)
        raise RuntimeError(f"{texto}: {datos.get('error') or estado}")
    return datos


def _detalle_ciclo(datos: dict[str, Any]) -> str:
    if datos.get("demo"):
        return f"modo demo (cada 1 min) · vuelve solo: {datos.get('vuelve') or '—'}"
    return "normal: " + (datos.get("linea") or "sin línea del pipeline en el cron")


def tarea_ciclo_estado(t: Tarea, sesion: Sesion) -> dict[str, Any]:
    _exigir_ec2_encendida(sesion)
    datos = _ciclo_ssm(t, sesion, "estado", "Ciclo del pipeline", ciclo.script_estado())
    t.paso(
        "estado",
        "Ciclo del pipeline",
        "aviso" if datos.get("demo") else "ok",
        _detalle_ciclo(datos),
    )
    return datos


def plan_pipeline_ahora(sesion: Sesion) -> Plan:
    _exigir_ec2_encendida(sesion)

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        datos = _ciclo_ssm(t, sesion, "pipeline", "Pipeline", ciclo.script_pipeline_ahora())
        drift_hosts = datos.get("drift", [])
        t.paso(
            "pipeline",
            "Pipeline",
            "aviso" if drift_hosts else "ok",
            f"{datos.get('segundos', '?')} s · {datos.get('equipos', '?')} equipos · drift: "
            + (", ".join(drift_hosts) or "ninguno"),
        )
        registrar("pipeline ahora (web)", sesion.ctx, f"drift: {drift_hosts or 'ninguno'}")
        return datos

    return Plan(
        "pipeline_ahora",
        f"Correr el pipeline ahora en {sesion.entorno}",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        [
            f"Una corrida del pipeline en {sesion.ctx.ec2['nombre']}, con el mismo candado (flock) "
            "que el cron: si hay una corrida en curso, espera a que termine.",
            "Extrae la configuración, la compara con la SoT y actualiza el NOC (≈10 s).",
            "No cambia ninguna configuración ni el cron.",
        ],
        "No aplica: no cambia nada.",
        ejecutar_plan,
    )


def plan_ciclo_demo(sesion: Sesion, minutos: int) -> Plan:
    if minutos not in ciclo.MINUTOS_PERMITIDOS:
        raise GuardaError(
            f"Plazo no permitido: usa {', '.join(map(str, ciclo.MINUTOS_PERMITIDOS))}."
        )
    _exigir_ec2_encendida(sesion)

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        datos = _ciclo_ssm(t, sesion, "demo", "Modo demo", ciclo.script_demo_activar(minutos))
        if not datos.get("demo"):
            t.paso("demo", "Modo demo", "falla", "el cron no quedó en modo demo")
            raise RuntimeError("El modo demo no quedó activo: revisa el cron en la EC2.")
        t.paso(
            "demo",
            "Modo demo",
            "aviso",
            (datos.get("aviso", "") + " · ").lstrip(" ·") + _detalle_ciclo(datos),
        )
        registrar(f"ciclo demo {minutos} min (web)", sesion.ctx, datos.get("vuelve", ""))
        return datos

    return Plan(
        "ciclo_demo",
        f"Modo demo: pipeline cada 1 min por {minutos} min en {sesion.entorno}",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        [
            f"Respalda {ciclo.CRON} en {ciclo.RESPALDO}.",
            f"Programa la vuelta automática en {minutos} min (systemd-run, unidad {ciclo.UNIDAD}) "
            "antes de tocar el cron.",
            "Cambia el minuto de la línea del pipeline: */5 → * (cada minuto).",
            "Mientras dure, la métrica de detección no es la del ciclo real de 5 min.",
        ],
        f"Automática a los {minutos} min, aunque la consola se cierre; o el botón «Volver al ciclo "
        "normal».",
        ejecutar_plan,
        datos={"minutos": minutos},
    )


def plan_preparar_grabacion(sesion: Sesion, minutos: int) -> Plan:
    """Deja el ambiente listo para grabar el video: limpio (0 drift) y con el motor apurado."""
    if minutos not in ciclo.MINUTOS_PERMITIDOS:
        raise GuardaError(
            f"Plazo no permitido: usa {', '.join(map(str, ciclo.MINUTOS_PERMITIDOS))}."
        )
    abiertos = [p["id"] for p in drift.listar_pendientes() if p["entorno"] == sesion.entorno]
    if abiertos:
        raise GuardaError(
            "Hay drift abiertos en Pendientes (" + ", ".join(abiertos) + "): resuélvelos antes "
            "de grabar."
        )
    _exigir_ec2_encendida(sesion)

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        datos = _ciclo_ssm(t, sesion, "limpio", "Ambiente limpio", ciclo.script_pipeline_ahora())
        drift_hosts = datos.get("drift", [])
        if drift_hosts:
            t.paso("limpio", "Ambiente limpio", "falla", "drift: " + ", ".join(drift_hosts))
            raise RuntimeError(
                "El NOC ya muestra drift en " + ", ".join(drift_hosts) + ": no se activa el modo "
                "demo. Resuélvelo y vuelve a preparar."
            )
        t.paso(
            "limpio",
            "Ambiente limpio",
            "ok",
            f"0 drift · {datos.get('equipos', '?')} equipos · "
            f"pipeline {datos.get('segundos', '?')} s",
        )
        demo = _ciclo_ssm(t, sesion, "demo", "Motor apurado", ciclo.script_demo_activar(minutos))
        if not demo.get("demo"):
            t.paso("demo", "Motor apurado", "falla", "el cron no quedó en modo demo")
            raise RuntimeError("El modo demo no quedó activo: revisa el cron en la EC2.")
        t.paso("demo", "Motor apurado", "ok", _detalle_ciclo(demo))
        registrar(f"preparar grabación {minutos} min (web)", sesion.ctx, demo.get("vuelve", ""))
        return {"equipos": datos.get("equipos"), "vuelve": demo.get("vuelve"), "minutos": minutos}

    return Plan(
        "preparar_grabacion",
        f"Preparar la grabación del video en {sesion.entorno} ({minutos} min)",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        [
            "Revisa que no queden drift abiertos en Pendientes.",
            "Corre el pipeline ahora y exige 0 drift en el NOC (si hay, se detiene).",
            f"Activa el modo demo: pipeline cada 1 min por {minutos} min, con vuelta automática.",
            "Durante la grabación, inyecta con «Dejar para el NOC»: la detección se ve en segundos "
            "(pipeline forzado) y el Rollback del NOC vuelve a correr el pipeline.",
        ],
        f"Automática a los {minutos} min (el cron vuelve a */5), o el botón «Volver al ciclo "
        "normal».",
        ejecutar_plan,
        datos={"minutos": minutos},
    )


def plan_ciclo_volver(sesion: Sesion) -> Plan:
    _exigir_ec2_encendida(sesion)

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        datos = _ciclo_ssm(
            t, sesion, "volver", "Volver al ciclo normal", ciclo.script_demo_volver()
        )
        if datos.get("demo"):
            t.paso("volver", "Volver al ciclo normal", "falla", "el modo demo sigue activo")
            raise RuntimeError("El cron no volvió al original: revisa la EC2.")
        t.paso("volver", "Volver al ciclo normal", "ok", _detalle_ciclo(datos))
        registrar("ciclo normal (web)", sesion.ctx, datos.get("vuelta", ""))
        return datos

    return Plan(
        "ciclo_volver",
        f"Volver al ciclo normal del pipeline en {sesion.entorno}",
        Riesgo.COMPARTIDO,
        sesion.entorno,
        [
            f"Restaura {ciclo.CRON} desde el respaldo y cancela la vuelta programada.",
            "Si el modo demo no estaba activo, no cambia nada.",
        ],
        "No aplica: es la reversión del modo demo.",
        ejecutar_plan,
    )


# ================================================================= 10 · roles del NOC


def etiqueta_roles(inf: Any, tls_falla: str) -> str:
    """Etiqueta de la prueba de roles en el historial de la consola.

    «falla» queda para permisos mal aplicados, un error de la prueba o cuentas de prueba sin
    eliminar. El certificado autofirmado del NOC es un hallazgo aparte (DSH-06): se anota en la
    etiqueta sin convertir en falla una prueba de permisos que salió bien.
    """
    if inf.error or inf.fallas or not inf.limpio:
        return "falla"
    return "verificada · certificado sin CA" if tls_falla else "verificada"


def plan_roles(
    sesion: Sesion, admin: str, clave: str, otp: str, a4: bool, verificar_tls: bool
) -> Plan:
    """Prueba de roles del NOC (DSH-01) y, opcional, A4. La clave y el código MFA viven solo en
    memoria de este plan: no van a `datos` (que vuelve al navegador) ni a los registros."""
    sesion.requiere_aws()
    admin = admin.strip()
    if not admin or not clave or not re.fullmatch(r"\d{6}", otp.strip()):
        raise GuardaError("Completa tu usuario, tu clave y el código MFA de 6 dígitos.")
    _ec2_lista(sesion, True)
    entorno = sesion.entorno
    secretos = {"clave": clave, "otp": otp.strip()}
    resumen = [
        f"Crear {', '.join(roles.PREFIJO + r for r in roles.ROLES_PRUEBA)} en el NOC de {entorno} "
        f"con tu cuenta «{admin}» y registrar su MFA.",
        "Medir la matriz de permisos de cada rol (ver, usuarios, Rollback, Actualizar SoT, apagar "
        "el MFA, marcar revisado, exportar evidencia, solicitar y rechazar Actualizar SoT) con "
        "pedidos que la API rechaza antes de tocar nada.",
        "Los intentos de Rollback y Actualizar SoT quedan en «Eventos de auditoría» del NOC con el "
        f"equipo {roles.SONDA_ID} y el motivo «{roles.MOTIVO_SONDA}».",
        "Eliminar las 3 cuentas al terminar, aunque algo falle.",
    ]
    if a4:
        resumen.append(
            "A4: drift DRIFT-ACC2-L2-01 (acc2, con tu login RADIUS) y DRIFT-MX-MRK-03 (primera "
            "regla L7 del MX real) con Rollback del operador de prueba desde la API del NOC; la "
            "consola revierte al final de cada uno."
        )
    nombre = roles.dominio_noc(sesion.ctx)
    if nombre:
        resumen.append(
            f"Entra al NOC por su nombre ({nombre}) si apunta a la EC2 de {entorno}; si no, por la "
            "IP pública."
        )
    if verificar_tls or nombre:
        resumen.append(
            "Certificado: primero revisa que el NOC tenga un certificado de una CA reconocida. Si "
            "no, lo anota como falla y sigue con todo lo demás sin verificarlo."
        )
    resumen.append(
        "El código MFA vence en alrededor de un minuto: confirma enseguida. La clave y el código "
        "no se guardan."
    )

    def ejecutar_plan(t: Tarea) -> dict[str, Any]:
        ctx = sesion.ctx
        clave_, otp_ = secretos.pop("clave"), secretos.pop("otp")  # se usan una sola vez
        inicio_prueba = time.time()
        t.paso("noc", "Ubicar el NOC (HTTPS de la EC2)")
        # Un certificado de CA real se emite para un nombre (DSH-06): con nombre del entorno que
        # apunta a su EC2 se entra por él y el certificado se verifica siempre.
        host, como = roles.host_noc(ctx)
        if not host:
            t.paso("noc", "Ubicar el NOC (HTTPS de la EC2)", "falla", como)
            t.etiqueta = "falla"
            return {"error": "sin IP pública"}
        base = f"https://{host}"
        t.paso("noc", "Ubicar el NOC (HTTPS de la EC2)", "ok", como)
        verificar = verificar_tls or host == roles.dominio_noc(ctx)
        tls_falla = ""
        if verificar:
            t.paso("tls", "Certificado de una CA reconocida", "corriendo")
            tls_falla = roles.revisar_certificado(base)
            t.paso(
                "tls",
                "Certificado de una CA reconocida",
                "falla" if tls_falla else "ok",
                tls_falla or "verificado por una CA reconocida",
            )
        usar_tls = verificar and not tls_falla  # si falla, se sigue con lo demás sin verificar
        if not usar_tls:
            import urllib3

            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        durante: Any = None
        if a4:

            def ssm(script: str, intentos: int) -> tuple[str, str, str]:
                return preauditoria.ssm_ejecutar(ctx, script, intentos, f"R4 A4 {entorno}")

            try:
                cliente: Any = _cliente_meraki()
            except GuardaError:
                cliente = None

            try:
                acceso_a4 = _acceso(sesion, "radius")  # el drift del lab, atribuido a la persona
            except GuardaError:
                acceso_a4 = None

            def a4_web(sesiones: dict[str, roles.Noc]) -> list[dict[str, Any]]:
                t.paso("a4", "A4: Rollback L2 y L7 como operador", "corriendo")
                return roles.correr_a4(
                    sesiones, ssm, cliente, sesion.config["meraki"]["red_id"], t.log, acceso_a4
                )

            durante = a4_web

        t.paso("roles", "Cuentas de prueba y matriz de permisos", "corriendo")
        inf = roles.prueba(base, usar_tls, admin, clave_, otp_, durante=durante)
        del clave_, otp_
        if tls_falla:
            inf.observaciones.insert(
                0,
                f"Certificado del NOC: {tls_falla}. El resto de la prueba siguió sin verificarlo. "
                "Corrección: certificado de una CA reconocida para el nombre del NOC (R3).",
            )
        t.paso(
            "roles",
            "Cuentas de prueba y matriz de permisos",
            "falla" if inf.error or inf.fallas else "ok",
            inf.error or f"{len(inf.filas) - len(inf.fallas)}/{len(inf.filas)} como se esperaba",
        )
        if a4:
            ok_a4 = bool(inf.a4) and all(a["ok"] for a in inf.a4)
            t.paso(
                "a4",
                "A4: Rollback L2 y L7 como operador",
                "ok" if ok_a4 else "falla",
                " · ".join(f"{a.get('escenario', '')} {a['detalle']}" for a in inf.a4) or "—",
            )
        t.paso(
            "limpieza",
            "Eliminar las cuentas de prueba",
            "ok" if inf.limpio else "falla",
            f"creadas {len(inf.creadas)} · eliminadas {len(inf.eliminadas)}",
        )
        eventos = _eventos_noc(sesion, inicio_prueba)
        ruta = roles.guardar(inf, entorno, eventos=eventos)
        registrar(
            f"prueba de roles del NOC ({roles.resumen(inf)}, web)",
            ctx,
            ruta.name,
        )
        t.etiqueta = etiqueta_roles(inf, tls_falla)
        return {
            "tls": tls_falla,
            "filas": inf.filas,
            "a4": inf.a4,
            "observaciones": inf.observaciones,
            "creadas": inf.creadas,
            "eliminadas": inf.eliminadas,
            "informe": ruta.name,
            "error": inf.error,
        }

    return Plan(
        "roles",
        f"Prueba de roles del NOC de {entorno}",
        Riesgo.COMPARTIDO,
        entorno,
        resumen,
        "Las cuentas de prueba se eliminan al terminar; A4 revierte cada drift al final.",
        ejecutar_plan,
    )
