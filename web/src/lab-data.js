const SHA = /^[a-f0-9]{64}$/;
const PNG = /^\d{1,8}-(?:20\d\d-\d\d-\d\d|delta)-(?:ndvi|ndmi|false_colour)\.png$/;
const month = /^20\d\d-(0[1-9]|1[0-2])$/;
const date = /^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
const identifier = value => typeof value === 'string' && /^[1-9]\d{0,7}$/.test(value);
const inRange = (value, low, high) => Number.isFinite(value) && value >= low && value <= high;
const target = value => ['ndvi_median', 'ndmi_median'].includes(value);
export const methods = {
  calendar_month_median: 'Mediana sazonal',
  previous_year_same_month: 'Persistência anual',
  harmonic_ridge: 'Ridge harmônica',
  harmonic_ridge_climate_training_rows: 'Ridge sem chuva · mesmas amostras de treino',
  harmonic_ridge_with_antecedent_precipitation: 'Ridge com chuva antecedente',
};
export const sensitivityMethods = {
  calendar_month_median: 'Mediana sazonal',
  harmonic_ridge_climate_training_rows: 'Ridge harmônica',
  harmonic_ridge_with_antecedent_precipitation: 'Ridge com chuva',
  harmonic_ridge_with_precipitation_and_temperature: 'Ridge com chuva e temperatura',
};

function assert(condition, message) {
  if (!condition) throw new Error(`Pacote experimental: ${message}.`);
}

export function validateLabManifest(manifest) {
  assert(manifest?.contract === 'aquaclima-lab-1' && manifest.files?.['data.json'], 'contrato incompatível');
  const entries = Object.entries(manifest.files);
  assert(entries.length <= 25, 'inventário excede o limite');
  for (const [name, meta] of entries) {
    assert((name === 'data.json' || PNG.test(name)) && Number.isSafeInteger(meta?.bytes) && meta.bytes > 0 &&
      meta.bytes <= (name === 'data.json' ? 2_000_000 : 200_000) && SHA.test(meta.sha256), 'arquivo ou identidade inválida');
  }
  return manifest;
}

function validateMonthly(rows, keys, year, size) {
  const seen = new Set();
  assert(Array.isArray(rows) && rows.length === size, 'cobertura mensal incompleta');
  for (const row of rows) {
    const key = `${row.pivot_id}/${row.month}`;
    assert(keys.has(row.pivot_id) && row.month?.startsWith(`${year}-`) && month.test(row.month) && !seen.has(key),
      'pivô ou mês de cobertura inválido');
    seen.add(key);
    const observed = row.monthly_status === 'ok';
    const scenes = JSON.parse(row.accepted_scene_ids);
    assert(Number.isInteger(row.n_accepted_scenes) && row.n_accepted_scenes >= 0 && Number.isInteger(row.n_attempted_scenes) &&
      row.n_accepted_scenes <= row.n_attempted_scenes &&
      Array.isArray(scenes) && scenes.length === row.n_accepted_scenes && scenes.every(id => typeof id === 'string' && /^[A-Za-z0-9_-]+$/.test(id)) &&
      ['complete', 'partial', 'catalog_only', 'not_queried'].includes(row.acquisition_stage) &&
      (observed ? row.n_accepted_scenes > 0 && inRange(row.ndvi_median, -1, 1) && inRange(row.ndmi_median, -1, 1) &&
        inRange(row.valid_pixel_pct_min, 70 - 1e-8, 100) : row.n_accepted_scenes === 0 && row.ndvi_median === null && row.ndmi_median === null),
    'observação e qualidade incompatíveis');
  }
}

function validateRain(rows, keys) {
  const seen = new Set();
  assert(Array.isArray(rows) && rows.length === keys.size * 48, 'série CHIRPS incompleta');
  for (const row of rows) {
    const key = `${row.pivot_id}/${row.month}`;
    assert(keys.has(row.pivot_id) && /^202[2-5]-/.test(row.month) && month.test(row.month) && !seen.has(key) &&
      row.precip_status === 'ok' && inRange(row.precip_mm, 0, 5000) && inRange(row.chirps_cell_lat, -90, 90) &&
      inRange(row.chirps_cell_lon, -180, 180), 'série CHIRPS incompatível');
    seen.add(key);
  }
}

export function validateLabData(data, manifest) {
  assert(data?.contract === manifest.contract && data.geometries?.type === 'FeatureCollection' &&
    data.geometries?.features?.length === 30, 'geometrias ou versão incompatíveis');
  const keys = new Set();
  for (const feature of data.geometries.features) {
    const props = feature.properties;
    assert(identifier(props?.pivot_id) && !keys.has(props.pivot_id) && inRange(props.area_ha, 0.001, 50_000) &&
      props.map_point?.length === 2 && inRange(props.map_point[0], -180, 180) && inRange(props.map_point[1], -90, 90) &&
      ['Polygon', 'MultiPolygon'].includes(feature.geometry?.type), 'geometria ANA incompatível');
    keys.add(props.pivot_id);
  }
  assert(data.basin_context?.type === 'Feature' && ['Polygon', 'MultiPolygon'].includes(data.basin_context.geometry?.type) &&
    SHA.test(data.basin_context.properties?.source_sha256), 'limite da bacia incompatível');
  for (const size of [10, 20, 30]) {
    const cohort = data.cohorts?.[size];
    assert(Array.isArray(cohort) && cohort.length === size && new Set(cohort).size === size &&
      cohort.every(id => keys.has(id)) && (size === 10 || data.cohorts[size - 10].every((id, i) => id === cohort[i])),
    'as coortes não correspondem à progressão registrada');
  }
  for (const common of [data.common, data.common_november]) {
    assert(date.test(common?.scene?.date) && /^S2[ABC]_T\d{2}[A-Z]{3}_\d{8}T\d{6}_L2A$/.test(common.scene.scene_id) &&
      Array.isArray(common.rows) && common.rows.length <= 30 && new Set(common.rows.map(row => row.pivot_id)).size === common.rows.length,
    'cena comum inválida');
    for (const row of common.rows) {
      assert(keys.has(row.pivot_id) && row.scene_id === common.scene.scene_id && row.date === common.scene.date && row.resolution_m === 20 &&
        inRange(row.ndvi_median, -1, 1) && inRange(row.ndmi_median, -1, 1) && inRange(row.valid_pixel_pct, 70 - 1e-8, 100),
      'medida da cena comum fora do contrato');
    }
  }
  validateMonthly(data.monthly_2025, new Set(data.cohorts[10]), 2025, 120);
  if (data.experimental_2026) validateMonthly(data.experimental_2026.rows, new Set(data.cohorts[10].slice(0, 5)), 2026, 55);
  validateRain(data.rain_history, new Set(data.cohorts[10]));
  if (data.expanded_2025) {
    const expanded = data.expanded_2025;
    assert([20, 30].includes(expanded.size) && SHA.test(expanded.series_manifest_sha256) && SHA.test(expanded.rain_manifest_sha256),
      'proveniência da série ampliada incompatível');
    const newIds = new Set(data.cohorts[expanded.size].slice(10));
    validateMonthly(expanded.rows, newIds, 2025, newIds.size * 12);
    assert(expanded.rows.every(row => row.acquisition_stage === 'complete' && row.precip_status === 'ok' && inRange(row.precip_mm, 0, 5000)),
      'série ampliada sem lotes completos');
    validateRain(expanded.rain_history, newIds);
  }
  const temperature = data.temperature;
  const thermal = new Set(Object.values(temperature?.membership ?? {}));
  assert(temperature?.units === 'degree Celsius' && temperature.native_grid.lat_deg === .5 && temperature.native_grid.lon_deg === .625 &&
    Object.keys(temperature.membership).length === keys.size && [...keys].every(id => thermal.has(temperature.membership[id])) &&
    temperature.rows.length === thermal.size * 48 && temperature.rows.every(row => thermal.has(row.power_cell_id) && month.test(row.month) &&
      (row.status === 'ok' ? inRange(row.temperature_c, -100, 70) : row.status === 'missing' && row.temperature_c === null)),
  'grade de temperatura incompatível');
  assert(data.models?.predictions?.length === 600 && Array.isArray(data.models.macro) && Array.isArray(data.models.individual) &&
    SHA.test(data.models.protocol_sha256), 'avaliação cronológica incompatível');
  for (const row of data.models.predictions) {
    assert(keys.has(row.pivot_id) && /^2025-/.test(row.month) && month.test(row.month) && target(row.target) &&
      Object.hasOwn(methods, row.method) && (row.observed === null || inRange(row.observed, -1, 1)) &&
      (row.predicted === null || Number.isFinite(row.predicted)), 'predição incompatível');
  }
  if (data.sensitivity) {
    for (const [key, group] of Object.entries(data.sensitivity)) {
      assert(['temperature', 'transfer'].includes(key) && group.evaluation_year === 2025 && SHA.test(group.protocol_sha256) &&
        SHA.test(group.report_sha256) && Number.isSafeInteger(group.pivot_count) && group.pivot_count <= 25 &&
        Number.isSafeInteger(group.cell_count) && group.cell_count > 0 && group.cell_count <= group.pivot_count &&
        Array.isArray(group.macro) && group.macro.length > 0 && group.macro.length <= 12 &&
        group.macro.every(row => target(row.target) && Object.hasOwn(sensitivityMethods, row.method) &&
          ['all_calendar_months', 'outside_previously_sampled_months'].includes(row.scope) &&
          Number.isSafeInteger(row.scored_pivot_months) && row.scored_pivot_months > 0 && row.scored_pivot_months <= 300 &&
          Number.isFinite(row.macro_mae) && row.macro_mae >= 0 && Number.isFinite(row.macro_rmse) && row.macro_rmse >= row.macro_mae),
      'métricas de sensibilidade fora do contrato');
    }
  }
  const diagnosticStates = ['within_experimental_limits', 'experimental_outlier', 'insufficient_calibration',
    'quality_review', 'model_unavailable', 'missing_observation'];
  assert(data.residuals?.rows?.length === 120 && data.residuals.agronomic_confirmations === 0 &&
    data.residuals.rows.every(row => keys.has(row.pivot_id) && target(row.target) && diagnosticStates.includes(row.diagnostic_status)),
  'resíduos fora do protocolo');

  const referenced = new Set(['data.json']);
  for (const pair of data.orbital_pairs ?? []) {
    assert(keys.has(pair.pivot_id) && pair.scenes?.length === 2 && pair.scenes.every(scene =>
      scene.pivot_id === pair.pivot_id && date.test(scene.date) && scene.resolution_m === 20), 'proveniência orbital inválida');
    for (const kind of ['ndvi', 'ndmi', 'false_colour']) {
      const product = pair.products?.[kind];
      assert(product?.first === `${pair.pivot_id}-${pair.scenes[0].date}-${kind}.png` &&
        product.second === `${pair.pivot_id}-${pair.scenes[1].date}-${kind}.png`, 'imagem não corresponde às datas');
      referenced.add(product.first);
      referenced.add(product.second);
      if (product.difference) {
        assert(kind !== 'false_colour' && product.difference === `${pair.pivot_id}-delta-${kind}.png`, 'imagem de diferença inválida');
        referenced.add(product.difference);
      }
    }
  }
  assert(Object.keys(manifest.files).length === referenced.size && [...referenced].every(name => Object.hasOwn(manifest.files, name)),
    'imagens e inventário não correspondem');
  return data;
}

const decode = bytes => JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));

export async function loadLab(base = new URL('./lab/', document.baseURI)) {
  async function read(name) {
    const result = await fetch(new URL(name, base));
    if (!result.ok) throw new Error(`Laboratório indisponível (HTTP ${result.status}).`);
    return new Uint8Array(await result.arrayBuffer());
  }
  const manifest = validateLabManifest(decode(await read('manifest.json')));
  async function verified(name) {
    assert(Object.hasOwn(manifest.files, name), 'arquivo não declarado');
    const bytes = await read(name);
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), b => b.toString(16).padStart(2, '0')).join('');
    assert(bytes.length === manifest.files[name].bytes && digest === manifest.files[name].sha256, 'integridade SHA-256 divergente');
    return bytes;
  }
  const data = validateLabData(decode(await verified('data.json')), manifest);
  return { data, manifest, verifiedImage: verified };
}
