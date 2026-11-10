"""Riesgos aceptados y controles de firmware y fin de soporte de Meraki (datos simulados)."""

from datetime import date

import pytest
from ne_auditoria import riesgos
from ne_auditoria.informe import borradores_mensajes, escribir_csv
from ne_auditoria.modelo import Hallazgo
from ne_auditoria.reglas import reglas_meraki

ACEPTA_MRK08 = {
    "id": "MRK-08",
    "justificacion": "Límite de hardware.",
    "compensacion": "Laboratorio aislado.",
    "aprobado_por": "Giovanni (R4)",
    "fecha": "2026-10-27",
    "revisar_antes": "2026-12-03",
}


def _por_id(hallazgos):
    return {h.id: h for h in hallazgos}


def _ids(lista):
    return {i for r in lista for i in (r["id"] if isinstance(r["id"], list) else [r["id"]])}


def _falla(id_="MRK-08", equipo="Meraki org"):
    return Hallazgo(id_, "meraki", equipo, "t", "falla", "Alta", "e", "r")


def _mx_en_18_con_red_en_26(m):
    m["firmware"] = {
        "ok": True,
        "datos": {
            "products": {
                "appliance": {
                    "currentVersion": {"shortName": "MX 26.1.7.1", "releaseType": "stable"},
                    "availableVersions": [],
                }
            }
        },
    }
    for d in m["dispositivos"]["datos"]:
        d["firmware"] = "wired-18-1-07"


def test_riesgo_aceptado_conserva_severidad_y_justificacion():
    h = riesgos.aplicar([_falla()], [ACEPTA_MRK08], hoy=date(2026, 11, 1))[0]
    assert h.estado == "riesgo_aceptado" and h.severidad == "Alta"
    assert "Límite de hardware" in h.aceptacion and "2026-12-03" in h.aceptacion


def test_riesgo_aceptado_vencido_vuelve_a_ser_falla():
    h = riesgos.aplicar([_falla()], [ACEPTA_MRK08], hoy=date(2026, 12, 4))[0]
    assert h.estado == "falla" and h.aceptacion.startswith("Aceptación VENCIDA")


def test_riesgo_aceptado_cubre_sufijo_de_equipo_y_no_otros_ids():
    lista = [_falla("MRK-23-MR42"), _falla("MRK-230"), _falla("MRK-09")]
    riesgo = {**ACEPTA_MRK08, "id": "MRK-23"}
    estados = [h.estado for h in riesgos.aplicar(lista, [riesgo], hoy=date(2026, 11, 1))]
    assert estados == ["riesgo_aceptado", "falla", "falla"]


def test_riesgo_aceptado_limitado_a_un_equipo():
    riesgo = {**ACEPTA_MRK08, "equipo": "Meraki org"}
    lista = [_falla(), _falla(equipo="Meraki otra")]
    estados = [h.estado for h in riesgos.aplicar(lista, [riesgo], hoy=date(2026, 11, 1))]
    assert estados == ["riesgo_aceptado", "falla"]


def test_riesgo_con_lista_de_ids_cubre_solo_los_nombrados():
    riesgo = {**ACEPTA_MRK08, "id": ["EC2-05-tcp22", "EC2-05-udp500"]}
    lista = [_falla("EC2-05-tcp22"), _falla("EC2-05-udp500"), _falla("EC2-05-tcp2200")]
    estados = [h.estado for h in riesgos.aplicar(lista, [riesgo], hoy=date(2026, 11, 1))]
    assert estados == ["riesgo_aceptado", "riesgo_aceptado", "falla"]


def test_riesgo_acotado_por_evidencia_no_tapa_hallazgos_nuevos():
    cursor = {**ACEPTA_MRK08, "id": "AWS-09", "evidencia_igual": "Sin MFA: Cursor"}
    ike = {**ACEPTA_MRK08, "id": "AWS-01", "evidencia_contiene": ["udp 500-500", "udp 4500-4500"]}

    def h(id_, evidencia):
        return Hallazgo(id_, "aws", "x", "t", "falla", "Media", evidencia, "r")

    salida = riesgos.aplicar(
        [
            h("AWS-09", "Sin MFA: Cursor"),
            h("AWS-09", "Sin MFA: Cursor, nuevo"),
            h("AWS-01-1", "sg (lab): udp 4500-4500 desde internet"),
            h("AWS-01-2", "sg (lab): tcp 8080-8080 desde internet"),
        ],
        [cursor, ike],
        hoy=date(2026, 11, 1),
    )
    assert [x.estado for x in salida] == ["riesgo_aceptado", "falla", "riesgo_aceptado", "falla"]


def test_cumple_no_se_vuelve_riesgo_aceptado():
    ok = Hallazgo("MRK-08", "meraki", "Meraki org", "t", "cumple", "Info", "e")
    assert riesgos.aplicar([ok], [ACEPTA_MRK08])[0].estado == "cumple"


def test_cargar_exige_todos_los_campos(tmp_path):
    ruta = tmp_path / "r.yaml"
    ruta.write_text("riesgos:\n  - id: MRK-08\n    justificacion: x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="compensacion"):
        riesgos.cargar(ruta)


def test_archivo_del_repositorio_es_valido():
    lista = riesgos.cargar()
    assert _ids(lista) >= {"MRK-08", "MRK-23-MR42"}


def test_riesgo_aceptado_no_genera_mensaje_y_va_al_csv(tmp_path):
    hs = riesgos.aplicar([_falla()], [ACEPTA_MRK08], hoy=date(2026, 11, 1))
    assert borradores_mensajes(hs, "2026-10-27", "QA") == {}
    escribir_csv(hs, tmp_path / "c.csv")
    texto = (tmp_path / "c.csv").read_text(encoding="utf-8-sig")
    assert "riesgo_aceptado" in texto and "aceptado" in texto and "Límite de hardware" in texto


def test_mrk08_falla_si_los_mx_no_corren_la_version_de_la_red(datos_lab):
    m = datos_lab["meraki"]
    _mx_en_18_con_red_en_26(m)
    h = _por_id(reglas_meraki(m))["MRK-08"]
    assert h.estado == "falla" and h.severidad == "Alta"
    assert "wired-18-1-07" in h.evidencia and "MX100 admite hasta MX 18.1" in h.evidencia


def test_mrk08_cumple_si_los_mx_corren_la_version_de_la_red(datos_lab):
    m = datos_lab["meraki"]
    _mx_en_18_con_red_en_26(m)
    for d in m["dispositivos"]["datos"]:
        d["firmware"] = "wired-26-1-7-1"
    h = _por_id(reglas_meraki(m))["MRK-08"]
    assert h.estado == "cumple" and "corren los equipos" in h.evidencia


def _l3(*reglas):
    return {
        "ok": True,
        "datos": {
            "rules": [
                *reglas,
                {
                    "policy": "allow",
                    "comment": "Default rule",
                    "protocol": "Any",
                    "srcCidr": "Any",
                    "destCidr": "Any",
                    "destPort": "Any",
                },
            ]
        },
    }


def test_mrk09_cumple_con_deny_any_antes_de_la_regla_por_defecto(datos_lab):
    m = datos_lab["meraki"]
    m["firewall_l3"] = _l3(
        {
            "policy": "deny",
            "protocol": "any",
            "srcCidr": "Any",
            "destCidr": "10.40.30.0/24",
            "destPort": "Any",
        },
        {
            "policy": "deny",
            "protocol": "any",
            "srcCidr": "Any",
            "destCidr": "Any",
            "destPort": "Any",
        },
    )
    assert _por_id(reglas_meraki(m))["MRK-09"].estado == "cumple"


def test_mrk09_lista_negra_sigue_siendo_falla(datos_lab):
    m = datos_lab["meraki"]
    m["firewall_l3"] = _l3(
        {
            "policy": "deny",
            "protocol": "any",
            "srcCidr": "Any",
            "destCidr": "10.40.30.0/24",
            "destPort": "Any",
        }
    )
    h = _por_id(reglas_meraki(m))["MRK-09"]
    assert h.estado == "falla" and h.severidad == "Media"


def test_mrk23_fin_de_soporte(datos_lab):
    m = datos_lab["meraki"]
    m["dispositivos"]["datos"] += [
        {"name": "NE-LAB-AP1-P1", "model": "MR42", "networkId": "N_1"},
        {"name": "Perimetral 1", "model": "MS120-24", "networkId": "N_1"},
    ]
    h = _por_id(reglas_meraki(m))
    assert h["MRK-23-MR42"].estado == "falla" and h["MRK-23-MR42"].severidad == "Alta"
    assert "NE-LAB-AP1-P1" in h["MRK-23-MR42"].evidencia

    def esperada(fin):
        dias = (fin - date.today()).days
        return "Alta" if dias < 0 else "Media" if dias <= 365 else "Info"

    assert h["MRK-23-MX100"].severidad == esperada(date(2027, 2, 1))
    assert h["MRK-23-MS120-24"].severidad == esperada(date(2030, 3, 28))


def test_aceptacion_sin_firma_del_auditor_sigue_en_falla():
    firmado_por_otro = {**ACEPTA_MRK08, "aprobado_por": "Cristian (R2)"}
    (h,) = riesgos.aplicar([_falla()], [firmado_por_otro], date(2026, 10, 28))
    assert h.estado == "falla" and h.aceptacion.startswith("Aceptación sin firma del auditor")
    propuesto = {**ACEPTA_MRK08, "aprobado_por": "Giovanni (R4), propuesto por Cristian (R2)"}
    (h,) = riesgos.aplicar([_falla()], [propuesto], date(2026, 10, 28))
    assert h.estado == "riesgo_aceptado"


def test_aws09_se_acepta_solo_para_cursor_hasta_el_02_12():
    """06-11-2026 (Msg 67, `7fab9bd`): «Cursor» volvió a tener consola sin MFA y R2 lo propuso
    como riesgo aceptado hasta el 02-12; cubre solo a «Cursor»."""
    acept = {a["id"]: a for a in riesgos.cargar() if isinstance(a["id"], str)}
    assert acept["AWS-09"]["evidencia_igual"] == "Sin MFA: Cursor"
    assert str(acept["AWS-09"]["revisar_antes"]) == "2026-12-02"
    assert {"AWS-06", "AWS-11"} <= _ids(riesgos.cargar())


def test_mensaje_de_r3_va_a_su_buzon_con_el_numero_siguiente(tmp_path) -> None:
    from ne_auditoria.modelo import Hallazgo

    (tmp_path / "Isidora_R3.md").write_text(
        "x\n## Mensaje 1 — a\n\n## Mensaje 2 — b\n", encoding="utf-8"
    )
    h = Hallazgo("DSH-01", "dashboard", "EC2 QA", "API sin sesión", "falla", "Alta", "ev", "rec")
    mensajes = borradores_mensajes([h], "2026-10-30", "QA", tmp_path)
    assert list(mensajes) == ["Isidora_R3.md"]
    texto = mensajes["Isidora_R3.md"]
    assert "## Mensaje 3 —" in texto and "1 corrección de seguridad" in texto
    assert "sandbox (QA)" not in texto and "Se corrige en PRD" in texto


def test_numero_siguiente_usa_el_mas_alto_aunque_falte_uno(tmp_path) -> None:
    """Buzón de Cristian del 09/11: no existe el 37; contar encabezados daba 57, no 58."""
    from ne_auditoria.informe import siguiente_numero

    buzon = tmp_path / "Cristian_R2.md"
    buzon.write_text("x\r\n## Mensaje 1 — a\r\n\r\n## Mensaje 3 — c\r\n", encoding="utf-8")
    assert siguiente_numero(buzon) == 4
    assert siguiente_numero(tmp_path / "no_existe.md") == 1


def test_aceptaciones_del_04_11_calzan_solo_con_lo_aceptado():
    """DSH-02 (NOC), AAA-04 (RADIUS) y AWS-13 (IAM): cubren lo de hoy y nada nuevo."""
    from ne_auditoria import reglas

    hoy = date(2026, 11, 5)
    acept = riesgos.cargar()

    def estados(hs):
        return {h.id: h.estado for h in riesgos.aplicar(hs, acept, hoy) if h.estado != "cumple"}

    cuentas = [
        {"usuario": n, "rol": "lector", "activa": True, "mfa": True, "ultimo_ingreso": "x"}
        for n in ("admin", "usuario1", "usuario2", "usuario3", "operador7")
    ]
    noc = reglas.reglas_noc_cuentas({"ok": True, "usuarios": cuentas}, "lab")
    assert estados([h for h in noc if h.id.startswith("DSH-02")]) == {
        "DSH-02-admin": "riesgo_aceptado",
        "DSH-02-usuario1": "riesgo_aceptado",
        "DSH-02-usuario2": "riesgo_aceptado",
        "DSH-02-usuario3": "riesgo_aceptado",
        "DSH-02-operador7": "falla",  # una genérica nueva no queda tapada
    }

    def aaa04(usuarios):
        det = {"clients_conf": "client x {}", "usuarios": usuarios}
        return [h for h in reglas.reglas_radius("radius", det) if h.id.startswith("AAA-04")]

    # 06-11 (Msg 67): R2 desactivó operador1/2 y se retiró la aceptación de AAA-04.
    assert estados(aaa04(["operador1", "operador2", "giovanni"])) == {"AAA-04-radius": "falla"}
    assert estados(aaa04(["giovanni", "cristian"])) == {}

    def aws13(nombres):
        us = [{"usuario": n, "politicas": ["AdministratorAccess"]} for n in nombres]
        return [reglas._aws_13(us, "cuenta")]

    hoy_admins = ["Isidora", "Giovanni", "Cursor", "Cristian", "Constanza"]
    assert estados(aws13(hoy_admins)) == {"AWS-13": "riesgo_aceptado"}
    assert estados(aws13(hoy_admins + ["Nuevo"])) == {"AWS-13": "falla"}
    vencido = riesgos.aplicar(aws13(hoy_admins), acept, date(2026, 12, 3))[0]
    assert vencido.estado == "falla" and vencido.aceptacion.startswith("Aceptación VENCIDA")
