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
  linea: '#5F7A0E', limite: '#4E5A48', banda: 'rgba(200,53,46,0.10)', bandaTexto: '#A32A23',
  normal: '#C3D3A0', sobre: '#E9A23B', alarma: '#C8352E', faltante: '#EEF1F4',
};
const reducido = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const estado = {
  cargando: true, error: null, mensaje: null,
  resumen: null, equipos: [], alarmas: null, reglas: [], lecturas: {},
  sel: null, ventanaFin: null, filtro: 'todas', hover: null,
  verValores: false, sinChart: false, menu: false,
  pagina: 'dashboard', subEquipos: false, filtroEquipos: 'todos', filtroEstado: 'todas', filtroEquipoAlarma: 'todos', graficoFlotante: false, ventanaFlotante: null, origenFlotante: null, alarmaVista: null, alarmaFlotante: null, mantenerVentana: false, irAlGrafico: false, carga: {},
  menuFijo: (() => { try { return localStorage.getItem('panel.menu') !== 'auto'; } catch { return true; } })(),
};
let grafico = null; // gráfico de la página
let graficoVentana = null; // gráfico de la ventana flotante
// Dibuja algo con otro periodo del gráfico sin tocar el de la página.
const conVentana = (fin, fn) => { const antes = estado.ventanaFin; estado.ventanaFin = fin; try { return fn(); } finally { estado.ventanaFin = antes; } };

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
  return { ws: Math.max(inicioDatos(), we - VENTANA_MIN), we, porDefecto: estado.ventanaFin == null };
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

// --- Páginas y navegación ----------------------------------------------------------
// Rutas: #/dashboard · #/equipos · #/equipos/EQ_01 · #/alarmas · #/reglas · #/cargar

const PAGINAS = {
  dashboard: { titulo: 'Dashboard', icono: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>' },
  equipos: { titulo: 'Equipos', icono: '<path d="M12 2v20"/><path d="m4.9 6.5 14.2 11"/><path d="m19.1 6.5-14.2 11"/>' },
  alarmas: { titulo: 'Alarmas', icono: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>' },
  reglas: { titulo: 'Reglas', icono: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="m3 6 1 1 2-2M3 12l1 1 2-2M3 18l1 1 2-2"/>' },
  cargar: { titulo: 'Cargar archivos', icono: '<path d="M12 15V3"/><path d="m7 8 5-5 5 5"/><path d="M5 15v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4"/>' },
};
const ICONO_FIJAR = '<path d="M12 17v5"/><path d="M9 10.8a2 2 0 0 1-1.1 1.8l-1.8.9A2 2 0 0 0 5 15.2V17h14v-1.8a2 2 0 0 0-1.1-1.8l-1.8-.9A2 2 0 0 1 15 10.8V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/>';
const ICONO_FLECHA = '<path d="m6 9 6 6 6-6"/>';

function leerRuta() {
  const [nombre, id] = location.hash.replace(/^#\/?/, '').split('/').map((x) => decodeURIComponent(x || ''));
  const pag = nombre === 'alertas' ? 'alarmas' : nombre; // la dirección antigua sigue funcionando
  const anterior = `${estado.pagina}/${estado.sel}`;
  estado.pagina = PAGINAS[pag] ? pag : 'dashboard';
  if (estado.pagina === 'equipos' && id) {
    if (!estado.equipos.length || estado.equipos.some((e) => e.equipo_id === id)) { estado.pagina = 'equipo'; estado.sel = id; }
  }
  if (estado.pagina === 'equipos' || estado.pagina === 'equipo') estado.subEquipos = true;
  if (`${estado.pagina}/${estado.sel}` !== anterior) estado.graficoFlotante = false;
  if (!estado.mantenerVentana && `${estado.pagina}/${estado.sel}` !== anterior) { estado.ventanaFin = null; estado.alarmaVista = null; estado.hover = null; }
  estado.mantenerVentana = false;
}
const irA = (ruta) => { if (location.hash === ruta) { leerRuta(); pintar(); } else location.hash = ruta; };

function pintar() {
  const main = document.getElementById('contenido');
  if (grafico) { grafico.destroy(); grafico = null; }
  pintarMenu();
  if (estado.cargando && !estado.resumen) return; // el esqueleto del HTML ya está a la vista
  if (estado.error) { main.innerHTML = vistaError(); return; }
  if (!estado.resumen) return;

  const r = estado.resumen;
  const titulo = estado.pagina === 'equipo' ? nombreDe(estado.sel) : PAGINAS[estado.pagina].titulo;
  document.title = `${titulo} · Panel de refrigeración`;

  const paginas = { dashboard: paginaDashboard, equipos: paginaEquipos, equipo: paginaEquipo, alarmas: paginaAlarmas, reglas: paginaReglas, cargar: paginaCargar };
  main.innerHTML = `
    <div class="contenedor" style="gap:20px">
      ${estado.mensaje ? `<div class="aviso-chico" role="status" style="${estado.mensaje.tipo === 'ok' ? 'background:var(--normal-bg);color:var(--normal-fg)' : ''}">${esc(estado.mensaje.texto)}</div>` : ''}
      ${paginas[estado.pagina]()}
      <p class="pie">Datos de <code>${esc(r.archivo)}</code> procesados el ${esc(fechaHora(r.procesado))}. ${esc(r.zona_horaria)}.</p>
    </div>`;
  pintarGraficoFlotante();
  grafico = crearGrafico();
}

// Encabezado de cada página: título, una línea de contexto y la acción «Volver a procesar».
const ceja = () => (estado.resumen ? `<p class="ceja">Datos del ${esc(estado.resumen.rango_texto.split(',')[0])} · no es en vivo</p>` : '');
const cabezaPagina = (titulo, texto, extra = '') => `<div class="pagina-cabeza">
  <div class="pagina-cabeza-texto">${ceja()}<h1 class="titulo-pagina" tabindex="-1">${titulo}${extra}</h1>${texto ? `<p>${texto}</p>` : ''}</div>
  <button class="boton" data-accion="procesar" title="Vuelve a leer el archivo y las reglas">Volver a procesar</button></div>`;

// --- Menú lateral -------------------------------------------------------------------

const miles = (n) => Number(n).toLocaleString('es-CL');
const angosta = () => window.matchMedia('(max-width: 1023px)').matches;

function pintarMenu() {
  const nav = document.getElementById('lateral-contenido');
  const actual = (p) => (estado.pagina === p || (p === 'equipos' && estado.pagina === 'equipo') ? ' aria-current="page"' : '');
  const item = (p, insignia = '', nombre = PAGINAS[p].titulo) => `<a class="nav-item" href="#/${p}"${actual(p)} title="${nombre}" aria-label="${nombre}">
    ${svg(PAGINAS[p].icono, 20, 2)}<span class="nav-texto">${PAGINAS[p].titulo}</span>${insignia}</a>`;
  const listos = !!estado.resumen && !estado.error;
  const alarmas = listos ? estado.alarmas.alarmas.length : 0;
  const activas = listos ? estado.alarmas.alarmas.filter((a) => a.en_curso).length : 0;
  const sub = listos ? estado.equipos.map((e) => `
    <li><a class="nav-subitem" href="#/equipos/${encodeURIComponent(e.equipo_id)}"${estado.pagina === 'equipo' && estado.sel === e.equipo_id ? ' aria-current="page"' : ''}>
      <span class="punto ${esc(e.situacion)}" aria-hidden="true"></span>
      <span class="nav-texto">${esc(e.nombre)} <small>${esc(e.situacion_texto)}</small></span>
      <span class="num nav-dato">${esc(e.temperatura_texto)}</span></a></li>`).join('') : '';
  // Tres grupos con título: qué se mira, qué se configura y qué es de administración.
  const grupo = (id, titulo, items) => `<div class="nav-bloque">
    <p class="nav-seccion" id="sec-${id}">${titulo}</p><ul class="nav" aria-labelledby="sec-${id}">${items}</ul></div>`;
  nav.innerHTML = grupo('monitoreo', 'Monitoreo', `
    <li>${item('dashboard')}</li>
    <li class="nav-grupo">${item('equipos', listos ? `<span class="nav-insignia" aria-hidden="true">${estado.equipos.length}</span>` : '', listos ? `Equipos: ${estado.equipos.length}` : 'Equipos')}
      <button class="nav-desplegar" data-accion="sub-equipos" aria-expanded="${estado.subEquipos}" aria-label="${estado.subEquipos ? 'Ocultar' : 'Mostrar'} la lista de equipos">${svg(ICONO_FLECHA, 16, 2.2)}</button>
      ${sub ? `<ul class="nav-sub"${estado.subEquipos ? '' : ' hidden'}>${sub}</ul>` : ''}</li>
    <li>${item('alarmas', alarmas ? `<span class="nav-insignia${activas ? ' activa' : ''}" aria-hidden="true">${alarmas}</span>` : '',
      alarmas ? `Alarmas: ${alarmas} en el día, ${activas ? `${activas} activa${activas > 1 ? 's' : ''}` : 'todas cerradas'}` : 'Alarmas: ninguna en el día')}</li>
`) + grupo('configuracion', 'Configuración', `
    <li>${item('reglas')}</li>`) + grupo('administracion', 'Administración', `
    <li>${item('cargar', '', 'Cargar archivos (administrador)')}</li>`);
  const fijo = estado.menuFijo;
  document.getElementById('lateral-pie').innerHTML = `<button class="nav-item nav-fijar" data-accion="fijar" aria-pressed="${fijo}"
      title="${fijo ? 'El menú queda siempre abierto. Clic para que se esconda solo.' : 'El menú se reduce a íconos. Clic para dejarlo fijo.'}">
    ${svg(ICONO_FIJAR, 20, 2)}<span class="nav-texto">${fijo ? 'Menú fijo' : 'Se esconde solo'}</span></button>`;
  document.body.classList.toggle('menu-auto', !fijo);
}

function aplicarMenu(enfocar = true) {
  const abierto = estado.menu && angosta();
  document.body.classList.toggle('menu-abierto', abierto);
  document.querySelector('.velo').hidden = !abierto;
  const boton = document.querySelector('[data-accion="menu"]');
  boton.setAttribute('aria-expanded', String(abierto));
  if (!enfocar) return;
  if (abierto) document.querySelector('#lateral .boton-cerrar').focus();
  else boton.focus();
}

function fijarMenu(fijo) {
  estado.menuFijo = fijo;
  try { localStorage.setItem('panel.menu', fijo ? 'fijo' : 'auto'); } catch { /* sin almacenamiento */ }
  pintar();
}

function pintarGraficoFlotante() {
  let d = document.getElementById('dialogo-grafico');
  if (graficoVentana) { graficoVentana.destroy(); graficoVentana = null; }
  // Cerrada, la ventana queda vacía.
  if (!(estado.graficoFlotante && ['equipos', 'equipo', 'alarmas'].includes(estado.pagina))) { if (d) { d.innerHTML = ''; if (d.open) d.close(); } return; }
  if (!d) {
    d = document.createElement('dialog');
    d.id = 'dialogo-grafico'; d.className = 'dialogo dialogo-grafico';
    d.setAttribute('aria-labelledby', 'g-titulo-ventana');
    d.addEventListener('click', (ev) => { if (ev.target === d) d.close(); });
    d.addEventListener('close', () => {
      if (graficoVentana) { graficoVentana.destroy(); graficoVentana = null; }
      d.innerHTML = '';
      if (!estado.graficoFlotante) return;
      estado.graficoFlotante = false; estado.hover = null;
      if (estado.origenFlotante) document.querySelector(estado.origenFlotante)?.focus({ preventScroll: true });
    });
    document.body.appendChild(d);
  }
  // Ids propios de la ventana: no chocan con el gráfico de la página.
  const contenido = conVentana(estado.ventanaFlotante, () => vistaGrafico(estado.pagina === 'equipos', { flotante: true, alarmaId: estado.alarmaFlotante }))
    .replace('<section id="grafico"', '<section id="grafico-ventana"').replace('aria-labelledby="g-titulo"', 'aria-labelledby="g-titulo-ventana"')
    .replace('<h2 id="g-titulo"', '<h2 id="g-titulo-ventana"').replace('<canvas id="lienzo"', '<canvas id="lienzo-ventana"')
    .replace('id="punto-actual"', 'id="punto-actual-ventana"');
  d.innerHTML = `<button class="boton dialogo-cerrar" data-accion="cerrar-grafico">Cerrar</button>${contenido}`;
  if (!d.open) d.showModal();
  graficoVentana = crearGrafico(d.querySelector('#grafico-ventana'), estado.ventanaFlotante);
}

// --- Métricas del día (calculadas con las lecturas que entrega la API) -------------

function metricas(codigo) {
  const L = estado.lecturas[codigo] || [], lim = limiteTemperatura(), paso = intervalo();
  const esperadas = Math.round((finDatos() - inicioDatos()) / paso) + 1;
  const t = L.map((p) => p.t);
  const altas = alarmasDe(codigo).filter(esDeTemperatura);
  const sobre = lim == null ? [] : L.filter((p) => p.t > lim);
  const enAlarma = sobre.filter((p) => altas.some((a) => p.m >= a.ini && p.m < a.fin)).length * paso;
  return {
    recibidas: L.length, esperadas, faltan: Math.max(0, esperadas - L.length),
    min: t.length ? Math.min(...t) : null, max: t.length ? Math.max(...t) : null,
    prom: t.length ? t.reduce((s, x) => s + x, 0) / t.length : null,
    sobreMin: sobre.length * paso, enAlarmaMin: enAlarma, sinAlarmaMin: sobre.length * paso - enAlarma,
    encendido: L.length ? L.filter((p) => p.on).length / L.length : null,
  };
}
const rangoTexto = (a, b) => (temp(a) === temp(b) ? temp(a) : `${temp(a)} a ${temp(b)}`);
const pct = (x, dec = 1) => `${(x * 100).toFixed(dec).replace('.', ',').replace(/,0+$/, '')} %`;

function kpiTemperaturas() {
  const lim = limiteTemperatura();
  const ms = estado.equipos.map((e) => ({ e, m: metricas(e.equipo_id) })).filter((x) => x.m.min != null);
  const lo = Math.min(0, ...ms.map((x) => Math.floor(x.m.min)));
  const hi = Math.max(10, ...ms.map((x) => Math.ceil(x.m.max + 1)), lim != null ? lim + 2 : 0);
  const X = (v) => ((v - lo) / (hi - lo)) * 100;
  const filas = ms.map((x) => `<li class="rango-fila">
    <span class="rango-nombre">${esc(x.e.nombre)}</span>
    <span class="rango-pista" aria-hidden="true">
      ${lim != null ? `<span class="rango-limite" style="left:${X(lim).toFixed(1)}%"></span>` : ''}
      <span class="rango-barra${lim != null && x.m.max > lim ? ' sobre' : ''}" style="left:${X(x.m.min).toFixed(1)}%;width:${Math.max(0.8, X(x.m.max) - X(x.m.min)).toFixed(1)}%"></span>
      <span class="rango-prom" style="left:${X(x.m.prom).toFixed(1)}%"></span></span>
    <span class="rango-texto num">${rangoTexto(x.m.min, x.m.max)} <small>prom. ${temp(x.m.prom)}</small></span></li>`).join('');
  return `<section class="tarjeta kpi" aria-labelledby="k-temp">
    <h2 id="k-temp">Temperatura del día por equipo</h2>
    <div class="chica">Mínima, promedio y máxima de cada equipo${lim != null ? `; la línea discontinua es el límite de ${String(lim).replace('.', ',')} °C` : ''}.</div>
    <ul class="rango">${filas}</ul>
    <div class="leyenda"><span><span class="muestra" style="background:${COLOR.normal}" aria-hidden="true"></span>Rango del día</span>
      <span><span class="muestra" style="background:${COLOR.sobre}" aria-hidden="true"></span>Rango que pasa el límite</span>
      <span><span class="rango-prom-muestra" aria-hidden="true"></span>Promedio</span></div>
  </section>`;
}

// Tarjetas KPI del Dashboard: una cifra, qué es y una línea que la explica. Todo sale de la API.
function tarjetasKpi() {
  const lim = limiteTemperatura(), paso = intervalo();
  const todas = estado.equipos.flatMap((e) => (estado.lecturas[e.equipo_id] || []).map((p) => ({ ...p, e })));
  const ms = estado.equipos.map((e) => ({ e, m: metricas(e.equipo_id) }));
  const alarmas = estado.alarmas.alarmas;
  const activas = alarmas.filter((a) => a.en_curso).length;
  const deTemp = alarmas.filter(esDeTemperatura).length, sinRep = alarmas.filter((a) => a.tipo === 'sin_reporte').length;
  const otras = alarmas.length - deTemp - sinRep;
  const atencion = estado.equipos.filter((e) => e.ahora).length;
  const enAlarma = alarmas.reduce((s, a) => s + a.duracion_min, 0);
  const dentro = lim == null ? null : todas.filter((p) => p.t <= lim).length;
  const max = todas.reduce((x, p) => (!x || p.t > x.t ? p : x), null);
  const prom = todas.length ? todas.reduce((s, p) => s + p.t, 0) / todas.length : null;
  const rec = ms.reduce((s, x) => s + x.m.recibidas, 0), esp = ms.reduce((s, x) => s + x.m.esperadas, 0);
  const faltan = ms.filter((x) => x.m.faltan > 0);
  const apagadas = todas.filter((p) => !p.on).length;
  const plural = (n, uno, varios) => `${miles(n)} ${n === 1 ? uno : varios}`;
  const detalleAlarmas = [deTemp && plural(deTemp, 'de temperatura', 'de temperatura'), sinRep && plural(sinRep, 'sin reporte', 'sin reporte'),
    otras && plural(otras, 'de otra regla', 'de otras reglas')].filter(Boolean).join(' · ');
  const tarjetas = [
    { titulo: 'Equipos que necesitan atención', valor: `${atencion} de ${estado.equipos.length}`, tono: atencion ? 'alta' : 'ok',
      linea: atencion ? 'Tienen una alarma activa o dejaron de reportar.' : 'Ninguno tiene una alarma activa ahora.', ir: '#/equipos' },
    { titulo: 'Alarmas del día', valor: miles(alarmas.length), tono: activas ? 'alta' : '',
      linea: alarmas.length ? `${detalleAlarmas} · ${activas ? plural(activas, 'sigue activa', 'siguen activas') : 'todas cerradas'}` : 'Ninguna regla se activó.', ir: '#/alarmas' },
    { titulo: 'Tiempo total en alarma', valor: enAlarma ? dur(enAlarma) : '0 min', tono: '',
      linea: 'Suma de la duración de todas las alarmas del día.', ir: alarmas.length ? '#/alarmas' : null },
    { titulo: 'Lecturas dentro del límite', valor: dentro == null ? '—' : pct(dentro / todas.length), tono: dentro === todas.length ? 'ok' : '',
      linea: dentro == null ? 'No hay regla de temperatura activa.' : `${miles(dentro)} de ${miles(todas.length)} en ${String(lim).replace('.', ',')} °C o menos.` },
    { titulo: 'Temperatura máxima', valor: max ? temp(max.t) : '—', tono: max && lim != null && max.t > lim ? 'alta' : '',
      linea: max ? `${max.e.nombre} a las ${hora(max.m)}.` : '', ir: max ? `#/equipos/${encodeURIComponent(max.e.equipo_id)}` : null },
    { titulo: 'Temperatura promedio', valor: prom == null ? '—' : temp(prom), tono: '',
      linea: `De los ${estado.equipos.length} equipos durante el día.` },
    { titulo: 'Datos recibidos', valor: pct(rec / esp), tono: faltan.length ? 'aviso' : 'ok',
      linea: faltan.length ? `Faltan ${faltan.map((x) => `${plural(x.m.faltan, 'lectura', 'lecturas')} de ${x.e.nombre}`).join(', ')}.` : `Llegaron las ${miles(esp)} lecturas esperadas.` },
    { titulo: 'Tiempo encendido', valor: todas.length ? pct((todas.length - apagadas) / todas.length) : '—', tono: '',
      linea: apagadas ? `${plural(apagadas, 'lectura', 'lecturas')} con el equipo apagado.` : 'Todos encendidos en todas sus lecturas.' },
  ];
  const tarjeta = (k) => {
    const cuerpo = `<span class="kpi-titulo">${esc(k.titulo)}</span>
      <span class="kpi-cifra num">${esc(k.valor)}</span>
      <span class="kpi-linea">${esc(k.linea)}</span>${k.ir ? '<span class="kpi-ir" aria-hidden="true">→</span>' : ''}`;
    const clase = `kpi-tarjeta${k.tono ? ` kpi-${k.tono}` : ''}`;
    return k.ir ? `<a class="${clase}" href="${k.ir}" aria-label="${esc(`${k.titulo}: ${k.valor}. ${k.linea} Ver detalle.`)}">${cuerpo}</a>` : `<div class="${clase}">${cuerpo}</div>`;
  };
  return { principales: tarjetas.slice(0, 4).map(tarjeta).join(''),
    apoyo: tarjetas.slice(4).map(tarjeta).join('') };
}

// --- Páginas ------------------------------------------------------------------------

function paginaDashboard() {
  const k = tarjetasKpi();
  return `${cabezaPagina('Dashboard', 'Los indicadores más importantes del día. El detalle está en Equipos, Alarmas y Reglas.')}
    <section class="dash" aria-label="Indicadores del día">
      ${k.principales}
      ${k.apoyo}
      ${kpiTemperaturas()}
    </section>`;
}

function paginaEquipos() {
  const atencion = estado.equipos.filter((e) => e.ahora).length;
  return `${cabezaPagina('Equipos', `Último estado de los ${estado.equipos.length} equipos y su temperatura de las últimas 2 horas. ${atencion === 0 ? 'Ninguno necesita atención ahora.' : `${atencion} necesita${atencion > 1 ? 'n' : ''} atención ahora.`}`)}
    ${vistaTabla()}`;
}

function paginaEquipo() {
  const e = estado.equipos.find((x) => x.equipo_id === estado.sel);
  if (!e) return paginaEquipos();
  const m = metricas(e.equipo_id), lim = limiteTemperatura();
  const propias = estado.alarmas.alarmas.filter((a) => a.equipo_id === e.equipo_id);
  const cifras = [
    ['Temperatura ahora', `<span class="${lim != null && e.temperatura_c > lim ? 'sobre-texto' : ''}">${esc(e.temperatura_texto)}</span>`, `${esc(e.estado_texto)} · ${esc(e.hora)}`],
    ['Rango del día', m.min != null ? rangoTexto(m.min, m.max) : '—', m.prom != null ? `promedio ${temp(m.prom)}` : ''],
    [lim != null ? `Tiempo sobre ${String(lim).replace('.', ',')} °C` : 'Tiempo sobre el límite', m.sobreMin ? dur(m.sobreMin) : '0 min', m.enAlarmaMin ? `${dur(m.enAlarmaMin)} con alarma` : 'sin alarmas de temperatura'],
    ['Tiempo encendido', m.encendido != null ? pct(m.encendido) : '—', 'según sus lecturas'],
    ['Lecturas recibidas', `${miles(m.recibidas)} de ${miles(m.esperadas)}`, m.faltan ? `faltan ${m.faltan}` : 'llegaron todas'],
  ].map(([t, v, s]) => `<div class="cifra"><div class="chica">${t}</div><div class="cifra-valor chico num">${v}</div><div class="chica">${s}</div></div>`).join('')
    + cifraAlarmas(propias);
  // Detalle compacto: título, cifras centradas, gráfico y vista del día, sin textos repetidos.
  return `<div class="detalle-equipo">
    ${cabezaPagina(esc(e.nombre), '')}
    <section class="tarjeta" aria-label="Cifras del día de ${esc(e.nombre)}"><div class="cifras cifras-equipo">${cifras}</div></section>
    ${vistaGrafico(false)}
    ${vistaDia([e])}
  </div>`;
}

// Cifra «Alarmas hoy» del detalle: con alarmas, es un botón que muestra la más reciente en el gráfico.
function cifraAlarmas(propias) {
  if (!propias.length) return '<div class="cifra"><div class="chica">Alarmas hoy</div><div class="cifra-valor chico num">0</div><div class="chica">ninguna en el día</div></div>';
  const ultima = [...propias].sort((a, b) => b.inicio.localeCompare(a.inicio))[0];
  const activa = propias.some((a) => a.en_curso);
  const linea = propias.length === 1 ? `${ultima.nombre_regla} · ${ultima.hora_inicio} · ${ultima.duracion_texto}`
    : `la última a las ${ultima.hora_inicio}${activa ? ', sigue activa' : ''}`;
  return `<button class="cifra cifra-accion" data-accion="ver-alarma" data-id="${ultima.id}"
      aria-label="Alarmas hoy: ${propias.length}. ${esc(linea)}. Ver en el gráfico.">
    <span class="chica">Alarmas hoy</span><span class="cifra-valor chico num sobre-texto">${propias.length}</span>
    <span class="chica">${esc(linea)}</span><span class="cifra-ver">Ver en el gráfico →</span></button>`;
}

function paginaAlarmas() {
  const n = estado.alarmas.alarmas.length, activas = estado.alarmas.alarmas.filter((a) => a.en_curso).length;
  const resumen = n === 0 ? 'No hubo alarmas en el día.'
    : `${n} alarma${n > 1 ? 's' : ''} en el día, ${activas === 0 ? 'todas cerradas' : `${activas} sigue${activas > 1 ? 'n' : ''} activa${activas > 1 ? 's' : ''}`}.`;
  return `${cabezaPagina('Alarmas', `${resumen} Cada alarma la genera una de las reglas activas; «Ver gráfico» la muestra sin salir de esta página.`)}
    ${vistaAlarmas()}
    ${vistaDia()}`;
}

const REGLAS_POSIBLES = [
  { titulo: 'Temperatura bajo 0 °C por más de 20 minutos', frase: 'Avisa si un equipo pasa más de 20 minutos seguidos bajo 0 °C.', como: 'Solo configuración', facil: true,
    yaml: `- id: temperatura_bajo_cero
  nombre: Temperatura bajo 0 °C
  descripcion: Avisa si un equipo pasa más de 20 minutos seguidos bajo 0 °C.
  tipo: condicion_sostenida
  severidad: media
  activa: true
  parametros:
    campo: temperatura_c
    operador: "<"
    valor: 0
    duracion_min: 20
    operador_duracion: ">"
    max_hueco_min: 15` },
  { titulo: 'Equipo apagado por más de 60 minutos', frase: 'Avisa si un equipo informa estar apagado durante más de una hora seguida.', como: 'Solo configuración', facil: true,
    yaml: `- id: equipo_apagado
  nombre: Equipo apagado
  descripcion: Avisa si un equipo pasa más de 60 minutos seguidos apagado.
  tipo: condicion_sostenida
  severidad: media
  activa: true
  parametros:
    campo: estado
    operador: "=="
    valor: "off"
    duracion_min: 60
    operador_duracion: ">"
    max_hueco_min: 15` },
  { titulo: 'Temperatura alta solo con el equipo encendido', frase: 'La misma regla de temperatura alta, pero sin contar las lecturas en que el equipo estaba apagado.', como: 'Solo configuración', facil: true,
    yaml: `# En la regla temperatura_alta_sostenida, agregar dentro de parametros:
    solo_si_estado: on` },
  { titulo: 'Subida brusca: más de 3 °C en 10 minutos', frase: 'Avisa si la temperatura de un equipo sube muy rápido, aunque todavía no pase el límite.', como: 'Requiere programar un tipo nuevo', facil: false,
    yaml: `# Tipo nuevo: monitoreo/motor/tipos/variacion_brusca.py + su test.
# Propuesta de configuración (el tipo todavía no existe):
- id: subida_brusca
  nombre: Subida brusca de temperatura
  descripcion: Avisa si la temperatura sube más de 3 °C en 10 minutos.
  tipo: variacion_brusca
  severidad: media
  activa: true
  parametros:
    campo: temperatura_c
    variacion: 3
    ventana_min: 10` },
];

function paginaCargar() {
  const r = estado.resumen, c = r.conteos, k = estado.carga;
  const zona = (tipo, acepta, texto) => `<label class="zona-carga" data-zona="${tipo}">
    <input type="file" accept="${acepta}" data-carga="${tipo}" class="oculto">
    ${svg(PAGINAS.cargar.icono, 26, 1.8)}<span><strong>Elige un archivo</strong> o arrástralo aquí</span><span class="chica">${texto}</span></label>`;
  return `${cabezaPagina('Cargar archivos', 'Revisa un archivo de lecturas o de reglas antes de usarlo: cuántas filas sirven, cuáles tienen error y por qué.', ' <span class="etiqueta tono-baja">Administrador</span>')}
    <div class="aviso-info">Esta página revisa el archivo en tu navegador, sin enviarlo. Para usarlo, reemplaza <code>data/lecturas_24h.csv</code> (o <code>config/reglas.yaml</code>) y pulsa «Volver a procesar».</div>
    <div class="cargas">
      <div class="bloque-titulado"><h2 class="titulo-seccion" id="t-csv">Lecturas de los equipos (CSV)</h2>
        <section class="tarjeta" aria-labelledby="t-csv">
          <div class="actual"><span class="chica">Archivo en uso</span><strong><code>${esc(r.archivo)}</code></strong>
            <span class="chica num">${miles(c.lecturas)} lecturas válidas · ${miles(c.rechazadas)} con error · ${esc(r.rango_texto)}</span></div>
          ${zona('csv', '.csv,text/csv', 'Columnas: timestamp, equipo_id, temperatura_c, estado')}
          ${resultadoCsv(k.csv)}
          <details class="requisitos"><summary>Qué debe tener el archivo</summary><ul>
            <li>Una fila por lectura, con las columnas <code>timestamp</code>, <code>equipo_id</code>, <code>temperatura_c</code> y <code>estado</code>.</li>
            <li>Hora como <code>2026-12-11 14:20:00</code>; separado por coma o punto y coma; la temperatura acepta coma o punto decimal.</li>
            <li>Temperatura entre −40 y 60 °C. Estado: <code>on</code>/<code>off</code>, <code>1</code>/<code>0</code>, <code>true</code>/<code>false</code> o <code>encendido</code>/<code>apagado</code>.</li>
            <li>Las filas con errores no se usan: quedan registradas con su motivo.</li></ul></details>
        </section></div>
      <div class="bloque-titulado"><h2 class="titulo-seccion" id="t-yaml">Reglas (reglas.yaml)</h2>
        <section class="tarjeta" aria-labelledby="t-yaml">
          <div class="actual"><span class="chica">Configuración en uso</span><strong><code>config/reglas.yaml</code></strong>
            <span class="chica num">${estado.reglas.filter((x) => x.activa).length} reglas activas</span></div>
          ${zona('yaml', '.yaml,.yml', 'Si una regla tiene un error, se informa y el panel conserva las reglas anteriores')}
          ${resultadoYaml(k.yaml)}
          <details class="requisitos"><summary>Qué debe tener el archivo</summary><ul>
            <li>Una lista <code>reglas:</code> donde cada regla tiene <code>id</code>, <code>nombre</code>, <code>descripcion</code>, <code>tipo</code>, <code>severidad</code>, <code>activa</code> y <code>parametros</code>.</li>
            <li>Ejemplos listos para copiar en la página Reglas, en «Ver cómo se escribiría».</li></ul></details>
        </section></div>
    </div>`;
}

const botonesCarga = (x, aviso = '') => `${aviso ? `<div class="chica">${esc(aviso)}</div>` : ''}
  <div class="grupo"><button class="boton" data-accion="quitar-carga" data-tipo="${x.tipo}">Quitar</button></div>`;

// Resultado de revisar un CSV: cifras, filas con error (primeras 5) y vista previa (primeras 5 filas).
function resultadoCsv(x) {
  if (!x) return '';
  if (x.error) return `<div class="aviso-chico" role="alert">${esc(x.error)}</div>`;
  const cifras = [['Filas', x.filas], ['Válidas', x.validas], ['Con error', x.conError], ['Repetidas', x.repetidas], ['Equipos', x.equipos]]
    .map(([t, v]) => `<div class="mini-cifra${t === 'Con error' && v ? ' con-error' : ''}"><span class="chica">${t}</span><strong class="num">${miles(v)}</strong></div>`).join('');
  const errores = x.errores.length ? `<div class="errores-carga"><strong>Filas con error</strong><ul>${x.errores.map((e) => `<li><span class="num">Línea ${e.linea}:</span> ${esc(e.motivo)}</li>`).join('')}</ul>
    ${x.conError > x.errores.length ? `<span class="chica">y ${miles(x.conError - x.errores.length)} más</span>` : ''}</div>` : '';
  const vista = `<details class="vista-previa" open><summary>Vista previa · primeras ${x.vista.length} filas</summary><div class="tabla-caja-mini"><table class="tabla mini">
    <thead><tr>${x.columnas.map((col) => `<th scope="col">${esc(col)}</th>`).join('')}</tr></thead>
    <tbody>${x.vista.map((fila) => `<tr>${x.columnas.map((_, i) => `<td>${esc(fila[i] ?? '')}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>`;
  return `<div class="resultado-carga" role="status" tabindex="-1">
    <div><strong>${esc(x.nombre)}</strong> <span class="chica">· ${esc(x.tam)}${x.desde ? ` · de ${esc(x.desde)} a ${esc(x.hasta)}` : ''}</span></div>
    <div class="mini-cifras">${cifras}</div>${errores}${vista}
    ${botonesCarga(x, x.validas ? '' : 'Ninguna fila sirve: revisa el formato antes de usar este archivo.')}</div>`;
}

function resultadoYaml(x) {
  if (!x) return '';
  if (x.error) return `<div class="aviso-chico" role="alert">${esc(x.error)}</div>`;
  return `<div class="resultado-carga" role="status" tabindex="-1"><div><strong>${esc(x.nombre)}</strong> <span class="chica">· ${esc(x.tam)}</span></div>
    <div class="chica">${x.reglas} regla${x.reglas > 1 ? 's' : ''}: ${x.ids.map((i) => `<code>${esc(i)}</code>`).join(', ')}. La revisión completa la hace el programa al «Volver a procesar».</div>
    ${botonesCarga(x)}</div>`;
}

// Misma revisión que el detector (monitoreo/etl/validar.py), hecha en el navegador.
const COLUMNAS_CSV = ['timestamp', 'equipo_id', 'temperatura_c', 'estado'];
const ESTADOS_CSV = new Set(['on', '1', 'true', 'encendido', 'off', '0', 'false', 'apagado']);
const HORA_CSV = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/;
function motivoFila(v) {
  const vacias = COLUMNAS_CSV.filter((col) => !v[col]);
  if (vacias.length) return `columna vacía: ${vacias.join(', ')}`;
  const h = v.timestamp.match(HORA_CSV);
  const fecha = h && new Date(+h[1], +h[2] - 1, +h[3], +h[4], +h[5], +(h[6] || 0));
  if (!h || fecha.getMonth() !== +h[2] - 1 || fecha.getDate() !== +h[3] || +h[4] > 23 || +h[5] > 59) return `hora inválida: «${v.timestamp}»`;
  const t = Number(v.temperatura_c.replace(',', '.'));
  if (!Number.isFinite(t)) return `temperatura no numérica: «${v.temperatura_c}»`;
  if (t < -40 || t > 60) return `temperatura fuera de rango (−40 a 60 °C): ${String(t).replace('.', ',')}`;
  if (!ESTADOS_CSV.has(v.estado.toLowerCase())) return `estado desconocido: «${v.estado}»`;
  return null;
}

async function revisarArchivo(tipo, archivo) {
  if (!archivo) return;
  const texto = await archivo.text();
  const nombre = archivo.name, tam = archivo.size < 1024 ? `${archivo.size} B` : `${miles(Math.round(archivo.size / 1024))} KB`;
  let r;
  if (tipo === 'csv') {
    const lineas = texto.replace(/^﻿/, '').split(/\r?\n/);
    const sep = (lineas[0] || '').includes(';') ? ';' : ',';
    const cols = (lineas[0] || '').split(sep).map((x) => x.trim().toLowerCase());
    const faltan = COLUMNAS_CSV.filter((x) => !cols.includes(x));
    if (!lineas[0]?.trim()) r = { error: `«${nombre}» está vacío.` };
    else if (faltan.length) r = { error: `«${nombre}» no se puede usar: faltan las columnas ${faltan.join(', ')}. La primera fila debe tener timestamp, equipo_id, temperatura_c y estado.` };
    else {
      const errores = [], claves = new Set(), equipos = new Set(), horas = [];
      let filas = 0, validas = 0, conError = 0, repetidas = 0;
      lineas.slice(1).forEach((linea, i) => {
        if (!linea.trim()) return;
        filas += 1;
        const celdas = linea.split(sep).map((x) => x.trim());
        const v = Object.fromEntries(COLUMNAS_CSV.map((col) => [col, celdas[cols.indexOf(col)] ?? '']));
        const motivo = celdas.length !== cols.length ? 'número de columnas distinto al encabezado' : motivoFila(v);
        if (motivo) { conError += 1; if (errores.length < 5) errores.push({ linea: i + 2, motivo }); return; }
        const clave = `${v.equipo_id}|${v.timestamp}`;
        if (claves.has(clave)) { repetidas += 1; return; }
        claves.add(clave); validas += 1; equipos.add(v.equipo_id); horas.push(v.timestamp);
      });
      horas.sort();
      r = { filas, validas, conError, repetidas, equipos: equipos.size, errores, columnas: cols,
        vista: lineas.slice(1).filter((l) => l.trim()).slice(0, 5).map((l) => l.split(sep).map((x) => x.trim())),
        desde: horas[0], hasta: horas[horas.length - 1] };
    }
  } else {
    const ids = [...texto.matchAll(/^\s*-\s*id:\s*(\S+)/gm)].map((x) => x[1]);
    r = ids.length ? { reglas: ids.length, ids }
      : { error: `«${nombre}» no tiene reglas: se esperaba una lista «reglas:» con entradas «- id: ...».` };
  }
  estado.carga[tipo] = { tipo, nombre, tam, ...r };
  pintar();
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

// Grupos del filtro de Equipos: «necesitan atención» usa el mismo criterio que el Dashboard.
const FILTROS_EQUIPOS = [
  ['todos', 'Todos', () => true],
  ['atencion', 'Necesitan atención', (e) => !!e.ahora],
  ['normal', 'Normal', (e) => !e.ahora && e.situacion === 'normal'],
  ['apagado', 'Apagado', (e) => !e.ahora && e.situacion === 'apagado'],
];

function vistaTabla() {
  const lim = limiteTemperatura();
  const filtro = FILTROS_EQUIPOS.find(([id]) => id === estado.filtroEquipos) || FILTROS_EQUIPOS[0];
  const chips = FILTROS_EQUIPOS.map(([id, texto, cumple]) => `<button class="boton filtro" data-accion="filtro-equipos" data-filtro="${id}" aria-pressed="${id === filtro[0]}">${texto} (${estado.equipos.filter(cumple).length})</button>`).join('');
  const visibles = estado.equipos.filter(filtro[2]);
  const filas = visibles.map((e) => {
    return `<tr>
      <th scope="row"><span class="nombre-equipo">${esc(e.nombre)}<small>${esc(e.equipo_id)}</small></span></th>
      <td data-etiqueta="Situación"><span class="situacion ${esc(e.situacion)}">${svg(iconoSituacion[e.situacion] || ICONO.alerta)}${esc(e.situacion_texto)}</span><span class="detalle">${esc(e.detalle)}</span></td>
      <td class="der" data-etiqueta="Temperatura"><span class="temperatura num ${lim != null && e.temperatura_c > lim ? 'sobre' : ''}">${esc(e.temperatura_texto)}</span></td>
      <td data-etiqueta="Estado">${esc(e.estado_texto)}</td>
      <td class="num" data-etiqueta="Última lectura">${esc(e.hora)}</td>
      <td data-etiqueta="Últimas 2 h"><button class="mini-boton" data-accion="ver-grafico" data-equipo="${esc(e.equipo_id)}"
        aria-haspopup="dialog" aria-label="Ver la temperatura de las últimas 2 horas de ${esc(e.nombre)}" title="Ver el gráfico de las últimas 2 horas">${minigrafico(e.equipo_id)}</button></td>
      <td class="der"><a class="enlace-detalle" href="#/equipos/${encodeURIComponent(e.equipo_id)}" aria-label="Ver el detalle de ${esc(e.nombre)}">Detalle →</a></td></tr>`;
  }).join('');
  return `<section class="tarjeta" aria-labelledby="t-estado">
    <div class="cabeza cabeza-tabla"><div><h2 id="t-estado">Estado actual de cada equipo</h2>
      <p class="ayuda">Toca el minigráfico de un equipo para ver su temperatura de las últimas 2 horas, o abre su detalle.</p></div>
      <div class="grupo" role="group" aria-label="Filtrar equipos por situación">${chips}</div></div>
    <div class="tabla-caja"><table class="tabla tabla-estado">
      <thead><tr><th scope="col">Equipo</th><th scope="col">Situación</th><th scope="col" class="der">Temperatura</th><th scope="col">Estado</th><th scope="col">Última lectura</th><th scope="col">Últimas 2 h</th><th scope="col"><span class="oculto">Detalle</span></th></tr></thead>
      <tbody>${filas || `<tr class="sin-filas"><td colspan="7">Ningún equipo está en «${filtro[1].toLowerCase()}» ahora.</td></tr>`}</tbody></table></div></section>`;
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
  const ultima = pts[pts.length - 1].m, { we, porDefecto } = ventana();
  if (porDefecto && we - ultima > intervalo()) return `${n} no envía lecturas desde las ${hora(ultima)}`;
  const t = pts.map((p) => p.t), mn = Math.min(...t), mx = Math.max(...t);
  return lim != null && mx <= lim ? `${n} se mantuvo bajo el límite, entre ${temp(mn)} y ${temp(mx)}` : `${n} estuvo entre ${temp(mn)} y ${temp(mx)}`;
}

// conSelector: los botones de equipo solo van en la ventana flotante de Equipos; el detalle muestra solo su equipo.
// opciones.flotante: sin el aviso «Volver a las últimas 2 horas»; opciones.alarmaId: alarma que se está mostrando.
function vistaGrafico(conSelector = true, opciones = {}) {
  const dv = datosVentana(), { ws, we, porDefecto } = ventana();
  const lim = limiteTemperatura();
  const idAlarma = opciones.alarmaId !== undefined ? opciones.alarmaId : (porDefecto ? null : estado.alarmaVista);
  const al = idAlarma == null ? null : estado.alarmas.alarmas.find((x) => String(x.id) === String(idAlarma));
  const textoVentana = al ? `se muestra de ${hora(ws)} a ${hora(we)}`
    : `${porDefecto ? (we - ws < VENTANA_MIN ? `Desde el inicio de los datos (${dur(we - ws)})` : 'Últimas 2 horas') : 'Periodo elegido'}, de ${hora(ws)} a ${hora(we)}`;
  const chips = estado.equipos.map((e) => `<button class="boton" data-accion="elegir" data-equipo="${esc(e.equipo_id)}" aria-pressed="${e.equipo_id === estado.sel}">${esc(e.nombre)}</button>`).join('');
  const valores = [...dv.pts].reverse().map((p) => `<tr><td class="num">${hora(p.m)}</td><td class="der num">${temp(p.t)}</td><td>${p.on ? 'Encendido' : 'Apagado'}</td></tr>`).join('');
  const verTabla = estado.verValores || estado.sinChart;
  return `<section id="grafico" class="tarjeta" aria-labelledby="g-titulo" style="flex:1 1 520px">
    <div><div class="chica" style="font-weight:500">Temperatura · ${esc(textoVentana)}</div>
      <h2 id="g-titulo" style="margin-top:4px;line-height:1.35">${esc(tituloGrafico(dv))}</h2></div>
    ${conSelector ? `<div class="grupo" role="group" aria-label="Elegir equipo">${chips}</div>` : ''}
    <div class="grafico-caja"><canvas id="lienzo" tabindex="0" role="img" aria-label="Gráfico de temperatura de ${esc(nombreDe(estado.sel))}. ${esc(textoVentana)}. ${esc(tituloGrafico(dv))}. Usa las flechas para recorrer las lecturas."></canvas></div>
    <div class="punto-actual num" id="punto-actual" role="status" aria-live="polite"></div>
    <div class="leyenda">
      <span><svg width="22" height="10" aria-hidden="true"><line x1="1" y1="5" x2="21" y2="5" stroke="${COLOR.linea}" stroke-width="2"/></svg>Temperatura</span>
      ${lim != null ? `<span><svg width="22" height="10" aria-hidden="true"><line x1="1" y1="5" x2="21" y2="5" stroke="${COLOR.limite}" stroke-width="1.5" stroke-dasharray="6 4"/></svg>Límite de la regla</span>` : ''}
      <span><span class="muestra" style="background:#F6DEDC" aria-hidden="true"></span>Periodo en alarma</span>
      <span><span class="muestra rayado" aria-hidden="true"></span>Sin datos</span>
    </div>
    ${porDefecto || opciones.flotante ? '' : `<div class="ventana-pasada"><span>Estás viendo el periodo de una alarma pasada.</span><button class="boton" data-accion="volver">Volver a las últimas 2 horas</button></div>`}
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

function crearGrafico(raiz = document.getElementById('grafico'), fin = estado.ventanaFin) {
  const lienzo = raiz?.querySelector('canvas');
  if (!lienzo) return null;
  const punto = () => raiz.querySelector('.punto-actual');
  if (typeof window.Chart === 'undefined') {
    estado.sinChart = true;
    lienzo.parentElement.innerHTML = '<div class="sin-grafico">No se pudo cargar la librería del gráfico (Chart.js se descarga de internet). Los mismos valores están en la tabla de abajo.</div>';
    if (!document.querySelector('.valores')) pintar();
    return null;
  }
  const plugin = window['chartjs-plugin-annotation'];
  if (plugin && !Chart.registry.plugins.get('annotation')) Chart.register(plugin);

  const dv = conVentana(fin, datosVentana), lim = limiteTemperatura(), paso = intervalo();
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

  const g = new Chart(lienzo, {
    type: 'line',
    data: { datasets: [{ data: datos, parsing: false, borderColor: COLOR.linea, borderWidth: 2, spanGaps: false, tension: 0,
      pointRadius: (c) => (c.dataIndex === ultimo ? 5 : 0), pointHoverRadius: 5, pointBackgroundColor: COLOR.linea,
      pointBorderColor: '#FFFFFF', pointBorderWidth: 2 }] },
    options: {
      responsive: true, maintainAspectRatio: false, animation: { duration: reducido ? 0 : 200 },
      interaction: { mode: 'nearest', axis: 'x', intersect: false },
      scales: {
        x: { type: 'linear', min: dv.ws, max: dv.we, grid: { display: false },
          ticks: { stepSize: 30, callback: (v) => hora(v), color: '#4E5A48', font: { size: 11 } } },
        y: { min: lo, max: hi, grid: { color: '#EEF2E4' }, title: { display: true, text: '°C', color: '#4E5A48' },
          ticks: { stepSize: 2, color: '#4E5A48', font: { size: 11 } } },
      },
      plugins: {
        legend: { display: false },
        annotation: { annotations: anotaciones },
        tooltip: { displayColors: false, backgroundColor: '#0D1117', padding: 10,
          filter: (item) => item.raw.y != null,
          callbacks: { title: (items) => (items[0] ? hora(items[0].raw.x) : ''), label: (item) => temp(item.raw.y),
            afterLabel: (item) => describir(item.raw).split(' · ').slice(2).join(' · ') } },
      },
      onHover: (_, activos) => { const el = punto(); if (el) el.textContent = activos[0] ? describir(datos[activos[0].index]) : ''; },
    },
  });

  // Teclado: flechas recorren las lecturas, Escape limpia (equivalente al cursor).
  const indices = datos.map((d, i) => (d.y != null ? i : -1)).filter((i) => i >= 0);
  lienzo.addEventListener('keydown', (ev) => {
    if (!['ArrowLeft', 'ArrowRight', 'Escape', 'Home', 'End'].includes(ev.key)) return;
    if (ev.key === 'Escape' && estado.hover == null) return; // sin lectura marcada, Escape cierra la ventana
    ev.preventDefault();
    if (ev.key === 'Escape') { estado.hover = null; g.setActiveElements([]); g.tooltip.setActiveElements([], { x: 0, y: 0 }); g.update(); punto().textContent = ''; return; }
    let pos = estado.hover == null ? indices.length - 1 : indices.indexOf(estado.hover);
    if (ev.key === 'ArrowLeft') pos = Math.max(0, pos - (estado.hover == null ? 0 : 1));
    if (ev.key === 'ArrowRight') pos = Math.min(indices.length - 1, pos + (estado.hover == null ? 0 : 1));
    if (ev.key === 'Home') pos = 0;
    if (ev.key === 'End') pos = indices.length - 1;
    estado.hover = indices[pos];
    const activo = [{ datasetIndex: 0, index: estado.hover }];
    const marca = g.getDatasetMeta(0).data[estado.hover];
    g.setActiveElements(activo);
    g.tooltip.setActiveElements(activo, { x: marca.x, y: marca.y });
    g.update();
    punto().textContent = describir(datos[estado.hover]);
  });
  lienzo.addEventListener('blur', () => { estado.hover = null; });
  return g;
}

function vistaDia(lista = estado.equipos) {
  const lim = limiteTemperatura(), paso = intervalo();
  const ini = inicioDatos(), fin = finDatos();
  const ranuras = Math.round((fin - ini) / paso) + 1;
  const X0 = 96, ANCHO = 1136, cw = ANCHO / ranuras, alto = 24, sep = 38;
  const filas = lista.map((e, k) => {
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
    return `<text x="0" y="${y + 17}" font-size="13" font-weight="${elegido ? 700 : 500}" fill="${elegido ? COLOR.linea : '#0D1117'}">${esc(e.nombre)}</text>${celdas}`;
  }).join('');
  const altoTotal = 8 + lista.length * sep + 4;
  const marcas = [0, 180, 360, 540, 720, 900, 1080, 1260, 1440].map((m, i, arr) => {
    const x = X0 + (m - ini) / (ranuras * paso) * ANCHO;
    return `<line x1="${x}" x2="${x}" y1="2" y2="${altoTotal - 6}" stroke="#DDE3CF"/><text x="${x}" y="${altoTotal + 10}" text-anchor="${i === 0 ? 'start' : i === arr.length - 1 ? 'end' : 'middle'}" font-size="12" fill="#4E5A48">${m === 1440 ? '24:00' : hora(m)}</text>`;
  }).join('');
  return `<section class="tarjeta" aria-labelledby="t-dia">
    <div class="cabeza" style="align-items:flex-end">
      <div><h2 id="t-dia">${lista.length === 1 ? `Así fue el día de ${esc(lista[0].nombre)}` : 'Así fue el día, equipo por equipo'}</h2>
        <p class="ayuda">${lista.length === 1 ? 'Cada rayita es' : 'Cada franja es un equipo y cada rayita,'} una lectura de ${paso} minutos. Pasa el cursor para ver el detalle.</p></div>
      <div class="leyenda">
        <span><span class="muestra" style="width:12px;height:12px;background:${COLOR.normal}" aria-hidden="true"></span>Normal</span>
        ${lim != null ? `<span><span class="muestra" style="width:12px;height:12px;background:${COLOR.sobre}" aria-hidden="true"></span>Sobre ${String(lim).replace('.', ',')} °C, aún sin alarma</span>` : ''}
        <span><span class="muestra" style="width:12px;height:12px;background:${COLOR.alarma}" aria-hidden="true"></span>Alarma: temperatura alta</span>
        <span><span class="muestra rayado" style="width:12px;height:12px" aria-hidden="true"></span>Alarma: sin reporte</span>
        <span><span class="muestra" style="width:10px;height:10px;background:${COLOR.faltante};border:1px solid #C9D1D8" aria-hidden="true"></span>Lectura faltante</span>
      </div></div>
    <div class="dia-caja"><svg viewBox="0 0 1240 ${altoTotal + 16}" role="img" aria-label="Línea de tiempo de las 24 horas de ${lista.length === 1 ? esc(lista[0].nombre) : `los ${lista.length} equipos`}. El detalle de cada alarma está en la lista Alarmas detectadas.">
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

// Alarmas: tabla con filtros por estado, regla y equipo. Activas primero; después, la más reciente arriba.
function vistaAlarmas() {
  const todas = estado.alarmas.alarmas;
  const cumpleEstado = (a) => estado.filtroEstado === 'todas' || (estado.filtroEstado === 'activas' ? a.en_curso : !a.en_curso);
  const cumpleRegla = (a) => estado.filtro === 'todas' || a.tipo_alarma === estado.filtro;
  const cumpleEquipo = (a) => estado.filtroEquipoAlarma === 'todos' || a.equipo_id === estado.filtroEquipoAlarma;
  const lista = todas.filter((a) => cumpleEstado(a) && cumpleRegla(a) && cumpleEquipo(a))
    .sort((x, y) => (y.en_curso - x.en_curso) || y.inicio.localeCompare(x.inicio));
  const chipsEstado = [['todas', 'Todas', todas.length], ['activas', 'Activas', todas.filter((a) => a.en_curso).length], ['cerradas', 'Cerradas', todas.filter((a) => !a.en_curso).length]]
    .map(([id, texto, n]) => `<button class="boton filtro" data-accion="filtro-estado" data-estado="${id}" aria-pressed="${estado.filtroEstado === id}">${texto} (${n})</button>`).join('');
  const opcionesRegla = [['todas', 'Todas las reglas'], ...estado.reglas.map((r) => [r.id, `${r.nombre} (${estado.alarmas.por_tipo[r.id] || 0})`])]
    .map(([id, texto]) => `<option value="${esc(id)}"${estado.filtro === id ? ' selected' : ''}>${esc(texto)}</option>`).join('');
  const opcionesEquipo = [['todos', 'Todos los equipos'], ...estado.equipos.map((e) => [e.equipo_id, e.nombre])]
    .map(([id, texto]) => `<option value="${esc(id)}"${estado.filtroEquipoAlarma === id ? ' selected' : ''}>${esc(texto)}</option>`).join('');
  const filas = lista.map((a) => `<tr>
      <td data-etiqueta="Estado"><span class="estado-alarma ${a.en_curso ? 'es-activa' : 'es-cerrada'}">${a.en_curso ? 'Activa' : 'Cerrada'}</span></td>
      <th scope="row" data-etiqueta="Equipo"><span class="nombre-equipo">${esc(nombreDe(a.equipo_id))}<small>${esc(a.equipo_id)}</small></span></th>
      <td data-etiqueta="Regla"><span class="etiqueta ${tonoAlarma(a)} con-icono">${svg(iconoAlarma(a), 13, 2.2)}${esc(a.nombre_regla)}</span></td>
      <td class="num" data-etiqueta="Inicio">${esc(hora(aMin(a.inicio)))}</td>
      <td class="num" data-etiqueta="Fin">${a.en_curso ? 'sigue' : esc(hora(aMin(a.fin)))}</td>
      <td class="num der" data-etiqueta="Duración">${esc(a.duracion_texto)}</td>
      <td class="der"><button class="boton" data-accion="ver-alarma" data-id="${a.id}" aria-haspopup="dialog" aria-label="Ver en el gráfico la alarma de ${esc(nombreDe(a.equipo_id))} de las ${esc(hora(aMin(a.inicio)))}">Ver gráfico</button></td>
    </tr>`).join('');
  const hayFiltro = estado.filtroEstado !== 'todas' || estado.filtro !== 'todas' || estado.filtroEquipoAlarma !== 'todos';
  // Título fuera del recuadro; dentro, solo los filtros y la tabla.
  return `<div class="bloque-titulado"><h2 class="titulo-seccion" id="t-alarmas">Alarmas detectadas</h2>
  <section class="tarjeta" aria-labelledby="t-alarmas">
    <div class="filtros-alarmas">
      <div class="grupo" role="group" aria-label="Filtrar por estado">${chipsEstado}</div>
      <label class="selector"><span class="oculto">Filtrar por regla</span><select data-filtro-alarma="filtro">${opcionesRegla}</select></label>
      <label class="selector"><span class="oculto">Filtrar por equipo</span><select data-filtro-alarma="filtroEquipoAlarma">${opcionesEquipo}</select></label>
      ${hayFiltro ? '<button class="boton boton-texto" data-accion="limpiar-filtros">Quitar filtros</button>' : ''}
    </div>
    <div class="tabla-caja"><table class="tabla tabla-alarmas">
      <thead><tr><th scope="col">Estado</th><th scope="col">Equipo</th><th scope="col">Regla</th><th scope="col">Inicio</th><th scope="col">Fin</th><th scope="col" class="der">Duración</th><th scope="col"><span class="oculto">Gráfico</span></th></tr></thead>
      <tbody>${filas || `<tr class="sin-filas"><td colspan="7">${todas.length ? 'Ninguna alarma cumple estos filtros.' : 'No hubo alarmas en el día.'}</td></tr>`}</tbody></table></div>
  </section></div>`;
}

// Nombres legibles de los tipos de regla y de la severidad.
const TIPOS_REGLA = {
  condicion_sostenida: ['Condición sostenida', 'Un valor cumple una condición durante más de cierto tiempo.'],
  sin_reporte: ['Sin reporte', 'Pasa demasiado tiempo entre dos lecturas seguidas de un equipo.'],
};
const SEVERIDAD = { alta: ['Alta', 'tono-alta'], media: ['Media', 'tono-sinrep'], baja: ['Baja', 'tono-baja'] };

function paginaReglas() {
  const filas = estado.reglas.map((r) => {
    const n = estado.alarmas.por_tipo[r.id] || 0;
    const [tipo, ayudaTipo] = TIPOS_REGLA[r.tipo] || [r.tipo, ''];
    const [sev, tonoSev] = SEVERIDAD[r.severidad] || [r.severidad, 'tono-baja'];
    return `<tr>
      <th scope="row" data-etiqueta="Regla"><span class="regla-nombre">${esc(r.nombre)}</span>${r.activa ? '' : ' <span class="etiqueta tono-baja">Desactivada</span>'}
        <span class="detalle">${esc(r.descripcion)}</span></th>
      <td data-etiqueta="Condición"><div class="grupo">${r.chips.map((c) => `<span class="chip">${esc(c)}</span>`).join('')}</div></td>
      <td data-etiqueta="Tipo"><span title="${esc(ayudaTipo)}">${esc(tipo)}</span></td>
      <td data-etiqueta="Severidad"><span class="etiqueta ${tonoSev}">${esc(sev)}</span></td>
      <td class="num der" data-etiqueta="Alarmas hoy">${r.activa ? n : '—'}</td>
      <td class="der"><button class="boton" data-accion="ver-yaml" data-regla="${esc(r.id)}" aria-haspopup="dialog">Ver archivo</button></td></tr>`;
  }).join('');
  const posibles = REGLAS_POSIBLES.map((p, i) => `
    <div class="tarjeta posible">
      <div class="cabeza"><h3 class="regla-nombre">${esc(p.titulo)}</h3></div>
      <span class="etiqueta ${p.facil ? 'tono-ok' : 'tono-sinrep'}">${esc(p.como)}</span>
      <p class="regla-frase">${esc(p.frase)}</p>
      <div class="posible-pie"><button class="boton" data-accion="ver-yaml" data-posible="${i}" aria-haspopup="dialog">Ver cómo se escribiría</button></div>
    </div>`).join('');
  const tipos = Object.values(TIPOS_REGLA).map(([t, a]) => `<strong>${esc(t)}:</strong> ${esc(a)}`).join(' · ');
  return `${cabezaPagina('Reglas', 'Las reglas deciden cuándo hay una alarma. Viven en <code>config/reglas.yaml</code>: cambiar o sumar una regla no exige tocar el programa.')}
    <div class="bloque-titulado"><h2 class="titulo-seccion" id="t-reglas">Reglas activas</h2>
      <section class="tarjeta" aria-labelledby="t-reglas">
        <div class="tabla-caja"><table class="tabla tabla-reglas">
          <thead><tr><th scope="col">Regla</th><th scope="col">Condición</th><th scope="col">Tipo</th><th scope="col">Severidad</th><th scope="col" class="der">Alarmas hoy</th><th scope="col"><span class="oculto">Archivo</span></th></tr></thead>
          <tbody>${filas}</tbody></table></div>
        <p class="nota">${tipos}</p>
      </section></div>
    <div class="bloque-titulado"><h2 class="titulo-seccion" id="t-posibles">Reglas que se pueden agregar</h2>
      <p class="ayuda-seccion">Las tres primeras se agregan solo escribiéndolas en el archivo y pulsando «Volver a procesar». La última necesita programar un tipo nuevo.</p>
      <div class="posibles">${posibles}</div></div>`;
}

// Ventana flotante con texto (el archivo de una regla): «Cerrar», Escape o clic fuera; el foco vuelve al botón.
function abrirTexto(titulo, subtitulo, texto, origen) {
  let d = document.getElementById('dialogo-texto');
  if (!d) {
    d = document.createElement('dialog');
    d.id = 'dialogo-texto'; d.className = 'dialogo dialogo-texto';
    d.setAttribute('aria-labelledby', 'dialogo-texto-titulo');
    d.addEventListener('click', (ev) => { if (ev.target === d) d.close(); });
    d.addEventListener('close', () => { d.volverA?.focus({ preventScroll: true }); });
    document.body.appendChild(d);
  }
  d.volverA = origen;
  d.innerHTML = `<div class="dialogo-texto-cabeza"><div><h2 id="dialogo-texto-titulo">${esc(titulo)}</h2><p class="chica">${esc(subtitulo)}</p></div>
    <button class="boton" data-accion="cerrar-texto">Cerrar</button></div><pre class="consola">${esc(texto)}</pre>`;
  d.showModal();
  d.querySelector('[data-accion="cerrar-texto"]').focus();
}

// --- Interacción: un solo estado de selección --------------------------------------

document.addEventListener('click', (ev) => {
  // Un enlace del menú cierra el menú deslizable del celular; la navegación sigue por el hash.
  if (ev.target.closest('#lateral a[href^="#/"]') && estado.menu && angosta()) { estado.menu = false; aplicarMenu(false); }
  const enlace = ev.target.closest('a[href]');
  if (enlace && !enlace.dataset.accion) return;
  const el = ev.target.closest('[data-accion]');
  if (!el) return;
  const accion = el.dataset.accion;
  if (accion === 'menu') { estado.menu = !estado.menu; aplicarMenu(); return; }
  if (accion === 'menu-cerrar') { estado.menu = false; aplicarMenu(); return; }
  if (accion === 'fijar') { fijarMenu(!estado.menuFijo); document.querySelector('[data-accion="fijar"]')?.focus(); return; }
  if (accion === 'sub-equipos') { estado.subEquipos = !estado.subEquipos; pintarMenu(); document.querySelector('[data-accion="sub-equipos"]')?.focus(); return; }
  if (accion === 'cerrar-grafico') { document.getElementById('dialogo-grafico')?.close(); return; }
  if (accion === 'ver-grafico') {
    estado.sel = el.dataset.equipo; estado.ventanaFlotante = null; estado.alarmaFlotante = null; estado.hover = null; estado.graficoFlotante = true;
    estado.origenFlotante = `[data-accion="ver-grafico"][data-equipo="${el.dataset.equipo}"]`;
    pintar(); document.getElementById('lienzo-ventana')?.focus({ preventScroll: true }); return;
  }
  if (accion === 'reintentar') { cargar(); return; }
  if (accion === 'procesar') { procesar(); return; }
  if (accion === 'cerrar-texto') { document.getElementById('dialogo-texto')?.close(); return; }
  if (accion === 'ver-yaml') {
    if (el.dataset.posible != null) {
      const p = REGLAS_POSIBLES[Number(el.dataset.posible)];
      abrirTexto(p.titulo, p.facil ? 'Propuesta para agregar en config/reglas.yaml' : 'Propuesta: necesita programar un tipo nuevo', p.yaml, el);
    } else {
      const r = reglaPorId(el.dataset.regla);
      if (r) abrirTexto(r.nombre, 'Así está escrita en config/reglas.yaml', r.yaml.trimEnd(), el);
    }
    return;
  }
  if (accion === 'quitar-carga') { delete estado.carga[el.dataset.tipo]; pintar(); return; }
  if (accion === 'elegir') {
    // En el detalle de un equipo, elegir otro abre su detalle.
    if (estado.pagina === 'equipo') { irA(`#/equipos/${encodeURIComponent(el.dataset.equipo)}`); return; }
    estado.sel = el.dataset.equipo; estado.ventanaFin = null; estado.ventanaFlotante = null; estado.alarmaVista = null; estado.alarmaFlotante = null; estado.hover = null;
  }
  if (accion === 'filtro') estado.filtro = el.dataset.tipo;
  if (accion === 'filtro-equipos') estado.filtroEquipos = el.dataset.filtro;
  if (accion === 'filtro-estado') estado.filtroEstado = el.dataset.estado;
  if (accion === 'limpiar-filtros') Object.assign(estado, { filtroEstado: 'todas', filtro: 'todas', filtroEquipoAlarma: 'todos' });
  if (accion === 'valores') estado.verValores = !estado.verValores;
  if (accion === 'volver') { estado.ventanaFin = null; estado.alarmaVista = null; }
  if (accion === 'ver-alarma') {
    const a = estado.alarmas.alarmas.find((x) => String(x.id) === el.dataset.id);
    if (!a) return;
    const ini = aMin(a.inicio), fin = aMin(a.fin), medio = (ini + fin) / 2;
    let e = Math.round((medio + VENTANA_MIN / 2) / 5) * 5;
    e = Math.min(finDatos(), Math.max(inicioDatos() + VENTANA_MIN, e));
    estado.hover = null;
    if (estado.pagina === 'alarmas' || (estado.pagina === 'equipo' && estado.sel === a.equipo_id)) {
      // En Alarmas y en el detalle del equipo: el periodo de la alarma se abre en la ventana flotante.
      estado.sel = a.equipo_id;
      estado.ventanaFlotante = e === finDatos() ? null : e; estado.alarmaFlotante = a.id; estado.graficoFlotante = true;
      estado.origenFlotante = `[data-accion="ver-alarma"][data-id="${a.id}"]`;
      pintar(); document.getElementById('lienzo-ventana')?.focus({ preventScroll: true }); return;
    }
    estado.ventanaFin = e === finDatos() ? null : e; estado.alarmaVista = a.id;
    {
      // Desde Alarmas: abre el detalle del equipo con el periodo de la alarma.
      estado.mantenerVentana = true; estado.irAlGrafico = true;
      irA(`#/equipos/${encodeURIComponent(a.equipo_id)}`);
      return;
    }
  }
  const foco = accion === 'elegir' ? `button[data-accion="elegir"][data-equipo="${el.dataset.equipo}"]`
    : accion === 'filtro-equipos' ? `[data-accion="filtro-equipos"][data-filtro="${el.dataset.filtro}"]`
    : accion === 'filtro-estado' ? `[data-accion="filtro-estado"][data-estado="${el.dataset.estado}"]`
    : accion === 'limpiar-filtros' ? '[data-accion="filtro-estado"][data-estado="todas"]' : null;
  const contenedor = el.closest('#grafico, #grafico-ventana')?.id;
  pintar();
  if (foco) (contenedor ? document.querySelector(`#${contenedor} ${foco}`) : document.querySelector(`section[aria-labelledby="t-estado"] ${foco}`))?.focus();
});

// Revisión de archivos: elegir o arrastrar.
document.addEventListener('change', (ev) => {
  const s = ev.target.closest('select[data-filtro-alarma]');
  if (s) { estado[s.dataset.filtroAlarma] = s.value; pintar(); document.querySelector(`select[data-filtro-alarma="${s.dataset.filtroAlarma}"]`)?.focus(); return; }
  const i = ev.target.closest('input[data-carga]');
  if (i) revisarArchivo(i.dataset.carga, i.files[0]);
});
document.addEventListener('dragover', (ev) => { const z = ev.target.closest('.zona-carga'); if (z) { ev.preventDefault(); z.classList.add('encima'); } });
document.addEventListener('dragleave', (ev) => { const z = ev.target.closest('.zona-carga'); if (z) z.classList.remove('encima'); });
document.addEventListener('drop', (ev) => {
  const z = ev.target.closest('.zona-carga');
  if (z) { ev.preventDefault(); revisarArchivo(z.dataset.zona, ev.dataTransfer.files[0]); }
});

document.addEventListener('keydown', (ev) => {
  if (ev.key === 'Escape' && estado.menu) { estado.menu = false; aplicarMenu(); }
});
window.matchMedia('(max-width: 1023px)').addEventListener('change', () => { estado.menu = false; aplicarMenu(false); });

window.addEventListener('hashchange', () => {
  leerRuta(); pintar();
  if (estado.irAlGrafico) { estado.irAlGrafico = false; document.getElementById('grafico')?.scrollIntoView({ block: 'start' }); return; }
  window.scrollTo(0, 0);
  document.querySelector('.titulo-pagina')?.focus({ preventScroll: true });
});

window.addEventListener('DOMContentLoaded', () => { leerRuta(); cargar(); });
