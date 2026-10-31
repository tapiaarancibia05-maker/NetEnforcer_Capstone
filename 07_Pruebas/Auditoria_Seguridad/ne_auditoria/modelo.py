"""Modelo de hallazgos, severidades, responsables y referencias normativas."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

SEVERIDADES = ("Crítica", "Alta", "Media", "Baja", "Info")
ESTADOS = ("falla", "riesgo_aceptado", "compensado", "cumple", "no_verificable", "info")
# Estados que conservan la severidad: un riesgo aceptado sigue siendo un riesgo, con su nivel;
# un control compensado cubre el objetivo con otro mecanismo verificado y queda su riesgo residual.
CON_SEVERIDAD = ("falla", "riesgo_aceptado", "compensado")

# Quién corrige cada componente (acuerdo del equipo, 2026-10-13).
RESPONSABLES = {
    "ec2": "R1 (Constanza)",
    "frr": "R1 (Constanza)",
    "host": "R1 (Constanza)",
    "fw": "R4 (Giovanni)",
    "meraki": "R4 (Giovanni)",
    "radius": "R2 (Cristian)",
    "syslog": "R2 (Cristian)",
    "aws": "R2 (Cristian)",
    "github": "R2 (Cristian)",
    "dashboard": "R3 (Isidora)",
    "otro": "R1 (Constanza)",
}

# Normativa chilena (obligatoria). Textos cortos para la columna "legal".
NCG278 = "NCG 278 Superintendencia de Pensiones (sistema de gestión de seguridad y ciberseguridad)"
L21663 = "Ley 21.663 Marco de Ciberseguridad (servicio esencial: seguridad social)"
L21719 = "Ley 21.719 art. 14 quinquies (deber de seguridad; vigente desde 01-12-2026)"
L21459 = "Ley 21.459 Delitos informáticos (trazabilidad y evidencia)"


@dataclass
class Hallazgo:
    """Resultado de una comprobación sobre un equipo."""

    id: str
    componente: str
    equipo: str
    titulo: str
    estado: str
    severidad: str
    evidencia: str
    recomendacion: str = ""
    cis: str = ""
    nist: str = ""
    iso: str = ""
    legal: list[str] = field(default_factory=list)
    responsable: str = ""
    # Justificación, compensación, aprobación y fecha de revisión (solo en riesgo aceptado).
    aceptacion: str = ""

    def __post_init__(self) -> None:
        if self.estado not in ESTADOS:
            raise ValueError(f"estado inválido: {self.estado}")
        if self.severidad not in SEVERIDADES:
            raise ValueError(f"severidad inválida: {self.severidad}")
        if self.estado not in CON_SEVERIDAD:
            self.severidad = "Info"
        if not self.responsable:
            self.responsable = RESPONSABLES.get(self.componente, "R1 (Constanza)")

    def a_dict(self) -> dict:
        return asdict(self)


def orden_severidad(h: Hallazgo) -> tuple[int, int, str]:
    """Clave de orden: fallas, luego riesgos aceptados y el resto; dentro, severidad e id."""
    estado = CON_SEVERIDAD.index(h.estado) if h.estado in CON_SEVERIDAD else len(CON_SEVERIDAD)
    return (estado, SEVERIDADES.index(h.severidad), h.id)
