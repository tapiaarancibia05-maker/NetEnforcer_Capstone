"""Servidor local de la consola web R4 (FastAPI, solo en 127.0.0.1).

Rutas: la página (/), su estado (/api/sesion, /api/estado/*), las tareas de lectura
(/api/tareas/<nombre>), los planes que cambian algo (/api/planes/<nombre>) y su confirmación
(/api/planes/ejecutar). Ver `seguridad.py` para la llave de sesión y la doble confirmación.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from consola_r4.nucleo import RAIZ, GuardaError, aws_login, registrar

from . import acciones, didactica, seguridad, tareas
from .seguridad import Confirmaciones, Plan

ESTATICOS = Path(__file__).resolve().parent / "static"
# Archivos de resultados que la página puede abrir (todos fuera de Git).
CARPETAS_LECTURA = {
    "auditoria": RAIZ / "Local_NoGit" / "auditoria_resultados",
    "preauditoria": RAIZ / "Local_NoGit" / "R4" / "auditoria",
    "drift": RAIZ / "Local_NoGit" / "R4" / "drift_resultados",
    "borradores": RAIZ / "Local_NoGit" / "R4" / "borradores",
}
EXTENSIONES = {".html", ".md", ".json", ".csv", ".pdf"}


def _no_duplicar(nombre: str) -> None:
    """Una misma acción no se lanza dos veces mientras la anterior está en fila o corriendo."""
    previa = tareas.en_curso(nombre)
    if previa is not None:
        estado = "en fila" if previa.estado == "pendiente" else "corriendo"
        raise GuardaError(
            f"«{previa.titulo}» ya está {estado} (desde las {previa.inicio}): espera a que termine."
        )


def _cuerpo(datos: dict[str, Any], clave: str, tipo: type, defecto: Any = None) -> Any:
    valor = datos.get(clave, defecto)
    if valor is None:
        raise GuardaError(f"Falta el dato «{clave}».")
    if tipo is bool:
        return bool(valor)
    if tipo is int:
        return int(valor)
    if tipo is list:
        return [str(x) for x in valor]
    return str(valor)


def crear_app(sesion: acciones.Sesion, llave: str, puerto: int) -> FastAPI:
    app = FastAPI(title="Consola R4", docs_url=None, redoc_url=None, openapi_url=None)
    confirmaciones = Confirmaciones()

    def _entorno_confirmado() -> None:
        """Nada corre hasta que Giovanni escriba PRD o QA al arrancar la consola."""
        if not sesion.entorno_confirmado:
            raise PermissionError("Primero confirma el entorno de trabajo: escribe PRD o QA.")

    @app.middleware("http")
    async def guardas(request: Request, siguiente: Callable) -> Response:
        if not seguridad.host_permitido(request.headers.get("host"), puerto):
            return JSONResponse({"error": "Host no permitido."}, status_code=400)
        if request.method != "GET" and not seguridad.origen_permitido(
            request.headers.get("origin"), puerto
        ):
            return JSONResponse({"error": "Origen no permitido."}, status_code=403)
        ruta = request.url.path
        if ruta.startswith("/api/") and not seguridad.llave_valida(
            request.cookies.get(seguridad.COOKIE), llave
        ):
            # Con una cookie de otra llave, esta pestaña es de un arranque anterior de la consola.
            reiniciada = bool(request.cookies.get(seguridad.COOKIE))
            return JSONResponse(
                {
                    "error": (
                        "La consola se reinició: cierra esta pestaña y usa la nueva."
                        if reiniciada
                        else "Sin llave de sesión: abre la consola con r4_web.py."
                    ),
                    "reiniciada": reiniciada,
                },
                status_code=401,
            )
        respuesta: Response = await siguiente(request)
        respuesta.headers["Cache-Control"] = "no-store"
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; frame-ancestors 'none'"
        )
        return respuesta

    @app.exception_handler(GuardaError)
    async def _guarda(_: Request, exc: GuardaError) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=409)

    @app.exception_handler(PermissionError)
    async def _permiso(_: Request, exc: PermissionError) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=403)

    @app.exception_handler(RuntimeError)
    async def _runtime(_: Request, exc: RuntimeError) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=502)

    # ------------------------------------------------------------------ página

    @app.get("/", response_class=HTMLResponse)
    def pagina(request: Request, t: str | None = None) -> Response:
        if t is not None:
            if not seguridad.llave_valida(t, llave):
                return HTMLResponse("Llave inválida: vuelve a abrir la consola.", status_code=401)
            r = RedirectResponse("/", status_code=303)
            r.set_cookie(seguridad.COOKIE, llave, httponly=True, samesite="strict")
            return r
        if not seguridad.llave_valida(request.cookies.get(seguridad.COOKIE), llave):
            return HTMLResponse(
                "Esta consola se abre desde <code>python 07_Pruebas/Consola_R4/r4_web.py</code>.",
                status_code=401,
            )
        return FileResponse(ESTATICOS / "index.html")

    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")

    # ------------------------------------------------------------------ sesión y estado

    @app.get("/api/sesion")
    def api_sesion() -> dict[str, Any]:
        return {
            **acciones.estado_sesion(sesion),
            "opciones": didactica.OPCIONES,
            "glosario": didactica.GLOSARIO,
        }

    @app.post("/api/sesion/entorno")
    async def api_entorno(request: Request) -> dict[str, Any]:
        datos = await request.json()
        entorno = _cuerpo(datos, "entorno", str)
        if entorno not in ("QA", "PRD"):
            raise GuardaError("Entorno inválido.")
        palabra = str(datos.get("palabra", "")).strip()
        if entorno == "PRD" and palabra != "PRD":
            raise PermissionError("PRD es el Laboratorio Productivo: escribe PRD para confirmar.")
        if not sesion.entorno_confirmado and palabra != entorno:
            raise PermissionError(f"Escribe {entorno} para confirmar el entorno de trabajo.")
        primera = not sesion.entorno_confirmado
        sesion.entorno = entorno
        sesion.entorno_confirmado = True
        accion = "confirmado al arrancar" if primera else "(web)"
        registrar(f"entorno {entorno} {accion}", sesion.ctx, "ok")
        return acciones.estado_sesion(sesion)

    @app.post("/api/sesion/aws")
    def api_aws() -> dict[str, Any]:
        return sesion.verificar_aws()

    @app.post("/api/sesion/aws/login")
    def api_aws_login() -> dict[str, Any]:
        def login(t: tareas.Tarea) -> dict[str, Any]:
            t.paso(
                "login", "aws login (se abre el navegador: completa el inicio de sesión y el MFA)"
            )
            code = aws_login(sesion.config)
            t.paso("login", "aws login", "ok" if code == 0 else "falla")
            return sesion.verificar_aws()

        return tareas.lanzar("aws_login", "Iniciar sesión AWS", login).vista()

    @app.get("/api/estado/ec2")
    def api_ec2() -> list[dict[str, Any]]:
        return acciones.estado_ec2(sesion)

    @app.get("/api/estado/meraki")
    def api_meraki() -> dict[str, Any]:
        return acciones.estado_meraki(sesion)

    @app.get("/api/estado/git")
    def api_git() -> dict[str, Any]:
        return acciones.estado_git(sesion)

    @app.get("/api/git/diff")
    def api_diff(ruta: str) -> dict[str, str]:
        return {"ruta": ruta, "diff": acciones.diff_archivo(ruta)}

    @app.get("/api/drift/pendientes")
    def api_pendientes() -> list[dict[str, Any]]:
        return acciones.pendientes_drift(sesion)

    @app.get("/api/drift/catalogo")
    def api_catalogo() -> list[dict[str, Any]]:
        return acciones.catalogo_drift()

    @app.post("/api/drift/ping-vivo")
    def api_ping_vivo() -> dict[str, Any]:
        # Solo lectura (un ping por segundo); abre una ventana local con la sesión de SSM.
        return acciones.abrir_ping_vivo(sesion)

    @app.get("/api/auditoria/ultima")
    def api_ultima() -> dict[str, Any]:
        return acciones.ultima_auditoria(sesion) or {}

    @app.get("/api/auditoria/pdf")
    def api_pdf(carpeta: str) -> Response:
        pdf = acciones.pdf_auditoria(carpeta)
        return FileResponse(pdf, media_type="application/pdf", filename=f"auditoria_{carpeta}.pdf")

    @app.get("/api/historial")
    def api_historial() -> dict[str, Any]:
        return acciones.estado_historial()

    @app.get("/api/archivo")
    def api_archivo(tipo: str, ruta: str) -> Response:
        base = CARPETAS_LECTURA.get(tipo)
        if base is None:
            raise GuardaError("Tipo de archivo no permitido.")
        destino = (base / ruta).resolve()
        if base.resolve() not in destino.parents or destino.suffix not in EXTENSIONES:
            raise PermissionError("Ruta no permitida.")
        if not destino.is_file():
            raise GuardaError("El archivo no existe.")
        return FileResponse(destino)

    # ------------------------------------------------------------------ tareas de lectura

    lecturas: dict[str, tuple[str, Callable[[tareas.Tarea, dict[str, Any]], Any]]] = {
        "inicio": (
            "Inicio de sesión",
            lambda t, d: acciones.tarea_inicio(t, sesion, bool(d.get("traer", True))),
        ),
        "preauditoria": (
            "Pre-auditoría",
            lambda t, d: acciones.tarea_preauditoria(t, sesion, bool(d.get("con_ec2"))),
        ),
        "lb_meraki_foto": (
            "Línea base Meraki: brechas",
            lambda t, d: acciones.tarea_lb_meraki_foto(t, sesion),
        ),
        "lb_lab_medir": (
            "Línea base del lab: medición",
            lambda t, d: acciones.tarea_lb_lab_medir(t, sesion, bool(d.get("con_ec2"))),
        ),
        "auditoria": (
            "Auditoría formal",
            lambda t, d: acciones.tarea_auditoria(t, sesion, bool(d.get("con_ec2"))),
        ),
        "revisiones": ("Revisiones de la CI", lambda t, d: acciones.tarea_revisiones(t, sesion)),
        "cierre_estado": ("Cierre: estado", lambda t, d: acciones.tarea_cierre_estado(t, sesion)),
        "cierre_nota": (
            "Cierre: nota de sesión",
            lambda t, d: acciones.tarea_cierre_nota(t, sesion),
        ),
        "ciclo_estado": (
            "Ciclo del pipeline: estado",
            lambda t, d: acciones.tarea_ciclo_estado(t, sesion),
        ),
        "drift_restos": (
            "Drift: ¿quedó algo de una prueba anterior?",
            lambda t, d: acciones.tarea_drift_restos(t, sesion),
        ),
        "drift_verificar": (
            "Drift abierto: ¿lo resolvió el NOC?",
            lambda t, d: acciones.tarea_drift_verificar(t, sesion, _cuerpo(d, "archivo", str)),
        ),
        "drift_acceso": (
            "Drift: probar mi login RADIUS",
            lambda t, d: acciones.tarea_drift_acceso(t, sesion),
        ),
        "drift_verificar_todos": (
            "Drift abiertos: ¿cuáles resolvió el NOC?",
            lambda t, d: acciones.tarea_drift_verificar_todos(t, sesion),
        ),
    }

    @app.post("/api/tareas/{nombre}")
    async def api_tarea(nombre: str, request: Request) -> dict[str, Any]:
        if nombre not in lecturas:
            raise GuardaError(f"Tarea desconocida: {nombre}")
        _entorno_confirmado()
        datos = await _json_o_vacio(request)
        _no_duplicar(nombre)
        titulo, funcion = lecturas[nombre]
        return tareas.lanzar(nombre, titulo, lambda t: funcion(t, datos)).vista()

    @app.get("/api/tareas")
    def api_activas() -> list[dict[str, Any]]:
        """Tareas en fila o corriendo: al recargar, la página se vuelve a enganchar a ellas."""
        return [t.vista() for t in tareas.activas()]

    @app.get("/api/tareas/{tid}")
    def api_ver_tarea(tid: str) -> dict[str, Any]:
        return _tarea(tid).vista()

    @app.get("/api/tareas/{tid}/eventos")
    def api_eventos(tid: str, request: Request) -> StreamingResponse:
        desde = int(request.headers.get("last-event-id") or 0)
        return StreamingResponse(tareas.sse(_tarea(tid), desde), media_type="text/event-stream")

    @app.post("/api/tareas/{tid}/continuar")
    def api_continuar(tid: str) -> dict[str, Any]:
        _tarea(tid).continuar()
        return {"ok": True}

    @app.post("/api/tareas/{tid}/cancelar")
    def api_cancelar(tid: str) -> dict[str, Any]:
        _tarea(tid).cancelar()
        return {"ok": True}

    # ------------------------------------------------------------------ planes (cambian algo)

    constructores: dict[str, Callable[[dict[str, Any]], Plan]] = {
        "poner_al_dia": lambda d: acciones.plan_poner_al_dia(sesion, bool(d.get("revisados"))),
        "ec2": lambda d: acciones.plan_ec2(
            sesion, _cuerpo(d, "entorno", str), _cuerpo(d, "accion", str)
        ),
        "ssid": lambda d: acciones.plan_ssid(
            sesion, _cuerpo(d, "numero", int), _cuerpo(d, "activar", bool)
        ),
        "lb_meraki": lambda d: acciones.plan_lb_meraki(
            sesion, _cuerpo(d, "etapa", str), _cuerpo(d, "claves", list, []) or None
        ),
        "lb_meraki_revertir": lambda d: acciones.plan_lb_meraki_revertir(sesion),
        "lb_lab": lambda d: acciones.plan_lb_lab(sesion, _cuerpo(d, "grupos", list, []) or None),
        "revertir_cambio": lambda d: acciones.plan_revertir_cambio(sesion, _cuerpo(d, "id", str)),
        "auditoria_prd": lambda d: acciones.plan_auditoria_prd(sesion, bool(d.get("con_ec2"))),
        "commit": lambda d: acciones.plan_commit(
            sesion, _cuerpo(d, "archivos", list), _cuerpo(d, "mensaje", str)
        ),
        "push": lambda d: acciones.plan_push(sesion, bool(d.get("revisados"))),
        "pr": lambda d: acciones.plan_pr(
            sesion,
            _cuerpo(d, "titulo", str),
            _cuerpo(d, "cuerpo", str, ""),
            bool(d.get("revisados")),
        ),
        "merge": lambda d: acciones.plan_merge(
            sesion, _cuerpo(d, "numero", int), bool(d.get("revisados"))
        ),
        "drift": lambda d: acciones.plan_drift(
            sesion,
            _cuerpo(d, "ids", list),
            bool(d.get("forzar", True)),
            bool(d.get("pausar")),
            bool(d.get("noc")),
            bool(d.get("parar", True)),
            not bool(d.get("acumular")),
            _cuerpo(d, "acceso", str, "radius"),
        ),
        "video": lambda d: acciones.plan_video(sesion, _cuerpo(d, "acceso", str, "radius")),
        "drift_lote": lambda d: acciones.plan_drift_lote(sesion),
        "drift_lote_revertir": lambda d: acciones.plan_drift_lote_revertir(sesion),
        "d3": lambda d: acciones.plan_d3(sesion, bool(d.get("isidora"))),
        "drift_revertir": lambda d: acciones.plan_drift_revertir(
            sesion, _cuerpo(d, "archivo", str)
        ),
        "pipeline_ahora": lambda d: acciones.plan_pipeline_ahora(sesion),
        "ciclo_demo": lambda d: acciones.plan_ciclo_demo(sesion, _cuerpo(d, "minutos", int, 30)),
        "ciclo_volver": lambda d: acciones.plan_ciclo_volver(sesion),
        "preparar_grabacion": lambda d: acciones.plan_preparar_grabacion(
            sesion, _cuerpo(d, "minutos", int, 30)
        ),
        "roles": lambda d: acciones.plan_roles(
            sesion,
            _cuerpo(d, "usuario", str),
            _cuerpo(d, "clave", str),
            _cuerpo(d, "otp", str),
            bool(d.get("a4")),
            bool(d.get("verificar_tls")),
        ),
    }

    @app.post("/api/planes/ejecutar")
    async def api_ejecutar(request: Request) -> dict[str, Any]:
        _entorno_confirmado()
        datos = await request.json()
        plan = confirmaciones.consumir(_cuerpo(datos, "codigo", str), str(datos.get("palabra", "")))
        _no_duplicar(plan.accion)
        registrar(f"confirmado: {plan.titulo} (web)", sesion.ctx, plan.palabra)
        return tareas.lanzar(plan.accion, plan.titulo, plan.ejecutar).vista()

    @app.post("/api/planes/{nombre}")
    async def api_plan(nombre: str, request: Request) -> dict[str, Any]:
        if nombre not in constructores:
            raise GuardaError(f"Acción desconocida: {nombre}")
        _entorno_confirmado()
        plan = constructores[nombre](await _json_o_vacio(request))
        _no_duplicar(plan.accion)
        return confirmaciones.registrar(plan).vista()

    return app


async def _json_o_vacio(request: Request) -> dict[str, Any]:
    try:
        datos = await request.json()
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def _tarea(tid: str) -> tareas.Tarea:
    t = tareas.TAREAS.get(tid)
    if t is None:
        raise GuardaError("La tarea no existe (¿se reinició la consola?).")
    return t
