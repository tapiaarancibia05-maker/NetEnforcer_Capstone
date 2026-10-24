"""Pruebas de las guardas, el registro y el lector del buzón (sin AWS ni Meraki reales)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from consola_r4 import inicio, nucleo  # noqa: E402

CFG = {"perfil_aws": "r4-giovanni", "usuario_iam": "Giovanni", "rama": "r4/giovanni"}


def test_identidad_aws_valida() -> None:
    arn = "arn:aws:iam::217722172106:user/Giovanni\n"
    assert nucleo.verificar_identidad_aws(CFG, salida=arn).endswith("user/Giovanni")


@pytest.mark.parametrize(
    "arn", ["arn:aws:iam::1:user/Cursor", "arn:aws:sts::1:assumed-role/x/Giovanni"]
)
def test_identidad_aws_ajena_se_rechaza(arn: str) -> None:
    with pytest.raises(nucleo.GuardaError):
        nucleo.verificar_identidad_aws(CFG, salida=arn)


def test_perfil_cursor_prohibido() -> None:
    with pytest.raises(nucleo.GuardaError):
        nucleo.verificar_identidad_aws({**CFG, "perfil_aws": "cursor"}, salida="x")


def test_rama_main_prohibida() -> None:
    with pytest.raises(nucleo.GuardaError):
        nucleo.verificar_rama(CFG, rama_actual="main\n")
    assert nucleo.verificar_rama(CFG, rama_actual="r4/giovanni\n") == "r4/giovanni"


def test_lectura_no_pide_confirmacion() -> None:
    ctx = nucleo.Contexto("PRD", {})
    assert nucleo.confirmar(nucleo.Riesgo.LECTURA, "ver estado", ctx) is True


def test_registro_jsonl(tmp_path: Path) -> None:
    reg = tmp_path / "registro.jsonl"
    nucleo.registrar("prueba", nucleo.Contexto("QA", {}), "ok", registro=reg)
    fila = json.loads(reg.read_text(encoding="utf-8").splitlines()[0])
    assert (fila["entorno"], fila["accion"], fila["resultado"]) == ("QA", "prueba", "ok")


def test_mensajes_nuevos(tmp_path: Path) -> None:
    buzon = tmp_path / "Giovanni_R4.md"
    buzon.write_text(
        "# Buzón\n\n## Mensaje 1 — Viejo\n\n| **Fecha** | 2026-09-25 |\n"
        "| **De** | Constanza (R1) |\n"
        "| **Estado** | `leído` |\n\n## Mensaje 2 — Nuevo\n\n| **Fecha** | 2026-10-24 |\n"
        "| **De** | Cristian (R2) |\n| **Estado** | `nuevo` |\n| **Asunto** | SoT |\n",
        encoding="utf-8",
    )
    nuevos = inicio.mensajes_nuevos(buzon)
    assert [(m["titulo"], m["De"], m["Asunto"]) for m in nuevos] == [
        ("Mensaje 2 — Nuevo", "Cristian (R2)", "SoT")
    ]
