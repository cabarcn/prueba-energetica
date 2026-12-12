// Panel de refrigeración. Lleva el prototipo aprobado (docs/prototipo/) a datos reales.
// Toda la lógica de alarmas vive en el motor; aquí solo se presentan los datos de la API.

const API = {
  resumen: '/api/resumen',
  equipos: '/api/equipos',
  alarmas: '/api/alarmas',
  reglas: '/api/reglas',
  lecturas: '/api/lecturas',
  procesar: '/api/procesar',
};
const VENTANA_MIN = 120; // «últimas 2 horas» del enunciado
const COLOR = {
  linea: '#1F5F8B', limite: '#5A6773', banda: 'rgba(200,53,46,0.10)', bandaTexto: '#A32A23',
  normal: '#A9C6DE', sobre: '#E9A23B', alarma: '#C8352E', faltante: '#EEF1F4',
};
const reducido = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const estado = {
  cargando: true, error: null, mensaje: null,
  resumen: null, equipos: [], alarmas: null, reglas: [], lecturas: {},
  sel: null, ventanaFin: null, filtro: 'todas', hover: null,
  verValores: false, verTexto: false, verYaml: false, sinChart: false,
};
let grafico = null;

// --- Formato es-CL -------------------------------------------------------------

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const dos = (n) => String(n).padStart(2, '0');
const hora = (m) => { const d = ((Math.round(m) % 1440) + 1440) % 1440; return `${dos(Math.floor(d / 60))}:${dos(d % 60)}`; };
const temp = (t) => `${t.toFixed(1).replace('.', ',')} °C`;
const dur = (n) => { if (n < 60) return `${n} min`; const h = Math.floor(n / 60), r = n % 60; return `${h} h${r ? ` ${r} min` : ''}`; };
const fechaHora = (iso) => { const d = new Date(iso); return `${dos(d.getDate())}-${dos(d.getMonth() + 1)}-${d.getFullYear()} a las ${dos(d.getHours())}:${dos(d.getMinutes())}`; };

let diaInicio = null; // Date de las 00:00 del día del archivo
const aMin = (iso) => (new Date(iso) - diaInicio) / 60000;
const desdeMin = (m) => { const d = new Date(diaInicio.getTime() + m * 60000); return `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}T${dos(d.getHours())}:${dos(d.getMinutes())}:00`; };

// --- Datos -----------------------------------------------------------------------

async function pedir(url, opciones) {
  const r = await fetch(url, opciones);
  let cuerpo = null;
  try { cuerpo = await r.json(); } catch { /* sin cuerpo JSON */ }
  if (!r.ok) {
    const e = new Error((cuerpo && cuerpo.detail) || `El servidor respondió ${r.status}.`);
    e.status = r.status;
    throw e;
  }
  return cuerpo;
}

async function cargar() {
  estado.cargando = true; estado.error = null; pintar();
  try {
    const [resumen, equipos, alarmas, reglas] = await Promise.all([
      pedir(API.resumen), pedir(API.equipos), pedir(API.alarmas), pedir(API.reglas),
    ]);
    const inicio = new Date(resumen.desde);
    diaInicio = new Date(inicio.getFullYear(), inicio.getMonth(), inicio.getDate());
    const lecturas = {};
    await Promise.all(equipos.map(async (e) => {
      const q = new URLSearchParams({ equipo: e.equipo_id, desde: resumen.desde, hasta: resumen.hasta });
      const r = await pedir(`${API.lecturas}?${q}`);
      lecturas[e.equipo_id] = r.lecturas.map((l) => ({ m: aMin(l.ts), t: l.temperatura_c, on: l.estado === 'on' }));
    }));
    Object.assign(estado, { resumen, equipos, alarmas, reglas, lecturas, cargando: false });
    if (!estado.sel || !equipos.some((e) => e.equipo_id === estado.sel)) estado.sel = equipoInicial();
  } catch (e) {
    estado.cargando = false;
    estado.error = e.status ? e.message
      : 'No pudimos conectar con el servidor del panel. Revisa que esté corriendo con «python -m monitoreo servir» y vuelve a intentarlo.';
  }
  pintar();
}

async function procesar() {
  const boton = document.querySelector('[data-accion="procesar"]');
  if (boton) { boton.disabled = true; boton.textContent = 'Procesando…'; }
  try {
    const r = await pedir(API.procesar, { method: 'POST' });
    estado.mensaje = { tipo: 'ok', texto: `Datos y reglas leídos de nuevo: ${r.conteos.alarmas} alarma${r.conteos.alarmas === 1 ? '' : 's'} detectada${r.conteos.alarmas === 1 ? '' : 's'}.` };
    await cargar();
  } catch (e) {
    estado.mensaje = { tipo: 'error', texto: `No se pudo procesar de nuevo: ${e.message} El panel sigue mostrando los datos anteriores.` };
    pintar();
  }
}

// --- Derivados -----------------------------------------------------------------

const reglaPorId = (id) => estado.reglas.find((r) => r.id === id);
const nombreDe = (codigo) => (estado.equipos.find((e) => e.equipo_id === codigo) || {}).nombre || codigo;
const esDeTemperatura = (a) => { const r = reglaPorId(a.tipo_alarma); return r && r.tipo === 'condicion_sostenida' && r.parametros.campo === 'temperatura_c'; };
const limiteTemperatura = () => {
  const r = estado.reglas.find((x) => x.activa && x.tipo === 'condicion_sostenida' && x.parametros.campo === 'temperatura_c' && ['>', '>='].includes(x.parametros.operador));
  return r ? Number(r.parametros.valor) : null;
};
const alarmasDe = (codigo) => estado.alarmas.alarmas.filter((a) => a.equipo_id === codigo).map((a) => ({ ...a, ini: aMin(a.inicio), fin: aMin(a.fin) }));
const finDatos = () => aMin(estado.resumen.hasta);
const inicioDatos = () => aMin(estado.resumen.desde);
const intervalo = () => 5;

function equipoInicial() {
  const atencion = estado.equipos.find((e) => e.ahora);
  if (atencion) return atencion.equipo_id;
  const ultimas = [...estado.alarmas.alarmas].sort((a, b) => b.inicio.localeCompare(a.inicio));
  return ultimas.length ? ultimas[0].equipo_id : estado.equipos[0]?.equipo_id;
}

function ventana() {
  const we = estado.ventanaFin ?? finDatos();
  return { ws: we - VENTANA_MIN, we, porDefecto: estado.ventanaFin == null };
}

// --- Iconos ----------------------------------------------------------------------

const svg = (d, t = 14, g = 2.4) => `<svg width="${t}" height="${t}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${g}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const ICONO = {
  ok: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
  temp: '<path d="M14 4v10.5a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
  reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  apagado: '<path d="M12 3v9"/><path d="M18.4 6.6a9 9 0 1 1-12.8 0"/>',
  alerta: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
};
const iconoSituacion = { normal: ICONO.ok, alarma: ICONO.temp, sin_reporte: ICONO.reloj, apagado: ICONO.apagado };

// --- Pintar ------------------------------------------------------------------------

function pintar() {
  const main = document.getElementById('contenido');
  if (grafico) { grafico.destroy(); grafico = null; }
  if (estado.cargando && !estado.resumen) return; // el esqueleto del HTML ya está a la vista
  if (estado.error) { main.innerHTML = vistaError(); return; }
  if (!estado.resumen) return;

  const r = estado.resumen;
  document.getElementById('subtitulo').textContent = `${estado.equipos.length} equipos · una lectura cada ${intervalo()} minutos`;
  document.getElementById('pastillas').innerHTML = `
    <span class="pastilla historico">Datos del ${esc(r.rango_texto.split(',')[0])} · no es en vivo</span>
    <span class="pastilla">Día completo · ${esc((r.rango_texto.split(', ')[1] || '').replace(/^de /, ''))}</span>
    <span class="pastilla">Última lectura <strong class="num">${esc(r.ultima_lectura_texto)}</strong></span>
    <button class="boton" data-accion="procesar" title="Vuelve a leer el archivo y las reglas">Volver a procesar</button>`;

  main.innerHTML = `
    <div class="contenedor" style="gap:20px">
      ${estado.mensaje ? `<div class="aviso-chico" role="status" style="${estado.mensaje.tipo === 'ok' ? 'background:var(--normal-bg);color:var(--normal-fg)' : ''}">${esc(estado.mensaje.texto)}</div>` : ''}
      ${vistaVeredicto()}
      <div class="fila">${vistaTabla()}${vistaGrafico()}</div>
      ${vistaDia()}
      <div class="fila arriba">${vistaAlarmas()}${vistaReglas()}</div>
      <p class="pie">Datos de <code>${esc(r.archivo)}</code> procesados el ${esc(fechaHora(r.procesado))}. ${esc(r.zona_horaria)}.</p>
    </div>`;
  crearGrafico();
}

function vistaError() {
  return `<section class="tarjeta aviso error" role="alert">
    <div class="icono-caja" style="background:var(--alta-bg);color:var(--alta-fg)">${svg(ICONO.alerta, 22, 2)}</div>
    <div style="flex:1 1 420px;min-width:0">
      <h1>No pudimos cargar los datos</h1>
      <p>${esc(estado.error)}</p>
      <button class="boton principal" data-accion="reintentar">Reintentar</button>
    </div></section>`;
}

function vistaVeredicto() {
  const v = estado.resumen.veredicto;
  return `<section class="tarjeta veredicto ${v.nivel}" aria-labelledby="veredicto">
    <div class="veredicto-texto">
      <div class="icono-veredicto">${svg(v.nivel === 'normal' ? ICONO.ok : ICONO.alerta, 26, 2)}</div>
      <div style="min-width:0"><h1 id="veredicto">${esc(v.titulo)}</h1><p>${esc(v.texto)}</p></div>
    </div>
    <div class="cifras">${estado.resumen.cifras.map((c) => `
      <div class="cifra"><div class="chica">${esc(c.etiqueta)}</div><div class="cifra-valor num">${esc(c.valor)}</div></div>`).join('')}
    </div></section>`;
}

function minigrafico(codigo) {
  const lim = limiteTemperatura(), fin = finDatos();
  const pts = estado.lecturas[codigo].filter((p) => p.m >= fin - VENTANA_MIN);
  if (!pts.length) return '';
  const X = (m) => 2 + (m - (fin - VENTANA_MIN)) / VENTANA_MIN * 116;
  const Y = (t) => 3 + (11 - Math.max(0, Math.min(11, t))) / 11 * 26;
  const d = pts.map((p, i) => `${i === 0 || p.m - pts[i - 1].m > intervalo() ? 'M' : 'L'}${X(p.m).toFixed(1)} ${Y(p.t).toFixed(1)}`).join(' ');
  const u = pts[pts.length - 1];
  return `<svg viewBox="0 0 120 32" width="112" height="30" aria-hidden="true">
    ${lim != null ? `<line x1="2" x2="118" y1="${Y(lim)}" y2="${Y(lim)}" stroke="#9AA6B1" stroke-width="1" stroke-dasharray="3 3"/>` : ''}
    <path d="${d}" fill="none" stroke="${COLOR.linea}" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round"/>
    <circle cx="${X(u.m)}" cy="${Y(u.t)}" r="3" fill="${COLOR.linea}"/></svg>`;
}

function vistaTabla() {
  const lim = limiteTemperatura();
  const filas = estado.equipos.map((e) => {
    const elegido = e.equipo_id === estado.sel;
    return `<tr class="${elegido ? 'elegido' : ''}">
      <th scope="row"><button class="boton boton-equipo" data-accion="elegir" data-equipo="${esc(e.equipo_id)}" aria-pressed="${elegido}" aria-label="Ver el gráfico de ${esc(e.nombre)}">${esc(e.nombre)}<small>${esc(e.equipo_id)}</small></button></th>
      <td><span class="situacion ${esc(e.situacion)}">${svg(iconoSituacion[e.situacion] || ICONO.alerta)}${esc(e.situacion_texto)}</span><span class="detalle">${esc(e.detalle)}</span></td>
      <td class="der"><span class="temperatura num ${lim != null && e.temperatura_c > lim ? 'sobre' : ''}">${esc(e.temperatura_texto)}</span></td>
      <td>${esc(e.estado_texto)}</td>
      <td class="num">${esc(e.hora)}</td>
      <td>${minigrafico(e.equipo_id)}</td></tr>`;
  }).join('');
  return `<section class="tarjeta" aria-labelledby="t-estado" style="flex:1 1 640px">
    <div class="cabeza"><h2 id="t-estado">Estado actual de cada equipo</h2><span class="chica">Elige un equipo para ver su gráfico</span></div>
    <div class="tabla-caja"><table class="tabla tabla-estado">
      <thead><tr><th scope="col">Equipo</th><th scope="col">Situación</th><th scope="col" class="der">Temperatura</th><th scope="col">Estado</th><th scope="col">Última lectura</th><th scope="col">Últimas 2 h</th></tr></thead>
      <tbody>${filas}</tbody></table></div></section>`;
}

function datosVentana() {
  const { ws, we } = ventana();
  const pts = estado.lecturas[estado.sel].filter((p) => p.m >= ws && p.m <= we);
  const propias = alarmasDe(estado.sel).filter((a) => a.fin >= ws && a.ini <= we);
  return { ws, we, pts, altas: propias.filter(esDeTemperatura), sinRep: propias.filter((a) => a.tipo === 'sin_reporte'), otras: propias };
}

function tituloGrafico({ pts, altas, sinRep }) {
  const n = nombreDe(estado.sel), lim = limiteTemperatura();
  const enCurso = altas.find((a) => a.en_curso);
  if (enCurso) return `${n} está sobre el límite desde las ${hora(enCurso.ini)} y la alarma sigue activa`;
  if (altas.length) return `${n} estuvo ${dur(altas[0].duracion_min)} sobre el límite, de ${hora(altas[0].ini)} a ${hora(altas[0].fin)}`;
  if (sinRep.length) return `${n} dejó de reportar ${dur(sinRep[0].duracion_min)}, de ${hora(sinRep[0].ini)} a ${hora(sinRep[0].fin)}`;
  if (!pts.length) return `${n} no tiene lecturas en este periodo`;
  const t = pts.map((p) => p.t), mn = Math.min(...t), mx = Math.max(...t);
  return lim != null && mx <= lim ? `${n} se mantuvo bajo el límite, entre ${temp(mn)} y ${temp(mx)}` : `${n} estuvo entre ${temp(mn)} y ${temp(mx)}`;
}

function vistaGrafico() {
  const dv = datosVentana(), { ws, we, porDefecto } = ventana();
  const lim = limiteTemperatura();
  const textoVentana = `${porDefecto ? 'Últimas 2 horas' : 'Periodo de la alarma'}, de ${hora(ws)} a ${hora(we)}`;
  const chips = estado.equipos.map((e) => `<button class="boton" data-accion="elegir" data-equipo="${esc(e.equipo_id)}" aria-pressed="${e.equipo_id === estado.sel}">${esc(e.nombre)}</button>`).join('');
  const valores = [...dv.pts].reverse().map((p) => `<tr><td class="num">${hora(p.m)}</td><td class="der num">${temp(p.t)}</td><td>${p.on ? 'Encendido' : 'Apagado'}</td></tr>`).join('');
  const verTabla = estado.verValores || estado.sinChart;
  return `<section id="grafico" class="tarjeta" aria-labelledby="g-titulo" style="flex:1 1 520px">
    <div><div class="chica" style="font-weight:500">Temperatura · ${esc(textoVentana)}</div>
      <h2 id="g-titulo" style="margin-top:4px;line-height:1.35">${esc(tituloGrafico(dv))}</h2></div>
    <div class="grupo" role="group" aria-label="Elegir equipo">${chips}</div>
    <div class="grafico-caja"><canvas id="lienzo" tabindex="0" role="img" aria-label="Gráfico de temperatura de ${esc(nombreDe(estado.sel))}. ${esc(textoVentana)}. ${esc(tituloGrafico(dv))}. Usa las flechas para recorrer las lecturas."></canvas></div>
    <div class="punto-actual num" id="punto-actual" role="status" aria-live="polite"></div>
    <div class="leyenda">
      <span><svg width="22" height="10" aria-hidden="true"><line x1="1" y1="5" x2="21" y2="5" stroke="${COLOR.linea}" stroke-width="2"/></svg>Temperatura</span>
      ${lim != null ? `<span><svg width="22" height="10" aria-hidden="true"><line x1="1" y1="5" x2="21" y2="5" stroke="${COLOR.limite}" stroke-width="1.5" stroke-dasharray="6 4"/></svg>Límite de la regla</span>` : ''}
      <span><span class="muestra" style="background:#F6DEDC" aria-hidden="true"></span>Periodo en alarma</span>
      <span><span class="muestra rayado" aria-hidden="true"></span>Sin datos</span>
    </div>
    ${porDefecto ? '' : `<div class="ventana-pasada"><span>Estás viendo el periodo de una alarma pasada.</span><button class="boton" data-accion="volver">Volver a las últimas 2 horas</button></div>`}
    <div class="cabeza"><span class="chica">Pasa el cursor o usa las flechas del teclado sobre el gráfico para ver cada lectura.</span>
      <button class="boton" data-accion="valores" aria-expanded="${verTabla}">${verTabla ? 'Ocultar valores' : 'Ver valores en tabla'}</button></div>
    ${verTabla ? `<div class="valores"><table class="tabla"><thead><tr><th scope="col">Hora</th><th scope="col" class="der">Temperatura</th><th scope="col">Estado</th></tr></thead><tbody>${valores}</tbody></table></div>` : ''}
  </section>`;
}

function patronRayado() {
  const c = document.createElement('canvas'); c.width = 8; c.height = 8;
  const x = c.getContext('2d');
  x.fillStyle = '#F1F3F5'; x.fillRect(0, 0, 8, 8);
  x.strokeStyle = '#B3BDC6'; x.lineWidth = 2;
  x.beginPath(); x.moveTo(-2, 10); x.lineTo(10, -2); x.moveTo(-2, 2); x.lineTo(2, -2); x.moveTo(6, 10); x.lineTo(10, 6); x.stroke();
  return x.createPattern(c, 'repeat');
}

function crearGrafico() {
  const lienzo = document.getElementById('lienzo');
  if (!lienzo) return;
  if (typeof window.Chart === 'undefined') {
    estado.sinChart = true;
    lienzo.parentElement.innerHTML = '<div class="sin-grafico">No se pudo cargar la librería del gráfico (Chart.js se descarga de internet). Los mismos valores están en la tabla de abajo.</div>';
    if (!document.querySelector('.valores')) pintar();
    return;
  }
  const plugin = window['chartjs-plugin-annotation'];
  if (plugin && !Chart.registry.plugins.get('annotation')) Chart.register(plugin);

  const dv = datosVentana(), lim = limiteTemperatura(), paso = intervalo();
  const porMinuto = new Map(dv.pts.map((p) => [p.m, p]));
  const datos = [];
  for (let m = Math.ceil(dv.ws / paso) * paso; m <= dv.we; m += paso) {
    const p = porMinuto.get(m);
    datos.push({ x: m, y: p ? p.t : null, p });
  }
  const t = dv.pts.map((p) => p.t);
  const mn = t.length ? Math.min(...t) : 0, mx = t.length ? Math.max(...t) : 10;
  const lo = Math.min(0, Math.floor((mn - 1) / 2) * 2);
  const hi = Math.max(10, Math.ceil((mx + 1) / 2) * 2, lim != null ? Math.ceil(lim + 2) : 0);
  const ultimo = datos.map((d) => d.y != null).lastIndexOf(true);

  const anotaciones = {};
  if (lim != null) {
    anotaciones.limite = { type: 'line', yMin: lim, yMax: lim, borderColor: COLOR.limite, borderWidth: 1.5, borderDash: [6, 4],
      label: { display: true, content: `Límite ${String(lim).replace('.', ',')} °C`, position: 'end', backgroundColor: 'rgba(255,255,255,0.9)', color: '#3D4A55', font: { size: 12, weight: '600' }, yAdjust: -12 } };
  }
  dv.altas.forEach((a, i) => {
    anotaciones[`alarma${i}`] = { type: 'box', xMin: Math.max(a.ini, dv.ws), xMax: Math.min(a.fin, dv.we), backgroundColor: COLOR.banda, borderWidth: 0,
      label: { display: true, content: a.en_curso ? 'Alarma activa' : 'En alarma', position: { x: 'start', y: 'start' }, color: COLOR.bandaTexto, font: { size: 11, weight: '600' } } };
  });
  const rayado = patronRayado();
  for (let i = 1; i < dv.pts.length; i++) {
    if (dv.pts[i].m - dv.pts[i - 1].m > paso) {
      const ancho = dv.pts[i].m - dv.pts[i - 1].m;
      anotaciones[`hueco${i}`] = { type: 'box', xMin: dv.pts[i - 1].m, xMax: dv.pts[i].m, backgroundColor: rayado, borderWidth: 0,
        label: { display: ancho >= 20, content: 'Sin datos', position: { x: 'center', y: 'end' }, color: '#46525D', font: { size: 11, weight: '600' } } };
    }
  }

  const describir = (d) => {
    const p = d.p; if (!p) return '';
    const enAlarma = dv.altas.some((a) => p.m >= a.ini && p.m < a.fin);
    const relacion = lim == null ? '' : (p.t > lim ? (enAlarma ? ' · en alarma' : ' · sobre el límite, aún sin alarma') : ' · bajo el límite');
    return `${hora(p.m)} · ${temp(p.t)} · ${p.on ? 'Encendido' : 'Apagado'}${relacion}`;
  };

  grafico = new Chart(lienzo, {
    type: 'line',
    data: { datasets: [{ data: datos, parsing: false, borderColor: COLOR.linea, borderWidth: 2, spanGaps: false, tension: 0,
      pointRadius: (c) => (c.dataIndex === ultimo ? 5 : 0), pointHoverRadius: 5, pointBackgroundColor: COLOR.linea,
      pointBorderColor: '#FFFFFF', pointBorderWidth: 2 }] },
    options: {
      responsive: true, maintainAspectRatio: false, animation: { duration: reducido ? 0 : 200 },
      interaction: { mode: 'nearest', axis: 'x', intersect: false },
      scales: {
        x: { type: 'linear', min: dv.ws, max: dv.we, grid: { display: false },
          ticks: { stepSize: 30, callback: (v) => hora(v), color: '#5A6773', font: { size: 11 } } },
        y: { min: lo, max: hi, grid: { color: '#EDF0F3' }, title: { display: true, text: '°C', color: '#5A6773' },
          ticks: { stepSize: 2, color: '#5A6773', font: { size: 11 } } },
      },
      plugins: {
        legend: { display: false },
        annotation: { annotations: anotaciones },
        tooltip: { displayColors: false, backgroundColor: '#14212B', padding: 10,
          filter: (item) => item.raw.y != null,
          callbacks: { title: (items) => (items[0] ? hora(items[0].raw.x) : ''), label: (item) => temp(item.raw.y),
            afterLabel: (item) => describir(item.raw).split(' · ').slice(2).join(' · ') } },
      },
      onHover: (_, activos) => { const el = document.getElementById('punto-actual'); if (el) el.textContent = activos[0] ? describir(datos[activos[0].index]) : ''; },
    },
  });

  // Teclado: flechas recorren las lecturas, Escape limpia (equivalente al cursor).
  const indices = datos.map((d, i) => (d.y != null ? i : -1)).filter((i) => i >= 0);
  lienzo.addEventListener('keydown', (ev) => {
    if (!['ArrowLeft', 'ArrowRight', 'Escape', 'Home', 'End'].includes(ev.key)) return;
    ev.preventDefault();
    if (ev.key === 'Escape') { estado.hover = null; grafico.setActiveElements([]); grafico.tooltip.setActiveElements([], { x: 0, y: 0 }); grafico.update(); document.getElementById('punto-actual').textContent = ''; return; }
    let pos = estado.hover == null ? indices.length - 1 : indices.indexOf(estado.hover);
    if (ev.key === 'ArrowLeft') pos = Math.max(0, pos - (estado.hover == null ? 0 : 1));
    if (ev.key === 'ArrowRight') pos = Math.min(indices.length - 1, pos + (estado.hover == null ? 0 : 1));
    if (ev.key === 'Home') pos = 0;
    if (ev.key === 'End') pos = indices.length - 1;
    estado.hover = indices[pos];
    const activo = [{ datasetIndex: 0, index: estado.hover }];
    const punto = grafico.getDatasetMeta(0).data[estado.hover];
    grafico.setActiveElements(activo);
    grafico.tooltip.setActiveElements(activo, { x: punto.x, y: punto.y });
    grafico.update();
    document.getElementById('punto-actual').textContent = describir(datos[estado.hover]);
  });
  lienzo.addEventListener('blur', () => { estado.hover = null; });
}

function vistaDia() {
  const lim = limiteTemperatura(), paso = intervalo();
  const ini = inicioDatos(), fin = finDatos();
  const ranuras = Math.round((fin - ini) / paso) + 1;
  const X0 = 96, ANCHO = 1136, cw = ANCHO / ranuras, alto = 24, sep = 38;
  const filas = estado.equipos.map((e, k) => {
    const porMin = new Map(estado.lecturas[e.equipo_id].map((p) => [p.m, p]));
    const propias = alarmasDe(e.equipo_id);
    const y = 8 + k * sep;
    let celdas = '';
    for (let i = 0; i < ranuras; i++) {
      const m = ini + i * paso, p = porMin.get(m);
      let relleno, texto;
      if (p) {
        const enA = propias.some((a) => esDeTemperatura(a) && m >= a.ini && m < a.fin);
        relleno = enA ? COLOR.alarma : (lim != null && p.t > lim ? COLOR.sobre : COLOR.normal);
        texto = `${e.nombre} · ${hora(m)} · ${temp(p.t)} · ${p.on ? 'encendido' : 'apagado'}${enA ? ' · en alarma' : (lim != null && p.t > lim ? ' · sobre el límite, aún sin alarma' : '')}`;
      } else {
        const enG = propias.some((a) => a.tipo === 'sin_reporte' && m >= a.ini && m < a.fin);
        relleno = enG ? 'url(#rayado-dia)' : COLOR.faltante;
        texto = `${e.nombre} · ${hora(m)} · sin lectura${enG ? ' · alarma de equipo sin reporte' : ''}`;
      }
      celdas += `<rect x="${(X0 + i * cw).toFixed(2)}" y="${y}" width="${(cw + 0.35).toFixed(2)}" height="${alto}" fill="${relleno}"><title>${esc(texto)}</title></rect>`;
    }
    const elegido = e.equipo_id === estado.sel;
    return `<text x="0" y="${y + 17}" font-size="13" font-weight="${elegido ? 700 : 500}" fill="${elegido ? COLOR.linea : '#14212B'}">${esc(e.nombre)}</text>${celdas}`;
  }).join('');
  const altoTotal = 8 + estado.equipos.length * sep + 4;
  const marcas = [0, 180, 360, 540, 720, 900, 1080, 1260, 1440].map((m, i, arr) => {
    const x = X0 + (m - ini) / (ranuras * paso) * ANCHO;
    return `<line x1="${x}" x2="${x}" y1="2" y2="${altoTotal - 6}" stroke="#E3E8EC"/><text x="${x}" y="${altoTotal + 10}" text-anchor="${i === 0 ? 'start' : i === arr.length - 1 ? 'end' : 'middle'}" font-size="12" fill="#5A6773">${m === 1440 ? '24:00' : hora(m)}</text>`;
  }).join('');
  return `<section class="tarjeta" aria-labelledby="t-dia">
    <div class="cabeza" style="align-items:flex-end">
      <div><h2 id="t-dia">Así fue el día, equipo por equipo</h2>
        <p class="ayuda">Cada franja es un equipo y cada rayita, una lectura de ${paso} minutos. Pasa el cursor para ver el detalle.</p></div>
      <div class="leyenda">
        <span><span class="muestra" style="width:12px;height:12px;background:${COLOR.normal}" aria-hidden="true"></span>Normal</span>
        ${lim != null ? `<span><span class="muestra" style="width:12px;height:12px;background:${COLOR.sobre}" aria-hidden="true"></span>Sobre ${String(lim).replace('.', ',')} °C, aún sin alarma</span>` : ''}
        <span><span class="muestra" style="width:12px;height:12px;background:${COLOR.alarma}" aria-hidden="true"></span>Alarma: temperatura alta</span>
        <span><span class="muestra rayado" style="width:12px;height:12px" aria-hidden="true"></span>Alarma: sin reporte</span>
        <span><span class="muestra" style="width:10px;height:10px;background:${COLOR.faltante};border:1px solid #C9D1D8" aria-hidden="true"></span>Lectura faltante</span>
      </div></div>
    <div class="dia-caja"><svg viewBox="0 0 1240 ${altoTotal + 16}" role="img" aria-label="Línea de tiempo de las 24 horas de los ${estado.equipos.length} equipos. El detalle de cada alarma está en la lista Alarmas detectadas.">
      <defs><pattern id="rayado-dia" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="#E6EAEE"/><line x1="0" y1="0" x2="0" y2="5" stroke="#6F7C88" stroke-width="2.2"/></pattern></defs>
      ${marcas}${filas}</svg></div></section>`;
}

function tonoAlarma(a) {
  if (a.tipo === 'sin_reporte') return 'tono-sinrep';
  return { alta: 'tono-alta', media: 'tono-sinrep' }[a.severidad] || 'tono-baja';
}
function iconoAlarma(a) {
  if (a.tipo === 'sin_reporte') return ICONO.reloj;
  const r = reglaPorId(a.tipo_alarma);
  return r && r.parametros.campo === 'estado' ? ICONO.apagado : ICONO.temp;
}

function vistaAlarmas() {
  const todas = estado.alarmas.alarmas, f = estado.filtro;
  const lista = todas.filter((a) => f === 'todas' || a.tipo_alarma === f);
  const tipos = [['todas', 'Todas', todas.length], ...estado.reglas.map((r) => [r.id, r.nombre, estado.alarmas.por_tipo[r.id] || 0])];
  const filtros = tipos.map(([id, nombre, n]) => `<button class="boton filtro" data-accion="filtro" data-tipo="${esc(id)}" aria-pressed="${f === id}">${esc(nombre)} (${n})</button>`).join('');
  const items = lista.map((a) => `
    <div class="alarma">
      <div class="icono-caja ${tonoAlarma(a)}" aria-hidden="true">${svg(iconoAlarma(a), 18, 2.2)}</div>
      <div class="alarma-texto">
        <div class="frase">${esc(a.frase)}</div>
        <div class="meta"><span class="etiqueta ${tonoAlarma(a)}">${esc(a.nombre_regla)}</span>
          ${a.en_curso ? '<span class="etiqueta activa">Sigue activa</span>' : ''}
          <span class="num">Inicio ${esc(a.hora_inicio)} · Duración ${esc(a.duracion_texto)}</span></div>
      </div>
      <button class="boton" data-accion="ver-alarma" data-id="${a.id}">Ver en el gráfico</button>
    </div>`).join('');
  return `<section class="tarjeta" aria-labelledby="t-alarmas" style="flex:1 1 640px;padding-bottom:8px">
    <div class="cabeza" style="align-items:center"><h2 id="t-alarmas">Alarmas detectadas</h2>
      <button class="boton" data-accion="texto" aria-expanded="${estado.verTexto}">${estado.verTexto ? 'Ocultar texto' : 'Ver como texto'}</button></div>
    <div class="grupo" role="group" aria-label="Filtrar alarmas">${filtros}</div>
    ${estado.verTexto ? `<div><div class="chica" style="margin-bottom:6px">Mismo resultado que imprime el detector en la consola:</div><pre class="consola">${esc(estado.alarmas.consola.join('\n'))}</pre></div>` : ''}
    ${items || '<div class="vacio">No hubo alarmas de este tipo en el día.</div>'}
  </section>`;
}

function vistaReglas() {
  const reglas = estado.reglas.map((r) => {
    const n = estado.alarmas.por_tipo[r.id] || 0;
    return `<div class="regla">
      <div class="cabeza"><div class="regla-nombre">${esc(r.nombre)}</div><div class="chica">${r.activa ? (n === 0 ? 'Sin alarmas hoy' : `${n} alarma${n > 1 ? 's' : ''} hoy`) : 'Desactivada'}</div></div>
      <div class="regla-frase">${esc(r.descripcion)}</div>
      <div class="grupo">${r.chips.map((c) => `<span class="chip">${esc(c)}</span>`).join('')}</div></div>`;
  }).join('');
  const yaml = 'reglas:\n' + estado.reglas.map((r) => r.yaml.trimEnd().split('\n').map((l) => `  ${l}`).join('\n')).join('\n\n');
  return `<section class="tarjeta" aria-labelledby="t-reglas" style="flex:1 1 400px">
    <div><h2 id="t-reglas">Reglas que vigilan los equipos</h2>
      <p class="ayuda" style="margin-top:6px">El sistema revisa cada lectura con estas reglas. Viven en un archivo de configuración, así que sumar una regla nueva no exige cambiar el programa.</p></div>
    ${reglas}
    <div class="regla-nueva"><strong style="color:var(--tinta)">¿Una regla nueva?</strong> Por ejemplo, avisar si un equipo pasa más de 20 minutos bajo 0 °C. Se escribe en <code>config/reglas.yaml</code>, se pulsa «Volver a procesar» y aparece aquí sola.</div>
    <div><button class="boton" data-accion="yaml" aria-expanded="${estado.verYaml}">${estado.verYaml ? 'Ocultar configuración' : 'Ver cómo está escrita'}</button></div>
    ${estado.verYaml ? `<pre class="consola">${esc(yaml)}</pre>` : ''}
  </section>`;
}

// --- Interacción: un solo estado de selección --------------------------------------

document.addEventListener('click', (ev) => {
  const el = ev.target.closest('[data-accion]');
  if (!el) return;
  const accion = el.dataset.accion;
  if (accion === 'reintentar') { cargar(); return; }
  if (accion === 'procesar') { procesar(); return; }
  if (accion === 'elegir') { estado.sel = el.dataset.equipo; estado.ventanaFin = null; estado.hover = null; }
  if (accion === 'filtro') estado.filtro = el.dataset.tipo;
  if (accion === 'valores') estado.verValores = !estado.verValores;
  if (accion === 'texto') estado.verTexto = !estado.verTexto;
  if (accion === 'yaml') estado.verYaml = !estado.verYaml;
  if (accion === 'volver') estado.ventanaFin = null;
  if (accion === 'ver-alarma') {
    const a = estado.alarmas.alarmas.find((x) => String(x.id) === el.dataset.id);
    if (a) {
      const ini = aMin(a.inicio), fin = aMin(a.fin), medio = (ini + fin) / 2;
      let e = Math.round((medio + VENTANA_MIN / 2) / 5) * 5;
      e = Math.min(finDatos(), Math.max(inicioDatos() + VENTANA_MIN, e));
      estado.sel = a.equipo_id; estado.ventanaFin = e === finDatos() ? null : e; estado.hover = null;
    }
  }
  const foco = el.dataset.accion === 'elegir' ? `[data-accion="elegir"][data-equipo="${el.dataset.equipo}"]` : null;
  const enGrafico = !!el.closest('#grafico');
  pintar();
  if (accion === 'ver-alarma') document.getElementById('grafico')?.scrollIntoView({ behavior: reducido ? 'auto' : 'smooth', block: 'start' });
  if (foco) (enGrafico ? document.querySelector(`#grafico ${foco}`) : document.querySelector(`section[aria-labelledby="t-estado"] ${foco}`))?.focus();
});

window.addEventListener('DOMContentLoaded', cargar);
