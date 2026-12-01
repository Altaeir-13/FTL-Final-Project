import { renderSeries } from './charts.js';
import { verifiedImage } from './experience-content.js';

const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number = (value, precision = 3) => Number.isFinite(value) ? value.toLocaleString('pt-BR',{maximumFractionDigits:precision}) : 'Indisponível';
const formatMonth = new Intl.DateTimeFormat('pt-BR',{month:'long',year:'numeric',timeZone:'UTC'});
const monthLabel = month => formatMonth.format(new Date(`${month}-01T00:00:00Z`));
const indexNames = {ndvi:'Índice de vegetação (NDVI)',ndmi:'Índice sensível à água na vegetação (NDMI)'};

async function renderImages(container, state, science, acceptedScenes) {
  let pair = science.data.orbital;
  let read = name => science.verified(`orbital/${name}`);
  if (pair.pivot_id !== state.pivot || !state.month.startsWith('2026')) {
    pair = null;
    if (['8087','17373','12910'].includes(state.pivot) && acceptedScenes.length && /^202[45]/.test(state.month)) {
      const {loadCycle03} = await import('./cycle03-data.js');
      const archive = await loadCycle03();
      pair = archive.data.spatial.cases.find(item => item.pivot_id === state.pivot);
      read = archive.verified;
    }
  }
  const matches = pair?.scenes.flatMap((scene,i) => scene.date.startsWith(state.month) && acceptedScenes.includes(scene.scene_id) ?
    [{date:scene.date, asset:pair.rgb[i].asset}] : []) ?? [];
  if (!matches.length) {
    container.textContent = 'O acervo tem imagens publicadas apenas para algumas áreas e datas. Para esta escolha, consulte a série de valores abaixo.';
    return;
  }
  const figures = document.createElement('div');
  figures.className = 'field-pair';
  figures.innerHTML = matches.map(({date}) => {
    const dateLabel = date.split('-').reverse().join('/');
    return `<figure><div class="field-image-grid"><img alt="Pivô em cores naturais, ${dateLabel}"></div><figcaption><time datetime="${date}">${dateLabel}</time><span>Sentinel-2</span></figcaption></figure>`;
  }).join('');
  await Promise.all([...figures.querySelectorAll('img')].map((img,i) => verifiedImage(img,read(matches[i].asset))));
  container.replaceChildren(figures);
  container.insertAdjacentHTML('beforeend', `<p class="field-source">Contains modified Copernicus Sentinel data ${state.month.slice(0,4)}.</p>`);
}

export function renderSimpleDetail(pane,{state,row,feature,rows,history,science,cell,temperature,experimental}) {
  const target = `${state.index}_median`;
  const value = row?.[target];
  const observed = row?.monthly_status === 'ok' && Number.isFinite(value);
  const comparable = history.filter(item => item.pivot_id === state.pivot && item.month < state.month &&
    item.monthly_status === 'ok' && Number.isFinite(item[target])).sort((a,b) => a.month.localeCompare(b.month));
  const previous = comparable.at(-1);
  const sameMonth = comparable.filter(item => item.month.slice(5) === state.month.slice(5));
  const reference = row?.[`historical_${target}`];
  const scenes = Array.isArray(row?.accepted_scene_ids) ? row.accepted_scene_ids : JSON.parse(row?.accepted_scene_ids || '[]');
  const rain = row?.precip_mm;
  const place = [feature.properties.MUNIC_NOME,feature.properties.UF].filter(Boolean).join(', ');
  const reading = observed ? `O valor disponível para ${monthLabel(state.month)} é <strong>${number(value)}</strong>.${previous ? ` A observação mensal anterior disponível foi <strong>${number(previous[target])}</strong> em ${monthLabel(previous.month)}.` : ''}` :
    'Nenhuma observação de satélite foi aceita para este mês. O gráfico mantém o espaço sem valor.';
  const context = Number.isFinite(reference) ? `A referência do mesmo mês é <strong>${number(reference)}</strong>. Ela resume ${row.historical_sample_months} observações do mesmo mês no histórico de 2022 a 2025.${observed ? ` O mês selecionado teve ${number(value)}.` : ''}` :
    sameMonth.length ? `O mesmo mês em outros anos disponíveis aparece com estes valores. ${sameMonth.map(item => `<strong>${item.month.slice(0,4)} · ${number(item[target])}</strong>`).join(' · ')}.` : 'O acervo deste pivô não tem observações do mesmo mês em anos anteriores para comparar.';

  pane.innerHTML = `<section><h2>Qual área estou analisando?</h2><p>${escape(place)}. A área delimitada pela ANA tem <strong>${number(feature.properties.area_ha,2)} hectares</strong>.</p></section>
    <section><h2>Imagens de satélite</h2><div data-simple-images><p role="status">Conferindo se há imagens publicadas para este mês…</p></div></section>
    <section><h2>Como a vegetação mudou?</h2><p><strong>${indexNames[state.index]}</strong>. ${reading}</p>
      <p>Cada ponto resume um mês. Espaços cinza indicam meses sem imagem aceita.</p><div class="chart" data-simple-chart></div></section>
    <section><h2>Como se compara com o histórico?</h2><p>${context}</p></section>
    <section><h2>Como estava o clima?</h2><dl class="work-simple-facts">
      <div><dt>Chuva estimada no mês</dt><dd>${Number.isFinite(rain) ? `${number(rain,1)} mm` : 'Indisponível'}</dd></div>
      <div><dt>Temperatura média do ar</dt><dd>${Number.isFinite(temperature) ? `${number(temperature,1)} °C` : 'Indisponível'}</dd></div>
      <div><dt>Qualidade das imagens</dt><dd>${Number.isFinite(row?.valid_pixel_pct_min) ? `${number(row.valid_pixel_pct_min,1)}% ou mais de pixels úteis` : 'Indisponível'}</dd></div></dl>
      <p class="field-source">Chuva e temperatura são estimativas para a região ao redor do pivô. A qualidade mostra a menor porcentagem de pixels utilizáveis das imagens aceitas no mês.</p></section>
    <section class="field-takeaway"><h2>O que podemos concluir?</h2><p>${observed ? 'Os dados ajudam a comparar a resposta da vegetação entre meses e a definir o que vale investigar em campo.' : 'Sem uma observação aceita, o comportamento da vegetação neste mês fica em aberto.'} Para explicar o que aconteceu, são necessários registros de cultura, calendário agrícola, irrigação e observações em campo.</p></section>
    <details class="field-disclosure"><summary>Detalhes científicos</summary>
      <p>Imagens aceitas no mês · ${scenes.length}. Identificadores Sentinel-2 · ${escape(scenes.join(' · ') || 'sem cena aceita')}.</p>
      <p>Célula de chuva CHIRPS · ${escape(cell || 'indisponível')}. A temperatura regional vem da NASA POWER quando disponível.</p>
      ${experimental ? `<h3>Desvios e concordância dos modelos</h3><p>O desvio é a diferença entre o índice observado e o estimado. Concordância compara os sinais de dois modelos.</p><div class="field-table">${experimental}</div>` : ''}</details>`;
  renderSeries(pane.querySelector('[data-simple-chart]'),rows,target);
  const images = pane.querySelector('[data-simple-images]');
  void renderImages(images,state,science,scenes).catch(() => { images.textContent = 'O recorte de imagem está indisponível. Os valores mensais verificados aparecem na série abaixo.'; });
}
