import { renderExperimentSeries, renderSeries } from './charts.js';
import { orbitalEvidence, orbitalClipping } from './cycle03-evidence.js';
import { currentCycle04 } from './cycle04-data.js';
import { currentCycle05 } from './cycle05-data.js';
import { createMap } from './map.js';
import { evidenceReopening } from './evidence-report.js';

const areas = {coverage:'Cobertura', models:'Modelos', anomalies:'Anomalias', observatory:'Observatório', orbital:'Centro orbital',
  radar:'Sentinel-1', regional:'Guadalupe'};
const methods = {harmonic:'Ridge harmônica', rain:'Ridge com chuva', temperature:'Ridge com temperatura', agroclimatic:'Ridge agroclimática',
  elastic_net:'Elastic Net', random_forest:'Random Forest', hist_gradient_boosting:'Hist. Gradient Boosting',
  seasonal_median:'Mediana sazonal', annual_persistence:'Persistência anual'};
const scenarios = {A_temporal:'A · Pivôs conhecidos', B_unseen_pivot:'B · Pivô inédito', C_unseen_cell:'C · Célula CHIRPS inédita',
  D_unseen_cell_and_year:'D · Célula e ano inéditos'};
const comparisons = {linear:'Ablação e regularização', nonlinear:'Modelos lineares e árvores', simple_references:'Referências sazonais'};
const groups = {pooled:'Agregado', pivot_id:'Pivô', weather_cell:'Célula CHIRPS', month:'Mês'};
const climateFeatures = {precip_lag2_mm:'Chuva de M−2',precip_lag2_4_total_mm:'Chuva de M−2 a M−4',temperature_lag6_c:'Temperatura de M−6'};
const agreements = {both_same_direction:'Concordantes', both_opposite_directions:'Sentidos opostos', harmonic_only:'Apenas harmônica',
  rain_only:'Apenas chuva', abstained:'Abstenção', within_limits:'Dentro dos limites', not_in_model_evaluation:'Sem avaliação'};
const states = {ok:'Aceita', no_accepted_observation:'Lacuna após processamento', pending_validation:'Validação pendente',
  complete:'Completo', partial:'Parcial', catalog_only:'Só catálogo', not_queried:'Sem consulta',within_limits:'Dentro dos limites',
  experimental_outlier:'Desvio experimental',quality_review:'Qualidade abaixo do corte',quality_unavailable:'Qualidade ausente',
  abstain_calibration:'Calibração insuficiente ou instável',missing_observation:'Observação ausente',model_unavailable:'Sem estimativa',
  insufficient_calendar_months:'Meses insuficientes',zero_or_unstable_mad:'MAD nulo ou instável',unstable_under_month_omission:'Instável à omissão de mês',
  exploratory_eligible:'Elegível no experimento'};
const orbitalLayers = {ndvi:'NDVI', ndmi:'NDMI', rgb:'RGB', false_colour:'Falsa cor'};
const orbitalModes = {swipe:'Controle deslizante',side:'Lado a lado'};
const orbitalScales = {ndvi:['#8e0152','#f7f7f7','#276419'], ndmi:['#543005','#f7f7f7','#003c30'], difference:['#7f3b08','#f7f7f7','#2d004b']};
const shareable = new Set(['anomalies','observatory','orbital','radar']);
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const n = (value, digits = 3) => Number.isFinite(value) ? value.toLocaleString('pt-BR', {maximumFractionDigits:digits}) : '—';
const idx = index => index === 'ndmi_median' ? 'NDMI' : 'NDVI';
const options = (values, selected) => Object.entries(values).map(([key, label]) =>
  `<option value="${escape(key)}"${selected === key ? ' selected' : ''}>${escape(label)}</option>`).join('');
const select = (key, label, values, selected) => `<label>${escape(label)}<select aria-label="${escape(label)}" data-c04-key="${key}">${options(values, selected)}</select></label>`;
const toolbar = (...controls) => `<div class="lab-toolbar">${controls.join('')}</div>`;
const exportBtn = (file, label) => `<button type="button" data-c04-download="${file}">${escape(label)}</button>`;
const actions = (...buttons) => `<div class="lab-actions">${buttons.join('')}</div>`;
const note = value => `<p class="lab-note">${escape(value)}</p>`;
const inCommon = row => ['both_same_direction', 'both_opposite_directions', 'harmonic_only', 'rain_only'].includes(row.agreement);
const spectralLegend = (scale, low, high) => `<div class="cycle04-scale" aria-label="Escala de ${low} a ${high}">
  <i aria-hidden="true" style="background:linear-gradient(to right,${orbitalScales[scale].join(',')})"></i><span>${low}</span><span>0</span><span>${high}</span></div>`;

function table(caption, headers, rows) {
  return `<div class="table-scroll" tabindex="0"><table><caption>${escape(caption)}</caption><thead><tr>${headers.map(name =>
    `<th scope="col">${escape(name)}</th>`).join('')}</tr></thead><tbody>${rows.map(([first, ...rest]) =>
    `<tr><th scope="row">${escape(first)}</th>${rest.map(value => `<td>${escape(value)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

function outcomes(rows) {
  return table('Métricas em observações comuns', ['Grupo', 'Modelo', 'N', 'MAE', 'RMSE', 'Viés', 'Med. |erro|', 'MAE por pivô', 'MAE por célula'],
    rows.map(row => [row.group === 'all' ? 'Conjunto' : row.group, methods[row.method], row.n, n(row.mae), n(row.rmse),
      n(row.bias_observed_minus_estimate), n(row.median_absolute_error), n(row.pivot_macro_mae), n(row.cell_macro_mae)]));
}

export function cycle04Panel(details, {download, csv, shapes, basin, selectTerritory, initialSearch = location.search}) {
  const body = details.querySelector('[data-cycle04-content]');
  const query = new URLSearchParams(initialSearch);
  const linkedArea = query.get('lab04_area');
  const linkedMonth = query.get('lab04_month');
  const linkedLayer = query.get('lab04_layer');
  const linkedSplit = query.get('lab04_split');
  const linkedRevision = query.get('lab04_revision');
  const linkedInventory = query.get('lab04_inventory');
  const linkedViews = query.get('lab04_views');
  const linkedPivot = query.get('lab_pivot');
  const linkedMode = query.get('lab04_mode');
  const linkedExtent = query.get('lab04_extent');
  const hasLink = [...query.keys()].some(key => key.startsWith('lab04_'));
  const validMonth = value => /^2025-(0[1-9]|1[0-2])$/.test(value);
  const validSplit = value => /^(?:\d|[1-9]\d|100)$/.test(value);
  const orbitalParams = [linkedLayer,linkedSplit,linkedMode,linkedExtent,linkedViews];
  const incompatibleFields = linkedArea === 'anomalies' ? !validMonth(linkedMonth) || orbitalParams.some(value => value !== null) :
    linkedMonth !== null || (linkedArea !== 'orbital' && orbitalParams.some(value => value !== null));
  const missingControls = linkedArea === 'orbital' && linkedInventory !== null && orbitalParams.slice(0,4).some(value => value === null);
  const invalidLink = hasLink && (!shareable.has(linkedArea) || !shapes.has(linkedPivot) ||
    !/^[a-f0-9]{64}$/.test(linkedRevision) || !/^(ndvi|ndmi)$/.test(query.get('lab_index')) ||
    query.get('lab_period') !== 'scene' || query.get('lab_cohort') !== '30' || incompatibleFields || missingControls ||
    (linkedInventory !== null && !/^[a-f0-9]{64}$/.test(linkedInventory)) ||
    (linkedViews !== null && (!/^[a-f0-9]{64}$/.test(linkedViews) || linkedArea !== 'orbital')) ||
    (linkedMonth !== null && !validMonth(linkedMonth)) || (linkedLayer !== null && !Object.hasOwn(orbitalLayers,linkedLayer)) ||
    (linkedSplit !== null && !validSplit(linkedSplit)) || (linkedMode !== null && !Object.hasOwn(orbitalModes,linkedMode)) ||
    (linkedExtent !== null && !/^(fixed|extended)$/.test(linkedExtent)) ||
    [...query.keys()].some(key => (key.startsWith('lab04_') || key === 'lab_pivot' || key === 'lab_index') && query.getAll(key).length !== 1));
  const selected = {area:shareable.has(linkedArea) ? linkedArea : 'coverage', stage:'development', scenario:'A_temporal',
    comparison:'nonlinear', level:'pooled', method:'harmonic', anomalyMonth:validMonth(linkedMonth) ? linkedMonth : '',
    orbitalLayer:Object.hasOwn(orbitalLayers,linkedLayer) ? linkedLayer : 'ndvi',
    orbitalMode:linkedMode === 'side' ? 'side' : 'swipe', orbitalExtent:linkedExtent === 'extended' ? 'extended' : 'fixed',
    slider:validSplit(linkedSplit) ? Number(linkedSplit) : 50, historyOpen:false};
  const images = new Map();
  let leaf, revision = 0, checkSharedEdition = hasLink;
  let revealLinkedArea = hasLink;
  if (revealLinkedArea) details.open = true;

  async function display(pivot, target, focus) {
    const rendering = ++revision;
    leaf?.destroy();
    leaf = null;
    if (!details.open) return;
    try {
      if (!body.firstElementChild) body.innerHTML = '<p role="status">Verificando o acervo do Ciclo 04…</p>';
      const {data, json, verified, inventory, revision:scientificRevision} = await currentCycle04();
      const presentation = selected.area === 'orbital' && pivot === data.orbital.pivot_id ? await currentCycle05() : null;
      if (rendering !== revision || !details.open) return;
      const differentViews = linkedViews !== null && linkedViews !== presentation?.inventory;
      const missingInventory = linkedInventory === null || (presentation !== null && linkedViews === null);
      if (checkSharedEdition && (invalidLink || linkedRevision !== scientificRevision || linkedInventory !== inventory || differentViews || missingInventory)) {
        const current = new URL(location.href);
        for (const key of [...current.searchParams.keys()]) if (key.startsWith('lab04_')) current.searchParams.delete(key);
        const area = shareable.has(selected.area) ? selected.area : 'observatory';
        current.searchParams.set('lab04_area',area);
        current.searchParams.set('lab_pivot',pivot);
        current.searchParams.set('lab_index',target.split('_')[0]);
        current.searchParams.set('lab_period','scene');
        current.searchParams.set('lab_cohort','30');
        current.searchParams.set('lab04_revision',scientificRevision);
        current.searchParams.set('lab04_inventory',inventory);
        if (presentation) current.searchParams.set('lab04_views',presentation.inventory);
        if (area === 'anomalies') current.searchParams.set('lab04_month',selected.anomalyMonth || '2025-01');
        if (area === 'orbital') for (const [key,value] of Object.entries({layer:selected.orbitalLayer,split:selected.slider,mode:selected.orbitalMode,extent:selected.orbitalExtent})) current.searchParams.set(`lab04_${key}`,value);
        const reason = invalidLink ? 'O link contém parâmetros inválidos ou incompletos.' : missingInventory ?
          'O link não identifica todos os inventários desta investigação.' : 'Este link aponta para outra edição científica do laboratório.';
        body.innerHTML = `<p role="alert">${reason}</p><a href="${escape(current.href)}">Abrir o recorte na edição disponível</a>`;
        return;
      }
      const modelFiles = data.experiments[selected.stage].files;
      let model = null;
      if (selected.area === 'models') {
        if (!Object.hasOwn(modelFiles, selected.scenario)) selected.scenario = Object.keys(modelFiles)[0];
        model = await json(modelFiles[selected.scenario]);
      }
      const tableName = {anomalies:'anomalies.json', observatory:'observatory.json', radar:'radar.json', regional:'models-replay.json'}[selected.area];
      const rows = tableName ? await json(tableName) : null;
      if (rendering !== revision || !details.open) return;
      const currentPivot = id => `ANA ${id}`;
      function viewURL() {
        const url = new URL(location.pathname,location.origin);
        url.hash = 'laboratorio';
        for (const key of ['lab04_month','lab04_layer','lab04_split']) url.searchParams.delete(key);
        const values = {lab_period:'scene',lab_cohort:'30',lab_pivot:pivot,lab_index:target.split('_')[0],
          lab04_area:selected.area,lab04_revision:scientificRevision,lab04_inventory:inventory};
        if (selected.area === 'anomalies') values.lab04_month = selected.anomalyMonth;
        if (selected.area === 'orbital') {
          if (presentation) values.lab04_views = presentation.inventory;
          values.lab04_layer = selected.orbitalLayer;
          values.lab04_split = selected.slider;
          values.lab04_mode = selected.orbitalMode;
          values.lab04_extent = selected.orbitalExtent;
        }
        for (const [key,value] of Object.entries(values)) url.searchParams.set(key,value);
        return url.href;
      }
      const header = `<div class="cycle04-nav" aria-label="Áreas do Ciclo 04">${Object.entries(areas).filter(([key]) => key !== 'regional' || data.regional)
        .map(([key, label]) => `<button type="button" data-c04-area="${key}" aria-pressed="${selected.area === key}">${escape(label)}</button>`).join('')}</div>
        <p class="cycle04-selection">${escape(currentPivot(pivot))} <span>· ${selected.area === 'orbital' ? orbitalLayers[selected.orbitalLayer] : idx(target)}</span></p>`;
      const mount = (title, block) => {
        const share = shareable.has(selected.area) ? `<a class="cycle04-share" data-c04-share href="${escape(viewURL())}">Link deste recorte</a>` : '';
        body.innerHTML = `${header}${share}<section aria-labelledby="lab-c04-title"><h3 id="lab-c04-title">${title}</h3>${block}</section><p aria-live="polite" class="lab-note" data-c04-status></p>`;
        if (revealLinkedArea) {
          revealLinkedArea = false;
          if (location.hash === '#laboratorio') details.scrollIntoView({block:'start',behavior:'instant'});
        }
      };
      const update = key => display(pivot, target, key);
      const byPivot = (id = pivot) => rows?.filter(row => row.pivot_id === id) ?? [];

      if (selected.area === 'coverage') {
        const {cycle03, cycle04} = data.coverage;
        const years = Object.keys(cycle04.year);
        mount('Recuperação do histórico', `<dl class="cycle04-summary"><div><dt>Observadas</dt><dd>${n(cycle04.totals.observed,0)} de ${n(cycle04.totals.potential,0)}</dd></div>
          <div><dt>Recuperadas em 2022</dt><dd>${n(data.recovery.new_positions,0)}</dd></div><div><dt>Células CHIRPS</dt><dd>${Object.keys(cycle04.cells).length}</dd></div></dl>
          ${table('Cobertura antes e depois da recuperação', ['Ano','Possíveis','Ciclo 03','Ciclo 04','Pares pivô–cena'], years.map(year =>
            [year, cycle04.year[year].potential, cycle03.year[year].observed, cycle04.year[year].observed, cycle04.year[year].accepted_pivot_scene_pairs]))}
          ${note(`${data.recovery.attempted_positions} de ${data.recovery.candidate_positions} posições candidatas com recibo. Cenas Sentinel-2 L2A, tile 23KKA e PB 05.10. As posições observadas no Ciclo 03 foram preservadas.`)}
          ${actions(exportBtn('history.csv','CSV da série histórica'),`<button type="button" data-c04-focus-pivot="${escape(data.orbital.pivot_id)}" data-c04-destination="observatory">Explorar o caso ANA ${escape(data.orbital.pivot_id)}</button>`)}
          ${cycle04.cohorts ? table('Cobertura por coorte cumulativa', ['Pivôs','Possíveis','Observadas','Pares pivô–cena'],
            Object.entries(cycle04.cohorts).map(([size,row]) => [size,row.potential,row.observed,row.accepted_pivot_scene_pairs])) : ''}
          <details data-c04-history ${selected.historyOpen ? 'open' : ''}><summary>Série histórica · ${escape(currentPivot(pivot))}</summary>
            <div class="chart" data-c04-history-chart></div></details>
          <details><summary>Cobertura por célula CHIRPS</summary>${table('Grade CHIRPS de 0,05°', ['Centro da célula','Possíveis','Observadas','Lacunas'],
            Object.entries(cycle04.cells).map(([name,row]) => [name,row.potential,row.observed,row.gaps]))}</details>`);
        const historyPanel = body.querySelector('[data-c04-history]');
        const showHistory = async () => {
          selected.historyOpen = historyPanel.open;
          if (!historyPanel.open) return;
          const chart = historyPanel.querySelector('[data-c04-history-chart]');
          try {
            const history = await json('history.json');
            if (historyPanel.open && rendering === revision) renderSeries(chart,history.filter(row => row.pivot_id === pivot),target);
          } catch (error) { chart.textContent = error.message; }
        };
        historyPanel.addEventListener('toggle',() => void showHistory());
        if (historyPanel.open) void showHistory();
      } else if (selected.area === 'models') {
        const pool = model.metrics.filter(row => row.target === target);
        const available = (dictionary, field, source) => Object.fromEntries(Object.entries(dictionary).filter(([key]) => source.some(row => row[field] === key)));
        const list = Object.fromEntries(Object.entries(scenarios).filter(([name]) => Object.hasOwn(modelFiles,name)));
        const eligible = pool.filter(row => row.scenario === selected.scenario);
        const contrasts = available(comparisons,'comparison',eligible);
        if (!Object.hasOwn(contrasts,selected.comparison)) selected.comparison = Object.keys(contrasts)[0];
        const paired = eligible.filter(row => row.comparison === selected.comparison);
        const variants = available(methods,'method',paired);
        if (!Object.hasOwn(variants,selected.method)) selected.method = Object.keys(variants)[0];
        const shown = paired.filter(row => row.level === selected.level);
        const detailsTable = model.predictions.filter(row => row.pivot_id === pivot && row.target === target &&
          row.scenario === selected.scenario && row.comparison === selected.comparison).sort((a,b) => a.month.localeCompare(b.month));
        const audit = model.folds.filter(row => row.scenario === selected.scenario && row.target === target);
        const eligibleFolds = audit.filter(row => row.state === 'fitted').length;
        const pooled = paired.find(row => row.level === 'pooled' && row.method === selected.method);
        const predictors = data.experiments[selected.stage].features_by_model?.[selected.method] ?? [];
        const example = audit.find(row => row.coefficients?.[selected.method]);
        const comparisonRows = paired.filter(row => row.level === 'pooled').sort((a,b) => a.mae-b.mae);
        const max = Math.max(...comparisonRows.map(row => row.mae));
        const residuals = detailsTable.filter(row => Number.isFinite(row[selected.method]) && Number.isFinite(row.observed)).map(row => row.observed-row[selected.method]);
        const edges = [-.5,-.25,-.1,0,.1,.25,.5];
        const buckets = Array(edges.length+1).fill(0);
        for (const error of residuals) {
          const bin = edges.findIndex(edge => error < edge);
          buckets[bin < 0 ? edges.length : bin] += 1;
        }
        const binLabels = ['< −0,5','−0,5 a −0,25','−0,25 a −0,1','−0,1 a 0','0 a 0,1','0,1 a 0,25','0,25 a 0,5','≥ 0,5'];
        mount(`Experimentos · ${idx(target)}`, `${note(data.experiments[selected.stage].evaluation_scope)}${toolbar(
          select('stage','Edição',{development:'Desenvolvimento 2022–2024',replay:'Reavaliação retrospectiva 2025'},selected.stage),
          select('scenario','Protocolo',list,selected.scenario),select('comparison','Comparação',contrasts,selected.comparison),
          select('level','Agregação',groups,selected.level),select('method','Modelo da curva',variants,selected.method))}
          <details class="c04-model-bars" open><summary>MAE no suporte comum deste contraste</summary><p>${comparisonRows[0]?.n ?? 0} posições comuns · ${idx(target)}</p>
          ${comparisonRows.map(row => `<div><span>${escape(methods[row.method])}</span><meter min="0" max="${max}" value="${row.mae}" aria-label="MAE de ${escape(methods[row.method])}"></meter><strong>${n(row.mae,4)}</strong></div>`).join('')}
          </details>${outcomes(shown)}${note(`${eligibleFolds} de ${audit.length} partições ajustadas. Aquisições Sentinel-2 em comum foram removidas do treino. Anos e células são separados conforme o protocolo.`)}
          ${pooled ? note(`Resíduo P10 a P90 de ${n(pooled.error_p10)} a ${n(pooled.error_p90)}. Ganho em MAE frente à Ridge harmônica de ${n(pooled.gain_vs_harmonic == null ? null : pooled.gain_vs_harmonic * 100,1)}%.`) : ''}
          ${example && predictors.length ? `<details><summary>Coeficientes do ajuste · ${escape(example.fold)}</summary>
            ${note('Variação estimada por desvio-padrão da característica no treino da partição.')}
            ${table('Coeficientes das variáveis climáticas',['Variável','Coeficiente'],predictors.map((name,i) => [climateFeatures[name],n(example.coefficients[selected.method][5+i])]))}</details>` : ''}
          <h4>${currentPivot(pivot)} · observado e estimado</h4><div class="chart" data-c04-chart></div>
          ${residuals.length ? `<details><summary>Distribuição de resíduos do pivô · ${residuals.length} posições</summary>${table('Frequência do resíduo observado menos estimado',['Faixa adimensional','Posições'],buckets.map((count,i) => [binLabels[i],count]))}</details>` : ''}
          ${actions('<button type="button" data-c04-metrics>CSV do contraste</button>')}`);
        renderExperimentSeries(body.querySelector('[data-c04-chart]'), detailsTable.map(row => ({month:row.month, observed:row.observed,
          predicted:row[selected.method]})), idx(target));
        body.querySelector('[data-c04-metrics]').addEventListener('click', () => download('aquaclima-ciclo04-metricas.csv',
          csv(shown.map(row => ({...row, paired_interval:JSON.stringify(row.paired_interval ?? null), history_sha256:data.history_sha256}))), 'text/csv'));
      } else if (selected.area === 'anomalies') {
        const found = rows.filter(row => row.target === target);
        const flagged = found.filter(inCommon);
        if (!selected.anomalyMonth) selected.anomalyMonth = flagged[0]?.month ?? '2025-01';
        const records = found.filter(row => row.month === selected.anomalyMonth);
        const focusPivot = pivot;
        const row = records.find(value => value.pivot_id === focusPivot);
        const highlight = data.anomalies.cases.filter(value => value.target === target);
        const current = data.anomalies.cycle04;
        const before = data.anomalies.cycle03;
        const months = Object.fromEntries([...new Set(found.map(value => value.month))].map(value => [value,value]));
        const users = Object.fromEntries([...shapes.keys()].sort().map(value => [value,currentPivot(value)]));
        const attr = record => Number.isFinite(record?.investigation_priority) ? record.investigation_priority : null;
        const colors = {'1':'#b292cf','2':'#966bac','3':'#75518f','4':'#562e71','0':'#ceb7df'};
        mount(`Prioridade de investigação · ${idx(target)}`, `${note(data.anomalies.comparison_scope)}
          ${table('Suporte e sinalizações', ['Edição','Comparadas','Harmônica','Chuva','Mesmo sentido'], [[
            'Ciclo 03',before.residual_paired_positions,before.paired_flags.harmonic,before.paired_flags.rain,before.agreement_counts.both_same_direction ?? 0], [
            'Ciclo 04',current.residual_paired_positions,current.paired_flags.harmonic,current.paired_flags.rain,current.agreement_counts.both_same_direction ?? 0]])}
          ${toolbar(select('anomalyMonth','Mês do mapa',months,selected.anomalyMonth),select('anomalyPivot','Pivô da investigação',users,focusPivot))}
          <div class="cycle04-investigation"><div><div class="lab-historical-map" data-c04-map></div>
          <div class="lab-legend" aria-label="Prioridade da investigação">${['0','1','2','3','4'].map(value =>
            `<span><i style="background:${colors[value]}"></i>${value}</span>`).join('')}<span><i style="background:#a8b7b0"></i>Sem sinalização comparável</span></div></div>
          <section><h4>${escape(currentPivot(focusPivot))} · ${selected.anomalyMonth}</h4>
          ${row ? table('Resíduos e qualidade', ['Medida','Valor'], [['Estado',agreements[row.agreement]],['Observado',n(row.observed)],
            ['Pixels válidos',Number.isFinite(row.valid_pixel_pct_min) ? `${n(row.valid_pixel_pct_min,1)}%` : '—'],
            ['Estimativa harmônica',n(row.predicted_harmonic)],['Resíduo harmônico',n(row.residual_harmonic)],['Estimativa com chuva',n(row.predicted_rain)],
            ['Resíduo com chuva',n(row.residual_rain)],['Chuva CHIRPS no mês (mm)',n(row.precip_mm,1)],
            ['Prioridade',n(row.investigation_priority,0)]]) : note('Sem registro para este pivô e mês.')}
          ${actions('<button type="button" data-c04-territory>Ver no mapa do laboratório</button>',
            ...(row ? ['<button type="button" data-c04-case>Baixar ficha de resíduos</button>'] : []))}</section></div>
          ${row ? `<details><summary>Critérios e abstenções de ${escape(currentPivot(focusPivot))}</summary>${table('Limites e evidência por modelo',
            ['Modelo','Estado','Calibração','Meses','Inferior','Superior','Z robusto','Persistiu'],['harmonic','rain'].map(method => [methods[method],
              states[row[`status_${method}`]] ?? '—',states[row[`state_${method}`]] ?? '—',n(row[`months_${method}`],0),n(row[`lower_${method}`]),
              n(row[`upper_${method}`]),n(row[`robust_z_${method}`]),row[`persistent_${method}`] == null ? '—' : row[`persistent_${method}`] ? 'Sim' : 'Não']))}
              ${note('Persistência requer sinalização no mesmo sentido no mês anterior. A precipitação da tabela mensal é contexto retrospectivo da célula CHIRPS.')}</details>` : ''}
          ${note('Em roxo, sinalizações em posições comparáveis. Tons mais escuros indicam prioridade maior. Cinza representa ausência de sinalização comparável neste mês.')}
          ${note(data.anomalies.priority)}${highlight.length ? actions(...highlight.map((record,i) =>
            `<button type="button" data-c04-demo="${i}">${escape(agreements[record.agreement])} · ${escape(currentPivot(record.pivot_id))}</button>`)) : ''}
          <details><summary>Sensibilidade aos limites fixados</summary>${table('Combinações registradas',['MAD ×','Piso absoluto','Comparáveis','Harmônica','Chuva'],
            data.anomalies.threshold_sensitivity.map(row => [n(row.mad_multiplier,1),n(row.minimum_centered_residual,2),row.residual_paired_positions,row.paired_flags.harmonic,row.paired_flags.rain]))}</details>
          ${actions(exportBtn('anomalies.csv','CSV dos resíduos comparáveis'),exportBtn('cycle03-support-audit.csv','CSV da auditoria do Ciclo 03'))}`);
        const intervals = new Map(records.map(record => [record.pivot_id, attr(record)]));
        leaf = createMap(body.querySelector('[data-c04-map]'), {type:'FeatureCollection',features:[...shapes.values()]}, id => selectTerritory(id),
          { label:'São Marcos', minZoom:7, symbolBelowZoom:11, labelMinZoom:11.5, contextGeometry:basin?.geometry,
          ariaLabel:`Prioridade de investigação em São Marcos, ${selected.anomalyMonth}`, polygonStyle:id => ({fillColor:colors[intervals.get(id)] ?? '#a8b7b0',fillOpacity:.68}) });
        leaf.select(focusPivot);
        body.querySelector('[data-c04-territory]').addEventListener('click', () => selectTerritory(focusPivot, true));
        body.querySelector('[data-c04-case]')?.addEventListener('click', () => download(`aquaclima-residuos-${focusPivot}-${row.month}.html`,
          `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>ANA ${escape(focusPivot)} · ${escape(row.month)}</title><h1>Investigações AquaClima · ANA ${escape(focusPivot)}</h1><p>${escape(row.month)} · ${idx(target)} · ${escape(agreements[row.agreement])}</p>${table('Ficha de evidências de resíduos',['Medida','Valor'],[['Observado',n(row.observed)],['Estimativa harmônica',n(row.predicted_harmonic)],['Estimativa com chuva',n(row.predicted_rain)],['Resíduo harmônico',n(row.residual_harmonic)],['Resíduo com chuva',n(row.residual_rain)],['Pixels válidos (%)',n(row.valid_pixel_pct_min,1)],['CHIRPS no mês (mm)',n(row.precip_mm,1)],['Célula CHIRPS',row.weather_cell]])}${note(`Cenas aceitas ${row.accepted_scene_ids}`)}${note(data.anomalies.comparison_scope)}${note('SHA-256 do histórico ' + data.history_sha256)}${evidenceReopening(viewURL())}</html>`, 'text/html'));
        body.querySelectorAll('[data-c04-demo]').forEach(button => button.addEventListener('click', () => {
          const example = highlight[Number(button.dataset.c04Demo)];
          selected.anomalyMonth = example.month;
          selectTerritory(example.pivot_id);
        }));
      } else if (selected.area === 'observatory') {
        const scope = data.observatory;
        const record = byPivot();
        mount('Observatório experimental de 2026', `${note(`Corte em ${scope.cutoff}. Última observação aceita em ${scope.last_observation}. Dezembro está reservado para a avaliação prospectiva.`)}
          ${table('Cobertura de São Marcos', ['Mês','Calendário','Processadas','Observadas','CHIRPS Final'], scope.coverage.map(row => [
            row.month,row.calendar_month_complete ? 'Completo' : 'Parcial',`${row.processed}/${row.potential}`,row.observed,row.chirps_final]))}
          <h4>${escape(currentPivot(pivot))} · ${idx(target)}</h4>${note(scope.reference)}<div class="chart" data-c04-chart></div>
          ${table('Observações do pivô', ['Mês','Estado','Data mais recente','Qualidade mínima (%)','Chuva (mm)'],record.map(row => [row.month,
            states[row.observation_status] ?? row.observation_status,row.last_observation_date || '—',n(row.valid_pixel_pct_min,1),n(row.precip_mm,1)]))}
          ${pivot === data.orbital.pivot_id ? actions('<button type="button" data-c04-area="orbital">Comparar julho e outubro no centro orbital</button>') : ''}
          ${note(scope.availability)}${actions(exportBtn('observatory.csv','CSV do observatório'),exportBtn('observatory-inventory.json','Inventário de produtos'))}`);
        renderExperimentSeries(body.querySelector('[data-c04-chart]'),record.map(row => ({month:row.month,
          observed:row.observation_status === 'ok' ? row[target] : null,predicted:row[`historical_${target}`]})),idx(target));
      } else if (selected.area === 'orbital' && pivot !== data.orbital.pivot_id) {
        mount(`Evidências orbitais · ${escape(currentPivot(pivot))}`, `${note('O painel de 2026 tem um par verificado em ANA 8087. A troca de pivô abre esse caso no seu próprio contexto.')}
          ${actions(`<button type="button" data-c04-focus-pivot="${escape(data.orbital.pivot_id)}">Abrir o par ANA ${escape(data.orbital.pivot_id)}</button>`)}`);
      } else if (selected.area === 'orbital') {
        const pair = data.orbital;
        const layer = selected.orbitalLayer;
        const spectral = layer === 'ndmi' ? 'ndmi' : layer === 'ndvi' ? 'ndvi' : target.split('_')[0];
        const scale = (await presentation.json('orbital-display.json'))[spectral];
        if (scale.common_pixels !== pair.comparable_pixels) throw new Error('O mapa de diferenças diverge da máscara científica.');
        const clipping = orbitalClipping(scale);
        const extended = selected.orbitalExtent === 'extended' && Boolean(scale.asset);
        const image = name => {
          if (!images.has(name)) images.set(name, (name.endsWith('-extended.png') ? presentation.verified(name) : verified(`orbital/${name}`))
            .then(async bytes => {
              const url = URL.createObjectURL(new Blob([bytes],{type:'image/png'}));
              const element = new Image(); element.src = url;
              try { await element.decode(); return {bytes,url}; }
              catch (error) { URL.revokeObjectURL(url); throw error; }
            }).catch(error => { images.delete(name); throw error; }));
          return images.get(name);
        };
        const product = layer === 'rgb' ? {first:pair.rgb[0].asset,second:pair.rgb[1].asset} : pair.products[layer];
        const fileNames = [product.first,product.second,product.difference && extended ? scale.asset : product.difference].filter(Boolean);
        const urls = await Promise.all(fileNames.map(async name => (await image(name)).url));
        if (rendering !== revision || !details.open) return;
        const [start,end] = pair.scenes.map(scene => scene.date);
        const name = orbitalLayers[layer];
        const stats = pair.indices[spectral];
        const histogram = stats.difference.histogram.counts;
        const relevant = stats.changes.find(row => row.threshold === .15);
        const clip = `inset(0 0 0 ${selected.slider}%)`;
        const side = selected.orbitalMode === 'side';
        const extent = extended ? n(scale.limit,1) : '0,4';
        const label = (day) => `${name}, ANA ${pair.pivot_id}, ${day}`;
        mount(`Comparação orbital · ${currentPivot(pair.pivot_id)}`, `${note(`${start} a ${end}. Sentinel-2 em grade de ${pair.scenes[0].resolution_m} m. ${n(pair.comparable_area_ha,2)} ha válidos nas duas datas.`)}
          ${toolbar(select('orbitalLayer','Camada orbital',orbitalLayers,layer),select('orbitalMode','Modo de comparação',orbitalModes,selected.orbitalMode),
            ...(urls[2] && scale.asset ? [select('orbitalExtent','Escala da diferença',{fixed:'Fixa · ±0,4',extended:`Complementar · ±${n(scale.limit,1)}`},selected.orbitalExtent)] : []))}
          <div class="lab-orbit-grid"><figure>${side ? `<div class="cycle04-side-by-side">${[start,end].map((day,i) => `<div><img alt="${escape(label(day))}" src="${urls[i]}"><span>${escape(day)}</span></div>`).join('')}</div>` : `
          <div class="lab-swipe"><img alt="${escape(label(start))}" src="${urls[0]}"><img alt="${escape(label(end))}" src="${urls[1]}" data-c04-layer style="clip-path:${clip}"></div>
          <label class="lab-swipe-control">Divisão orbital entre datas <input type="range" min="0" max="100" value="${selected.slider}"></label>`}
          <figcaption>${escape(start)} e ${escape(end)} · ${escape(name)} · ${layer === 'ndvi' || layer === 'ndmi' ? 'escala −1 a 1' : 'realce fixo nas duas datas'}</figcaption>
          ${layer === 'ndvi' || layer === 'ndmi' ? spectralLegend(layer,'−1','1') : ''}</figure>
          ${urls[2] ? `<figure><div class="lab-swipe"><img src="${urls[2]}" alt="Diferença ${name} no pivô ANA ${escape(pair.pivot_id)}"></div>
            <figcaption>${name} · data final menos inicial · escala −${extent} a ${extent}</figcaption>${spectralLegend('difference',`−${extent}`,extent)}</figure>` : ''}</div>
          ${note('A transparência indica pixels fora da geometria ou excluídos pela máscara de qualidade. A grade mantém 20 m por célula e o norte está para cima.')}
          ${urls[2] ? note(clipping) : ''}
          ${table(`Distribuição ${spectral.toUpperCase()} nos pixels comuns`,['Data','P10','P25','Mediana','P75','P90','IQR','MAD'],stats.common_dates.map((row,i) =>
            [[start,end][i],...[10,25,50,75,90].map(p => n(row.percentiles[p])),n(row.iqr),n(row.mad)]))}
          <figure class="lab-delta-histogram"><div role="img" aria-label="Histograma das diferenças de ${spectral.toUpperCase()}. Mediana ${n(stats.difference.percentiles[50])}.">
          ${histogram.map(count => `<span style="height:${100 * count / Math.max(...histogram)}%"></span>`).join('')}</div>
          <p class="lab-histogram-ticks"><span>−2</span><span>0</span><span>2</span></p>
          <figcaption>${n(relevant.changed_fraction * 100,1)}% da área comum com diferença absoluta de pelo menos 0,15.</figcaption></figure>
          <details><summary>Proveniência das cenas e da grade</summary>${table('Produtos Sentinel-2 MSI L2A',['Data','Produto','Baseline','Grade'],pair.scenes.map(scene => [scene.date,scene.scene_id,scene.baseline,scene.grid_crs]))}</details>
          ${actions('<button type="button" data-c04-orbital-sheet>Baixar ficha orbital de 2026</button>')}`);
        body.querySelector('input[type=range]')?.addEventListener('input', event => {
          selected.slider = Number(event.target.value);
          body.querySelector('[data-c04-layer]').style.clipPath = `inset(0 0 0 ${selected.slider}%)`;
          body.querySelector('[data-c04-share]').href = viewURL();
        });
        body.querySelector('[data-c04-orbital-sheet]').addEventListener('click', () => {
          const visual = {layer:name,indexLayer:layer === 'ndvi' || layer === 'ndmi',extent:extended ? scale.limit : 0.4,
            dates:[product.first,product.second],difference:extended ? scale.asset : pair.products[spectral].difference,
            legend:`Escala ${extended ? 'complementar' : 'fixa'} · −${extent} a ${extent}`,clipping,mode:orbitalModes[side ? 'side' : 'swipe'],
            split:side ? null : body.querySelector('input[type=range]').value,inventory,presentation:presentation.inventory,href:body.querySelector('[data-c04-share]').href};
          void json('observatory.json').then(positions => orbitalEvidence({pair,index:spectral,history:{positions,monthly_sha256:data.history_sha256},seasonalReference:true,image,visual}))
            .then(html => download(`aquaclima-orbital-2026-ana-${pair.pivot_id}.html`,html,'text/html'))
            .catch(error => { body.querySelector('[data-c04-status]').textContent = error.message; });
        });
      } else if (selected.area === 'radar') {
        const sample = byPivot();
        mount('Piloto Sentinel-1 RTC · 2025', `${note(`${data.radar.eligible_pivot_scenes} pares pivô–cena de radar válidos. ${data.radar.paired_optical_rows} têm uma cena óptica a até quatro dias.`)}
          <div class="sensor-summary"><div><strong>Radar · Sentinel-1C</strong><p>Gamma zero RTC, VV/VH em dB. Órbita relativa 126 descendente, modo IW, visada à direita.</p></div><div><strong>Óptico · Sentinel-2 L2A</strong><p>Índices espectrais nos pixels elegíveis. Falta de par na janela de quatro dias tem causa indeterminada neste cotejo.</p></div></div>
          ${sample.length ? table(`Sentinel-1C · ${currentPivot(pivot)} · órbita relativa 126 descendente`, ['Data RTC','VV (dB)','VH (dB)','IQR VV / VH (dB)','Sentinel-2','Intervalo (dias)','NDVI / NDMI'],
            sample.map(row => [row.s1_date,n(row.vv_median_db),n(row.vh_median_db),`${n(row.vv_iqr_db)} / ${n(row.vh_iqr_db)}`,row.s2_date ?? '—',n(row.days_between,0),`${n(row.s2_ndvi_median)} / ${n(row.s2_ndmi_median)}`]))
          : note(`O piloto de radar não inclui ${currentPivot(pivot)}.`)}
          ${sample.length ? `<details><summary>Identificadores dos produtos</summary>${table('Produtos RTC e pares ópticos',['Data','Produto RTC','Produto Sentinel-2','Pixels válidos conjuntos (%)'],sample.map(row => [row.s1_date,row.s1_scene,row.s2_scene_id ?? '—',n(row.joint_valid_pct,1)]))}</details>` : ''}
          ${note(data.radar.scope)}${actions(exportBtn('radar.csv','CSV do piloto multissensor'),...(sample.length ? [] :
            [`<button type="button" data-c04-focus-pivot="${escape(data.orbital.pivot_id)}">Abrir piloto ANA ${escape(data.orbital.pivot_id)}</button>`]))}`);
      } else if (data.regional) {
        const regional = data.regional;
        const regionalRows = regional.metrics.filter(row => row.target === target);
        const localRows = rows.metrics.filter(row => row.target === target && row.scenario === 'A_temporal' && row.comparison === 'linear');
        const contrast = (label, all) => {
          const harmonic = all.find(row => row.level === 'pooled' && row.method === 'harmonic');
          const rain = all.find(row => row.level === 'pooled' && row.method === 'rain');
          return [label,harmonic?.n,n(harmonic?.mae,4),n(rain?.mae,4),n(rain?.mae-harmonic?.mae,4)];
        };
        mount('Transferência regional · Guadalupe', `${note(`${regional.observed} de ${regional.potential} posições observadas em ${regional.observed_cells} células CHIRPS.`)}
          ${note(regional.scope)}${table('Ablação da chuva em 2025 · dentro de cada território',['Protocolo','N comum','MAE harmônica','MAE com chuva','Δ MAE'],[
            contrast('São Marcos · retrospectivo',localRows),contrast('Guadalupe · transferência direta',regionalRows),
          ])}${note('Cada linha é uma diferença pareada no próprio suporte. Os sinais opostos descrevem os dois experimentos. A confirmação da causa exige dados adicionais.')}
          ${outcomes(regionalRows)}${actions(exportBtn('regional.csv','CSV de Guadalupe'))}`);
      }
      body.querySelectorAll('[data-c04-key]').forEach(input => input.addEventListener('change', () => {
        if (input.dataset.c04Key === 'anomalyPivot') { selectTerritory(input.value, false, 'anomalyPivot'); return; }
        selected[input.dataset.c04Key] = input.value; void update(input.dataset.c04Key);
      }));
      body.querySelectorAll('[data-c04-area]').forEach(button => button.addEventListener('click', () => {
        selected.area = button.dataset.c04Area; void update(`area:${selected.area}`);
      }));
      body.querySelectorAll('[data-c04-focus-pivot]').forEach(button => button.addEventListener('click', () => {
        if (button.dataset.c04Destination) selected.area = button.dataset.c04Destination;
        selectTerritory(button.dataset.c04FocusPivot);
      }));
      body.querySelectorAll('[data-c04-download]').forEach(button => button.addEventListener('click', async () => {
        const file = button.dataset.c04Download;
        try { download(`aquaclima-ciclo04-${file}`,await verified(file),file.endsWith('.csv') ? 'text/csv' : 'application/json'); }
        catch (error) { body.querySelector('[data-c04-status]').textContent = error.message; }
      }));
      if (focus) {
        const [kind,area] = focus.split(':');
        const element = area ? body.querySelector(`[data-c04-area="${area}"]`) : body.querySelector(`[data-c04-key="${kind}"]`);
        element?.focus({preventScroll:true});
      }
    } catch (error) {
      if (rendering !== revision || !details.open) return;
      body.replaceChildren(Object.assign(document.createElement('p'),{textContent:error.message,className:'ac-empty'}));
      const retry = Object.assign(document.createElement('button'),{textContent:'Tentar novamente',type:'button'});
      retry.addEventListener('click', () => void display(pivot,target));
      body.append(retry);
    }
  }
  return Object.assign(display, {
    open({area,pivot,target,month}) {
      checkSharedEdition = false;
      revealLinkedArea = false;
      selected.area = Object.hasOwn(areas,area) ? area : 'coverage';
      if (area === 'anomalies') selected.anomalyMonth = validMonth(month) ? month : '';
      if (area === 'orbital') selected.orbitalLayer = target.split('_')[0];
      details.open = true;
      return display(pivot,target);
    },
    capture:() => ({...selected,open:details.open,checkSharedEdition}),
    restore(saved) { Object.assign(selected,saved); details.open = saved.open; checkSharedEdition = saved.checkSharedEdition; },
  });
}
