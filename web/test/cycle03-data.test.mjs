import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { validateCycle03, validateCycle03Manifest } from '../src/cycle03-data.js';

const read = async name => JSON.parse(await readFile(new URL(`../lab/${name}`, import.meta.url), 'utf8'));

test('the separate research package preserves coverage and common-pixel evidence', async () => {
  const manifest = validateCycle03Manifest(await read('cycle03-manifest.json'));
  const research = validateCycle03(await read('cycle03.json'), manifest);
  assert.equal(research.coverage[30].totals.potential, 1440);
  assert.equal(research.residual_sensitivity.preserved_flags, 15);
  assert.equal(research.history.positions.length, 1440);
  assert.equal(research.spatial.cases.find(item => item.pivot_id === '17373').comparable_pixels, 697);
  const broken = structuredClone(research);
  broken.spatial.cases[0].rgb[0].asset = research.spatial.cases[1].rgb[0].asset;
  assert.throws(() => validateCycle03(broken, manifest), /imagem fora do par/);
  const incompatible = structuredClone(research);
  const gap = incompatible.history.positions.find(row => row.monthly_status !== 'ok');
  gap.ndvi_median = 0;
  assert.throws(() => validateCycle03(incompatible, manifest), /posição territorial inválida/);
  const stale = structuredClone(research);
  stale.coverage[stale.development.cohort_size].monthly_sha256 = 'f'.repeat(64);
  assert.throws(() => validateCycle03(stale, manifest), /bases distintas/);
  assert.throws(() => validateCycle03Manifest({...manifest, files: {...manifest.files,
    '../private.json': {sha256:'0'.repeat(64), bytes:1}}}), /asset ou hash inválido/);
});
