import { expect, test } from '@playwright/test';

const picker = page => page.getByRole('group',{name:'Modo de interface'});
const simple = page => picker(page).getByRole('button',{name:'Simplificado',exact:true});
const technical = page => picker(page).getByRole('button',{name:'Técnico',exact:true});
const control = (page,key) => page.locator(`[data-work-key=${key}]`);

test.beforeEach(async ({context,baseURL}) => {
  const origin = new URL(baseURL).origin;
  await context.route('**/*',route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
});

test('padrão simplificado, troca no mesmo documento, histórico e preferência local', async ({page}) => {
  const errors = [];
  page.on('pageerror',error => errors.push(error.message));
  await page.goto('./');
  await expect(simple(page)).toHaveAttribute('aria-pressed','true');
  await page.evaluate(() => { window.aquaTestDocument = true; });
  await technical(page).press('Enter');
  await expect(technical(page)).toHaveAttribute('aria-pressed','true');
  await expect(page).toHaveURL(/modo=tecnico.*#visao-geral$/);
  expect(await page.evaluate(() => window.aquaTestDocument)).toBe(true);
  await page.goBack();
  await expect(simple(page)).toHaveAttribute('aria-pressed','true');
  await page.goForward();
  await expect(technical(page)).toHaveAttribute('aria-pressed','true');
  expect(await page.evaluate(() => window.aquaTestDocument)).toBe(true);
  await page.goto('./');
  await expect(technical(page)).toHaveAttribute('aria-pressed','true');
  await page.goto('./?modo=simples');
  await expect(simple(page)).toHaveAttribute('aria-pressed','true');
  await page.goto('./?modo=tecnico#laboratorio');
  await expect(page.getByText('Glossário científico',{exact:true})).toBeVisible();
  expect(errors).toEqual([]);
});

test('região, pivô, mês e índice acompanham o mapa e a investigação nos dois sentidos', async ({page}) => {
  await page.goto('./?modo=simples#mapa-das-areas');
  await control(page,'region').selectOption('guadalupe');
  await expect(page.locator('[data-work-pivot="PI:5793"]')).toBeVisible();
  await control(page,'month').selectOption('2025-02');
  await control(page,'view').selectOption('ndmi');
  await page.locator('[data-work-pivot="PI:5793"]').press('Enter');
  await expect(page.locator('[data-work-selection]')).toContainText('ANA 5793');
  await technical(page).click();
  await expect(control(page,'region')).toHaveValue('guadalupe');
  await expect(control(page,'month')).toHaveValue('2025-02');
  await expect(control(page,'index')).toHaveValue('ndmi');
  await expect(page.locator('[data-work-pivot="PI:5793"]')).toHaveAttribute('aria-pressed','true');
  await control(page,'month').selectOption('2025-08');
  await control(page,'index').selectOption('ndvi');
  await expect(page.locator('[data-work-context]')).toContainText('2025-08 · NDVI');
  await page.getByRole('link',{name:'Investigar ANA 5793'}).click();
  await expect(page).toHaveURL(/#pivo$/);
  await simple(page).click();
  await expect(page.locator('#workspace-pivot-title')).toHaveText('ANA 5793');
  await expect(page.locator('[data-work-context]')).toHaveText('Guadalupe · agosto de 2025');
  await expect(page.locator('[data-simple-chart]')).toBeVisible();
  await expect(page.locator('.work-simple-detail').getByText('Índice de vegetação (NDVI)',{exact:true})).toBeVisible();
  await page.getByRole('link',{name:'Voltar ao mapa'}).click();
  await expect(control(page,'view')).toHaveValue('ndvi');
});

test('links científicos anteriores abrem a edição correta apesar da preferência simplificada', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('aquaclima.modo','simples'));
  await page.goto('./?modo=laboratorio#observatorio');
  await expect(technical(page)).toHaveAttribute('aria-pressed','true');
  await control(page,'month').selectOption('2026-10');
  await expect(page.locator('[data-work-context]')).toContainText('2026-10');
  const shared = await page.locator('[data-work-share]').getAttribute('href');
  expect(new URL(shared).searchParams.get('ac_snapshot')).toMatch(/^[a-f0-9]{64}$/);
  await page.goto(shared);
  await expect(page).toHaveURL(/#pivo$/);
  await expect(technical(page)).toHaveAttribute('aria-pressed','true');
  await expect(page.locator('#workspace-pivot-title')).toHaveText('ANA 8087');
  await expect(control(page,'month')).toHaveValue('2026-10');
});

for (const width of [320,390,1440]) {
  test(`seletor e caso orbital funcionam em ${width} px sem recursos externos`, async ({page,baseURL}) => {
    const errors = [], external = [];
    page.on('pageerror',error => errors.push(error.message));
    page.on('request',request => {
      const url = new URL(request.url());
      if (/^https?:$/.test(url.protocol) && url.origin !== new URL(baseURL).origin) external.push(url.href);
    });
    await page.setViewportSize({width,height:880});
    await page.goto('./#ana-8087');
    await expect(page.locator('.field-pair img')).toHaveCount(2);
    const fits = async () => expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width + 1);
    await fits();
    await technical(page).click();
    await expect(technical(page)).toHaveAttribute('aria-pressed','true');
    await expect(page.locator('[data-work-context]')).toContainText('2026-10 · NDVI');
    await fits();
    await simple(page).click();
    await expect(simple(page)).toHaveAttribute('aria-pressed','true');
    await expect(page.locator('[data-simple-images] time')).toHaveText('10/10/2026');
    await fits();
    expect(errors).toEqual([]);
    expect(external).toEqual([]);
  });
}
