"""Drift en lote para el video (05-11-2026): reglas de seguridad y script remoto, sin la EC2."""

from __future__ import annotations

import pytest

from consola_r4 import drift

ACCESO = drift.Acceso("giovanni", "/netenforcer/radius/giovanni")


def _lote() -> list[dict]:
    return drift.del_lote(drift.cargar())


def test_catalogo_marca_un_lote_valido_de_11():
    lote = _lote()
    drift.validar_lote(lote)
    ids = [e["id"] for e in lote]
    assert len(ids) == 11
    # Fuera del lote por riesgo: cortar BGP, mover la puerta de enlace y el puerto del AP.
    assert not {"DRIFT-R1-BGP-03", "DRIFT-R3-VRRP-01", "DRIFT-MS-MRK-06", "DRIFT-AP1-MRK-05"} & set(
        ids
    )
    assert not [i for i in ids if i.startswith("NEG")]


def test_validar_lote_rechaza_mismo_equipo_y_lo_que_el_noc_no_restaura():
    cat = {e["id"]: e for e in drift.cargar()}
    with pytest.raises(ValueError, match="mismo equipo"):
        drift.validar_lote([cat["DRIFT-R1-BGP-01"], cat["DRIFT-R1-BGP-02"]])
    with pytest.raises(ValueError, match="mismo equipo"):  # dos cambios de red en el MX
        drift.validar_lote([cat["DRIFT-MX-MRK-01"], cat["DRIFT-MX-MRK-04"]])
    with pytest.raises(ValueError, match="Rollback"):
        drift.validar_lote([cat["NEG-R1-01"]])
    with pytest.raises(ValueError, match="Rollback"):
        drift.validar_lote([cat["DRIFT-AP1-MRK-05"]])
    with pytest.raises(ValueError, match="ningún escenario"):
        drift.validar_lote([])


def test_ids_noc_meraki_switch_o_par_de_mx():
    red = [
        {"serial": "Q2JN-AAAA-0001", "model": "MX100"},
        {"serial": "Q2JN-BBBB-0002", "model": "MX100"},
        {"serial": "Q2DX-CCCC-0003", "model": "MS120-24"},
    ]
    assert drift.ids_noc_meraki("/devices/Q2DX-CCCC-0003/switch/ports/15", red) == [
        "meraki-q2dx-cccc-0003"
    ]
    assert drift.ids_noc_meraki("/networks/L_1/appliance/vlans/40", red) == [
        "meraki-q2jn-aaaa-0001",
        "meraki-q2jn-bbbb-0002",
    ]


def test_previo_exige_todo_el_noc_en_sync():
    sano = {"r1": "sync", "fwa": "sync", "meraki-x": "sync", "ap1": "online"}
    assert drift.revisar_previo_lote(sano, ["r1", "fwa", "meraki-x"]) == []
    # Un drift abierto de cualquiera (aunque no sea objetivo) bloquea el lote.
    assert drift.revisar_previo_lote({**sano, "r4": "drift"}, ["r1"]) == [
        "r4 ya tiene drift abierto"
    ]
    assert "r2 no aparece en el NOC" in drift.revisar_previo_lote(sano, ["r2"])
    assert drift.revisar_previo_lote({}, ["r1"]) == ["el NOC no respondió con la lista de equipos"]


def test_script_lote_respalda_antes_revierte_si_falla_y_corre_una_vez():
    lab = [e for e in _lote() if e["tipo"] != "meraki"]
    carpetas = {e["id"]: f"/root/drift/{e['id']}-x" for e in lab}
    ids = [e["equipo"] for e in lab]
    s = drift.script_lote_inyectar(lab, carpetas, ACCESO, "/root/drift/lote-x")
    detectar = drift.script_lote_detectar(ids, "/root/drift/lote-x", 1762392644)
    atrib = drift.script_lote_atribucion(ids, 1762392644)
    # Fase 1 inyecta y deja el T0; no corre el pipeline ni espera al NOC.
    assert "netenforcer-pipeline-ec2.sh" not in s and 'echo "LOTE|T0|$T0"' in s
    # Fase 2: una sola corrida del pipeline para todo el lote, con el T0 de la fase 1.
    assert detectar.count("netenforcer-pipeline-ec2.sh") == 1
    assert "export T0=1762392644" in detectar and "LOTE|NOC|" in detectar
    assert "/api/audit-events" not in detectar
    # Cada equipo: login comprobado y revertir.sh escrito ANTES de la primera inyección.
    primera = s.index("export T0=")
    assert s.count("--check") == len(lab) and s.rindex("--check") < primera
    assert s.count("revertir.sh <<EOR") == len(lab) and s.rindex("<<EOR") < primera
    # Si una inyección falla, revierte lo ya hecho y corta (código 4).
    assert s.count("revertir_hechos; exit 4") == len(lab)
    # La clave RADIUS no viaja en el comando: la lee la EC2 del parámetro SecureString.
    assert "WithDecryption=True" in s and "NE_PASS=$(python3" in s
    # Fase 3: lee la atribución guardada en la base del NOC, con tope propio.
    assert "/api/audit-events" in atrib and "LOTE|ATRIB|" in atrib
    assert f"> {drift.LIMITE_ATRIBUCION_S}:" in atrib


def test_leer_t0():
    assert drift.leer_t0("x\nLOTE|INYECTADO|A|2\nLOTE|T0|1762392644\n") == 1762392644
    assert drift.leer_t0("LOTE|FALLO|A|error\n") is None


def test_script_lote_revertir_solo_toca_lo_abierto():
    s = drift.script_lote_revertir(
        {"r1": "/root/drift/DRIFT-R1-BGP-01-x"}, ["r1"], "/root/drift/lr"
    )
    assert 'grep -qx "$i"' in s and "LOTE|YA_EN_SYNC|" in s
    assert s.count("netenforcer-pipeline-ec2.sh") == 1


def test_leer_lote():
    salida = "ruido\nLOTE|NOC|r1|drift|9\nLOTE|ATRIB|r1|2|giovanni\nLOTE|EQUIPO|fwa|sync\n"
    assert drift.leer_lote(salida)[0] == ["NOC", "r1", "drift", "9"]
    assert drift.estados_noc(salida) == {"fwa": "sync"}


def test_cada_escenario_dice_a_que_equipo_le_pega():
    cat = {e["id"]: e for e in drift.cargar()}
    assert drift.texto_escenario(cat["DRIFT-R1-BGP-01"]).startswith("DRIFT-R1-BGP-01 → r1 · ")
    assert "→ sw-transito-aaa ·" in drift.texto_escenario(cat["DRIFT-SWAAA-L2-03"])
    assert "→ Meraki MX (los 2, warm spare) ·" in drift.texto_escenario(cat["DRIFT-MX-MRK-04"])
    assert "→ Meraki MS (switch) ·" in drift.texto_escenario(cat["DRIFT-MS-MRK-02"])
    assert "→ Meraki MS Perimetral 1 (puerto 2) ·" in drift.texto_escenario(cat["DRIFT-MS-MRK-06"])
    assert "→ Meraki AP1" in drift.texto_escenario(cat["DRIFT-AP1-MRK-05"])
    # todos los del catálogo tienen equipo visible
    assert all("→" in drift.texto_escenario(e) for e in cat.values())


def test_ids_neutros_con_equipo_y_alias_de_los_anteriores():
    """05/11: DRIFT-<EQUIPO>-<TIPO>-NN; el «antes:» permite leer corridas y pendientes viejos."""
    cat = drift.cargar()
    assert all(e["id"].startswith(("DRIFT-", "NEG-")) for e in cat)
    assert not [e["id"] for e in cat if "QA" in e["id"]]
    alias = drift.alias_ids()
    assert len(alias) == len(cat) == 23
    assert drift.normalizar_id("QA-BGP-01", alias) == "DRIFT-R1-BGP-01"
    assert drift.normalizar_id("QA-L2-03", alias) == "DRIFT-SWAAA-L2-03"
    assert drift.normalizar_id("NEG-02", alias) == "NEG-FW1-02"
    assert drift.normalizar_id("DRIFT-MX-MRK-04", alias) == "DRIFT-MX-MRK-04"


def test_pendiente_antiguo_se_lee_con_su_id_vigente(tmp_path):
    import json

    (tmp_path / "2026-11-04_131259_QA-BGP-02.json").write_text(
        json.dumps({"id": "QA-BGP-02", "equipo": "r1", "entorno": "PRD"}), encoding="utf-8"
    )
    p = drift.listar_pendientes(tmp_path)[0]
    assert p["id"] == "DRIFT-R1-BGP-02" and p["id_antes"] == "QA-BGP-02"


def test_tabla_de_eventos_del_noc_marca_los_sin_usuario():
    salida = (
        "LOTE|EV|18:40:09|DR-1|drift|r1|||giovanni|||neighbor x\n"
        "LOTE|EV|18:40:09|DR-2|drift|fwb||||||-A INPUT -p tcp --dport 22 -j ACCEPT\n"
        "LOTE|EV|18:41:53|AC-1|accion|r1|rollback|applied|giovanni||Pruebas de R4|\n"
    )
    ev = drift.leer_eventos_noc(salida)
    assert [e["id"] for e in ev] == ["DR-1", "DR-2", "AC-1"]
    texto = "\n".join(drift.tabla_eventos_noc(ev))
    assert "⚠️ 1 sin usuario" in texto and "⚠️ SIN USUARIO" in texto and "Pruebas de R4" in texto
