import {expect,test} from '@playwright/test';

const regional = '**/regions/catalog.json';
const orbital = page => page.getByRole('link',{name:'Centro orbital',exact:true});
const laboratory = page => page.getByRole('link',{name:'Laboratório científico',exact:true});
const panel = page => page.locator('#lab-cycle04');
const orbitalTitle = page => panel(page).getByRole('heading',{name:'Comparação orbital · ANA 8087'});
const modelsTitle = page => panel(page).getByRole('heading',{name:/^Experimentos · /});
const inventory = '487517f974e5131760b698007e04c5b3469b7f5b2186c9a8718321f2fee4910e';
const views = '98a75b582cea518a0a98d0e57a2e744f93fb20f89d54b25073717263b1aea2ba';
const revision = 'dbba5abc04c76365f9665acfebc96c8ac21df6ea0352dd3b060726cb1adc373e';

async function holdResponse(page, pattern) {
  let arrived, release, handled;
  const received = new Promise(resolve => { arrived = resolve; });
  const held = new Promise(resolve => { release = resolve; });
  await page.context().route(pattern, route => {
    handled = held.then(response => response ? route.fulfill(response) : route.continue());
    arrived();
    return handled;
  }, {times:1});
  return {received,release(response) { release(response); return handled; }};
}

async function withPendingCatalog(page, path, exercise) {
  const catalog = await holdResponse(page,regional);
  try {
    await page.goto(path,{waitUntil:'domcontentloaded'});
    await catalog.received;
    await expect(page.locator('.regional-loading')).toBeVisible();
    await exercise(catalog);
  } finally {
    await catalog.release();
  }
}

async function expectComparison(page) {
  await expect(panel(page)).toHaveAttribute('open','');
  await expect(orbitalTitle(page)).toBeVisible();
  await expect(panel(page).getByText('53,08 ha',{exact:false})).toBeVisible();
  const images = panel(page).locator('.lab-orbit-grid img');
  await expect(images).toHaveCount(3);
  expect(await images.evaluateAll(items => Promise.all(items.map(async image => {
    await image.decode();
    return [image.naturalWidth,image.naturalHeight];
  })))).toEqual([[42,43],[42,43],[42,43]]);
}

test.beforeEach(async ({context}, info) => {
  const origin = new URL(info.project.use.baseURL).origin;
  await context.route('**/*',route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
});

for (const width of [1440,390,320]) {
  test.describe(`cold laboratory navigation at ${width}px`, () => {
    test.use({viewport:{width,height:900},serviceWorkers:'block'});

    test('first orbital click opens the comparator while the regional catalog is pending', async ({page}) => {
      await withPendingCatalog(page,'./?modo=laboratorio',async catalog => {
        await orbital(page).click();
        await expectComparison(page);
        await expect(page.locator('.regional-loading')).toBeVisible();
        await catalog.release();
        await expect(page.locator('#studies-title')).toBeVisible();
        await expect(orbitalTitle(page)).toBeVisible();
      });
    });

    test('the last area is honored while the laboratory is loading', async ({page}) => {
      const lab = await holdResponse(page,'**/lab/manifest.json');
      const paths = [];
      page.on('request',request => paths.push(new URL(request.url()).pathname));
      try {
        await withPendingCatalog(page,'./?modo=laboratorio',async () => {
          await orbital(page).click();
          await lab.received;
          await laboratory(page).click();
          await lab.release();
          await expect(modelsTitle(page)).toHaveText('Experimentos · NDVI');
          await expect(laboratory(page)).toHaveAttribute('aria-current','location');
          expect(paths.filter(path => path.endsWith('/lab/manifest.json'))).toHaveLength(1);
          expect(paths.some(path => path.endsWith('/lab/cycle05/orbital-display.json'))).toBe(false);
        });
      } finally {
        await lab.release();
      }
    });

    if (width === 320) return;

    test('first laboratory click retains the verified workspace pivot and index', async ({page}) => {
      await withPendingCatalog(page,'./#observatorio',async () => {
        await expect(page.locator('.work-controls')).toBeVisible();
        await page.getByLabel('Buscar identificador ANA').fill('12957');
        await page.locator('[data-work-pivot="12957"]').click();
        await page.locator('[data-work-key=index]').selectOption('ndmi');
        const share = page.locator('[data-work-share]');
        await expect(share).toHaveAttribute('href',/ac_index=ndmi/);
        const before = await share.getAttribute('href');
        await laboratory(page).click();
        await expect(modelsTitle(page)).toHaveText('Experimentos · NDMI');
        await expect(panel(page).locator('.cycle04-selection')).toHaveText('ANA 12957 · NDMI');
        await expect(page.locator('#lab-pivot-select')).toHaveValue('12957');
        await expect(share).toHaveAttribute('href',before);
        const link = new URL(before);
        expect(link.searchParams.get('ac_edition')).toBe(inventory);
        expect(link.searchParams.get('ac_views')).toBe(views);
      });
    });

    test('overview Images and radar link works with the keyboard before regional data arrives', async ({page}) => {
      await withPendingCatalog(page,'./?modo=laboratorio',async () => {
        const link = page.getByRole('link',{name:/Imagens e radar/});
        await link.focus();
        await expect(link).toBeFocused();
        await page.keyboard.press('Enter');
        await expectComparison(page);
      });
    });

    test('a cold shared link opens the exact orbital edition and controls', async ({page}) => {
      const selection = {lab_period:'scene',lab_cohort:'30',lab_pivot:'8087',lab_index:'ndmi',
        lab04_area:'orbital',lab04_revision:revision,lab04_inventory:inventory,lab04_views:views,
        lab04_layer:'ndmi',lab04_split:'37',lab04_mode:'swipe',lab04_extent:'extended'};
      await withPendingCatalog(page,`./?${new URLSearchParams(selection)}#laboratorio`,async () => {
        await expectComparison(page);
        await expect(panel(page).getByLabel('Camada orbital')).toHaveValue('ndmi');
        await expect(panel(page).getByLabel('Escala da diferença')).toHaveValue('extended');
        await expect(panel(page).getByLabel('Divisão orbital entre datas')).toHaveValue('37');
        const reopened = new URL(await panel(page).locator('[data-c04-share]').getAttribute('href'));
        for (const [key,value] of Object.entries(selection)) expect(reopened.searchParams.get(key),key).toBe(value);
        expect(reopened.hash).toBe('#laboratorio');
      });
    });

    test('abandoning an in-flight opening does not replay it when returning via history', async ({page}) => {
      const lab = await holdResponse(page,'**/lab/data.json');
      try {
        await withPendingCatalog(page,'./?modo=laboratorio',async () => {
          await orbital(page).click();
          await lab.received;
          await page.getByRole('link',{name:'Visão geral',exact:true}).click();
          await expect(page.getByRole('link',{name:'Visão geral',exact:true})).toHaveAttribute('aria-current','location');
          await lab.release();
          await page.goBack();
          await expect(page).toHaveURL(/#laboratorio$/);
          await expect(page.locator('#lab-summary')).toBeVisible();
          await expect(panel(page)).not.toHaveAttribute('open','');
          await laboratory(page).click();
          await expect(modelsTitle(page)).toBeVisible();
          await expect(orbitalTitle(page)).toHaveCount(0);
        });
      } finally {
        await lab.release();
      }
    });

    test('regional HTTP 503 is isolated and the orbital intent can be retried explicitly', async ({page}) => {
      await page.context().route('**/lab/manifest.json',route => route.fulfill({status:503}),{times:1});
      await withPendingCatalog(page,'./?modo=laboratorio',async catalog => {
        await orbital(page).click();
        await expect(page.locator('#lab-load-state')).toContainText('503');
        await catalog.release({status:503});
        await expect(page.locator('.regional-unavailable')).toContainText('Investigação regional indisponível');
        await expect(page.locator('#kpi-observations')).toHaveText('256');
        await page.getByRole('button',{name:'Abrir laboratório',exact:true}).click();
        await expectComparison(page);
        const href = await panel(page).locator('[data-c04-share]').getAttribute('href');
        await page.goto(href);
        await expect(page.locator('#studies-title')).toBeVisible();
        await expectComparison(page);
      });
    });
  });
}
