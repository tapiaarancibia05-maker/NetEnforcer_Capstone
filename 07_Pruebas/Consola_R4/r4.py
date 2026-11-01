"""Consola R4 de NetEnforcer: panel de mando de Giovanni (R4) para inicio, revisiones y auditorías.

Uso:
    python r4.py                      → menú interactivo (pregunta QA o PRD al iniciar)
    python r4.py inicio [--json]      → inicio de sesión de solo lectura
    python r4.py ec2 | meraki [--json]

Etapa A (núcleo + inicio de sesión). Las demás opciones se agregan como módulos.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import click
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

sys.path.insert(0, str(Path(__file__).resolve().parent))

from consola_r4 import (  # noqa: E402
    auditoria_formal,
    cierre,
    drift,
    inicio,
    linea_base,
    meraki_lb,
    preauditoria,
    roles,
)
from consola_r4.nucleo import (  # noqa: E402
    Contexto,
    GuardaError,
    Riesgo,
    SesionAwsVencida,
    asegurar_sesion_aws,
    cargar_config,
    confirmar,
    consola,
    elegir_entorno,
    ejecutar,
    explicar,
    meraki_key,
    registrar,
    verificar_identidad_aws,
    verificar_rama,
)


@dataclass
class Opcion:
    """Entrada del menú: cada módulo registra las suyas."""

    clave: str
    titulo: str
    riesgo: Riesgo
    accion: Callable[[Contexto], None] | None  # None = próximamente
    aws: str = ""  # "" = no usa AWS · "opcional" = sigue sin AWS · "requerido" = no corre sin AWS
    bloqueo: str = ""  # opción visible pero deshabilitada (motivo)


def _inicio(ctx: Contexto) -> None:
    explicar(
        "Inicio de sesión",
        "Trae los cambios de GitHub (commits nuevos, alertas de PR o IA), revisa los mensajes "
        "antes de poner tu rama al día, y muestra el buzón, las EC2, Meraki y el tablero. "
        "Al final crea la nota de sesión.",
        "Antes de trabajar hay que saber qué cambió el equipo "
        "y en qué estado está la infraestructura.",
        "git fetch · git log main..origin/main · git fetch origin main:main · "
        "git merge --ff-only main · aws ec2 describe-instances · GET Meraki",
    )
    datos = inicio.resumen(ctx)
    inicio.mostrar_git(datos["git"])
    if inicio.poner_al_dia(ctx.config, ctx, datos["git"]):
        datos["git"] = inicio.git_estado(ctx.config, traer=False)
        inicio.mostrar_git(datos["git"])
    inicio.mostrar_resto(datos)
    inicio.mostrar_final(datos)
    ruta, nueva = inicio.crear_nota(datos)
    consola.print(f"[green]Nota de sesión ({'creada' if nueva else 'actualizada'}):[/] {ruta}")
    registrar("inicio de sesión", ctx, str(ruta))


def _ec2(ctx: Contexto) -> None:
    explicar(
        "Estado de las EC2",
        "Muestra si QA y PRD están encendidas y quién hizo el último cambio.",
        "Para no apagar una instancia que otro rol está usando.",
        "aws ec2 describe-instances · aws cloudtrail lookup-events",
    )
    for e in inicio.ec2_estado(ctx.config):
        consola.print(
            f"  {e['entorno']} {e['nombre']}: [bold]{e['estado']}[/] · {e['ultimo_evento'] or '—'}"
        )


def _meraki(ctx: Contexto) -> None:
    explicar(
        "Estado de Meraki",
        "Licencia, equipos y consumo de la API de la última hora (solo lectura).",
        "La licencia vence y los equipos están en el DC de AFP UNO: hay que vigilarlos a "
        "distancia. El consumo muestra si alguna aplicación satura el límite de la org (M7).",
        "GET /organizations/{id}/licenses/overview · GET /organizations/{id}/devices/statuses · "
        "GET /organizations/{id}/apiRequests/overview",
    )
    mk = inicio.meraki_estado(ctx.config)
    consola.print(
        mk
        if "error" in mk
        else f"  licencia: {mk['licencia']} · equipos online: "
        f"{sum(e['estado'] == 'online' for e in mk['equipos'])}/{len(mk['equipos'])} · "
        f"API última hora: {mk['api_1h']['total']} solicitudes, {mk['api_1h']['429']} con 429 "
        "(límite de la org: 10/s compartidas)"
    )


def _preparar_ec2(ctx: Contexto, que: str) -> bool | None:
    """Si la EC2 del entorno está apagada, ofrece parcial, encender o volver.

    Returns:
        True = con la EC2 · False = parcial (sin SSM) · None = volver al menú.
    """
    estado = preauditoria.estado_ec2(ctx)
    if estado == "running":
        return True
    encender = (
        "[dim]e: no disponible en PRD (el lab no se enciende desde la consola: se acuerda con "
        "el equipo).[/]\n"
        if ctx.es_prd
        else f"[bold]e[/]: encender {ctx.ec2['nombre']} y esperar a SSM (consume créditos; "
        "apágala al terminar).\n"
    )
    consola.print(
        Panel(
            f"La EC2 de {ctx.entorno} ([bold]{ctx.ec2['nombre']}[/]) está [bold]{estado}[/]. "
            "SSM solo llega a una instancia encendida.\n"
            f"[bold]p[/]: {que} parcial (AWS y Meraki); lo del lab queda ⚪ no verificable, "
            "sin contar como falla.\n" + encender + "[bold]v[/]: volver al menú.",
            title="EC2 no disponible",
            border_style="yellow",
        )
    )
    opciones = ["p", "v"] if ctx.es_prd else ["p", "e", "v"]
    eleccion = Prompt.ask("¿Qué hago?", choices=opciones, default="p")
    if eleccion == "v":
        return None
    if eleccion == "p":
        return False
    if not confirmar(
        Riesgo.COMPARTIDO,
        f"encender {ctx.ec2['nombre']} ({ctx.ec2['id']})",
        ctx,
        reversion=f"aws ec2 stop-instances --instance-ids {ctx.ec2['id']} (o en el cierre)",
    ):
        return None
    if preauditoria.encender_y_esperar(ctx):
        registrar(f"encendida {ctx.ec2['nombre']}", ctx, "ok")
        return True
    consola.print(f"Sigo con {que} parcial (AWS y Meraki).")
    return False


def _preauditoria(ctx: Contexto) -> None:
    explicar(
        "Pre-auditoría de infraestructura",
        "Evalúa el catálogo de controles (línea base + normas) contra el entorno, AWS y Meraki.",
        "Mide las brechas antes de corregir o de fotografiar la SoT; la matriz es evidencia.",
        "aws ssm send-command (lectura) · aws ec2/iam/cloudtrail describe · GET Meraki",
    )
    con_ec2 = _preparar_ec2(ctx, "pre-auditoría")
    if con_ec2 is None:
        return
    filas = preauditoria.ejecutar_preauditoria(ctx, con_ec2=con_ec2)
    ruta = preauditoria.mostrar_y_guardar(filas, ctx)
    preauditoria.guardar_completa(filas, ctx.entorno)
    registrar(f"pre-auditoría ({preauditoria.totales(filas)})", ctx, str(ruta))


def _linea_base(ctx: Contexto) -> None:
    consola.print(
        Panel(
            "[bold]l[/]: lab de la EC2 (firewalls, FRR, syslog, secretos y dashboard).\n"
            "[bold]m[/]: Meraki, sitio AFP UNO (VLAN, firewall L3/L7, alertas, puertos y L2).\n"
            "[bold]v[/]: volver al menú.",
            title="¿Dónde cargo la línea base?",
            border_style="blue",
        )
    )
    eleccion = Prompt.ask("¿Dónde?", choices=["l", "m", "v"], default="l")
    if eleccion == "m":
        _linea_base_meraki(ctx)
    elif eleccion == "l":
        _linea_base_lab(ctx)


def _linea_base_meraki(ctx: Contexto) -> None:
    explicar(
        "Línea base Meraki (sitio AFP UNO)",
        "Compara el equipo real con el estado deseado (linea_base_meraki.yaml) y aplica solo "
        "las brechas, por etapa, con respaldo, vigilancia de 4 minutos y reversión automática.",
        "Declarar la línea base y aplicar solo lo que falta evita repetir cambios y deja "
        "evidencia; si ya cumple, se pasa directo a la auditoría (opción 7).",
        "GET y PUT/POST /networks/{id}/appliance/... · /devices/{serial}/switch/ports/{id}",
    )
    key = meraki_key()
    if not key:
        consola.print("[red]No existe la variable MERAKI_API_KEY.[/]")
        return
    mk = ctx.config["meraki"]
    lb = meraki_lb.cargar()
    titulos = {e: d["titulo"] for e, d in lb["etapas"].items()}
    cliente = meraki_lb.Cliente(key)
    consola.print("Tomando la foto de Meraki (solo lectura)…")
    foto = meraki_lb.foto(cliente, mk["red_id"], mk["org_id"])
    pendientes = meraki_lb.brechas(foto, lb)
    if not pendientes:
        consola.print("[green]Meraki cumple la línea base: no hay nada que cargar.[/]")
        registrar("línea base Meraki: cumple", ctx, "")
        if Prompt.ask("¿Paso a la auditoría formal?", choices=["s", "n"], default="s") == "s":
            _auditoria(ctx)
        return
    meraki_lb.mostrar_plan(pendientes, titulos)
    etapas = sorted({c.etapa for c in pendientes})
    previa = meraki_lb.ultima_reversion()
    opciones = etapas + (["r"] if previa else []) + ["v"]
    consola.print(
        "Etapas con brechas: "
        + " · ".join(
            f"[bold]{e}[/] {titulos[e]} (riesgo {lb['etapas'][e]['riesgo']})" for e in etapas
        )
        + (f"\n[bold]r[/]: revertir la última carga ({previa.parent.name})" if previa else "")
    )
    eleccion = Prompt.ask("¿Qué aplico? (una etapa por vez)", choices=opciones, default="v")
    if eleccion == "v":
        return
    if eleccion == "r":
        assert previa is not None
        if confirmar(Riesgo.COMPARTIDO, f"revertir {previa.parent.name} en Meraki", ctx):
            ops = json.loads(previa.read_text(encoding="utf-8"))
            errores = meraki_lb.revertir_cambios(cliente, ops)
            consola.print("[green]Revertido.[/]" if not errores else f"[red]Errores:[/] {errores}")
            registrar(f"línea base Meraki revertida ({previa.parent.name})", ctx, str(errores))
        return
    cambios = [c for c in pendientes if c.etapa == eleccion]
    carpeta = meraki_lb.carpeta_nueva(eleccion)
    meraki_lb.guardar(carpeta, "foto_antes.json", foto)
    consola.print(
        "[bold red]Meraki no tiene QA:[/] es el sitio real que comparten QA y PRD; "
        "cada cambio se aplica al instante."
    )
    if not confirmar(
        Riesgo.COMPARTIDO,
        f"aplicar la etapa {eleccion} en Meraki ({len(cambios)} cambios)",
        ctx,
        reversion=f"automática si un equipo se cae; manual con r ({carpeta / 'reversion.json'})",
    ):
        return

    def reconsultar() -> list[meraki_lb.Cambio]:
        nueva = meraki_lb.foto(cliente, mk["red_id"], mk["org_id"])
        return meraki_lb.brechas(nueva, lb, [eleccion])

    res = meraki_lb.aplicar(cliente, cambios, carpeta, mk["org_id"], reconsultar=reconsultar)
    if res.error or res.caidos:
        motivo = res.error or f"equipos fuera de línea: {', '.join(res.caidos)}"
        estado = "revertido" if res.revertido else "[bold red]REVERSIÓN INCOMPLETA[/]"
        consola.print(f"[red]Falló la etapa {eleccion} ({motivo}). Estado: {estado}.[/]")
        registrar(f"línea base Meraki {eleccion} FALLÓ", ctx, f"{motivo} · {estado}")
        return
    despues = meraki_lb.foto(cliente, mk["red_id"], mk["org_id"])
    meraki_lb.guardar(carpeta, "foto_despues.json", despues)
    quedan = meraki_lb.brechas(despues, lb)
    consola.print(
        f"[green]Etapa {eleccion} aplicada:[/] {len(res.aplicados)} cambios · "
        f"brechas restantes: {len(quedan)} · respaldo y reversión en {carpeta}"
    )
    registrar(f"línea base Meraki {eleccion} ({len(res.aplicados)} cambios)", ctx, str(carpeta))
    consola.print(
        "[yellow]Siguiente: actualizar la SoT de QA (rama qa/sot) con el nuevo estado de Meraki; "
        "se acuerda y se hace con Claude Code.[/]"
    )


def _linea_base_lab(ctx: Contexto) -> None:
    explicar(
        "Carga de línea base de políticas",
        "Mide los controles, corrige en el lab los que fallan reaplicando la SoT de la topología "
        "(con respaldo y reversión) y vuelve a medir. Siempre genera el paquete de cambio para "
        "PRD.",
        "La línea base se puede perder (reinicios, cambios a mano); corregirla con el mismo "
        "procedimiento cada vez evita errores y deja evidencia. Desde el paso QA→PRD (01/11) "
        "también se aplica en PRD, solo con la palabra PRD.",
        "aws ssm send-command: iptables-restore · sysctl -p · frr-reload.py · syslogd -R",
    )
    con_ec2 = _preparar_ec2(ctx, "medición")
    if con_ec2 is None:
        return
    filas = preauditoria.ejecutar_preauditoria(ctx, con_ec2=con_ec2)
    consola.print(f"[bold]Antes:[/] {preauditoria.totales(filas)}")
    items = linea_base.plan(filas)
    aplicado: dict[str, dict[str, str]] = {}
    if not items:
        consola.print("[green]Todos los controles verificados cumplen: nada que cargar.[/]")
    else:
        linea_base.mostrar_plan(items)
        scripts = linea_base.scripts_para(items, ctx.config["meraki"]["red_id"])
        if not scripts:
            consola.print("No hay correcciones automáticas: todas son manuales (ver el paquete).")
        elif not con_ec2:
            consola.print("[yellow]Sin la EC2 encendida no se aplica nada en el lab.[/]")
        elif confirmar(
            Riesgo.COMPARTIDO,
            f"cargar en {ctx.entorno}: " + ", ".join(linea_base.TITULOS[g] for g in scripts),
            ctx,
            reversion="cada carga deja /root/rollback-lb-<grupo>-<fecha>.sh en la EC2",
        ):
            for grupo, script in scripts.items():
                consola.print(f"Cargando: {linea_base.TITULOS[grupo]}…")
                estado, salida, errores = preauditoria.ssm_ejecutar(
                    ctx, script, comentario=f"R4 carga linea base {ctx.entorno} ({grupo})"
                )
                res = linea_base.leer_resultado(salida)
                for linea in salida.splitlines():
                    if linea.startswith("  "):
                        consola.print(linea)
                if estado == "Success":
                    aplicado[grupo] = res
                    consola.print(f"[green]OK[/] · reversión: {res.get('REVERSION', '—')}")
                    registrar(f"línea base {grupo}", ctx, res.get("REVERSION", ""))
                else:
                    falta = f" (falta {res['FALTA']})" if "FALTA" in res else ""
                    consola.print(f"[red]Falló {grupo}{falta}:[/] {errores.strip()[-300:]}")
                    registrar(f"línea base {grupo} FALLÓ", ctx, errores.strip()[-200:])
            if aplicado:
                consola.print("Verificando después de la carga…")
                despues = preauditoria.ejecutar_preauditoria(ctx, con_ec2=True)
                antes_ids = {i["id"] for i in items}
                for f in despues:
                    if f["id"] in antes_ids:
                        marca = "[green]✅ corregido[/]" if f["cumple"] else "[red]❌ sigue[/]"
                        consola.print(f"  {f['id']} {f['control']}: {marca} · {f['evidencia']}")
                consola.print(f"[bold]Después:[/] {preauditoria.totales(despues)}")
                filas = despues
    if preauditoria.guardar_completa(filas, ctx.entorno) is None:
        previa = preauditoria.ultima_completa(ctx.entorno)
        if previa is None:
            consola.print(
                "[yellow]Medición parcial y sin medición completa previa: el paquete y los "
                "borradores se generan cuando la EC2 esté encendida.[/]"
            )
            registrar("carga de línea base (parcial, sin paquete)", ctx, "")
            return
        filas, fecha = previa
        consola.print(
            f"[yellow]Medición parcial: el paquete y los borradores usan la última medición "
            f"completa ({fecha}).[/]"
        )
    ruta = linea_base.paquete_prd(filas, ctx, aplicado)
    consola.print(f"[green]Paquete de cambio para PRD:[/] {ruta}")
    for b in linea_base.borradores_por_rol(filas):
        consola.print(f"  Borrador para el equipo (sin publicar): {b.name}")
    consola.print(
        "[yellow]Los borradores se revisan contigo en Claude Code (/mensaje) antes de subirlos. "
        "En PRD no se aplica nada desde la consola.[/]"
    )
    registrar("carga de línea base", ctx, str(ruta))


def _auditoria(ctx: Contexto) -> None:
    explicar(
        "Auditoría formal y mensajes de corrección",
        "Corre la auditoría completa (EC2, AWS, Meraki y GitHub, solo lectura), la compara con "
        "la corrida anterior y deja un borrador de mensaje por responsable, fuera de Git.",
        "Es la evidencia formal del informe; la comparación muestra qué se corrigió. Los "
        "mensajes se revisan contigo antes de publicarlos (la consola no publica nada).",
        "python 07_Pruebas/Auditoria_Seguridad/auditoria.py --entorno QA "
        "--meraki-org Net_EnforcerDuoc_2",
    )
    if ctx.es_prd and Prompt.ask("Auditar PRD (solo lectura). Escribe PRD") != "PRD":
        return
    con_ec2 = _preparar_ec2(ctx, "auditoría")
    if con_ec2 is None:
        return
    if con_ec2:
        preauditoria.esperar_lab(ctx)
    carpeta = auditoria_formal.correr(ctx, con_ec2)
    if carpeta is None:
        return
    problema = auditoria_formal.verificar_org(carpeta, ctx.config["meraki"]["org_id"])
    if problema:
        consola.print(f"[bold red]Meraki: {problema}. Revisa antes de usar este informe.[/]")
    else:
        mk = auditoria_formal.datos_meraki_ok(carpeta)
        consola.print(f"[green]Meraki auditado:[/] org {mk['org']} · red {mk['red']}")
    ahora = auditoria_formal.leer_fallas(carpeta)
    anterior = auditoria_formal.corrida_anterior(carpeta, ctx.entorno)
    comunes = auditoria_formal.componentes_auditados(carpeta) & (
        auditoria_formal.componentes_auditados(anterior) if anterior else set()
    )
    comp = auditoria_formal.comparar(
        auditoria_formal.solo(auditoria_formal.leer_fallas(anterior), comunes) if anterior else {},
        auditoria_formal.solo(ahora, comunes),
    )
    consola.print(
        f"Corrida anterior: {anterior.name if anterior else 'ninguna'} · componentes comparados: "
        f"{', '.join(sorted(comunes)) or 'ninguno'} (los demás no tienen corrida anterior)"
    )
    auditoria_formal.mostrar_comparacion(comp, ahora)
    resumen = auditoria_formal.resumen_md(carpeta, anterior, comp, ahora)
    consola.print(f"Informe: {carpeta / 'informe.html'} (para WhatsApp: imprímelo a PDF)")
    consola.print(f"Comparación: {resumen}")
    for b in auditoria_formal.borradores(carpeta):
        consola.print(f"  Borrador: {b.name}")
    consola.print(
        "[yellow]Los borradores no se publican desde aquí: revísalos con Claude Code (/mensaje), "
        "sin IP reales ni detalle explotable, antes de subirlos al buzón.[/]"
    )
    registrar(f"auditoría formal ({auditoria_formal.resumen_corto(ahora)})", ctx, str(carpeta))


def _drift(ctx: Contexto) -> None:
    explicar(
        "Pruebas de drift con reversión (QA o PRD)",
        "Inyecta cambios controlados del catálogo (BGP, OSPF, VRRP, firewalls, L2 y Meraki), "
        "espera a verlos en el NOC, los revierte y mide el tiempo de detección y de restauración. "
        "Los controles negativos verifican que no haya falsos positivos.",
        "Es la evidencia de que NetEnforcer detecta cambios no autorizados (métricas del sprint "
        "y del informe). Todo cambio tiene respaldo y reversión antes de inyectarse.",
        "aws ssm send-command (docker exec … ; netenforcer pipeline ; GET /api/devices) · "
        "PUT Dashboard API Meraki",
    )
    if ctx.es_prd:
        consola.print(
            "[bold yellow]PRD:[/] el lab canónico (fase D del paso QA→PRD). Cada inyección se "
            "confirma escribiendo PRD y se revierte al final del escenario."
        )
    if _preparar_ec2(ctx, "pruebas de drift") is not True:
        consola.print(
            f"[yellow]Se necesita la EC2 de {ctx.entorno} encendida (el NOC y el pipeline viven "
            "ahí).[/]"
        )
        return
    catalogo = drift.cargar()
    t = Table(title="Catálogo de pruebas de drift")
    for col in ("ID", "Equipo", "Escenario", "Esperado", "Referencia"):
        t.add_column(col)
    for e in catalogo:
        t.add_row(e["id"], e["equipo"], e["titulo"], e["esperado"], e.get("referencia", ""))
    consola.print(t)
    consola.print(
        "Elige: [bold]lab[/] (todos los del lab) · [bold]meraki[/] · [bold]neg[/] (controles "
        "negativos) · [bold]todo[/] · o IDs separados por coma (p. ej. QA-FW-01,NEG-02)"
    )
    pedido = Prompt.ask("¿Qué corro?", default="v").strip()
    if pedido.lower() == "v":
        return
    grupos = {
        "lab": [e for e in catalogo if e["tipo"] != "meraki"],
        "meraki": [e for e in catalogo if e["tipo"] == "meraki"],
        "neg": [e for e in catalogo if e["esperado"] == "sync"],
        "todo": catalogo,
    }
    ids = {x.strip().upper() for x in pedido.split(",")}
    elegidos = grupos.get(pedido.lower()) or [e for e in catalogo if e["id"].upper() in ids]
    if not elegidos:
        consola.print("[red]No reconocí ningún escenario.[/]")
        return
    forzar = (
        Prompt.ask(
            "Modo: [bold]f[/] fuerza el pipeline (demo, segundos) · [bold]c[/] espera al cron "
            "(métrica real, hasta 5 min)",
            choices=["f", "c"],
            default="f",
        )
        == "f"
    )
    demo = Prompt.ask(
        "¿Pausa para mirar el NOC antes de revertir?", choices=["s", "n"], default="n"
    )
    hay_meraki = any(e["tipo"] == "meraki" for e in elegidos)
    if not confirmar(
        Riesgo.COMPARTIDO,
        f"inyectar {len(elegidos)} escenarios de drift en {ctx.entorno}"
        + (" y en Meraki (sitio real)" if hay_meraki else ""),
        ctx,
        reversion="automática al final de cada escenario; en la EC2 queda "
        "/root/drift/<id>-<fecha>/revertir.sh",
    ):
        return
    cliente = None
    if hay_meraki:
        key = meraki_key()
        if not key:
            consola.print("[red]No existe MERAKI_API_KEY: se omiten los escenarios Meraki.[/]")
            elegidos = [e for e in elegidos if e["tipo"] != "meraki"]
        else:
            cliente = meraki_lb.Cliente(key)

    def ssm(script: str, intentos: int) -> tuple[str, str, str]:
        return preauditoria.ssm_ejecutar(ctx, script, intentos, f"R4 prueba de drift {ctx.entorno}")

    def pausa(r: drift.Resultado) -> None:
        consola.print(f"  NOC: [bold]{r.obtenido or '—'}[/] en {r.deteccion_s} s")
        if demo == "s":
            consola.input("  [cyan]Míralo en el NOC; Enter para revertir…[/]")

    resultados = []
    for e in elegidos:
        consola.print(f"[bold]{e['id']}[/] {e['equipo']}: {e['titulo']}")
        if e["tipo"] == "meraki":
            assert cliente is not None
            r = drift.correr_meraki(e, cliente, ctx.config["meraki"]["red_id"], ssm, pausa, forzar)
        else:
            r = drift.correr_lab(e, ssm, pausa, forzar)
        color = "green" if r.veredicto.startswith("OK") else "red"
        consola.print(
            f"  [{color}]{r.veredicto}[/] · restaurado: {'sí' if r.restaurado else 'NO'}"
            f" ({r.restauracion_s} s)" + (f" · {r.error}" if r.error else "")
        )
        resultados.append(r)
        registrar(f"drift {e['id']}: {r.veredicto}", ctx, r.carpeta)
    carpeta = drift.guardar(resultados, "pipeline forzado" if forzar else "cron (5 min)")
    m = drift.metricas(resultados)
    consola.print(
        f"[bold]Resumen:[/] detectados {m['detectados']} · falsos positivos "
        f"{m['falsos_positivos']} · restaurados {m['restaurados']} · detección promedio "
        f"{m['deteccion_prom_s']} s · restauración promedio {m['restauracion_prom_s']} s"
    )
    consola.print(f"Resultados: {carpeta / 'resumen.md'}")
    if any(not r.restaurado for r in resultados):
        consola.print(
            "[bold red]Hay escenarios sin restaurar:[/] revisa su carpeta en /root/drift/ "
            "(revertir.sh) o el respaldo Meraki antes de seguir."
        )


def _cierre(ctx: Contexto) -> None:
    explicar(
        "Cierre de sesión",
        "Muestra lo pendiente en Git, ofrece apagar las EC2 encendidas y completa la nota de "
        "sesión con el resumen y el estado final de las EC2.",
        "Que ningún avance se pierda y que no queden EC2 gastando créditos (vencen el 2/12).",
        "git status · git rev-list · aws ec2 stop-instances",
    )
    g = cierre.git_pendiente(ctx.config)
    cierre.mostrar_git(g)
    final: dict[str, str] = {}
    if ctx.arn:
        ec2 = inicio.ec2_estado(ctx.config)
        for e in ec2:
            consola.print(f"  {e['nombre']}: [bold]{e['estado']}[/] · {e['ultimo_evento'] or '—'}")
        final = cierre.ofrecer_apagado(ctx, ec2)
    else:
        consola.print("[yellow]Sin sesión AWS: no se revisan ni apagan las EC2.[/]")
    acciones = cierre.acciones_de_hoy()
    lineas = [
        f"{datetime.now():%H:%M} cierre (consola R4): Git {len(g['cambios'])} sin commit, "
        f"{g['sin_subir']} sin subir, {g['adelante_de_main']} adelante de main; "
        f"{len(acciones)} acciones registradas hoy en la consola."
    ]
    ruta, _ = inicio.anotar(
        lineas, ec2_final=cierre.linea_ec2(final, ctx.config) if final else None
    )
    consola.print(f"[green]Nota de sesión actualizada:[/] {ruta}")
    consola.print(
        Panel(
            "1. En Claude Code: [cyan]/cierre[/] (actualiza el tablero y el glosario: solo Claude "
            "Code los escribe).\n"
            "2. En claude.ai: [cyan]actualiza tu memoria[/].\n"
            "3. Respaldo en Git: [cyan]/pr[/] en Claude Code (la opción 8 sigue bloqueada).",
            title="Para terminar",
            border_style="cyan",
        )
    )
    registrar("cierre de sesión", ctx, str(ruta))


A4_ESCENARIOS = ("QA-L2-01", "QA-MRK-03")  # Rollback L2 y L7 desde el NOC como operador


def _ip_publica(ctx: Contexto) -> str:
    cfg = ctx.config
    _, out = ejecutar(
        [
            "aws", "ec2", "describe-instances", "--instance-ids", ctx.ec2["id"],
            "--query", "Reservations[0].Instances[0].PublicIpAddress", "--output", "text",
            "--profile", cfg["perfil_aws"], "--region", cfg["region"],
        ],
        timeout=60,
    )  # fmt: skip
    return out.strip() if out.strip() not in ("", "None") else ""


def _a4(ctx: Contexto) -> Callable[[dict[str, roles.Noc]], list[dict]]:
    """Inyecta drift L2 y L7; en la pausa, el operador de prueba aplica el Rollback del NOC."""
    catalogo = {e["id"]: e for e in drift.cargar()}

    def correr(sesiones: dict[str, roles.Noc]) -> list[dict]:
        salida: list[dict] = []
        key = meraki_key()
        cliente = meraki_lb.Cliente(key) if key else None

        def ssm(script: str, intentos: int) -> tuple[str, str, str]:
            return preauditoria.ssm_ejecutar(ctx, script, intentos, f"R4 A4 {ctx.entorno}")

        for eid in A4_ESCENARIOS:
            e = catalogo[eid]

            def pausa(r: drift.Resultado, e: dict = e) -> None:
                if r.obtenido == "drift":
                    res = roles.rollback_como(
                        sesiones["operador"],
                        e["equipo"],
                        f"Prueba A4 de R4 ({e['id']}) como operador",
                    )
                    salida.append({**res, "escenario": e["id"]})
                else:
                    salida.append(
                        {"escenario": e["id"], "equipo": e["equipo"], "ok": False,
                         "detalle": f"el NOC no mostró drift ({r.obtenido or '—'})"}
                    )  # fmt: skip

            consola.print(f"[bold]{eid}[/] {e['equipo']}: {e['titulo']}")
            if e["tipo"] == "meraki":
                if cliente is None:
                    salida.append({"escenario": eid, "equipo": e["equipo"], "ok": False,
                                   "detalle": "sin MERAKI_API_KEY"})  # fmt: skip
                    continue
                r = drift.correr_meraki(e, cliente, ctx.config["meraki"]["red_id"], ssm, pausa)
            else:
                r = drift.correr_lab(e, ssm, pausa)
            consola.print(f"  {r.veredicto} · restaurado: {'sí' if r.restaurado else 'NO'}")
        return salida

    return correr


def _roles(ctx: Contexto) -> None:
    explicar(
        "Prueba de roles del NOC (DSH-01 y A4)",
        "Con tu cuenta de administrador crea gio.lector, gio.auditor y gio.operador, registra su "
        "MFA, prueba qué puede hacer cada rol y las elimina al terminar. Opcional: A4, el Rollback "
        "L2 y L7 desde el NOC como operador (drift controlado con reversión).",
        "NCG 278 D.5 a) pide menor privilegio y D.5 b) más de un factor: no basta con que la API "
        "rechace sin sesión, hay que probar que cada rol hace solo lo suyo.",
        "POST /api/auth/login · POST/DELETE /api/users · matriz de permisos · POST …/rollback",
    )
    if _preparar_ec2(ctx, "la prueba de roles") is not True:
        consola.print(
            f"[yellow]Se necesita la EC2 de {ctx.entorno} encendida (ahí vive el NOC).[/]"
        )
        return
    ip = _ip_publica(ctx)
    if not ip:
        consola.print("[red]La EC2 no tiene IP pública: no se llega al NOC.[/]")
        return
    verificar = (
        Prompt.ask(
            "¿El certificado del NOC es de una CA real? (s = verificarlo · n = autofirmado de QA)",
            choices=["s", "n"],
            default="n" if not ctx.es_prd else "s",
        )
        == "s"
    )
    if not verificar:
        import urllib3

        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        consola.print("[yellow]Certificado autofirmado: el canal va cifrado pero sin verificar.[/]")
    admin = Prompt.ask("Tu usuario administrador del NOC", default="giovanni")
    clave = Prompt.ask("Tu clave del NOC (no se muestra ni se guarda)", password=True)
    otp = Prompt.ask("Tu código MFA de 6 dígitos (de la app)")
    hacer_a4 = (
        Prompt.ask(
            "¿Incluir A4 (Rollback L2 y L7 como operador; cambia el lab y el MX unos minutos)?",
            choices=["s", "n"],
            default="n",
        )
        == "s"
    )
    if not confirmar(
        Riesgo.COMPARTIDO,
        f"crear y eliminar 3 cuentas de prueba en el NOC de {ctx.entorno}"
        + (" y correr A4 (QA-L2-01 y QA-MRK-03)" if hacer_a4 else ""),
        ctx,
        reversion="las cuentas se eliminan al terminar; A4 revierte cada drift al final",
    ):
        return
    inf = roles.prueba(
        f"https://{ip}", verificar, admin, clave, otp, durante=_a4(ctx) if hacer_a4 else None
    )
    del clave, otp
    t = Table(title=f"Roles del NOC · {ctx.entorno}")
    for c in ("Rol", "Acción", "Esperado", "HTTP", ""):
        t.add_column(c)
    for f in inf.filas:
        t.add_row(f["rol"], f["accion"], f["esperado"], str(f["codigo"]), "✅" if f["ok"] else "❌")
    consola.print(t)
    for a in inf.a4:
        consola.print(
            f"A4 {a.get('escenario', '')} {a['equipo']}: {'✅' if a['ok'] else '❌'} {a['detalle']}"
        )
    for o in inf.observaciones:
        consola.print(f"[yellow]Observación:[/] {o}")
    if inf.error:
        consola.print(f"[red]Error:[/] {inf.error}")
    consola.print(
        f"Cuentas creadas: {len(inf.creadas)} · eliminadas: {len(inf.eliminadas)}"
        + ("" if inf.limpio else " · [bold red]revisa a mano en el NOC[/]")
    )
    ruta = roles.guardar(inf, ctx.entorno)
    consola.print(f"[green]Informe:[/] {ruta}")
    registrar(
        f"prueba de roles del NOC ({len(inf.fallas)} fallas, A4 {len(inf.a4)})", ctx, str(ruta)
    )


MENU: list[Opcion] = [
    Opcion(
        "1",
        "Inicio de sesión (Git, mensajes, EC2, Meraki, tablero y nota)",
        Riesgo.LECTURA,
        _inicio,
        aws="opcional",
    ),
    Opcion("2", "Estado de las EC2", Riesgo.LECTURA, _ec2, aws="requerido"),
    Opcion("3", "Estado de Meraki", Riesgo.LECTURA, _meraki),
    Opcion(
        "4",
        "Pre-auditoría de infraestructura (matriz de cumplimiento)",
        Riesgo.LECTURA,
        _preauditoria,
        aws="requerido",
    ),
    Opcion(
        "5",
        "Carga de línea base de políticas (lab QA o Meraki; paquete para PRD)",
        Riesgo.COMPARTIDO,
        _linea_base,
        aws="requerido",
    ),
    Opcion(
        "6",
        "Pruebas de drift con reversión (QA y Meraki; se ven en el NOC)",
        Riesgo.COMPARTIDO,
        _drift,
        aws="requerido",
    ),
    Opcion(
        "7",
        "Auditoría formal y mensajes de corrección",
        Riesgo.LECTURA,
        _auditoria,
        aws="requerido",
    ),
    Opcion(
        "8",
        "Respaldo en Git: commit, push y PR",
        Riesgo.COMPARTIDO,
        None,
        bloqueo="🔒 bloqueada hasta validar las opciones 5, 7 y 9 (mientras: /pr en Claude Code)",
    ),
    Opcion("9", "Cierre de sesión (Git, EC2 y nota)", Riesgo.COMPARTIDO, _cierre, aws="opcional"),
    Opcion(
        "10",
        "Prueba de roles del NOC (DSH-01) y Rollback como operador (A4)",
        Riesgo.COMPARTIDO,
        _roles,
        aws="requerido",
    ),
]


def _contexto(entorno: str | None) -> Contexto:
    cfg = cargar_config()
    ctx = Contexto(entorno or elegir_entorno(), cfg)
    verificar_rama(cfg)
    ctx.arn = asegurar_sesion_aws(cfg)
    if ctx.arn:
        consola.print(
            f"[green]Identidad AWS verificada:[/] {ctx.arn} · entorno [bold]{ctx.entorno}[/]"
        )
    else:
        consola.print(f"[yellow]Sin sesión AWS[/] · entorno [bold]{ctx.entorno}[/]")
    return ctx


def _dibujar_menu(ctx: Contexto) -> None:
    aws = "AWS ok" if ctx.arn else "[yellow]sin sesión AWS[/]"
    t = Table(title=f"Consola R4 · entorno {ctx.entorno} · {aws}", show_header=False)
    for o in MENU:
        if o.accion:
            t.add_row(o.clave, o.titulo, o.riesgo.value)
        elif o.bloqueo:
            t.add_row(f"[dim]{o.clave}[/]", f"[dim]{o.titulo} · {o.bloqueo}[/]", "")
    t.add_row("E", "Cambiar de entorno (QA/PRD)", "")
    t.add_row("0", "Salir", "")
    consola.print(t)
    pronto = [f"{o.clave} {o.titulo}" for o in MENU if not o.accion and not o.bloqueo]
    if pronto:
        consola.print("[dim]Hoja de ruta (próximamente): " + " · ".join(pronto) + "[/]")


def _correr(opcion: Opcion, ctx: Contexto) -> None:
    """Corre una opción sin que un error o una sesión vencida cierren la consola."""
    assert opcion.accion is not None
    if opcion.aws:
        ctx.arn = asegurar_sesion_aws(ctx.config)
        if not ctx.arn and opcion.aws == "requerido":
            consola.print("[yellow]Esta opción necesita AWS: reconecta y vuelve a elegirla.[/]")
            return
    try:
        opcion.accion(ctx)
    except SesionAwsVencida:
        ctx.arn = None
        consola.print("[yellow]La sesión AWS venció durante la opción: vuelve a elegirla.[/]")
    except KeyboardInterrupt:
        consola.print("\n[yellow]Opción interrumpida.[/]")
    except Exception as exc:  # noqa: BLE001 — la consola nunca se cae por una opción
        consola.print(f"[bold red]Error en la opción {opcion.clave}:[/] {exc}")
        registrar(f"error en opción {opcion.clave}", ctx, str(exc))


def menu(ctx: Contexto) -> None:
    while True:
        _dibujar_menu(ctx)
        eleccion = consola.input("Opción: ").strip().upper()
        if eleccion == "0":
            return
        if eleccion == "E":
            ctx.entorno = elegir_entorno(ctx.entorno)
            continue
        opcion = next((o for o in MENU if o.clave == eleccion), None)
        if opcion is None:
            consola.print("[red]Opción inválida.[/]")
            continue
        if opcion.accion is None:
            consola.print(
                f"[yellow]{opcion.bloqueo or 'Esta opción llega en una etapa siguiente.'}[/]"
            )
        else:
            _correr(opcion, ctx)
        consola.input("[dim]Enter para volver al menú…[/]")


@click.group(invoke_without_command=True)
@click.option(
    "--entorno", type=click.Choice(["QA", "PRD"]), default=None, help="Omite la pregunta inicial."
)
@click.pass_context
def cli(click_ctx: click.Context, entorno: str | None) -> None:
    """Consola R4 de NetEnforcer."""
    try:
        click_ctx.obj = _contexto(entorno) if click_ctx.invoked_subcommand is None else entorno
    except GuardaError as exc:
        consola.print(f"[bold red]Guarda:[/] {exc}")
        sys.exit(2)
    if click_ctx.invoked_subcommand is None:
        menu(click_ctx.obj)


@cli.command("inicio")
@click.option("--json", "como_json", is_flag=True, help="Salida JSON (para Claude o scripts).")
@click.option("--sin-fetch", is_flag=True, help="No consulta GitHub (más rápido).")
@click.pass_obj
def cmd_inicio(entorno: str | None, como_json: bool, sin_fetch: bool) -> None:
    """Inicio de sesión de solo lectura."""
    ctx = Contexto(entorno or "QA", cargar_config())
    try:  # sin menú no se puede preguntar: si la sesión venció, se informa en el resultado
        ctx.arn = verificar_identidad_aws(ctx.config)
    except SesionAwsVencida:
        ctx.arn = None
    datos = inicio.resumen(ctx, traer=not sin_fetch)
    if como_json:
        click.echo(inicio.como_json(datos))
    else:
        inicio.mostrar(datos)
    registrar("inicio de sesión (subcomando)", ctx, "ok")


@cli.command("ec2")
@click.option("--json", "como_json", is_flag=True)
def cmd_ec2(como_json: bool) -> None:
    """Estado de las dos EC2."""
    filas = inicio.ec2_estado(cargar_config())
    click.echo(
        inicio.como_json(filas)
        if como_json
        else "\n".join(
            f"{e['entorno']} {e['nombre']}: {e['estado']} · {e['ultimo_evento'] or '—'}"
            for e in filas
        )
    )


@cli.command("preauditoria")
@click.option("--json", "como_json", is_flag=True, help="Salida JSON de la matriz.")
@click.pass_obj
def cmd_preauditoria(entorno: str | None, como_json: bool) -> None:
    """Pre-auditoría de infraestructura (solo lectura)."""
    ctx = Contexto(entorno or "QA", cargar_config())
    # sin menú no se enciende nada: con la EC2 apagada, la pre-auditoría es parcial
    filas = preauditoria.ejecutar_preauditoria(
        ctx, con_ec2=preauditoria.estado_ec2(ctx) == "running"
    )
    if como_json:
        click.echo(inicio.como_json(filas))
    else:
        preauditoria.mostrar_y_guardar(filas, ctx)
    registrar("pre-auditoría (subcomando)", ctx, preauditoria.totales(filas))


@cli.command("meraki")
@click.option("--json", "como_json", is_flag=True)
def cmd_meraki(como_json: bool) -> None:
    """Licencia y equipos de Meraki (solo lectura)."""
    mk = inicio.meraki_estado(cargar_config())
    click.echo(inicio.como_json(mk))


if __name__ == "__main__":
    cli()
