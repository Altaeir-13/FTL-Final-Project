import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('laboratory map synchronizes the matched cohort, selected month and verified exports', async ({ page }) => {
  await page.goto('./?lab_cohort=30#laboratorio');
  await expect(page.locator('#lab-summary')).toContainText('30 de 30 pivôs com observação');
  await expect(page.locator('#lab-map [role=button][aria-label^="Selecionar pivô ANA"]')).toHaveCount(30);
  await page.getByLabel('Coorte', { exact: true }).selectOption('20');
  await expect(page.locator('#lab-summary')).toContainText('20 de 20 pivôs com observação');
  await page.getByLabel('Coorte', { exact: true }).selectOption('30');
  await page.getByLabel('Recorte', { exact: true }).selectOption('scene-nov');
  await expect(page.locator('#lab-summary')).toContainText('29 de 30 pivôs com observação');
  await page.locator('#lab-climate').selectOption('temperature');
  await expect(page.locator('#lab-cell')).toContainText('NASA POWER / MERRA-2');
  await page.getByLabel('Recorte', { exact: true }).selectOption('2025');
  await page.locator('#lab-month').selectOption('2025-04');
  await page.locator('#lab-pivot-select').selectOption('17373');
  await expect(page.locator('#lab-pivot-title')).toHaveText('ANA 17373');
  await expect(page.locator('#lab-residuals')).toContainText('Desvio experimental');
  await page.locator('#lab-scope').selectOption('outside');
  await expect(page.locator('#lab-model-metrics')).toContainText('45');
  const received = page.waitForEvent('download');
  await page.getByRole('button', { name: 'GeoJSON do recorte' }).click();
  const artifact = JSON.parse(await readFile(await (await received).path(), 'utf8'));
  expect(artifact.features).toHaveLength(10);
  expect(artifact.features.find(f => f.properties.pivot_id === '17373').properties.observation.month).toBe('2025-04');
  await page.reload();
  await expect(page.locator('#lab-pivot-select')).toHaveValue('17373');
  await expect(page.locator('#lab-month')).toHaveValue('2025-04');
});

test('mobile laboratory verifies exact orbital pairs, changes the overlay and fits the viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('./?lab_pivot=17373#laboratorio');
  await page.getByText('Comparar recortes orbitais', { exact: true }).click();
  await expect(page.locator('#lab-orbit-panel')).toBeVisible();
  await expect(page.locator('#lab-first-image')).toHaveAttribute('alt', 'NDVI, pivô ANA 17373, 2025-03-04');
  await expect(page.locator('#lab-second-image')).toHaveAttribute('alt', 'NDVI, pivô ANA 17373, 2025-04-03');
  await page.locator('#lab-swipe').focus();
  await page.keyboard.press('End');
  await expect(page.locator('#lab-second-image')).toHaveCSS('clip-path', 'inset(0px 0px 0px 100%)');
  await page.locator('#lab-orbit-layer').selectOption('ndmi');
  await expect(page.locator('#lab-delta-image')).toHaveAttribute('alt', 'Diferença de NDMI entre 2025-04-03 e 2025-03-04');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
});

test('lab corruption is reported independently of the frozen WebGIS', async ({ page }) => {
  await page.route('**/lab/data.json', async route => {
    const response = await route.fetch();
    const body = await response.body();
    body[40] ^= 1;
    await route.fulfill({ response, body });
  });
  await page.goto('./#laboratorio');
  await expect(page.locator('#lab-load-state')).toContainText('SHA-256 divergente');
  await expect(page.locator('#kpi-observations')).toHaveText('256');
  await expect(page.locator('#lab-open')).toBeEnabled();
});

test('research comparisons preserve the selected index and matched months', async ({ page }) => {
  await page.goto('./?lab_period=2025&lab_index=ndmi&lab_scope=outside#laboratorio');
  const disclosure = page.getByText('Temperatura e transferência entre pivôs', { exact: true });
  await disclosure.focus();
  await page.keyboard.press('Enter');
  const temperature = page.getByRole('table', { name: 'Temperatura antecedente · NDMI · 2025' });
  const transfer = page.getByRole('table', { name: 'Transferência territorial · NDMI · 2025' });
  await expect(temperature).toContainText('Ridge com chuva e temperatura');
  await expect(temperature).toContainText('45');
  await expect(transfer).toContainText('Mediana sazonal');
  await expect(transfer).toContainText('105');
  await page.locator('#lab-index').selectOption('ndvi_median');
  await expect(page.getByRole('table', { name: 'Transferência territorial · NDVI · 2025' })).toBeVisible();
});

test('annual expansion keeps the uncovered January pivot and exports all twenty features', async ({ page }) => {
  await page.goto('./?lab_period=2025&lab_cohort=20&lab_month=2025-01&lab_pivot=12913#laboratorio');
  await expect(page.locator('#lab-summary')).toContainText('17 de 20 pivôs com observação');
  await expect(page.locator('#lab-pivot-title')).toHaveText('ANA 12913');
  await expect(page.locator('#lab-pivot-details')).toContainText('Sem observação aceita. Lote completo');
  await expect(page.locator('#lab-cell')).toContainText('CHIRPS');
  const received = page.waitForEvent('download');
  await page.getByRole('button', { name: 'GeoJSON do recorte' }).click();
  const geo = JSON.parse(await readFile(await (await received).path(), 'utf8'));
  expect(geo.features).toHaveLength(20);
  const missing = geo.features.find(feature => feature.properties.pivot_id === '12913').properties.observation;
  expect(missing.ndvi_median).toBeNull();
  expect(missing.month).toBe('2025-01');
  await page.reload();
  await expect(page.locator('#lab-cohort')).toHaveValue('20');
});
