"""LCS (Longest Common Subsequence) sobre listas de líneas.

LCS es la subsecuencia común más larga conservando el orden. Aquí cada
«símbolo» es una línea de config. Sirve para saber qué se mantuvo y, por
diferencia, qué se agregó o se quitó (drift).
"""

from __future__ import annotations

from typing import Literal

Opcode = tuple[Literal["equal", "delete", "insert"], str]


def line_opcodes(sot: list[str], running: list[str]) -> list[Opcode]:
    """Compara SoT vs running usando tabla LCS.

    Args:
        sot: Líneas de la fuente de verdad.
        running: Líneas extraídas del equipo.

    Returns:
        Lista de (operación, línea). `delete` = solo en SoT (falta en el
        equipo). `insert` = solo en running (no autorizado o no versionado).
    """
    n, m = len(sot), len(running)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if sot[i - 1] == running[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    ops: list[Opcode] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and sot[i - 1] == running[j - 1]:
            ops.append(("equal", sot[i - 1]))
            i -= 1
            j -= 1
        elif j > 0 and (i == 0 or dp[i][j - 1] >= dp[i - 1][j]):
            ops.append(("insert", running[j - 1]))
            j -= 1
        else:
            ops.append(("delete", sot[i - 1]))
            i -= 1
    ops.reverse()
    return ops
