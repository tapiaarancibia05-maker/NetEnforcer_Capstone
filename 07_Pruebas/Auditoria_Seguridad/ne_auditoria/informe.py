"""Salidas de la auditoría: informe HTML con filtros, CSV de correcciones y mensajes."""

from __future__ import annotations

import csv
import html
import json
import re
from collections import Counter
from pathlib import Path

from .modelo import SEVERIDADES, Hallazgo, orden_severidad

NOMBRE_ARCHIVO_BUZON = {
    "R1 (Constanza)": "Constanza_R1.md",
    "R2 (Cristian)": "Cristian_R2.md",
    "R3 (Isidora)": "Isidora_R3.md",
    "R4 (Giovanni)": "Giovanni_R4.md",
}


def escribir_csv(hallazgos: list[Hallazgo], ruta: Path) -> None:
    campos = [
        "id",
        "componente",
        "equipo",
        "titulo",
        "estado",
        "severidad",
        "responsable",
        "evidencia",
        "recomendacion",
        "cis",
        "nist",
        "iso",
        "legal",
        "estado_correccion",
        "aceptacion",
    ]
    with ruta.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        w.writeheader()
        for h in sorted(hallazgos, key=orden_severidad):
            fila = h.a_dict()
            fila["legal"] = " | ".join(h.legal)
            fila["estado_correccion"] = {
                "falla": "pendiente",
                "riesgo_aceptado": "aceptado",
                "compensado": "compensado",
            }.get(h.estado, "")
            w.writerow({k: fila.get(k, "") for k in campos})


def siguiente_numero(buzon: Path) -> int:
    """Número del próximo mensaje: el más alto del buzón + 1.

    Contar encabezados falla si falta un número: en el buzón de Cristian no existe el 37, y el
    09/11 la auditoría propuso el 57 cuando correspondía el 58.
    """
    if not buzon.is_file():
        return 1
    numeros = re.findall(r"(?m)^## Mensaje (\d+)", buzon.read_text(encoding="utf-8"))
    return max((int(n) for n in numeros), default=0) + 1


def borradores_mensajes(
    hallazgos: list[Hallazgo], fecha: str, entorno: str, buzones: Path | None = None
) -> dict[str, str]:
    """Un borrador de mensaje por responsable, con el formato del buzón del equipo."""
    por_resp: dict[str, list[Hallazgo]] = {}
    for h in sorted(hallazgos, key=orden_severidad):
        if h.estado == "falla":
            por_resp.setdefault(h.responsable, []).append(h)
    mensajes = {}
    for resp, lista in por_resp.items():
        archivo = NOMBRE_ARCHIVO_BUZON.get(resp, resp)
        n = siguiente_numero(buzones / archivo) if buzones else 1
        conteo = Counter(h.severidad for h in lista)
        resumen = ", ".join(f"{conteo[s]} {s.lower()}" for s in SEVERIDADES if conteo[s])
        lineas = [
            f"## Mensaje {n} — Hallazgos de la auditoría de seguridad ({entorno})",
            "",
            "| Campo | Valor |",
            "|-------|-------|",
            f"| **Fecha** | {fecha} |",
            "| **De** | Giovanni (R4) |",
            "| **Estado** | `nuevo` |",
            f"| **Asunto** | {len(lista)} "
            f"{'corrección' if len(lista) == 1 else 'correcciones'} de seguridad a tu cargo "
            f"({resumen}) |",
            "",
            f"### Hola {resp.split('(')[-1].rstrip(')')}",
            "",
            f"La auditoría automatizada (solo lectura) del entorno **{entorno}** encontró estos "
            "puntos en equipos a tu cargo, según el acuerdo de responsables del equipo. "
            "El informe completo, con evidencia y referencias legales, lo comparto por WhatsApp "
            "(no va al repositorio porque describe debilidades).",
            "",
            "| ID | Equipo | Hallazgo | Severidad | Qué hacer |",
            "|----|--------|----------|-----------|-----------|",
        ]
        for h in lista:
            lineas.append(
                f"| {h.id} | {h.equipo} | {h.titulo} | {h.severidad} | "
                f"{h.recomendacion.replace('|', '/')} |"
            )
        lineas += [
            "",
            "### Cómo seguimos",
            "",
            "1. Se corrige en PRD (producción), con aviso previo al equipo por WhatsApp.",
            "2. Cada cambio en el lab actualiza la SoT de común acuerdo (ticket CHG).",
            "3. Cuando termines, vuelvo a correr la auditoría para confirmar el cierre.",
            "",
            "---",
            "",
            f"*Fin del mensaje {n}.*",
            "",
        ]
        mensajes[archivo] = "\n".join(lineas)
    return mensajes


_CSS = """
:root{--bg:#f7f8fa;--card:#fff;--tx:#1d2330;--mut:#5d6677;--bd:#dde2ea;
--crit:#b3261e;--alta:#d9480f;--media:#b7791f;--baja:#2b6cb0;--ok:#2f855a;--nv:#718096}
@media (prefers-color-scheme:dark){:root{--bg:#14171c;--card:#1d2128;--tx:#e6e9ef;--mut:#9aa3b2;
--bd:#2d333d}}
*{box-sizing:border-box}body{margin:0;padding:24px 16px;background:var(--bg);color:var(--tx);
font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1200px;margin:0 auto}h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--mut);margin:0 0 20px}.grid{display:grid;grid-template-columns:
repeat(auto-fit,minmax(140px,1fr));gap:12px;margin-bottom:20px}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:12px 14px}
.card b{display:block;font-size:24px}.card span{color:var(--mut);font-size:12px}
.filtros{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
select,input{padding:6px 8px;border:1px solid var(--bd);border-radius:6px;background:var(--card);
color:var(--tx)}input{flex:1;min-width:180px}
.tabla{overflow-x:auto;background:var(--card);border:1px solid var(--bd);border-radius:10px}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px 10px;
border-bottom:1px solid var(--bd);vertical-align:top}th{font-size:12px;color:var(--mut)}
tr.fila{cursor:pointer}tr.det td{background:var(--bg);font-size:13px}
.sev{font-weight:600;padding:2px 8px;border-radius:999px;color:#fff;font-size:12px;
white-space:nowrap}.Crítica{background:var(--crit)}.Alta{background:var(--alta)}
.Media{background:var(--media)}.Baja{background:var(--baja)}.Info{background:var(--nv)}
.est-cumple{color:var(--ok)}.est-falla{color:var(--crit)}.est-no_verificable{color:var(--nv)}
.est-riesgo_aceptado{color:var(--media)}.est-compensado{color:var(--baja)}
.ref{color:var(--mut)}code{font-size:12px}
@media print{:root{--bg:#f7f8fa;--card:#fff;--tx:#1d2330;--mut:#5d6677;--bd:#dde2ea}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{padding:0;font-size:11px}.filtros,#ayuda{display:none}
.tabla{border:0;overflow:visible}tr{break-inside:avoid}.grid{grid-template-columns:repeat(4,1fr)}}
"""

_JS = """
const D=JSON.parse(document.getElementById('datos').textContent);
const $=s=>document.querySelector(s);const esc=t=>String(t??'').replace(/[&<>"]/g,
c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function opciones(id,campo){const v=[...new Set(D.map(h=>h[campo]))].sort();
$(id).innerHTML='<option value="">Todos</option>'+v.map(x=>`<option>${esc(x)}</option>`).join('');}
[['#f-sev','severidad'],['#f-comp','componente'],['#f-resp','responsable'],
['#f-est','estado']].forEach(([i,c])=>opciones(i,c));
// Modo impresión (informe.html#imprimir → PDF): todo lo que no cumple, con el detalle abierto.
const IMPR=location.hash==='#imprimir';$('#f-est').value=IMPR?'':'falla';
function pintar(){const f={severidad:$('#f-sev').value,componente:$('#f-comp').value,
responsable:$('#f-resp').value,estado:$('#f-est').value},q=$('#f-q').value.toLowerCase();
const filas=D.filter(h=>Object.entries(f).every(([k,v])=>!v||h[k]===v)&&
(!q||JSON.stringify(h).toLowerCase().includes(q))&&!(IMPR&&['cumple','info'].includes(h.estado)));
$('#n').textContent=filas.length;
$('#cuerpo').innerHTML=filas.map((h,i)=>`<tr class="fila" data-i="${i}">
<td><code>${esc(h.id)}</code></td><td>${esc(h.equipo)}</td><td>${esc(h.titulo)}</td>
<td><span class="sev ${esc(h.severidad)}">${esc(h.severidad)}</span></td>
<td class="est-${esc(h.estado)}">${esc(h.estado.replace('_',' '))}</td>
<td>${esc(h.responsable)}</td></tr>
<tr class="det" ${IMPR?'':'hidden'}><td colspan="6"><p><b>Evidencia:</b> ${esc(h.evidencia)}</p>
${h.recomendacion?`<p><b>Recomendación:</b> ${esc(h.recomendacion)}</p>`:''}
${h.aceptacion?`<p><b>Riesgo aceptado:</b> ${esc(h.aceptacion)}</p>`:''}
<p class="ref">CIS v8.1: ${esc(h.cis||'—')} · NIST CSF 2.0: ${esc(h.nist||'—')} ·
ISO/IEC 27002: ${esc(h.iso||'—')}
${h.legal.length?'<br>Normativa: '+h.legal.map(esc).join(' · '):''}</p>
</td></tr>`).join('');}
document.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',pintar));
$('#cuerpo').addEventListener('click',e=>{const tr=e.target.closest('tr.fila');
if(tr){tr.nextElementSibling.hidden=!tr.nextElementSibling.hidden;}});pintar();
"""


def escribir_html(hallazgos: list[Hallazgo], ruta: Path, titulo: str, meta: dict) -> None:
    ordenados = sorted(hallazgos, key=orden_severidad)
    fallas = [h for h in ordenados if h.estado == "falla"]
    conteo = Counter(h.severidad for h in fallas)
    tarjetas = "".join(
        f'<div class="card"><b>{conteo[s]}</b><span>{s}</span></div>' for s in SEVERIDADES[:-1]
    )
    tarjetas += (
        f'<div class="card"><b>{sum(h.estado == "cumple" for h in ordenados)}</b>'
        "<span>Cumple</span></div>"
        f'<div class="card"><b>{sum(h.estado == "no_verificable" for h in ordenados)}</b>'
        "<span>No verificable</span></div>"
        f'<div class="card"><b>{sum(h.estado == "riesgo_aceptado" for h in ordenados)}</b>'
        "<span>Riesgo aceptado</span></div>"
        f'<div class="card"><b>{sum(h.estado == "compensado" for h in ordenados)}</b>'
        "<span>Compensado</span></div>"
    )
    por_resp = Counter(h.responsable for h in fallas)
    resp = " · ".join(f"{html.escape(r)}: {n}" for r, n in sorted(por_resp.items()))
    datos = json.dumps([h.a_dict() for h in ordenados], ensure_ascii=False).replace("</", "<\\/")
    sub = " · ".join(f"{html.escape(str(k))}: {html.escape(str(v))}" for k, v in meta.items())
    ruta.write_text(
        f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titulo)}</title><style>{_CSS}</style></head><body><main>
<h1>{html.escape(titulo)}</h1><p class="sub">{sub}</p>
<div class="grid">{tarjetas}</div>
<p class="sub">Fallas por responsable: {resp or "ninguna"}</p>
<div class="filtros"><select id="f-sev"></select><select id="f-comp"></select>
<select id="f-resp"></select><select id="f-est"></select>
<input id="f-q" placeholder="Buscar (equipo, texto, ley...)"></div>
<p class="sub"><span id="n"></span> resultados<span id="ayuda"> ·
clic en una fila para ver evidencia y referencias</span></p>
<div class="tabla"><table><thead><tr><th>ID</th><th>Equipo</th><th>Hallazgo</th>
<th>Severidad</th><th>Estado</th><th>Responsable</th></tr></thead><tbody id="cuerpo"></tbody>
</table></div>
<p class="sub">Documento interno del equipo NetEnforcer. Contiene debilidades de seguridad:
no publicar ni subir a Git.</p>
</main><script id="datos" type="application/json">{datos}</script><script>{_JS}</script>
</body></html>""",
        encoding="utf-8",
    )
