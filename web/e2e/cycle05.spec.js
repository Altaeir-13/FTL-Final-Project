import {expect,test} from '@playwright/test';
import {readFile} from 'node:fs/promises';

const month = page => page.locator('[data-work-key=month]');
const region = page => page.locator('[data-work-key=region]');
const pivot = page => page.locator('#workspace-pivot-title');
const panel = page => page.locator('#lab-cycle04');

test.beforeEach(async ({context}, info) => {
  const origin = new URL(info.project.use.baseURL).origin;
  await context.route('**/*',route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
});

test('overview uses registered denominators and heavier resources wait for navigation', async ({page}) => {
  const requests = [];
  page.on('request', request => requests.push(new URL(request.url()).pathname));
  await page.goto('./?modo=laboratorio');
  const metrics = page.locator('[data-product-metrics]');
  await expect(metrics).toContainText('1.245 / 1.440');
  await expect(metrics).toContainText('316 / 330');
  await expect(metrics).toContainText('16/11/2026');
  expect(requests.filter(url => /(?:history|anomalies|observatory|models-replay)\.json|cycle05\//.test(url))).toEqual([]);
  await page.locator('a[data-territory-open=guadalupe]').click();
  await expect(region(page)).toHaveValue('guadalupe');
  await expect(page.locator('#territory-map path[role=button]')).toHaveCount(10);
  expect(requests.some(url => url.endsWith('/guadalupe-2025.json'))).toBe(true);
  expect(requests.some(url => url.endsWith('/history.json'))).toBe(false);
});

test('territorial search, synchronized controls, exports and individual climate survive navigation', async ({page}) => {
  await page.goto('./#observatorio');
  await expect(page.locator('#territory-map path[role=button]')).toHaveCount(30);
  await page.getByLabel('Buscar identificador ANA').fill('12957');
  await page.locator('[data-work-pivot="12957"]').press('Enter');
  await expect(pivot(page)).toHaveText('ANA 12957');
  await expect(page.locator('#territory-map path[aria-pressed=true]')).toHaveAttribute('aria-label',/12957/);
  const polygon = page.locator('#territory-map path[aria-label*="ANA 16708"]');
  await polygon.press('Enter');
  await expect(pivot(page)).toHaveText('ANA 16708');
  await expect(polygon).toBeFocused();
  await page.locator('[data-work-pivot="12957"]').press('Enter');
  await month(page).selectOption('2025-08');
  await page.locator('[data-work-key=index]').selectOption('ndmi');
  await page.locator('[data-work-key=layer]').selectOption('agreement');
  await expect(page.locator('[data-work-legend]')).toContainText('Mesmo sentido');
  const geo = page.waitForEvent('download');
  await page.locator('[data-work-export=geojson]').click();
  const {features} = JSON.parse(await readFile(await (await geo).path(),'utf8'));
  expect(features.map(row => [row.properties.pivot_id,row.properties.month])).toEqual([['12957','2025-08']]);
  const csv = page.waitForEvent('download');
  await page.locator('[data-work-export=csv]').click();
  expect(await readFile(await (await csv).path(),'utf8')).toContain('"12957","sao-marcos"');
  await page.locator('[data-work-open]').click();
  await expect(page.locator('[data-work-context]')).toContainText('2025-08 · NDMI');
  await expect(page.locator('[data-wchart=temperature] svg')).toBeVisible();
  await page.locator('[data-work-tab=residuals]').click();
  await expect(page.getByRole('table',{name:'Evidência por modelo'})).toContainText('limiares');
  await page.locator('[data-work-tab=series]').click();
  await expect(page.locator('[data-wchart=rain] svg')).toBeVisible();
  await expect(pivot(page)).toHaveText('ANA 12957');
});

test('the investigation link binds selections and both inventories, the A4 report freezes the original case', async ({page},info) => {
  await page.goto('./#observatorio');
  await expect(page.locator('[data-work-open]')).toBeVisible();
  await month(page).selectOption('2026-10');
  await expect(page.locator('[data-work-context]')).toContainText('2026-10');
  const shared = await page.locator('[data-work-share]').getAttribute('href');
  const original = new URL(shared);
  expect(original.searchParams.get('ac_snapshot')).toMatch(/^[a-f0-9]{64}$/);
  await page.goto(shared);
  await expect(pivot(page)).toHaveText('ANA 8087');
  await expect(month(page)).toHaveValue('2026-10');
  await page.locator('[data-work-sheet]').click();
  const document = page.locator('#evidence-document');
  await expect(document).toContainText(`AQ-${original.searchParams.get('ac_snapshot')}`);
  await expect(document).toContainText('53,08');
  await expect(document).toContainText('0 pixels fora da escala (0%)');
  await expect(document.locator('img')).toHaveCount(1);
  if (original.protocol === 'https:') {
    await expect(document.getByRole('link',{name:'Reabrir a investigação na mesma edição'})).toHaveAttribute('href',shared);
  } else {
    await expect(document.locator('[data-evidence-reopen=offline]')).toHaveText(original.search + original.hash);
  }
  await document.locator('img').evaluate(img => img.decode());
  const frozen = await document.innerHTML();
  await month(page).evaluate(input => { input.value = '2025-08'; input.dispatchEvent(new Event('change',{bubbles:true})); });
  await expect(page.locator('[data-work-context]')).toContainText('2025-08');
  expect(await document.innerHTML()).toBe(frozen);
  await page.pdf({path:info.outputPath('ficha-ana-8087.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true});
  await page.keyboard.press('Escape');
  await expect(page.locator('[data-work-sheet]')).toBeFocused();
  const changed = new URL(shared);
  changed.searchParams.set('ac_pivot','12957');
  await page.goto(changed.href);
  await expect(page.locator('#pivo [role=alert]')).toContainText('Identidade do recorte divergente');
  await expect(page.locator('[data-work-sheet]')).toBeHidden();
  changed.searchParams.set('ac_views','0'.repeat(64));
  await page.goto(changed.href);
  await expect(page.locator('#pivo [role=alert]')).toContainText('outra edição');
  await page.locator('#pivo [role=alert] button').click();
  await expect(page.locator('[data-work-sheet]')).toBeVisible();
  const missing = new URL(shared);
  missing.searchParams.delete('ac_index');
  await page.goto(missing.href);
  await expect(page.locator('#pivo [role=alert]')).toContainText('parâmetros inválidos ou incompletos');
});

test('optical comparison exposes exact clipping, complementary grid and recovered controls', async ({page}) => {
  await page.goto('./?modo=laboratorio');
  await page.locator('.product-bar [data-lab-area=orbital]').click();
  await expect(panel(page).getByText(/1\.246 pixels ficam abaixo/)).toBeVisible();
  await panel(page).getByLabel('Modo de comparação').selectOption('side');
  await expect(panel(page).locator('.cycle04-side-by-side img')).toHaveCount(2);
  await panel(page).getByLabel('Escala da diferença').selectOption('extended');
  await expect(panel(page).getByText(/escala −0,6 a 0,6/)).toBeVisible();
  const download = page.waitForEvent('download');
  await panel(page).getByRole('button',{name:'Baixar ficha orbital de 2026'}).click();
  const report = await readFile(await (await download).path(),'utf8');
  expect(report).toContain('Escala complementar · −0,6 a 0,6');
  expect(report).toContain('0 pixels fora da escala (0%)');
  expect(report).toContain('1.246 pixels ficam abaixo');
  expect(report.match(/data:image\/png;base64,/g)).toHaveLength(3);
  const href = await panel(page).locator('[data-c04-share]').getAttribute('href');
  const shared = new URL(href);
  const sheet = await page.context().newPage();
  await sheet.setContent(report);
  await expect(sheet.getByRole('img',{name:'NDVI, de −1 a 1'})).toBeVisible();
  await expect(sheet.getByRole('img',{name:'Δ índice, de −0,6 a 0,6'})).toBeVisible();
  await expect(sheet.getByRole('row',{name:/2026-07/}).locator('td')).toHaveText(['1,8 mm','0,545','0,403','+0,142']);
  await expect(sheet.getByRole('row',{name:/2026-10/}).locator('td')).toHaveText(['142,3 mm','0,172','0,177','−0,005']);
  if (shared.protocol === 'https:') {
    await expect(sheet.getByRole('link',{name:'Reabrir o comparador e a seleção exportada'})).toHaveAttribute('href',href);
  } else {
    await expect(sheet.locator('[data-evidence-reopen=offline]')).toHaveText(shared.search + shared.hash);
    await expect(sheet.locator('a[href]')).toHaveCount(0);
    expect(new URL(await sheet.locator('[data-evidence-reopen=offline]').textContent(), shared).href).toBe(href);
  }
  await sheet.close();
  await page.goto(href);
  await expect(panel(page).getByLabel('Modo de comparação')).toHaveValue('side');
  await expect(panel(page).getByLabel('Escala da diferença')).toHaveValue('extended');
  await expect(panel(page).locator('.lab-orbit-grid img')).toHaveCount(3);
  expect(await panel(page).locator('.lab-orbit-grid img').evaluateAll(images => images.every(img => img.naturalWidth === 42))).toBe(true);
  const tampered = new URL(href);
  tampered.searchParams.set('lab04_split','205');
  await page.goto(tampered.href);
  await expect(panel(page).getByRole('alert')).toContainText('parâmetros inválidos');
});

test('selection remains coherent during a delayed region change and retries the requested recorte', async ({page}) => {
  await page.goto('./#observatorio');
  await expect(pivot(page)).toHaveText('ANA 8087');
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  await page.route('**/cycle05/guadalupe.geojson',async route => { await gate; await route.fulfill({status:503}); });
  await region(page).selectOption('guadalupe');
  await expect(page.locator('[data-work-status]')).toContainText('Verificando');
  await expect(page.locator('[data-work-export=geojson]')).toBeDisabled();
  await expect(page.locator('[data-work-sheet]')).toBeDisabled();
  await expect(pivot(page)).toHaveText('ANA 8087');
  release();
  await expect(page.locator('#observatorio [role=alert]')).toContainText('HTTP 503');
  await page.unroute('**/cycle05/guadalupe.geojson');
  await page.locator('#observatorio [role=alert] button').click();
  await expect(pivot(page)).toHaveText('ANA 5795');
  await expect(page.locator('[data-work-export=geojson]')).toBeEnabled();
  await expect(page.locator('[data-work-share]')).toHaveAttribute('href',/ac_region=guadalupe/);
});

test('blocked or corrupt derived resources produce retryable states and no silent fallback', async ({page}) => {
  await page.route('**/cycle05/sao-marcos.geojson',route => route.fulfill({status:503}));
  await page.goto('./#observatorio');
  const status = page.locator('#observatorio [role=alert]');
  await expect(status).toContainText('HTTP 503');
  await expect(page.locator('#territory-map')).toBeHidden();
  await page.unroute('**/cycle05/sao-marcos.geojson');
  await status.getByRole('button').click();
  await expect(page.locator('#territory-map path[role=button]')).toHaveCount(30);
  await page.getByLabel('Buscar identificador ANA').fill('999999');
  await expect(page.locator('[data-work-list]')).toContainText('Nenhum pivô');
  await expect(page.locator('[data-work-export=csv]')).toBeDisabled();
});

test('short showcase runs all real cases offline and restores the selected pivot, filters and route', async ({page}) => {
  await page.goto('./#observatorio');
  await expect(region(page)).toBeVisible();
  await region(page).selectOption('guadalupe');
  await expect(page.locator('#territory-map path[role=button]')).toHaveCount(10);
  await page.locator('[data-work-key=index]').selectOption('ndmi');
  await expect(page.locator('[data-work-context]')).toContainText('Guadalupe · 2025-07 · NDMI');
  await page.getByLabel('Buscar identificador ANA').fill('5795');
  await page.locator('#start-showcase').scrollIntoViewIfNeeded();
  const originalScroll = await page.evaluate(() => scrollY);
  await page.locator('#start-showcase').click();
  const dock = page.locator('.demo-dock').filter({has:page.locator('#showcase-title')});
  await expect(dock).toBeVisible();
  await expect(dock.locator('.demo-step-counter')).toHaveText('Passo 1 de 4');
  const advance = dock.locator('[data-demo=next]');
  await advance.click();
  await expect(panel(page).getByRole('heading',{name:/Comparação orbital · ANA 8087/})).toBeVisible();
  await advance.click();
  await expect(panel(page).getByText(/Falta de par na janela/)).toBeVisible();
  await advance.click();
  await expect(panel(page).getByRole('table',{name:/Ablação da chuva em 2025/})).toContainText('Guadalupe');
  await dock.locator('[data-demo=end]').click();
  await expect(dock).toBeHidden();
  await expect(page).toHaveURL(/#observatorio$/);
  await expect(page.locator('[data-work-context]')).toContainText('Guadalupe · 2025-07 · NDMI');
  await expect(page.getByLabel('Buscar identificador ANA')).toHaveValue('5795');
  await expect.poll(() => page.evaluate(y => Math.abs(scrollY-y),originalScroll)).toBeLessThanOrEqual(1);
  await page.locator('#start-showcase').click();
  await expect(page.locator('.demo-dock:not([hidden])')).toHaveCount(1);
  await page.keyboard.press('Escape');
  await expect(dock).toBeHidden();
});

test('complete showcase advances manually through seven steps from the overview', async ({page}) => {
  await page.goto('./#visao-geral');
  await page.locator('#showcase-length').selectOption('full');
  await page.locator('#start-showcase').click();
  const dock = page.locator('.demo-dock').filter({has:page.locator('#showcase-title')});
  await expect(dock.locator('.demo-step-counter')).toHaveText('Passo 1 de 7');
  for (let step=2;step<=7;step++) {
    await dock.locator('[data-demo=next]').click();
    await expect(dock.locator('.demo-step-counter')).toHaveText(`Passo ${step} de 7`);
  }
  await expect(page).toHaveURL(/#proveniencia$/);
  await expect(dock.locator('[data-demo=next]')).toBeDisabled();
  await page.keyboard.press('Escape');
  await expect(dock).toBeHidden();
  await expect(page).toHaveURL(/#visao-geral$/);
  await expect(page.locator('#observatorio')).toBeHidden();
});

for (const width of [320,390,768,1024,1440,1920]) {
  test(`navigation and map remain operable at ${width}px`, async ({page}) => {
    await page.setViewportSize({width,height:850});
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.goto('./?modo=laboratorio');
    const nav = page.locator('.product-bar nav');
    const link = nav.getByRole('link',{name:'Observatório',exact:true});
    await link.focus();
    await expect(link).toBeFocused();
    await link.press('Enter');
    await expect(page.locator('[data-work-open]')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
    expect(await link.evaluate(item => getComputedStyle(item).transitionDuration)).toBe('0s');
    expect(await nav.evaluate(item => item.scrollWidth <= item.clientWidth+1)).toBe(true);
  });
}
