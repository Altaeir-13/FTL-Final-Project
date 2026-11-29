import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { loadCycle04, verifyCycle04Manifest, verifyCycle04Summary } from '../src/cycle04-data.js';

const folder = new URL('../lab/cycle04/',import.meta.url);
const manifest = verifyCycle04Manifest(JSON.parse(await readFile(new URL('manifest.json',folder))));
const summary = verifyCycle04Summary(JSON.parse(await readFile(new URL('summary.json',folder))),manifest);

test('Cycle 04 binds the verified historical snapshot, exact anomaly support and orbital evidence', async () => {
  for (const [name, record] of Object.entries(manifest.files)) {
    const bytes = await readFile(new URL(name,folder));
    assert.deepEqual({bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')},record);
  }
  assert.equal(manifest.files['history.csv'].sha256,summary.history_sha256);
  assert.equal(summary.coverage.cycle03.totals.observed,1090);
  assert.equal(summary.coverage.cycle04.totals.observed - 1090,summary.recovery.new_positions);
  assert.equal(summary.anomalies.cycle03.model_evaluation_positions,704);
  assert.equal(summary.anomalies.cycle03.residual_paired_positions,678);
  assert.equal(summary.anomalies.cycle03.excluded_from_paired.length,26);
  assert.equal(summary.orbital.comparable_pixels,summary.orbital.indices.ndvi.difference.pixels);
  assert.deepEqual(summary.orbital.scenes.map(row => row.date),['2026-07-07','2026-10-10']);
  assert.equal(summary.observatory.coverage.length,11);
  assert.equal(summary.observatory.coverage.at(-1).calendar_month_complete,false);
  assert.equal(summary.observatory.coverage.at(-1).chirps_final,0);
});

test('Cycle 04 browser loader blocks traversal and same-length corruption before exposing the payload', async t => {
  assert.throws(() => verifyCycle04Manifest({...manifest,files:{...manifest.files,'../private.csv':manifest.files['summary.json']}}),/inválido/);
  t.mock.method(globalThis,'fetch',async url => {
    const name = url.pathname.split('/').at(-1);
    const bytes = await readFile(new URL(name,folder));
    if (name === 'summary.json') bytes[10] ^= 1;
    return new Response(bytes);
  });
  await assert.rejects(() => loadCycle04(new URL('https://example.invalid/lab/')), /SHA-256 divergente/);
});
