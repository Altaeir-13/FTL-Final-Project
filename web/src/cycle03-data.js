const id = /^[1-9]\d{0,7}$/;
const day = /^20\d{2}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
const month = /^202[2-5]-(0[1-9]|1[0-2])$/;
const orbital = /^\d{1,8}-(?:(?:20\d{2}-\d{2}-\d{2})-(?:rgb|ndvi|ndmi|false_colour)|delta-(?:ndvi|ndmi))\.png$/;
const hash = /^[a-f0-9]{64}$/;
const contract = 'aquaclima-cycle03-v1';
const nonnegative = n => Number.isSafeInteger(n) && n >= 0;
const countFields = ['potential', 'processed', 'observed', 'eligible', 'gaps', 'accepted_pivot_scene_pairs'];
const validCounts = row => Boolean(row && countFields.every(field => nonnegative(row[field])) &&
  row.processed <= row.potential && row.observed <= row.potential && row.eligible <= Math.min(row.processed, row.observed) &&
  row.gaps === row.processed - row.eligible && row.accepted_pivot_scene_pairs >= row.observed);

function require(condition, reason) {
  if (!condition) throw new Error(`Ciclo 03: ${reason}.`);
}

export function validateCycle03Manifest(manifest) {
  require(manifest?.contract === contract && Object.hasOwn(manifest.files ?? {}, 'cycle03.json'), 'inventário incompatível');
  const files = Object.entries(manifest.files);
  require(files.length <= 21, 'inventário acima do limite');
  for (const [name, record] of files) {
    require((name === 'cycle03.json' || orbital.test(name)) && nonnegative(record.bytes) && record.bytes > 0 &&
      record.bytes <= (name === 'cycle03.json' ? 6_000_000 : 250_000) && hash.test(record.sha256), 'asset ou hash inválido');
  }
  return manifest;
}

export function validateCycle03(data, manifest) {
  require(data?.contract === contract && [10, 20, 30].includes(data.development?.cohort_size) &&
    hash.test(data.development.protocol_sha256) && Array.isArray(data.development.metrics) &&
    Array.isArray(data.development.predictions) && Array.isArray(data.development.standardized_coefficients), 'protocolo de desenvolvimento inválido');
  if (data.replay_2025) {
    const replay = data.replay_2025;
    require(replay.evaluation_year === 2025 && replay.protocol !== data.development.protocol &&
      replay.cohort_size === data.development.cohort_size && replay.monthly_sha256 === data.development.monthly_sha256 &&
      typeof replay.exposure === 'string' && Array.isArray(replay.metrics) && hash.test(replay.protocol_sha256), 'reavaliação de 2025 incompatível');
  }
  for (const size of [10, 20, 30]) {
    const report = data.coverage?.[size];
    const facts = report?.totals;
    require(validCounts(facts) && facts.potential === size * 48 && hash.test(report.monthly_sha256), 'calendário histórico inválido');
    for (const [level, count] of Object.entries({year:4, month:48, pivot_id:size, chirps_cell_id:null})) {
      const groups = Object.values(report.coverage?.[level] ?? {});
      require(groups.length > 0 && (count === null || groups.length === count) && groups.every(validCounts) &&
        countFields.every(field => groups.reduce((sum, group) => sum + group[field], 0) === facts[field]), 'agregação da cobertura incompatível');
    }
  }
  require(data.development.monthly_sha256 === data.coverage[data.development.cohort_size].monthly_sha256,
    'experimento e cobertura pertencem a bases distintas');
  const positions = data.history?.positions;
  const pivots = new Set(Object.keys(data.coverage[30].coverage.pivot_id));
  const keys = new Set();
  require(Array.isArray(positions) && positions.length === 1440 && data.history.monthly_sha256 === data.coverage[30].monthly_sha256, 'série territorial inválida');
  for (const row of positions) {
    const key = `${row.pivot_id}/${row.month}`;
    require(pivots.has(row.pivot_id) && month.test(row.month) && !keys.has(key) && nonnegative(row.n_accepted_scenes) &&
      Array.isArray(row.accepted_scene_ids) && row.n_accepted_scenes === row.accepted_scene_ids.length &&
      ['ndvi_median','ndmi_median'].every(name => row.monthly_status === 'ok'
        ? Number.isFinite(row[name]) && Math.abs(row[name]) <= 1 : row[name] === null) &&
      Number.isFinite(row.precip_mm) && row.precip_mm >= 0, 'posição territorial inválida');
    keys.add(key);
  }
  if (data.expanded_residuals) {
    const residuals = data.expanded_residuals;
    const identities = new Set();
    require(residuals.frozen_count === 15 && residuals.monthly_sha256 === data.history.monthly_sha256 &&
      Array.isArray(residuals.rows) && residuals.rows.length === 1440, 'resíduos da expansão incompatíveis');
    for (const row of residuals.rows) {
      const identity = `${row.model}/${row.pivot_id}/${row.month}/${row.target}`;
      require(!identities.has(identity) && keys.has(`${row.pivot_id}/${row.month}`) && row.month.startsWith('2025-') &&
        ['harmonic','rain'].includes(row.model) && ['ndvi_median','ndmi_median'].includes(row.target) &&
        ['within_limits','experimental_outlier','quality_review','quality_unavailable','abstain_calibration','missing_observation','model_unavailable'].includes(row.status) &&
        (row.status !== 'experimental_outlier' || ['above','below'].includes(row.direction)), 'linha de resíduo inválida');
      identities.add(identity);
    }
  }
  const found = new Set(['cycle03.json']);
  for (const pair of data.spatial?.cases ?? []) {
    require(id.test(pair.pivot_id) && pair.scenes?.length === 2 && pair.rgb?.length === 2 &&
      nonnegative(pair.comparable_pixels) && pair.comparable_pixels > 0 && pair.comparable_pixels <= pair.pivot_pixels &&
      Math.abs(pair.comparable_area_ha - pair.comparable_pixels * .04) < 1e-8, 'área comparável incompatível');
    for (const [index, image] of pair.rgb.entries()) {
      const date = pair.scenes[index].date;
      require(day.test(date) && pair.scenes[index].pivot_id === pair.pivot_id && image.asset === `${pair.pivot_id}-${date}-rgb.png` &&
        hash.test(image.calibration_sha256) && Object.hasOwn(manifest.files, image.asset), 'imagem fora do par de cenas');
      found.add(image.asset);
    }
    if (pair.products) {
      for (const [name, product] of Object.entries(pair.products)) {
        require(['ndvi','ndmi','false_colour'].includes(name), 'produto orbital incompatível');
        const dates = pair.scenes.map(scene => scene.date);
        require(product.first === `${pair.pivot_id}-${dates[0]}-${name}.png` && product.second === `${pair.pivot_id}-${dates[1]}-${name}.png` &&
          (name === 'false_colour' ? product.difference === undefined : product.difference === `${pair.pivot_id}-delta-${name}.png`), 'camada fora das datas verificadas');
        for (const file of [product.first, product.second, product.difference].filter(Boolean)) {
          require(Object.hasOwn(manifest.files, file), 'camada orbital ausente do inventário');
          found.add(file);
        }
      }
    }
    for (const name of ['ndvi', 'ndmi']) {
      const item = pair.indices[name];
      require(item?.common_dates?.length === 2 && item.common_dates.every(stats => stats.pixels === pair.comparable_pixels &&
        [10, 25, 50, 75, 90].every(p => Number.isFinite(stats.percentiles[p]) && Math.abs(stats.percentiles[p]) <= 1)) &&
        item.difference?.pixels === pair.comparable_pixels && item.difference.histogram?.counts?.reduce((a, b) => a + b, 0) === pair.comparable_pixels &&
        item.changes?.length === 3 && item.changes.every(row => nonnegative(row.decrease_pixels) && nonnegative(row.increase_pixels) &&
          row.decrease_pixels + row.increase_pixels <= pair.comparable_pixels), 'histograma ou contagem de mudança incompatível');
    }
  }
  require(found.size === Object.keys(manifest.files).length && data.residual_sensitivity?.preserved_flags === 15,
    'manifesto de evidências incompatível');
  return data;
}

export async function loadCycle03(base = new URL('./lab/', document.baseURI)) {
  async function read(name) {
    const response = await fetch(new URL(name, base));
    if (!response.ok) throw new Error(`Ciclo 03 indisponível (HTTP ${response.status}).`);
    return new Uint8Array(await response.arrayBuffer());
  }
  const decode = bytes => JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
  const manifest = validateCycle03Manifest(decode(await read('cycle03-manifest.json')));
  async function verified(name) {
    require(Object.hasOwn(manifest.files, name), 'arquivo ausente do inventário');
    const bytes = await read(name);
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), b => b.toString(16).padStart(2, '0')).join('');
    require(bytes.length === manifest.files[name].bytes && digest === manifest.files[name].sha256, 'integridade SHA-256 divergente');
    return bytes;
  }
  return {data: validateCycle03(decode(await verified('cycle03.json')), manifest), verified};
}
