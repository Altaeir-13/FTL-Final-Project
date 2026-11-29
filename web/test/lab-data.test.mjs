import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { loadLab, validateLabData, validateLabManifest } from '../src/lab-data.js';

const root = new URL('../lab/', import.meta.url);
const manifest = JSON.parse(await readFile(new URL('manifest.json', root), 'utf8'));
const bytes = await readFile(new URL('data.json', root));
const data = JSON.parse(bytes);

test('experimental package preserves nested observed cohorts and verified raster evidence', async () => {
  assert.equal(validateLabManifest(manifest).contract, 'aquaclima-lab-1');
  assert.equal(validateLabData(data, manifest).common.rows.length, 30);
  assert.equal(data.common_november.rows.length, 29);
  assert.equal(data.monthly_2025.length, 120);
  assert.equal(data.expanded_2025.size, 20);
  assert.equal(data.expanded_2025.rows.length, 120);
  assert.equal(data.expanded_2025.rows.filter(row => row.monthly_status === 'ok').length, 118);
  assert.equal(data.experimental_2026.rows.length, 55);
  assert.equal(data.temperature.rows.length, 240);
  for (const [name, evidence] of Object.entries(manifest.files)) {
    const contents = await readFile(new URL(name, root));
    assert.equal(contents.length, evidence.bytes);
    assert.equal(createHash('sha256').update(contents).digest('hex'), evidence.sha256);
  }
});

test('invalid associations, invented missing observations and undeclared paths are rejected', () => {
  const wrong = structuredClone(data);
  wrong.orbital_pairs[0].products.ndvi.second = wrong.orbital_pairs[1].products.ndvi.second;
  assert.throws(() => validateLabData(wrong, manifest), /imagem não corresponde/);
  const falseObservation = structuredClone(data);
  falseObservation.monthly_2025[0].monthly_status = 'not_queried';
  assert.throws(() => validateLabData(falseObservation, manifest), /observação e qualidade incompatíveis/);
  const malicious = structuredClone(manifest);
  malicious.files['../secret.env'] = manifest.files['data.json'];
  assert.throws(() => validateLabManifest(malicious), /arquivo ou identidade inválida/);
});

test('measured spatial and thermal sensitivity use their own provenance and paired metrics', () => {
  assert.equal(data.sensitivity.temperature.macro.length, 12);
  assert.notEqual(data.sensitivity.temperature.protocol_sha256, data.models.protocol_sha256);
  assert.notEqual(data.sensitivity.transfer.protocol_sha256, data.models.protocol_sha256);
  assert.equal(data.sensitivity.transfer.pivot_count, 15);
  assert.equal(data.sensitivity.transfer.macro[0].scored_pivot_months, 150);
  const altered = structuredClone(data);
  altered.sensitivity.temperature.macro[0].macro_rmse = -1;
  assert.throws(() => validateLabData(altered, manifest), /métricas de sensibilidade fora do contrato/);
  const duplicated = structuredClone(data);
  duplicated.expanded_2025.rows[1] = duplicated.expanded_2025.rows[0];
  assert.throws(() => validateLabData(duplicated, manifest), /pivô ou mês de cobertura inválido/);
});

test('browser loader rejects a same-length payload change before evaluation', async t => {
  const altered = Buffer.from(bytes);
  altered[40] ^= 1;
  t.mock.method(globalThis, 'fetch', async url => new Response(url.pathname.endsWith('/manifest.json') ? JSON.stringify(manifest) : altered));
  await assert.rejects(loadLab(new URL('https://aquaclima.invalid/lab/')), /SHA-256 divergente/);
});
