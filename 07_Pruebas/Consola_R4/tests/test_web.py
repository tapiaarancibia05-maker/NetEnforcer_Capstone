"""Consola web: seguridad (llave, host, origen), doble confirmación, tareas y validaciones."""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from consola_r4 import nucleo
from consola_r4.nucleo import GuardaError, Riesgo
from web import acciones, seguridad, tareas
from web.seguridad import Confirmaciones, Plan
from web.tareas import Tarea
from web.servidor import crear_app

PUERTO = 8765
LLAVE = "llave-de-prueba"
CONFIG = {
    "perfil_aws": "r4-giovanni",
    "usuario_iam": "Giovanni",
    "region": "us-east-1",
    "rama": "r4/giovanni",
    "buzon": "09_Planificacion/Mensajes_Equipo/Giovanni_R4.md",
    "ec2": {"QA": {"nombre": "sandbox", "id": "i-qa"}, "PRD": {"nombre": "lab", "id": "i-prd"}},
    "meraki": {"org_id": "1", "red_id": "L_1", "org_nombre": "o", "red_nombre": "r"},
    "radius": {"usuario": "giovanni", "parametro": "/netenforcer/radius/giovanni"},
}


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setattr(acciones, "_rama", lambda s: "r4/giovanni")
    app = crear_app(acciones.Sesion(dict(CONFIG)), LLAVE, PUERTO)
    return TestClient(app, base_url=f"http://127.0.0.1:{PUERTO}")


def _con_llave(cliente):
    cliente.cookies.set(seguridad.COOKIE, LLAVE)
    return cliente


def _plan_falso(palabra_riesgo=Riesgo.COMPARTIDO, entorno="QA", resultado="hecho"):
    return Plan(
        "falso", "Plan falso", palabra_riesgo, entorno, ["paso"], "nada", lambda t: resultado
    )


# ------------------------------------------------------------------ seguridad


def test_api_sin_llave_responde_401(cliente):
    r = cliente.get("/api/sesion")
    assert r.status_code == 401


def test_host_ajeno_responde_400(cliente):
    _con_llave(cliente)
    r = cliente.get("/api/sesion", headers={"host": "evil.example:8765"})
    assert r.status_code == 400


def test_origen_ajeno_en_post_responde_403(cliente):
    _con_llave(cliente)
    r = cliente.post("/api/sesion/aws", headers={"origin": "http://evil.example"})
    assert r.status_code == 403


def test_url_con_llave_deja_cookie_y_redirige(cliente):
    r = cliente.get(f"/?t={LLAVE}", follow_redirects=False)
    assert r.status_code == 303
    assert seguridad.COOKIE in r.headers["set-cookie"]
    assert "httponly" in r.headers["set-cookie"].lower()
    assert "samesite=strict" in r.headers["set-cookie"].lower()


def test_llave_incorrecta_no_entra(cliente):
    assert cliente.get("/?t=otra", follow_redirects=False).status_code == 401
    assert cliente.get("/").status_code == 401


def test_pagina_con_llave_y_cabeceras_de_seguridad(cliente):
    _con_llave(cliente)
    r = cliente.get("/")
    assert r.status_code == 200 and "Consola R4" in r.text
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"


def test_sesion_entrega_didactica_sin_secretos(cliente, monkeypatch):
    monkeypatch.setattr(acciones, "meraki_key", lambda: "SECRETO-NO-DEBE-SALIR")
    d = _con_llave(cliente).get("/api/sesion").json()
    assert d["entorno"] == "QA" and d["meraki_key"] is True
    assert "drift" in d["opciones"] and "SSID" in d["glosario"]
    assert "SECRETO-NO-DEBE-SALIR" not in str(d)


def test_cambiar_a_prd_exige_escribir_prd(cliente):
    _con_llave(cliente)
    assert cliente.post("/api/sesion/entorno", json={"entorno": "PRD"}).status_code == 403
    r = cliente.post("/api/sesion/entorno", json={"entorno": "PRD", "palabra": "PRD"})
    assert r.status_code == 200 and r.json()["entorno"] == "PRD"


def _cliente_sin_confirmar() -> TestClient:
    sesion = acciones.Sesion(dict(CONFIG), entorno="PRD", confirmado=False)
    c = TestClient(crear_app(sesion, LLAVE, PUERTO), base_url=f"http://127.0.0.1:{PUERTO}")
    return _con_llave(c)


def test_arranca_en_prd_sin_confirmar_y_no_corre_nada():
    c = _cliente_sin_confirmar()
    d = c.get("/api/sesion").json()
    assert d["entorno"] == "PRD" and d["entorno_confirmado"] is False
    for ruta in ("/api/tareas/inicio", "/api/planes/ssid", "/api/planes/ejecutar"):
        r = c.post(ruta, json={"numero": 0, "activar": True, "codigo": "x"})
        assert r.status_code == 403 and "confirma el entorno" in r.json()["error"]


def test_al_arrancar_se_escribe_prd_o_qa():
    c = _cliente_sin_confirmar()
    # QA también se escribe al arrancar (sin palabra no se confirma)
    assert c.post("/api/sesion/entorno", json={"entorno": "QA"}).status_code == 403
    assert (
        c.post("/api/sesion/entorno", json={"entorno": "QA", "palabra": "PRD"}).status_code == 403
    )
    r = c.post("/api/sesion/entorno", json={"entorno": "QA", "palabra": "QA"})
    assert r.status_code == 200 and r.json()["entorno"] == "QA" and r.json()["entorno_confirmado"]
    # ya confirmado, el cambio vuelve a la regla de siempre: PRD con palabra
    assert c.post("/api/sesion/entorno", json={"entorno": "PRD"}).status_code == 403
    r = c.post("/api/sesion/entorno", json={"entorno": "PRD", "palabra": "PRD"})
    assert r.status_code == 200 and r.json()["entorno"] == "PRD"


def test_archivo_fuera_de_las_carpetas_permitidas(cliente):
    _con_llave(cliente)
    assert (
        cliente.get("/api/archivo", params={"tipo": "auditoria", "ruta": "../../.env"}).status_code
        == 403
    )
    assert cliente.get("/api/archivo", params={"tipo": "otro", "ruta": "x.md"}).status_code == 409


def test_tapar_ip_publicas_mantiene_privadas_y_firmware():
    # 203.0.113.0/24 es de documentación (RFC 5737): nunca una IP real del sitio en el repo.
    texto = "WAN 203.0.113.45 gw 192.168.1.1 AP 10.40.40.50 firmware MX 26.1.7.1 y 8.8.8.8"
    salida = seguridad.tapar_ip_publicas(texto)
    assert "203.0.x.x" in salida and "8.8.x.x" in salida
    assert "192.168.1.1" in salida and "10.40.40.50" in salida and "MX 26.1.7.1" in salida


# ------------------------------------------------------------------ doble confirmación


def test_palabras_por_riesgo_y_entorno():
    assert seguridad.palabra_requerida(Riesgo.LOCAL, "QA") == "SI"
    assert seguridad.palabra_requerida(Riesgo.COMPARTIDO, "QA") == "CONFIRMO"
    assert seguridad.palabra_requerida(Riesgo.COMPARTIDO, "MERAKI") == "CONFIRMO"
    assert seguridad.palabra_requerida(Riesgo.COMPARTIDO, "PRD") == "PRD"
    assert _plan_falso(Riesgo.LECTURA).palabra == ""
    assert (
        Plan("a", "b", Riesgo.LECTURA, "PRD", [], "", lambda t: 1, palabra_fija="PRD").palabra
        == "PRD"
    )


def test_codigo_de_plan_sirve_una_sola_vez():
    c = Confirmaciones()
    plan = c.registrar(_plan_falso())
    assert c.consumir(plan.codigo, "CONFIRMO") is plan
    with pytest.raises(PermissionError, match="no existe"):
        c.consumir(plan.codigo, "CONFIRMO")


def test_palabra_incorrecta_descarta_el_plan():
    c = Confirmaciones()
    plan = c.registrar(_plan_falso(entorno="PRD"))
    with pytest.raises(PermissionError, match="PRD"):
        c.consumir(plan.codigo, "CONFIRMO")
    with pytest.raises(PermissionError, match="no existe"):
        c.consumir(plan.codigo, "PRD")


def test_plan_vence():
    ahora = [1000.0]
    c = Confirmaciones(reloj=lambda: ahora[0])
    plan = c.registrar(_plan_falso())
    plan.creado = 1000.0
    ahora[0] += seguridad.VIGENCIA_PLAN_S + 1
    with pytest.raises(PermissionError, match="venció"):
        c.consumir(plan.codigo, "CONFIRMO")


def test_flujo_plan_y_ejecucion_por_la_api(cliente, monkeypatch):
    _con_llave(cliente)
    monkeypatch.setattr(acciones, "plan_ssid", lambda s, n, a: _plan_falso(resultado={"ssid": n}))
    plan = cliente.post("/api/planes/ssid", json={"numero": 0, "activar": True}).json()
    assert plan["palabra"] == "CONFIRMO" and plan["resumen"] == ["paso"]
    mala = cliente.post("/api/planes/ejecutar", json={"codigo": plan["codigo"], "palabra": "si"})
    assert mala.status_code == 403
    plan = cliente.post("/api/planes/ssid", json={"numero": 0, "activar": True}).json()
    t = cliente.post(
        "/api/planes/ejecutar", json={"codigo": plan["codigo"], "palabra": "CONFIRMO"}
    ).json()
    final = tareas.esperar(tareas.TAREAS[t["id"]])
    assert final.estado == "ok" and final.resultado == {"ssid": 0}


def test_guarda_se_muestra_como_409(cliente, monkeypatch):
    _con_llave(cliente)

    def bloquea(*_):
        raise GuardaError("PRD no se enciende desde la consola")

    monkeypatch.setattr(acciones, "plan_ec2", bloquea)
    r = cliente.post("/api/planes/ec2", json={"entorno": "PRD", "accion": "encender"})
    assert r.status_code == 409 and "PRD" in r.json()["error"]


# ------------------------------------------------------------------ tareas


def test_tarea_registra_pasos_y_captura_la_consola_rich():
    def trabajo(t):
        t.paso("a", "Paso A")
        nucleo.consola.print("línea impresa por un módulo")
        t.paso("a", "Paso A", "ok", "listo")
        return 42

    t = tareas.esperar(tareas.lanzar("prueba", "Prueba", trabajo))
    assert t.estado == "ok" and t.resultado == 42
    assert t.pasos == [{"clave": "a", "texto": "Paso A", "estado": "ok", "detalle": "listo"}]
    logs = [e["linea"] for e in t._eventos if e["tipo"] == "log"]
    assert "línea impresa por un módulo" in logs
    assert nucleo.consola.file is not None and not isinstance(
        nucleo.consola.file, tareas._SalidaTarea
    )


def test_tarea_con_error_queda_en_falla_y_cierra_pasos():
    def falla(t):
        t.paso("x", "X")
        raise RuntimeError("se cayó")

    t = tareas.esperar(tareas.lanzar("falla", "Falla", falla))
    assert t.estado == "falla" and "se cayó" in t.error and t.pasos[0]["estado"] == "falla"


def test_pausa_y_continuar():
    def con_pausa(t):
        t.pausa("Mira el NOC")
        return "siguió"

    t = tareas.lanzar("pausa", "Pausa", con_pausa)
    limite = time.time() + 5
    while not t.esperando and time.time() < limite:
        time.sleep(0.02)
    assert t.esperando == "Mira el NOC"
    t.continuar()
    assert tareas.esperar(t).resultado == "siguió"


def test_cancelar_detiene_en_el_siguiente_paso():
    def larga(t):
        t.pausa("espera")
        t.paso("despues", "No debería llegar")

    t = tareas.lanzar("cancelar", "Cancelar", larga)
    limite = time.time() + 5
    while not t.esperando and time.time() < limite:
        time.sleep(0.02)
    t.cancelar()
    assert tareas.esperar(t).estado == "cancelada"
    assert not any(p["clave"] == "despues" for p in t.pasos)


def test_sse_entrega_los_eventos_y_termina():
    t = tareas.esperar(tareas.lanzar("sse", "SSE", lambda t: t.paso("p", "P", "ok")))
    texto = "".join(tareas.sse(t))
    assert '"tipo": "paso"' in texto and '"tipo": "fin"' in texto


# ------------------------------------------------------------------ Git


@pytest.mark.parametrize(
    "mensaje",
    ["docs: mensaje al equipo", "feat(consola): consola web", "fix(auditoria)!: corrige MRK-09"],
)
def test_mensaje_convencional_valido(mensaje):
    acciones.validar_mensaje_commit(mensaje)


@pytest.mark.parametrize(
    "mensaje, motivo",
    [
        ("actualizo cosas", "Conventional"),
        ("docs: algo\n\nCo-authored-by: Claude <noreply@anthropic.com>", "IA"),
        ("feat: x\n\nGenerated with Claude Code", "IA"),
        ("docs: " + "x" * 120, "100"),
    ],
)
def test_mensaje_invalido(mensaje, motivo):
    with pytest.raises(GuardaError, match=motivo):
        acciones.validar_mensaje_commit(mensaje)


def test_commit_no_se_prepara_en_main(monkeypatch):
    monkeypatch.setattr(acciones, "_rama", lambda s: "main")
    with pytest.raises(GuardaError, match="main"):
        acciones.plan_commit(acciones.Sesion(dict(CONFIG)), ["a.py"], "docs: x")


def test_commit_rechaza_archivos_sensibles_y_ajenos(monkeypatch):
    monkeypatch.setattr(acciones, "_rama", lambda s: "r4/giovanni")
    monkeypatch.setattr(
        acciones, "estado_git", lambda s: {"cambios": [{"ruta": ".env"}, {"ruta": "a.py"}]}
    )
    sesion = acciones.Sesion(dict(CONFIG))
    with pytest.raises(GuardaError, match="sensibles"):
        acciones.plan_commit(sesion, [".env"], "chore: x")
    with pytest.raises(GuardaError, match="lista de cambios"):
        acciones.plan_commit(sesion, ["otro.py"], "chore: x")


def test_ec2_prd_no_se_toca_desde_la_consola(monkeypatch):
    sesion = acciones.Sesion(dict(CONFIG))
    sesion.arn = "arn:aws:iam::1:user/Giovanni"
    with pytest.raises(GuardaError, match="PRD"):
        acciones.plan_ec2(sesion, "PRD", "apagar")


def _sesion_drift(monkeypatch, entorno: str) -> acciones.Sesion:
    sesion = acciones.Sesion(dict(CONFIG))
    sesion.entorno = entorno
    monkeypatch.setattr(sesion, "requiere_aws", lambda: None)
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "running")
    return sesion


def test_drift_en_prd_pide_escribir_prd(monkeypatch):
    plan = acciones.plan_drift(_sesion_drift(monkeypatch, "PRD"), ["DRIFT-FWA-FW-01"], True, False)
    assert plan.palabra == "PRD" and "PRD" in plan.titulo


def test_drift_noc_deja_fuera_solo_lo_que_el_rollback_no_restaura(monkeypatch):
    """Antes se rechazaba el plan entero; ahora se quitan solos, con su motivo (05/11)."""
    sesion = _sesion_drift(monkeypatch, "QA")
    plan = acciones.plan_drift(
        sesion, ["DRIFT-FWA-FW-01", "DRIFT-AP1-MRK-05", "NEG-R1-01"], True, False, noc=True
    )
    assert plan.titulo.startswith("Inyectar 1 escenarios")
    assert any("DRIFT-AP1-MRK-05, NEG-R1-01" in x and "Quedan fuera" in x for x in plan.resumen)
    assert any("Dejar para el NOC" in x for x in plan.resumen)
    with pytest.raises(GuardaError, match="Ninguno"):
        acciones.plan_drift(sesion, ["NEG-R1-01"], True, False, noc=True)


def test_drift_acumular_deja_uno_por_equipo_sin_error(monkeypatch):
    sesion = _sesion_drift(monkeypatch, "QA")
    plan = acciones.plan_drift(
        sesion, ["DRIFT-R1-BGP-01", "DRIFT-FWA-FW-01"], True, False, noc=True, esperar=False
    )
    assert "acumulados" in plan.titulo
    assert any("sin esperar" in x for x in plan.resumen)
    assert not any("mismo equipo" in x for x in plan.resumen)
    plan = acciones.plan_drift(
        sesion,
        ["DRIFT-R1-BGP-01", "DRIFT-R1-BGP-02", "DRIFT-FWA-FW-01"],
        True,
        False,
        noc=True,
        esperar=False,
    )
    assert any("mismo equipo" in x and "DRIFT-R1-BGP-02" in x for x in plan.resumen)
    assert not any(x.startswith("DRIFT-R1-BGP-02 ·") for x in plan.resumen)


def test_filtrar_para_noc_con_todo_y_acumular():
    """«Todo» + «No esperar al NOC»: quedan 9 del lab y uno por equipo Meraki (MX y MS)."""
    from consola_r4 import drift

    elegidos, fuera = acciones.filtrar_para_noc(drift.cargar(), noc=True, acumular=True)
    objetivos = [drift.objetivo_lote(e) for e in elegidos]
    assert len(objetivos) == len(set(objetivos))
    assert {"meraki-mx", "meraki-ms", "r1", "fwa", "sw-transito-aaa"} <= set(objetivos)
    assert all(e["esperado"] == "drift" for e in elegidos) and len(fuera) == 2


def test_drift_sin_noc_ignora_esperar(monkeypatch):
    plan = acciones.plan_drift(
        _sesion_drift(monkeypatch, "QA"), ["DRIFT-FWA-FW-01"], True, False, noc=False, esperar=False
    )
    assert "acumulados" not in plan.titulo


def test_preparar_grabacion_rechaza_si_hay_pendientes(monkeypatch):
    sesion = _sesion_drift(monkeypatch, "PRD")
    monkeypatch.setattr(
        acciones.drift, "listar_pendientes", lambda: [{"id": "DRIFT-FWA-FW-01", "entorno": "PRD"}]
    )
    with pytest.raises(GuardaError, match="Pendientes"):
        acciones.plan_preparar_grabacion(sesion, 30)


def test_preparar_grabacion_no_apura_el_motor_si_hay_drift(monkeypatch):
    sesion = _sesion_drift(monkeypatch, "QA")
    monkeypatch.setattr(acciones.drift, "listar_pendientes", lambda: [])
    llamados: list[str] = []

    def ciclo_falso(t, s, clave, texto, script):
        llamados.append(clave)
        return {"drift": ["r1"], "equipos": 20} if clave == "limpio" else {"demo": True}

    monkeypatch.setattr(acciones, "_ciclo_ssm", ciclo_falso)
    plan = acciones.plan_preparar_grabacion(sesion, 30)
    with pytest.raises(RuntimeError, match="r1"):
        plan.ejecutar(Tarea("t", "t"))
    assert llamados == ["limpio"]  # el modo demo no se activó


def test_preparar_grabacion_limpio_activa_el_modo_demo(monkeypatch):
    sesion = _sesion_drift(monkeypatch, "QA")
    monkeypatch.setattr(acciones.drift, "listar_pendientes", lambda: [])
    monkeypatch.setattr(acciones, "registrar", lambda *a, **k: None)
    monkeypatch.setattr(
        acciones,
        "_ciclo_ssm",
        lambda t, s, clave, texto, script: (
            {"drift": [], "equipos": 20, "segundos": 9}
            if clave == "limpio"
            else {"demo": True, "vuelve": "17:30"}
        ),
    )
    plan = acciones.plan_preparar_grabacion(sesion, 15)
    assert plan.palabra == "CONFIRMO"
    assert plan.ejecutar(Tarea("t", "t")) == {"equipos": 20, "vuelve": "17:30", "minutos": 15}


def _git_falso(atras, nuevos, cambios):
    return {
        "rama_actual": "r4/giovanni",
        "rama_atras_de_main": atras,
        "commits_nuevos_main": nuevos,
        "cambios_sin_commit": cambios,
        "mensajes_en_commits_nuevos": [],
    }


def test_poner_al_dia_avisa_al_dia_aunque_haya_cambios_sin_commit(monkeypatch):
    sesion = acciones.Sesion(dict(CONFIG))
    monkeypatch.setattr(acciones.inicio, "git_estado", lambda c, traer: _git_falso("0", [], ["x"]))
    with pytest.raises(GuardaError, match=f"^{acciones.AL_DIA}"):
        acciones.plan_poner_al_dia(sesion, True)


def test_poner_al_dia_con_commits_nuevos_pide_commit_antes(monkeypatch):
    sesion = acciones.Sesion(dict(CONFIG))
    git = _git_falso("2", [{"hash": "a"}], ["x"])
    monkeypatch.setattr(acciones.inicio, "git_estado", lambda c, traer: git)
    with pytest.raises(GuardaError, match="cambios sin commit"):
        acciones.plan_poner_al_dia(sesion, True)


def test_catalogo_marca_lo_que_resuelve_el_noc():
    filas = {f["id"]: f for f in acciones.catalogo_drift()}
    assert (
        filas["DRIFT-FWA-FW-01"]["noc"]
        and filas["DRIFT-MX-MRK-01"]["noc"]
        and not filas["DRIFT-AP1-MRK-05"]["noc"]
    )


# ------------------------------------------------------------------ página


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js no instalado")
def test_app_js_sin_errores_de_sintaxis():
    js = Path(__file__).resolve().parents[1] / "web" / "static" / "app.js"
    r = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr


def test_drift_por_defecto_entra_con_login_radius(monkeypatch):
    plan = acciones.plan_drift(_sesion_drift(monkeypatch, "QA"), ["DRIFT-FWA-FW-01"], True, False)
    assert any("login RADIUS como «giovanni»" in x for x in plan.resumen)


def test_drift_plataforma_queda_marcado_sin_usuario(monkeypatch):
    plan = acciones.plan_drift(
        _sesion_drift(monkeypatch, "QA"), ["DRIFT-FWA-FW-01"], True, False, acceso_modo="plataforma"
    )
    assert any("SIN usuario en el NOC" in x for x in plan.resumen)


def test_drift_sin_usuario_radius_en_config_explica_que_falta(monkeypatch):
    sesion = _sesion_drift(monkeypatch, "QA")
    sesion.config = {k: v for k, v in sesion.config.items() if k != "radius"}
    with pytest.raises(GuardaError, match="Falta tu usuario RADIUS"):
        acciones.plan_drift(sesion, ["DRIFT-FWA-FW-01"], True, False)
    # Solo Meraki no necesita RADIUS (va por la API key personal).
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: object())
    plan = acciones.plan_drift(sesion, ["DRIFT-MS-MRK-06"], True, False)
    assert any("change log de Meraki" in x for x in plan.resumen)


def test_drift_con_cron_avisa_la_duracion(monkeypatch):
    ids = ["DRIFT-R1-BGP-01", "DRIFT-R2-OSPF-01", "DRIFT-R3-OSPF-02", "DRIFT-FWA-FW-01"]
    plan = acciones.plan_drift(_sesion_drift(monkeypatch, "QA"), ids, False, False)
    assert any("hasta ~40 min" in x and "Es largo" in x for x in plan.resumen)


def test_catalogo_marca_los_escenarios_lentos():
    filas = {f["id"]: f for f in acciones.catalogo_drift()}
    assert filas["DRIFT-AP1-MRK-05"]["lento"] and filas["DRIFT-AP1-MRK-05"]["minutos"] == 15
    assert not filas["DRIFT-MS-MRK-06"]["lento"] and filas["DRIFT-MS-MRK-06"]["noc"]


def test_probar_acceso_radius(monkeypatch):
    sesion = _sesion_drift(monkeypatch, "QA")
    monkeypatch.setattr(acciones, "_exigir_ec2_encendida", lambda s: None)
    scripts: list[str] = []

    def ssm(ctx, script, *a):
        scripts.append(script)
        return "Success", "ACCESO=RADIUS giovanni\nAUTH=ok\n", ""

    monkeypatch.setattr(acciones.preauditoria, "ssm_ejecutar", ssm)
    r = acciones.tarea_drift_acceso(tareas.Tarea("x", "x"), sesion)
    assert r["ok"] and "ne-acceso r1 --check" in scripts[0]
    monkeypatch.setattr(
        acciones.preauditoria,
        "ssm_ejecutar",
        lambda *a: ("Success", "NO_INYECTADO=login RADIUS rechazado para giovanni\n", ""),
    )
    r = acciones.tarea_drift_acceso(tareas.Tarea("x", "x"), sesion)
    assert not r["ok"] and "rechazado" in r["motivo"]


def test_pestana_de_un_arranque_anterior_recibe_el_aviso_de_reinicio(cliente):
    cliente.cookies.set(seguridad.COOKIE, "llave-de-otro-arranque")
    r = cliente.get("/api/sesion")
    assert r.status_code == 401 and r.json()["reiniciada"] is True
    assert "se reinició" in r.json()["error"]
    cliente.cookies.clear()
    r = cliente.get("/api/sesion")
    assert r.status_code == 401 and r.json()["reiniciada"] is False
