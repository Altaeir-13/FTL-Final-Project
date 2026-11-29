import {chromium} from '@playwright/test';
import {spawn} from 'node:child_process';
import {writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const web = fileURLToPath(new URL('../',import.meta.url));
const baseline = resolve(process.argv[2]);
const output = resolve(process.argv[3]);
const servers = [[baseline,'4321'],[web,'4322']].map(([cwd,PORT]) => ({child:spawn(process.execPath,['serve.mjs'],{
  cwd,env:{...process.env,PORT},stdio:'ignore',windowsHide:true,
}),base:`http://127.0.0.1:${PORT}/FTL-Final-Project/`}));
let browser;

try {
  for (const {base} of servers) {
    for (let attempt=0;;attempt++) {
      try { if ((await fetch(base)).ok) break; } catch { /* starting */ }
      if (attempt === 30) throw new Error('Servidor local indisponível.');
      await new Promise(resolve => setTimeout(resolve,100));
    }
  }
  browser = await chromium.launch({channel:'msedge',args:['--disable-background-networking']});
  const readings = {};
  async function profile(address,after,viewport) {
    const context = await browser.newContext({viewport,reducedMotion:'reduce',serviceWorkers:'block'});
    try {
      await context.route('**/*',route => new URL(route.request().url()).origin === new URL(address).origin ? route.continue() : route.abort());
      const page = await context.newPage();
      const cdp = await context.newCDPSession(page);
      const ms = start => Math.round(performance.now()-start);
      let start = performance.now();
      await page.goto(address,{waitUntil:'commit'});
      await page.locator('#map path[role=button]').first().waitFor({state:'attached'});
      const map = ms(start);
      await page.locator('#investigation-a').waitFor({state:'attached'});
      const filters = ms(start);
      const initial = await page.evaluate(() => {
        const resources = [performance.getEntriesByType('navigation')[0], ...performance.getEntriesByType('resource')];
        return {requests:resources.length,transferred:resources.reduce((sum,item) => sum+item.transferSize,0)};
      });
      start = performance.now();
      await page.locator('#pivot-select').selectOption('16708',{force:true});
      await page.waitForFunction(() => document.querySelector('#selected-id').textContent === '16708');
      const pivot = ms(start);
      let territory, investigation;
      if (after) {
        await page.locator('[data-product-preview] img').waitFor({state:'attached'});
        start = performance.now();
        await page.locator('.product-bar a[href="#observatorio"]').click();
        await page.locator('[data-work-open]').waitFor();
        territory = ms(start);
        start = performance.now();
        await page.locator('[data-work-open]').click();
        await page.locator('[data-wchart="ndvi"] svg').waitFor();
        investigation = ms(start);
      } else {
        start = performance.now();
        await page.locator('.nav-link[href="#investigacao"]').click();
        await page.locator('#investigation-a').waitFor();
        investigation = ms(start);
      }
      await page.goto(address+'?lab_period=2025&lab_pivot=8087#laboratorio');
      await page.locator('#lab-cycle04 > summary').click();
      start = performance.now();
      await page.locator('[data-c04-history] > summary').click();
      await page.locator('[data-c04-history-chart] svg').first().waitFor();
      const chart = ms(start);
      start = performance.now();
      await page.locator('[data-c04-area=orbital]').click();
      await page.waitForFunction(() => {
        const images = [...document.querySelectorAll('#lab-cycle04 .lab-orbit-grid img')];
        return images.length === 3 && images.every(img => img.complete && img.naturalWidth > 0);
      });
      return {map,filters,pivot,territory,chart,investigation,initial,orbital:ms(start),heap:(await cdp.send('Runtime.getHeapUsage')).usedSize};
    } finally { await context.close(); }
  }
  for (const [width,height,count] of [[1440,1000,5],[390,844,3]]) {
    readings[width] = {antes:[],depois:[],viewport:{width,height}};
    for (let pass=0;pass<count;pass++) {
      const order = pass%2 ? [1,0] : [0,1];
      for (const slot of order) readings[width][slot ? 'depois' : 'antes'].push(await profile(servers[slot].base,slot===1,{width,height}));
    }
  }
  await writeFile(output,JSON.stringify({edge:browser.version(),readings},null,2)+'\n');
  console.log('Dezesseis perfis alternados concluídos.');
} finally {
  await browser?.close();
  for (const {child} of servers) child.kill();
}
