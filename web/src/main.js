import './style.css';

const oldRoutes = new Set(['visao-geral','observatorio','pivo','laboratorio','acervo','territorio','estudos',
  'investigacao','explorar','series','cobertura','mudancas','modelos','metodologia','demonstracao','proveniencia']);
const simpleRoutes = new Set(['inicio','areas-estudadas','mapa-das-areas','investigar','ana-8087','area-selecionada','resultados','como-funciona']);
const technicalRoute = {'areas-estudadas':'observatorio','mapa-das-areas':'observatorio','investigar':'pivo','ana-8087':'pivo',
  'area-selecionada':'pivo','como-funciona':'proveniencia'};
const simpleRoute = {observatorio:'mapa-das-areas',pivo:'area-selecionada',investigacao:'area-selecionada',explorar:'mapa-das-areas',
  territorio:'areas-estudadas',estudos:'areas-estudadas',proveniencia:'como-funciona',metodologia:'como-funciona',laboratorio:'area-selecionada'};
const preference = 'aquaclima.modo';
const container = document.getElementById('app');
const mounted = new Map();
let shown, transition = 0;

function explicitMode(url) {
  const mode = url.searchParams.get('modo');
  if (mode === 'simples') return mode;
  if (mode === 'tecnico' || mode === 'laboratorio') return 'tecnico';
}

function modeFor(url) {
  const explicit = explicitMode(url);
  if (explicit) return explicit;
  const hash = url.hash.slice(1);
  if (simpleRoutes.has(hash)) return 'simples';
  const oldQuery = [...url.searchParams.keys()].some(key => /^(?:lab_|lab04_|ac_)|^(?:section|region|pivot|indice|from|to)$/.test(key));
  if (oldRoutes.has(hash) || oldQuery) return 'tecnico';
  try {
    if (localStorage.getItem(preference) === 'tecnico') return 'tecnico';
  } catch { /* storage may be unavailable */ }
  return 'simples';
}

function switchURL(mode) {
  const url = new URL(location.pathname,location.origin);
  const hash = location.hash.slice(1);
  url.searchParams.set('modo',mode);
  url.hash = mode === 'tecnico' ? technicalRoute[hash] || 'visao-geral' : simpleRoute[hash] || 'inicio';
  return url;
}

async function loadMode(mode) {
  if (mode === 'tecnico') {
    const {mountTechnical} = await import('./app.js');
    return mountTechnical;
  }
  const {mountExperience} = await import('./experience.js');
  return mountExperience;
}

async function display(mode, {url = new URL(location.href), push = false, focus = false, selection} = {}) {
  const revision = ++transition;
  const cached = mounted.get(mode);
  const mount = cached ? null : await loadMode(mode);
  if (revision !== transition) return;
  if (shown?.mode !== mode) await shown?.controller.deactivate?.();
  if (revision !== transition) return;
  if (push) {
    const previous = new URL(location.href);
    previous.searchParams.set('modo',shown.mode);
    history.replaceState({...history.state,aquaclimaMode:shown.mode,aquaclimaSelection:selection},'',previous);
    history.pushState({aquaclimaMode:mode,aquaclimaSelection:selection},'',url);
  } else if (location.href !== url.href) {
    history.replaceState(history.state,'',url);
  }
  const hash = url.hash.slice(1);
  if (mode === 'simples' && oldRoutes.has(hash)) url.hash = simpleRoute[hash] || 'inicio';
  if (mode === 'tecnico' && simpleRoutes.has(hash)) url.hash = technicalRoute[hash] || 'visao-geral';
  if (location.href !== url.href) history.replaceState(history.state,'',url);
  if (shown?.mode === mode) return;
  const frame = cached?.frame ?? document.createElement('div');
  container.replaceChildren(frame);
  document.documentElement.classList.toggle('field-experience',mode === 'simples');
  const controller = cached?.controller ?? mount(frame,{selection,focus});
  shown = {mode,frame,controller};
  mounted.set(mode,shown);
  if (cached) controller.activate({selection,focus});
}

container.addEventListener('click',event => {
  if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const button = event.target.closest('[data-interface-mode]');
  const link = event.target.closest('a[data-interface-link]');
  if (!button && !link) return;
  const url = button ? switchURL(button.dataset.interfaceMode) : new URL(link.href);
  const mode = explicitMode(url);
  if (!mode || shown?.mode === mode) return;
  event.preventDefault();
  if (button) {
    try { localStorage.setItem(preference,mode); }
    catch { /* storage may be unavailable */ }
  }
  const state = shown?.controller.getSelection();
  const selection = state && {region:state.region,pivot:state.pivot,month:state.month,index:state.index};
  void display(mode,{url,push:true,focus:true,selection});
});

window.addEventListener('popstate',event => {
  const mode = event.state?.aquaclimaMode ?? modeFor(new URL(location.href));
  if (mode !== shown?.mode) void display(mode,{focus:true,selection:event.state?.aquaclimaSelection});
});

void display(modeFor(new URL(location.href)),{selection:history.state?.aquaclimaSelection});
