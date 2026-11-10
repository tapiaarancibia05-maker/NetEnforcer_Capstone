"""Pruebas del ejecutor de drift (opción 6), sin AWS ni Meraki."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from consola_r4 import drift  # noqa: E402


@pytest.fixture(scope="module")
def catalogo() -> list[dict[str, Any]]:
    return drift.cargar()


def test_catalogo_valido_con_positivos_y_controles_negativos(catalogo) -> None:
    tipos = {e["tipo"] for e in catalogo}
    assert tipos == {"frr", "iptables", "l2", "meraki"}
    assert sum(e["esperado"] == "sync" for e in catalogo) >= 3
    assert all(e.get("referencia") for e in catalogo)


def test_catalogo_rechaza_l2_sin_reversion(tmp_path: Path) -> None:
    datos = {
        "escenarios": [
            {
                "id": "X",
                "equipo": "acc1",
                "tipo": "l2",
                "titulo": "t",
                "inyectar": "ip link set eth1 down",
                "esperado": "drift",
            }
        ]
    }
    ruta = tmp_path / "c.yaml"
    ruta.write_text(yaml.safe_dump(datos), encoding="utf-8")
    with pytest.raises(ValueError, match="reversión"):
        drift.cargar(ruta)


def test_catalogo_rechaza_ids_repetidos(tmp_path: Path) -> None:
    e = {
        "id": "X",
        "equipo": "r1",
        "tipo": "frr",
        "titulo": "t",
        "inyectar": "true",
        "esperado": "sync",
    }
    ruta = tmp_path / "c.yaml"
    ruta.write_text(yaml.safe_dump({"escenarios": [e, e]}), encoding="utf-8")
    with pytest.raises(ValueError, match="repetidos"):
        drift.cargar(ruta)


def _por_id(catalogo: list[dict[str, Any]], id_: str) -> dict[str, Any]:
    return next(e for e in catalogo if e["id"] == id_)


def test_script_frr_respalda_antes_de_inyectar_y_revierte_con_el_respaldo(catalogo) -> None:
    s = drift.script_inyectar(_por_id(catalogo, "DRIFT-R1-BGP-01"))
    assert s.index("antes.conf") < s.index("export T0") < s.index("no neighbor 203.0.113.1")
    assert "frr-reload.py --reload /tmp/drift-antes.conf" in s
    assert f"flock -w {drift.LIMITE_CRON_S} /run/netenforcer-pipeline.lock" in s


def test_script_iptables_restaura_iptables_save(catalogo) -> None:
    s = drift.script_inyectar(_por_id(catalogo, "DRIFT-FWA-FW-01"))
    assert "iptables-save > $D/antes.rules" in s
    assert "iptables-restore < \\$D/antes.rules" in s


def test_script_l2_usa_la_reversion_declarada(catalogo) -> None:
    s = drift.script_inyectar(_por_id(catalogo, "DRIFT-ACC3-L2-02"))
    assert "ip link set eth2 master br0" in s


def test_modo_cron_no_fuerza_el_pipeline(catalogo) -> None:
    s = drift.script_inyectar(_por_id(catalogo, "DRIFT-FWA-FW-01"), forzar=False)
    assert "netenforcer-pipeline-ec2.sh" not in s and "last_run.json" in s


@pytest.mark.skipif(shutil.which("bash") is None, reason="sin bash")
def test_scripts_generados_tienen_sintaxis_bash_valida(catalogo) -> None:
    scripts = [drift.script_inyectar(e) for e in catalogo if e["tipo"] != "meraki"]
    scripts.append(drift.script_revertir("/root/drift/X-1", "r1"))
    scripts.append(drift.script_esperar("meraki", "drift", 1.0, True, 60))
    for s in scripts:
        # Bytes con LF, igual que llegan a la EC2 (en modo texto, Windows enviaría CRLF).
        r = subprocess.run(["bash", "-n"], input=s.encode(), capture_output=True)
        assert r.returncode == 0, r.stderr.decode()


def test_leer_salida_separa_claves_y_diff() -> None:
    datos, diff = drift.leer_salida(
        "CARPETA=/root/drift/X\nruido\nESTADO=drift\nSEGUNDOS=12\nDIFF:+ -A FORWARD -j ACCEPT\n"
    )
    assert datos == {"CARPETA": "/root/drift/X", "ESTADO": "drift", "SEGUNDOS": "12"}
    assert diff == ["+ -A FORWARD -j ACCEPT"]


def test_veredictos() -> None:
    r = drift.Resultado("A", "r1", "t", "drift", obtenido="drift", linea_encontrada=True)
    assert r.veredicto == "OK"
    assert drift.Resultado("A", "r1", "t", "drift", obtenido="sync").veredicto == "FALSO NEGATIVO"
    assert drift.Resultado("N", "r1", "t", "sync", obtenido="drift").veredicto == "FALSO POSITIVO"
    assert drift.Resultado("N", "r1", "t", "sync", obtenido="sync").veredicto == "OK"
    assert drift.Resultado("E", "r1", "t", "drift", error="x").veredicto == "ERROR"
    sin_volver = drift.Resultado(
        "L", "sw", "t", "drift", obtenido="drift", restauracion_s=6, restaurado=False
    )
    assert sin_volver.veredicto == "NO RESTAURADO"


def _ssm_falso(salidas: list[str], llamados: list[str]):
    def ssm(script: str, intentos: int, cancelable: bool = True) -> tuple[str, str, str]:
        llamados.append(script)
        return "Success", salidas.pop(0), ""

    return ssm


def test_correr_lab_detecta_y_restaura(catalogo) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(
        [
            "CARPETA=/root/drift/DRIFT-FWA-FW-01-1\nESTADO=drift\nSEGUNDOS=9\n"
            "DIFF:+ -A FORWARD -j ACCEPT\n",
            "REVERTIDO=1\nESTADO=sync\nSEGUNDOS=8\n",
        ],
        llamados,
    )
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm)
    assert (r.veredicto, r.deteccion_s, r.restaurado, r.restauracion_s) == ("OK", 9, True, 8)
    assert "bash $D/revertir.sh" in llamados[1] and "/root/drift/DRIFT-FWA-FW-01-1" in llamados[1]


def test_correr_lab_revierte_aunque_la_pausa_falle(catalogo) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(
        ["CARPETA=/root/drift/X\nESTADO=drift\nSEGUNDOS=5\n", "ESTADO=sync\nSEGUNDOS=4\n"], llamados
    )

    def pausa(r: drift.Resultado) -> None:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm, pausa)
    assert len(llamados) == 2  # la reversión corrió igual


def test_correr_lab_sin_salida_igual_intenta_revertir(catalogo) -> None:
    # La carpeta se decide antes de lanzar el comando: si la inyección se corta sin salida
    # (Detener, tiempo agotado), igual se revierte; revertir.sh solo corre si alcanzó a existir.
    llamados: list[str] = []
    ssm = _ssm_falso(
        ["error antes del respaldo", "REVERTIDO=0\nESTADO=sync\nSEGUNDOS=3\n"], llamados
    )
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm)
    assert r.veredicto == "ERROR" and len(llamados) == 2
    assert r.carpeta in llamados[0] and r.carpeta in llamados[1]
    assert "if [ -f $D/revertir.sh ]" in llamados[1]


def test_correr_lab_no_inyecta_si_el_equipo_no_esta_en_sync(catalogo) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(["PREVIO=drift\nERROR=el equipo no está en sync: no se inyecta\n"], llamados)
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-R1-BGP-02"), ssm)
    assert r.veredicto == "NO INYECTADO" and "sync" in r.error and not r.inyectado
    assert len(llamados) == 1  # sin reversión: no se tocó nada


def test_script_inyectar_revisa_la_precondicion_antes_del_respaldo(catalogo) -> None:
    s = drift.script_inyectar(
        _por_id(catalogo, "DRIFT-FWA-FW-01"), carpeta="/root/drift/DRIFT-FWA-FW-01-X"
    )
    assert s.index("PREVIO=") < s.index('[ "$PREVIO" = sync ]') < s.index("antes.rules")
    assert "D=/root/drift/DRIFT-FWA-FW-01-X" in s


def test_la_reversion_se_pide_sin_poder_cancelarla(catalogo) -> None:
    cancelables: list[bool] = []

    def ssm(script: str, intentos: int, cancelable: bool = True) -> tuple[str, str, str]:
        cancelables.append(cancelable)
        if len(cancelables) == 1:
            raise RuntimeError("detenida desde la página")
        return "Success", "REVERTIDO=1\nESTADO=sync\nSEGUNDOS=4\n", ""

    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm)
    assert cancelables == [True, False] and r.restaurado


def test_limites_por_modo() -> None:
    assert drift.limite(True) == drift.LIMITE_FORZADO_S < drift.limite(False)
    assert drift.intentos_para(300) * 3 > 300


class ClienteFalso:
    def __init__(self) -> None:
        self.puts: list[tuple[str, Any]] = []

    def get(self, ruta: str) -> Any:
        if ruta.endswith("l3FirewallRules"):
            return {
                "rules": [
                    {
                        "comment": "LB11",
                        "policy": "deny",
                        "protocol": "any",
                        "srcPort": "Any",
                        "srcCidr": "Any",
                        "destPort": "Any",
                        "destCidr": "Any",
                    },
                    {"comment": "Default rule", "policy": "allow", "protocol": "any"},
                ]
            }
        if ruta.endswith("/devices"):
            return [
                {"serial": "MX-1", "model": "MX100"},
                {"serial": "MS-1", "model": "MS120-24", "name": "Perimetral 1"},
            ]
        if ruta.endswith("/switch/ports/statuses"):
            return [
                {"portId": "1", "lldp": {"systemName": "Meraki MX100 - MX100_PRIMARIO"}},
                {"portId": "2", "lldp": {"systemName": "Meraki MR42 - NE-LAB-AP1-P1"}},
            ]
        if ruta.endswith("/switch/ports/2"):
            return {"enabled": True}
        if "/switch/ports/" in ruta:
            return {"enabled": False, "type": "access", "vlan": 999, "name": "SIN_USO"}
        if ruta.endswith("l7FirewallRules"):
            return {
                "rules": [
                    {
                        "policy": "deny",
                        "type": "applicationCategory",
                        "value": {"id": "c8", "name": "P2P"},
                    }
                ]
            }
        return {"name": "SCL01-WIFI-CORP"}

    def put(self, ruta: str, cuerpo: Any) -> Any:
        self.puts.append((ruta, cuerpo))


@pytest.mark.parametrize("mutacion", sorted(drift.MUTACIONES))
def test_mutaciones_meraki_tienen_reversion_distinta_del_cambio(mutacion: str) -> None:
    ruta, nuevo, antes = drift.MUTACIONES[mutacion](ClienteFalso(), "L_1")  # type: ignore[arg-type]
    assert ruta.startswith(("/networks/L_1/", "/devices/MS-1/")) and nuevo != antes


def test_l3_permitir_todo_no_reenvia_la_default_rule() -> None:
    _, nuevo, antes = drift.l3_permitir_todo(ClienteFalso(), "L_1")  # type: ignore[arg-type]
    assert nuevo["rules"][0]["policy"] == "allow" and nuevo["rules"][1:] == antes["rules"]
    assert all(r["comment"] != "Default rule" for r in nuevo["rules"])


def test_correr_meraki_revierte_con_put_del_estado_anterior(catalogo, tmp_path: Path) -> None:
    cliente = ClienteFalso()
    llamados: list[str] = []
    ssm = _ssm_falso(
        [
            "PREVIO=sync\n",
            "ESTADO=drift\nSEGUNDOS=11\nDIFF:+ switch-port Perimetral 1 15 enabled\n",
            "ESTADO=sync\nSEGUNDOS=10\n",
        ],
        llamados,
    )
    e = _por_id(catalogo, "DRIFT-MS-MRK-02")
    r = drift.correr_meraki(
        e, cliente, "L_1", ssm, reloj=lambda: 1000.0, respaldos=tmp_path  # type: ignore[arg-type]
    )
    assert r.veredicto == "OK" and r.restaurado and r.resuelto_por == "consola"
    assert cliente.puts[0][1]["enabled"] is True and cliente.puts[1][1]["enabled"] is False
    assert "PREVIO=" in llamados[0] and "export T0=1000" in llamados[1]
    respaldo = json.loads(next(tmp_path.glob("*_DRIFT-MS-MRK-02.json")).read_text(encoding="utf-8"))
    assert respaldo["cuerpo"]["enabled"] is False  # el estado previo quedó en disco antes del PUT


# --- Modo NOC: el drift queda abierto y lo resuelve el botón Rollback del NOC


def test_puede_noc_segun_lo_que_restaura_el_rollback(catalogo) -> None:
    assert drift.puede_noc(_por_id(catalogo, "DRIFT-FWA-FW-01"))
    assert drift.puede_noc(_por_id(catalogo, "DRIFT-MS-MRK-02"))  # puerto de switch
    assert drift.puede_noc(_por_id(catalogo, "DRIFT-MX-MRK-01"))  # firewall L3 de Meraki (PR #90)
    l2 = [e for e in catalogo if e["tipo"] == "l2" and e["esperado"] == "drift"]
    assert l2 and all(drift.puede_noc(e) for e in l2)  # PR #99
    assert not drift.puede_noc(_por_id(catalogo, "DRIFT-AP1-MRK-05"))  # AP apagado: no es Rollback


def test_script_esperar_noc_espera_sync_de_verdad() -> None:
    s = drift.script_esperar_noc("r1", 900)
    assert "or False:" in s and "flock" not in s  # no corta en la primera corrida ni fuerza
    assert "time.time() - T0 > 900" in s


def test_correr_lab_noc_resuelto_por_el_noc_no_revierte(catalogo, tmp_path: Path) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(
        ["CARPETA=/root/drift/x\nESTADO=drift\nSEGUNDOS=9\n", "ESTADO=sync\nSEGUNDOS=40\n"],
        llamados,
    )
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm, noc=True, pendientes=tmp_path)
    assert r.resuelto_por == "NOC" and r.restaurado and r.restauracion_s == 40
    assert len(llamados) == 2 and "revertir.sh" not in llamados[1]
    assert not list(tmp_path.glob("*.json"))


def test_correr_lab_noc_sin_rollback_queda_pendiente(catalogo, tmp_path: Path) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(
        ["CARPETA=/root/drift/x\nESTADO=drift\nSEGUNDOS=9\n", "ESTADO=drift\nSEGUNDOS=900\n"],
        llamados,
    )
    e = _por_id(catalogo, "DRIFT-FWA-FW-01")
    r = drift.correr_lab(e, ssm, noc=True, entorno="PRD", pendientes=tmp_path)
    assert r.veredicto == "PENDIENTE (abierto)" and not r.restaurado
    assert len(llamados) == 2  # no se revirtió solo
    [p] = drift.listar_pendientes(tmp_path)
    assert p["entorno"] == "PRD" and p["reversion"] == {"carpeta": "/root/drift/x"}
    cerrado = drift.cerrar_pendiente(p["archivo"], "NOC", tmp_path)
    assert drift.listar_pendientes(tmp_path) == []
    assert json.loads(cerrado.read_text(encoding="utf-8"))["cerrado"]["como"] == "NOC"


def test_correr_lab_noc_sin_esperar_queda_pendiente_de_inmediato(catalogo, tmp_path: Path) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(["CARPETA=/root/drift/x\nESTADO=drift\nSEGUNDOS=9\n"], llamados)
    e = _por_id(catalogo, "DRIFT-FWA-FW-01")
    r = drift.correr_lab(e, ssm, noc=True, pendientes=tmp_path, esperar=False)
    assert len(llamados) == 1  # solo inyección y detección: ni espera del NOC ni reversión
    assert r.pendiente and not r.restaurado and r.deteccion_s == 9
    [p] = drift.listar_pendientes(tmp_path)
    assert p["reversion"] == {"carpeta": "/root/drift/x"}


def test_correr_lab_sin_esperar_y_sin_drift_revierte_igual(catalogo, tmp_path: Path) -> None:
    """Si no se detectó drift, no hay nada que dejar al NOC: se revierte como siempre."""
    llamados: list[str] = []
    ssm = _ssm_falso(
        ["CARPETA=/root/drift/x\nESTADO=sync\nSEGUNDOS=300\n", "ESTADO=sync\nSEGUNDOS=8\n"],
        llamados,
    )
    r = drift.correr_lab(
        _por_id(catalogo, "DRIFT-FWA-FW-01"), ssm, noc=True, pendientes=tmp_path, esperar=False
    )
    assert not r.pendiente and "revertir.sh" in llamados[1]
    assert not list(tmp_path.glob("*.json"))


def test_correr_meraki_noc_sin_esperar_no_espera_ni_revierte(catalogo, tmp_path: Path) -> None:
    cliente = ClienteFalso()
    llamados: list[str] = []
    ssm = _ssm_falso(["PREVIO=sync\n", "ESTADO=drift\nSEGUNDOS=11\n"], llamados)
    r = drift.correr_meraki(
        _por_id(catalogo, "DRIFT-MS-MRK-02"),
        cliente,  # type: ignore[arg-type]
        "L_1",
        ssm,
        noc=True,
        pendientes=tmp_path / "p",
        respaldos=tmp_path / "r",
        esperar=False,
    )
    assert r.pendiente and len(cliente.puts) == 1 and len(llamados) == 2
    assert drift.listar_pendientes(tmp_path / "p")


def test_correr_meraki_noc_pendiente_guarda_el_put_de_reversion(catalogo, tmp_path: Path) -> None:
    cliente = ClienteFalso()
    ssm = _ssm_falso(
        ["PREVIO=sync\n", "ESTADO=drift\nSEGUNDOS=11\n", "ESTADO=drift\nSEGUNDOS=900\n"], []
    )
    r = drift.correr_meraki(
        _por_id(catalogo, "DRIFT-MS-MRK-02"),
        cliente,  # type: ignore[arg-type]
        "L_1",
        ssm,
        noc=True,
        pendientes=tmp_path / "p",
        respaldos=tmp_path / "r",
    )
    assert r.pendiente and len(cliente.puts) == 1  # solo la inyección
    [p] = drift.listar_pendientes(tmp_path / "p")
    assert p["reversion"]["metodo"] == "PUT" and p["reversion"]["cuerpo"]["enabled"] is False


def test_metricas_y_resumen(tmp_path: Path) -> None:
    rs = [
        drift.Resultado("A", "r1", "t", "drift", "drift", 10, 8, True, True),
        drift.Resultado("B", "fwa", "t", "drift", "drift", 20, 6, True, True),
        drift.Resultado("N", "r1", "t", "sync", "sync", 5, 5, True),
    ]
    m = drift.metricas(rs)
    assert m["detectados"] == "2/2" and m["falsos_positivos"] == 0
    assert m["deteccion_prom_s"] == 15.0 and m["deteccion_max_s"] == 20
    carpeta = drift.guardar(rs, "pipeline forzado", base=tmp_path)
    texto = (carpeta / "resumen.md").read_text(encoding="utf-8")
    assert "| A | r1 | — | drift | drift | 10 | — | 8 | — | OK |" in texto


# --- AP: se vigila su estado (offline → online), no su configuración


def test_ap_puerto_apagar_busca_el_puerto_por_lldp() -> None:
    ruta, nuevo, antes = drift.ap_puerto_apagar(ClienteFalso(), "L_1")  # type: ignore[arg-type]
    assert ruta == "/devices/MS-1/switch/ports/2"
    assert nuevo == {"enabled": False} and antes == {"enabled": True}


def test_correr_meraki_ap_cae_y_vuelve_online(catalogo, tmp_path: Path) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(["ESTADO=offline\nSEGUNDOS=240\n", "ESTADO=online\nSEGUNDOS=150\n"], llamados)
    e = _por_id(catalogo, "DRIFT-AP1-MRK-05")
    r = drift.correr_meraki(
        e, ClienteFalso(), "L_1", ssm, respaldos=tmp_path  # type: ignore[arg-type]
    )
    assert r.veredicto == "OK" and r.restaurado and r.restauracion_s == 150
    assert "meraki-q2kd-cz6x-s4bd" in llamados[0] and '"offline"' in llamados[0]
    assert '"online"' in llamados[1] and "or False:" in llamados[1]  # espera online de verdad
    assert "> 900" in llamados[1]
    assert not drift.puede_noc(e)


def test_catalogo_rechaza_offline_sin_vuelta(tmp_path: Path) -> None:
    ruta = tmp_path / "c.yaml"
    ruta.write_text(
        yaml.safe_dump(
            {
                "escenarios": [
                    {
                        "id": "X",
                        "equipo": "meraki-ap",
                        "tipo": "meraki",
                        "titulo": "t",
                        "mutacion": "ap_puerto_apagar",
                        "esperado": "offline",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="online"):
        drift.cargar(ruta)


def test_espera_envia_el_token_de_servicio_si_existe() -> None:
    s = drift.script_esperar_noc("r1", 60)
    assert "AUTH_SERVICE_TOKEN_FILE" in s and "X-Service-Token" in s
    assert "/opt/netenforcer/app/.env" in s
    cuerpo = s.split("<<'EOP'\n", 1)[1].rsplit("EOP", 1)[0]
    compile(cuerpo, "sondeo", "exec")  # el python que corre en la EC2 es válido


# --- Acceso por login RADIUS (ne-acceso): el drift de prueba queda atribuido a una persona

ACCESO = drift.Acceso("giovanni", "/netenforcer/radius/giovanni")


def test_acceso_valida_usuario_parametro_y_region() -> None:
    assert ACCESO.etiqueta == "RADIUS giovanni"
    for malo in (
        lambda: drift.Acceso("gio; rm -rf /", "/netenforcer/radius/gio"),
        lambda: drift.Acceso("gio", "/otra/ruta/gio"),
        lambda: drift.Acceso("gio", "/netenforcer/radius/gio", "us-east-1; x"),
    ):
        with pytest.raises(ValueError):
            malo()
    assert drift.acceso_desde_config({}) is None
    cfg = {
        "region": "us-east-1",
        "radius": {"usuario": "gio", "parametro": "/netenforcer/radius/gio"},
    }
    assert drift.acceso_desde_config(cfg) == drift.Acceso("gio", "/netenforcer/radius/gio")


def test_inyectar_por_ne_acceso_sin_la_clave_en_el_comando(catalogo) -> None:
    s = drift.script_inyectar(_por_id(catalogo, "DRIFT-FWA-FW-01"), acceso=ACCESO)
    assert "ne-acceso fwa --sh 'iptables -I FORWARD 1 -j ACCEPT'" in s
    assert "docker exec $C sh -c" not in s  # ya no entra por fuera del AAA
    assert "/netenforcer/radius/giovanni" in s and "WithDecryption=True" in s
    assert "NE_CANAL=consola-r4" in s and 'echo "ACCESO=RADIUS giovanni"' in s
    # La precondición (ne-acceso con --sh y login aceptado) va antes del respaldo.
    assert s.index("--check") < s.index("iptables-save > $D/antes.rules")
    # revertir.sh también entra por ne-acceso y queda escrito con $ literales.
    assert "ne-acceso fwa --sh iptables-restore < \\$D/antes.rules" in s
    assert "NE_PASS=\\$(python3" in s


def test_reversion_frr_por_ne_acceso(catalogo) -> None:
    s = drift.script_inyectar(_por_id(catalogo, "DRIFT-R1-BGP-01"), acceso=ACCESO)
    assert "docker cp \\$D/antes.conf \\$C:/tmp/drift-antes.conf" in s
    assert "ne-acceso r1 --sh 'python3 /usr/lib/frr/frr-reload.py --reload" in s


@pytest.mark.skipif(shutil.which("bash") is None, reason="sin bash")
def test_scripts_con_acceso_tienen_sintaxis_bash_valida(catalogo) -> None:
    scripts = [drift.script_inyectar(e, acceso=ACCESO) for e in catalogo if e["tipo"] != "meraki"]
    scripts.append(drift.script_probar_acceso(ACCESO))
    for s in scripts:
        r = subprocess.run(["bash", "-n"], input=s.encode(), capture_output=True)
        assert r.returncode == 0, r.stderr.decode()


@pytest.mark.skipif(shutil.which("bash") is None, reason="sin bash")
def test_ne_acceso_tiene_sintaxis_bash_valida_y_modo_sh() -> None:
    script = drift.RAIZ / "05_Laboratorio" / "dev" / "aaa" / "auth" / "ne-auth-vtysh.sh"
    texto = script.read_bytes().replace(b"\r\n", b"\n")
    assert b'MODE="sh"' in texto and b'docker exec -i "$CTR" sh -c "$1"' in texto
    r = subprocess.run(["bash", "-n"], input=texto, capture_output=True)
    assert r.returncode == 0, r.stderr.decode()


def test_correr_lab_sin_login_radius_no_inyecta_ni_revierte(catalogo) -> None:
    llamados: list[str] = []
    ssm = _ssm_falso(["PREVIO=sync\nNO_INYECTADO=login RADIUS rechazado para giovanni\n"], llamados)
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm, acceso=ACCESO)
    assert not r.inyectado and r.veredicto == "NO INYECTADO" and "rechazado" in r.error
    assert len(llamados) == 1  # no se tocó nada: tampoco se revierte


def test_correr_lab_anota_acceso_y_lineas_de_syslog(catalogo) -> None:
    ssm = _ssm_falso(
        [
            "PREVIO=sync\nACCESO=RADIUS giovanni\nCARPETA=/root/drift/x\nSYSLOG_LINEAS=1\n"
            "ESTADO=drift\nSEGUNDOS=9\n",
            "ESTADO=sync\nSEGUNDOS=8\n",
        ],
        [],
    )
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm, acceso=ACCESO)
    assert r.acceso == "RADIUS giovanni" and r.syslog_lineas == 1 and r.restaurado


def test_sin_acceso_queda_marcado_como_plataforma(catalogo) -> None:
    ssm = _ssm_falso(["CARPETA=/root/drift/x\nESTADO=drift\nSEGUNDOS=9\n", "ESTADO=sync\n"], [])
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm)
    assert r.acceso == "plataforma (sin usuario)"


# --- Mejoras del 04/11: drift rápido del switch y espera del Rollback sin otra corrida


def test_puerto_apagar_perimetral_1_puerto_2() -> None:
    ruta, nuevo, antes = drift.puerto_apagar(ClienteFalso(), "L_1")  # type: ignore[arg-type]
    assert ruta == "/devices/MS-1/switch/ports/2"
    assert nuevo == {"enabled": False} and antes == {"enabled": True}
    with pytest.raises(RuntimeError, match="no está el switch"):
        drift.puerto_apagar(ClienteFalso(), "L_1", switch="Perimetral 9")  # type: ignore[arg-type]


def test_qa_mrk_06_lo_restaura_el_noc_y_mrk_05_es_lento(catalogo) -> None:
    assert drift.puede_noc(_por_id(catalogo, "DRIFT-MS-MRK-06"))
    assert int(_por_id(catalogo, "DRIFT-AP1-MRK-05")["limite"]) > drift.LENTO_S


def test_espera_del_noc_no_aguarda_otra_corrida_del_pipeline() -> None:
    assert "corrio = True or" in drift.script_esperar_noc("r1", 60)
    assert "corrio = False or" in drift.script_esperar("r1", "drift", 1.0, False, 60)


# --------------------------------------------- evento en el historial del NOC antes de revertir


def test_correr_lab_con_evento_espera_el_historial_antes_de_revertir(catalogo) -> None:
    """09/11 en PRD: 5 de 19 drift revertidos en ~12 s no alcanzaron a quedar en el historial."""
    llamados: list[str] = []
    ssm = _ssm_falso(
        [
            "CARPETA=/root/drift/X\nESTADO=drift\nSEGUNDOS=9\nDIFF:+ -A FORWARD -j ACCEPT\n",
            "LOTE|ATRIB|fwa|2|giovanni\n",
            "REVERTIDO=1\nESTADO=sync\nSEGUNDOS=8\n",
        ],
        llamados,
    )
    r = drift.correr_lab(_por_id(catalogo, "DRIFT-FWA-FW-01"), ssm, evento=True)
    assert r.evento_noc == "2 · giovanni" and r.restaurado
    assert "['fwa']" in llamados[1] and "revertir" not in llamados[1].lower()
    assert len(llamados) == 3  # la reversión corre después de la espera


def test_anotar_evento_sin_evento_o_sin_lectura() -> None:
    r = drift.Resultado("A", "r1", "t", "drift")
    drift.anotar_evento(r, "LOTE|ATRIB|r1|0|\n")
    assert r.evento_noc == "sin evento en el NOC"
    drift.anotar_evento(r, "")
    assert r.evento_noc == "no se pudo leer"
    drift.anotar_evento(r, "LOTE|ATRIB|meraki-a|1|\nLOTE|ATRIB|meraki-b|1|gi\n")
    assert r.evento_noc == "2 · gi"


def test_script_evento_noc_solo_lee() -> None:
    s = drift.script_evento_noc(["r1"], 1000.0, limite=30)
    assert "IDS = ['r1']" in s and "T0 = 1000.0" in s and "> 30" in s
    assert "rollback" not in s.lower() and "POST" not in s
