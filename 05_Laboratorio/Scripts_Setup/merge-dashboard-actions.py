#!/usr/bin/env python3
"""Restaura UI de 4 botones (bak) y porta fixes Meraki/HA del HTML NOC actual.

Uso en EC2:
  python3 merge-dashboard-actions.py \\
    --bak /var/www/netenforcer-dashboard/index.html.bak-pre-no-todrift-20261027234909 \\
    --cur /var/www/netenforcer-dashboard/index.html \\
    --out /var/www/netenforcer-dashboard/index.html
"""

from __future__ import annotations

import argparse
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path


def _extract(src: str, pattern: str, flags: int = re.DOTALL) -> str | None:
    m = re.search(pattern, src, flags)
    return m.group(0) if m else None


def merge(bak: str, cur: str) -> str:
    """Parte de bak (botones/modal) e inyecta topología Meraki/HA de cur."""
    bak = bak.replace("\r\n", "\n").replace("\r", "\n")
    cur = cur.replace("\r\n", "\n").replace("\r", "\n")
    text = bak

    # --- refreshAll con try/finally del NOC actual ---
    cur_refresh = _extract(cur, r"  async function refreshAll\(\).*?\n  (?=function |const |async function )")
    bak_refresh = _extract(text, r"  async function refreshAll\(\).*?\n  (?=function |const |async function )")
    if cur_refresh and bak_refresh and "finally" in cur_refresh:
        # Mantener fetch de /api/sot del bak si cur no lo tiene
        if "/api/sot" in bak_refresh and "/api/sot" not in cur_refresh:
            # Preferir bak refresh (ya pide /api/sot) pero asegurar try/finally
            if "finally" not in bak_refresh:
                patched = bak_refresh.replace(
                    "    live.loading = true;\n",
                    "    live.loading = true;\n    try {\n",
                    1,
                )
                if "live.loading = false;" in patched and "finally" not in patched:
                    patched = patched.replace(
                        "    live.loading = false;",
                        "    } catch (e) {\n"
                        "      live.error = (e && e.message) || 'sin respuesta';\n"
                        "      console.error('refreshAll', e);\n"
                        "    } finally {\n"
                        "      live.loading = false;\n"
                        "    }",
                        1,
                    )
                text = text.replace(bak_refresh, patched, 1)
        else:
            text = text.replace(bak_refresh, cur_refresh, 1)
            # Si cur no pedía /api/sot, reinyectar en Promise.allSettled
            if "/api/sot" not in cur_refresh and "getJSON('/api/sot')" not in text[
                text.find("async function refreshAll") : text.find("async function refreshAll") + 2500
            ]:
                text = text.replace(
                    "getJSON('/api/attribution')]);",
                    "getJSON('/api/attribution'), getJSON('/api/sot')]);",
                    1,
                )
                text = text.replace(
                    "const [dv, tp, at] = await Promise.allSettled",
                    "const [dv, tp, at, sv] = await Promise.allSettled",
                    1,
                )
                if "if (sv.status === 'fulfilled')" not in text:
                    text = text.replace(
                        "if (at.status === 'fulfilled') live.attrib = at.value;",
                        "if (at.status === 'fulfilled') live.attrib = at.value;\n"
                        "      if (sv && sv.status === 'fulfilled') live.sot = sv.value;",
                        1,
                    )

    # --- call site addMerakiNodes(nodes, links) ---
    text = text.replace(
        "addMerakiNodes(tp.value.nodes || []);",
        "addMerakiNodes(tp.value.nodes || [], tp.value.links || []);",
    )

    # --- merakiLink con LLDP ---
    cur_ml = _extract(cur, r"  function merakiLink\(l\)\{.*?\n  \}\n")
    bak_ml = _extract(text, r"  function merakiLink\(l\)\{.*?\n  \}\n")
    if cur_ml and bak_ml and "lldp" in cur_ml:
        text = text.replace(bak_ml, cur_ml, 1)
    elif bak_ml and "lldp" not in bak_ml:
        text = text.replace(
            bak_ml,
            bak_ml.replace(
                "    if (l.id === 'meraki-lab') return { ...l, a:'isp', b:'gw' };   // el túnel IPsec entra al sitio por el router ISP\n",
                "    if (l.id === 'meraki-lab') return { ...l, a:'isp', b:'gw' };   // el túnel IPsec entra al sitio por el router ISP\n"
                "    if (l.source === 'lldp' && String(l.a || '').startsWith('meraki-') "
                "&& String(l.b || '').startsWith('meraki-')) {\n"
                "      return { ...l, subnet: l.subnet || 'LLDP' };\n"
                "    }\n",
                1,
            ),
            1,
        )

    # --- addMerakiNodes + fitMerakiSiteZone desde cur ---
    cur_block = _extract(
        cur,
        r"  function addMerakiNodes\([\s\S]*?\n  function addLabNodes\(",
    )
    bak_block = _extract(
        text,
        r"  function addMerakiNodes\([\s\S]*?\n  function addLabNodes\(",
    )
    if cur_block and bak_block and "fitMerakiSiteZone" in cur_block:
        text = text.replace(bak_block, cur_block, 1)
    elif not bak_block and cur_block:
        # bak sin bloque reconocible: insertar antes de addLabNodes
        text = text.replace("  function addLabNodes(", cur_block, 1)

    # --- HA_KIND a nivel módulo (fix CONECTANDO) ---
    if "const HA_KIND = {" not in text.split("function applyHaLayout")[0]:
        text = text.replace(
            "  let haLayoutDone = false;\n  function applyHaLayout(nodes, saved){",
            "  const HA_KIND = { 'db-sot':'server', radius:'server', syslog:'server', "
            "'host-aaa':'host', fw1:'firewall', 'sw-transito-aaa':'switch' };\n"
            "  let haLayoutDone = false;\n  function applyHaLayout(nodes, saved){",
            1,
        )
        text = re.sub(
            r"    const HA_KIND = \{[^}]+\};\n",
            "",
            text,
            count=1,
        )

    # bump cache de posiciones + marco site alto
    text = text.replace("ne-topo-pos-v7", "ne-topo-pos-v9")
    text = text.replace("ne-topo-pos-v8", "ne-topo-pos-v9")
    text = re.sub(
        r"\{ id:'site', cls:'site', x:\d+, y:\d+, w:\d+, h:\d+,",
        "{ id:'site', cls:'site', x:1100, y:250, w:460, h:780,",
        text,
        count=1,
    )
    return text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bak", type=Path, required=True)
    parser.add_argument("--cur", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--also", action="append", default=[])
    args = parser.parse_args()

    bak = args.bak.read_text(encoding="utf-8")
    cur = args.cur.read_text(encoding="utf-8")
    if "openSotUpdate" not in bak or "openRollback" not in bak:
        raise SystemExit("bak no tiene openSotUpdate/openRollback")
    if "Actualizar SoT" not in bak:
        raise SystemExit("bak no tiene botón Actualizar SoT")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if args.out.exists():
        shutil.copy2(args.out, args.out.with_suffix(args.out.suffix + f".pre-merge-{stamp}"))

    out = merge(bak, cur)
    for needle in ("openSotUpdate", "openRollback", "Actualizar SoT", "Exportar evidencia"):
        if needle not in out:
            raise SystemExit(f"merge perdió '{needle}'")
    args.out.write_text(out, encoding="utf-8")
    print(f"OK → {args.out} ({args.out.stat().st_size} bytes)")
    for also in args.also:
        dest = Path(also)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding="utf-8")
        print(f"OK → {dest}")


if __name__ == "__main__":
    main()
