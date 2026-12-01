import './cycle05.css';
import { currentCycle04 } from './cycle04-data.js';
import mark from './mark.svg';
import { modeSelector } from './mode-selector.js';

const p = (value, digits = 0) => Number(value).toLocaleString('pt-BR',{maximumFractionDigits:digits});
const coverage = (part, whole) => `${p(part)} / ${p(whole)}`;
const date = value => value.split('-').reverse().join('/');

export function productHeader(icon) {
  return `<header class="product-bar"><div class="product-bar-inner">
    <div class="mode-header-group"><a class="product-brand" href="./?modo=simples#inicio" data-interface-link aria-label="AquaClima · voltar ao início"><img src="${mark}" alt="" width="36" height="36"><strong>AquaClima</strong><small>Início</small></a>${modeSelector('tecnico')}</div>
    <nav aria-label="Navegação principal">
      <a class="nav-link" href="#visao-geral">${icon('grid')} Visão geral</a>
      <a class="nav-link" href="#observatorio">${icon('map')} Observatório</a>
      <a class="nav-link" href="#pivo">${icon('activity')} Investigação</a>
      <a class="nav-link" href="#laboratorio" data-lab-area="orbital">${icon('layers')} Centro orbital</a>
      <a class="nav-link" href="#laboratorio" data-lab-area="models">${icon('flask')} Laboratório científico</a>
      <a class="nav-link" href="#proveniencia">${icon('book')} Metodologia</a>
    </nav></div></header>`;
}

export function productOverview(icon) {
  return `<section id="visao-geral" class="product-overview" aria-labelledby="overview-title">
    <div class="product-hero">
      <div class="product-value"><p class="product-kicker">Observação da Terra para áreas irrigadas</p>
        <h1 id="overview-title">Investigue mudanças<br class="wide-break"> na vegetação irrigada.</h1>
        <p>Explore séries de satélite e clima em São Marcos e Guadalupe. Compare períodos e reúna evidências para priorizar a revisão em campo.</p>
        <div class="product-actions"><a class="product-primary" href="#observatorio">Abrir observatório ${icon('arrow')}</a><a href="#demonstracao">Demonstração guiada</a></div>
      </div>
      <figure class="product-preview"><div class="product-preview-grid" data-product-preview aria-hidden="true"></div>
        <figcaption><span>Sentinel-2 L2A <strong>ANA 8087</strong></span><span>São Marcos · 07/07/2026</span></figcaption>
      </figure>
    </div>
    <div class="product-summary" data-product-metrics aria-live="polite"><p role="status">Conferindo a edição científica…</p></div>
    <section class="product-territories" aria-labelledby="product-scope"><header><h2 id="product-scope">Territórios e cobertura</h2><a href="#territorio">Ver localização no Brasil ${icon('arrow')}</a></header>
      <div data-product-regions></div></section>
    <section class="product-links" aria-label="Investigações disponíveis">
      <a href="#pivo">${icon('activity')}<span><strong>Séries, clima e resíduos</strong><small>Dados, qualidade e ficha por pivô</small></span>${icon('arrow')}</a>
      <a href="#laboratorio" data-lab-area="orbital">${icon('layers')}<span><strong>Imagens e radar</strong><small>Comparação na grade original</small></span>${icon('arrow')}</a>
      <a href="#laboratorio" data-lab-area="models">${icon('flask')}<span><strong>Modelos e transferência</strong><small>Métricas em suporte comum</small></span>${icon('arrow')}</a>
    </section>
    <p class="product-sources">ANA · Copernicus Sentinel-2 e Sentinel-1C · CHIRPS v3 Final · NASA POWER. <a href="#proveniencia">Critérios e limites</a></p>
  </section>
  <section id="observatorio" class="product-workspace" aria-labelledby="workspace-title" hidden></section>
  <section id="pivo" class="product-workspace" aria-labelledby="workspace-pivot-title" hidden></section>
  <section id="demonstracao" class="product-method" aria-labelledby="showcase-heading"><h2 id="showcase-heading">Demonstração guiada</h2>
    <p>Investigue um desvio temporal, compare as cenas de ANA 8087 e veja as evidências de radar e transferência regional.</p>
    <div class="product-actions"><label for="showcase-length">Roteiro</label><select id="showcase-length"><option value="short">Cerca de 3 minutos</option><option value="full">Roteiro completo</option></select><button type="button" id="start-showcase">Começar</button></div>
    <p id="showcase-status" role="status"></p></section>
  <section id="proveniencia" class="product-method" aria-labelledby="product-method-title">
    <h2 id="product-method-title">Metodologia e proveniência</h2>
    <p>As séries representam comportamento espectral. Um resíduo sinalizado indica um desvio sob um protocolo. A confirmação de evento agronômico exige evidências de campo. O acervo é versionado e tem corte definido.</p>
    <div class="product-actions"><a href="./lab/cycle04/manifest.json" download>Inventário científico</a><a href="./lab/cycle05/manifest.json" download>Inventário de apresentação</a><a href="#metodologia">Critérios do estudo de Paracatu</a><a href="./NOTICE.txt">Licenças e atribuições</a></div>
  </section>`;
}

export function mountProduct(openLab, search, app) {
  const overview = app.querySelector('#visao-geral');
  const metrics = overview.querySelector('[data-product-metrics]');
  let workspace, controller;
  let overviewTask;
  async function readyOverview() {
    if (overviewTask) return overviewTask;
    overviewTask = currentCycle04().then(async ({data, verified}) => {
      const main = data.coverage.cycle04;
      const history = main.totals;
      const regional = data.regional;
      const recent = data.observatory;
      const start = Object.keys(main.year).sort()[0];
      const last = recent.last_observation;
      metrics.innerHTML = `<dl>
        <div><dt>Pivôs processados</dt><dd>${p(recent.pivots + regional.pivots)}</dd><small>${p(recent.pivots)} em São Marcos · ${p(regional.pivots)} em Guadalupe</small></div>
        <div><dt>Histórico de São Marcos</dt><dd>${coverage(history.observed,history.potential)}</dd><small>Posições pivô–mês observadas · ${start}–2025</small></div>
        <div><dt>Observatório de ${last.slice(0,4)}</dt><dd>${coverage(recent.observed,recent.positions)}</dd><small>Posições observadas · corte ${date(recent.cutoff)}</small></div>
        <div><dt>Última observação aceita</dt><dd>${date(last)}</dd><small>Sentinel-2 L2A · São Marcos</small></div></dl>`;
      const regionRow = (key,label,scope,seen,total,cells) => `<a class="product-region" href="#observatorio" data-territory-open="${key}">
        <div><strong>${label}</strong><span>${scope} · ${p(cells)} células CHIRPS</span></div>
        <div class="product-region-coverage"><strong>${coverage(seen,total)}</strong><span>${p(seen/total*100,1)}% de posições observadas</span></div><span aria-hidden="true">↗</span></a>`;
      overview.querySelector('[data-product-regions]').innerHTML = regionRow('sao-marcos','São Marcos','Estudo principal',history.observed,history.potential,Object.keys(main.cells).length)
        + regionRow('guadalupe','Guadalupe','Transferência exploratória',regional.observed,regional.potential,regional.observed_cells);
      const preview = overview.querySelector('[data-product-preview]');
      const image = new Image();
      const objectURL = URL.createObjectURL(new Blob([await verified(`orbital/${data.orbital.products.false_colour.first}`)],{type:'image/png'}));
      try { image.src = objectURL; await image.decode(); preview.append(image); }
      finally { URL.revokeObjectURL(objectURL); }
    }).catch(error => {
      overviewTask = undefined;
      metrics.textContent = error.message;
      const retry = document.createElement('button');
      retry.textContent = 'Recarregar resumo';
      retry.addEventListener('click', () => void readyOverview());
      metrics.append(' ', retry);
    });
    return overviewTask;
  }

  const routes = ['#observatorio','#pivo'];
  function getWorkspace(initial) {
    for (const route of routes) app.querySelector(route).hidden = false;
    workspace ??= import('./workspace.js').then(({mountWorkspace}) => {
      controller = mountWorkspace({openLab,search,initial,app});
      return controller;
    }).catch(error => {
      workspace = undefined;
      throw error;
    });
    return workspace;
  }
  let lastLink;
  async function navigate(preserveScroll = false, selection) {
    if (!app.isConnected) return;
    const hash = location.hash || '#visao-geral';
    for (const link of app.querySelectorAll('.product-bar .nav-link')) {
      const active = link.hash === hash && (hash !== '#laboratorio' || link === lastLink);
      link.classList.toggle('active',active);
      if (active) link.setAttribute('aria-current','location'); else link.removeAttribute('aria-current');
    }
    if (hash === '#visao-geral') void readyOverview();
    if (routes.includes(hash)) {
      try {
        const reopen = Boolean(workspace);
        const page = await getWorkspace(selection);
        await page.ready();
        if (reopen && selection) await page.select(selection);
        page.showMap(); page.showDetail();
      } catch (error) { app.querySelector(hash).textContent = error.message; }
      if (!preserveScroll && app.isConnected && location.hash === hash) app.querySelector(hash).scrollIntoView({block:'start',behavior:'instant'});
    }
  }
  app.addEventListener('click', async event => {
    const link = event.target.closest('a[data-lab-area],a[data-territory-open]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    lastLink = link;
    if (link.dataset.territoryOpen) {
      const region = link.dataset.territoryOpen;
      location.hash = 'observatorio';
      await (await getWorkspace({region,pivot:region === 'guadalupe' ? 'PI:5795' : '8087'})).select({region});
      if (app.isConnected && location.hash === '#observatorio') await navigate();
    } else {
      const selection = workspace?.then(target => target.getState(), () => undefined);
      const opening = openLab(link.dataset.labArea,selection);
      await navigate();
      await opening;
    }
  });
  window.addEventListener('hashchange', event => void navigate(event.detail?.preserveScroll));
  return {getWorkspace,navigate,getSelection:() => controller?.getState()};
}
