import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {verifyCycle05} from '../src/cycle05-data.js';

const lab = new URL('../lab/',import.meta.url);
const raw = name => readFile(new URL(name,lab));
const json = async name => JSON.parse(await raw(name));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

test('product views bind both original cohorts, the regional calendar and the native orbital mask', async () => {
  const source = sha(await raw('cycle04/manifest.json'));
  const manifest = verifyCycle05(await json('cycle05/manifest.json'),source);
  const products = await Promise.all(Object.entries(manifest.files).map(async ([name,entry]) => {
    const bytes = await raw(`cycle05/${name}`);
    assert.equal(bytes.length,entry.bytes);
    assert.equal(sha(bytes),entry.sha256);
    return [name,bytes];
  }));
  const files = Object.fromEntries(products);
  const sample = name => JSON.parse(files[name]);
  const summary = await json('cycle04/summary.json');
  assert.equal(sample('sao-marcos.geojson').features.length,summary.observatory.pivots);
  assert.equal(sample('guadalupe.geojson').features.length,summary.regional.pivots);
  const calendar = sample('guadalupe-2025.json').rows;
  assert.equal(calendar.length,summary.regional.potential);
  assert.equal(calendar.filter(row => row.monthly_status === 'ok').length,summary.regional.observed);
  assert.equal(calendar.reduce((total,row) => total+row.n_accepted_scenes,0),198);
  for (const {asset,above,below,common_pixels,limit} of Object.values(sample('orbital-display.json'))) {
    assert.equal(common_pixels,summary.orbital.common_valid_pixels);
    assert.ok(above+below > 0 && above+below < common_pixels);
    assert.equal(limit,.6);
    assert.deepEqual([...files[asset].subarray(16,24)],[0,0,0,42,0,0,0,43]);
  }
});

test('product inventory rejects a different baseline, path aliases and incomplete inventories', async () => {
  const manifest = await json('cycle05/manifest.json');
  const baseline = manifest.science_inventory_sha256;
  assert.throws(() => verifyCycle05(manifest,'f'.repeat(64)),/diverge/);
  assert.throws(() => verifyCycle05({...manifest,files:{}},baseline),/diverge/);
  assert.throws(() => verifyCycle05({...manifest,files:{...manifest.files,'../private.csv':manifest.files['climate.json']}},baseline),/diverge/);
});
