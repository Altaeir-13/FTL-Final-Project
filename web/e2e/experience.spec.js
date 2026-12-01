import {expect,test} from '@playwright/test';
import {readFile} from 'node:fs/promises';

const history = JSON.parse(await readFile(new URL('../lab/cycle04/history.json',import.meta.url),'utf8'));
const observatory = JSON.parse(await readFile(new URL('../lab/cycle04/observatory.json',import.meta.url),'utf8'));
const format = (value,precision = 3) => value.toLocaleString('pt-BR',{maximumFractionDigits:precision});
const main = page => page.getByRole('main');
const polygon = (page,id) => page.locator(`[data-map-pivot="${id}"]`);
const pivot = (page,id) => page.locator(`[data-work-pivot="${id}"]`);

test.beforeEach(async ({context,baseURL}) => {
  await context.route('**/*',route => new URL(route.request().url()).origin === new URL(baseURL).origin ? route.continue() : route.abort());
});

test('a primeira visita dá acesso às três telas da apresentação com o teclado', async ({page}) => {
  const requests = [];
  page.on('request',request => requests.push(new URL(request.url()).pathname));
  await page.goto('./');
  await expect(main(page).getByRole('heading',{level:1})).toHaveText('Entenda como a vegetação das áreas agrícolas irrigadas muda ao longo do tempo.');
  await expect(page.getByRole('navigation',{name:'Navegação principal'}).getByRole('link')).toHaveText([
    'Início','Áreas estudadas','Investigar uma área','Resultados da pesquisa','Como funciona','Laboratório científico ↗',
  ]);
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link',{name:'Ir para o conteúdo'})).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(main(page)).toBeFocused();
  expect(requests.some(path => /\/(?:history|anomalies|models-replay)\.json$|\/cycle05\//.test(path))).toBe(false);

  await page.getByRole('link',{name:'Explorar áreas estudadas'}).press('Enter');
  await expect(main(page).getByRole('heading',{name:'Áreas estudadas',exact:true})).toBeFocused();
  await expect(page.getByRole('heading',{name:'São Marcos',exact:true})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Guadalupe',exact:true})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Caxias',exact:true})).toBeVisible();
  await expect(page.locator('.territorial-state')).toHaveCount(27);
  await page.getByRole('navigation').getByRole('link',{name:'Início',exact:true}).click();
  await page.getByRole('link',{name:/Investigue um exemplo real/}).click();
  await expect(main(page).getByRole('heading',{level:1})).toBeFocused();
  await page.getByRole('link',{name:/Conhecer os resultados da pesquisa/}).click();
  await expect(main(page).getByRole('heading',{name:'Resultados da pesquisa'})).toBeFocused();
  await expect(page.locator('.field-finding')).toHaveCount(5);
  await page.getByRole('navigation').getByRole('link',{name:'Como funciona'}).click();
  await expect(page.getByRole('heading',{name:'O que é um pivô central?'})).toBeVisible();
  await page.goBack();
  await expect(main(page).getByRole('heading',{name:'Resultados da pesquisa'})).toBeVisible();
});

test('ANA 8087 abre as duas imagens reais, os valores congelados e a ficha orbital original', async ({page}) => {
  await page.goto('./#ana-8087');
  const body = page.locator('[data-case-content]');
  const pair = body.locator('.field-pair');
  await expect(pair.locator('time')).toHaveText(['07/07/2026','10/10/2026']);
  await expect(pair.locator('figcaption strong')).toHaveText(['0,616','0,153']);
  expect(await pair.locator('img').evaluateAll(items => items.map(img => [img.naturalWidth,img.naturalHeight]))).toEqual([[42,43],[42,43]]);
  for (const text of ['1.327 pixels em comum','53,08 hectares comparáveis','0,172','0,177','1,8 mm','142,3 mm']) await expect(body).toContainText(text);
  await expect(body).toContainText('O mês de outubro ficou próximo ao padrão histórico.');
  await body.getByText('Detalhes científicos e ficha original',{exact:true}).click();
  await page.getByRole('link',{name:'Abrir comparador e ficha orbital original'}).click();
  await expect(page.getByRole('heading',{name:'Comparação orbital · ANA 8087'})).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button',{name:'Baixar ficha orbital de 2026'}).click();
  const sheet = await download;
  expect(sheet.suggestedFilename()).toBe('aquaclima-orbital-2026-ana-8087.html');
  expect(await readFile(await sheet.path(),'utf8')).toContain('53,08');
});

test('região, mês, índices e qualidade atualizam valores, cores e opções disponíveis', async ({page}) => {
  await page.goto('./#mapa-das-areas');
  const view = page.getByLabel('O que você deseja visualizar?');
  const month = page.getByRole('combobox',{name:'Mês',exact:true});
  const region = page.getByRole('combobox',{name:'Região',exact:true});
  const status = page.locator('[data-work-status]');
  await expect(polygon(page,'8087')).toHaveCount(1);
  await expect(page.locator('details.work-advanced')).not.toHaveAttribute('open','');
  await expect(view.locator('option[value=residual]')).toHaveCount(1);
  await month.selectOption('2026-07');
  await expect(status).toContainText('julho de 2026');
  await expect(view.locator('option[value=residual]')).toHaveCount(0);
  await view.selectOption('ndvi');
  const july = observatory.find(row => row.pivot_id === '8087' && row.month === '2026-07');
  await expect(pivot(page,'8087')).toContainText(format(july.ndvi_median));
  const julyFill = await polygon(page,'8087').getAttribute('fill');
  await month.selectOption('2026-10');
  const october = observatory.find(row => row.pivot_id === '8087' && row.month === '2026-10');
  await expect(pivot(page,'8087')).toContainText(format(october.ndvi_median));
  await expect(polygon(page,'8087')).not.toHaveAttribute('fill',julyFill);
  const ndvi = await polygon(page,'8087').getAttribute('fill');
  await view.selectOption('ndmi');
  await expect(pivot(page,'8087')).toContainText(format(october.ndmi_median));
  await expect(polygon(page,'8087')).not.toHaveAttribute('fill',ndvi);
  const ndmi = await polygon(page,'8087').getAttribute('fill');
  await view.selectOption('quality');
  await expect(pivot(page,'8087')).toContainText('100%');
  await expect(polygon(page,'8087')).not.toHaveAttribute('fill',ndmi);
  await expect(page.locator('[data-work-legend]')).toContainText('70%');
  await month.selectOption('2026-11');
  await expect(status).toContainText('dados parciais');
  await expect(month.locator('option[value="2026-12"]')).toHaveCount(0);
  await expect(pivot(page,'16708')).toContainText('83,5%');
  await expect(pivot(page,'17382')).toContainText('Sem dados de satélite aceitos');
  await expect(polygon(page,'17382')).toHaveAttribute('stroke-dasharray','3 3');

  await month.selectOption('2025-08');
  await expect(view.locator('option[value=residual]')).toHaveText('Desvios experimentais (NDMI)');
  await view.selectOption('residual');
  await expect(page.locator('[data-work-legend]')).toContainText('−0,6');
  await page.getByText('Filtros avançados e exportações',{exact:true}).click();
  await page.getByLabel('Ver concordância dos modelos').check();
  await expect(status).toContainText('Concordância dos modelos');
  await region.selectOption('guadalupe');
  await expect(page.locator('#territory-map [data-map-pivot]')).toHaveCount(10);
  await expect(view).toHaveValue('coverage');
  await expect(view.locator('option[value=residual]')).toHaveCount(0);
  await expect(page.getByLabel('Ver concordância dos modelos')).toBeHidden();
  await expect(month.locator('option')).toHaveCount(12);
  await month.selectOption('2025-02');
  await expect(pivot(page,'PI:5793')).toContainText('Sem dados de satélite aceitos');
  await pivot(page,'PI:5793').press('Enter');
  await page.getByRole('link',{name:'Investigar ANA 5793'}).click();
  await expect(main(page).getByRole('heading',{name:'ANA 5793',exact:true})).toBeFocused();
  await expect(page.locator('[data-simple-chart]')).toBeVisible();
  await expect(main(page)).toContainText('Nenhuma observação de satélite foi aceita para este mês.');
  await expect(page.locator('.work-simple-facts div').filter({hasText:'Temperatura média do ar'})).toContainText('Indisponível');
  await expect(main(page).getByRole('heading',{name:'Desvios e concordância dos modelos'})).toHaveCount(0);
});

test('a investigação mensal apresenta chuva histórica, imagens na data correta e ficha reabrível', async ({page}) => {
  await page.goto('./#mapa-das-areas');
  const month = page.getByRole('combobox',{name:'Mês',exact:true});
  await expect(month).toHaveValue('2025-07');
  await month.selectOption('2024-02');
  const row = history.find(item => item.pivot_id === '12910' && item.month === '2024-02');
  await pivot(page,'12910').press('Enter');
  await page.getByRole('link',{name:'Investigar ANA 12910'}).click();
  const detail = page.locator('#area-selecionada');
  await expect(detail).toContainText(format(row.ndvi_median));
  await expect(detail).toContainText(`${format(row.precip_mm,1)} mm`);
  await expect(detail.locator('[data-simple-images] time')).toHaveText('28/02/2024');
  await expect(detail.locator('[data-simple-images] img')).toHaveCount(1);
  const link = await detail.getByRole('link',{name:'Reabrir esta investigação compartilhada'}).getAttribute('href');
  await page.goto(link);
  await expect(detail.getByRole('heading',{level:1})).toHaveText('ANA 12910');
  await detail.getByRole('button',{name:'Abrir ficha de investigação (A4)'}).click();
  await expect(page.locator('#evidence-document')).toContainText('ANA 12910');
  await page.keyboard.press('Escape');
  await expect(detail.getByRole('button',{name:'Abrir ficha de investigação (A4)'})).toBeFocused();
});

for (const width of [320,390,768,1440]) {
  test(`navegação, caso e mapa cabem em ${width} px com conexões externas bloqueadas`, async ({page,baseURL}) => {
    const errors = [], external = [];
    page.on('pageerror',error => errors.push(error.message));
    page.on('request',request => {
      const url = new URL(request.url());
      if (/^https?:$/.test(url.protocol) && url.origin !== new URL(baseURL).origin) external.push(url.href);
    });
    await page.setViewportSize({width,height:900});
    const fits = async () => expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width + 1);
    await page.goto('./');
    await expect(page.locator('.field-hero img')).toBeVisible();
    await fits();
    await page.getByRole('link',{name:/Investigue um exemplo real/}).click();
    await expect(page.locator('.field-pair img')).toHaveCount(2);
    expect(await page.locator('.field-pair img').evaluateAll(images => images.every(img => {
      const picture = img.getBoundingClientRect();
      const frame = img.parentElement.getBoundingClientRect();
      return picture.top >= frame.top && picture.bottom <= frame.bottom;
    }))).toBe(true);
    await fits();
    await page.getByRole('link',{name:'Investigar outra área'}).click();
    await expect(page.getByRole('combobox',{name:'Região',exact:true})).toBeVisible();
    await fits();
    await page.getByRole('navigation').getByRole('link',{name:'Resultados da pesquisa'}).click();
    await expect(page.locator('.field-finding')).toHaveCount(5);
    await fits();
    expect(external).toEqual([]);
    expect(errors).toEqual([]);
  });
}
