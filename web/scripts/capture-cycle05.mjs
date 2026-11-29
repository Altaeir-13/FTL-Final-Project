import { chromium } from '@playwright/test';
import { spawn, execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { verifyDist } from './verify-dist.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const stage = process.argv[2];
if (!['antes', 'depois'].includes(stage)) throw new Error('Informe antes ou depois.');
const alternateOutput = process.env.AQUACLIMA_CAPTURE_OUTPUT;
const output = resolve(root, alternateOutput ?? '../build/cycle05/auditoria', stage);
const port = process.env.PORT ?? '4215';
const address = `http://127.0.0.1:${port}/FTL-Final-Project/`;
const server = spawn(process.execPath, ['serve.mjs'], {cwd:root, env:{...process.env, PORT:port}, windowsHide:true, stdio:'ignore'});
const artifact = await verifyDist(resolve(root, 'dist'));
const captures = [];
const outside = [];
const pageErrors = [];
const profiles = [];
let browser;

try {
  await mkdir(output, {recursive:true});
  for (let attempt = 0; ; attempt++) {
    try { if ((await fetch(address)).ok) break; } catch { /* server startup */ }
    if (attempt === 30) throw new Error('Servidor da auditoria indisponível no loopback.');
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  browser = await chromium.launch({channel:'msedge', args:['--disable-background-networking']});
  async function session(width) {
    const context = await browser.newContext({viewport:{width,height:width <= 768 ? 844 : 1000}, reducedMotion:'reduce', serviceWorkers:'block'});
    await context.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin === new URL(address).origin) return route.continue();
      outside.push(url.origin);
      return route.abort();
    });
    const page = await context.newPage();
    page.on('pageerror', error => pageErrors.push(error.message));
    return page;
  }
  async function capture(page, name, selector) {
    if (selector) await page.locator(selector).first().evaluate(element => element.scrollIntoView({block:'start',behavior:'instant'}));
    const filename = `${name}.jpg`;
    await page.screenshot({path:resolve(output, filename), quality:86});
    captures.push({filename, viewport:page.viewportSize(), ...await page.evaluate(() => ({
      scrollWidth:document.documentElement.scrollWidth, scrollY:Math.round(scrollY),
    }))});
  }
  const labURL = '?lab_pivot=8087&lab_period=2025#laboratorio';
  for (const width of [320,390,768,1024,1440,1920]) {
    const page = await session(width);
    await page.goto(address);
    await page.locator('#investigation-a').waitFor();
    if (stage === 'depois') {
      await page.locator('[data-product-metrics] dl').waitFor();
      await page.locator('[data-product-preview] img').waitFor({state:'attached'});
    }
    await capture(page, `inicio-${width}`);
    if (stage === 'antes') await capture(page, `mapa-${width}`, '#territorio');
    else {
      await page.locator('a[href="#observatorio"]').first().click();
      await page.locator('#territory-map').waitFor();
      await page.locator('#territory-map path[role=button]').first().waitFor({state:'attached'});
      await capture(page, `mapa-${width}`, '#observatorio');
    }
    if (width === 320 || width === 390) {
      await page.goto(address + labURL);
      await page.locator('#lab-summary').waitFor();
      await page.locator('#lab-cycle04 > summary').click();
      await page.locator('[data-c04-area=orbital]').click();
      await page.locator('[data-cycle04-content] .lab-orbit-grid img').first().waitFor({state:'attached'});
      await capture(page, `orbital-${width}`, '#lab-c04-title');
    }
    await page.context().close();
  }

  const page = await session(1440);
  const measure = async (action, ready) => {
    const start = performance.now();
    await action();
    await ready();
    return Math.round(performance.now() - start);
  };
  for (let run = 0; run < 3; run++) {
    const current = await session(1440);
    const cdp = await current.context().newCDPSession(current);
    const start = performance.now();
    await current.goto(address, {waitUntil:'commit'});
    await current.locator('#map path[role=button]').first().waitFor({state:'attached'});
    const mapMs = Math.round(performance.now() - start);
    await current.locator('#investigation-a').waitFor({state:'attached'});
    const filtersMs = Math.round(performance.now() - start);
    const initial = await current.evaluate(() => {
      const resources = [performance.getEntriesByType('navigation')[0], ...performance.getEntriesByType('resource')];
      return { requests:resources.length, transferred:resources.reduce((sum,row) => sum+row.transferSize,0), decoded:resources.reduce((sum,row) => sum+row.decodedBodySize,0) };
    });
    let productMapMs, productResources;
    if (stage === 'depois') {
      await current.locator('[data-product-metrics] dl').waitFor();
      await current.locator('[data-product-preview] img').waitFor({state:'attached'});
      productResources = await current.evaluate(() => {
        const resources = [performance.getEntriesByType('navigation')[0], ...performance.getEntriesByType('resource')];
        return {requests:resources.length,transferred:resources.reduce((sum,row) => sum+row.transferSize,0),decoded:resources.reduce((sum,row) => sum+row.decodedBodySize,0)};
      });
      productMapMs = await measure(() => current.locator('a[href="#observatorio"]').first().click(),
        () => current.locator('[data-work-open]').waitFor());
    }
    const pivotMs = await measure(() => current.locator('#pivot-select').selectOption('16708',{force:true}),
      () => current.waitForFunction(() => document.querySelector('#selected-id').textContent === '16708'));
    await current.goto(address + labURL);
    await current.locator('#lab-summary').waitFor();
    await current.locator('#lab-cycle04 > summary').click();
    const chartsMs = await measure(() => current.locator('[data-c04-history] > summary').click(),
      () => current.locator('[data-c04-history-chart] svg').first().waitFor());
    const orbitalMs = await measure(() => current.locator('[data-c04-area=orbital]').click(),
      () => current.waitForFunction(() => {
        const imgs = [...document.querySelectorAll('[data-cycle04-content] img')];
        return imgs.length > 0 && imgs.every(img => img.complete && img.naturalWidth > 0);
      }));
    profiles.push({mapMs,filtersMs,initial,productMapMs,productResources,pivotMs,chartsMs,orbitalMs,heapBytes:(await cdp.send('Runtime.getHeapUsage')).usedSize});
    await current.context().close();
  }

  await page.goto(address);
  await page.locator('#investigation-a').waitFor();
  await page.locator('#investigation-region').selectOption('guadalupe-pi');
  await capture(page, 'selecao-regiao', '#investigacao');
  await page.locator('#investigation-pivot').selectOption('PI:5795');
  await page.locator('#investigation-a').selectOption('2023-07-18');
  await page.locator('#investigation-b').selectOption('2024-07-22');
  await capture(page, 'selecao-pivo', '#investigacao');
  await capture(page, 'investigacao', '#analysis-title');
  await page.locator('#generate-evidence').click();
  await page.locator('#evidence-report img').evaluateAll(imgs => Promise.all(imgs.map(img => img.decode())));
  await capture(page, 'ficha');
  await page.pdf({path:resolve(output,'ficha-guadalupe.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true});
  await page.goto(address + labURL);
  await page.locator('#lab-summary').waitFor();
  await capture(page, 'laboratorio', '#laboratorio');
  await page.locator('#lab-cycle04 > summary').click();
  await page.locator('[data-c04-history] > summary').click();
  await page.locator('[data-c04-history-chart] svg').first().waitFor();
  await capture(page, 'series-historicas', '[data-c04-history]');
  for (const [area,name] of [['observatory','observatorio-2026'],['anomalies','anomalias'],['orbital','centro-orbital'],['radar','sentinel-1'],['regional','transferencia']]) {
    if (area === 'orbital' && await page.locator('#lab-pivot-select').inputValue() !== '8087') {
      await page.locator('#lab-pivot-select').selectOption('8087');
      await page.waitForFunction(() => document.querySelector('.cycle04-selection')?.textContent.includes('ANA 8087'));
    }
    await page.locator(`[data-c04-area=${area}]`).click();
    await page.locator(`[data-c04-area=${area}][aria-pressed=true]`).waitFor();
    await page.locator('[data-cycle04-content] img').evaluateAll(imgs => Promise.all(imgs.map(img => img.decode())));
    await capture(page, name, '#lab-c04-title');
    if (area === 'orbital') {
      await page.getByLabel('Divisão orbital entre datas').press('ArrowRight');
      await capture(page, 'comparador-temporal', '[data-cycle04-content] figure');
      if (stage === 'depois') {
        await page.getByLabel('Modo de comparação').selectOption('side');
        await page.locator('.cycle04-side-by-side img').first().waitFor();
        await page.getByLabel('Escala da diferença').selectOption('extended');
        await page.getByText(/escala −0,6 a 0,6/).waitFor();
        await capture(page, 'orbital-complementar', '#lab-c04-title');
        const downloaded = page.waitForEvent('download');
        await page.getByRole('button',{name:'Baixar ficha orbital de 2026'}).click();
        const contents = await readFile(await (await downloaded).path(),'utf8');
        if (alternateOutput) await writeFile(resolve(output,'ficha-orbital-ana-8087.html'),contents);
        const sheet = await page.context().newPage();
        await sheet.setContent(contents);
        await sheet.locator('img').evaluateAll(images => Promise.all(images.map(image => image.decode())));
        await sheet.pdf({path:resolve(output,'ficha-orbital-ana-8087.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true});
        await capture(sheet,'ficha-orbital-complementar');
        await sheet.close();
      }
    }
    if (area === 'anomalies') {
      await page.locator('[data-c04-demo]').first().click();
      await capture(page, 'concordancia', '.cycle04-investigation');
    }
  }
  await page.goto(address + '?lab_pivot=12910&lab_period=2025#laboratorio');
  await page.locator('#lab-cycle04 > summary').click();
  await page.locator('[data-c04-area=orbital]').click();
  await page.getByRole('heading',{name:'Evidências orbitais · ANA 12910'}).waitFor();
  await capture(page, 'sem-imagem', '#lab-c04-title');

  if (stage === 'depois') {
    await page.goto(address+'#observatorio');
    await page.locator('[data-work-open]').waitFor();
    await page.locator('[data-work-key=region]').selectOption('guadalupe');
    await page.waitForFunction(() => document.querySelectorAll('#territory-map path[role=button]').length === 10);
    await capture(page,'observatorio-guadalupe','#observatorio');
    await page.locator('[data-work-key=region]').selectOption('sao-marcos');
    await page.waitForFunction(() => document.querySelectorAll('#territory-map path[role=button]').length === 30);
    await page.locator('[data-work-key=month]').selectOption('2026-10');
    await page.waitForFunction(() => document.querySelector('[data-work-context]').textContent.includes('2026-10'));
    await page.locator('[data-work-open]').click();
    await capture(page,'investigacao-integrada','#pivo');
    await page.locator('[data-work-sheet]').click();
    await page.locator('#evidence-report img').evaluateAll(imgs => Promise.all(imgs.map(img => img.decode())));
    await page.locator('#evidence-report[open]').waitFor();
    await capture(page,'ficha-integrada');
    await page.pdf({path:resolve(output,'ficha-ana-8087.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true});
    await page.keyboard.press('Escape');
    await page.locator('[data-work-key=month]').selectOption('2025-08');
    await page.getByLabel('Buscar identificador ANA').fill('12957');
    await page.locator('[data-work-pivot="12957"]').click();
    await page.locator('[data-work-open]').click();
    await page.locator('[data-work-sheet]').click();
    await page.locator('#evidence-report[open]').waitFor();
    await page.pdf({path:resolve(output,'ficha-ana-12957.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true});
    await page.keyboard.press('Escape');
    await page.locator('#start-showcase').click();
    await page.locator('#showcase-title').waitFor();
    await capture(page,'demonstracao-guiada');
    await page.keyboard.press('Escape');
  }

  const states = await session(1440);
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  await states.route('**/data/manifest.json', async route => {
    await gate;
    await route.fulfill({status:503, body:'Indisponível durante a auditoria'});
  });
  await states.goto(address, {waitUntil:'domcontentloaded'});
  await states.locator('.initial-state').waitFor();
  await capture(states, 'carregamento');
  release();
  await states.locator('.load-error').waitFor();
  await capture(states, 'erro-http-503');
  const {directory,...portableArtifact} = artifact;
  await writeFile(resolve(output,'auditoria.json'),JSON.stringify({stage, revision:execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim(),
    browser:`Edge / Chromium ${browser.version()}`, artifact:portableArtifact, profiles, captures, outside, pageErrors},null,2)+'\n');
  if (outside.length || pageErrors.length) throw new Error(`Rede externa ou erros de página: ${JSON.stringify({outside,pageErrors})}`);
  console.log(`${stage}: ${captures.length} capturas e ${profiles.length} perfis em ${output}`);
} finally {
  await browser?.close();
  server.kill();
}
