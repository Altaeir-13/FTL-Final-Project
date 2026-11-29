import { createMap } from './map.js';
import { renderSeries, renderPrecipitation, renderTemperature, renderExperimentSeries } from './charts.js';
import { currentCycle05 } from './cycle05-data.js';
import { digest256 } from './cycle04-data.js';
import { AQUACLIMA_VERSION, evidenceReopening, openPrintableEvidence } from './evidence-report.js';
import { orbitalClipping } from './cycle03-evidence.js';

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

function linkFor(state, edition, views, snapshot) {
  const url = new URL(location.pathname, location.origin);
  for (const key of keys) url.searchParams.set(`ac_${key}`, ({edition,views,snapshot})[key] ?? state[key]);
  url.hash = 'pivo';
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

export function mountWorkspace({openLab, search = location.search, initial = {}}) {
  const root = document.querySelector('#observatorio');
  const detail = document.querySelector('#pivo');
  root.innerHTML = `<header class="workspace-heading"><div><p class="product-kicker">Geometrias oficiais e séries mensais</p><h2 id="workspace-title">Observatório territorial</h2></div><span data-work-edition></span></header>
    <div class="work-controls" hidden>
      <label>Região<select data-work-key="region">${options(regions)}</select></label>
      <label>Mês <select data-work-key="month"></select></label>
      <label>Índice<select data-work-key="index">${options(indices)}</select></label>
      <label>Camada<select data-work-key="layer">${options(layers)}</select></label>
      <label>Elegibilidade<select data-work-key="eligibility">${options({all:'Todos os pivôs',observed:'Observação aceita',quality:'Qualidade ≥ 80%',model:'Resíduos comparáveis'})}</select></label>
    </div>
    <p class="work-status" role="status" data-work-status></p>
    <div class="work-grid" hidden><div class="work-map-frame"><div id="territory-map" aria-label="Mapa de pivôs por região"></div><div class="work-legend" data-work-legend></div></div>
      <div class="work-list-pane"><label for="work-search">Buscar identificador ANA</label><input id="work-search" type="search" autocomplete="off" inputmode="numeric" placeholder="Ex.: 8087">
        <p data-work-count></p><div data-work-list class="work-list" aria-label="Pivôs no recorte"></div><div class="work-export"><button type="button" data-work-export="csv">CSV</button><button type="button" data-work-export="geojson">GeoJSON</button></div><a class="work-open-pivot" href="#pivo" data-work-open>Investigar pivô</a></div></div>`;
  detail.innerHTML = `<header class="workspace-heading"><div><p class="product-kicker" data-work-context>Observação mensal verificada</p><h2 id="workspace-pivot-title">Investigação de pivô</h2></div><a href="#observatorio">Voltar ao mapa</a></header>
    <p class="work-status" data-detail-status role="status"></p><div data-work-detail hidden>
    <div class="work-facts" data-work-facts></div><div class="work-tabbar" role="group" aria-label="Evidências do pivô">${Object.entries(tabs).map(([key,label]) => `<button type="button" data-work-tab="${key}">${label}</button>`).join('')}</div>
    <section class="work-tab" data-work-tab-body></section>
    <div class="work-detail-actions"><a data-work-share>Link desta investigação</a><button type="button" data-work-copy>Copiar link</button><button type="button" data-work-sheet>Imprimir ficha A4</button></div></div>`;
  const q = selector => root.querySelector(selector);
  const d = selector => detail.querySelector(selector);
  const controls = q('.work-controls');
  const list = q('[data-work-list]');
  const grid = q('.work-grid');
  const status = q('[data-work-status]');
  const pane = d('[data-work-tab-body]');
  const detailStatus = d('[data-detail-status]');
  const state = {region:'sao-marcos',pivot:'8087',month:'2025-07',index:'ndvi',layer:'coverage',eligibility:'all',tab:'series',...initial};
  const remembered = {};
  let pkg, cache, map, mapRegion, readyTask, shown, match, snapshot, renderedDetail, requested, current = 0;

  function blocked(message, onRetry, label = 'Tentar novamente') {
    for (const node of [controls,grid,d('[data-work-detail]')]) node.hidden = true;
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
      (['residual','agreement'].includes(selection.layer) || selection.tab === 'residuals' || selection.eligibility === 'model') ? await pkg.science.json('anomalies.json') : [];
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
    status.textContent = 'Verificando o recorte selecionado…';
    d('[data-work-sheet]').disabled = true;
    d('[data-work-share]').setAttribute('aria-disabled','true');
    for (const button of root.querySelectorAll('[data-work-export]')) button.disabled = true;
    try { await refresh({selection:next}); }
    catch (error) {
      if (requested === next) blocked(error.message,() => void select(next,true));
    } finally {
      if (requested === next) {
        requested = null;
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
    status.setAttribute('role','status'); status.textContent = '';
    detailStatus.setAttribute('role','status'); detailStatus.textContent = '';
    for (const node of [controls,grid,d('[data-work-detail]')]) node.hidden = false;
    q('[data-work-edition]').textContent = 'Ciclo 04 · edição científica';
    q('[data-work-key=month]').innerHTML = options(Object.fromEntries(cache.months.slice().reverse().map(month => [month,month])));
    for (const input of controls.querySelectorAll('select')) input.value = state[input.dataset.workKey];
    if (mapRegion !== state.region) {
      map?.destroy();
      const symbolGeometry = {...cache.geometry,features:cache.geometry.features.map(feature => {
        const ring = feature.geometry.type === 'MultiPolygon' ? feature.geometry.coordinates[0][0] : feature.geometry.coordinates[0];
        const point = [0,1].map(axis => (Math.min(...ring.map(p => p[axis])) + Math.max(...ring.map(p => p[axis]))) / 2);
        return {...feature,properties:{...feature.properties,map_point:point}};
      })};
      map = createMap(q('#territory-map'),symbolGeometry,id => void select({pivot:id}),{
        minZoom:6,label:regions[state.region],title:regions[state.region],subtitle:'Edição de investigação',
        contextGeometry:state.region === 'sao-marcos' ? cache.climate.basin : null, symbolBelowZoom:13,labelMinZoom:13,
        ariaLabel:'Mapa territorial. Use Tab e Enter para selecionar polígonos ou escolha um pivô na lista.',polygonStyle, legendLabel:'Pivôs ANA',
      });
      mapRegion = state.region;
    }
    map.refreshStyles(); map.select(state.pivot);
    drawList();
    q('[data-work-open]').textContent = `Investigar ${title(state.pivot)}`;
    if (renderedDetail !== `${snapshot}/${state.tab}`) {
      renderDetail();
      renderedDetail = `${snapshot}/${state.tab}`;
    }
    if (match && nextSnapshot !== match.snapshot) {
      const url = new URL(location.href);
      for (const key of keys) url.searchParams.delete(`ac_${key}`);
      history.replaceState(null,'',url.href);
      match = null; search = '';
    }
  }

  const anomaliesFor = () => new Map(cache.anomalies.filter(row => row.month === state.month && row.target === targetOf(state.index)).map(row => [row.pivot_id,row]));
  function included(id, anomaly) {
    const row = shown.get(id);
    return ({all:true,observed:accepted(row),quality:accepted(row) && !review(row),model:eligible(anomaly)})[state.eligibility];
  }

  function polygonStyle(id) {
    const row = shown.get(id);
    const anomaly = cache.anomalies.find(entry => entry.pivot_id === id && entry.month === state.month && entry.target === targetOf(state.index));
    const kind = observationState(row);
    let fill = colors[kind];
    if (state.layer === 'spectral' && accepted(row)) fill = ['#b6d8df','#6da9b8','#236783'][row[targetOf(state.index)] < .2 ? 0 : row[targetOf(state.index)] < .6 ? 1 : 2];
    if (state.layer === 'agreement' && eligible(anomaly)) fill = colors[({both_same_direction:'agree',both_opposite_directions:'opposite',
      harmonic_only:'flag',rain_only:'flag',within_limits:'within'})[anomaly.agreement]];
    if (state.layer === 'residual' && eligible(anomaly)) fill = anomaly.status_harmonic === 'experimental_outlier' ? colors.flag : colors.within;
    if (['residual','agreement'].includes(state.layer) && !eligible(anomaly) && kind === 'observed') fill = colors.abstain;
    const available = included(id,anomaly);
    return {color:kind === 'gap' ? '#61727c' : '#234f60',fillColor:fill,fillOpacity:available ? .78 : .08,
      opacity:available ? 1 : .28,dashArray:kind === 'gap' ? '3 3' : null};
  }

  function matching() {
    const searchTerm = q('#work-search').value.trim().replace(/^ANA\s*/i,'').toUpperCase();
    const anomalies = anomaliesFor();
    return cache.geometry.features.filter(feature => idOf(feature).includes(searchTerm) && included(idOf(feature),anomalies.get(idOf(feature))));
  }

  function drawList() {
    const features = matching();
    q('[data-work-count]').textContent = `${features.length} de ${cache.geometry.features.length} pivôs no filtro`;
    list.innerHTML = features.map(feature => {
      const id = idOf(feature), row = shown.get(id), kind = observationState(row);
      const value = state.layer === 'quality' && accepted(row) ? `${number(row.valid_pixel_pct_min,1)}%` :
        state.layer === 'spectral' && accepted(row) ? number(row[targetOf(state.index)],3) : states[kind];
      return `<button type="button" data-work-pivot="${escape(id)}" aria-pressed="${id === state.pivot}"><strong>${title(id)}</strong><span>${escape(value)}</span></button>`;
    }).join('') || '<p>Nenhum pivô corresponde ao filtro. Ajuste a busca ou a elegibilidade.</p>';
    for (const button of root.querySelectorAll('[data-work-export]')) button.disabled = !features.length;
    let legend = [['#208394',states.observed],['#d19241','Atenção à qualidade · abaixo de 80% ou valor ausente'],['#b4c1c7',states.gap]];
    if (state.layer === 'spectral') legend = [['#b6d8df','−1 a < 0,2'],['#6da9b8','0,2 a < 0,6'],['#236783','0,6 a 1'],[colors.gap,states.gap]];
    if (state.layer === 'agreement') legend = ['agree','opposite','flag','within','quality','abstain'].map(key => [colors[key],states[key]]);
    if (state.layer === 'residual') legend = [['#b272c5','Ridge harmônica · fora do limiar local'],['#679fac',states.within],[colors.quality,states.quality],[colors.abstain,states.abstain]];
    q('[data-work-legend]').innerHTML = legend.map(([fill,label]) => `<span><i style="background:${fill}" aria-hidden="true"></i>${label}</span>`).join('');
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
    const past = offset => {
      const day = new Date(`${state.month}-01T00:00:00Z`);
      day.setUTCMonth(day.getUTCMonth() - offset);
      return day.toISOString().slice(0,7);
    };
    d('#workspace-pivot-title').textContent = title(state.pivot);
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
      const anomaly = anomaliesFor().get(state.pivot);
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
    const share = d('[data-work-share]'); share.href = linkFor(state,pkg.science.inventory,pkg.inventory,snapshot);
    share.setAttribute('aria-label','Reabrir esta investigação compartilhada');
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

  controls.addEventListener('change',event => {
    const key = event.target.dataset.workKey;
    if (key) void select({[key]:event.target.value});
  });
  q('#work-search').addEventListener('input',() => { if (!requested) drawList(); });
  list.addEventListener('click', async event => {
    const button = event.target.closest('[data-work-pivot]');
    if (!button) return;
    const pivot = button.dataset.workPivot;
    await select({pivot});
    list.querySelector(`[data-work-pivot="${CSS.escape(pivot)}"]`)?.focus({preventScroll:true});
  });
  root.addEventListener('click',event => {
    const format = event.target.dataset.workExport;
    if (!format || requested) return;
    const anomalies = anomaliesFor();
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

  return {ready,select,getState:() => ({...state}),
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
