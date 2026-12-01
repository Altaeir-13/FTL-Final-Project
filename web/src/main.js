import './style.css';

const query = new URLSearchParams(location.search);
const oldRoutes = new Set(['visao-geral','observatorio','pivo','laboratorio','acervo','territorio','estudos',
  'investigacao','explorar','series','cobertura','mudancas','modelos','metodologia','demonstracao','proveniencia']);
const oldQuery = [...query.keys()].some(key => /^(?:lab_|lab04_|ac_)|^(?:section|region|pivot|indice|from|to)$/.test(key));
const advanced = query.get('modo') === 'laboratorio' || oldRoutes.has(location.hash.slice(1)) || (!location.hash && oldQuery);

async function start() {
  if (advanced) {
    await import('./app.js');
    return;
  }
  await import('./experience.js');
}

void start();
