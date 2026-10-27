"""Carga un registro de acciones (JSON Lines) en la base histórica SQLite.

Uso (desde la carpeta registro_acciones):
    python cargar_registro.py                  # carga acciones_prueba.jsonl en acciones.db
    python cargar_registro.py ejemplo_registro_dashboard.jsonl
    python cargar_registro.py registro.jsonl --db otra.db

Se puede ejecutar varias veces sobre el mismo archivo: las filas cuyo id ya está en
la base se omiten. La base solo admite agregar filas (ver esquema.sql).
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
OBLIGATORIOS = ("id", "ts", "action", "device_id", "result", "http_status")
COLUMNAS = (
    "id",
    "ts",
    "action",
    "device_id",
    "user",
    "note",
    "trigger_mode",
    "client_ip",
    "result",
    "http_status",
    "detail",
    "status_before",
    "status_after",
    "sot_commit_before",
    "sot_commit_after",
    "reviewed_last_check",
    "lines_removed",
    "lines_restored",
)


def fila(rec):
    faltan = [k for k in OBLIGATORIOS if rec.get(k) in (None, "")]
    if faltan:
        raise ValueError("faltan campos: " + ", ".join(faltan))
    return (
        rec["id"],
        rec["ts"],
        rec["action"],
        rec["device_id"],
        rec.get("user") or "",
        rec.get("note") or "",
        rec.get("trigger") or "",
        rec.get("client_ip"),
        rec["result"],
        int(rec["http_status"]),
        rec.get("detail"),
        rec.get("status_before"),
        rec.get("status_after"),
        rec.get("sot_commit_before"),
        rec.get("sot_commit_after"),
        rec.get("reviewed_last_check"),
        json.dumps(rec.get("lines_removed") or [], ensure_ascii=False),
        json.dumps(rec.get("lines_restored") or [], ensure_ascii=False),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("registro", nargs="?", default=str(AQUI / "acciones_prueba.jsonl"))
    ap.add_argument("--db", default=str(AQUI / "acciones.db"))
    args = ap.parse_args()
    sys.stdout.reconfigure(errors="replace")  # consolas de Windows (cp1252) no cortan el resumen

    con = sqlite3.connect(args.db)
    con.executescript((AQUI / "esquema.sql").read_text(encoding="utf-8"))
    nuevas = repetidas = 0
    errores = []
    sql = f"INSERT INTO acciones ({', '.join(COLUMNAS)}) VALUES ({', '.join('?' * len(COLUMNAS))})"
    with open(args.registro, encoding="utf-8") as f:
        for n, linea in enumerate(f, 1):
            if not linea.strip():
                continue
            try:
                rec = json.loads(linea)
                if con.execute("SELECT 1 FROM acciones WHERE id = ?", (rec.get("id"),)).fetchone():
                    repetidas += 1
                    continue
                con.execute(sql, fila(rec))
                nuevas += 1
            except (ValueError, sqlite3.Error) as e:
                errores.append(f"línea {n}: {e}")
    con.commit()

    print(f"{args.registro} -> {args.db}:")
    print(f"  {nuevas} nuevas, {repetidas} ya cargadas, {len(errores)} con error")
    for e in errores:
        print("  " + e)
    print("\nResumen por acción y resultado:")
    for accion, resultado, total in con.execute(
        "SELECT action, result, COUNT(*) FROM acciones"
        " GROUP BY action, result ORDER BY action, result"
    ):
        print(f"  {accion:<11} {resultado:<10} {total}")
    print("\nÚltimas 5 acciones:")
    for row in con.execute(
        "SELECT ts, id, action, device_id, user, result FROM acciones ORDER BY ts DESC LIMIT 5"
    ):
        print("  " + " · ".join(str(x) for x in row))
    con.close()
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
