import { renderExperimentSeries } from './charts.js';
import { loadCycle03 } from './cycle03-data.js';
import { createMap } from './map.js';
import { orbitalEvidence } from './cycle03-evidence.js';

const scenarios = {
  A_temporal: 'Temporal · pivôs conhecidos', B_unseen_pivot: 'Espacial · pivô inédito',
  C_unseen_cell: 'Espacial · célula CHIRPS inédita', D_unseen_cell_and_year: 'Espaço-temporal · célula e ano inéditos',
};
const methods = {
  harmonic: 'Ridge harmônica', rain: 'Ridge com chuva', temperature: 'Ridge com temperatura',
  agroclimatic: 'Ridge agroclimática', annual_persistence: 'Persistência anual', seasonal_median: 'Mediana sazonal', elastic_net:'Elastic Net',
};
const comparisons = { rain_ablation: 'Chuva antecedente', combined_ablation: 'Chuva e temperatura', references: 'Referências sazonais' };
const levels = { pooled: 'Agregado', pivot_id: 'Por pivô', weather_cell: 'Por célula CHIRPS', month: 'Por mês' };
const coverageLevels = { year: 'Ano', month: 'Mês', pivot_id: 'Pivô ANA', chirps_cell_id: 'Célula CHIRPS' };
const coverageNames = { year: 'por ano', month: 'por mês', pivot_id: 'por pivô', chirps_cell_id: 'por célula CHIRPS' };
const variables = { precip_lag2_mm: 'Chuva de M−2', precip_lag2_4_total_mm: 'Chuva de M−2 a M−4', temperature_lag6_c: 'Temperatura de M−6' };
const mapStates = {
  observed: {label:'Observação aceita', color:'#197a6a'},
  gap: {label:'Lacuna após processamento', color:'#c78440'},
  pending: {label:'Lote pendente ou parcial', color:'#a2a8ae'},
};
const residualLabels = { within_limits:'Dentro dos limites', experimental_outlier:'Desvio espectral experimental', quality_review:'Revisar qualidade',
  quality_unavailable:'Qualidade indisponível', abstain_calibration:'Abstenção de calibração', missing_observation:'Sem observação', model_unavailable:'Modelo indisponível' };
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const num = (value, decimals = 3) => Number.isFinite(value) ? value.toLocaleString('pt-BR', {minimumFractionDigits: decimals, maximumFractionDigits: decimals}) : '—';
const options = (labels, selected) => Object.entries(labels).map(([key, label]) =>
  `<option value="${escape(key)}" ${key === selected ? 'selected' : ''}>${escape(label)}</option>`).join('');
const td = value => `<td>${escape(value)}</td>`;

export function cycle03Panel(details, { download, csv, shapes, basin, cohorts }) {
  const body = details.querySelector('[data-cycle03-content]');
  const choice = { size: '20', coverageLevel: 'year', scenario: 'A_temporal', comparison: 'rain_ablation', level: 'pooled', method: 'harmonic', residualModel:'harmonic' };
  const images = new Map();
  let loading, map, version = 0, mapOpen = false;
  const territory = { month: '2025-07', pivot: null };

  async function display(pivot, target) {
    const revision = ++version;
    map?.destroy();
    map = null;
    if (!details.open) return;
    if (!loading) {
      body.textContent = 'Verificando as evidências do Ciclo 03…';
      loading = loadCycle03().catch(error => { loading = null; throw error; });
    }
    try {
      const { data, verified } = await loading;
      if (revision !== version || !details.open) return;
      const index = target === 'ndmi_median' ? 'NDMI' : 'NDVI';
      const evidence = data.coverage[choice.size];
      const model = data.development;
      const coverage = Object.entries(evidence.coverage[choice.coverageLevel]);
      const coverageName = coverageLevels[choice.coverageLevel];
      const available = model.metrics.filter(row => row.target === target && row.scenario === choice.scenario);
      const compareSet = Object.fromEntries(Object.entries(comparisons).filter(([name]) => available.some(row => row.comparison === name)));
      if (!Object.hasOwn(compareSet, choice.comparison)) choice.comparison = Object.keys(compareSet)[0] ?? 'rain_ablation';
      const methodSet = Object.fromEntries(Object.entries(methods).filter(([name]) => available.some(row => row.comparison === choice.comparison && row.method === name)));
      if (!Object.hasOwn(methodSet, choice.method)) choice.method = Object.keys(methodSet)[0] ?? 'harmonic';
      const rows = available.filter(row => row.comparison === choice.comparison && row.level === choice.level);
      const interval = rows.find(row => row.method === choice.method)?.paired_interval;
      const coefficients = model.standardized_coefficients.filter(row => row.target === target && row.scenario === choice.scenario && row.comparison === choice.comparison);
      const replay = data.replay_2025;
      const replayRows = replay?.metrics.filter(row => row.target === target && row.comparison === 'combined_ablation') ?? [];
      const elasticRows = data.elastic_net?.metrics.filter(row => row.target === target && row.scenario === choice.scenario) ?? [];
      const broader = data.development_30?.metrics.filter(row => row.target === target && row.scenario === choice.scenario && row.comparison === choice.comparison) ?? [];
      const expanded = data.expanded_residuals;
      function imageAsset(name) {
        if (!images.has(name)) images.set(name, verified(name).then(bytes => ({bytes, url:URL.createObjectURL(new Blob([bytes], {type:'image/png'}))}))
          .catch(error => { images.delete(name); throw error; }));
        return images.get(name);
      }
      const pair = data.spatial.cases.find(row => row.pivot_id === pivot);
      const panel = pair ? intrapivot(pair, index.toLowerCase()) : '<p class="lab-note">Pares verificados em ANA 8087, ANA 17373 e ANA 12910.</p>';
      body.innerHTML = `
        <div class="lab-toolbar"><label>Coorte da cobertura <select data-choice="size">${options({10:'10 pivôs',20:'20 pivôs',30:'30 pivôs'}, choice.size)}</select></label>
        <label>Detalhar cobertura <select data-choice="coverageLevel">${options(coverageLevels, choice.coverageLevel)}</select></label></div>
        <div class="table-scroll lab-coverage-scroll" tabindex="0"><table><caption>Cobertura histórica ${coverageNames[choice.coverageLevel]}</caption>
        <thead><tr><th>${coverageName}</th><th>Posições potenciais</th><th>Processadas</th><th>Com observação</th><th>Lacunas após processamento</th><th>Pares pivô–cena</th></tr></thead>
        <tbody>${coverage.map(([label, value]) => `<tr><th scope="row">${escape(label)}</th>${[value.potential, value.processed, value.observed, value.gaps, value.accepted_pivot_scene_pairs].map(td).join('')}</tr>`).join('')}</tbody></table></div>
        <div class="lab-actions"><button type="button" data-cycle03-coverage-export>CSV de cobertura</button></div>
        <details data-cycle03-territory ${mapOpen ? 'open' : ''}><summary>Mapa histórico por mês</summary><div data-cycle03-map-content></div></details>
        <h4>Experimentos de desenvolvimento · ${model.cohort_size} pivôs · ${index}</h4>
        <p class="lab-note">2022–2024 · ${model.eligible_weather_cells} células CHIRPS observadas · ${model.processed_development_pivot_months} de ${model.potential_development_pivot_months} posições processadas. Contrastes em meses comuns.</p>
        <div class="lab-toolbar"><label>Protocolo <select data-choice="scenario">${options(scenarios, choice.scenario)}</select></label>
        <label>Comparação <select data-choice="comparison">${options(compareSet, choice.comparison)}</select></label>
        <label>Agregação <select data-choice="level">${options(levels, choice.level)}</select></label>
        <label>Modelo da curva <select data-choice="method">${options(methodSet, choice.method)}</select></label></div>
        ${rows.length ? `<div class="table-scroll" tabindex="0"><table><caption>Métricas do desenvolvimento</caption>
        <thead><tr><th>Grupo</th><th>Método</th><th>Pivô-mês</th><th>MAE</th><th>RMSE</th><th>Viés</th><th>R²</th>${choice.level === 'pooled' ? '<th>MAE médio por pivô</th><th>MAE médio por célula</th>' : ''}</tr></thead>
        <tbody>${rows.map(row => `<tr><th scope="row">${escape(row.group === 'all' ? 'Conjunto' : row.group)}</th>${[methods[row.method], row.n, num(row.mae), num(row.rmse), num(row.bias_observed_minus_estimate), num(row.r2), ...(choice.level === 'pooled' ? [num(row.pivot_macro_mae), num(row.cell_macro_mae)] : [])].map(td).join('')}</tr>`).join('')}</tbody></table></div>` : '<p class="ac-empty">Este recorte não tem amostras comuns elegíveis.</p>'}
        ${interval ? `<p class="lab-note">${interval.interval ? `Intervalo exploratório da diferença de MAE frente à Ridge harmônica · ${num(interval.interval[0])} a ${num(interval.interval[1])}.` : 'Amostra insuficiente para o intervalo por blocos.'} ${interval.cells} células e ${interval.calendar_quarters} trimestres.</p>` : ''}
        <div class="chart" data-cycle03-series></div>
        <div class="lab-actions"><button type="button" data-cycle03-export ${rows.length ? '' : 'disabled'}>CSV de métricas</button>
        <a href="./lab/cycle03.json" download>Dados e proveniência do ciclo</a></div>
        ${coefficients.length ? `<details><summary>Coeficientes meteorológicos</summary>
        <p class="lab-note">Variação estimada do índice a cada desvio-padrão da variável no treinamento. Os coeficientes descrevem associações condicionais ao ajuste.</p>
        <div class="table-scroll" tabindex="0"><table><caption>Coeficientes padronizados nos ajustes</caption>
        <thead><tr><th>Método</th><th>Variável</th><th>Ajustes</th><th>Positivos</th><th>Mediana</th><th>P25</th><th>P75</th></tr></thead>
        <tbody>${coefficients.map(row => `<tr><th scope="row">${escape(methods[row.method])}</th>${[variables[row.variable] ?? row.variable, row.fits, row.positive, num(row.median), num(row.p25), num(row.p75)].map(td).join('')}</tr>`).join('')}</tbody></table></div></details>` : ''}
        ${replayRows.length ? `<details><summary>Reavaliação retrospectiva de 2025</summary>
        <p class="lab-note">Pivôs conhecidos · treino 2022–2024 · resultados de 2025 já explorados no Ciclo 02. A configuração deste ajuste foi registrada antes da reexecução.</p>
        <div class="table-scroll" tabindex="0"><table><caption>Ablação em meses comuns de 2025</caption>
        <thead><tr><th>Método</th><th>Pivô-mês</th><th>MAE</th><th>RMSE</th><th>MAE médio por pivô</th></tr></thead>
        <tbody>${replayRows.map(row => `<tr><th scope="row">${escape(methods[row.method])}</th>${[row.n, num(row.mae), num(row.rmse), num(row.pivot_macro_mae)].map(td).join('')}</tr>`).join('')}</tbody></table></div></details>` : ''}
        ${elasticRows.length ? modelSummary(`Regularização Elastic Net · ${data.elastic_net.cohort_size} pivôs`, elasticRows) : ''}
        ${broader.length && model.cohort_size !== 30 ? modelSummary('Métricas agregadas · 30 pivôs', broader) : ''}
        <details><summary>Sensibilidade dos resíduos de 2025</summary><p class="lab-note">Limites estimados com resíduos de 2024. O teste revisita 2025 e preserva as ${data.residual_sensitivity.preserved_flags} sinalizações anteriores.</p>
        <div class="table-scroll" tabindex="0"><table><caption>Cenários de sinalização espectral</caption>
        <thead><tr><th>Modelo</th><th>Multiplicador MAD</th><th>Diferença mínima</th><th>Desvios</th><th>Abstenções por calibração</th></tr></thead>
        <tbody>${data.residual_sensitivity.scenarios.map(row => `<tr><th scope="row">${row.model === 'harmonic_ridge' ? 'Ridge harmônica' : 'Ridge com chuva'}</th>${[num(row.mad_multiplier, 1), num(row.absolute_floor, 2), row.counts.experimental_outlier ?? 0, row.counts.abstain_calibration ?? 0].map(td).join('')}</tr>`).join('')}</tbody></table></div></details>
        ${expanded ? `<details data-cycle03-residual><summary>Resíduos do histórico ampliado · ANA ${escape(pivot)}</summary><div data-expanded-residual></div></details>` : ''}
        <h4>Distribuição intrapivô · ANA ${escape(pivot)}</h4>${panel}
        ${pair ? '<div class="lab-actions"><button type="button" data-orbit-evidence>Baixar ficha orbital</button><span role="status" data-orbit-evidence-status></span></div>' : ''}`;
      for (const input of body.querySelectorAll('select[data-choice]')) input.addEventListener('change', event => {
        choice[event.target.dataset.choice] = event.target.value;
        void display(pivot, target).then(() => body.querySelector(`[data-choice="${event.target.dataset.choice}"]`)?.focus());
      });
      const series = model.predictions.filter(row => row.pivot_id === pivot && row.target === target &&
        row.scenario === choice.scenario && row.comparison === choice.comparison && Number.isFinite(row[choice.method]));
      renderExperimentSeries(body.querySelector('[data-cycle03-series]'), series.map(row => ({month: row.month, observed: row.observed, predicted: row[choice.method]})), index);
      body.querySelector('[data-cycle03-export]').addEventListener('click', () => {
        download('aquaclima-ciclo03-metricas.csv', csv(rows.map(row => ({...row, protocol: model.protocol,
          cohort_size: model.cohort_size, paired_interval: JSON.stringify(row.paired_interval ?? null)}))), 'text/csv;charset=utf-8');
      });
      body.querySelector('[data-cycle03-coverage-export]').addEventListener('click', () => {
        download('aquaclima-ciclo03-cobertura.csv', csv(coverage.map(([group, {states, ...facts}]) => ({
          cohort_size: choice.size, level: choice.coverageLevel, group, ...facts, states: JSON.stringify(states),
        }))), 'text/csv;charset=utf-8');
      });
      const spatial = body.querySelector('[data-cycle03-territory]');
      function drawMap() {
        if (!map) map = historicalMap(spatial.querySelector('[data-cycle03-map-content]'), data.history, cohorts[choice.size],
          territory, pivot, shapes, basin, download);
      }
      if (mapOpen) drawMap();
      spatial.addEventListener('toggle', () => {
        if (!spatial.isConnected || !details.open) return;
        mapOpen = spatial.open;
        if (mapOpen) drawMap();
      });
      const grid = body.querySelector('[data-expanded-residual]');
      if (grid) {
        function drawResiduals() {
          const residualRows = expanded.rows.filter(row => row.pivot_id === pivot && row.target === target && row.model === choice.residualModel);
          residualPanel(grid, residualRows, expanded, choice.residualModel, model => {
            choice.residualModel = model;
            drawResiduals();
            grid.querySelector('select').focus();
          }, () => download(`aquaclima-residuos-2025-ana-${pivot}-${index.toLowerCase()}.csv`, csv(residualRows), 'text/csv;charset=utf-8'));
        }
        drawResiduals();
      }
      body.querySelector('[data-orbit-evidence]')?.addEventListener('click', async event => {
        const button = event.currentTarget;
        const status = body.querySelector('[data-orbit-evidence-status]');
        button.disabled = true;
        status.textContent = 'Verificando a ficha…';
        try {
          const html = await orbitalEvidence({pair, index:index.toLowerCase(), history:data.history, residuals:expanded, model:choice.residualModel, image:imageAsset});
          download(`aquaclima-ana-${pivot}-${pair.scenes[0].date}-${pair.scenes[1].date}.html`, html, 'text/html;charset=utf-8');
          status.textContent = 'Ficha pronta.';
        } catch (error) { status.textContent = error.message; }
        finally { button.disabled = false; }
      });
      body.querySelector('[data-cycle03-rgb]')?.addEventListener('toggle', async event => {
        if (!event.target.open) return;
        const state = event.target.querySelector('[role="status"]');
        try {
          for (const [i, meta] of pair.rgb.entries()) {
            const {url} = await imageAsset(meta.asset);
            event.target.querySelectorAll('img')[i].src = url;
          }
          state.textContent = 'B04, B03 e B02 · mesma escala de reflectância e gama nos dois recortes.';
        } catch (error) { state.textContent = error.message; }
      });
      const layers = body.querySelector('[data-expanded-orbit]');
      if (layers) wireLayers(layers, pair, imageAsset);
    } catch (error) { if (revision === version) body.textContent = error.message; }
  }
  return display;
}

function modelSummary(title, rows) {
  return `<details><summary>${escape(title)}</summary><div class="table-scroll" tabindex="0"><table><caption>${escape(title)}</caption>
    <thead><tr><th>Método</th><th>Pivô-mês</th><th>MAE</th><th>RMSE</th><th>MAE médio por célula</th></tr></thead><tbody>
    ${rows.map(row => `<tr><th scope="row">${escape(methods[row.method])}</th>${[row.n,num(row.mae),num(row.rmse),num(row.cell_macro_mae)].map(td).join('')}</tr>`).join('')}</tbody></table></div></details>`;
}

function residualPanel(panel, rows, report, model, select, exportRows) {
  panel.innerHTML = `<p class="lab-note">Reavaliação de 2025 em ${report.size} pivôs. Limites por pivô e índice estimados com resíduos de 2024 fora do ajuste. ${report.paired_support} posições-índice elegíveis nos dois modelos.</p>
    <div class="lab-toolbar"><label>Modelo do resíduo <select>${options({harmonic:methods.harmonic,rain:methods.rain}, model)}</select></label></div>
    <div class="table-scroll" tabindex="0"><table><caption>Estimativas, resíduos e qualidade</caption>
    <thead><tr><th>Mês</th><th>Observado</th><th>Estimado</th><th>Resíduo</th><th>Limites</th><th>Pixels válidos</th><th>Resultado</th><th>Prioridade</th></tr></thead><tbody>
    ${rows.map(row => `<tr><th scope="row">${escape(row.month)}</th>${[num(row.observed),num(row.predicted),num(row.residual),`${num(row.lower)} a ${num(row.upper)}`,
       Number.isFinite(row.valid_pixel_pct_min) ? `${num(row.valid_pixel_pct_min,1)}%` : '—', residualLabels[row.status],num(row.priority,0)].map(td).join('')}</tr>`).join('')}</tbody></table></div>
    <div class="lab-actions"><button type="button">CSV dos resíduos do pivô</button></div>`;
  panel.querySelector('select').addEventListener('change', event => select(event.target.value));
  panel.querySelector('button').addEventListener('click', exportRows);
}

function wireLayers(panel, pair, image) {
  const control = panel.querySelector('select');
  const slider = panel.querySelector('input');
  const pics = [...panel.querySelectorAll('img')];
  const difference = pics[2].closest('figure');
  const status = panel.querySelector('[role="status"]');
  let sequence = 0;
  function clip() { pics[1].style.clipPath = `inset(0 0 0 ${slider.value}%)`; }
  async function render() {
    const request = ++sequence;
    if (!panel.open) return;
    const product = pair.products[control.value];
    const label = control.selectedOptions[0].textContent;
    status.textContent = 'Verificando as camadas…';
    pics.forEach(item => item.removeAttribute('src'));
    difference.hidden = !product.difference;
    try {
      const files = [product.first, product.second, product.difference].filter(Boolean);
      const available = await Promise.all(files.map(image));
      if (request !== sequence || !panel.open) return;
      available.forEach(({url}, i) => {
        pics[i].src = url;
        pics[i].alt = i < 2 ? `${label}, ANA ${pair.pivot_id}, ${pair.scenes[i].date}` : `Diferença de ${label} nas datas verificadas`;
      });
      status.textContent = product.difference ? 'Índice de −1 a +1. Diferença de −0,40 a +0,40 em pixels válidos em ambas as datas.'
        : 'B11, B08 e B04, com escala comum de reflectância de 0 a 0,55.';
      clip();
    } catch (error) { if (request === sequence) status.textContent = error.message; }
  }
  panel.addEventListener('toggle', render);
  control.addEventListener('change', render);
  slider.addEventListener('input', clip);
}

function historicalMap(panel, history, ids, state, activePivot, shapes, basin, download) {
  const byKey = new Map(history.positions.map(row => [`${row.pivot_id}/${row.month}`, row]));
  const features = ids.map(id => shapes.get(id));
  if (features.some(feature => !feature)) throw new Error('Geometrias da cobertura histórica indisponíveis.');
  if (!ids.includes(state.pivot)) state.pivot = ids.includes(activePivot) ? activePivot : ids[0];
  const periods = Object.fromEntries([...new Set(history.positions.map(row => row.month))].sort().map(month => [month, month]));
  panel.innerHTML = `<div class="lab-toolbar"><label>Mês da cobertura <select data-hist-month>${options(periods, state.month)}</select></label>
    <label>Pivô no histórico <select data-hist-pivot>${options(Object.fromEntries(ids.map(id => [id, `ANA ${id}`])), state.pivot)}</select></label></div>
    <div class="lab-map-layout"><div><div class="lab-historical-map"></div><div class="lab-legend" aria-label="Legenda de cobertura histórica">
    ${Object.values(mapStates).map(item => `<span><i style="background:${item.color}"></i>${item.label}</span>`).join('')}</div></div>
    <div class="lab-pivot"><div data-hist-facts aria-live="polite"></div><div class="lab-actions"><button type="button" data-hist-export>GeoJSON do mês</button></div></div></div>`;
  const pivotControl = panel.querySelector('[data-hist-pivot]');
  const source = id => byKey.get(`${id}/${state.month}`);
  function classification(row) {
    if (!['complete','frozen'].includes(row.acquisition_state)) return 'pending';
    return row.monthly_status === 'ok' ? 'observed' : 'gap';
  }
  function info(id) {
    state.pivot = id;
    pivotControl.value = id;
    const row = source(id);
    panel.querySelector('[data-hist-facts]').innerHTML = `<h4>ANA ${escape(id)} · ${escape(row.month)}</h4>
      <p>${mapStates[classification(row)].label}</p>
      <dl><div><dt>NDVI</dt><dd>${num(row.ndvi_median)}</dd></div><div><dt>NDMI</dt><dd>${num(row.ndmi_median)}</dd></div>
      <div><dt>Chuva CHIRPS Final</dt><dd>${num(row.precip_mm, 1)} mm</dd></div>
      <div><dt>Cenas aceitas</dt><dd>${row.n_accepted_scenes}</dd></div>
      <div><dt>Pixels válidos · mínimo</dt><dd>${row.valid_pixel_pct_min === null ? '—' : `${num(row.valid_pixel_pct_min, 1)}%`}</dd></div></dl>
      <p class="lab-note">Célula CHIRPS ${escape(row.chirps_cell_id)} · estimativa regional de 0,05°.</p>`;
  }
  const map = createMap(panel.querySelector('.lab-historical-map'), {type:'FeatureCollection', features}, info, {
    title:'São Marcos', subtitle:'Cobertura observacional mensal', minZoom:7, labelMinZoom:12,
    symbolBelowZoom:12, contextGeometry:basin,
    ariaLabel:'Mapa de cobertura histórica dos pivôs ANA. Use Tab e Enter para selecionar.',
    polygonStyle: id => ({color:'#365957', fillColor:mapStates[classification(source(id))].color, fillOpacity:.8}),
  });
  function refresh() { map.refreshStyles(); map.select(state.pivot); info(state.pivot); }
  panel.querySelector('[data-hist-month]').addEventListener('change', event => { state.month = event.target.value; refresh(); });
  pivotControl.addEventListener('change', event => { state.pivot = event.target.value; refresh(); });
  panel.querySelector('[data-hist-export]').addEventListener('click', () => {
    const output = features.map(feature => ({...feature, properties:{...feature.properties, ...source(String(feature.properties.pivot_id)),
      history_sha256: history.monthly_sha256}}));
    download(`aquaclima-ciclo03-${state.month}.geojson`, JSON.stringify({type:'FeatureCollection', features:output}), 'application/geo+json');
  });
  refresh();
  return map;
}

function intrapivot(pair, index) {
  const record = pair.indices[index];
  const change = record.changes[1];
  const counts = record.difference.histogram.counts;
  const largest = Math.max(1, ...counts);
  return `<p class="lab-note">${pair.comparable_pixels} pixels válidos nas duas datas · ${num(pair.comparable_area_ha, 2)} ha comparáveis · ${num(pair.comparable_fraction * 100, 1)}% do pivô rasterizado.</p>
    <div class="table-scroll" tabindex="0"><table><caption>${escape(index.toUpperCase())} nos pixels comparáveis</caption>
    <thead><tr><th>Data</th><th>P10</th><th>P25</th><th>P50</th><th>P75</th><th>P90</th><th>Intervalo interquartil</th><th>MAD</th></tr></thead>
    <tbody>${record.common_dates.map((stats, i) => `<tr><th scope="row">${escape(pair.scenes[i].date)}</th>${[...Object.values(stats.percentiles), stats.iqr, stats.mad].map(n => td(num(n))).join('')}</tr>`).join('')}</tbody></table></div>
    <p class="lab-note">Mudança de ${escape(index.toUpperCase())} a partir de 0,15 em magnitude · ${num(change.changed_area_ha, 2)} ha · ${num(change.changed_fraction * 100, 1)}% da área comparável. ${change.decrease_pixels} pixels com redução e ${change.increase_pixels} com aumento.</p>
    <figure class="lab-delta-histogram"><div role="img" aria-label="Histograma da diferença espectral em 40 intervalos de −2 a +2">
    ${counts.map((count, i) => `<span style="height:${100 * count / largest}%" title="${num(record.difference.histogram.edges[i], 1)} a ${num(record.difference.histogram.edges[i + 1], 1)} · ${count} pixels"></span>`).join('')}</div>
    <p class="lab-histogram-ticks" aria-hidden="true"><span>−2</span><span>−1</span><span>0</span><span>+1</span><span>+2</span></p>
    <figcaption>Distribuição de diferenças · data final menos inicial</figcaption></figure>
    <details data-cycle03-rgb><summary>Imagens RGB lado a lado</summary><p class="lab-note" role="status">Verificando imagens…</p>
    <div class="lab-orbit-grid">${pair.scenes.map(scene => `<figure><div class="lab-swipe"><img alt="RGB, pivô ANA ${escape(pair.pivot_id)}, ${escape(scene.date)}"/></div>
    <figcaption>${escape(scene.date)} · ${escape(scene.scene_id)} · 20 m</figcaption></figure>`).join('')}</div></details>
    ${pair.products ? `<details data-expanded-orbit><summary>Camadas e diferença orbital</summary><div class="lab-toolbar"><label>Camada da comparação
      <select>${options({ndvi:'NDVI',ndmi:'NDMI',false_colour:'Falsa cor'}, index)}</select></label></div><p class="lab-note" role="status"></p>
      <div class="lab-orbit-grid"><figure><div class="lab-swipe"><img alt=""><img alt=""></div>
      <label class="lab-swipe-control">Divisão entre datas <input type="range" min="0" max="100" value="50"></label>
      <figcaption>${escape(pair.scenes[0].date)} e ${escape(pair.scenes[1].date)} · 20 m</figcaption></figure>
      <figure hidden><div class="lab-swipe"><img alt=""></div><figcaption>Diferença · data final menos inicial</figcaption></figure></div></details>` : ''}`;
}
