import { currentCycle04 } from './cycle04-data.js';

const day = iso => iso.split('-').reverse().join('/');
const format = (value, places = 0) => value.toLocaleString('pt-BR', {minimumFractionDigits:places, maximumFractionDigits:places});
export const labURL = (panel, pivot = '8087') => `./?modo=tecnico&painel=${panel}&lab_pivot=${pivot}#laboratorio`;

export async function verifiedImage(element, bytes) {
  const url = URL.createObjectURL(new Blob([await bytes], {type:'image/png'}));
  try {
    element.src = url;
    await element.decode();
  } finally { URL.revokeObjectURL(url); }
}

async function showImage(target) {
  if (target.querySelector('img')) return;
  const science = await currentCycle04();
  const img = new Image();
  img.alt = 'Imagem de satélite em cores naturais do pivô ANA 8087, em Paracatu, no dia 7 de julho de 2026';
  await verifiedImage(img, science.verified(`orbital/${science.data.orbital.rgb[0].asset}`));
  target.replaceChildren(img);
}

export function home() {
  return `<div class="field-hero">
    <div class="field-lead">
      <p class="field-label">Satélite, clima e agricultura</p>
      <h1 data-route-title>Entenda como a vegetação das áreas agrícolas irrigadas muda ao longo do tempo.</h1>
      <p>O AquaClima utiliza imagens de satélite, informações climáticas e inteligência artificial para investigar mudanças na vegetação e ajudar a identificar situações que merecem atenção.</p>
      <div class="field-actions"><a class="field-button field-primary" href="#ana-8087">Investigue um exemplo real — ANA 8087 <span aria-hidden="true">↗</span></a>
        <a class="field-button" href="#areas-estudadas">Explorar áreas estudadas</a>
        <a class="field-button" href="#como-funciona">Entender como funciona</a></div>
    </div>
    <figure class="field-hero-image"><div class="field-image-grid" data-field-image></div>
      <figcaption><strong>Pivô ANA 8087</strong><span>Paracatu, MG · Sentinel-2 · 07/07/2026</span><small>Contains modified Copernicus Sentinel data 2026.</small></figcaption></figure>
  </div>
  <div class="field-home-facts"><div><strong>30 pivôs</strong><span>São Marcos · região principal</span></div>
    <div><strong>10 pivôs</strong><span>Guadalupe · teste em outra região</span></div>
    <div><strong>2022–2026</strong><span>Histórico e observação experimental em São Marcos</span></div></div>
  <div class="field-home-story"><article><h2>Por que olhar para vários meses?</h2>
    <p>Uma lavoura pode mudar muito entre duas imagens por causa do calendário agrícola, do clima ou do manejo. Comparar a mudança com o histórico ajuda a decidir o que vale investigar em campo.</p></article>
    <article><h2>O que encontramos?</h2><p>Uma grande diferença entre duas imagens ainda pode terminar perto do padrão de outubro. Também vimos que a chuva ajudou os modelos de forma diferente nas duas regiões.</p><a href="#resultados">Conheça as descobertas <span aria-hidden="true">→</span></a></article></div>`;
}

export function areas() {
  return `<header class="field-page-heading"><h1 data-route-title>Áreas estudadas</h1><p>São Marcos concentra a pesquisa. Guadalupe ajuda a entender o que acontece quando levamos o método a outro território.</p><a class="field-button field-primary" href="#mapa-das-areas">Abrir mapa de pivôs <span aria-hidden="true">↓</span></a></header>
    <div class="field-territories"><section data-brazil-map></section><div class="field-territory-cards">
    <article><p class="field-label">Região principal · GO e MG</p><h2>São Marcos</h2><p>Estudamos <strong>30 pivôs</strong> entre Goiás e Minas Gerais, incluindo Paracatu. Usamos o histórico de <strong>2022 a 2025</strong> para desenvolver e avaliar modelos e acompanhamos dados experimentais de 2026 até novembro.</p><a href="#mapa-das-areas" data-field-region="sao-marcos">Ver pivôs de São Marcos <span aria-hidden="true">→</span></a></article>
    <article><p class="field-label">Teste em outra região · PI</p><h2>Guadalupe</h2><p>O teste regional usou <strong>10 pivôs e dados de 2025</strong>. Há menos informações porque esse recorte foi desenhado para experimentar o modelo de São Marcos em um lugar diferente, com um ano de dados. O piloto de 2023–2024 está no acervo.</p><a href="#mapa-das-areas" data-field-region="guadalupe">Ver pivôs de Guadalupe <span aria-hidden="true">→</span></a></article>
    <article><p class="field-label">Origem do projeto · MA</p><h2>Caxias</h2><p>É a origem territorial do pesquisador e faz parte da motivação da pesquisa. A análise apresentada cobre São Marcos e Guadalupe.</p></article></div></div>
    <section class="field-map-section" id="mapa-das-areas" aria-labelledby="field-map-title"><h2 id="field-map-title" data-route-title>Explore o mapa de pivôs</h2>
      <p>Escolha uma região, um mês e o que quer ver. Selecione uma área no mapa ou na lista para descobrir seu valor e abrir a investigação.</p>
      <div id="observatorio" class="product-workspace" aria-labelledby="workspace-title" aria-busy="true"><p class="work-status" role="status">Preparando mapa e dados…</p></div>
      <p class="field-source">Os contornos dos pivôs são da ANA. O mapa é vetorial e funciona com arquivos locais. As imagens de satélite aparecem nas investigações quando há um recorte disponível.</p>
      <p class="field-source">Em São Marcos, novembro de 2026 tem dados parciais. A estimativa registrada para dezembro de 2026 aguarda observações para avaliação.</p>
    </section>`;
}

export function investigate() {
  return `<header class="field-page-heading" data-investigate-intro><h1 data-route-title>Investigar uma área</h1>
    <p>Comece pelo exemplo de São Marcos ou escolha outro pivô no mapa.</p>
    <div class="field-actions"><a class="field-button field-primary" href="#ana-8087">Investigue um exemplo real — ANA 8087</a><a class="field-button" href="#mapa-das-areas">Escolher uma área no mapa</a></div></header>
    <article id="ana-8087" aria-labelledby="field-case-title" hidden><header class="field-page-heading"><p class="field-label">São Marcos · Paracatu, MG</p><h1 id="field-case-title" data-route-title>Investigação do pivô ANA 8087</h1>
    <p>O que mudou entre duas imagens de satélite? Como outubro se compara com o mesmo mês de outros anos?</p></header>
    <div data-case-content><p role="status">Abrindo imagens e valores do estudo…</p></div></article>
    <section id="area-selecionada" hidden><div id="pivo" class="product-workspace" aria-labelledby="workspace-pivot-title" aria-busy="true"><p class="work-status" role="status">Preparando a investigação…</p></div></section>`;
}

function bars(entries, maximum, label) {
  return `<figure class="field-bars"><figcaption>${label}</figcaption>${entries.map(([name,value,printed]) => `
    <div class="field-bar"><span>${name}</span><span class="field-bar-track" aria-hidden="true"><i style="width:${100 * value / maximum}%"></i></span><strong>${printed}</strong></div>`).join('')}</figure>`;
}

const october = (observed, reference) => bars([
  ['Outubro de 2026',observed,format(observed,3)], ['Outubros de 2022 a 2025',reference,format(reference,3)],
], 1, 'Índice de vegetação (NDVI) · barras de 0 a 1');

export async function showCase(target) {
  const science = await currentCycle04();
  const pair = science.data.orbital;
  const medians = pair.indices.ndvi.common_dates.map(row => row.percentiles[50]);
  const rows = await science.json('observatory.json');
  const [july, oct] = pair.scenes.map(scene => rows.find(row => row.pivot_id === pair.pivot_id && row.month === scene.date.slice(0,7)));
  const comparison = `${format(pair.comparable_pixels)} pixels em comum · ${format(pair.comparable_area_ha,2)} hectares comparáveis`;
  const caseBody = document.createElement('div');
  caseBody.innerHTML = `<section class="field-case-imagery" aria-labelledby="field-satellite-title">
    <h2 id="field-satellite-title">Como a vegetação mudou nas imagens?</h2>
    <div class="field-pair">${pair.scenes.map((scene,i) => `<figure><div class="field-image-grid"><img alt="Pivô ANA ${pair.pivot_id} em cores naturais, ${day(scene.date)}"></div>
      <figcaption><time datetime="${scene.date}">${day(scene.date)}</time><span>NDVI da imagem <strong>${format(medians[i],3)}</strong></span></figcaption></figure>`).join('')}</div>
    <p>${comparison}. O índice de vegetação (NDVI) caiu de <strong>${format(medians[0],3)}</strong> para <strong>${format(medians[1],3)}</strong> na parte comparável do pivô.</p>
    <p class="field-source">Imagens Sentinel-2 em cores naturais · Contains modified Copernicus Sentinel data 2026.</p></section>
    <div class="field-case-reading"><section><h2>Outubro ficou perto do histórico</h2>
      <p>Uma imagem registra um dia. O valor mensal resume as imagens aceitas ao longo do mês. A referência compara outubro com os outubros anteriores do mesmo pivô.</p>${october(oct.ndvi_median,oct.historical_ndvi_median)}</section>
      <section><h2>Como estava o clima?</h2><p>O acervo estima a chuva acumulada na região ao longo de cada mês.</p>
      ${bars([['Julho',july.precip_mm,`${format(july.precip_mm,1)} mm`],['Outubro',oct.precip_mm,`${format(oct.precip_mm,1)} mm`]],150,'Chuva estimada · barras de 0 a 150 mm')}
      <p class="field-source">Fonte CHIRPS. A estimativa cobre uma área ao redor do pivô e pode incluir dias depois da passagem do satélite.</p></section></div>
    <section class="field-takeaway"><h2>O que podemos concluir?</h2><p><strong>Houve uma mudança forte entre as imagens. O mês de outubro ficou próximo ao padrão histórico.</strong> Para explicar a causa, ainda seriam necessários dados sobre cultura, plantio e colheita, irrigação e verificação em campo.</p></section>
    <details class="field-disclosure"><summary>Detalhes científicos e ficha original</summary>
      <p>NDVI é o Índice de Vegetação por Diferença Normalizada. Nas imagens, o valor é a mediana dos pixels válidos nas duas datas, em grade de 20 m. Em julho e outubro, cada resumo mensal usa duas imagens aceitas. A referência de outubro usa a mediana de ${oct.historical_sample_months} outubros de 2022 a 2025.</p>
      <div class="field-actions"><a class="field-button" href="${labURL('orbital')}" data-interface-link>Abrir comparador e ficha orbital original</a><a class="field-button" href="./lab/cycle04/observatory.csv" download>Baixar observações de 2026</a></div>
      <p>No comparador, selecione <strong>Baixar ficha orbital de 2026</strong>.</p></details>
    <div class="field-actions"><a class="field-button field-primary" href="#resultados">Conhecer os resultados da pesquisa <span aria-hidden="true">→</span></a><a class="field-button" href="#mapa-das-areas">Investigar outra área</a></div>`;
  await Promise.all([...caseBody.querySelectorAll('img')].map((image,i) => verifiedImage(image, science.verified(`orbital/${pair.rgb[i].asset}`))));
  target.replaceChildren(...caseBody.childNodes);
}

const technical = (description, label, url) => `<details><summary>Ver dados técnicos</summary><p>${description}</p><a href="${url}" ${url.startsWith('./?modo=tecnico') ? 'data-interface-link' : ''}>${label} <span aria-hidden="true">↗</span></a></details>`;
const finding = (title, intro, evidence, reading, limit, details) => `<article class="field-finding"><div><h2>${title}</h2><p>${intro}</p>${evidence}</div><div><h3>O que isso indica</h3><p>${reading}</p><h3>Até onde podemos concluir</h3><p>${limit}</p>${details}</div></article>`;

export function results() {
  return `<header class="field-page-heading"><h1 data-route-title>Resultados da pesquisa</h1><p>Cinco descobertas de São Marcos e Guadalupe e o que cada uma permite concluir.</p></header>
  <div class="field-findings">${[
    finding('O histórico muda a leitura das imagens','O pivô ANA 8087 apresentou uma queda forte no índice de vegetação entre julho e outubro de 2026.',
      october(.172,.177),'O mês de outubro ficou perto do que já havia sido observado em outros outubros do mesmo pivô.','A comparação é descritiva. A causa exige registros agrícolas e confirmação em campo.',
      technical('O par orbital tem 1.327 pixels comuns. As medianas das duas cenas foram 0,616 e 0,153.','Investigar o caso ANA 8087','#ana-8087')),
    finding('A chuva teve efeitos diferentes nos testes','Comparamos os erros dos modelos usando e retirando informações de chuva.',
      `<div class="field-table"><table><caption>Erro médio no índice de vegetação em 2025 · menor é melhor</caption><thead><tr><th scope="col">Região</th><th scope="col">Sem chuva</th><th scope="col">Com chuva</th></tr></thead><tbody><tr><th scope="row">São Marcos</th><td>0,1912</td><td>0,1991</td></tr><tr><th scope="row">Guadalupe</th><td>0,2404</td><td>0,2323</td></tr></tbody></table></div>`,
      'Incluir chuva aumentou o erro em São Marcos e reduziu o erro no teste de Guadalupe. O índice sensível à água mostrou a mesma direção nos dois recortes.','A comparação mede a contribuição da chuva ao modelo. Guadalupe representa um teste exploratório em um território externo.',
      technical('Erro absoluto médio (MAE) nos mesmos casos de cada teste: 352 posições por índice em São Marcos e 111 em Guadalupe.','Abrir transferência regional no laboratório',labURL('regional'))),
    finding('O melhor modelo depende do teste','Sete modelos foram comparados. O menor erro mudou com o índice e o ano.',
      `<div class="field-table"><table><caption>Menor erro absoluto médio de cada recorte</caption><thead><tr><th scope="col">Recorte</th><th scope="col">Modelo</th><th scope="col">Erro</th></tr></thead><tbody><tr><th scope="row">2024 · NDVI</th><td>Hist. Gradient Boosting</td><td>0,1885</td></tr><tr><th scope="row">2024 · NDMI</th><td>Random Forest</td><td>0,1761</td></tr><tr><th scope="row">2025 · NDVI e NDMI</th><td>Ridge com temperatura</td><td>0,1879 / 0,1810</td></tr></tbody></table></div>`,
      'Resultados de um índice ou período ajudam a escolher o que vale comparar no próximo teste.','A avaliação de 2025 foi retrospectiva, depois de a equipe conhecer resultados daquele ano. A emissão de dezembro de 2026 é separada e aguarda observações.',
      technical('Comparação de sete modelos sobre os mesmos casos: 321 posições por índice em 2024 e 352 em 2025.','Abrir experimentos e métricas no laboratório',labURL('models'))),
    finding('O radar acrescenta outra forma de observar','Enquanto o Sentinel-2 usa luz refletida, o radar do Sentinel-1 usa ondas de rádio e pode observar mesmo com nuvens.',
      bars([['Com imagem óptica próxima',20,'20 de 25']],25,'Registros aceitos de radar em 2025 · comparação em até 4 dias'),
      'As duas fontes podem oferecer informações complementares para investigar mudanças nos pivôs amostrados.','O piloto incluiu cinco pivôs e usou resumos por área. Ainda faltam verificação em campo e informação local sobre o ângulo do radar.',
      technical('Sentinel-1C RTC, com polarizações VV e VH. Vinte registros tiveram cena óptica em até quatro dias.','Abrir piloto de radar no laboratório',labURL('radar'))),
    finding('Mapa, imagens e clima ajudam a fazer a próxima pergunta','A plataforma reúne dados para passar de uma mudança observada para uma pergunta que possa ser verificada em campo.',
      '<ol class="field-evidence-path"><li><strong>ANA 8087</strong><span>Área localizada em Paracatu</span></li><li><strong>Julho e outubro</strong><span>Duas imagens da mesma área</span></li><li><strong>0,172</strong><span>NDVI mensal conferido na ficha</span></li></ol>',
      'É possível localizar a área, conferir a qualidade, comparar as datas e guardar as fontes em uma ficha.','O benefício para decisões de campo ainda precisa ser avaliado com equipes e produtores.',
      technical('A ficha do mapa registra o identificador dos inventários, as cenas aceitas, os dados mensais e a geometria da área.','Escolher uma área para abrir sua ficha','#mapa-das-areas')),
  ].join('')}</div>`;
}

export function howItWorks() {
  return `<header class="field-page-heading"><h1 data-route-title>Como funciona</h1><p>Da imagem do satélite à pergunta que vale levar para o campo.</p></header>
  <div class="field-method-first"><article><h2>O que é um pivô central?</h2><p>É um equipamento de irrigação que gira em torno de um ponto fixo enquanto lança água sobre uma lavoura. Visto de cima, o terreno irrigado costuma ter forma circular. Os contornos das áreas estudadas vêm do cadastro da Agência Nacional de Águas e Saneamento Básico (ANA).</p></article>
    <figure class="field-hero-image"><div class="field-image-grid" data-field-image></div><figcaption><strong>ANA 8087 · imagem Sentinel-2</strong><span>Paracatu, MG · 07/07/2026</span><small>Contains modified Copernicus Sentinel data 2026.</small></figcaption></figure></div>
  <ol class="field-method-steps" aria-label="Etapas da investigação">
    <li><h2>Observar do espaço</h2><p>Satélites de observação da Terra registram a mesma região em datas diferentes. O Sentinel-2 observa a luz refletida pela superfície. O Sentinel-1 envia ondas de rádio e mede o sinal que retorna, inclusive através de nuvens. O radar foi avaliado em um piloto.</p></li>
    <li><h2>Resumir o que aparece na imagem</h2><p>O <strong>NDVI</strong> ajuda a descrever a presença e a atividade da vegetação. O <strong>NDMI</strong> responde à água na vegetação e à estrutura das plantas. Os dois índices vão de −1 a 1. Nuvens e sombras podem deixar partes da imagem sem dados utilizáveis.</p></li>
    <li><h2>Entender o contexto</h2><p>Chuva e temperatura ajudam a situar o que aconteceu antes ou durante uma mudança. Usamos estimativas regionais de chuva (CHIRPS) e temperatura do ar (NASA POWER), com a cobertura disponível para cada recorte.</p></li>
    <li><h2>Comparar com o histórico</h2><p>O aprendizado de máquina usa valores do passado para estimar padrões, como oscilações que se repetem ao longo do ano. Na investigação, conferimos as datas, a qualidade das imagens e o comportamento do mesmo mês em outros anos quando há referência.</p></li>
  </ol>
  <section class="field-takeaway"><h2>O que o sistema não consegue determinar</h2><p>Para confirmar cultura, colheita, saúde das plantas, falha de irrigação ou volume de água consumido, são necessários registros do produtor, medições e observações em campo.</p></section>
  <div class="field-actions"><a class="field-button field-primary" href="#ana-8087">Ver como foi feita uma investigação</a><a class="field-button" href="./?modo=tecnico#laboratorio" data-interface-link>Consultar protocolos no laboratório</a></div>`;
}

export async function showPageImage(section) {
  const target = section.querySelector('[data-field-image]');
  try { await showImage(target); }
  catch { target.textContent = 'Imagem de satélite indisponível.'; }
}
