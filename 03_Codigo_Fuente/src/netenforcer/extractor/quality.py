"""Filtros de calidad del extract (evitar drift falso por lecturas incompletas)."""

from __future__ import annotations


def extract_line_count(text: str) -> int:
    """Cuenta líneas no vacías (aprox. tamaño útil del extract)."""
    return sum(1 for line in text.splitlines() if line.strip())


def is_extract_incomplete(extract_text: str, sot_text: str, *, min_ratio: float = 0.5) -> bool:
    """True si el extract es vacío o mucho más corto que la SoT.

    Args:
        extract_text: Running-config recién leída.
        sot_text: Baseline SoT del mismo host.
        min_ratio: Umbral líneas extract / líneas SoT (Msg 53 alt. A: ~50 %).

    Returns:
        True → no guardar como último extract (evitar drift falso masivo).
    """
    extract_n = extract_line_count(extract_text)
    sot_n = extract_line_count(sot_text)
    if extract_n == 0:
        return True
    if sot_n <= 0:
        return False
    return (extract_n / sot_n) < min_ratio
