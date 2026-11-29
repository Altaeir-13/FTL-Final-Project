const contract = 'aqua4-lab-v1';
const hash = /^[0-9a-f]{64}$/;
const safePath = /^(?:orbital\/)?[a-zA-Z0-9_-]+\.(json|csv|png)$/;
const positiveInteger = value => Number.isSafeInteger(value) && value > 0;

export async function digest256(bytes) {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), byte => byte.toString(16).padStart(2, '0')).join('');
}

export function verifiedReader(base, files, edition) {
  const cache = new Map();
  function verified(name) {
    if (!Object.hasOwn(files, name)) throw new Error(`Arquivo ausente do inventário ${edition}.`);
    if (!cache.has(name)) cache.set(name, readBytes(new URL(name, base), edition).then(async bytes => {
      if (bytes.length !== files[name].bytes || await digest256(bytes) !== files[name].sha256) {
        throw new Error(`Arquivo ${edition} com SHA-256 divergente. Reabra a edição verificada.`);
      }
      return bytes;
    }).catch(error => { cache.delete(name); throw error; }));
    return cache.get(name);
  }
  const decoded = new Map();
  async function json(name) {
    if (!decoded.has(name)) decoded.set(name, verified(name).then(parse).catch(error => { decoded.delete(name); throw error; }));
    return decoded.get(name);
  }
  return {verified, json};
}

const parse = bytes => JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes));
export async function readBytes(url, edition) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Recurso ${edition} indisponível (HTTP ${response.status}).`);
  return new Uint8Array(await response.arrayBuffer());
}

export function verifyCycle04Manifest(manifest) {
  if (manifest?.contract !== contract || !hash.test(manifest.history_sha256) || !manifest.files?.['summary.json'] ||
      Object.entries(manifest.files).some(([path, record]) => !safePath.test(path) || !record ||
        !positiveInteger(record.bytes) || !hash.test(record.sha256))) {
    throw new Error('Inventário do Ciclo 04 inválido. Confira a edição local.');
  }
  return manifest;
}

export function verifyCycle04Summary(data, manifest) {
  if (data?.contract !== contract || data.history_sha256 !== manifest.history_sha256 ||
    data.coverage?.cycle04?.totals?.potential !== 1440 || !data.coverage?.cycle03?.year || !data.experiments?.development ||
    data.anomalies?.frozen_cycle02_count !== 15 || data.observatory?.december_reference_sha256?.['report.json']?.length !== 64 ||
    data.observatory?.cutoff >= '2026-12-01' || !Array.isArray(data.orbital?.scenes) || data.orbital.scenes.length !== 2) {
    throw new Error('Resumo do Ciclo 04 incompatível com a edição verificada.');
  }
  for (const asset of data.orbital.rgb.map(row => row.asset).concat(Object.values(data.orbital.products)
    .flatMap(row => [row.first, row.second, row.difference].filter(Boolean)))) {
    if (!Object.hasOwn(manifest.files, `orbital/${asset}`)) throw new Error('Imagem do Ciclo 04 ausente do inventário.');
  }
  for (const edition of Object.values(data.experiments)) {
    if (!edition.files?.A_temporal || !Object.values(edition.files).every(name => Object.hasOwn(manifest.files,name))) {
      throw new Error('Partição científica ausente do inventário do Ciclo 04.');
    }
  }
  return data;
}

export async function loadCycle04(base = new URL('./lab/cycle04/', document.baseURI)) {
  const bytes = await readBytes(new URL('manifest.json', base), 'do Ciclo 04');
  const manifest = verifyCycle04Manifest(parse(bytes));
  const {json, verified} = verifiedReader(base, manifest.files, 'do Ciclo 04');
  const data = verifyCycle04Summary(await json('summary.json'), manifest);
  return { data, verified, json, manifest, inventory:await digest256(bytes), revision:manifest.files['summary.json'].sha256 };
}

let current;
export function currentCycle04() {
  current ??= loadCycle04().catch(error => { current = undefined; throw error; });
  return current;
}
