'use strict';
/* Consola web R4 · NetEnforcer. Sin dependencias externas; todo pasa por la API local.
   Las acciones que cambian algo siempre van: preparar plan (lectura) → cuadro de confirmación
   (escribir la palabra) → tarea en vivo. */

const E = { sesion: null, resultados: {}, revisados: false, catalogo: [], git: null, actual: 'inicio' };
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

const PESTANAS = [
  ['inicio', '1', 'Inicio'], ['ec2', '2', 'EC2'], ['meraki', '3', 'Meraki'],
  ['preauditoria', '4', 'Pre-auditoría'], ['linea_base', '5', 'Línea base'],
  ['drift', '6', 'Drift'], ['roles', '7', 'Roles NOC'], ['auditoria', '8', 'Auditoría'],
  ['git', '9', 'Git'], ['resumen', 'Σ', 'Resumen'], ['cierre', '10', 'Cierre'],
];

// ------------------------------------------------------------------ utilidades

function esc(t) {
  return String(t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

/** Escapa y marca las siglas del glosario con <abbr> (su significado aparece al pasar el mouse). */
function siglas(texto) {
  const glos = (E.sesion && E.sesion.glosario) || {};
  const claves = Object.keys(glos).sort((a, b) => b.length - a.length).map(k => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  if (!claves.length) return esc(texto);
  const re = new RegExp(`\\b(${claves.join('|')})\\b`, 'g');
  return esc(texto).replace(re, m => `<abbr title="${esc(glos[m])}">${m}</abbr>`);
}

/** Vuelve clicables los enlaces a artifacts de claude.ai (la pauta) ya escapados: se abren en
    una pestaña nueva de este mismo Chrome, que la consola abre en el perfil de alumno. */
const enlaces = html => html.replace(/https:\/\/claude\.ai\/artifact\/[A-Za-z0-9_-]+/g,
  u => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`);

const IP_PUBLICA = /(?<!MX )(?<!MS )(?<!MR )(?<![\w.-])(?!10\.|127\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)(\d{1,3}(?:\.\d{1,3}){3})(?![\w.])/g;
const taparIp = t => String(t).replace(IP_PUBLICA, m => m.split('.').slice(0, 2).join('.') + '.x.x');

async function api(ruta, { metodo = 'GET', cuerpo } = {}) {
  const r = await fetch(ruta, {
    method: metodo, credentials: 'same-origin',
    headers: cuerpo !== undefined ? { 'Content-Type': 'application/json' } : {},
    body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined,
  });
  let datos = null;
  try { datos = await r.json(); } catch (e) { datos = null; }
  if (r.status === 401 && datos && datos.reiniciada) avisarReinicio();
  if (!r.ok) throw new Error((datos && datos.error) || `HTTP ${r.status}`);
  return datos;
}

/** Esta pestaña es de un arranque anterior (cada arranque abre una pestaña nueva con otra llave). */
function avisarReinicio(texto = 'La consola se reinició: cierra esta pestaña y usa la nueva.') {
  if ($('#aviso-reinicio')) return;
  const d = document.createElement('div');
  d.id = 'aviso-reinicio';
  d.className = 'velo';
  d.innerHTML = `<div class="modal"><h2>Pestaña antigua</h2><p>${esc(texto)}</p>
    <p class="sub">Cada vez que la consola arranca abre una pestaña nueva con otra llave; esta ya no puede ejecutar nada.</p></div>`;
  document.body.append(d);
}

// Cada 20 s: ¿esta pestaña sigue conectada a la consola vigente?
setInterval(async () => {
  try {
    const r = await fetch('/api/sesion', { credentials: 'same-origin' });
    if (r.status === 401) { const d = await r.json().catch(() => null); if (d && d.reiniciada) avisarReinicio(); }
  } catch (e) {
    avisarReinicio('La consola está cerrada o se está reiniciando: usa la pestaña nueva cuando arranque.');
  }
}, 20000);

function aviso(texto, tipo = '') {
  const d = document.createElement('div');
  d.className = `toast ${tipo}`;
  d.textContent = texto;
  $('#avisos').append(d);
  setTimeout(() => d.remove(), tipo === 'falla' ? 9000 : 5000);
}

const led = estado => `<span class="led ${esc(estado)}"></span>`;
const ins = (texto, clase = 'neutro') => `<span class="ins ${esc(clase)}">${esc(texto)}</span>`;
const tarjeta = (valor, etiqueta) => `<div class="tarjeta"><b>${esc(valor)}</b><span>${siglas(etiqueta)}</span></div>`;

function guardarPref(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* sin almacenamiento */ } }
function leerPref(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

function tabla(columnas, filas, { clic = false } = {}) {
  if (!filas.length) return '<p class="vacio">Sin datos.</p>';
  return `<div class="tabla-caja"><table><thead><tr>${columnas.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead>
  <tbody>${filas.join('')}</tbody></table></div>`;
}

function descargar(nombre, texto) {
  const url = URL.createObjectURL(new Blob([texto], { type: 'text/markdown;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url; a.download = nombre; document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function enlaceArchivo(tipo, ruta, texto) {
  return `<a href="/api/archivo?tipo=${encodeURIComponent(tipo)}&ruta=${encodeURIComponent(ruta)}" target="_blank" rel="noopener">${esc(texto)}</a>`;
}

// ------------------------------------------------------------------ confirmación (doble)

/** Abre el cuadro con el plan; resuelve con la palabra escrita, o null si se cancela. */
function abrirModal(plan) {
  return new Promise(resolver => {
    $('#modal-titulo').textContent = plan.titulo;
    $('#modal-sub').innerHTML = `<span class="riesgo">${esc(plan.riesgo)}</span> · ${siglas(`entorno ${plan.entorno}`)}`;
    const prd = $('#modal-prd');
    prd.classList.toggle('oculto', plan.palabra !== 'PRD');
    prd.textContent = 'PRD es el Laboratorio Productivo: lo usa todo el equipo. Revisa dos veces antes de confirmar.';
    $('#modal-resumen').innerHTML = (plan.resumen || []).map(x => `<li>${siglas(x)}</li>`).join('');
    $('#modal-reversion').innerHTML = siglas(plan.reversion || '—');
    $('#modal-pide').innerHTML = `Para confirmar, escribe <b class="mono">${esc(plan.palabra)}</b>:`;
    const campo = $('#modal-palabra');
    const boton = $('#modal-ejecutar');
    campo.value = '';
    boton.disabled = true;
    $('#velo').classList.remove('oculto');
    campo.focus();
    const cerrar = valor => {
      $('#velo').classList.add('oculto');
      campo.oninput = null; boton.onclick = null; $('#modal-cancelar').onclick = null; campo.onkeydown = null;
      resolver(valor);
    };
    campo.oninput = () => { boton.disabled = campo.value.trim() !== plan.palabra; };
    campo.onkeydown = ev => {
      if (ev.key === 'Enter' && !boton.disabled) cerrar(campo.value.trim());
      if (ev.key === 'Escape') cerrar(null);
    };
    boton.onclick = () => cerrar(campo.value.trim());
    $('#modal-cancelar').onclick = () => cerrar(null);
  });
}

/** Al arrancar: pide escribir PRD o QA. No se puede cerrar sin elegir (el servidor tampoco corre nada). */
function pedirEntorno() {
  return new Promise(resolver => {
    $('#modal-titulo').textContent = '¿En qué entorno trabajamos?';
    $('#modal-sub').textContent = 'Consola recién iniciada: nada corre hasta confirmar el entorno.';
    const prd = $('#modal-prd');
    prd.classList.remove('oculto');
    prd.textContent = 'PRD es el Laboratorio Productivo: lo usa todo el equipo.';
    $('#modal-resumen').innerHTML = [
      '<b>PRD</b>: Laboratorio Productivo (netenforcer-lab). Desde el 04/11 se trabaja aquí.',
      '<b>QA</b>: sandbox (netenforcer-sandbox).',
    ].map(x => `<li>${x}</li>`).join('');
    $('#modal-reversion').textContent = 'Después se cambia con el chip de entorno de arriba.';
    $('#modal-pide').innerHTML = 'Para empezar, escribe <b class="mono">PRD</b> o <b class="mono">QA</b>:';
    const campo = $('#modal-palabra');
    const boton = $('#modal-ejecutar');
    const cancelar = $('#modal-cancelar');
    const valida = () => ['PRD', 'QA'].includes(campo.value.trim());
    campo.value = '';
    boton.disabled = true;
    boton.textContent = 'Confirmar';
    cancelar.classList.add('oculto');
    $('#velo').classList.remove('oculto');
    campo.focus();
    const cerrar = () => {
      const valor = campo.value.trim();
      $('#velo').classList.add('oculto');
      campo.oninput = null; campo.onkeydown = null; boton.onclick = null;
      boton.textContent = 'Ejecutar';
      cancelar.classList.remove('oculto');
      resolver(valor);
    };
    campo.oninput = () => { boton.disabled = !valida(); };
    campo.onkeydown = ev => { if (ev.key === 'Enter' && valida()) cerrar(); };
    boton.onclick = () => { if (valida()) cerrar(); };
  });
}

async function confirmarEntorno() {
  for (;;) {
    const palabra = await pedirEntorno();
    try {
      E.sesion = { ...E.sesion, ...(await api('/api/sesion/entorno', { metodo: 'POST', cuerpo: { entorno: palabra, palabra } })) };
      aviso(`Entorno confirmado: ${palabra}`);
      return;
    } catch (e) { aviso(e.message, 'falla'); }
  }
}

/** Prepara el plan en el servidor, pide la confirmación y sigue la tarea. */
async function conPlan(nombre, datos, contenedor) {
  let plan;
  try {
    plan = await api(`/api/planes/${nombre}`, { metodo: 'POST', cuerpo: datos || {} });
  } catch (e) {
    // «Ya está al día» no es una falla: no hay nada que traer.
    aviso(e.message, /^Ya está al día/.test(e.message) ? '' : 'falla');
    return null;
  }
  const palabra = await abrirModal(plan);
  if (palabra === null) { aviso('Cancelado: no se ejecutó nada.'); return null; }
  try {
    const tarea = await api('/api/planes/ejecutar', { metodo: 'POST', cuerpo: { codigo: plan.codigo, palabra } });
    return await seguir(tarea, contenedor);
  } catch (e) { aviso(e.message, 'falla'); return null; }
}

async function lectura(nombre, datos, contenedor) {
  try {
    const tarea = await api(`/api/tareas/${nombre}`, { metodo: 'POST', cuerpo: datos || {} });
    return await seguir(tarea, contenedor);
  } catch (e) { aviso(e.message, 'falla'); return null; }
}

// ------------------------------------------------------------------ tareas en vivo

/** Dibuja la tarea en el contenedor y la sigue por SSE; resuelve con la vista final. */
function seguir(tarea, contenedor) {
  const caja = document.createElement('div');
  caja.className = 'tarea';
  // En fila = esperando turno (corre una tarea a la vez); corriendo = ya empezó.
  const enFila = tarea.estado === 'pendiente';
  caja.innerHTML = `<div class="tarea-cab"><div class="panel-titulo">${led(enFila ? 'pendiente' : 'corriendo')}<span>${esc(tarea.titulo)}</span>
    <span class="sub mono">${esc(tarea.inicio)}</span></div>
    <div class="fila-botones"><span class="estado">${enFila ? ins('en fila', 'neutro') : ins('corriendo', 'aviso')}</span>
    <button class="btn chico peligro cancelar">Detener</button></div></div>
    <ul class="pasos"></ul><div class="pausa oculto"><span class="pausa-texto"></span>
    <button class="btn primario chico continuar">Continuar</button></div>
    <p class="error oculto"></p>
    <details class="registro"><summary class="sub">Registro detallado (salida de los scripts)</summary><pre></pre></details>`;
  contenedor.prepend(caja);
  const lista = $('.pasos', caja);
  const pre = $('pre', caja);
  const pintarPaso = p => {
    let li = $(`li[data-clave="${CSS.escape(p.clave)}"]`, lista);
    if (!li) { li = document.createElement('li'); li.dataset.clave = p.clave; lista.append(li); }
    li.innerHTML = `${led(p.estado)}<div><div>${siglas(p.texto)}</div>${p.detalle ? `<div class="det">${siglas(p.detalle)}</div>` : ''}</div>`;
  };
  (tarea.pasos || []).forEach(pintarPaso);
  $('.cancelar', caja).onclick = () => api(`/api/tareas/${tarea.id}/cancelar`, { metodo: 'POST' }).catch(() => {});
  $('.continuar', caja).onclick = () => api(`/api/tareas/${tarea.id}/continuar`, { metodo: 'POST' }).catch(() => {});
  return new Promise(resolver => {
    const fuente = new EventSource(`/api/tareas/${tarea.id}/eventos`);
    fuente.onmessage = m => {
      const ev = JSON.parse(m.data);
      if (ev.tipo === 'paso') pintarPaso(ev);
      else if (ev.tipo === 'estado' && ev.estado === 'corriendo') {
        $('.tarea-cab .led', caja).className = 'led corriendo';
        $('.estado', caja).innerHTML = ins('corriendo', 'aviso');
      } else if (ev.tipo === 'log') { pre.textContent += ev.linea + '\n'; pre.scrollTop = pre.scrollHeight; }
      else if (ev.tipo === 'pausa') {
        $('.pausa', caja).classList.toggle('oculto', !ev.texto);
        $('.pausa-texto', caja).innerHTML = siglas(ev.texto || '');
      } else if (ev.tipo === 'fin') {
        fuente.close();
        const t = ev.tarea;
        // La etiqueta dice qué quedó en el equipo (verificado): aplicada, sin cambios, revertida…
        const etiqueta = t.etiqueta || (t.estado === 'ok' ? 'terminada' : t.estado);
        const clase = t.estado === 'falla' || t.etiqueta === 'falla' ? 'falla'
          : t.estado === 'cancelada' || t.etiqueta === 'revertida por caída' ? 'aviso' : 'ok';
        $('.tarea-cab .led', caja).className = `led ${clase}`;
        $('.estado', caja).innerHTML = ins(`${etiqueta} ${t.fin}`, clase);
        $('.cancelar', caja).remove();
        caja.classList.add('terminada');
        (t.pasos || []).forEach(pintarPaso);
        if (t.error) { const er = $('.error', caja); er.textContent = t.error; er.classList.remove('oculto'); }
        const r = t.resultado || {};
        if (r.siguiente || r.borrador) {
          caja.insertAdjacentHTML('beforeend', `<div class="estudio">${r.siguiente ? `<b>Siguiente:</b> ${siglas(r.siguiente)}` : ''}
            ${r.borrador ? `<br><b>Borrador de bitácora</b> (revisar antes de subir): ${enlaceArchivo('borradores', r.borrador, r.borrador)}` : ''}</div>`);
        }
        aviso(`${t.titulo}: ${etiqueta}`, clase === 'falla' ? 'falla' : '');
        if (r.cambio || /revert/.test(t.etiqueta || '')) cargarHistorial();
        resolver(t);
      }
    };
    fuente.onerror = () => { /* el navegador reintenta solo; Last-Event-ID evita repetir eventos */ };
  });
}

// ------------------------------------------------------------------ estructura

function panelEstudio(clave) {
  const o = E.sesion.opciones[clave];
  if (!o) return '';
  return `<div class="estudio solo-estudio"><dl>
    <dt>Qué hace</dt><dd>${siglas(o.que)}</dd>
    <dt>Por qué</dt><dd>${siglas(o.por_que)}</dd>
    <dt>Normas y buenas prácticas</dt><dd>${siglas(o.normas)}</dd>
    <dt>Comando equivalente</dt><dd class="cmd"><code>${esc(o.comando)}</code>
    <button class="btn chico" data-accion="copiar" data-texto="${esc(o.comando)}">Copiar</button></dd></dl></div>`;
}

function montar() {
  $('#pestanas').innerHTML = PESTANAS.map(([id, n, t]) =>
    `<button class="pestana" data-pestana="${id}"><span class="n">${n}</span>${esc(t)}<span class="led pendiente" id="led-${id}"></span></button>`).join('');
  $('#pagina').innerHTML = PESTANAS.map(([id]) => `<section id="vista-${id}" class="oculto"></section>`).join('');
  for (const [id] of PESTANAS) VISTAS[id].montar($(`#vista-${id}`));
  $('#pestanas').addEventListener('click', ev => {
    const b = ev.target.closest('[data-pestana]');
    if (b) mostrar(b.dataset.pestana);
  });
  document.body.addEventListener('click', ev => {
    const b = ev.target.closest('[data-accion]');
    if (!b || b.disabled) return;
    const accion = ACCIONES[b.dataset.accion];
    if (!accion) return;
    if (b.tagName !== 'INPUT' && !ev.target.closest('a')) ev.preventDefault();
    const r = accion(b);
    // Mientras la acción corre, su botón queda desactivado (no se lanza dos veces).
    if (r && typeof r.finally === 'function' && b.tagName === 'BUTTON') {
      b.disabled = true;
      r.finally(() => { b.disabled = false; });
    }
  });
  mostrar(leerPref('r4-pestana') || 'inicio');
}

function mostrar(id) {
  if (!VISTAS[id]) id = 'inicio';
  E.actual = id;
  guardarPref('r4-pestana', id);
  $$('.pestana').forEach(b => b.classList.toggle('activa', b.dataset.pestana === id));
  $$('#pagina > section').forEach(s => s.classList.toggle('oculto', s.id !== `vista-${id}`));
  if (VISTAS[id].alMostrar) VISTAS[id].alMostrar($(`#vista-${id}`));
}

// El estado de cada pestaña se guarda en este navegador, por entorno, para que una recarga (F5) no
// lo borre. Es solo una ayuda visual: «(de las HH:MM)» indica de cuándo es.
const clavePestanas = () => `r4-pestanas-${(E.sesion && E.sesion.entorno) || 'QA'}`;
function pintarLed(id, estado, hora) {
  const l = $(`#led-${id}`);
  if (!l) return;
  l.className = `led ${estado}`;
  l.title = hora ? `${estado} (de las ${hora})` : estado;
  const b = l.closest('.pestana');
  let h = b && $('.hora-led', b);
  if (b && !h) { h = document.createElement('span'); h.className = 'hora-led'; b.append(h); }
  if (h) h.textContent = hora && estado !== 'corriendo' ? hora : '';
}
function marcar(id, estado) {
  const hora = new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' });
  pintarLed(id, estado, estado === 'corriendo' ? '' : hora);
  if (estado === 'corriendo') return;
  try {
    const guardado = JSON.parse(localStorage.getItem(clavePestanas()) || '{}');
    guardado[id] = { estado, hora };
    localStorage.setItem(clavePestanas(), JSON.stringify(guardado));
  } catch (e) { /* sin almacenamiento: solo se pierde al recargar */ }
}
function restaurarPestanas() {
  let guardado = {};
  try { guardado = JSON.parse(localStorage.getItem(clavePestanas()) || '{}'); } catch (e) { /* sin almacenamiento */ }
  $$('.pestana .led').forEach(l => pintarLed(l.id.replace('led-', ''), 'pendiente', ''));
  Object.entries(guardado).forEach(([id, v]) => pintarLed(id, v.estado, v.hora));
}

function esqueleto(clave, titulo, botones, extra = '') {
  return `${panelEstudio(clave)}<div class="panel"><div class="panel-cab"><div><div class="panel-titulo"><span class="punto"></span>${siglas(titulo)}</div>${extra}</div>
  <div class="fila-botones">${botones}</div></div><div class="resultado"></div>${LIMPIAR}<div class="tareas"></div></div>`;
}

// Las tarjetas terminadas se pueden quitar de la vista: el historial queda en disco.
const LIMPIAR = '<div class="fila-botones"><button class="btn chico" data-accion="limpiar-tareas">Limpiar tareas terminadas</button></div>';

// ------------------------------------------------------------------ vistas

const VISTAS = {
  inicio: {
    montar(v) {
      v.innerHTML = esqueleto('inicio', '1 · Inicio de sesión',
        `<button class="btn primario" data-accion="inicio">▶ Correr inicio</button>
         <label class="casilla"><input type="checkbox" id="inicio-revisados"> Ya revisé los mensajes</label>
         <button class="btn" data-accion="poner-al-dia">Poner al día mi rama</button>`,
        '<p class="sub">Git, mensajes del equipo, EC2, Meraki, tablero y nota de sesión.</p>');
    },
  },
  ec2: {
    montar(v) {
      v.innerHTML = esqueleto('ec2', '2 · Estado de las EC2', '<button class="btn" data-accion="ec2-refrescar">↻ Actualizar</button>');
    },
    alMostrar(v) { if (!E.resultados.ec2) ACCIONES['ec2-refrescar'](); },
  },
  meraki: {
    montar(v) {
      v.innerHTML = esqueleto('meraki', '3 · Estado de Meraki', '<button class="btn" data-accion="meraki-refrescar">↻ Actualizar</button>');
    },
    alMostrar(v) { if (!E.resultados.meraki) ACCIONES['meraki-refrescar'](); },
  },
  preauditoria: {
    montar(v) {
      v.innerHTML = esqueleto('preauditoria', '4 · Pre-auditoría de infraestructura',
        `<label class="casilla"><input type="checkbox" id="pre-lab" checked> Con el lab (EC2 encendida)</label>
         <button class="btn primario" data-accion="preauditoria">▶ Correr pre-auditoría</button>`,
        '<p class="sub">Sin el lab, sus controles quedan ⚪ no verificables (no cuentan como falla).</p>');
    },
  },
  linea_base: {
    montar(v) {
      v.innerHTML = `${panelEstudio('linea_base')}
      <div class="panel"><div class="panel-cab"><div><div class="panel-titulo"><span class="punto"></span>5 · Línea base Meraki (sitio AFP UNO)</div>
      <p class="sub">Estado deseado: linea_base_meraki.yaml. Meraki no tiene QA: los cambios son en el sitio real.</p></div>
      <div class="fila-botones"><button class="btn primario" data-accion="lb-meraki">▶ Ver brechas</button>
      <button class="btn peligro oculto" id="lb-revertir" data-accion="lb-meraki-revertir">↶ Revertir la última carga</button></div></div>
      <div class="resultado" id="lb-meraki-res"></div>${LIMPIAR}<div class="tareas" id="lb-meraki-tareas"></div></div>
      <div class="panel"><div class="panel-cab"><div><div class="panel-titulo"><span class="punto"></span>5 · Línea base del lab (QA o PRD)</div>
      <p class="sub">Mide, corrige en el lab del entorno elegido reaplicando la SoT (con reversión en la EC2) y vuelve a medir. En PRD pide escribir «PRD».</p></div>
      <div class="fila-botones"><label class="casilla"><input type="checkbox" id="lb-lab-ec2" checked> Con el lab</label>
      <button class="btn primario" data-accion="lb-lab-medir">▶ Medir</button></div></div>
      <div class="resultado" id="lb-lab-res"></div>${LIMPIAR}<div class="tareas" id="lb-lab-tareas"></div></div>
      <div class="panel"><div class="panel-cab"><div><div class="panel-titulo"><span class="punto"></span>Historial de cambios (guardado en disco)</div>
      <p class="sub">Cada carga en Meraki o en el lab (QA o PRD), con su estado y su reversión. Sobrevive a reiniciar la consola.</p></div>
      <div class="fila-botones"><button class="btn" data-accion="historial-refrescar">↻ Actualizar</button></div></div>
      <div class="resultado" id="historial-res"></div><div class="tareas" id="historial-tareas"></div></div>`;
    },
    alMostrar() { cargarHistorial(); },
  },
  auditoria: {
    montar(v) {
      v.innerHTML = esqueleto('auditoria', '8 · Auditoría formal y mensajes de corrección',
        `<label class="casilla"><input type="checkbox" id="aud-lab" checked> Con el lab</label>
         <button class="btn primario" data-accion="auditoria">▶ Correr auditoría</button>
         <button class="btn" data-accion="auditoria-ultima">Ver la última corrida</button>`,
        '<p class="sub">Solo lectura. Los informes y borradores quedan en Local_NoGit (fuera de Git).</p>');
    },
  },
  git: {
    montar(v) {
      v.innerHTML = esqueleto('git', '9 · Respaldo en Git',
        `<button class="btn" data-accion="git-refrescar">↻ Actualizar</button>
         <button class="btn" data-accion="revisiones">▶ Revisiones de la CI</button>`,
        '<p class="sub">Flujo: mensajes primero → commit → push → PR → fusión (cada paso con su confirmación).</p>');
    },
    // Se refresca cada vez que se entra: Git cambia desde Claude Code o la terminal.
    alMostrar(v) { ACCIONES['git-refrescar'](); },
  },
  cierre: {
    montar(v) {
      v.innerHTML = esqueleto('cierre', '10 · Cierre de sesión',
        `<button class="btn primario" data-accion="cierre-estado">▶ Revisar estado</button>
         <button class="btn" data-accion="cierre-nota">Completar nota de sesión</button>`);
    },
  },
  drift: {
    montar(v) {
      v.innerHTML = `${panelEstudio('drift')}<div class="panel"><div class="panel-cab"><div>
        <div class="panel-titulo"><span class="punto"></span>6 · Pruebas de drift con reversión (QA, y PRD con confirmación)</div>
        <p class="sub">Cada escenario se inyecta solo si el equipo está en sync, deja su reversión antes y se revierte al final. «Detener» corta la inyección o la espera (cancela el comando en la EC2), nunca la reversión.</p></div></div>
      <div class="bloques">
        <div class="bloque"><h3>Antes de inyectar</h3>
          <p class="sub">Pendientes, comandos de la consola aún corriendo en la EC2 y drift en el NOC (solo lectura).</p>
          <div class="fila-botones"><button class="btn chico" data-accion="drift-restos">Revisar restos de pruebas anteriores</button></div>
          <div id="drift-restos"></div><div id="drift-pendientes"></div></div>
        <div class="bloque"><h3>Catálogo de escenarios</h3>
          <p class="sub">Con «Dejar para el NOC», el drift queda abierto para resolverlo con el botón Rollback del NOC; si no se resuelve, queda en Pendientes con su reversión. Con «No esperar al NOC», la consola no espera el Rollback: deja cada drift abierto y pasa al siguiente (elige uno por equipo).</p>
          <div class="fila-botones"><span class="sub">Elegir:</span>
            <button class="btn chico" data-accion="drift-sel" data-grupo="lab">Lab</button>
            <button class="btn chico" data-accion="drift-sel" data-grupo="meraki">Meraki</button>
            <button class="btn chico" data-accion="drift-sel" data-grupo="neg">Negativos</button>
            <button class="btn chico" data-accion="drift-sel" data-grupo="todo">Todo</button>
            <button class="btn chico" data-accion="drift-sel" data-grupo="nada">Ninguno</button></div>
          <div class="fila-botones">
            <select id="drift-modo"><option value="f">Pipeline forzado (segundos)</option><option value="c">Cron (métrica real, ≤ 5 min)</option></select>
            <label class="casilla"><input type="checkbox" id="drift-pausa"> Pausa para mirar el NOC</label>
            <label class="casilla" title="Solo escenarios con ✓ en la columna NOC"><input type="checkbox" id="drift-noc"> Dejar para el NOC (sin reversión automática)</label>
            <label class="casilla" title="Incluye «Dejar para el NOC». Cada drift detectado queda abierto en el NOC y en Pendientes, y pasa al siguiente sin esperar el Rollback. Uno por equipo."><input type="checkbox" id="drift-acumular"> No esperar al NOC (acumular drift)</label>
            <label class="casilla" title="Si un escenario no termina bien, no se corren los siguientes"><input type="checkbox" id="drift-parar" checked> Detener al primer error</label>
            <button class="btn primario" data-accion="drift">▶ Preparar prueba</button></div>
          <div class="fila-botones"><span class="sub">Acceso a los equipos del lab:</span>
            <select id="drift-acceso"><option value="radius">Login RADIUS con mi usuario (atribuible)</option><option value="plataforma">Plataforma: docker exec (sin usuario en el NOC)</option></select>
            <button class="btn chico" data-accion="drift-acceso">Probar mi acceso RADIUS</button></div>
          <p class="sub">El proyecto declara que el drift es un cambio de una persona autorizada con su propia cuenta: con «Login RADIUS» el NOC lo atribuye a tu usuario. «Plataforma» queda solo como respaldo y el resultado lo marca sin usuario.</p>
          <div class="resultado"></div></div>
        <div class="bloque"><h3>Ciclo del motor</h3>
          <p class="sub">QA o PRD, sin inyectar nada. El modo demo vuelve solo al ciclo normal después del plazo elegido.</p>
          <div class="fila-botones">
            <button class="btn chico" data-accion="pipeline-ahora">⟳ Correr pipeline ahora</button>
            <select id="ciclo-minutos"><option value="10">10 min</option><option value="15">15 min</option><option value="30" selected>30 min</option><option value="60">60 min</option></select>
            <button class="btn chico" data-accion="ciclo-demo">Modo demo (cada 1 min)</button>
            <button class="btn chico" data-accion="ciclo-volver">Volver al ciclo normal</button>
            <button class="btn chico" data-accion="ciclo-estado">Ver ciclo</button></div></div>
        <div class="bloque"><h3>🎬 Video</h3>
          <p class="sub">1) Preparar grabación revisa que no haya drift ni pendientes y apura el motor (cada 1 min) por el plazo elegido. 2) Video v4 corre el guion en orden y se detiene entre escenas para grabar: (1) drift en lote de 5 equipos (r1, r3, fwa, acc3 y el switch Meraki por la API) y su reversión desde la consola; (2) se apaga el puerto de host2 en acc2 con el ping host1 → host2 en vivo y se resuelve con el Rollback del NOC; (3) cambio autorizado en r4 que se acepta con «Actualizar SoT» (Admin PRD); (4) espera a que el historial tenga usuario e IP en todos los eventos. Ping en vivo abre una ventana con un ping por segundo (solo lectura).</p>
          <div class="fila-botones">
            <button class="btn chico primario" data-accion="preparar-grabacion">1 · Preparar grabación</button>
            <button class="btn chico primario" data-accion="video">2 · 🎬 Video v4</button>
            <button class="btn chico" data-accion="ping-vivo">📡 Ping en vivo (host1 → host2)</button></div>
          <p class="sub"><b>Drift en lote:</b> inyecta juntos los escenarios marcados «lote» en el catálogo (uno por equipo, con tu login RADIUS) y corre el pipeline una sola vez: todos aparecen en el NOC en segundos y quedan abiertos para el Rollback. Revisa antes que todo el NOC esté en sync; si una inyección falla, revierte todo. Después comprueba que cada evento del NOC tenga tu usuario.</p>
          <div class="fila-botones">
            <button class="btn chico primario" data-accion="drift-lote">⚡ Drift en lote</button>
            <button class="btn chico peligro" data-accion="drift-lote-revertir">↶ Revertir el lote</button></div>
          <div id="drift-lote-atrib"></div></div>
        <div class="bloque"><h3>D3 · failover de Meraki</h3>
          <p class="sub">Cambia al MX de respaldo y vuelve; mide la conmutación y el túnel en cada cambio. La vuelta al principal corre siempre. Pide escribir «D3».</p>
          <div class="fila-botones">
            <label class="casilla"><input type="checkbox" id="d3-isidora"> Isidora está disponible en el centro de datos</label>
            <button class="btn chico peligro" data-accion="d3">Cambiar al MX de respaldo y volver</button></div></div>
      </div>${LIMPIAR}<div class="tareas"></div></div>`;
    },
    alMostrar(v) {
      if (!E.catalogo.length) cargarCatalogo();
      cargarPendientes();
      // Aviso al abrir: una vez por carga de la página, revisa si quedó algo de una prueba anterior.
      if (!E.restosRevisados && E.sesion.aws && E.sesion.aws.arn) { E.restosRevisados = true; ACCIONES['drift-restos'](); }
    },
  },
  roles: {
    montar(v) {
      v.innerHTML = `${panelEstudio('roles')}<div class="panel"><div class="panel-cab"><div>
        <div class="panel-titulo"><span class="punto"></span>7 · Prueba de roles del NOC (DSH-01) y Rollback como operador (A4)</div>
        <p class="sub">Con tu cuenta de administrador se crean gio.lector, gio.auditor y gio.operador, se prueba qué puede hacer cada rol y se eliminan al terminar. La clave y el código MFA se usan una sola vez y no se guardan.</p></div></div>
      <div class="bloques">
        <div class="bloque"><h3>Cuenta de administrador</h3>
          <p class="sub">El código MFA vence en alrededor de un minuto: escríbelo al final y confirma enseguida.</p>
          <div class="fila-botones">
            <label class="casilla">Usuario <input type="text" id="roles-usuario" value="giovanni" autocomplete="off" spellcheck="false"></label>
            <label class="casilla">Clave <input type="password" id="roles-clave" autocomplete="off"></label>
            <label class="casilla">Código MFA <input type="text" id="roles-otp" inputmode="numeric" maxlength="6" autocomplete="one-time-code" size="7"></label></div></div>
        <div class="bloque"><h3>Alcance de la prueba</h3>
          <div class="fila-botones">
            <label class="casilla" title="Cambia el lab (acc2) y el MX (regla L7) unos minutos; avisa por WhatsApp antes"><input type="checkbox" id="roles-a4"> Incluir A4 (L2 y L7)</label>
            <label class="casilla" title="En QA el certificado es autofirmado. Si el entorno tiene nombre del NOC (noc_dominio) y apunta a su EC2, se verifica siempre"><input type="checkbox" id="roles-tls"> Certificado de una CA real</label>
            <button class="btn primario" data-accion="roles">▶ Preparar prueba</button></div></div>
      </div><div class="resultado"></div>${LIMPIAR}<div class="tareas"></div></div>`;
    },
  },
  resumen: {
    montar(v) {
      v.innerHTML = `<div class="panel"><div class="panel-cab"><div><div class="panel-titulo"><span class="punto"></span>Resumen de la sesión</div>
      <p class="sub">Lo último de cada opción en esta sesión. La exportación tapa las IP públicas.</p></div>
      <div class="fila-botones"><button class="btn primario" data-accion="exportar">⬇ Descargar resumen (.md)</button></div></div>
      <div class="resultado" id="resumen-res"></div></div>
      <div class="panel"><div class="panel-cab"><div><div class="panel-titulo"><span class="punto"></span>Tareas recientes (guardadas en disco)</div>
      <p class="sub">Siguen aquí aunque reinicies la consola. El detalle de cada cambio está en 5 · Línea base › Historial de cambios.</p></div></div>
      <div class="resultado" id="resumen-tareas"></div></div>`;
    },
    async alMostrar() {
      pintarResumen();
      try {
        const h = await api('/api/historial');
        const clase = t => (t.estado === 'falla' || t.etiqueta === 'falla' ? 'falla' : t.estado === 'cancelada' ? 'aviso' : 'ok');
        $('#resumen-tareas').innerHTML = tabla(['Fecha', 'Tarea', 'Resultado', 'Detalle'], h.tareas.map(t => `<tr>
          <td class="mono">${esc(t.fecha)}</td><td>${siglas(t.titulo)}</td><td>${led(clase(t))} ${esc(t.etiqueta || t.estado)}</td>
          <td class="sub">${esc(t.error || Object.values(t.resultado || {}).join(' · '))}</td></tr>`));
      } catch (e) { $('#resumen-tareas').innerHTML = `<p class="error">${esc(e.message)}</p>`; }
    },
  },
};

const res = id => $(`#vista-${id} .resultado`);
const tareasDe = id => $(`#vista-${id} .tareas`);
// Pestaña donde se dibuja cada tarea al volver a engancharse tras recargar la página.
const PESTANA_DE_TAREA = {
  drift: 'drift', video: 'drift', drift_lote: 'drift', drift_lote_revertir: 'drift', d3: 'drift', drift_revertir: 'drift', drift_verificar: 'drift', drift_verificar_todos: 'drift', drift_acceso: 'drift', drift_restos: 'drift',
  pipeline_ahora: 'drift', ciclo_demo: 'drift', ciclo_volver: 'drift', ciclo_estado: 'drift', preparar_grabacion: 'drift',
  inicio: 'inicio', poner_al_dia: 'inicio', ec2: 'ec2', ssid: 'meraki', preauditoria: 'preauditoria',
  auditoria: 'auditoria', auditoria_prd: 'auditoria', revisiones: 'git', commit: 'git', push: 'git', pr: 'git', merge: 'git',
  cierre_estado: 'cierre', cierre_nota: 'cierre', roles: 'roles',
};

// ------------------------------------------------------------------ acciones

const ACCIONES = {
  copiar(b) { navigator.clipboard.writeText(b.dataset.texto).then(() => aviso('Comando copiado.')); },

  // 1 · inicio
  async inicio() {
    marcar('inicio', 'corriendo');
    const t = await lectura('inicio', { traer: true }, tareasDe('inicio'));
    if (!t) return marcar('inicio', 'falla');
    marcar('inicio', t.estado === 'ok' ? 'ok' : 'falla');
    if (t.resultado) { E.resultados.inicio = { ...t.resultado, hora: t.fin }; pintarInicio(t.resultado); refrescarChips(); }
  },
  async 'poner-al-dia'() {
    const t = await conPlan('poner_al_dia', { revisados: $('#inicio-revisados').checked }, tareasDe('inicio'));
    if (t && t.estado === 'ok') refrescarChips();
  },

  // 2 · EC2
  async 'ec2-refrescar'() {
    marcar('ec2', 'corriendo');
    try {
      const filas = await api('/api/estado/ec2');
      E.resultados.ec2 = { filas, hora: new Date().toLocaleTimeString() };
      pintarEc2(filas);
      marcar('ec2', filas.some(f => f.estado === 'running') ? 'ok' : filas.some(f => claseEc2(f.estado) === 'aviso') ? 'aviso' : 'pendiente');
    } catch (e) { res('ec2').innerHTML = `<p class="error">${esc(e.message)}</p>`; marcar('ec2', 'falla'); }
  },
  async 'ec2-accion'(b) {
    const t = await conPlan('ec2', { entorno: b.dataset.entorno, accion: b.dataset.que }, tareasDe('ec2'));
    if (t) ACCIONES['ec2-refrescar']();
  },

  // 3 · Meraki
  async 'meraki-refrescar'() {
    marcar('meraki', 'corriendo');
    res('meraki').innerHTML = '<p class="vacio">Consultando Meraki (solo GET)…</p>';
    try {
      const mk = await api('/api/estado/meraki');
      E.resultados.meraki = { ...mk, hora: new Date().toLocaleTimeString() };
      pintarMeraki(mk);
      const todos = mk.equipos.every(x => x.estado === 'online');
      marcar('meraki', todos ? 'ok' : 'aviso');
      $('#chip-meraki').className = `chip ${todos ? 'ok' : 'aviso'}`;
      $('#chip-meraki').textContent = `Meraki ${mk.equipos.filter(x => x.estado === 'online').length}/${mk.equipos.length} en línea`;
    } catch (e) { res('meraki').innerHTML = `<p class="error">${esc(e.message)}</p>`; marcar('meraki', 'falla'); }
  },
  async ssid(b) {
    const t = await conPlan('ssid', { numero: Number(b.dataset.numero), activar: b.dataset.activar === '1' }, tareasDe('meraki'));
    if (t) ACCIONES['meraki-refrescar']();
  },

  // 4 · pre-auditoría
  async preauditoria() {
    marcar('preauditoria', 'corriendo');
    const t = await lectura('preauditoria', { con_ec2: $('#pre-lab').checked }, tareasDe('preauditoria'));
    if (!t || !t.resultado) return marcar('preauditoria', 'falla');
    E.resultados.preauditoria = { ...t.resultado, hora: t.fin };
    pintarPreauditoria(t.resultado);
    marcar('preauditoria', t.resultado.filas.some(f => f.cumple === false) ? 'aviso' : 'ok');
  },

  // 5 · línea base
  async 'lb-meraki'() {
    marcar('linea_base', 'corriendo');
    const t = await lectura('lb_meraki_foto', {}, $('#lb-meraki-tareas'));
    if (!t || !t.resultado) return marcar('linea_base', 'falla');
    E.resultados.lb_meraki = { ...t.resultado, hora: t.fin };
    pintarLbMeraki(t.resultado);
    marcar('linea_base', t.resultado.brechas.length ? 'aviso' : 'ok');
  },
  async 'lb-meraki-etapa'(b) {
    const etapa = b.dataset.etapa;
    const claves = $$(`.lb-cambio[data-etapa="${CSS.escape(etapa)}"]:checked`).map(c => c.value);
    if (!claves.length) return aviso('Elige al menos una brecha de la etapa.', 'falla');
    const t = await conPlan('lb_meraki', { etapa, claves }, $('#lb-meraki-tareas'));
    if (t) ACCIONES['lb-meraki']();
  },
  'limpiar-tareas'(b) { $$('.tarea.terminada', b.closest('.panel')).forEach(x => x.remove()); },
  async 'historial-refrescar'() { await cargarHistorial(); },
  async 'revertir-cambio'(b) {
    const t = await conPlan('revertir_cambio', { id: b.dataset.id }, $('#historial-tareas'));
    if (t) { cargarHistorial(); if ((t.resultado || {}).carpeta) ACCIONES['lb-meraki'](); }
  },
  async 'lb-meraki-revertir'() {
    const t = await conPlan('lb_meraki_revertir', {}, $('#lb-meraki-tareas'));
    if (t) ACCIONES['lb-meraki']();
  },
  async 'lb-lab-medir'() {
    const t = await lectura('lb_lab_medir', { con_ec2: $('#lb-lab-ec2').checked }, $('#lb-lab-tareas'));
    if (t && t.resultado) { E.resultados.lb_lab = { ...t.resultado, hora: t.fin }; pintarLbLab(t.resultado); }
  },
  async 'lb-lab-aplicar'() {
    const grupos = $$('.lb-grupo:checked').map(c => c.value);
    if (!grupos.length) return aviso('Elige al menos una corrección.', 'falla');
    const t = await conPlan('lb_lab', { grupos }, $('#lb-lab-tareas'));
    if (t && t.resultado) aviso(`Después de la carga: ${t.resultado.totales}`);
    cargarHistorial();  // la carga agrega su reversión al historial
  },

  // 6 · auditoría
  async auditoria() {
    marcar('auditoria', 'corriendo');
    const datos = { con_ec2: $('#aud-lab').checked };
    const t = E.sesion.entorno === 'PRD'
      ? await conPlan('auditoria_prd', datos, tareasDe('auditoria'))
      : await lectura('auditoria', datos, tareasDe('auditoria'));
    if (!t || !t.resultado) return marcar('auditoria', 'falla');
    E.resultados.auditoria = { ...t.resultado, hora: t.fin };
    pintarAuditoria(t.resultado);
    marcar('auditoria', t.resultado.filas.some(f => f.estado === 'falla') ? 'aviso' : 'ok');
  },
  async 'auditoria-ultima'() {
    try {
      const r = await api('/api/auditoria/ultima');
      if (!r.carpeta) return aviso(`No hay corridas de ${E.sesion.entorno} todavía.`);
      E.resultados.auditoria = { ...r, hora: r.carpeta };
      pintarAuditoria(r);
    } catch (e) { aviso(e.message, 'falla'); }
  },
  'aud-filtro'() { pintarFilasAuditoria(); },

  // 7 · Git
  async 'git-refrescar'() {
    marcar('git', 'corriendo');
    try {
      E.git = await api('/api/estado/git');
      pintarGit(E.git);
      marcar('git', E.git.cambios.length || E.git.sin_subir !== '0' ? 'aviso' : 'ok');
    } catch (e) { res('git').innerHTML = `<p class="error">${esc(e.message)}</p>`; marcar('git', 'falla'); }
  },
  async revisiones() {
    const t = await lectura('revisiones', {}, tareasDe('git'));
    if (t && t.resultado) E.resultados.revisiones = { ...t.resultado, hora: t.fin };
  },
  async diff(b) {
    try {
      const d = await api(`/api/git/diff?ruta=${encodeURIComponent(b.dataset.ruta)}`);
      const caja = $('#git-diff');
      const lineas = (d.diff || '(sin diferencias)').split('\n').map(l => {
        const clase = l.startsWith('+') && !l.startsWith('+++') ? 'mas'
          : l.startsWith('-') && !l.startsWith('---') ? 'menos' : l.startsWith('@@') ? 'zona' : '';
        return clase ? `<span class="${clase}">${esc(l)}</span>` : esc(l);
      });
      caja.innerHTML = `<p class="sub mono">${esc(d.ruta)}</p><pre class="mono diff">${lineas.join('\n')}</pre>`;
      caja.classList.remove('oculto');
      caja.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } catch (e) { aviso(e.message, 'falla'); }
  },
  'git-revisados'(b) { E.revisados = b.checked; },
  async commit() {
    const archivos = $$('.git-archivo:checked').map(c => c.value);
    const t = await conPlan('commit', { archivos, mensaje: $('#git-mensaje').value }, tareasDe('git'));
    if (t) ACCIONES['git-refrescar']();
  },
  async push() {
    const t = await conPlan('push', { revisados: E.revisados }, tareasDe('git'));
    if (t) ACCIONES['git-refrescar']();
  },
  async pr() {
    const t = await conPlan('pr', { titulo: $('#pr-titulo').value, cuerpo: $('#pr-cuerpo').value, revisados: E.revisados }, tareasDe('git'));
    if (t) ACCIONES['git-refrescar']();
  },
  async merge(b) {
    const t = await conPlan('merge', { numero: Number(b.dataset.numero), revisados: E.revisados }, tareasDe('git'));
    if (t) { ACCIONES['git-refrescar'](); refrescarChips(); }
  },
  async 'git-al-dia'() {
    const t = await conPlan('poner_al_dia', { revisados: E.revisados }, tareasDe('git'));
    if (t) ACCIONES['git-refrescar']();
  },

  // 8 · cierre
  async 'cierre-estado'() {
    const t = await lectura('cierre_estado', {}, tareasDe('cierre'));
    if (t && t.resultado) { E.resultados.cierre = { ...t.resultado, hora: t.fin }; pintarCierre(t.resultado); }
  },
  async 'cierre-nota'() {
    const t = await lectura('cierre_nota', {}, tareasDe('cierre'));
    if (t && t.resultado) {
      res('cierre').insertAdjacentHTML('beforeend', `<div class="estudio"><b>Para terminar:</b><ul>${t.resultado.siguiente.map(x => `<li>${siglas(x)}</li>`).join('')}</ul></div>`);
    }
  },
  async 'cierre-apagar'(b) {
    const t = await conPlan('ec2', { entorno: b.dataset.entorno, accion: 'apagar' }, tareasDe('cierre'));
    if (t) ACCIONES['cierre-estado']();
  },

  // 9 · drift
  'drift-sel'(b) {
    const g = b.dataset.grupo;
    $$('.drift-id').forEach(c => {
      const e = E.catalogo.find(x => x.id === c.value);
      // Los lentos (AP, ~10 min) se eligen a mano: no entran en «Todo» ni en «Meraki».
      c.checked = !e.lento && (g === 'todo' || (g === 'lab' && e.tipo !== 'meraki') || (g === 'meraki' && e.tipo === 'meraki') || (g === 'neg' && e.esperado === 'sync'));
    });
  },
  async 'drift-restos'() {
    const t = await lectura('drift_restos', {}, tareasDe('drift'));
    const r = t && t.resultado;
    const caja = $('#drift-restos');
    if (!caja || !r) return;
    caja.innerHTML = r.limpio ? '' : `<p class="error">Quedan restos de una prueba anterior: ${esc([
      r.pendientes.length && `pendientes ${r.pendientes.join(', ')}`,
      r.ssm.length && `${r.ssm.length} comando(s) de la consola aún corriendo en la EC2`,
      r.drift.length && `drift en el NOC: ${r.drift.join(', ')}`].filter(Boolean).join(' · '))}. Resuélvelos antes de inyectar.</p>`;
  },
  async d3() {
    const t = await conPlan('d3', { isidora: $('#d3-isidora').checked }, tareasDe('drift'));
    if (t && t.resultado) aviso(`D3: ${t.resultado.veredicto}`, t.resultado.veredicto === 'OK' ? '' : 'falla');
  },
  async video() {
    marcar('drift', 'corriendo');
    const t = await conPlan('video', {}, tareasDe('drift'));
    cargarPendientes();
    if (!t || !t.resultado) return marcar('drift', t && t.estado === 'falla' ? 'falla' : 'pendiente');
    const r = t.resultado;
    const faltan = (r.historial && r.historial.faltan) || [];
    aviso(`Video v4: lote ${r.lote ? r.lote.detectados : '—'} · historial ${faltan.length ? 'incompleto: ' + faltan.join(', ') : 'completo (usuario e IP)'}`, (r.pendientes.length || faltan.length) ? 'aviso' : '');
    marcar('drift', r.pendientes.length ? 'aviso' : faltan.length ? 'aviso' : 'ok');
  },
  async 'ping-vivo'() {
    try {
      const r = await api('/api/drift/ping-vivo', { metodo: 'POST', cuerpo: {} });
      aviso(`Ping en vivo abierto: ${r.origen} → ${r.destino} (${r.ip}). Ciérralo con Ctrl+C.`);
    } catch (e) { aviso(`No se pudo abrir el ping: ${e.message}`, 'falla'); }
  },
  async drift() {
    const ids = $$('.drift-id:checked').map(c => c.value);
    marcar('drift', 'corriendo');
    const acumular = $('#drift-acumular').checked;  // acumular implica «Dejar para el NOC»
    const t = await conPlan('drift', { ids, forzar: $('#drift-modo').value === 'f', pausar: $('#drift-pausa').checked, noc: $('#drift-noc').checked || acumular, acumular, parar: $('#drift-parar').checked, acceso: $('#drift-acceso').value }, tareasDe('drift'));
    cargarPendientes();
    if (!t || !t.resultado) return marcar('drift', 'pendiente');
    E.resultados.drift = { ...t.resultado, hora: t.fin };
    (E.driftCorridas ||= []).push({ ...t.resultado, hora: t.fin });
    pintarDriftResultado(t.resultado);
    marcar('drift', t.resultado.sin_restaurar.length ? 'falla' : t.resultado.pendientes.length ? 'aviso' : 'ok');
  },
  'drift-acceso'() { return lectura('drift_acceso', {}, tareasDe('drift')); },
  async 'drift-lote'() {
    marcar('drift', 'corriendo');
    const t = await conPlan('drift_lote', {}, tareasDe('drift'));
    cargarPendientes();
    if (!t || !t.resultado) return marcar('drift', t && t.estado === 'falla' ? 'falla' : 'pendiente');
    E.resultados.drift = { ...t.resultado, hora: t.fin };
    pintarDriftResultado(t.resultado);
    const a = t.resultado.atribucion || [];
    $('#drift-lote-atrib').innerHTML = `<p class="sub">Lote: ${esc(t.resultado.segundos_total)} s desde la primera inyección hasta leer el NOC.</p>`
      + tabla(['Escenario', 'Equipos en el NOC', 'Eventos', 'Usuario en la base del NOC'], a.map(x => `<tr><td class="mono">${esc(x.id)}</td><td class="mono">${esc(x.equipos.join(', '))}</td><td>${esc(x.eventos)}</td><td class="${x.ok ? '' : 'error'}">${esc(x.usuarios.join(', ') || 'SIN usuario')}</td></tr>`));
    marcar('drift', a.every(x => x.ok) ? 'aviso' : 'falla');
  },
  async 'drift-lote-revertir'() {
    const t = await conPlan('drift_lote_revertir', {}, tareasDe('drift'));
    cargarPendientes();
    if (t && t.resultado) aviso(`Lote: ${t.resultado.cerrados.length} cerrados, ${t.resultado.abiertos.length} abiertos`);
  },
  async 'drift-verificar-todos'() { await lectura('drift_verificar_todos', {}, tareasDe('drift')); cargarPendientes(); },
  async 'drift-verificar'(b) { await lectura('drift_verificar', { archivo: b.dataset.archivo }, tareasDe('drift')); cargarPendientes(); },
  async 'drift-revertir'(b) { await conPlan('drift_revertir', { archivo: b.dataset.archivo }, tareasDe('drift')); cargarPendientes(); },
  'pipeline-ahora'() { return conPlan('pipeline_ahora', {}, tareasDe('drift')); },
  'ciclo-demo'() { return conPlan('ciclo_demo', { minutos: Number($('#ciclo-minutos').value) }, tareasDe('drift')); },
  'ciclo-volver'() { return conPlan('ciclo_volver', {}, tareasDe('drift')); },
  'ciclo-estado'() { return lectura('ciclo_estado', {}, tareasDe('drift')); },
  'preparar-grabacion'() { return conPlan('preparar_grabacion', { minutos: Number($('#ciclo-minutos').value) }, tareasDe('drift')); },

  // 10 · roles del NOC
  async roles() {
    const campos = ['#roles-clave', '#roles-otp'].map(s => $(s));
    const datos = {
      usuario: $('#roles-usuario').value.trim(), clave: campos[0].value, otp: campos[1].value.trim(),
      a4: $('#roles-a4').checked, verificar_tls: $('#roles-tls').checked,
    };
    campos.forEach(c => { c.value = ''; });  // no quedan en la página
    marcar('roles', 'corriendo');
    const t = await conPlan('roles', datos, tareasDe('roles'));
    if (!t || !t.resultado) return marcar('roles', 'pendiente');
    E.resultados.roles = { ...t.resultado, hora: t.fin };
    pintarRoles(t.resultado);
    const r = t.resultado;
    marcar('roles', r.error || (r.filas || []).some(f => !f.ok) || (r.creadas || []).length !== (r.eliminadas || []).length ? 'falla' : 'ok');
  },

  // resumen
  exportar() { descargar(`resumen_consola_r4_${marcaLocal()}.md`, taparIp(resumenMd())); },

  // barra
  async entorno() {
    const destino = E.sesion.entorno === 'QA' ? 'PRD' : 'QA';
    let palabra = '';
    if (destino === 'PRD') {
      palabra = await abrirModal({ titulo: 'Cambiar a PRD', riesgo: '🔴 producción', entorno: 'PRD', palabra: 'PRD',
        resumen: ['Las opciones pasan a apuntar al Laboratorio Productivo (netenforcer-lab).', 'La consola no enciende ni apaga PRD; la línea base, su reversión y el drift en PRD piden escribir «PRD» (fase D del paso QA→PRD).'],
        reversion: 'Volver a QA con el mismo botón.' });
      if (palabra === null) return;
    }
    try {
      E.sesion = { ...E.sesion, ...(await api('/api/sesion/entorno', { metodo: 'POST', cuerpo: { entorno: destino, palabra } })) };
      pintarChips();
      restaurarPestanas();
      aviso(`Entorno: ${destino}`);
    } catch (e) { aviso(e.message, 'falla'); }
  },
  async 'aws-login'() {
    const caja = document.createElement('div');
    $('#pagina').prepend(caja);
    try {
      const t = await seguir(await api('/api/sesion/aws/login', { metodo: 'POST' }), caja);
      if (t && t.resultado && t.resultado.ok) { E.sesion.aws.arn = t.resultado.arn; pintarChips(); }
    } catch (e) { aviso(e.message, 'falla'); }
  },
};

// ------------------------------------------------------------------ pintores

function pintarRoles(r) {
  const filas = (r.filas || []).map(f => `<tr><td>${esc(f.rol)}</td><td>${esc(f.accion)}</td><td>${esc(f.esperado)}</td>
    <td class="mono">${esc(f.codigo)}</td><td>${led(f.ok ? 'ok' : 'falla')}</td></tr>`);
  const a4 = (r.a4 || []).map(a => `<li>${led(a.ok ? 'ok' : 'falla')} ${esc(a.escenario || '')} ${esc(a.equipo)}: ${siglas(a.detalle)}</li>`).join('');
  const obs = (r.observaciones || []).map(o => `<li>${siglas(o)}</li>`).join('');
  const limpio = (r.creadas || []).length === (r.eliminadas || []).length;
  res('roles').innerHTML = `<div class="rejilla">${tarjeta(`${(r.filas || []).filter(f => f.ok).length}/${(r.filas || []).length}`, 'como se esperaba')}
    ${tarjeta(`${(r.eliminadas || []).length}/${(r.creadas || []).length}`, 'cuentas de prueba eliminadas')}</div>
    ${r.error ? `<p class="error">${esc(r.error)}</p>` : ''}
    ${tabla(['Rol', 'Acción', 'Esperado', 'HTTP', ''], filas)}
    ${a4 ? `<h3>A4: Rollback como operador</h3><ul>${a4}</ul>` : ''}
    ${obs ? `<div class="estudio"><b>Observaciones:</b><ul>${obs}</ul></div>` : ''}
    ${limpio ? '' : '<p class="error">Quedaron cuentas de prueba: revísalas en el NOC.</p>'}
    ${r.informe ? `<p class="sub">Informe: ${enlaceArchivo('auditoria', r.informe, r.informe)}</p>` : ''}`;
}

function pintarInicio(d) {
  const g = d.git;
  const alertas = g.commits_nuevos_main.filter(c => c.alertas).length;
  const mk = d.meraki_detalle || {};
  const nv = d.nota_vigente || {};
  res('inicio').innerHTML = `<div class="rejilla">
    ${tarjeta(g.commits_nuevos_main.length, `commits nuevos en main (${alertas} con alerta)`)}
    ${tarjeta(`${g.rama_atras_de_main} / ${g.rama_adelante_de_main}`, `${g.rama_actual}: atrás / adelante de main`)}
    ${tarjeta(g.cambios_sin_commit.length, 'cambios sin commit')}
    ${tarjeta(d.mensajes_nuevos.length, 'mensajes nuevos en tu buzón')}
    ${tarjeta((d.ec2_detalle || []).map(e => `${e.entorno} ${e.estado}`).join(' · ') || 'sin AWS', 'EC2')}
    ${tarjeta(mk.equipos ? `${mk.equipos.filter(x => x.estado === 'online').length}/${mk.equipos.length}` : 'error', `Meraki en línea · licencia ${mk.licencia ? mk.licencia.estado : '?'}`)}
  </div>
  <h3 class="panel-titulo">Commits nuevos en main</h3>
  ${tabla(['Hash', 'Autor', 'Título', 'Alertas'], g.commits_nuevos_main.map(c => `<tr><td class="mono">${esc(c.hash)}</td><td>${esc(c.autor)}</td><td>${siglas(c.titulo)}</td><td>${c.alertas ? ins(c.alertas, 'falla') : ''}</td></tr>`))}
  <h3 class="panel-titulo">Mensajes del equipo que trae main</h3>
  ${tabla(['Buzón', 'Mensaje', 'De', 'Asunto'], g.mensajes_en_commits_nuevos.map(m => `<tr><td>${esc(m.buzon)}</td><td>${esc(m.titulo)}</td><td>${esc(m.de)}</td><td>${siglas(m.asunto)}</td></tr>`))}
  <h3 class="panel-titulo">Tu buzón (estado nuevo)</h3>
  ${tabla(['Mensaje', 'Fecha', 'De', 'Asunto'], d.mensajes_nuevos.map(m => `<tr><td>${esc(m.titulo)}</td><td>${esc(m.Fecha)}</td><td>${esc(m.De)}</td><td>${siglas(m.Asunto)}</td></tr>`))}
  ${(nv.pendientes || []).length ? `<h3 class="panel-titulo">Qué toca ahora · pendientes de la nota ${esc(nv.archivo)}</h3><ul class="hoy">${nv.pendientes.map(p => `<li>${enlaces(siglas(p))}</li>`).join('')}</ul>` : ''}
  <h3 class="panel-titulo">Tablero · foto del último cierre</h3>
  ${nv.tablero_atrasado ? `<p>${ins(`Tablero de las ${nv.tablero_hora}: hay avances más nuevos en la nota ${nv.archivo}`, 'aviso')}</p>` : ''}
  <p class="sub">${siglas(d.tablero.hoy_titulo || '')}${d.tablero.hoy_titulo ? ' · ' : ''}Última actualización: ${siglas(d.tablero.ultima_actualizacion || '—')}</p>
  ${(d.tablero.hoy || []).length ? `<ul class="hoy">${d.tablero.hoy.map(p => `<li>${enlaces(siglas(p))}</li>`).join('')}</ul>` : '<p class="vacio">El tablero no tiene sección «0-hoy».</p>'}
  ${(nv.puntos || []).length ? `<h3 class="panel-titulo">Nota de sesión vigente · ${esc(nv.archivo)}</h3><ul class="hoy">${nv.puntos.map(p => `<li>${enlaces(siglas(p))}</li>`).join('')}</ul>` : ''}
  ${(d.tablero.pendientes || []).length ? `<details><summary class="sub">Pendientes abiertos del tablero (${d.tablero.pendientes.length})</summary><ul>${d.tablero.pendientes.map(p => `<li>${siglas(p)}</li>`).join('')}</ul></details>` : ''}
  ${d.notas_claudeai.length ? `<p>${ins(`${d.notas_claudeai.length} notas de claude.ai por incorporar`, 'aviso')} (las incorpora Claude Code)</p>` : ''}`;
}

// Semáforo único de las EC2: verde solo encendida; ámbar en tránsito; gris apagada.
function claseEc2(estado) {
  return estado === 'running' ? 'ok' : ['pending', 'stopping', 'rebooting'].includes(estado) ? 'aviso' : 'pendiente';
}

// Hora local del PC (Chile) para nombres de archivo: AAAA-MM-DD_HHMM.
function marcaLocal(d = new Date()) {
  const p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}`;
}

function pintarEc2(filas) {
  res('ec2').innerHTML = tabla(['Entorno', 'Instancia', 'Estado', 'Último encendido o apagado', 'Acción'], filas.map(f => {
    const clase = claseEc2(f.estado);
    let accion = '';
    if (f.entorno === 'PRD') accion = '<span class="sub">PRD se acuerda con el equipo</span>';
    else if (f.estado === 'stopped') accion = `<button class="btn chico" data-accion="ec2-accion" data-entorno="QA" data-que="encender">Encender</button>`;
    else if (f.estado === 'running') accion = `<button class="btn chico peligro" data-accion="ec2-accion" data-entorno="QA" data-que="apagar">Apagar</button>`;
    return `<tr><td>${siglas(f.entorno)}</td><td>${esc(f.nombre)}<div class="sub mono">${esc(f.id)}</div></td>
      <td>${led(clase)} ${esc(f.estado)}</td><td class="mono">${esc(f.ultimo_evento || '—')}</td><td>${accion}</td></tr>`;
  })) + `<p class="sub solo-estudio">running = encendida (gasta créditos) · stopped = apagada. CloudTrail registra quién hizo cada acción. «Cursor» es un segundo usuario de Cristian: lo recomendable es un solo usuario IAM por persona, con MFA.</p>`;
}

function pintarMeraki(mk) {
  const enLinea = mk.equipos.filter(x => x.estado === 'online').length;
  const nombre = s => (mk.equipos.find(x => x.serial === s) || {}).nombre || s;
  res('meraki').innerHTML = `<div class="rejilla">
    ${tarjeta(mk.licencia.estado, mk.licencia.vence && mk.licencia.vence !== 'N/A' ? `licencia · vence ${mk.licencia.vence}`
    : mk.licencia.gracia_hasta ? `licencia · gracia hasta el ${mk.licencia.gracia_hasta} (fuente: ${mk.licencia.gracia_fuente}; la API no la informa) · faltan ${mk.licencia.gracia_dias} días`
    : 'licencia · vence N/A')}
    ${tarjeta(`${enLinea}/${mk.equipos.length}`, 'equipos en línea')}
    ${tarjeta(mk.warm_spare.activo ? 'activo' : 'NO', `warm spare: ${nombre(mk.warm_spare.primario)} → ${nombre(mk.warm_spare.respaldo)}`)}
    ${tarjeta(mk.api_1h.total, `solicitudes API 1 h (${mk.api_1h['429']} con 429)`)}
  </div>
  <h3 class="panel-titulo">Equipos</h3>
  ${tabla(['Estado', 'Nombre', 'Modelo', 'Serie', 'IP de gestión', 'Firmware'], mk.equipos.map(x => `<tr><td>${led(x.estado === 'online' ? 'ok' : 'falla')} ${esc(x.estado)}</td>
    <td>${esc(x.nombre)}</td><td>${siglas(x.modelo)}</td><td class="mono">${esc(x.serial)}</td><td class="mono">${esc(x.ip_gestion)}</td><td class="mono">${esc(x.firmware)}</td></tr>`))}
  <h3 class="panel-titulo">Enlaces WAN</h3>
  ${tabla(['Equipo', 'Rol', 'Interfaz', 'Estado', 'Asignación'], mk.wan.map(w => `<tr><td>${esc(nombre(w.serial))}</td><td>${esc(w.rol)}</td><td>${esc(w.interfaz)}</td>
    <td>${led(w.estado === 'active' ? 'ok' : w.estado === 'ready' ? 'aviso' : 'pendiente')} ${esc(w.estado)}</td><td>${siglas((w.asignacion || '').toUpperCase())}</td></tr>`))}
  <h3 class="panel-titulo">Redes Wi-Fi (SSID)</h3>
  ${tabla(['Estado', 'SSID', 'Oculto', 'Banda', 'VLAN', 'Acción'], mk.ssids.map(s => `<tr><td>${led(s.activo ? 'ok' : 'pendiente')} ${s.activo ? 'encendido' : 'apagado'}</td>
    <td>${esc(s.nombre)}</td><td>${s.oculto ? 'sí' : 'no'}</td><td>${esc(s.banda || '')}</td><td>${esc(s.vlan ?? '—')}</td>
    <td><button class="btn chico ${s.activo ? 'peligro' : ''}" data-accion="ssid" data-numero="${s.numero}" data-activar="${s.activo ? 0 : 1}">${s.activo ? 'Apagar' : 'Encender'}</button></td></tr>`))}
  <p class="sub solo-estudio">Apagar el SSID deja los AP en línea y monitoreados, sin transmitir esa red. Desenchufar un AP lo desconectaría de la nube.</p>`;
}

// Norma chilena: NCG 278 de la Superintendencia de Pensiones y las leyes 21.459, 21.663 y 21.719.
const esChilena = f => (f.normas || []).some(n => /\bNCG\b|\bLey\b/.test(n));

function pintarPreauditoria(r) {
  // Los conteos salen de las mismas filas que se filtran: el título y los filtros siempre cuadran.
  const de = filas => `${filas.filter(f => f.cumple === true).length}/${filas.length}`;
  const N = r.filas.filter(f => f.nivel === 'N'), B = r.filas.filter(f => f.nivel === 'B'), CL = r.filas.filter(esChilena);
  const filtro = `<div class="filtros"><select id="pre-estado"><option value="">Todos los estados</option><option value="false">❌ No cumple</option><option value="true">✅ Cumple</option><option value="null">⚪ No verificable</option></select>
    <select id="pre-nivel"><option value="">Todos (${r.filas.length})</option><option value="N">N · normativo (${N.length})</option><option value="B">B · buena práctica (${B.length})</option><option value="CL">Con norma chilena (${CL.length})</option></select>
    <input type="text" id="pre-q" placeholder="Buscar (control, equipo, norma…)"></div>`;
  const titulo = `${de(r.filas)} controles · ${de(N)} normativos (N) · ${de(B)} buena práctica (B)`;
  res('preauditoria').innerHTML = `<div class="rejilla">${tarjeta(titulo, (r.parcial ? 'resultado (parcial, sin el lab)' : 'resultado') + ` · ${CL.length} citan norma chilena (NCG 278, leyes 21.459, 21.663 y 21.719)`)}</div>
    <p class="sub">Matriz guardada: ${enlaceArchivo('preauditoria', r.ruta.split(/[\\/]/).pop(), r.ruta)}</p>
    <div class="estudio solo-estudio"><b>Cómo leer la matriz</b><ul>${r.leyenda.map(([k, v]) => `<li><b>${esc(k)}:</b> ${siglas(v)}</li>`).join('')}</ul></div>
    ${filtro}<div id="pre-tabla"></div>`;
  const pintar = () => {
    const est = $('#pre-estado').value, niv = $('#pre-nivel').value, q = $('#pre-q').value.toLowerCase();
    const filas = r.filas.filter(f => (!est || String(f.cumple) === est) && (!niv || (niv === 'CL' ? esChilena(f) : f.nivel === niv)) && (!q || JSON.stringify(f).toLowerCase().includes(q)));
    const icono = { true: ['ok', '✅ cumple'], false: ['falla', '❌ no cumple'], null: ['pendiente', '⚪ no verificable'] };
    $('#pre-tabla').innerHTML = tabla(['ID', 'Área', 'Control', 'Nivel', 'Estado', 'Evidencia'], filas.map(f => {
      const [cl, tx] = icono[String(f.cumple)];
      return `<tr class="clic" data-accion="detalle"><td class="mono">${esc(f.id)}</td><td>${siglas(f.area)}</td><td>${siglas(f.control)}</td><td>${esc(f.nivel)}</td>
        <td>${led(cl)} ${tx}</td><td>${siglas(f.evidencia)}</td></tr>
        <tr class="detalle oculto"><td colspan="6"><b>Normas:</b> ${siglas((f.normas || []).join(' · '))}<br><b>Equipos:</b> ${esc((f.equipos || []).join(', '))}</td></tr>`;
    }));
  };
  ['#pre-estado', '#pre-nivel', '#pre-q'].forEach(s => $(s).addEventListener('input', pintar));
  pintar();
}

ACCIONES.detalle = tr => { const d = tr.nextElementSibling; if (d) d.classList.toggle('oculto'); };

function pintarLbMeraki(r) {
  $('#lb-revertir').classList.toggle('oculto', !r.ultima_reversion);
  if (r.ultima_reversion) $('#lb-revertir').title = `Última carga: ${r.ultima_reversion}`;
  const porEtapa = {};
  r.brechas.forEach(b => (porEtapa[b.etapa] = porEtapa[b.etapa] || []).push(b));
  const etapas = Object.entries(r.etapas).map(([e, d]) => {
    const lista = porEtapa[e] || [];
    return `<div class="tarjeta"><div class="panel-cab"><div>${led(lista.length ? 'aviso' : 'ok')} <b>Etapa ${esc(e)}</b> · ${siglas(d.titulo)} <span class="sub">(riesgo ${esc(d.riesgo)})</span></div>
      ${lista.length ? `<button class="btn chico peligro" data-accion="lb-meraki-etapa" data-etapa="${esc(e)}">Aplicar las elegidas de la etapa ${esc(e)}</button>` : ins('cumple', 'ok')}</div>
      ${lista.length ? `<ul>${lista.map(b => `<li><label class="casilla"><input type="checkbox" class="lb-cambio" data-etapa="${esc(e)}" value="${esc(b.clave)}" checked>
        ${siglas(b.recurso)}: ${siglas(b.detalle)}</label></li>`).join('')}</ul>` : ''}</div>`;
  }).join('');
  $('#lb-meraki-res').innerHTML = `<p class="sub">Línea base ${esc(r.version)} · ${r.brechas.length ? `${r.brechas.length} brechas` : 'Meraki cumple la línea base: no hay nada que cargar.'}</p>${etapas}`;
}

function pintarLbLab(r) {
  $('#lb-lab-res').innerHTML = `<div class="rejilla">${tarjeta(r.totales, r.parcial ? 'medición parcial (sin el lab)' : 'medición')}</div>
    ${tabla(['ID', 'Control', 'Equipos que fallan', 'Corrección', 'Responsable en PRD'], r.items.map(i => `<tr><td class="mono">${esc(i.id)}</td><td>${siglas(i.control)}</td>
      <td>${esc(i.equipos.join(', '))}</td><td>${i.automatica ? ins(`automática en ${E.sesion.entorno}`, 'ok') : ins('manual', 'aviso')} ${siglas(i.como)}</td><td>${esc(i.responsable)}</td></tr>`))}
    ${r.aplicable ? `<p class="sub">Elige qué corregir en ${esc(E.sesion.entorno)} (cada carga deja su reversión en la EC2):</p>
      <div class="fila-botones">${Object.entries(r.grupos).map(([g, titulo]) => `<label class="casilla"><input type="checkbox" class="lb-grupo" value="${esc(g)}" checked> ${siglas(titulo)}</label>`).join('')}
      <button class="btn peligro" data-accion="lb-lab-aplicar">Cargar en ${esc(E.sesion.entorno)} las elegidas</button></div>`
    : '<div class="fila-botones"><span class="sub">No hay correcciones automáticas aplicables (o falta el lab, o es PRD).</span></div>'}`;
}

async function cargarHistorial() {
  const caja = $('#historial-res');
  if (!caja) return;
  try {
    const h = await api('/api/historial');
    E.historial = h;
    const claseEstado = { aplicado: 'ok', revertido: 'pendiente' };
    caja.innerHTML = tabla(['Fecha', 'Dónde', 'Cambio', 'Respaldo / reversión', 'Estado', ''], h.cambios.map(c => `<tr>
      <td class="mono">${esc(c.fecha)}</td><td>${c.tipo === 'meraki' ? 'Meraki (sitio real)' : `Lab de ${esc(c.entorno || (['QA', 'PRD'].includes(c.detalle) ? c.detalle : 'QA'))}`}</td>
      <td>${siglas(c.titulo)}${c.detalle ? `<div class="sub">${siglas(c.detalle)}</div>` : ''}</td><td class="mono">${esc(c.ref)}</td>
      <td>${led(claseEstado[c.estado] || 'aviso')} ${esc(c.estado)}</td>
      <td>${c.revertible ? `<button class="btn chico peligro" data-accion="revertir-cambio" data-id="${esc(c.id)}">Revertir</button>`
        : c.estado === 'aplicado' ? '<span class="sub" title="Cada reversión vuelve a la foto previa a su carga: revertir este borraría lo que se hizo después.">revertir antes los más nuevos</span>' : ''}</td></tr>`));
  } catch (e) { caja.innerHTML = `<p class="error">${esc(e.message)}</p>`; }
}

const SEVS = ['Crítica', 'Alta', 'Media', 'Baja', 'Info'];

function pintarAuditoria(r) {
  E.audFilas = r.filas;
  const n = est => r.filas.filter(f => f.estado === est).length;
  const fallas = r.filas.filter(f => f.estado === 'falla');
  const c = r.comparacion;
  res('auditoria').innerHTML = `<div class="rejilla">
    ${SEVS.slice(0, 4).map(s => tarjeta(fallas.filter(f => f.severidad === s).length, `fallas ${s.toLowerCase()}`)).join('')}
    ${tarjeta(n('riesgo_aceptado'), 'riesgos aceptados')}${tarjeta(n('compensado'), 'compensados')}${tarjeta(n('cumple'), 'cumple')}${tarjeta(n('no_verificable'), 'no verificables')}</div>
    <p class="sub">Corrida ${esc(r.carpeta)} · <a class="btn chico primario" href="/api/auditoria/pdf?carpeta=${encodeURIComponent(r.carpeta)}" download>⬇ Descargar PDF (para WhatsApp)</a> ·
      ${enlaceArchivo('auditoria', `${r.carpeta}/informe.html`, 'informe.html')} ·
      ${enlaceArchivo('auditoria', `${r.carpeta}/correcciones.csv`, 'correcciones.csv')}
      ${c ? ` · ${enlaceArchivo('auditoria', `${r.carpeta}/comparacion.md`, 'comparacion.md')}` : ''}
      ${r.org_problema ? ` · ${ins(r.org_problema, 'falla')}` : ''}${r.parcial ? ` · ${ins('sin el lab', 'aviso')}` : ''}</p>
    ${c ? `<p>${ins(`corregidas ${c.corregido.length}`, 'ok')} ${ins(`compensadas ${(c.compensado || []).length}`, 'neutro')} ${ins(`aceptadas ${(c.aceptado || []).length}`, 'neutro')}
      ${ins(`siguen ${c.sigue.length}`, 'aviso')} ${ins(`nuevas ${c.nuevo.length}`, 'falla')}
      <span class="sub">frente a ${esc(r.anterior || 'ninguna')} (componentes: ${esc((r.componentes_comparados || []).join(', ') || 'ninguno')})</span></p>` : ''}
    <p class="sub">Borradores de mensaje (se revisan con Claude Code antes de publicar): ${(r.borradores || []).map(b => enlaceArchivo('auditoria', `${r.carpeta}/${b}`, b)).join(' · ') || 'ninguno'}</p>
    <div class="filtros"><select id="aud-estado" data-filtro><option value="falla">Fallas</option><option value="riesgo_aceptado">Riesgos aceptados</option><option value="compensado">Compensados</option><option value="">Todos</option><option value="cumple">Cumple</option><option value="no_verificable">No verificable</option></select>
      <select id="aud-sev" data-filtro><option value="">Toda severidad</option>${SEVS.map(s => `<option>${s}</option>`).join('')}</select>
      <select id="aud-resp" data-filtro><option value="">Todo responsable</option>${[...new Set(r.filas.map(f => f.responsable))].sort().map(x => `<option>${esc(x)}</option>`).join('')}</select>
      <input type="text" id="aud-q" placeholder="Buscar (equipo, texto, ley…)" data-filtro></div><div id="aud-tabla"></div>`;
  $$('[data-filtro]', res('auditoria')).forEach(el => el.addEventListener('input', pintarFilasAuditoria));
  pintarFilasAuditoria();
}

function pintarFilasAuditoria() {
  const est = $('#aud-estado').value, sev = $('#aud-sev').value, resp = $('#aud-resp').value, q = $('#aud-q').value.toLowerCase();
  const claseEst = { falla: 'falla', riesgo_aceptado: 'aceptado', compensado: 'aviso', cumple: 'ok', no_verificable: 'pendiente', info: 'pendiente' };
  const filas = (E.audFilas || []).filter(f => (!est || f.estado === est) && (!sev || f.severidad === sev) && (!resp || f.responsable === resp) && (!q || JSON.stringify(f).toLowerCase().includes(q)));
  $('#aud-tabla').innerHTML = tabla(['ID', 'Equipo', 'Hallazgo', 'Severidad', 'Estado', 'Responsable'], filas.map(f => `<tr class="clic" data-accion="detalle">
    <td class="mono">${esc(f.id)}</td><td>${siglas(f.equipo)}</td><td>${siglas(f.titulo)}</td><td>${ins(f.severidad, f.severidad === 'Info' ? 'neutro' : f.severidad === 'Baja' ? 'neutro' : f.severidad === 'Media' ? 'aviso' : 'falla')}</td>
    <td>${led(claseEst[f.estado] || 'pendiente')} ${esc(f.estado.replace('_', ' '))}</td><td>${esc(f.responsable)}</td></tr>
    <tr class="detalle oculto"><td colspan="6"><b>Evidencia:</b> ${siglas(f.evidencia)}${f.recomendacion ? `<br><b>Recomendación:</b> ${siglas(f.recomendacion)}` : ''}
    ${f.aceptacion ? `<br><b>Riesgo aceptado:</b> ${siglas(f.aceptacion)}` : ''}
    <br><span class="sub">CIS: ${esc(f.cis || '—')} · NIST: ${esc(f.nist || '—')} · ISO: ${esc(f.iso || '—')}${f.legal ? ` · ${siglas(f.legal)}` : ''}</span></td></tr>`));
}

function pintarGit(g) {
  const ci = g.ci_main || {};
  const msgs = g.mensajes_en_commits_nuevos.length + g.buzon_nuevos.length;
  res('git').innerHTML = `<div class="rejilla">
    ${tarjeta(g.rama_actual, 'rama actual')}${tarjeta(g.cambios.length, 'cambios sin commit')}${tarjeta(g.sin_subir, 'commits sin subir')}
    ${tarjeta(`${g.rama_atras_de_main} / ${g.rama_adelante_de_main}`, 'atrás / adelante de main')}
    ${tarjeta(ci.conclusion || (ci.status ? 'en curso' : '—'), `CI de main (${(ci.headSha || '').slice(0, 7)} ${ci.displayTitle || ''})`)}</div>
  <div class="panel-cab"><h3 class="panel-titulo">1. Mensajes primero</h3>
    <label class="casilla"><input type="checkbox" data-accion="git-revisados" ${E.revisados ? 'checked' : ''}> Ya los revisé (requisito para push, PR y fusión)</label></div>
  ${msgs ? tabla(['Dónde', 'Mensaje', 'De', 'Asunto'], [
    ...g.mensajes_en_commits_nuevos.map(m => `<tr><td>main → ${esc(m.buzon)}</td><td>${esc(m.titulo)}</td><td>${esc(m.de)}</td><td>${siglas(m.asunto)}</td></tr>`),
    ...g.buzon_nuevos.map(m => `<tr><td>tu buzón</td><td>${esc(m.titulo)}</td><td>${esc(m.De)}</td><td>${siglas(m.Asunto)}</td></tr>`)]) : '<p class="vacio">No hay mensajes nuevos.</p>'}
  ${g.commits_nuevos_main.length ? `<p>${ins(`${g.commits_nuevos_main.length} commits nuevos en main`, 'aviso')} <button class="btn chico" data-accion="git-al-dia">Poner al día mi rama</button></p>` : ''}
  <h3 class="panel-titulo">2. Cambios y commit</h3>
  ${tabla(['', 'Estado', 'Archivo', ''], g.cambios.map(c => `<tr><td><input type="checkbox" class="git-archivo" value="${esc(c.ruta)}"></td><td class="mono">${esc(c.codigo)}</td>
    <td class="mono">${esc(c.ruta)}</td><td><button class="btn chico" data-accion="diff" data-ruta="${esc(c.ruta)}">Ver diff</button></td></tr>`))}
  <div id="git-diff" class="registro oculto"></div>
  <p class="sub">Mensaje en Conventional Commits (feat:, fix:, test:, docs:, chore:, ci:), sin atribución de IA.</p>
  <textarea id="git-mensaje" placeholder="docs: mensaje al equipo sobre …"></textarea>
  <div class="fila-botones"><button class="btn" data-accion="commit">Preparar commit</button>
    <button class="btn peligro" data-accion="push" ${g.sin_subir === '0' ? 'disabled' : ''}>Push a GitHub (${esc(g.sin_subir)})</button></div>
  <h3 class="panel-titulo">3. Solicitud de integración (PR)</h3>
  <input type="text" id="pr-titulo" class="ancho" placeholder="Título (Conventional Commits)">
  <textarea id="pr-cuerpo" placeholder="Descripción para el equipo (siglas desarrolladas, sin secretos ni IP reales)"></textarea>
  <div class="fila-botones"><button class="btn peligro" data-accion="pr">Abrir PR hacia main</button></div>
  <h3 class="panel-titulo">4. PR abiertas</h3>
  ${tabla(['#', 'Título', 'Autor', 'Rama', ''], (g.prs || []).map(p => `<tr><td>${p.number}</td><td><a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.title)}</a></td>
    <td>${esc((p.author || {}).login || '')}</td><td class="mono">${esc(p.headRefName)}</td>
    <td>${p.headRefName === E.sesion.rama_esperada ? `<button class="btn chico peligro" data-accion="merge" data-numero="${p.number}">Fusionar</button>` : '<span class="sub">de otro rol</span>'}</td></tr>`))}`;
}

function pintarCierre(r) {
  const g = r.git;
  res('cierre').innerHTML = `<div class="rejilla">${tarjeta(g.cambios.length, 'sin commit')}${tarjeta(g.sin_subir, 'sin subir')}${tarjeta(g.adelante_de_main, 'adelante de main (sin PR)')}${tarjeta(r.acciones.length, 'acciones registradas hoy')}</div>
  ${g.cambios.length || g.sin_subir !== '0' ? '<p>' + ins('Hay trabajo sin respaldar', 'aviso') + ' Ve a la pestaña 7 · Git.</p>' : ''}
  <h3 class="panel-titulo">EC2</h3>
  ${tabla(['Entorno', 'Instancia', 'Estado', 'Quién', ''], r.ec2.map(e => `<tr><td>${esc(e.entorno)}</td><td>${esc(e.nombre)}</td><td>${led(claseEc2(e.estado))} ${esc(e.estado)}</td>
    <td>${esc(e.quien || '—')}</td><td>${e.entorno === 'QA' && e.estado === 'running' ? `<button class="btn chico peligro" data-accion="cierre-apagar" data-entorno="QA">Apagar QA</button>` : e.entorno === 'PRD' && e.estado === 'running' ? '<span class="sub">PRD: acuérdalo con el equipo</span>' : ''}</td></tr>`))}
  <h3 class="panel-titulo">Acciones de hoy</h3>
  ${tabla(['Hora (UTC)', 'Entorno', 'Acción', 'Resultado'], r.acciones.slice(-40).reverse().map(a => `<tr><td class="mono">${esc((a.fecha_utc || '').slice(11, 19))}</td><td>${esc(a.entorno || '')}</td><td>${siglas(a.accion)}</td><td class="mono">${esc(String(a.resultado || '').slice(0, 120))}</td></tr>`))}`;
}

async function cargarCatalogo() {
  try {
    E.catalogo = await api('/api/drift/catalogo');
    res('drift').innerHTML = tabla(['', 'ID', 'Equipo', 'Tipo', 'Escenario', 'Esperado', 'NOC', 'Referencia'], E.catalogo.map(e => `<tr><td><input type="checkbox" class="drift-id" value="${esc(e.id)}"></td>
      <td class="mono">${esc(e.id)}</td><td>${esc(e.equipo)}</td><td>${siglas(e.tipo.toUpperCase())}</td><td>${siglas(e.titulo)}${e.lento ? ` <span class="sub">(lento: ~${esc(e.minutos)} min; no entra en «Todo»)</span>` : ''}</td>
      <td>${ins(e.esperado, e.esperado === 'sync' ? 'ok' : 'aviso')}</td><td title="¿Lo restaura el botón Rollback del NOC?">${e.noc ? '✓' : '—'}</td><td class="sub">${siglas(e.referencia || '')}</td></tr>`)) + '<div id="drift-resultado"></div>';
  } catch (e) { res('drift').innerHTML = `<p class="error">${esc(e.message)}</p>`; }
}

async function cargarPendientes() {
  const caja = $('#drift-pendientes');
  if (!caja) return;
  try {
    const ps = await api('/api/drift/pendientes');
    caja.innerHTML = ps.length ? `<h3 class="panel-titulo">Pendientes: drift abiertos (${ps.length})</h3>
      <div class="fila-botones"><button class="btn chico" data-accion="drift-verificar-todos">Verificar todos en el NOC</button><span class="sub">Cierra los que ya volvieron a sync con el Rollback; los demás siguen abiertos.</span></div>` + tabla(['Desde', 'Entorno', 'ID', 'Equipo', 'Escenario', ''], ps.map(p => `<tr><td class="mono">${esc(p.creado.replace('T', ' '))}</td><td>${esc(p.entorno)}</td><td class="mono">${esc(p.id)}</td><td>${esc(p.equipo)}</td><td>${siglas(p.titulo)}</td>
      <td><button class="btn chico" data-accion="drift-verificar" data-archivo="${esc(p.archivo)}">Verificar en el NOC</button> <button class="btn chico peligro" data-accion="drift-revertir" data-archivo="${esc(p.archivo)}">Revertir desde la consola</button></td></tr>`)) : '';
  } catch (e) { caja.innerHTML = `<p class="error">${esc(e.message)}</p>`; }
}

function pintarDriftResultado(r) {
  const m = r.metricas;
  $('#drift-resultado').innerHTML = `<h3 class="panel-titulo">Resultado (${esc(r.carpeta)})</h3><div class="rejilla">
    ${tarjeta(m.detectados, 'detectados')}${tarjeta(m.falsos_positivos, 'falsos positivos')}${tarjeta(m.restaurados, 'restaurados')}
    ${tarjeta(m.deteccion_prom_s ?? '—', 'detección promedio (s)')}${tarjeta(m.restauracion_prom_s ?? '—', 'restauración promedio (s)')}</div>
    ${r.sin_restaurar.length ? `<p class="error">Sin restaurar: ${esc(r.sin_restaurar.join(', '))}. Revisa /root/drift/ (revertir.sh) o el respaldo Meraki.</p>` : ''}
    ${(r.pendientes || []).length ? `<p class="aviso">Abiertos para el NOC: ${esc(r.pendientes.join(', '))}. Míralos en Pendientes.</p>` : ''}
    ${(r.no_inyectados || []).length ? `<p class="aviso">No se inyectaron (el equipo no estaba en sync en el NOC; no se tocó nada): ${esc(r.no_inyectados.join(', '))}.</p>` : ''}
    ${(r.no_corridos || []).length ? `<p class="aviso">No se corrieron (se detuvo antes): ${esc(r.no_corridos.join(', '))}.</p>` : ''}
    ${tabla(['Escenario', 'Acceso', 'Veredicto', 'Detección (s)', 'Restauración (s)', 'Por'], (r.escenarios || []).map(x => `<tr><td class="mono">${esc(x.id)}</td><td>${esc(x.acceso || '—')}</td><td>${esc(x.veredicto)}</td><td>${esc(x.deteccion_s ?? '—')}</td><td>${esc(x.restauracion_s ?? '—')}</td><td>${esc(x.resuelto_por || '—')}</td></tr>`))}
    <p class="sub">${enlaceArchivo('drift', `${r.carpeta}/resumen.md`, 'resumen.md')} · ${enlaceArchivo('drift', `${r.carpeta}/resultados.json`, 'resultados.json')}</p>`;
}

function pintarResumen() {
  const R = E.resultados;
  const filas = [
    ['1 Inicio', R.inicio && `${R.inicio.git.commits_nuevos_main.length} commits nuevos en main · ${R.inicio.mensajes_nuevos.length} mensajes nuevos`, R.inicio && R.inicio.hora],
    ['2 EC2', R.ec2 && R.ec2.filas.map(f => `${f.entorno} ${f.estado}`).join(' · '), R.ec2 && R.ec2.hora],
    ['3 Meraki', R.meraki && `licencia ${R.meraki.licencia.estado} · ${R.meraki.equipos.filter(x => x.estado === 'online').length}/${R.meraki.equipos.length} en línea`, R.meraki && R.meraki.hora],
    ['4 Pre-auditoría', R.preauditoria && R.preauditoria.totales, R.preauditoria && R.preauditoria.hora],
    ['5 Línea base Meraki', R.lb_meraki && `${R.lb_meraki.brechas.length} brechas (${R.lb_meraki.version})`, R.lb_meraki && R.lb_meraki.hora],
    ['5 Línea base lab', R.lb_lab && R.lb_lab.totales, R.lb_lab && R.lb_lab.hora],
    ['6 Drift', (E.driftCorridas || []).length && E.driftCorridas.map(c => `${c.hora}: detectados ${c.metricas.detectados} · falsos positivos ${c.metricas.falsos_positivos} · detección ${c.metricas.deteccion_prom_s ?? '—'} s`).join(' | '), R.drift && R.drift.hora],
    ['7 Auditoría', R.auditoria && `${R.auditoria.filas.filter(f => f.estado === 'falla').length} fallas · ${R.auditoria.filas.filter(f => f.estado === 'riesgo_aceptado').length} riesgos aceptados (${R.auditoria.carpeta})`, R.auditoria && R.auditoria.hora],
    ['8 Revisiones CI', R.revisiones && Object.entries(R.revisiones).filter(([k]) => k !== 'hora').map(([k, v]) => `${k} ${v.ok ? 'OK' : 'FALLA'}`).join(' · '), R.revisiones && R.revisiones.hora],
    ['10 Roles del NOC', R.roles && `${R.roles.filas.filter(f => f.ok).length}/${R.roles.filas.length} como se esperaba · A4 ${R.roles.a4.filter(a => a.ok).length}/${R.roles.a4.length} · cuentas eliminadas ${R.roles.eliminadas.length}/${R.roles.creadas.length}`, R.roles && R.roles.hora],
  ];
  E.filasResumen = filas;
  $('#resumen-res').innerHTML = tabla(['Opción', 'Resultado', 'Hora'], filas.map(([o, t, h]) => `<tr><td>${esc(o)}</td><td>${t ? siglas(t) : '<span class="vacio">sin correr</span>'}</td><td class="mono">${esc(h || '')}</td></tr>`));
}

function resumenMd() {
  pintarResumen();
  const lineas = [`# Resumen de la consola R4 — ${new Date().toLocaleString()}`, '', `Entorno: ${E.sesion.entorno} · rama ${E.sesion.rama}`, '',
    '| Opción | Resultado | Hora |', '|---|---|---|'];
  E.filasResumen.forEach(([o, t, h]) => lineas.push(`| ${o} | ${t || 'sin correr'} | ${h || ''} |`));
  return lineas.join('\n') + '\n';
}

// ------------------------------------------------------------------ barra superior

function pintarChips() {
  const s = E.sesion;
  const ce = $('#chip-entorno');
  ce.textContent = s.entorno === 'PRD' ? 'PRD · Laboratorio Productivo' : 'QA · sandbox';
  ce.className = `chip ${s.entorno === 'PRD' ? 'prd' : 'qa'}`;
  ce.dataset.accion = 'entorno';
  const aws = $('#chip-aws');
  aws.textContent = s.aws.arn ? `AWS ${s.aws.arn.split('/').pop()}` : 'AWS sin sesión';
  aws.className = `chip ${s.aws.arn ? 'ok' : 'falla'}`;
  $('#btn-aws-login').classList.toggle('oculto', !!s.aws.arn);
  $('#btn-aws-login').dataset.accion = 'aws-login';
  const rama = $('#chip-rama');
  rama.textContent = `rama ${s.rama}`;
  rama.className = `chip ${s.rama === s.rama_esperada ? 'ok' : 'falla'}`;
  if (!s.meraki_key) { $('#chip-meraki').textContent = 'Meraki sin API key'; $('#chip-meraki').className = 'chip falla'; }
  document.title = `Consola R4 · ${s.entorno}`;
}

async function refrescarChips() {
  try { E.sesion = { ...E.sesion, ...(await api('/api/sesion')) }; pintarChips(); } catch (e) { /* se reintenta en la próxima acción */ }
}

function reloj() { $('#reloj').textContent = `${new Date().toLocaleString('es-CL')} · solo este PC (127.0.0.1)`; }

async function iniciar() {
  try {
    E.sesion = await api('/api/sesion');
  } catch (e) {
    $('#pagina').innerHTML = `<div class="panel"><p class="error">${esc(e.message)}</p></div>`;
    return;
  }
  if (!E.sesion.entorno_confirmado) await confirmarEntorno();
  const estudio = $('#modo-estudio');
  estudio.checked = leerPref('r4-estudio') === '1';
  document.body.classList.toggle('modo-estudio', estudio.checked);
  estudio.addEventListener('change', () => { document.body.classList.toggle('modo-estudio', estudio.checked); guardarPref('r4-estudio', estudio.checked ? '1' : '0'); });
  pintarChips();
  montar();
  restaurarPestanas();
  reloj(); setInterval(reloj, 1000);
  // Recargar la página no pierde lo que sigue corriendo: se vuelve a enganchar a cada tarea activa.
  api('/api/tareas').then(ts => ts.forEach(t => {
    const pestana = tareasDe(PESTANA_DE_TAREA[t.nombre] || '') ? PESTANA_DE_TAREA[t.nombre] : E.actual;
    seguir(t, tareasDe(pestana));
    marcar(pestana, 'corriendo');
    aviso(`Sigue corriendo: ${t.titulo} (desde las ${t.inicio}).`);
  })).catch(() => {});
  // Estado inicial en paralelo (solo lectura): AWS, EC2, Meraki y Git.
  api('/api/sesion/aws', { metodo: 'POST' }).then(r => {
    E.sesion.aws.arn = r.ok ? r.arn : null; pintarChips();
    if (r.ok) ACCIONES['ec2-refrescar']();
    if (r.ok && E.actual === 'drift' && !E.restosRevisados) { E.restosRevisados = true; ACCIONES['drift-restos'](); }
  }).catch(() => {});
  ACCIONES['meraki-refrescar']();
  ACCIONES['git-refrescar']();
}

document.addEventListener('DOMContentLoaded', iniciar);
