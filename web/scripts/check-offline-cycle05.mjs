import {chromium} from '@playwright/test';
import {spawn,execFile} from 'node:child_process';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';
import {createHash} from 'node:crypto';

const root = fileURLToPath(new URL('../',import.meta.url));
const bundle = resolve(process.argv[2]);
const reportPath = resolve(process.argv[3]);
const report = JSON.parse(await readFile(resolve(bundle,'MANIFESTO.json')));
const scienceInventory = report.inventarios?.['lab/cycle04/manifest.json'] ?? report.edicao_cientifica_sha256;
const viewsInventory = report.inventarios?.['lab/cycle05/manifest.json'] ?? report.apresentacao_sha256;
const lab = resolve(bundle,'offline/FTL-Final-Project/lab/cycle04/manifest.json');
const scientific = JSON.parse(await readFile(lab));
const runner = promisify(execFile);
const service = spawn(process.env.AQUACLIMA_PYTHON || 'python',['-B',resolve(bundle,'offline/servir.py')],{
  windowsHide:true,stdio:['ignore','pipe','ignore'],env:{...process.env,AQUACLIMA_OFFLINE_PORT:'0'},
});
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
let browser;

try {
  const base = await new Promise((resolve,reject) => {
    let output = '';
    const timeout = setTimeout(() => reject(new Error('O servidor extraído não avisou que estava pronto.')),5000);
    service.once('error',error => {clearTimeout(timeout); reject(error);});
    service.once('exit',code => {clearTimeout(timeout); reject(new Error(`O servidor extraído saiu com código ${code}.`));});
    service.stdout.on('data',chunk => {
      output += chunk.toString();
      const match = output.match(/http:\/\/127\.0\.0\.1:\d+\/FTL-Final-Project\//);
      if (match) {clearTimeout(timeout); resolve(match[0]);}
    });
  });
  const origin = new URL(base).origin;
  const port = new URL(base).port;
  const served = {};
  for (const name of ['index.html','data/manifest.json','lab/cycle04/manifest.json','lab/cycle05/manifest.json']) {
    const local = sha256(await readFile(resolve(bundle,'offline/FTL-Final-Project',name)));
    const response = await fetch(new URL(name,base));
    if (!response.ok || sha256(Buffer.from(await response.arrayBuffer())) !== local) throw new Error(`${name} diverge dos bytes extraídos.`);
    served[name] = local;
  }
  const cases = [];
  const external = [];
  const errors = [];
  process.env.PLAYWRIGHT_DISABLE_FORCED_CHROMIUM_PROXIED_LOOPBACK = '1';
  browser = await chromium.launch({channel:'msedge',proxy:{server:'http://127.0.0.1:9',bypass:'127.0.0.1,localhost'},args:['--disable-background-networking']});
  const browserVersion = browser.version();
  const address = new URL(base);
  for (const [key,value] of Object.entries({lab_period:'scene',lab_cohort:'30',lab_pivot:'8087',lab_index:'ndvi',lab04_area:'orbital',
    lab04_revision:scientific.files['summary.json'].sha256,lab04_inventory:scienceInventory,
    lab04_views:viewsInventory,lab04_layer:'ndvi',lab04_mode:'swipe',lab04_split:'50',lab04_extent:'fixed'})) address.searchParams.set(key,value);
  address.hash = 'laboratorio';
  async function decode(run) {
    const context = await browser.newContext({viewport:{width:run%2 ? 390 : 1440,height:900},reducedMotion:'reduce',serviceWorkers:'block'});
    try {
      await context.route('**/*',route => {
        const url = new URL(route.request().url());
        if (url.origin === origin) return route.continue();
        external.push(url.origin); return route.abort();
      });
      const page = await context.newPage();
      page.on('pageerror',error => errors.push(error.message));
      await page.goto(address.href);
      if (run%2) await page.getByLabel('Modo de comparação').selectOption('side');
      for (const [layer,name] of [['rgb','RGB'],['false_colour','Falsa cor'],['ndmi','NDMI'],['ndvi','NDVI']]) {
        await page.getByLabel('Camada orbital').selectOption(layer);
        await page.locator(`[alt="${name}, ANA 8087, 2026-10-10"]`).waitFor();
        const images = await page.locator('#lab-cycle04 .lab-orbit-grid img').evaluateAll(async items =>
          Promise.all(items.map(async image => { await image.decode(); return [image.naturalWidth,image.naturalHeight]; })));
        if (images.length < 2 || images.some(([w,h]) => w !== 42 || h !== 43)) throw new Error(`Imagem de ${layer} fora da grade verificada.`);
        cases.push({run,layer,images:images.length});
      }
    } finally { await context.close(); }
  }
  for (let run=1;run<=8;run+=2) await Promise.all([decode(run),decode(run+1)]);
  await browser.close(); browser = undefined;
  if (external.length || errors.length) throw new Error(`Erro no carregamento repetido ${JSON.stringify({external,errors})}`);
  const results = resolve(root,'node_modules/@playwright/test/cli.js');
  const environment = {...process.env,PORT:port,PLAYWRIGHT_CHANNEL:'msedge',PLAYWRIGHT_OFFLINE_NETWORK:'1',PLAYWRIGHT_JSON_OUTPUT_FILE:reportPath+'.raw'};
  delete environment.PLAYWRIGHT_BASE_URL;
  const args = [results,'test','--workers=2','--retries=0','--reporter=json'];
  let failure;
  try { await runner(process.execPath,args,{cwd:root,windowsHide:true,maxBuffer:10_000_000,env:environment}); }
  catch (error) { failure = error; }
  const {stats} = JSON.parse(await readFile(reportPath+'.raw').catch(() => {throw failure ?? new Error('Relatório Edge ausente.');}));
  const verification = {webgis_sha256:report.webgis?.sha256 ?? report.webgis_sha256,server:'ThreadingHTTPServer do ZIP extraído, HTTP/1.1',
    proved_served_sha256:served,edge:{version:browserVersion,passed:stats.expected,failed:stats.unexpected,flaky:stats.flaky,skipped:stats.skipped,
      total:stats.expected+stats.unexpected+stats.flaky+stats.skipped,duration_ms:Math.round(stats.duration)},
    orbital:{coldContexts:8,layerChecks:cases.length,decodedImages:cases.reduce((sum,row) => sum+row.images,0),external,errors,cases}};
  await writeFile(reportPath,JSON.stringify(verification,null,2)+'\n');
  if (failure) throw new Error(`${stats.unexpected} cenários Edge falharam. Consulte o relatório do navegador.`);
  console.log(`${stats.expected} cenários Edge do pacote extraído e ${cases.length} trocas orbitais verificadas.`);
} finally {
  await browser?.close();
  service.kill();
}
