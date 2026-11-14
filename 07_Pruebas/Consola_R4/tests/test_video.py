"""Consola segura para el video: Detener cancela en la EC2, se detiene al primer error, restos,
tareas que sobreviven a recargar la página y escenas del video (incidente del 02/11)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from consola_r4 import drift, preauditoria
from consola_r4.nucleo import Contexto, GuardaError
from web import acciones, tareas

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


# ------------------------------------------------------------------ SSM: Detener y tiempo agotado


def _aws_falso(monkeypatch, estados: list[str]) -> list[list[str]]:
    """Simula la CLI de AWS: send-command da un id; get-command-invocation, los estados dados."""
    llamadas: list[list[str]] = []

    def ejecutar(cmd, timeout=None):
        llamadas.append(cmd)
        if "send-command" in cmd:
            return 0, "cmd-1"
        if "get-command-invocation" in cmd:
            return 0, json.dumps([estados.pop(0) if estados else "InProgress", "", ""])
        return 0, ""

    monkeypatch.setattr(preauditoria, "ejecutar", ejecutar)
    monkeypatch.setattr(preauditoria.time, "sleep", lambda s: None)
    return llamadas


def test_detener_cancela_el_comando_en_la_ec2(monkeypatch):
    llamadas = _aws_falso(monkeypatch, ["InProgress"])
    vueltas = iter([False, True])
    with pytest.raises(preauditoria.SsmDetenido, match="detenida"):
        preauditoria.ssm_ejecutar(Contexto("PRD", CONFIG), "x", 10, "R4 t", lambda: next(vueltas))
    assert any("cancel-command" in c and "cmd-1" in c for c in llamadas)


def test_tiempo_agotado_cancela_el_comando_en_la_ec2(monkeypatch):
    llamadas = _aws_falso(monkeypatch, [])
    with pytest.raises(preauditoria.SsmDetenido, match="tiempo agotado"):
        preauditoria.ssm_ejecutar(Contexto("PRD", CONFIG), "x", 3, "R4 t")
    assert any("cancel-command" in c for c in llamadas)


def test_sin_detener_termina_normal(monkeypatch):
    llamadas = _aws_falso(monkeypatch, ["InProgress", "Success"])
    estado, _, _ = preauditoria.ssm_ejecutar(Contexto("PRD", CONFIG), "x", 10, "R4 t")
    assert estado == "Success" and not any("cancel-command" in c for c in llamadas)


def test_ssm_en_curso_solo_los_de_la_consola(monkeypatch):
    filas = [
        {"id": "a", "comentario": "R4 prueba de drift PRD", "desde": "2026-11-02T20:00:00"},
        {"id": "b", "comentario": "deploy de Cristian", "desde": "2026-11-02T20:01:00"},
    ]
    monkeypatch.setattr(preauditoria, "ejecutar", lambda cmd, timeout=None: (0, json.dumps(filas)))
    assert [f["id"] for f in preauditoria.ssm_en_curso(Contexto("PRD", CONFIG))] == ["a"]


# ------------------------------------------------------------------ escenarios en orden


@pytest.fixture
def sesion(monkeypatch, tmp_path: Path):
    s = acciones.Sesion(dict(CONFIG))
    s.arn = "arn:aws:iam::1:user/Giovanni"
    s.entorno = "PRD"
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "running")
    monkeypatch.setattr(acciones, "registrar", lambda *a, **k: None)
    monkeypatch.setattr(acciones.drift, "guardar", lambda rs, modo, entorno, eventos=None: tmp_path)
    monkeypatch.setattr(acciones.drift, "listar_pendientes", lambda: [])
    return s


def _resultado(e, ok: bool) -> drift.Resultado:
    r = drift.Resultado(e["id"], e["equipo"], e["titulo"], e["esperado"])
    r.obtenido, r.deteccion_s = ("drift", 9) if ok else ("", None)
    r.restaurado, r.restauracion_s = ok, 5
    r.error = "" if ok else "fallo de prueba"
    return r


def test_se_detiene_al_primer_error(sesion, monkeypatch):
    catalogo = {e["id"]: e for e in drift.cargar()}
    elegidos = [
        catalogo["DRIFT-R1-BGP-01"],
        catalogo["DRIFT-FWA-FW-01"],
        catalogo["DRIFT-R1-BGP-02"],
    ]
    corridos: list[str] = []

    def correr_lab(e, ssm, pausa, forzar, noc=False, entorno="QA", esperar=True, acceso=None, **_):
        corridos.append(e["id"])
        return _resultado(e, e["id"] != "DRIFT-FWA-FW-01")

    monkeypatch.setattr(acciones.drift, "correr_lab", correr_lab)
    t = tareas.Tarea("drift", "Drift")
    r = acciones._correr_escenarios(t, sesion, elegidos, True, False, False, True, None)
    assert corridos == ["DRIFT-R1-BGP-01", "DRIFT-FWA-FW-01"]
    assert r["no_corridos"] == ["DRIFT-R1-BGP-02"]
    paso = next(p for p in t.pasos if p["clave"] == "DRIFT-R1-BGP-02")
    assert paso["estado"] == "aviso" and "primer error" in paso["detalle"]


def test_acumular_no_espera_al_noc_y_no_se_detiene(sesion, monkeypatch):
    """Pedido de Isidora (04/11): varios drift abiertos a la vez para resolverlos desde el NOC."""
    catalogo = {e["id"]: e for e in drift.cargar()}
    elegidos = [
        catalogo["DRIFT-R1-BGP-01"],
        catalogo["DRIFT-FWA-FW-01"],
        catalogo["DRIFT-R2-OSPF-01"],
    ]
    vistos: list[tuple[str, bool]] = []

    def correr_lab(e, ssm, pausa, forzar, noc=False, entorno="QA", esperar=True, acceso=None, **_):
        vistos.append((e["id"], esperar))
        r = _resultado(e, True)
        r.restaurado, r.restauracion_s, r.pendiente = False, None, f"{e['id']}.json"
        pausa(r)
        return r

    monkeypatch.setattr(acciones.drift, "correr_lab", correr_lab)
    t = tareas.Tarea("drift", "Drift")
    r = acciones._correr_escenarios(
        t, sesion, elegidos, True, False, True, True, None, esperar=False
    )
    assert vistos == [
        ("DRIFT-R1-BGP-01", False),
        ("DRIFT-FWA-FW-01", False),
        ("DRIFT-R2-OSPF-01", False),
    ]
    assert r["no_corridos"] == [] and r["sin_restaurar"] == []
    assert r["pendientes"] == ["DRIFT-R1-BGP-01", "DRIFT-FWA-FW-01", "DRIFT-R2-OSPF-01"]
    assert all(p["estado"] == "aviso" for p in t.pasos if p["clave"].startswith("QA-"))


def test_noc_esperando_un_pendiente_si_detiene(sesion, monkeypatch):
    """Sin acumular, un drift que no volvió a sync sigue contando como fallo con «parar»."""
    catalogo = {e["id"]: e for e in drift.cargar()}
    elegidos = [catalogo["DRIFT-R1-BGP-01"], catalogo["DRIFT-FWA-FW-01"]]

    def correr_lab(e, *a, **k):
        r = _resultado(e, True)
        r.restaurado, r.pendiente = False, "x.json"
        return r

    monkeypatch.setattr(acciones.drift, "correr_lab", correr_lab)
    t = tareas.Tarea("drift", "Drift")
    r = acciones._correr_escenarios(t, sesion, elegidos, True, False, True, True, None)
    assert r["no_corridos"] == ["DRIFT-FWA-FW-01"]


def test_verificar_todos_cierra_solo_los_que_estan_en_sync(sesion, monkeypatch):
    abiertos = [
        {"archivo": "a.json", "id": "DRIFT-R1-BGP-01", "equipo": "r1", "entorno": "PRD"},
        {"archivo": "b.json", "id": "DRIFT-FWA-FW-01", "equipo": "fwa", "entorno": "PRD"},
        {"archivo": "c.json", "id": "DRIFT-FWB-FW-03", "equipo": "fwb", "entorno": "QA"},
    ]
    monkeypatch.setattr(acciones.drift, "listar_pendientes", lambda: abiertos)
    monkeypatch.setattr(acciones, "_exigir_ec2_encendida", lambda s: None)
    estados = {"r1": "sync", "fwa": "drift"}
    monkeypatch.setattr(
        acciones.preauditoria,
        "ssm_ejecutar",
        lambda ctx, script, *a: (
            "Success",
            "ESTADO=" + next(v for k, v in estados.items() if f'"{k}"' in script),
            "",
        ),
    )
    cerrados: list[str] = []
    monkeypatch.setattr(acciones.drift, "cerrar_pendiente", lambda a, como: cerrados.append(a))
    r = acciones.tarea_drift_verificar_todos(tareas.Tarea("x", "x"), sesion)
    assert r == {"cerrados": ["DRIFT-R1-BGP-01"], "abiertos": ["DRIFT-FWA-FW-01"]}
    assert cerrados == ["a.json"]  # el de QA no se toca desde PRD


def test_sin_parar_corre_todos(sesion, monkeypatch):
    catalogo = {e["id"]: e for e in drift.cargar()}
    elegidos = [catalogo["DRIFT-FWA-FW-01"], catalogo["DRIFT-R1-BGP-01"]]
    monkeypatch.setattr(
        acciones.drift, "correr_lab", lambda e, *a, **k: _resultado(e, e["id"] != "DRIFT-FWA-FW-01")
    )
    t = tareas.Tarea("drift", "Drift")
    r = acciones._correr_escenarios(t, sesion, elegidos, True, False, False, False, None)
    assert r["no_corridos"] == [] and len(r["escenarios"]) == 2


def test_detener_no_corre_los_siguientes(sesion, monkeypatch):
    catalogo = {e["id"]: e for e in drift.cargar()}
    elegidos = [catalogo["DRIFT-R1-BGP-01"], catalogo["DRIFT-FWA-FW-01"]]
    t = tareas.Tarea("drift", "Drift")

    def correr_lab(e, *a, **k):
        t.cancelar()  # la persona pulsa Detener durante el primer escenario
        return _resultado(e, True)

    monkeypatch.setattr(acciones.drift, "correr_lab", correr_lab)
    r = acciones._correr_escenarios(t, sesion, elegidos, True, False, False, True, None)
    assert r["no_corridos"] == ["DRIFT-FWA-FW-01"]
    assert "detenida" in next(p for p in t.pasos if p["clave"] == "DRIFT-FWA-FW-01")["detalle"]


# ------------------------------------------------------------------ restos y modo video


def test_restos_detecta_comandos_vivos_y_drift(sesion, monkeypatch):
    monkeypatch.setattr(
        acciones.preauditoria,
        "ssm_en_curso",
        lambda ctx: [{"id": "a", "comentario": "R4 prueba de drift PRD", "desde": "x" * 19}],
    )
    monkeypatch.setattr(
        acciones,
        "_ciclo_ssm",
        lambda t, s, c, tx, sc: {"drift": ["r1"], "equipos": "14", "demo": False},
    )
    r = acciones._revisar_restos(tareas.Tarea("drift_restos", "Restos"), sesion)
    assert not r["limpio"] and r["drift"] == ["r1"] and len(r["ssm"]) == 1


def test_restos_no_da_por_limpio_si_no_puede_leer_la_ec2(sesion, monkeypatch):
    # Ensayo del 02/11: con la sesión AWS vencida, la EC2 figuraba «apagada» y el ambiente limpio.
    monkeypatch.setattr(acciones.preauditoria, "estado_ec2", lambda ctx: "error")
    with pytest.raises(RuntimeError, match="sesión AWS"):
        acciones._revisar_restos(tareas.Tarea("drift_restos", "Restos"), sesion)


def _hace(minutos: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutos)).isoformat()


def test_restos_limpio(sesion, monkeypatch):
    monkeypatch.setattr(acciones.preauditoria, "ssm_en_curso", lambda ctx: [])
    monkeypatch.setattr(
        acciones,
        "_ciclo_ssm",
        lambda t, s, c, tx, sc: {"drift": [], "equipos": "14", "demo": True, "termino": _hace(0.5)},
    )
    assert acciones._revisar_restos(tareas.Tarea("drift_restos", "Restos"), sesion)["limpio"]


def test_restos_avisa_si_el_pipeline_no_corre(sesion, monkeypatch):
    # 02/11: el pipeline estuvo caído 1 h 25 min y la revisión mostraba «0 drift» con datos viejos.
    monkeypatch.setattr(acciones.preauditoria, "ssm_en_curso", lambda ctx: [])
    monkeypatch.setattr(
        acciones,
        "_ciclo_ssm",
        lambda t, s, c, tx, sc: {"drift": [], "equipos": "14", "demo": False, "termino": _hace(85)},
    )
    t = tareas.Tarea("drift_restos", "Restos")
    r = acciones._revisar_restos(t, sesion)
    paso = next(p for p in t.pasos if p["clave"] == "pipeline")
    assert not r["limpio"] and paso["estado"] == "falla" and "caído" in paso["detalle"]


def test_gracia_de_la_licencia_meraki():
    from datetime import date

    g = acciones.gracia_licencia({}, hoy=date(2026, 11, 3))
    assert g["gracia_hasta"] == "12/02/2027" and g["gracia_dias"] == 101
    assert "panel de Meraki" in g["gracia_fuente"]
    otra = acciones.gracia_licencia(
        {"gracia_licencia": {"hasta": "2027-03-01", "fuente": "Cisco"}}, hoy=date(2027, 2, 27)
    )
    assert otra["gracia_dias"] == 2 and otra["gracia_fuente"] == "Cisco"
    assert acciones.gracia_licencia({"gracia_licencia": {"hasta": "mal"}}) == {}


def test_segundos_desde():
    ahora = datetime(2026, 11, 3, 2, 0, tzinfo=timezone.utc)
    assert acciones._segundos_desde("2026-11-03T01:58:00+00:00", ahora) == 120
    assert acciones._segundos_desde("", ahora) is None
    assert acciones._segundos_desde("2026-11-03T01:58:00", ahora) is None  # sin zona horaria


def test_no_inyectado_no_cuenta_como_sin_restaurar(sesion, monkeypatch):
    catalogo = {e["id"]: e for e in drift.cargar()}

    def correr_lab(e, *a, **k):
        r = _resultado(e, False)
        r.inyectado = False
        return r

    monkeypatch.setattr(acciones.drift, "correr_lab", correr_lab)
    t = tareas.Tarea("drift", "Drift")
    r = acciones._correr_escenarios(
        t, sesion, [catalogo["DRIFT-R1-BGP-01"]], True, False, False, True, None
    )
    assert r["sin_restaurar"] == [] and r["no_inyectados"] == ["DRIFT-R1-BGP-01"]


def test_las_escenas_del_video_las_restaura_el_noc():
    """Guion v4: el lote reducido es válido y el drift de enlace lo restaura el NOC."""
    catalogo = {e["id"]: e for e in drift.cargar()}
    lote = acciones._lote_catalogo(acciones.LOTE_VIDEO)
    assert [e["id"] for e in lote] and len(lote) == len(acciones.LOTE_VIDEO)
    assert any(e["tipo"] == "meraki" for e in lote)  # Meraki por la API: usuario e IP al instante
    assert drift.puede_noc(catalogo[acciones.ROLLBACK_VIDEO])
    assert acciones.ROLLBACK_VIDEO not in acciones.LOTE_VIDEO
    # El cambio para «Actualizar SoT» no está en el catálogo («Todo» no lo corre).
    assert acciones.SOT_VIDEO["id"] not in catalogo and drift.puede_noc(acciones.SOT_VIDEO)


def test_lote_reducido_rechaza_ids_fuera_del_lote():
    with pytest.raises(GuardaError, match="no están marcados"):
        acciones._lote_catalogo(["DRIFT-R1-BGP-01", "DRIFT-MX-MRK-01"])


def test_comando_del_ping_en_vivo_es_de_solo_lectura():
    p = drift.PING_VIDEO
    cmd = drift.comando_ping_vivo(p["origen"], p["destino"], p["ip"])
    assert cmd.startswith("bash -c '") and cmd.endswith("'")
    assert 'docker inspect -f "{{.State.Pid}}" clab-netenforcer-dev-host1' in cmd
    assert "nsenter -t $P -n ping -O 10.1.23.10" in cmd  # ping estándar, avisa sin respuesta
    assert "root@host1:~# ping 10.1.23.10" in cmd
    for prohibido in ("ip link", "vtysh", "iptables", " rm "):
        assert prohibido not in cmd
    with pytest.raises(ValueError):
        drift.comando_ping_vivo("host1; rm -rf /", "host2", "10.1.23.10")


def test_eventos_del_noc_dicen_si_ya_llego_la_ip():
    salida = (
        "LOTE|EV|18:40:09|DR-1|drift|r1|||giovanni|||neighbor x|sí\n"
        "LOTE|EV|18:40:09|DR-2|drift|r3|||giovanni|||ip route x|\n"
    )
    ev = drift.leer_eventos_noc(salida)
    assert [e.get("ip_origen") for e in ev] == ["sí", ""]


def test_historial_espera_la_ip_y_avisa_cuando_esta_completo(sesion, monkeypatch):
    lecturas = [
        [{"id": "DR-1", "categoria": "drift", "usuario": "giovanni", "ip_origen": ""}],
        [{"id": "DR-1", "categoria": "drift", "usuario": "giovanni", "ip_origen": "sí"}],
    ]
    monkeypatch.setattr(acciones, "_eventos_noc", lambda s, d: lecturas.pop(0))
    monkeypatch.setattr(acciones.time, "sleep", lambda s: None)
    t = tareas.Tarea("video", "Video")
    r = acciones._esperar_historial(t, sesion, 0.0)
    assert r == {"eventos": 1, "faltan": []}


def test_historial_incompleto_se_informa_al_vencer_el_plazo(sesion, monkeypatch):
    ev = [{"id": "DR-1", "categoria": "drift", "usuario": "giovanni", "ip_origen": ""}]
    monkeypatch.setattr(acciones, "_eventos_noc", lambda s, d: ev)
    monkeypatch.setattr(acciones.time, "sleep", lambda s: None)
    t = tareas.Tarea("video", "Video")
    r = acciones._esperar_historial(t, sesion, 0.0, limite_s=-1)
    assert r["faltan"] == ["DR-1"]


def test_plan_video_pide_prd_y_rechaza_pendientes(sesion, monkeypatch):
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: object())
    plan = acciones.plan_video(sesion)
    assert plan.palabra == "PRD" and plan.accion == "video"
    monkeypatch.setattr(
        acciones.drift, "listar_pendientes", lambda: [{"id": "DRIFT-FWA-FW-01", "entorno": "PRD"}]
    )
    with pytest.raises(GuardaError, match="Pendientes"):
        acciones.plan_video(sesion)


def test_video_no_inyecta_si_el_ambiente_no_esta_limpio(sesion, monkeypatch):
    monkeypatch.setattr(acciones, "_cliente_meraki", lambda: object())
    monkeypatch.setattr(
        acciones, "_revisar_restos", lambda t, s: {"limpio": False, "demo": True, "drift": ["r1"]}
    )
    monkeypatch.setattr(
        acciones, "_correr_escenarios", lambda *a, **k: pytest.fail("no debía inyectar")
    )
    with pytest.raises(RuntimeError, match="limpio"):
        acciones.plan_video(sesion).ejecutar(tareas.Tarea("video", "Video"))


# ------------------------------------------------------------------ tareas al recargar


def test_activas_lista_solo_las_que_siguen(monkeypatch):
    monkeypatch.setattr(tareas, "TAREAS", {})
    viva = tareas.Tarea("drift", "Drift")
    viva.estado = "corriendo"
    lista = tareas.Tarea("inicio", "Inicio")
    lista.estado = "ok"
    tareas.TAREAS.update({viva.id: viva, lista.id: lista})
    assert tareas.activas() == [viva]


# ------------------------------------------------------------------ A1 con los riesgos aceptados


def test_a1_reconoce_el_puerto_80_aceptado_en_la_auditoria(monkeypatch):
    monkeypatch.setattr(preauditoria, "_sg_aceptadas", lambda: ["tcp 80-80 desde internet"])
    h = {
        "aws": {
            "sg_reglas": [
                {
                    "IpProtocol": "tcp",
                    "FromPort": 80,
                    "ToPort": 80,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
                },
                {
                    "IpProtocol": "tcp",
                    "FromPort": 22,
                    "ToPort": 22,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
                },
            ]
        }
    }
    cumple, evidencia = preauditoria._sg_abierto(h, [])
    assert not cumple and "tcp 22-22" in evidencia and "tcp 80-80: riesgo aceptado" in evidencia
    h["aws"]["sg_reglas"].pop()
    assert preauditoria._sg_abierto(h, [])[0]


def test_a1_lee_el_archivo_real_de_riesgos():
    # Desde el 05-11 el puerto 80 que redirige ya no es una aceptación (lo resuelve la regla).
    aceptadas = preauditoria._sg_aceptadas()
    assert "udp 500-500 desde internet" in aceptadas
    assert "tcp 80-80 desde internet" not in aceptadas


def test_a1_puerto_80_cumple_solo_si_redirige_a_https(monkeypatch):
    monkeypatch.setattr(preauditoria, "_sg_aceptadas", lambda: [])
    regla80 = {
        "IpProtocol": "tcp",
        "FromPort": 80,
        "ToPort": 80,
        "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
    }
    h = {"aws": {"sg_reglas": [regla80]}, "ec2": {"dashboard": {"redirect": True}}}
    cumple, evidencia = preauditoria._sg_abierto(h, [])
    assert cumple and "solo redirige a HTTPS" in evidencia
    h["ec2"]["dashboard"]["redirect"] = False
    assert not preauditoria._sg_abierto(h, [])[0]
