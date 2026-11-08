"""Pruebas del inicio de sesión y de la reconexión AWS (sin Git, AWS ni Meraki reales)."""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from consola_r4 import inicio, nucleo, preauditoria  # noqa: E402

CFG = {"perfil_aws": "r4-giovanni", "usuario_iam": "Giovanni", "rama": "r4/giovanni"}
ARN = "arn:aws:iam::1:user/Giovanni"


def _verificador(errores: list[Exception]) -> Any:
    """Lanza los errores en orden y después devuelve el ARN."""

    def verificar(cfg: dict[str, Any]) -> str:
        if errores:
            raise errores.pop(0)
        return ARN

    return verificar


def test_sesion_vencida_se_recupera_con_aws_login() -> None:
    logins: list[str] = []
    arn = nucleo.asegurar_sesion_aws(
        CFG,
        preguntar=lambda *a, **k: "s",
        login=lambda cfg: logins.append(cfg["perfil_aws"]) or 0,
        verificar=_verificador([nucleo.SesionAwsVencida("vencida")]),
    )
    assert arn == ARN and logins == ["r4-giovanni"]


def test_sesion_vencida_se_puede_omitir() -> None:
    arn = nucleo.asegurar_sesion_aws(
        CFG,
        preguntar=lambda *a, **k: "o",
        login=lambda cfg: pytest.fail("no debe ejecutar aws login"),
        verificar=_verificador([nucleo.SesionAwsVencida("vencida")]),
    )
    assert arn is None


def test_identidad_ajena_sigue_cerrando() -> None:
    with pytest.raises(nucleo.GuardaError):
        nucleo.asegurar_sesion_aws(
            CFG,
            preguntar=lambda *a, **k: "s",
            login=lambda cfg: 0,
            verificar=_verificador([nucleo.GuardaError("Identidad AWS inesperada")]),
        )


def test_alertas_commits_sin_pr_e_ia() -> None:
    sep, fin = "\x1f", "\x1e\n"
    log = (
        f"aaa{sep}Gioborga{sep}Merge pull request #9{sep}p1 p2{sep}{fin}"
        f"bbb{sep}Gioborga{sep}docs: rama{sep}p3{sep}{fin}"
        f"ccc{sep}cristian{sep}feat: directo{sep}aaa{sep}Co-authored-by: Cursor <x@y>{fin}"
    )
    filas = inicio.alertas_commits(inicio.parsear_log(log), {"aaa", "ccc"})
    assert [f["alertas"] for f in filas] == ["", "", "sin PR, atribución de IA"]


def test_mensajes_en_diff() -> None:
    diff = (
        "+++ b/09_Planificacion/Mensajes_Equipo/Giovanni_R4.md\n"
        "+## Mensaje 9 — SoT de QA\n+| **De** | Cristian (R2) |\n"
        "+| **Asunto** | Promover qa/sot |\n"
    )
    assert inicio.mensajes_en_diff(diff) == [
        {
            "buzon": "Giovanni_R4",
            "titulo": "Mensaje 9 — SoT de QA",
            "de": "Cristian (R2)",
            "asunto": "Promover qa/sot",
        }
    ]


def test_notas_claudeai_pendientes(tmp_path: Path) -> None:
    tablero = tmp_path / "TABLERO.md"
    tablero.write_text("x", encoding="utf-8")
    vieja, nueva = tmp_path / "claudeai_2026-10-21.md", tmp_path / "claudeai_2026-10-25.md"
    for nota in (vieja, nueva):
        nota.write_text("x", encoding="utf-8")
    t = tablero.stat().st_mtime
    os.utime(vieja, (t - 100, t - 100))
    os.utime(nueva, (t + 100, t + 100))
    assert inicio.notas_claudeai_pendientes(tmp_path, tablero) == ["claudeai_2026-10-25.md"]


def test_tablero_resumen(tmp_path: Path) -> None:
    tablero = tmp_path / "TABLERO.md"
    tablero.write_text(
        "**Última actualización:** sábado 24\n**Fase actual:** Fase 2\n"
        "**Plan vigente (24/10):** 4 pruebas de **drift**\n\n### 3.0-bis Pendientes\n"
        "- [ ] PR a `main`\n- [x] hecho\n- [ ] A5 MFA\n\n### 3.1 Otros\n- [ ] fuera\n",
        encoding="utf-8",
    )
    r = inicio.tablero_resumen(tablero)
    assert (r["ultima_actualizacion"], r["fase"], r["plan"]) == (
        "sábado 24",
        "Fase 2",
        "4 pruebas de drift",
    )
    assert r["pendientes"] == ["PR a main", "A5 MFA"]
    assert (r["hoy_titulo"], r["hoy"]) == ("", [])


def test_tablero_resumen_lee_la_seccion_de_hoy(tmp_path: Path) -> None:
    tablero = tmp_path / "TABLERO.md"
    tablero.write_text(
        "## 0-hoy. Estado al 03/11 (14:40) — qué sigue\n\n- **Reunión:** 20:00\n"
        "- Git: `main` al día\n  - sub-viñeta que no entra\n\n## 0-ayer. Estado\n- fuera\n",
        encoding="utf-8",
    )
    r = inicio.tablero_resumen(tablero)
    assert r["hoy_titulo"] == "Estado al 03/11 (14:40) — qué sigue"
    assert r["hoy"] == ["Reunión: 20:00", "Git: main al día"]


def _datos() -> dict[str, Any]:
    return {
        "entorno": "QA",
        "git": {
            "rama_actual": "r4/giovanni",
            "commits_nuevos_main": [],
            "rama_atras_de_main": "0",
            "rama_adelante_de_main": "7",
            "cambios_sin_commit": [],
        },
        "mensajes_nuevos": [],
        "ec2": [],
        "meraki": {"licencia": "License Required", "equipos": [{"estado": "online"}]},
    }


def test_crear_nota_con_plantilla(tmp_path: Path) -> None:
    (tmp_path / "_PLANTILLA.md").write_text(
        "# Sesión Claude Code — AAAA-MM-DD HH:MM\n\n## Qué se hizo\n- \n\n## Decisiones\n- \n",
        encoding="utf-8",
    )
    (tmp_path / "2026-10-24_1230_git.md").write_text("foto de Git", encoding="utf-8")
    ruta, nueva = inicio.crear_nota(_datos(), tmp_path, datetime(2026, 10, 24, 15, 5))
    texto = ruta.read_text(encoding="utf-8")
    assert nueva and ruta.name == "2026-10-24_1505.md"
    assert (
        "2026-10-24 15:05" in texto and "15:05 inicio" in texto and "EC2: sin sesión AWS" in texto
    )
    assert "1/1 online" in texto and "## Decisiones\n- \n" in texto


def test_segundo_inicio_actualiza_la_nota_de_hoy(tmp_path: Path) -> None:
    nota = tmp_path / "2026-10-24_1355.md"
    nota.write_text("# Sesión\n\n## Qué se hizo\n- algo previo\n", encoding="utf-8")
    ruta, nueva = inicio.crear_nota(_datos(), tmp_path, datetime(2026, 10, 24, 16, 0))
    texto = ruta.read_text(encoding="utf-8")
    assert ruta == nota and not nueva
    assert "16:00 inicio" in texto and "- algo previo" in texto
    assert len(list(tmp_path.glob("*.md"))) == 1


def test_preauditoria_parcial_sin_ec2() -> None:
    catalogo = [
        {"id": "F1", "nivel": "N", "verificacion": "fw_forward_drop", "equipos": ["fw1"]},
        {"id": "R3", "nivel": "B", "verificacion": "ospf_lan_pasivas", "equipos": ["r3"]},
        {"id": "A3", "nivel": "N", "verificacion": "cloudtrail_activo", "equipos": []},
        {"id": "A5", "nivel": "B", "verificacion": "iam_mfa", "equipos": []},
    ]
    hechos = {
        "ec2": {},
        "aws": {"cloudtrail": True, "iam": [{"usuario": "otro", "mfa": False}]},
        "meraki": {},
    }
    filas = preauditoria.evaluar(catalogo, hechos)
    assert [f["cumple"] for f in filas] == [None, None, True, False]
    assert preauditoria.totales(filas) == (
        "1/2 controles cumplen · normativos 1/1 · 2 no verificables"
    )


def _nota(sesiones: Path, nombre: str, puntos: list[str]) -> None:
    cuerpo = "\n".join(f"- {p}" for p in puntos)
    (sesiones / nombre).write_text(
        f"# Nota\n\n## Qué se hizo\n{cuerpo}\n\n## Decisiones\n- x\n", "utf-8"
    )


def test_nota_vigente_avisa_si_el_tablero_es_anterior(tmp_path: Path) -> None:
    tablero = tmp_path / "TABLERO.md"
    tablero.write_text("x", encoding="utf-8")
    hace_un_dia = time.time() - 86400
    os.utime(tablero, (hace_un_dia, hace_un_dia))
    hoy = time.strftime("%Y-%m-%d_%H%M")
    _nota(tmp_path, "2020-01-01_0900.md", ["vieja"])
    _nota(tmp_path, f"{hoy}.md", ["pauta v16", "20:30 inicio (consola R4, PRD) · Git: 0"])
    _nota(tmp_path, f"{hoy}_git.md", ["no es nota de sesión"])
    r = inicio.nota_vigente(tmp_path, tablero)
    assert r["archivo"] == f"{hoy}.md"
    assert r["puntos"] == ["pauta v16"]
    assert r["tablero_atrasado"] is True


def test_nota_vigente_trae_pendientes_y_bloqueos(tmp_path: Path) -> None:
    tablero = tmp_path / "TABLERO.md"
    tablero.write_text("x", encoding="utf-8")
    (tmp_path / "2026-11-04_2054.md").write_text(
        "# Nota\n\n## Qué se hizo\n- hecho\n\n## Pendientes y bloqueos\n"
        "- **Auditoría PRD** mañana\n- \n- prueba en `fwa`\n\n"
        "## Estado de las EC2 al cerrar\n- x\n",
        encoding="utf-8",
    )
    r = inicio.nota_vigente(tmp_path, tablero)
    assert r["pendientes"] == ["Auditoría PRD mañana", "prueba en fwa"]
    assert r["puntos"] == ["hecho"]


def test_nota_vigente_sin_avisar_si_solo_hay_lineas_de_la_consola(tmp_path: Path) -> None:
    tablero = tmp_path / "TABLERO.md"
    _nota(tmp_path, "2020-01-01_0900.md", ["08:00 inicio (consola R4, QA) · Git: 0"])
    tablero.write_text("x", encoding="utf-8")
    r = inicio.nota_vigente(tmp_path, tablero)
    assert r["puntos"] == [] and r["tablero_atrasado"] is False
    assert inicio.nota_vigente(tmp_path / "no-existe", tablero) == {}
