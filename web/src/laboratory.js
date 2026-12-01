import { createMap } from './map.js';
import { renderExperimentSeries, renderPrecipitation, renderSeries, renderTemperature } from './charts.js';
import { loadLab, methods, sensitivityMethods } from './lab-data.js';
import { cycle03Panel } from './cycle03.js';
import { cycle04Panel } from './cycle04.js';

const climateMethod = 'harmonic_ridge_with_antecedent_precipitation';
const status = {
  complete: 'Lote completo', partial: 'Lote parcial', catalog_only: 'Só catálogo', not_queried: 'Mês sem consulta',
  within_experimental_limits: 'Dentro do intervalo experimental', experimental_outlier: 'Desvio experimental',
  insufficient_calibration: 'Calibração insuficiente', quality_review: 'Revisar qualidade',
  model_unavailable: 'Modelo indisponível', missing_observation: 'Observação ausente',
};
const layers = { spectral: 'Índice espectral', quality: 'Pixels válidos', coverage: 'Cobertura mensal', residual: 'Magnitude do resíduo' };
const palette = ['#e0c99c', '#a6bfaa', '#28766a'];
const rangeByLayer = {
  spectral: { breaks: [.2, .6], labels: ['< 0,20', '0,20–0,59', '≥ 0,60'] },
  quality: { breaks: [80, 95], labels: ['70–79%', '80–94%', '≥ 95%'] },
  coverage: { breaks: [50, 100], labels: ['< 50%', '50–99%', '100%'] },
  residual: { breaks: [.15, .3], labels: ['< 0,15', '0,15–0,29', '≥ 0,30'] },
};
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const format = (value, places = 3) => value == null ? '—' : Number(value).toLocaleString('pt-BR', { minimumFractionDigits: places, maximumFractionDigits: places });
const options = (entries, selected) => entries.map(([value, label]) => `<option value="${escape(value)}"${value === selected ? ' selected' : ''}>${escape(label)}</option>`).join('');
const isObserved = row => row.monthly_status === 'ok';
const idOf = feature => feature.properties.pivot_id;

function download(name, contents, mime) {
  const url = URL.createObjectURL(new Blob([contents], { type: mime }));
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function csv(rows) {
  const columns = [...new Set(rows.flatMap(row => Object.keys(row)))];
  function quote(value) {
    const text = String(value ?? '');
    const safe = typeof value === 'string' && /^[=+\-@\t\r]/.test(text) ? "'" + text : text;
    return `"${safe.replaceAll('"', '""')}"`;
  }
  return [columns.join(','), ...rows.map(row => columns.map(key => quote(row[key])).join(','))].join('\r\n') + '\r\n';
}

function filter(element, entries, selected, enable = true) {
  element.innerHTML = options(entries, selected);
  element.disabled = !enable;
}

function labState(data) {
  const query = new URLSearchParams(location.search);
  const initialMode = query.get('lab_period');
  const mode = ['scene', 'scene-nov', '2025', ...(data.experimental_2026 ? ['2026'] : [])].includes(initialMode) ? initialMode : 'scene';
  const target = query.get('lab_index') === 'ndmi' ? 'ndmi_median' : 'ndvi_median';
  const layer = query.get('lab_layer');
  const size = query.get('lab_cohort');
  const method = query.get('lab_model');
  return { mode, target, layer: Object.hasOwn(layers, layer) ? layer : 'spectral', size: ['10', '20', '30'].includes(size) ? size : '30',
    pivot: query.get('lab_pivot') || data.cohorts[10][0], month: query.get('lab_month'),
    method: Object.hasOwn(methods, method) ? method : climateMethod, ablation: query.get('lab_compare') !== 'all',
    outsidePilot: query.get('lab_scope') === 'outside' };
}

export async function mountLaboratory(root, initialSearch, inLab) {
  const { data, verifiedImage } = await loadLab();
  if (!inLab()) return null;
  const state = labState(data);
  const $ = id => root.querySelector(`#${id}`);
  const common = Object.fromEntries(Object.entries({ scene: data.common, 'scene-nov': data.common_november })
    .map(([key, value]) => [key, { ...value, observations: new Map(value.rows.map(row => [row.pivot_id, row])) }]));
  const currentScene = () => common[state.mode];
  const shapes = new Map(data.geometries.features.map(feature => [idOf(feature), feature]));
  const assetURLs = new Map();
  const annualSizes = ['10', '20', '30'].filter(size => Number(size) <= (data.expanded_2025?.size ?? 10));
  const annualRows = [...data.monthly_2025, ...(data.expanded_2025?.rows ?? [])];
  const rainHistory = [...data.rain_history, ...(data.expanded_2025?.rain_history ?? [])];
  const currentSize = () => state.mode === '2025' && !annualSizes.includes(state.size) ? '10' : state.size;
  let map, lastMap, imageVersion = 0;
  root.innerHTML = `
    <header class="lab-header">
      <div><p class="lab-kicker">Análises avançadas</p><h2 id="laboratorio-title">Laboratório científico AquaClima</h2>
      <p>Consulte os experimentos, protocolos e acervos da pesquisa. <a href="./?modo=simples#inicio" data-interface-link>Voltar à experiência principal</a></p></div>
      <dl><div><dt>Cenas comuns em 2025</dt><dd>Julho e novembro</dd></div><div><dt>Polígonos ANA</dt><dd>${data.geometries.features.length}</dd></div></dl>
    </header>
    <details class="lab-section"><summary>Glossário científico</summary><dl>
      <dt><strong>NDVI e NDMI</strong></dt><dd>Índices de satélite. O NDVI responde à presença e à atividade da vegetação. O NDMI é sensível à água na vegetação e à sua estrutura.</dd>
      <dt><strong>Ridge harmônica e regularização</strong></dt><dd>Modelo que aprende padrões que se repetem ao longo do ano. A regularização limita o ajuste a oscilações muito específicas dos dados de treino.</dd>
      <dt><strong>Resíduo, anomalia e concordância</strong></dt><dd>O resíduo é o valor observado menos o estimado. Um desvio além do intervalo experimental é sinalizado. Concordância compara os sinais entre modelos.</dd>
      <dt><strong>Ablação</strong></dt><dd>Comparação com e sem uma informação, como chuva, para medir sua contribuição ao modelo no mesmo teste.</dd>
      <dt><strong>Coorte e elegibilidade</strong></dt><dd>Coorte é o grupo estudado. Elegibilidade indica que os dados atendem aos critérios de uma análise. Quando faltam esses critérios, o teste pode se abster.</dd>
      <dt><strong>Célula CHIRPS e protocolo multicélula</strong></dt><dd>A chuva é estimada por pedaços de uma grade geográfica. O protocolo multicélula organiza as comparações levando em conta os pivôs que compartilham a mesma estimativa.</dd>
      <dt><strong>MAE e RMSE</strong></dt><dd>O MAE é o tamanho médio do erro. O RMSE dá mais peso a erros grandes. Ambos são calculados sobre os índices observados.</dd>
      <dt><strong>Referência sazonal e emissão prospectiva</strong></dt><dd>A referência resume meses equivalentes de anos anteriores. A emissão de dezembro de 2026 registra estimativas antes do mês e aguarda observações para avaliação.</dd>
    </dl></details>
    <div class="lab-toolbar" aria-label="Filtros do laboratório">
      <label>Recorte <select id="lab-period" aria-label="Recorte"></select></label><label>Coorte <select id="lab-cohort" aria-label="Coorte"></select></label>
      <label>Mês <select id="lab-month"></select></label><label>Mapa <select id="lab-layer"></select></label>
      <label>Índice <select id="lab-index"><option value="ndvi_median">NDVI</option><option value="ndmi_median">NDMI</option></select></label>
    </div>
    <div class="lab-map-layout">
      <div><div id="lab-map"></div><div id="lab-legend" class="lab-legend" aria-label="Legenda temática"></div></div>
      <section class="lab-pivot" aria-labelledby="lab-pivot-title"><label>Pivô ANA <select id="lab-pivot-select"></select></label>
        <h3 id="lab-pivot-title"></h3><div id="lab-pivot-details" aria-live="polite"></div>
        <div class="lab-actions"><button type="button" id="lab-csv">CSV do recorte</button><button type="button" id="lab-geojson">GeoJSON do recorte</button>
          <button type="button" id="lab-print">Imprimir ficha</button></div>
      </section>
    </div>
    <p id="lab-summary" class="lab-summary" aria-live="polite"></p>
    <div class="lab-series-grid">
      <section><h3 id="lab-series-title">Histórico espectral</h3><div id="lab-series" class="chart"></div></section>
      <section><h3>Contexto climático</h3><label class="lab-climate-label">Variável <select id="lab-climate"><option value="rain">Precipitação mensal</option>
        <option value="temperature">Temperatura média a 2 m</option></select></label><div id="lab-rain" class="chart"></div><p id="lab-cell" class="lab-note"></p></section>
    </div>
    <section class="lab-section" aria-labelledby="lab-model-title">
      <header><h3 id="lab-model-title">Avaliação cronológica</h3><p id="lab-model-context" class="lab-note"></p></header>
      <div class="lab-toolbar">
        <label>Contraste <select id="lab-contrast"><option value="ablation">Contribuição da chuva</option><option value="all">Quatro referências</option></select></label>
        <label>Período comparado <select id="lab-scope"><option value="all">Todos os meses disponíveis</option><option value="outside">Fora dos meses do piloto</option></select></label>
        <label>Curva estimada <select id="lab-method"></select></label>
      </div>
      <div id="lab-model-metrics" class="table-scroll" tabindex="0" aria-label="Métricas dos modelos"></div>
      <div id="lab-prediction" class="chart"></div><p id="lab-model-note" class="lab-note"></p>
    </section>
    ${data.sensitivity ? '<details class="lab-section" id="lab-sensitivity"><summary>Temperatura e transferência entre pivôs</summary><div id="lab-sensitivity-metrics"></div></details>' : ''}
    <section class="lab-section" aria-labelledby="lab-residual-title">
      <header><h3 id="lab-residual-title">Diagnóstico de resíduos de 2025</h3><p id="lab-residual-context" class="lab-note"></p></header>
      <div id="lab-residuals" class="table-scroll" tabindex="0" aria-label="Resíduos do pivô"></div>
      <div class="lab-actions"><button type="button" id="lab-residual-csv">CSV de resíduos do pivô</button></div>
    </section>
    <details id="lab-orbital" class="lab-section lab-orbital">
      <summary>Comparar recortes orbitais</summary><div id="lab-orbital-content"></div>
    </details>
    <details id="lab-cycle04" class="lab-section"><summary>Observatório e experimentos do Ciclo 04</summary><div data-cycle04-content></div></details>
    <details id="lab-cycle03" class="lab-section"><summary>Experimentos e evidências do Ciclo 03</summary><div data-cycle03-content></div></details>
    <details class="lab-section lab-provenance"><summary>Proveniência e critérios</summary><div id="lab-provenance"></div></details>`;

  const renderCycle03 = cycle03Panel($('lab-cycle03'), {download, csv, shapes, basin: data.basin_context, cohorts: data.cohorts});
  const renderCycle04 = cycle04Panel($('lab-cycle04'), {download, csv, shapes, basin:data.basin_context, initialSearch, selectTerritory(id, focusMap = false, panelFocus) {
    state.size = '30';
    if (state.mode === '2026' || currentSize() !== '30') state.mode = 'scene';
    state.pivot = id;
    render(panelFocus);
    if (focusMap) $('lab-pivot-select').focus();
  }});

  function cohortIds() {
    if (state.mode === '2026') return data.cohorts[10].slice(0, 5);
    return data.cohorts[currentSize()];
  }

  const calendar = () => state.mode === '2026' ? data.experimental_2026.rows : annualRows;
  const pivotMonths = id => calendar().filter(row => row.pivot_id === id).sort((a, b) => a.month.localeCompare(b.month));
  const currentRow = id => currentScene() ? currentScene().observations.get(id) : pivotMonths(id).find(row => row.month === state.month);
  const reference = () => currentScene()?.scene.date ?? state.month;
  const residualRows = () => data.residuals.rows.filter(row => row.pivot_id === state.pivot && row.target === state.target);

  function selectPivot(id) {
    state.pivot = id;
    render();
  }

  function mapValue(id) {
    const row = currentRow(id);
    if (state.layer === 'coverage') {
      const rows = pivotMonths(id);
      return rows.some(r => ['complete', 'partial'].includes(r.acquisition_stage)) ? 100 * rows.filter(isObserved).length / rows.length : null;
    }
    if (state.layer === 'residual') return data.residuals.rows.find(r => r.pivot_id === id && r.target === state.target && r.month === state.month)?.absolute_residual;
    if (state.layer === 'quality') return currentScene() ? row?.valid_pixel_pct : row?.valid_pixel_pct_min;
    return row?.[state.target];
  }

  function paint(id) {
    const value = mapValue(id), [first, second] = rangeByLayer[state.layer].breaks;
    return { color: value == null ? '#59645f' : '#294d44', fillColor: value == null ? '#bfc7c3' : palette[value < first ? 0 : value < second ? 1 : 2],
      fillOpacity: value == null ? .36 : .76, dashArray: value == null ? '4 3' : null };
  }

  function renderMap(ids) {
    const token = ids.join('/');
    if (token !== lastMap) {
      map?.destroy();
      map = createMap($('lab-map'), { type: 'FeatureCollection', features: ids.map(id => shapes.get(id)) }, selectPivot,
        { title: 'São Marcos', subtitle: 'Polígonos de pivôs centrais', label: 'Bacia do rio São Marcos',
          ariaLabel: 'Mapa temático de pivôs ANA. Use Tab e Enter para selecionar.', minZoom: 7, labelMinZoom: 12,
          symbolBelowZoom:12, contextGeometry:data.basin_context, polygonStyle: paint });
      lastMap = token;
    }
    map.refreshStyles();
    map.select(state.pivot);
    $('lab-legend').innerHTML = [...rangeByLayer[state.layer].labels.map((label, i) => [palette[i], label]), ['#bfc7c3', 'Sem medida']]
      .map(([color, label]) => `<span><i style="background:${color}"></i>${escape(label)}</span>`).join('') +
      '<span class="lab-map-context">Símbolos indicam pontos representativos no zoom regional. Limite ANA simplificado.</span>';
  }

  function renderDetails(ids) {
    const row = currentRow(state.pivot), props = shapes.get(state.pivot).properties;
    const scene = currentScene();
    const isScene = Boolean(scene);
    $('lab-pivot-title').textContent = `ANA ${state.pivot}`;
    const quality = isScene ? row?.valid_pixel_pct : row?.valid_pixel_pct_min;
    const note = isScene ? (row ? 'Observação aceita na cena comum.' : 'Sem observação aceita na cena comum.') :
      `${row?.monthly_status === 'ok' ? 'Observação aceita.' : 'Sem observação aceita.'} ${status[row?.acquisition_stage] ?? ''}`;
    const detail = isScene && row ? `<dt>NDVI · P10 a P90</dt><dd>${format(row.ndvi_p10)} a ${format(row.ndvi_p90)}</dd>
      <dt>SAVI mediano · L=0,5</dt><dd>${format(row.savi_median)}</dd>` : '';
    const sceneNames = !isScene && row?.n_accepted_scenes > 0 ? JSON.parse(row.accepted_scene_ids) : [];
    const provenance = sceneNames.length ? `<details><summary>${sceneNames.length} cenas aceitas</summary><p>${sceneNames.map(escape).join('<br/>')}</p></details>` : '';
    $('lab-pivot-details').innerHTML = `<p>${escape(note)}</p><dl>
      <dt>Área</dt><dd>${format(props.area_ha, 1)} ha</dd><dt>NDVI</dt><dd>${format(row?.ndvi_median)}</dd><dt>NDMI</dt><dd>${format(row?.ndmi_median)}</dd>
      <dt>Pixels válidos${isScene ? '' : ' · mín.'}</dt><dd>${quality == null ? '—' : `${format(quality, 1)}%`}</dd>${detail}</dl>${provenance}`;
    const visible = ids.reduce((n, id) => n + Number(isScene ? scene.observations.has(id) : currentRow(id)?.monthly_status === 'ok'), 0);
    $('lab-summary').textContent = isScene ? `${visible} de ${ids.length} pivôs com observação em ${scene.scene.date} · ${scene.scene.scene_id} · grade de análise de 20 m.` :
      `${visible} de ${ids.length} pivôs com observação em ${state.month}${state.mode === '2026' ? ` · experimento até ${data.experimental_2026.through}` : ''}.`;
  }

  function renderTime() {
    const rows = pivotMonths(state.pivot);
    $('lab-series-title').textContent = `Histórico espectral · ${state.mode === '2026' ? '2026 experimental' : '2025'}`;
    renderSeries($('lab-series'), rows, state.target);
    if ($('lab-climate').value === 'temperature') {
      const cell = data.temperature.membership[state.pivot];
      renderTemperature($('lab-rain'), data.temperature.rows.filter(row => row.power_cell_id === cell));
      $('lab-cell').textContent = `NASA POWER / MERRA-2 · 2022–2025 · célula ${cell} · 0,5° × 0,625°. Contexto regional em °C.`;
      return;
    }
    const rain = state.mode === '2026' ? rows.filter(row => Number.isFinite(row.precip_mm)) :
      rainHistory.filter(row => row.pivot_id === state.pivot);
    renderPrecipitation($('lab-rain'), rain);
    $('lab-cell').textContent = rain.length ? 'CHIRPS Final · milímetros por mês · célula nativa de 0,05°. Os pivôs da mesma célula compartilham a medida.' :
      'Série CHIRPS indisponível para a seleção.';
  }

  function renderModels() {
    const is2026 = state.mode === '2026';
    const evaluation = is2026 ? data.experimental_2026.models : data.models;
    $('lab-scope').disabled = is2026;
    $('lab-scope').value = state.outsidePilot && !is2026 ? 'outside' : 'all';
    $('lab-contrast').value = state.ablation ? 'ablation' : 'all';
    $('lab-method').value = state.method;
    const context = is2026 ? 'Avaliação experimental de janeiro a outubro de 2026. Novembro é um mês parcial. Parâmetros ajustados até 2024.' :
      'Treino em 2022–2024 e avaliação retrospectiva em 2025. Junho a agosto haviam sido amostrados no piloto.';
    $('lab-model-context').textContent = context;
    const comparison = state.ablation ? 'precipitation_ablation' : 'all_references';
    const scope = !is2026 && state.outsidePilot ? 'outside_previously_sampled_months' : 'all_calendar_months';
    const metrics = evaluation?.macro.filter(r => r.target === state.target && r.scope === scope && r.comparison === comparison) ?? [];
    $('lab-model-metrics').innerHTML = metrics.length ? `<table><caption>Médias por pivô nos mesmos meses de referência</caption><thead><tr><th>Método</th>
      <th>Pivôs</th><th>Pivô-mês</th><th>MAE</th><th>RMSE</th><th>Viés</th><th>Erro absoluto mediano</th><th>R²</th></tr></thead>
      <tbody>${metrics.map(row => `<tr><th scope="row">${escape(methods[row.method])}</th><td>${row.eligible_pivots}</td><td>${row.scored_pivot_months}</td>
      <td>${format(row.macro_mae)}</td><td>${format(row.macro_rmse)}</td><td>${format(row.macro_bias_observed_minus_estimate)}</td>
      <td>${format(row.macro_median_absolute_error)}</td><td>${format(row.macro_r2)}</td></tr>`).join('')}</tbody></table>` :
      '<p class="ac-empty">A comparação não reúne o mínimo de meses comuns.</p>';
    const rows = evaluation?.predictions.filter(row => row.pivot_id === state.pivot && row.target === state.target && row.method === state.method)
      .map(row => scope === 'outside_previously_sampled_months' && row.previously_sampled_month ? { ...row, observed: null, predicted: null } : row)
      .sort((a, b) => a.month.localeCompare(b.month)) ?? [];
    renderExperimentSeries($('lab-prediction'), rows, state.target === 'ndmi_median' ? 'NDMI' : 'NDVI');
    const pivotMetric = evaluation?.individual.find(row => row.pivot_id === state.pivot && row.target === state.target && row.method === state.method &&
      row.scope === scope && row.comparison === comparison);
    const pivot = pivotMetric?.metric_eligible ? `ANA ${state.pivot} · MAE ${format(pivotMetric.mae)} · ${pivotMetric.scored_months} meses comuns.` :
      'Métrica individual indisponível para o recorte ou método selecionado.';
    $('lab-model-note').textContent = `${pivot} Curva contínua e pontos preenchidos: observado. Curva tracejada e pontos vazados: estimativa.`;
  }

  function renderResiduals() {
    const selected = residualRows();
    const flagged = data.residuals.counts.experimental_outlier ?? 0;
    const eligible = data.residuals.thresholds.filter(row => row.state === 'exploratory_eligible').length;
    $('lab-residual-context').textContent = `${flagged} desvios experimentais na coorte histórica · ${eligible} séries calibradas em 2024. A interpretação depende de evidência independente.`;
    $('lab-residuals').innerHTML = selected.length ? `<table><caption>ANA ${escape(state.pivot)} · resíduo = observado − estimado</caption>
      <thead><tr><th>Mês</th><th>Resíduo</th><th>Limites experimentais</th><th>Qualidade mínima</th><th>Classificação</th><th>Prioridade</th></tr></thead>
      <tbody>${selected.map(row => `<tr><th scope="row">${escape(row.month)}</th><td>${format(row.residual)}</td><td>${format(row.lower)} a ${format(row.upper)}</td>
      <td>${format(row.valid_pixel_pct_min, 1)}%</td><td>${escape(status[row.diagnostic_status])}</td><td>${row.concordant ? 'Concordância NDVI/NDMI' : ''}
      ${row.persistent ? 'Persistência mensal' : ''}${!row.persistent && !row.concordant ? '—' : ''}</td></tr>`).join('')}</tbody></table>` :
      '<p class="ac-empty">A avaliação de resíduos cobre os cinco pivôs históricos.</p>';
    $('lab-residual-csv').disabled = !selected.length;
  }

  function renderSensitivity() {
    if (!data.sensitivity || !$('lab-sensitivity').open) return;
    const scope = state.outsidePilot ? 'outside_previously_sampled_months' : 'all_calendar_months';
    const index = state.target === 'ndmi_median' ? 'NDMI' : 'NDVI';
    $('lab-sensitivity-metrics').innerHTML = Object.entries(data.sensitivity).map(([kind, group]) => {
      const rows = group.macro.filter(row => row.target === state.target && row.scope === scope);
      const [title, context] = kind === 'temperature' ?
        ['Temperatura antecedente', `${group.pivot_count} pivôs históricos · ${group.cell_count} célula POWER. A temperatura vem de seis meses antes do mês-alvo.`] :
        ['Transferência territorial', `Treino em uma célula CHIRPS até 2024. Avaliação em ${group.pivot_count} pivôs e ${group.cell_count} células inéditos em 2025.`];
      return `<div class="table-scroll" tabindex="0" aria-label="${title}"><table>
        <caption>${title} · ${index} · 2025</caption><thead><tr><th>Método</th><th>Pivô-mês</th><th>MAE</th><th>RMSE</th></tr></thead>
        <tbody>${rows.map(row => `<tr><th scope="row">${escape(sensitivityMethods[row.method])}</th><td>${row.scored_pivot_months}</td>
        <td>${format(row.macro_mae, 4)}</td><td>${format(row.macro_rmse, 4)}</td></tr>`).join('')}</tbody></table></div>
        <p class="lab-note">${context} Meses comuns aos métodos${state.outsidePilot ? ', excluindo junho a agosto' : ''}.</p>`;
    }).join('');
  }

  async function verifiedURL(name) {
    if (!assetURLs.has(name)) {
      assetURLs.set(name, verifiedImage(name).then(bytes => URL.createObjectURL(new Blob([bytes], { type: 'image/png' }))).catch(error => {
        assetURLs.delete(name);
        throw error;
      }));
    }
    return assetURLs.get(name);
  }

  function renderOrbital() {
    const pane = $('lab-orbital-content');
    const pair = data.orbital_pairs.find(item => item.pivot_id === state.pivot);
    imageVersion += 1;
    if (!pair) { pane.innerHTML = '<p class="lab-note">Há pares verificados para ANA 8087 e ANA 17373.</p>'; return; }
    const [a, b] = pair.scenes;
    pane.innerHTML = `<div class="lab-toolbar"><label>Camada <select id="lab-orbit-layer"><option value="ndvi">NDVI</option><option value="ndmi">NDMI</option>
      <option value="false_colour">Falsa cor · SWIR, NIR e vermelho</option></select></label></div>
      <p id="lab-orbit-state" role="status">Verificando as imagens…</p>
      <div class="lab-orbit-grid" id="lab-orbit-panel" hidden>
        <figure><div class="lab-swipe"><img id="lab-first-image" alt=""/><img id="lab-second-image" alt=""/></div>
          <label class="lab-swipe-control">Divisão entre datas <input type="range" id="lab-swipe" min="0" max="100" value="50"/></label>
          <figcaption>${escape(a.date)} · ${escape(b.date)} · grade nativa de 20 m</figcaption></figure>
        <figure id="lab-difference"><div class="lab-swipe"><img id="lab-delta-image" alt=""/></div><figcaption id="lab-orbit-caption"></figcaption></figure>
      </div><p class="lab-note">${escape(a.scene_id)} (${format(a.valid_pixel_pct, 1)}% de pixels válidos) · ${escape(b.scene_id)} (${format(b.valid_pixel_pct, 1)}%).
      Comparação na mesma grade. Transparência indica pixels fora da máscara.</p>`;
    async function images() {
      const current = ++imageVersion;
      const name = $('lab-orbit-layer').value;
      const product = pair.products[name];
      $('lab-orbit-panel').hidden = true;
      $('lab-orbit-state').textContent = 'Verificando as imagens…';
      try {
        const [first, second, difference] = await Promise.all([verifiedURL(product.first), verifiedURL(product.second),
          product.difference ? verifiedURL(product.difference) : null]);
        if (current !== imageVersion) return;
        const label = name === 'false_colour' ? 'Falsa cor' : name.toUpperCase();
        $('lab-first-image').src = first; $('lab-first-image').alt = `${label}, pivô ANA ${state.pivot}, ${a.date}`;
        $('lab-second-image').src = second; $('lab-second-image').alt = `${label}, pivô ANA ${state.pivot}, ${b.date}`;
        $('lab-difference').hidden = !difference;
        if (difference) {
          $('lab-delta-image').src = difference; $('lab-delta-image').alt = `Diferença de ${label} entre ${b.date} e ${a.date}`;
          $('lab-orbit-caption').textContent = `Data final menos inicial · escala visual de −0,40 a +0,40 · mediana ${format(product.median_pixel_difference)} em ${pair.common_valid_pixels} pixels compartilhados.`;
        }
        $('lab-orbit-state').textContent = name === 'false_colour' ? 'Composto SWIR–NIR–vermelho com escala de reflectância fixa.' : 'Índice de −1 a +1 nas duas datas.';
        $('lab-orbit-panel').hidden = false;
      } catch (error) {
        if (current === imageVersion) $('lab-orbit-state').textContent = error.message;
      }
    }
    $('lab-swipe').addEventListener('input', event => $('lab-second-image').style.clipPath = `inset(0 0 0 ${event.target.value}%)`);
    $('lab-orbit-layer').value = state.target === 'ndmi_median' ? 'ndmi' : 'ndvi';
    $('lab-orbit-layer').addEventListener('change', images);
    void images();
  }

  function render(panelFocus) {
    const ids = cohortIds();
    if (!ids.includes(state.pivot)) state.pivot = ids[0];
    const months = [...new Set(calendar().map(row => row.month))].sort();
    const scene = currentScene();
    if (scene) state.month = scene.scene.date.slice(0, 7);
    else if (!months.includes(state.month)) state.month = state.mode === '2026' ? '2026-07' : '2025-07';
    const activeLayers = Object.entries(layers).filter(([mode]) => mode !== 'residual' || state.mode === '2025');
    if (!activeLayers.some(([key]) => key === state.layer)) state.layer = 'spectral';
    const sizes = scene ? ['10', '20', '30'] : state.mode === '2025' ? annualSizes : ['5'];
    filter($('lab-cohort'), sizes.map(n => [n, `${n} pivôs`]), String(ids.length), sizes.length > 1);
    filter($('lab-month'), scene ? [[state.month, scene.scene.date]] : months.map(m => [m, m]), state.month, !scene);
    filter($('lab-layer'), activeLayers, state.layer);
    filter($('lab-pivot-select'), ids.map(id => [id, `ANA ${id}`]), state.pivot);
    renderMap(ids); renderDetails(ids); renderTime(); renderModels(); renderSensitivity(); renderResiduals();
    if ($('lab-orbital').open) renderOrbital();
    if ($('lab-cycle03').open) void renderCycle03(state.pivot, state.target);
    if ($('lab-cycle04').open) void renderCycle04(state.pivot, state.target,panelFocus);
    const query = new URLSearchParams(location.search);
    for (const [key, value] of Object.entries({ period: state.mode, pivot: state.pivot, month: state.month, cohort: String(ids.length),
      layer: state.layer, index: state.target.split('_')[0], model: state.method, compare: state.ablation ? 'ablation' : 'all',
      scope: state.outsidePilot ? 'outside' : 'all' })) query.set(`lab_${key}`, value);
    history.replaceState(null, '', `${location.pathname}?${query}${location.hash}`);
  }

  filter($('lab-period'), [['scene', 'Cena comum · 02/07/2025'], ['scene-nov', 'Cena comum · 14/11/2025'], ['2025', 'Série anual · 2025'],
    ...(data.experimental_2026 ? [['2026', 'Experimento · 2026']] : [])], state.mode);
  filter($('lab-method'), Object.entries(methods), state.method);
  $('lab-index').value = state.target;
  for (const [id, key] of [['lab-period', 'mode'], ['lab-cohort', 'size'], ['lab-month', 'month'], ['lab-layer', 'layer'],
    ['lab-index', 'target'], ['lab-pivot-select', 'pivot'], ['lab-method', 'method']]) {
    $(id).addEventListener('change', event => { state[key] = event.target.value; render(); });
  }
  $('lab-contrast').addEventListener('change', event => { state.ablation = event.target.value === 'ablation'; render(); });
  $('lab-scope').addEventListener('change', event => { state.outsidePilot = event.target.value === 'outside'; render(); });
  $('lab-climate').addEventListener('change', renderTime);
  $('lab-csv').addEventListener('click', () => {
    const rows = cohortIds().map(id => ({ ...currentRow(id), pivot_id: id, layer: state.layer, target: state.target, map_value: mapValue(id) ?? null,
      reference: reference() }));
    if (rows.length) download(`aquaclima-${reference()}.csv`, csv(rows), 'text/csv;charset=utf-8');
  });
  $('lab-residual-csv').addEventListener('click', () => download(`aquaclima-residuos-${state.pivot}-${state.target}.csv`, csv(residualRows()), 'text/csv;charset=utf-8'));
  $('lab-print').addEventListener('click', () => { history.replaceState(history.state, '', '#laboratorio'); window.print(); });
  $('lab-geojson').addEventListener('click', () => {
    const features = cohortIds().map(id => ({ ...shapes.get(id), properties: { ...shapes.get(id).properties,
      observation: currentRow(id) ?? null, map_value: mapValue(id) ?? null, layer: state.layer, target: state.target,
      reference: reference() } }));
    download(`aquaclima-${reference()}.geojson`,
      JSON.stringify({ type: 'FeatureCollection', features }), 'application/geo+json');
  });
  $('lab-orbital').addEventListener('toggle', event => { if (event.target.open) renderOrbital(); else imageVersion += 1; });
  $('lab-cycle03').addEventListener('toggle', () => void renderCycle03(state.pivot, state.target));
  $('lab-cycle04').addEventListener('toggle', () => void renderCycle04(state.pivot, state.target));
  $('lab-sensitivity')?.addEventListener('toggle', renderSensitivity);
  $('lab-provenance').innerHTML = `<p>Polígonos ANA 2022 em WGS84. Sentinel-2 L2A com verificação do XML SAFE e máscara local SCL. Agregados mensais e recortes orbitais usam pixels válidos a 20 m.</p>
    <p>O diagnóstico usa resíduos de 2024 fora do ajuste e limiares robustos por pivô e índice. A avaliação climatológica usa CHIRPS Final com defasagem nominal. Cada grid meteorológico representa um contexto regional.</p>
    <p>Geometria ANA <code>${escape(data.source_hashes.cohort_sha256)}</code><br/>Protocolo de modelos <code>${escape(data.models.protocol_sha256)}</code></p>
    ${data.expanded_2025 ? `<p>Manifesto da série ampliada <code>${escape(data.expanded_2025.series_manifest_sha256)}</code><br/>Manifesto CHIRPS <code>${escape(data.expanded_2025.rain_manifest_sha256)}</code></p>` : ''}
    <p><a href="./lab/manifest.json" download>Manifesto de integridade</a> · <a href="./lab/data.json" download>Dados do laboratório</a></p>`;
  render();
  const initial = {...state, cycle04:renderCycle04.capture()};
  return {
    getSelection:() => ({region:'sao-marcos',pivot:state.pivot,month:reference().slice(0,7),index:state.target.split('_')[0]}),
    async open(area, selection) {
      if (selection?.pivot && shapes.has(selection.pivot)) {
        state.pivot = selection.pivot; state.size = '30'; state.mode = 'scene';
      }
      if (selection?.index) { state.target = `${selection.index}_median`; $('lab-index').value = state.target; }
      render();
      const opening = renderCycle04.open({area,pivot:state.pivot,target:state.target,month:selection?.month});
      $('lab-cycle04').scrollIntoView({block:'start',behavior:'instant'});
      await opening;
    },
    capture:() => ({...state,cycle04:renderCycle04.capture(),map:map?.getView()}),
    restore(saved = initial) {
      Object.assign(state,saved);
      $('lab-index').value = state.target;
      renderCycle04.restore(saved.cycle04);
      render();
      map?.setView(saved.map);
    },
  };
}
