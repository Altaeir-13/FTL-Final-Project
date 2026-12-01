import './style.css';
import './cycle05.css';
import './territorial-overview.css';
import './evidence-report.css';
import './experience.css';
import mark from './mark.svg';
import { modeSelector } from './mode-selector.js';
import { areas, home, howItWorks, investigate, results, showCase, showPageImage } from './experience-content.js';

const pages = {
  inicio: ['Início',home], 'areas-estudadas':['Áreas estudadas',areas], investigar:['Investigar uma área',investigate],
  resultados:['Resultados da pesquisa',results], 'como-funciona':['Como funciona',howItWorks],
};
const anchors = {'mapa-das-areas':'areas-estudadas','ana-8087':'investigar','area-selecionada':'investigar'};
const featured = {region:'sao-marcos',pivot:'8087',month:'2026-10',index:'ndvi'};

export function mountExperience(app,{selection,focus} = {}) {
  const $ = id => id ? app.querySelector(`#${CSS.escape(id)}`) : null;
  const initialSearch = location.search;
  app.innerHTML = `<header class="field-header"><div class="field-header-inner">
    <div class="mode-header-group"><a class="field-brand" href="#inicio" aria-label="AquaClima, início"><img src="${mark}" width="36" height="36" alt=""><span>AquaClima</span></a>
    ${modeSelector('simples')}</div>
    <nav aria-label="Navegação principal">${Object.entries(pages).map(([id,[name]]) => `<a href="#${id}" data-field-nav="${id}">${name}</a>`).join('')}
      <a href="./?modo=tecnico#laboratorio" data-interface-link class="field-lab-link">Laboratório científico <span aria-hidden="true">↗</span></a></nav>
    </div></header><main id="main" class="field-main" tabindex="-1">
    ${Object.entries(pages).map(([id,[,render]]) => `<section id="${id}" data-field-view hidden>${render()}</section>`).join('')}
    </main><footer class="field-footer"><span>AquaClima · Future Tech Leaders Brasil</span><a href="./NOTICE.txt">Fontes e licenças</a></footer>`;

  let workspace, controller, territory, caseTask, pending = selection;
  async function getWorkspace() {
    if (!workspace) {
      const initial = pending && {...pending,layer:'spectral'};
      pending = undefined;
      workspace = import('./workspace.js').then(({mountWorkspace}) => mountWorkspace({simple:true,app,search:initialSearch,initial}));
    }
    controller = await workspace;
    await controller.ready();
    if (pending) {
      const selected = pending;
      pending = undefined;
      await controller.select({...selected,layer:'spectral'});
    }
    return controller;
  }

  function selectRegion(region) {
    location.hash = 'mapa-das-areas';
    void getWorkspace().then(controller => controller.select({region}));
  }

  function loadCase() {
    const target = $('ana-8087').querySelector('[data-case-content]');
    caseTask ??= showCase(target).catch(error => {
      const message = document.createElement('p');
      message.setAttribute('role','alert');
      message.textContent = `Não foi possível abrir a investigação. ${error.message}`;
      const retry = document.createElement('button');
      retry.className = 'field-button';
      retry.textContent = 'Tentar novamente';
      retry.addEventListener('click',loadCase);
      target.replaceChildren(message,retry);
      caseTask = undefined;
    });
  }

  async function loadAreas() {
    territory ??= import('./territorial-overview.js').then(({mountTerritorialOverview}) => mountTerritorialOverview(
      $('areas-estudadas').querySelector('[data-brazil-map]'),{onOpenStudy:selectRegion,mapOnly:true}));
    await Promise.all([territory,getWorkspace().then(controller => controller.showMap())]);
  }

  function navigate(focus = false) {
    if (!app.isConnected) return;
    const hash = location.hash.slice(1);
    const page = Object.hasOwn(anchors,hash) ? anchors[hash] : Object.hasOwn(pages,hash) ? hash : 'inicio';
    for (const section of app.querySelectorAll('[data-field-view]')) section.hidden = section.id !== page;
    for (const link of app.querySelectorAll('[data-field-nav]')) {
      if (link.dataset.fieldNav === page) link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    }
    $('investigar').querySelector('[data-investigate-intro]').hidden = ['ana-8087','area-selecionada'].includes(hash);
    $('ana-8087').hidden = hash !== 'ana-8087';
    $('area-selecionada').hidden = hash !== 'area-selecionada';
    document.title = `${pages[page][0]} · AquaClima`;

    const target = $(hash) ?? $(page);
    if (hash === 'mapa-das-areas') target.scrollIntoView({block:'start',behavior:'instant'});
    else window.scrollTo({top:0,behavior:'instant'});
    function focusHeading() {
      if (!focus || !app.isConnected || location.hash.slice(1) !== hash) return;
      const title = target.querySelector('[data-route-title],#workspace-pivot-title');
      if (!title) return;
      title.tabIndex = -1;
      title.focus({preventScroll:true});
    }
    focusHeading();

    if (page === 'inicio' || page === 'como-funciona') void showPageImage($(page));
    if (page === 'areas-estudadas') void loadAreas();
    if (hash === 'ana-8087') loadCase();
    if (hash === 'area-selecionada') void getWorkspace().then(controller => {
      if (!app.isConnected || location.hash !== '#area-selecionada') return;
      controller.showDetail();
      focusHeading();
    });
  }

  app.addEventListener('click',event => {
    const link = event.target.closest('[data-field-region]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    selectRegion(link.dataset.fieldRegion);
  });
  document.querySelector('.skip-link').addEventListener('click',event => {
    if (!app.isConnected) return;
    event.preventDefault();
    $('main').focus();
  });
  window.addEventListener('hashchange',() => navigate(true));
  navigate(focus || Boolean(location.hash));
  return {
    activate({selection,focus}) {
      if (selection) pending = selection;
      navigate(focus);
    },
    getSelection:() => location.hash === '#ana-8087' ? {...featured} : pending ?? controller?.getState(),
  };
}
