"""Informe HTML, CSV y borradores de mensajes."""

import json
import re

import auditoria


def test_flujo_completo_desde_json(tmp_path, datos_lab):
    datos = tmp_path / "datos.json"
    datos.write_text(json.dumps(datos_lab), encoding="utf-8")
    assert auditoria.main(["--desde-json", str(datos)]) == 0

    html = (tmp_path / "informe.html").read_text(encoding="utf-8")
    assert "<title>Auditoría de seguridad NetEnforcer</title>" in html
    assert "FW-01-fw1" in html and "R4 (Giovanni)" in html
    assert "</script><script>" in html  # el JSON embebido no rompe la etiqueta

    csv = (tmp_path / "correcciones.csv").read_text(encoding="utf-8-sig")
    assert csv.splitlines()[0].startswith("id;componente;equipo")
    assert ";pendiente" in csv

    for archivo in ("Constanza_R1.md", "Cristian_R2.md", "Giovanni_R4.md"):
        texto = (tmp_path / f"mensaje_para_{archivo}").read_text(encoding="utf-8")
        assert "| **Estado** | `nuevo` |" in texto
        assert "Hallazgos de la auditoría de seguridad (QA)" in texto
    # El número sigue al último mensaje del buzón real (crece con el tiempo): solo su formato.
    assert re.match(
        r"## Mensaje \d+ — ",
        (tmp_path / "mensaje_para_Constanza_R1.md").read_text(encoding="utf-8"),
    )


def test_informe_no_contiene_secretos(tmp_path, datos_lab):
    datos_lab["ec2"]["contenedores"]["lista"][0]["detalle"]["running"] += "password <oculto>\n"
    datos = tmp_path / "datos.json"
    datos.write_text(json.dumps(datos_lab), encoding="utf-8")
    auditoria.main(["--desde-json", str(datos)])
    salida = "".join(
        p.read_text(encoding="utf-8-sig") for p in tmp_path.glob("*") if p.suffix != ".json"
    )
    # "testing123" sí puede aparecer: es el valor de ejemplo público de FreeRADIUS que se reporta.
    for secreto in ("PSK-REAL", "LabOp1!", "LabOp2!"):
        assert secreto not in salida
