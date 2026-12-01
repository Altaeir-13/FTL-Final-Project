import { createMap } from './map.js';
import { renderSeries, renderPrecipitation, renderTemperature, renderExperimentSeries } from './charts.js';
import { currentCycle05 } from './cycle05-data.js';
import { digest256 } from './cycle04-data.js';
import { AQUACLIMA_VERSION, evidenceReopening, openPrintableEvidence } from './evidence-report.js';
import { orbitalClipping } from './cycle03-evidence.js';
import { renderSimpleDetail } from './workspace-detail.js';

const regions = {'sao-marcos':'São Marcos', guadalupe:'Guadalupe'};
const layers = {coverage:'Disponibilidade', spectral:'Índice espectral', quality:'Pixels válidos', residual:'Desvio experimental', agreement:'Concordância'};
const tabs = {series:'Séries e clima', residuals:'Resíduos', imagery:'Imagens e radar', sources:'Proveniência'};
const indices = {ndvi:'NDVI', ndmi:'NDMI'};
const states = {observed:'Observação aceita', gap:'Sem observação aceita', quality:'Atenção à qualidade',
  abstain:'Sem observação aceita, sem avaliação ou abstenção', within:'Dentro dos limites', flag:'Um modelo sinalizou', agree:'Mesmo sentido', opposite:'Sentidos opostos'};
const colors = {observed:'#208394', gap:'#b4c1c7', quality:'#d19241', abstain:'#b4c1c7', within:'#679fac', flag:'#b272c5', agree:'#594481', opposite:'#a25433'};
const agreementLabels = {both_same_direction:states.agree,both_opposite_directions:states.opposite,harmonic_only:'Apenas harmônica',
  rain_only:'Apenas chuva',within_limits:states.within,abstained:'Abstenção',not_in_model_evaluation:'Sem avaliação'};
const monthPattern = /^202[2-6]-(?:0[1-9]|1[0-2])$/;
const hashPattern = /^[a-f0-9]{64}$/;
const keys = ['region','pivot','month','index','edition','views','snapshot'];
const number = (value, precision = 2) => Number.isFinite(value) ? value.toLocaleString('pt-BR',{maximumFractionDigits:precision}) : '—';
const chirpsCell = row => row?.chirps_cell_id ?? (Number.isFinite(row?.chirps_cell_lon) && Number.isFinite(row?.chirps_cell_lat) ?
  `${row.chirps_cell_lon.toFixed(4)}, ${row.chirps_cell_lat.toFixed(4)}` : null);
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const options = entries => Object.entries(entries).map(([value,label]) => `<option value="${escape(value)}">${escape(label)}</option>`).join('');
const idOf = feature => feature.properties.pivot_id;
const targetOf = index => `${index}_median`;
const sceneIds = row => Array.isArray(row?.accepted_scene_ids) ? row.accepted_scene_ids : JSON.parse(row?.accepted_scene_ids || '[]');
const accepted = row => row?.monthly_status === 'ok';
const review = row => accepted(row) && (row.valid_pixel_pct_min == null || row.valid_pixel_pct_min < 80);
const observationState = row => !accepted(row) ? 'gap' : review(row) ? 'quality' : 'observed';
const methods = {harmonic:'Ridge harmônica', rain:'Ridge com chuva'};
const eligible = row => row?.agreement != null && !['abstained','not_in_model_evaluation'].includes(row.agreement);
const title = id => `ANA ${id.split(':').at(-1)}`;
const monthFormatter = new Intl.DateTimeFormat('pt-BR',{month:'long',year:'numeric',timeZone:'UTC'});
const monthLabel = month => monthFormatter.format(new Date(`${month}-01T00:00:00Z`));
const views = {coverage:'Áreas com dados disponíveis',ndvi:'Índice de vegetação (NDVI)',ndmi:'Índice sensível à água na vegetação (NDMI)',quality:'Qualidade das imagens'};
const agreementColors = {both_same_direction:colors.agree,both_opposite_directions:colors.opposite,
  harmonic_only:colors.flag,rain_only:colors.flag,within_limits:colors.within};
const scales = {
  ndvi:{low:-1,high:1,stops:['#ead9ae','#c8d996','#006851'],note:'Valores mais altos costumam indicar uma resposta mais forte da vegetação à luz.'},
  ndmi:{low:-1,high:1,stops:['#eecdab','#cabfe4','#403482'],note:'Valores mais altos indicam uma resposta maior do índice, que é sensível à água na vegetação.'},
  quality:{low:70,high:100,stops:['#f5e5a7','#e49b52','#843b14'],note:'Menor porcentagem de pixels utilizáveis entre as imagens aceitas no mês. O recorte aceito tem pelo menos 70%.'},
  residual:{low:-0.6,high:0.6,stops:['#2d5890','#f8f0e5','#a3442a'],note:'Diferença entre o índice observado e o estimado pelo modelo sazonal. A escala vai de −0,6 a 0,6 neste acervo.'},
};

function paletteColor(value, {low,high,stops}) {
  const position = Math.max(0,Math.min(1,(value-low)/(high-low))) * (stops.length-1);
  const i = Math.min(Math.floor(position),stops.length-2);
  const channels = [1,3,5].map(offset => {
    const start = Number.parseInt(stops[i].slice(offset,offset+2),16);
    const end = Number.parseInt(stops[i+1].slice(offset,offset+2),16);
    return Math.round(start + (end-start)*(position-i)).toString(16).padStart(2,'0');
  });
  return `#${channels.join('')}`;
}

export function parseWorkspaceLink(search) {
  const params = new URLSearchParams(search);
  if (!keys.some(key => params.has(`ac_${key}`))) return null;
  const state = Object.fromEntries(keys.map(key => [key, params.get(`ac_${key}`)]));
  if (keys.some(key => params.getAll(`ac_${key}`).length !== 1) || !Object.hasOwn(regions,state.region) ||
      !Object.hasOwn(indices,state.index) || !monthPattern.test(state.month) ||
      !(state.region === 'sao-marcos' ? /^\d{1,8}$/ : /^PI:\d{1,8}$/).test(state.pivot) ||
      ![state.edition,state.views,state.snapshot].every(value => hashPattern.test(value))) {
    throw new Error('O link de investigação tem parâmetros inválidos ou incompletos.');
  }
  return state;
}

export const workspaceIdentity = (state, edition, views) => digest256(new TextEncoder().encode(JSON.stringify([
  'aqua5-investigation-v1', edition, views, state.region, state.pivot, state.month, state.index,
])));

function linkFor(state, edition, views, snapshot, simple) {
  const url = new URL(location.pathname, location.origin);
  for (const key of keys) url.searchParams.set(`ac_${key}`, ({edition,views,snapshot})[key] ?? state[key]);
  url.hash = simple ? 'area-selecionada' : 'pivo';
  return url.href;
}

function download(name, contents, type) {
  const url = URL.createObjectURL(new Blob([contents],{type}));
  const link = document.createElement('a');
  link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function recordTable(label, rows) {
  return `<table><caption>${escape(label)}</caption><tbody>${rows.map(([key,value]) => `<tr><th scope="row">${escape(key)}</th><td>${escape(value)}</td></tr>`).join('')}</tbody></table>`;
}

function chartMarkup(rows, index) {
  const chart = document.createElement('div');
  renderExperimentSeries(chart, rows, index);
  return chart.querySelector('svg')?.outerHTML ?? '<p>Série sem observações para este recorte.</p>';
}

function outline(feature) {
  const coordinates = feature.geometry.type === 'MultiPolygon' ? feature.geometry.coordinates.flat() : feature.geometry.coordinates;
  const points = coordinates.flat();
  const minX = Math.min(...points.map(p => p[0])), maxX = Math.max(...points.map(p => p[0]));
  const minY = Math.min(...points.map(p => p[1])), maxY = Math.max(...points.map(p => p[1]));
  const lonScale = Math.cos((minY+maxY)*Math.PI/360);
  const span = Math.max((maxX-minX)*lonScale,maxY-minY);
  const project = ([x,y]) => `${(14+(x-minX)*lonScale/span*104).toFixed(1)},${(14+(maxY-y)/span*104).toFixed(1)}`;
  const path = coordinates.map(ring => `M${ring.map(project).join('L')}Z`).join('');
  return `<svg viewBox="0 0 132 132" role="img" aria-label="Contorno geográfico ANA, norte para cima"><path d="${path}" fill="#c6e9eb" stroke="#176075" stroke-width="1.5" fill-rule="evenodd"/><text x="112" y="16" fill="#176075" font-size="10">N ↑</text></svg>`;
}

export function mountWorkspace({openLab, search = location.search, initial = {}, simple = false, app = document}) {
  const root = app.querySelector('#observatorio');
  const detail = app.querySelector('#pivo');
  const eligibility = `<label>${simple ? 'Mostrar somente' : 'Elegibilidade'}<select data-work-key="eligibility">${options({all:'Todos os pivôs',observed:'Com dados disponíveis',quality:'Qualidade de 80% ou mais',model:'Com comparação de modelos'})}</select></label>`;
  const searchBox = `<label for="work-search">Buscar identificador ANA${simple ? '<input id="work-search" type="search" autocomplete="off" inputmode="numeric" placeholder="Ex.: 8087">' : ''}</label>${simple ? '' : '<input id="work-search" type="search" autocomplete="off" inputmode="numeric" placeholder="Ex.: 8087">'}`;
  const exportButtons = `<div class="work-export"><button type="button" data-work-export="csv">${simple ? 'Baixar CSV' : 'CSV'}</button><button type="button" data-work-export="geojson">${simple ? 'Baixar GeoJSON' : 'GeoJSON'}</button></div>`;
  root.innerHTML = `${simple ? '<h3 id="workspace-title" class="sr-only">Visualizações do mapa</h3>' : '<header class="workspace-heading"><div><p class="product-kicker">Geometrias oficiais e séries mensais</p><h2 id="workspace-title">Observatório territorial</h2></div><span data-work-edition></span></header>'}
    <div class="work-controls" hidden>
      <label>Região<select data-work-key="region">${options(regions)}</select></label>
      <label>Mês <select data-work-key="month"></select></label>
      ${simple ? '<label>O que você deseja visualizar?<select data-work-key="view"></select></label>' : `
      <label>Índice<select data-work-key="index">${options(indices)}</select></label><label>Camada<select data-work-key="layer">${options(layers)}</select></label>${eligibility}`}
    </div>
    <p class="work-status" role="status" data-work-status></p>
    ${simple ? `<details class="work-advanced" hidden><summary>Filtros avançados e exportações</summary><div>${searchBox}${eligibility}
      <label data-work-agreement hidden><input type="checkbox" data-work-match> Ver concordância dos modelos</label>${exportButtons}</div></details>` : ''}
    <div class="work-grid" hidden><div class="work-map-frame"><div id="territory-map" aria-label="Mapa de pivôs por região"></div><div class="work-legend" data-work-legend></div></div>
      <div class="work-list-pane">${simple ? '<h3>Escolha um pivô</h3><p class="work-map-selection" data-work-selection></p><a class="work-open-pivot" href="#area-selecionada" data-work-open>Investigar pivô</a>' : searchBox}
        <p data-work-count></p><div data-work-list class="work-list" aria-label="Pivôs no recorte"></div>${simple ? '' : `${exportButtons}<a class="work-open-pivot" href="#pivo" data-work-open>Investigar pivô</a>`}</div></div>`;
  const actions = `<div class="work-detail-actions"><a data-work-share>Link desta investigação</a><button type="button" data-work-copy>Copiar link</button><button type="button" data-work-sheet>${simple ? 'Abrir ficha de investigação (A4)' : 'Imprimir ficha A4'}</button></div>`;
  detail.innerHTML = `<header class="workspace-heading"><div><p class="product-kicker" data-work-context>Observação mensal verificada</p>${simple ? '<h1 id="workspace-pivot-title">Investigação de uma área</h1>' : '<h2 id="workspace-pivot-title">Investigação de pivô</h2>'}</div><a href="${simple ? '#mapa-das-areas' : '#observatorio'}">Voltar ao mapa</a></header>
    <p class="work-status" data-detail-status role="status"></p><div data-work-detail hidden>
    ${simple ? '<div class="work-simple-detail" data-work-tab-body></div>' : `<div class="work-facts" data-work-facts></div><div class="work-tabbar" role="group" aria-label="Evidências do pivô">${Object.entries(tabs).map(([key,label]) => `<button type="button" data-work-tab="${key}">${label}</button>`).join('')}</div><section class="work-tab" data-work-tab-body></section>`}
    ${actions}</div>`;
  const q = selector => root.querySelector(selector);
  const d = selector => detail.querySelector(selector);
  const controls = q('.work-controls');
  const list = q('[data-work-list]');
  const grid = q('.work-grid');
  const advanced = q('.work-advanced');
  const status = q('[data-work-status]');
  const pane = d('[data-work-tab-body]');
  const detailStatus = d('[data-detail-status]');
  const state = {region:'sao-marcos',pivot:'8087',month:'2025-07',index:'ndvi',layer:'coverage',eligibility:'all',tab:'series',...initial};
  const remembered = {};
  let pkg, cache, map, mapRegion, readyTask, shown, anomalies, match, snapshot, renderedDetail, requested, current = 0;

  function blocked(message, onRetry, label = 'Tentar novamente') {
    for (const node of [controls,grid,advanced,d('[data-work-detail]')].filter(Boolean)) node.hidden = true;
    for (const node of [root,detail]) node.removeAttribute('aria-busy');
    for (const node of [status,detailStatus]) {
      node.setAttribute('role','alert'); node.textContent = message;
      const button = document.createElement('button');
      button.type = 'button'; button.textContent = label;
      button.addEventListener('click',onRetry);
      node.append(' ',button);
    }
  }

  async function datasets(selection) {
    const isMain = selection.region === 'sao-marcos';
    const [geometry, history, recent, climate] = await Promise.all([pkg.json(`${selection.region}.geojson`),
      isMain ? pkg.science.json('history.json') : pkg.json('guadalupe-2025.json').then(data => data.rows),
      isMain && selection.month.startsWith('2026') ? pkg.science.json('observatory.json') : [],
      pkg.json('climate.json')]);
    const rows = [...history,...recent];
    const months = [...new Set(rows.map(row => row.month))].sort();
    if (isMain && !recent.length) for (const row of pkg.science.data.observatory.coverage) months.push(row.month);
    const anomalies = isMain && selection.month.startsWith('2025') &&
      (simple || ['residual','agreement'].includes(selection.layer) || selection.tab === 'residuals' || selection.eligibility === 'model') ? await pkg.science.json('anomalies.json') : [];
    return {geometry, rows, months, climate, anomalies};
  }

  function ready() {
    readyTask ??= (async () => {
      status.setAttribute('role','status'); status.textContent = 'Verificando geometria e séries mensais…';
      pkg = await currentCycle05();
      try { match = parseWorkspaceLink(search); }
      catch (error) {
        blocked(error.message, openAvailable,'Abrir investigação atual');
        return;
      }
      if (match) {
        if (match.edition !== pkg.science.inventory || match.views !== pkg.inventory) {
          blocked('O endereço foi compartilhado com outra edição científica ou cartográfica.',openAvailable,'Abrir na edição disponível'); return;
        }
        const expected = await workspaceIdentity(match,pkg.science.inventory,pkg.inventory);
        if (expected !== match.snapshot) { blocked('Identidade do recorte divergente.',openAvailable,'Abrir investigação atual'); return; }
        Object.assign(state,{region:match.region,pivot:match.pivot,month:match.month,index:match.index});
      }
      try { await refresh({strict:Boolean(match)}); }
      catch (error) {
        if (!match) throw error;
        blocked(error.message,openAvailable,'Abrir na edição disponível');
      }
    })().catch(error => {
      readyTask = undefined;
      blocked(error.message,() => void ready());
    });
    return readyTask;
  }

  function openAvailable() {
    const url = new URL(location.href);
    for (const key of keys) url.searchParams.delete(`ac_${key}`);
    history.replaceState(null,'',url.href);
    match = null; search = ''; readyTask = undefined;
    void ready();
  }

  async function select(patch, retry = false) {
    await ready();
    if (controls.hidden && !retry) return;
    const previous = requested ?? state;
    const next = {...previous};
    const oldRegion = previous.region;
    if (patch.region && patch.region !== oldRegion) {
      remembered[oldRegion] = {pivot:previous.pivot,month:previous.month};
      Object.assign(next,remembered[patch.region] ?? {pivot:patch.region === 'sao-marcos' ? '8087' : 'PI:5795',month:'2025-07'});
      q('#work-search').value = '';
    }
    Object.assign(next,patch);
    requested = next;
    status.textContent = simple ? 'Atualizando o mapa…' : 'Verificando o recorte selecionado…';
    q('[data-work-open]').setAttribute('aria-disabled','true');
    d('[data-work-sheet]').disabled = true;
    d('[data-work-share]').setAttribute('aria-disabled','true');
    for (const button of root.querySelectorAll('[data-work-export]')) button.disabled = true;
    try { await refresh({selection:next}); }
    catch (error) {
      if (requested === next) blocked(error.message,() => void select(next,true));
    } finally {
      if (requested === next) {
        requested = null;
        q('[data-work-open]').removeAttribute('aria-disabled');
        d('[data-work-sheet]').disabled = false;
        d('[data-work-share]').removeAttribute('aria-disabled');
      }
    }
  }

  async function refresh({strict = false, selection = state} = {}) {
    const version = ++current;
    const next = {...selection};
    const data = await datasets(next);
    if (version !== current) return;
    if (strict && (!data.months.includes(next.month) || !data.geometry.features.some(feature => idOf(feature) === next.pivot))) {
      throw new Error('O pivô ou mês do link está ausente dos recursos desta edição.');
    }
    if (!data.months.includes(next.month)) next.month = data.months.at(-1);
    if (!data.geometry.features.some(feature => idOf(feature) === next.pivot)) next.pivot = idOf(data.geometry.features[0]);
    const nextSnapshot = await workspaceIdentity(next,pkg.science.inventory,pkg.inventory);
    if (version !== current) return;
    Object.assign(state,next);
    cache = data; snapshot = nextSnapshot;
    shown = new Map(cache.rows.filter(row => row.month === state.month).map(row => [row.pivot_id,row]));
    anomalies = new Map(cache.anomalies.filter(row => row.month === state.month && row.target === targetOf(state.index)).map(row => [row.pivot_id,row]));
    const hasExperimental = [...anomalies.values()].some(row => eligible(row) && Number.isFinite(row.residual_harmonic));
    const fellBack = simple && !hasExperimental && ['residual','agreement'].includes(state.layer);
    if (simple && !hasExperimental) {
      if (fellBack) state.layer = 'coverage';
      if (state.eligibility === 'model') state.eligibility = 'all';
    }
    status.setAttribute('role','status'); status.textContent = '';
    detailStatus.setAttribute('role','status'); detailStatus.textContent = '';
    for (const node of [controls,grid,advanced,d('[data-work-detail]')].filter(Boolean)) node.hidden = false;
    for (const node of [root,detail]) node.removeAttribute('aria-busy');
    if (!simple) q('[data-work-edition]').textContent = 'Ciclo 04 · edição científica';
    q('[data-work-key=month]').innerHTML = options(Object.fromEntries(cache.months.slice().reverse().map(month => [month,simple ? monthLabel(month) : month])));
    if (simple) {
      const view = q('[data-work-key=view]');
      const selected = state.layer === 'spectral' ? state.index : state.layer === 'agreement' ? 'residual' : state.layer;
      view.innerHTML = options(hasExperimental ? {...views,residual:`Desvios experimentais (${indices[state.index]})`} : views);
      view.value = selected;
      q('[data-work-agreement]').hidden = !hasExperimental;
      q('[data-work-match]').checked = state.layer === 'agreement';
      q('[data-work-key=eligibility] option[value=model]').hidden = !hasExperimental;
      const count = cache.geometry.features.filter(feature => evidence(idOf(feature)).kind !== 'gap').length;
      const mode = state.layer === 'agreement' ? 'Concordância dos modelos' : view.selectedOptions[0].textContent;
      status.textContent = `${regions[state.region]} · ${monthLabel(state.month)} · ${mode}. ${count} de ${cache.geometry.features.length} pivôs com dados para esta visualização.${fellBack ? ' Desvios experimentais indisponíveis neste recorte.' : ''}${state.month === '2026-11' ? ' Novembro de 2026 tem dados parciais.' : ''}`;
    }
    for (const input of root.querySelectorAll('select[data-work-key]:not([data-work-key=view])')) input.value = state[input.dataset.workKey];
    showMap();
    drawList();
    q('[data-work-open]').textContent = `Investigar ${title(state.pivot)}`;
    showDetail();
    if (root.isConnected && match && nextSnapshot !== match.snapshot) {
      const url = new URL(location.href);
      for (const key of keys) url.searchParams.delete(`ac_${key}`);
      history.replaceState(history.state,'',url.href);
      match = null; search = '';
    }
  }

  function showMap() {
    if (!cache || grid.hidden || !root.isConnected || (simple && !root.getClientRects().length)) return;
    if (mapRegion !== state.region) {
      map?.destroy();
      const symbolGeometry = {...cache.geometry,features:cache.geometry.features.map(feature => {
        const ring = feature.geometry.type === 'MultiPolygon' ? feature.geometry.coordinates[0][0] : feature.geometry.coordinates[0];
        const point = [0,1].map(axis => (Math.min(...ring.map(p => p[axis])) + Math.max(...ring.map(p => p[axis]))) / 2);
        return {...feature,properties:{...feature.properties,map_point:point}};
      })};
      map = createMap(q('#territory-map'),symbolGeometry,id => void select({pivot:id}),{
        minZoom:6,label:regions[state.region],title:regions[state.region],
        subtitle:simple ? (state.region === 'sao-marcos' ? 'Bacia do rio São Marcos · Goiás e Minas Gerais' : 'Piauí · amostra de 2025') : 'Edição de investigação',
        contextGeometry:state.region === 'sao-marcos' ? cache.climate.basin : null, symbolBelowZoom:13,labelMinZoom:13,
        ariaLabel:'Mapa territorial. Use Tab e Enter para selecionar polígonos ou escolha um pivô na lista.',polygonStyle, legendLabel:'Pivôs ANA',
        valueLabel:id => evidence(id).label, compactLegend:simple,
      });
      mapRegion = state.region;
    }
    map.invalidateSize();
    map.refreshStyles(); map.select(state.pivot);
  }

  function showDetail() {
    if (!cache || d('[data-work-detail]').hidden || !detail.isConnected || (simple && !detail.getClientRects().length)) return;
    if (renderedDetail !== `${snapshot}/${state.tab}`) {
      renderDetail();
      renderedDetail = `${snapshot}/${state.tab}`;
    }
  }

  function included(id) {
    const row = shown.get(id);
    return ({all:true,observed:accepted(row),quality:accepted(row) && !review(row),model:eligible(anomalies.get(id))})[state.eligibility];
  }

  function evidence(id) {
    const row = shown.get(id);
    const anomaly = anomalies.get(id);
    const layer = state.layer;
    if (layer === 'coverage') {
      const kind = simple && accepted(row) ? 'observed' : observationState(row);
      return {kind,fill:colors[kind],label:kind === 'gap' && simple ? 'Sem dados de satélite aceitos' : states[kind]};
    }
    if (layer === 'agreement' && eligible(anomaly)) {
      return {kind:'observed',fill:agreementColors[anomaly.agreement],label:agreementLabels[anomaly.agreement]};
    }
    const key = layer === 'spectral' ? state.index : layer;
    const values = {ndvi:row?.ndvi_median,ndmi:row?.ndmi_median,quality:row?.valid_pixel_pct_min,residual:eligible(anomaly) ? anomaly.residual_harmonic : null};
    const value = values[key];
    if (accepted(row) && Number.isFinite(value)) {
      return {kind:'observed',fill:paletteColor(value,scales[key]),label:`${number(value,key === 'quality' ? 1 : 3)}${key === 'quality' ? '%' : ''}`};
    }
    return {kind:'gap',fill:colors.gap,label:accepted(row) ? 'Sem valor para esta visualização' : 'Sem dados de satélite aceitos'};
  }

  const matchesSearch = id => id.includes(q('#work-search').value.trim().replace(/^ANA\s*/i,'').toUpperCase());
  function polygonStyle(id) {
    const {kind,fill} = evidence(id);
    const available = included(id) && (!simple || matchesSearch(id));
    return {color:kind === 'gap' ? '#61727c' : '#234f60',fillColor:fill,fillOpacity:available ? .78 : .08,
      opacity:available ? 1 : .28,dashArray:kind === 'gap' ? '3 3' : null};
  }

  function matching() {
    return cache.geometry.features.filter(feature => matchesSearch(idOf(feature)) && included(idOf(feature)));
  }

  function drawList() {
    const features = matching();
    q('[data-work-count]').textContent = `${features.length} de ${cache.geometry.features.length} pivôs na lista`;
    list.innerHTML = features.map(feature => {
      const id = idOf(feature);
      return `<button type="button" data-work-pivot="${escape(id)}" aria-pressed="${id === state.pivot}"><strong>${title(id)}</strong><span>${escape(evidence(id).label)}</span></button>`;
    }).join('') || '<p>Nenhum pivô corresponde à busca e aos filtros.</p>';
    if (simple) {
      const feature = cache.geometry.features.find(item => idOf(item) === state.pivot);
      const location = feature.properties;
      q('[data-work-selection]').innerHTML = `<strong>${title(state.pivot)} · ${escape(evidence(state.pivot).label)}</strong>${escape(location.MUNIC_NOME)}${location.UF ? `, ${escape(location.UF)}` : ''}${features.includes(feature) ? '' : ' · fora do filtro'}`;
    }
    for (const button of root.querySelectorAll('[data-work-export]')) button.disabled = !features.length;
    const scale = scales[state.layer === 'spectral' ? state.index : state.layer];
    const gap = [colors.gap, state.layer === 'coverage' ? 'Sem observação aceita' : 'Sem dado para esta visualização', true];
    const legend = [gap];
    if (state.layer === 'coverage') {
      legend.unshift([colors.observed,states.observed]);
      if (!simple) legend.unshift([colors.quality,'Atenção à qualidade · abaixo de 80% ou valor ausente']);
    }
    if (state.layer === 'agreement') legend.unshift(...['agree','opposite','flag','within'].map(key => [colors[key],states[key]]));
    const unit = state.layer === 'quality' ? '%' : '';
    const labels = scale && [scale.low,(scale.low + scale.high)/2,scale.high].map(value => `<span>${number(value,1).replace('-','−')}${unit}</span>`).join('');
    q('[data-work-legend]').innerHTML = `${scale ? `<div class="work-scale"><div class="work-scale-key" style="background:linear-gradient(90deg,${scale.stops.join(',')})" aria-hidden="true"></div><div class="work-scale-labels">${labels}</div></div>` : ''}
      ${legend.map(([fill,label,dashed]) => `<span><i ${dashed ? 'class="work-dashed"' : ''} style="background:${fill}" aria-hidden="true"></i>${label}</span>`).join('')}
      ${simple ? `<p>${scale?.note ?? (state.layer === 'agreement' ? 'Os modelos podem sinalizar sozinhos ou juntos. Os sinais têm caráter experimental.' : 'A cor indica se houve imagem aceita no mês.')} A borda de destaque indica a área selecionada.</p>` : ''}`;
  }

  function pivotRows() {
    return cache.rows.filter(row => row.pivot_id === state.pivot && row.month.startsWith(state.month.slice(0,4)));
  }

  function residualTable(row) {
    if (!row) return '<p>Esta posição está fora do acervo de resíduos de São Marcos 2025.</p>';
    return recordTable('Evidência por modelo', [['Concordância',agreementLabels[row.agreement]], ...Object.entries(methods).flatMap(([key,label]) => [
      [label, `${number(row[`predicted_${key}`],4)} estimado · ${number(row[`residual_${key}`],4)} resíduo`],
      [`${label} · limiares`,`${number(row[`lower_${key}`],4)} a ${number(row[`upper_${key}`],4)} · ${row[`months_${key}`] ?? 0} meses`],
    ])]);
  }

  function renderDetail() {
    const row = shown.get(state.pivot);
    const feature = cache.geometry.features.find(item => idOf(item) === state.pivot);
    const rows = pivotRows();
    const power = cache.climate.temperature;
    const cell = state.region === 'sao-marcos' ? power.membership[state.pivot] : null;
    const isMain = state.region === 'sao-marcos';
    const share = d('[data-work-share]');
    share.href = linkFor(state,pkg.science.inventory,pkg.inventory,snapshot,simple);
    share.setAttribute('aria-label','Reabrir esta investigação compartilhada');
    d('#workspace-pivot-title').textContent = title(state.pivot);
    if (simple) {
      d('[data-work-context]').textContent = `${regions[state.region]} · ${monthLabel(state.month)}`;
      const anomaly = anomalies.get(state.pivot);
      renderSimpleDetail(pane,{state,row,feature,rows,history:cache.rows,science:pkg.science,cell:chirpsCell(row),
        temperature:power.rows.find(item => item.power_cell_id === cell && item.month === state.month)?.temperature_c,
        experimental:eligible(anomaly) ? residualTable(anomaly) : ''});
      return;
    }
    const past = offset => {
      const day = new Date(`${state.month}-01T00:00:00Z`);
      day.setUTCMonth(day.getUTCMonth() - offset);
      return day.toISOString().slice(0,7);
    };
    d('[data-work-context]').textContent = `${regions[state.region]} · ${state.month} · ${indices[state.index]}`;
    d('[data-work-facts]').innerHTML = `<div><span>Polígono ANA</span><strong>${number(feature.properties.area_ha)} ha</strong></div>
      <div><span>Observação no mês</span><strong>${states[observationState(row)]}</strong></div>
      <div><span>NDVI / NDMI</span><strong>${number(row?.ndvi_median,3)} / ${number(row?.ndmi_median,3)}</strong></div>
      <div><span>Pixels válidos mínimos</span><strong>${number(row?.valid_pixel_pct_min,1)}${accepted(row) ? '%' : ''}</strong></div>`;
    for (const button of detail.querySelectorAll('[data-work-tab]')) button.setAttribute('aria-pressed',String(button.dataset.workTab === state.tab));
    if (state.tab === 'series') {
      pane.innerHTML = `<h3>Séries de ${state.month.slice(0,4)}</h3><p>${rows.filter(accepted).length} de ${rows.length} posições observadas no pivô neste calendário. Os espaços sem observação permanecem nas séries.</p>
        <div class="work-charts"><section><h4>NDVI</h4><div class="chart" data-wchart="ndvi"></div></section><section><h4>NDMI</h4><div class="chart" data-wchart="ndmi"></div></section>
        <section><h4>Precipitação mensal · mm</h4><div class="chart" data-wchart="rain"></div></section><section><h4>Temperatura média a 2 m · °C</h4><div class="chart" data-wchart="temperature"></div></section></div>
        <p>CHIRPS v3 Final · ${chirpsCell(row) ? `célula ${escape(chirpsCell(row))}` : 'célula indisponível'} · grade de 0,05°. São Marcos tem ${Object.keys(pkg.science.data.coverage.cycle04.cells).length} células CHIRPS e ${new Set(Object.values(power.membership)).size} células NASA POWER (MERRA-2 ${power.native_grid.lat_deg}° × ${power.native_grid.lon_deg}°). Os pivôs compartilham valores por célula. M−2 a M−4 e M−6 são defasagens nominais dos experimentos.</p>`;
      for (const index of Object.keys(indices)) renderSeries(pane.querySelector(`[data-wchart=${index}]`),rows,targetOf(index));
      renderPrecipitation(pane.querySelector('[data-wchart=rain]'),rows);
      const temperatures = power.rows.filter(item => item.power_cell_id === cell && item.month.startsWith(state.month.slice(0,4)));
      if (temperatures.length) renderTemperature(pane.querySelector('[data-wchart=temperature]'),temperatures);
      else pane.querySelector('[data-wchart=temperature]').textContent = 'Cobertura de temperatura indisponível neste recorte.';
      const rainByMonth = new Map(cache.rows.filter(item => item.pivot_id === state.pivot).map(item => [item.month,item.precip_mm]));
      const sums = [2,3,4].map(offset => rainByMonth.get(past(offset)));
      const antecedentTemperature = power.rows.find(item => item.power_cell_id === cell && item.month === past(6))?.temperature_c;
      pane.insertAdjacentHTML('beforeend',`<details><summary>Variáveis antecedentes para ${state.month}</summary>${recordTable('Valores no calendário disponível',[
        ['Chuva M−2 · mm',number(sums[0],2)],['Chuva acumulada M−2 a M−4 · mm',number(sums.every(Number.isFinite) ? sums.reduce((total,value) => total+value,0) : null,2)],
        ['Temperatura M−6 · °C',number(antecedentTemperature,1)],['Fonte e escala','CHIRPS Final e NASA POWER · defasagens nominais'],
      ])}</details>`);
    } else if (state.tab === 'residuals') {
      const anomaly = anomalies.get(state.pivot);
      pane.innerHTML = `<h3>Resíduos e referência</h3>${residualTable(anomaly)}${row?.[`historical_${targetOf(state.index)}`] != null ?
        `<p>Mediana histórica do mês: ${number(row[`historical_${targetOf(state.index)}`],4)} · ${row.historical_sample_months} posições históricas.</p>` : ''}
        <p>O residual é observado menos estimado. A sinalização segue o limiar local e a elegibilidade da edição. A causa de um desvio exige evidência agronômica independente.</p>
        ${isMain ? '<button type="button" data-work-lab="anomalies">Abrir concordância no laboratório</button>' : '<button type="button" data-work-lab="regional">Abrir transferência de Guadalupe</button>'}`;
    } else if (state.tab === 'imagery') {
      pane.innerHTML = `<h3>Evidência orbital e radar</h3><p>${isMain ? 'O comparador de 2026 integra o par Sentinel-2 de ANA 8087. O piloto Sentinel-1C apresenta retroespalhamento VV e VH por polígono.' : 'A coorte 2025 possui séries e transferência regional. Os recortes publicados do piloto de cinco pivôs correspondem a datas de 2023–2024.'}</p>
        ${isMain ? '<button type="button" data-work-lab="orbital">Centro orbital deste pivô</button> <button type="button" data-work-lab="radar">Evidências Sentinel-1</button>' : '<a href="#investigacao">Abrir imagens do piloto regional de 2023–2024</a>'}`;
    } else {
      pane.innerHTML = `<h3>Recursos que sustentam a investigação</h3>${recordTable('Proveniência do recorte',[
        ['Calendário',state.month],['IDs Sentinel-2',sceneIds(row).join(' · ') || 'Sem cena aceita'],['Célula CHIRPS',chirpsCell(row) ?? '—'],
        ['Célula NASA POWER',cell ?? 'Indisponível'],['Inventário Ciclo 04',pkg.science.inventory],['Inventário de apresentação',pkg.inventory],['Identidade da investigação',snapshot],
      ])}`;
    }
  }

  async function sheet(trigger) {
    const selection = {...state}; const identity = snapshot;
    const href = d('[data-work-share]').href;
    const feature = cache.geometry.features.find(item => idOf(item) === selection.pivot);
    const row = shown.get(selection.pivot);
    const rows = pivotRows();
    const isMain = selection.region === 'sao-marcos';
    const power = cache.climate.temperature;
    const cell = isMain ? power.membership[selection.pivot] : null;
    const temperature = power.rows.find(item => item.power_cell_id === cell && item.month === selection.month)?.temperature_c;
    const pair = pkg.science.data.orbital;
    const scenes = sceneIds(row);
    const imageIndex = isMain && selection.pivot === pair.pivot_id ? pair.scenes.findIndex(scene =>
      scene.date.startsWith(selection.month) && scenes.includes(scene.scene_id)) : -1;
    const [anomalies,radar,image,scale] = await Promise.all([
      isMain && selection.month.startsWith('2025') ? pkg.science.json('anomalies.json') : [],
      isMain && selection.month.startsWith('2025') ? pkg.science.json('radar.json') : [],
      imageIndex >= 0 ? pkg.science.verified(`orbital/${pair.rgb[imageIndex].asset}`) : null,
      imageIndex >= 0 ? pkg.json('orbital-display.json').then(scales => scales[selection.index]) : null,
    ]);
    const anomaly = anomalies.find(item => item.pivot_id === selection.pivot && item.month === selection.month && item.target === targetOf(selection.index));
    const radarRows = radar.filter(item => item.pivot_id === selection.pivot && item.s1_date.startsWith(selection.month));
    const graph = chartMarkup(rows.map(item => ({month:item.month,observed:item[targetOf(selection.index)],predicted:item[`historical_${targetOf(selection.index)}`]})),indices[selection.index]);
    const observation = accepted(row) ? `A posição tem ${row.n_accepted_scenes} pares pivô–cena aceitos.` : 'A posição não tem observação aceita.';
    const comparison = image ? `${pair.scenes[imageIndex].date} · RGB Sentinel-2 L2A · ${pair.scenes[imageIndex].resolution_m} m · ${pair.scenes[imageIndex].scene_id}. Área comum do par de julho e outubro: ${number(pair.comparable_area_ha)} ha.` : 'Sem recorte publicado que corresponda à posição selecionada.';
    openPrintableEvidence(`<article id="evidence-document" class="evidence-document workspace-sheet" aria-labelledby="evidence-title">
      <header class="evidence-heading"><p class="evidence-kicker">AquaClima · ${AQUACLIMA_VERSION}</p><h1 id="evidence-title">Ficha de investigação</h1>
        <p>${title(selection.pivot)} · ${regions[selection.region]} · ${selection.month} · ${indices[selection.index]}</p></header>
      <div class="work-sheet-summary"><figure>${outline(feature)}<figcaption>Geometria ANA 2022 · ${number(feature.properties.area_ha)} ha</figcaption></figure>
        ${recordTable('Observação selecionada', [['NDVI',number(row?.ndvi_median,5)],['NDMI',number(row?.ndmi_median,5)],
          ['Precipitação CHIRPS',`${number(row?.precip_mm,2)} mm`],['Temperatura NASA POWER',`${number(temperature,1)} °C`],
          ['Qualidade mínima',`${number(row?.valid_pixel_pct_min,1)}%`],['Estado',states[observationState(row)]],
          ['Data aceita mais recente',row?.last_observation_date ?? 'Consulte os IDs de cena']])}</div>
      <section><h2>Série anual · ${indices[selection.index]}</h2>${graph}<p>${rows.filter(accepted).length} de ${rows.length} posições aceitas. A curva de referência, quando presente, usa a mediana histórica do mês em São Marcos.</p></section>
      <section><h2>Resíduos e limites</h2>${residualTable(anomaly)}</section>
      <section><h2>Evidência orbital e multissensor</h2>${image ? `<img class="work-sheet-orbit" alt="Recorte Sentinel-2 RGB do pivô" src="data:image/png;base64,${btoa(String.fromCharCode(...image))}">` : ''}
        <p>${escape(comparison)}</p>${scale ? `<p>${escape(orbitalClipping(scale))}</p>` : ''}${radarRows.length ? recordTable('Sentinel-1C RTC · retroespalhamento mediano',radarRows.map(item => [item.s1_date,
          `VV ${number(item.vv_median_db)} dB · VH ${number(item.vh_median_db)} dB · diferença temporal ${number(item.days_between,0)} dias`])) : '<p>Sem estatística radar do piloto para este pivô no mês.</p>'}</section>
      <section><h2>Síntese e limitações</h2><p>${observation} ${anomaly ? `Concordância experimental: ${escape(agreementLabels[anomaly.agreement])}.` : ''} Os valores descrevem o comportamento espectral observado. A confirmação de causa agronômica requer verificação em campo.</p>
        <p>Chuva e temperatura caracterizam a célula meteorológica. As evidências têm escopo experimental e o acervo RTC não inclui o ângulo de incidência local.</p></section>
      <footer class="evidence-footer"><h2>Identidade e proveniência</h2><dl><dt>Identificador da investigação</dt><dd class="evidence-hash" data-report-id>AQ-${identity}</dd>
        <dt>Edição científica · Ciclo 04</dt><dd class="evidence-hash">${pkg.science.inventory}</dd><dt>Inventário de apresentação</dt><dd class="evidence-hash">${pkg.inventory}</dd>
        <dt>IDs Sentinel-2 no mês</dt><dd>${escape(scenes.join(' · ') || 'Sem cena aceita')}</dd><dt>Célula CHIRPS / NASA POWER</dt><dd>${escape(chirpsCell(row) ?? '—')} / ${escape(cell ?? '—')}</dd></dl>
        ${evidenceReopening(href)}</footer></article>`,{utility:false,returnFocus:trigger});
  }

  root.addEventListener('change',event => {
    const key = event.target.dataset.workKey;
    const value = event.target.value;
    if (key === 'view') void select(Object.hasOwn(indices,value) ? {index:value,layer:'spectral'} : {layer:value});
    else if (key) void select({[key]:value});
    else if (event.target.hasAttribute('data-work-match')) void select({layer:event.target.checked ? 'agreement' : 'residual'});
  });
  q('#work-search').addEventListener('input',() => {
    if (!cache || requested) return;
    if (simple) map?.refreshStyles();
    drawList();
  });
  list.addEventListener('click', async event => {
    const button = event.target.closest('[data-work-pivot]');
    if (!button) return;
    const pivot = button.dataset.workPivot;
    await select({pivot});
    list.querySelector(`[data-work-pivot="${CSS.escape(pivot)}"]`)?.focus({preventScroll:true});
  });
  root.addEventListener('click',event => {
    if (requested && event.target.closest('[data-work-open]')) { event.preventDefault(); return; }
    const format = event.target.dataset.workExport;
    if (!format || requested) return;
    const features = matching().map(feature => ({type:'Feature', geometry:feature.geometry,properties:{pivot_id:idOf(feature),area_ha:feature.properties.area_ha,
      region:state.region,month:state.month,index:state.index,layer:state.layer,edition:pkg.science.inventory,
      ...shown.get(idOf(feature)),agreement:anomalies.get(idOf(feature))?.agreement ?? null}}));
    const name = `aquaclima-${state.region}-${state.month}`;
    if (format === 'geojson') download(`${name}.geojson`,JSON.stringify({type:'FeatureCollection',features}),'application/geo+json');
    else {
      const fields = ['pivot_id','region','area_ha','month','index','layer','edition','monthly_status','ndvi_median','ndmi_median','precip_mm','valid_pixel_pct_min','n_accepted_scenes','agreement'];
      const values = features.map(({properties}) => fields.map(key => `"${String(properties[key] ?? '').replaceAll('"','""')}"`).join(','));
      download(`${name}.csv`,[fields.join(','),...values].join('\r\n')+'\r\n','text/csv;charset=utf-8');
    }
  });
  detail.addEventListener('click', event => {
    if (requested && event.target.closest('[data-work-share]')) { event.preventDefault(); return; }
    const button = event.target.closest('button');
    if (!button) return;
    if (button.dataset.workTab) void select({tab:button.dataset.workTab});
    if (requested) return;
    if (button.dataset.workLab) void openLab(button.dataset.workLab,{...state});
    if (button.hasAttribute('data-work-sheet')) {
      button.disabled = true;
      void sheet(button).catch(error => { detailStatus.textContent = error.message; }).finally(() => { button.disabled = false; });
    }
    if (button.hasAttribute('data-work-copy')) void navigator.clipboard.writeText(d('[data-work-share]').href)
      .then(() => { detailStatus.textContent = 'Link da investigação copiado.'; })
      .catch(() => { detailStatus.textContent = 'Use a opção de copiar endereço no link da investigação.'; });
  });

  return {ready,select,showMap,showDetail,getState:() => ({...state}),
    capture:() => ({state:{...state},view:map?.getView(),search:q('#work-search').value,remembered:structuredClone(remembered)}),
    async restore(saved) {
      await select(saved.state);
      for (const key of Object.keys(remembered)) delete remembered[key];
      Object.assign(remembered,saved.remembered);
      q('#work-search').value = saved.search;
      drawList();
      map?.setView(saved.view);
    },
  };
}
