/** Editable research and product decks drawn from the verified AquaClima 2.0 package. */
import fs from 'node:fs/promises';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const MODULES = process.env.AQUACLIMA_ARTIFACT_MODULES;
const SKILL = process.env.AQUACLIMA_PRESENTATIONS_SKILL;
const PYTHON = process.env.AQUACLIMA_RUNTIME_PYTHON;
if (!MODULES || !SKILL || !PYTHON) throw new Error('Consulte docs/aquaclima-2-ciclo-01.md para preparar o runtime.');
process.env.RUNTIME_NODE_MODULES ??= MODULES;
const { Presentation, PresentationFile } = await import(pathToFileURL(path.join(MODULES, '@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL, 'container_tools/artifact_tool_utils.mjs')).href);
const BUILD = path.resolve(ROOT, process.env.AQUACLIMA2_DECK_BUILD || 'build/aquaclima-2/decks');
const OUT = path.resolve(ROOT, process.env.AQUACLIMA2_DECK_OUTPUT || 'entrega/aquaclima-2-ciclo01');
const figures = 'docs/evidencias/aquaclima-2/figuras';
const manifest = JSON.parse(await fs.readFile(path.join(ROOT, 'web/lab/manifest.json')));
const bytes = await fs.readFile(path.join(ROOT, 'web/lab/data.json'));
if (createHash('sha256').update(bytes).digest('hex') !== manifest.files['data.json'].sha256) throw new Error('Pacote científico divergente.');
const data = JSON.parse(bytes);
const fmt = value => value.toLocaleString('pt-BR', { minimumFractionDigits: 3, maximumFractionDigits: 3 });
const colors = { dark: '#153b33', text: '#234b41', secondary: '#48685d', paper: '#f8faf5', white: '#ffffff', teal: '#217a72' };
const size = { width: 1280, height: 720 };

function text(slide, value, x, y, w, h, fontSize = 29, bold = false, color = colors.text) {
  const box = slide.shapes.add({ geometry: 'textbox', name: value.slice(0, 55), position: { left:x, top:y, width:w, height:h },
    fill: 'none', line: { fill:'none', width:0 } });
  box.text = value;
  box.text.style = { typeface:'Arial', fontSize, bold, color, wrap:'square', autoFit:'none', insets:0, verticalAlignment:'top' };
}

function add(deck, title) {
  const slide = deck.slides.add();
  slide.background.fill = colors.paper;
  text(slide, title, 64, 48, 1150, 80, 48, true, colors.dark);
  return slide;
}

function footer(slide, value) {
  text(slide, value, 66, 650, 1148, 37, 19, false, colors.secondary);
}

async function image(slide, name, x, y, w, h, alt) {
  const asset = await fs.readFile(path.join(ROOT, name));
  if (name.startsWith('web/lab/') && createHash('sha256').update(asset).digest('hex') !== manifest.files[path.basename(name)].sha256) {
    throw new Error('A evidência orbital não corresponde ao pacote.');
  }
  slide.images.add({ blob:asset.buffer.slice(asset.byteOffset, asset.byteOffset + asset.byteLength), contentType:'image/png', alt,
    fit:'contain', position:{ left:x, top:y, width:w, height:h } });
}

function cover(deck, title, subtitle, bottom) {
  const slide = deck.slides.add();
  slide.background.fill = colors.dark;
  text(slide, title, 76, 146, 1124, 126, 78, true, colors.white);
  text(slide, subtitle, 80, 300, 1080, 166, 40, false, '#e0eee3');
  text(slide, bottom, 80, 558, 1100, 76, 25, false, '#e0eee3');
  return slide;
}

function table(slide, rows) {
  const t = slide.tables.add({ rows:rows.length, columns:rows[0].length, left:65, top:175, width:1150, height:232,
    values:rows, columnWidths:[344, 155, 163, 163, 163, 162] });
  t.borders.assign({ fill:'#c0d0c5', width:1, style:'solid' });
  for (let i = 0; i < rows.length; i++) for (let j = 0; j < rows[0].length; j++) {
    const cell = t.getCell(i,j);
    cell.fill = i ? colors.white : colors.dark;
    cell.text.style = { typeface:'Arial', fontSize:22, bold:i === 0, color:i ? colors.text : colors.white, insets:8, verticalAlignment:'middle' };
  }
}

function evaluationRow(label, model, scope) {
  const entries = model.macro.filter(item => item.scope === scope && item.comparison === 'precipitation_ablation');
  const n = entries[0].scored_pivot_months;
  if (entries.length !== 4 || entries.some(row => row.scored_pivot_months !== n)) throw new Error('Interseção de avaliação inválida.');
  const read = (target, method) => fmt(entries.find(row => row.target === `${target}_median` && row.method === method).macro_mae);
  const without = 'harmonic_ridge_climate_training_rows';
  const withRain = 'harmonic_ridge_with_antecedent_precipitation';
  return [label, String(n), read('ndvi', without), read('ndvi', withRain), read('ndmi', without), read('ndmi', withRain)];
}

async function research() {
  const deck = Presentation.create({ slideSize:size });
  const annual = data.monthly_2025.filter(r => r.monthly_status === 'ok');
  const observed = annual.reduce((a,r) => a + r.n_accepted_scenes, 0);
  const s1 = cover(deck, 'AquaClima 2.0', 'Inteligência geoespacial para investigar a vegetação irrigada',
    'Randerson Sousa de Sá Nunes · Future Tech Leaders Brasil');
  s1.speakerNotes.text = 'Ciclo de desenvolvimento local, 27/11/2026. O WebGIS público preserva a versão 1.1.0.';

  const s2 = add(deck, 'Expansão para 30 pivôs em São Marcos');
  text(s2, '10 → 20 → 30', 66, 178, 440, 90, 59, true, colors.teal);
  text(s2, 'A mesma cena Sentinel-2 de 02/07/2025 cobre os 30 pivôs. A seleção ampliada ocupa 26 células CHIRPS.', 67, 285, 430, 220, 32);
  await image(s2, `${figures}/coortes-sao-marcos.png`, 529, 137, 686, 487, 'Mapa de pontos representativos das coortes ANA na bacia');
  footer(s2, 'Geometrias ANA de 2022. A cena compartilhada é um corte transversal.');
  s2.speakerNotes.text = `Cena ${data.common.scene.scene_id}. O protocolo usa geometrias verificadas, janelas compactas e catálogo STAC.`;

  const s3 = add(deck, 'Cobertura e qualidade ao longo do tempo');
  text(s3, '2025', 67, 170, 470, 65, 44, true, colors.teal);
  text(s3, `${observed} observações aceitas na coorte de 10\n${annual.length}/120 posições pivô-mês observadas\n12 meses de chuva CHIRPS Final`, 68, 243, 590, 213, 32);
  text(s3, '2026', 684, 170, 470, 65, 44, true, colors.teal);
  text(s3, `${data.experimental_2026.observations} observações em cinco pivôs\n49/55 posições pivô-mês observadas\nAvaliação até o fim de outubro`, 686, 243, 490, 214, 32);
  footer(s3, 'Novembro de 2026 tem aquisição parcial. Cada cena aceita exige ≥70% de pixels conjuntos válidos.');
  s3.speakerNotes.text = 'Abranger o calendário inteiro permite relatar lacunas explícitas. Guadalupe: recorte independente de dez aceitos em 22/07/2024.';

  const s4 = add(deck, 'A chuva não reduziu o erro de forma consistente');
  table(s4, [['Avaliação', 'Pivô-mês', 'NDVI sem', 'NDVI com', 'NDMI sem', 'NDMI com'],
    evaluationRow('2025', data.models, 'all_calendar_months'),
    evaluationRow('2025 fora do piloto', data.models, 'outside_previously_sampled_months'),
    evaluationRow('2026 até outubro', data.experimental_2026.models, 'all_calendar_months')]);
  text(s4, 'A ablação compara a mesma arquitetura e as mesmas linhas, com e sem dois preditores CHIRPS antecedentes.', 68, 454, 1110, 120, 32);
  footer(s4, 'MAE adimensional. Média entre pivôs. Os cinco pivôs históricos compartilham uma célula CHIRPS.');
  s4.speakerNotes.text = `Protocolo ${data.models.protocol_sha256}. Treino 2022–2024. Referência 2025 não completamente cega.`;

  const s5 = add(deck, 'Resíduos que merecem investigação');
  text(s5, `${data.residuals.counts.experimental_outlier} desvios experimentais`, 67, 165, 458, 135, 43, true, colors.teal);
  text(s5, 'A calibração usa resíduos de 2024 fora do ajuste. Concordância entre índices e persistência orientam a revisão.', 67, 305, 449, 224, 29);
  await image(s5, `${figures}/residuos-17373.png`, 538, 148, 688, 438, 'Resíduos mensais do pivô ANA 17373 e intervalos experimentais');
  footer(s5, 'Qualidade, cultura e manejo precisam ser conferidos antes de interpretar um desvio.');
  s5.speakerNotes.text = 'O sinal é espectral. Desvio, problema de qualidade e confirmação agronômica são estados distintos.';

  const s6 = add(deck, 'A evidência orbital do pivô ANA 17373');
  const pair = data.orbital_pairs.find(item => item.pivot_id === '17373');
  const images = [pair.products.ndvi.first, pair.products.ndvi.second, pair.products.ndvi.difference];
  const names = [pair.scenes[0].date, pair.scenes[1].date, 'Diferença · final menos inicial'];
  for (let i = 0; i < images.length; i++) {
    await image(s6, `web/lab/${images[i]}`, 66 + i * 390, 180, 349, 338, names[i]);
    text(s6, names[i], 67 + i * 390, 544, 350, 50, 25, true);
  }
  footer(s6, `Grade de 20 m · ${pair.common_valid_pixels} pixels comuns · NDVI de −1 a +1 · diferença de −0,40 (laranja) a +0,40 (roxo).`);
  s6.speakerNotes.text = `Identidades: ${pair.scenes.map(scene => scene.scene_id).join(', ')}. A cor indica índice ou diferença, com escalas próprias.`;

  const s7 = add(deck, 'Demonstração e continuidade');
  text(s7, 'Abra o laboratório e passe da coorte de 30 ao ano de 2025. Selecione 17373, confira o resíduo e abra o comparador orbital.',
    68, 170, 1090, 176, 38, true);
  text(s7, 'Próxima validação: séries multianuais em mais células, melhor cobertura climática e evidência independente de campo.', 68, 405, 1080, 150, 33);
  footer(s7, 'O pacote de contingência contém WebGIS, dados, recortes orbitais e a demonstração guiada.');
  s7.speakerNotes.text = 'Use os arquivos consolidados no pacote local. A versão pública anterior permanece homologada.';
  return deck;
}

function product() {
  const deck = Presentation.create({ slideSize:size });
  cover(deck, 'AquaClima · Climate Tech', 'Priorizar investigações com evidência orbital e proveniência verificável',
    'Hipótese de produto · Apoio à decisão de equipes técnicas');
  const s2 = add(deck, 'O fluxo começa com uma pergunta de campo');
  text(s2, 'Onde revisar primeiro?', 70, 168, 1150, 78, 50, true, colors.teal);
  text(s2, 'Cooperativas e equipes de pesquisa selecionam áreas, comparam datas, conferem qualidade e exportam uma ficha para revisão.',
    70, 277, 1050, 190, 37);
  footer(s2, 'As hipóteses de demanda e disposição a pagar ainda precisam de validação.');
  const s3 = add(deck, 'O piloto mede a utilidade da triagem');
  text(s3, 'Compare a rotina habitual com a ficha AquaClima nas mesmas áreas e datas.', 70, 169, 1100, 110, 38, true);
  text(s3, 'Meça tempo de revisão, evidência citada, concordância entre avaliadores e disponibilidade de dados.', 70, 333, 1060, 148, 34);
  footer(s3, 'Plano de validação com duas equipes. Protocolo de quatro semanas, sem resultados comerciais medidos.');
  const s4 = add(deck, 'Operação e responsabilidade');
  text(s4, 'Atualização com janelas rastreáveis, cache, latência registrada e revisão humana.', 70, 168, 1080, 155, 38, true);
  text(s4, 'Conexão metodológica com ODS 6 e 13. Avaliação agronômica e decisões regulatórias requerem evidências e procedimentos próprios.',
    70, 348, 1080, 194, 33);
  s4.speakerNotes.text = 'ODS: https://sdgs.un.org/goals. Outorga: https://www.planalto.gov.br/ccivil_03/leis/l9433.htm. Nenhuma economia de água ou retorno financeiro foi medido.';
  return deck;
}

async function historical() {
  const folder = path.join(ROOT, 'web/lab');
  const inventory = JSON.parse(await fs.readFile(path.join(folder, 'cycle03-manifest.json')));
  const bytes = await fs.readFile(path.join(folder, 'cycle03.json'));
  if (createHash('sha256').update(bytes).digest('hex') !== inventory.files['cycle03.json'].sha256) throw new Error('Snapshot do Ciclo 03 divergente.');
  const current = JSON.parse(bytes);
  const deck = Presentation.create({slideSize:size});
  cover(deck, 'AquaClima · Ciclo 03', 'Cobertura histórica, validade dos modelos e evidências intrapivô',
    'Bacia do São Marcos · Future Tech Leaders Brasil');

  const hist = add(deck, 'Quanto do histórico pôde ser observado?');
  const rows = Object.entries(current.coverage[30].coverage.year).map(([year, x]) =>
    [year, x.potential, x.processed, x.observed, x.gaps, x.accepted_pivot_scene_pairs].map(String));
  table(hist, [['Ano · coorte 30','Potenciais','Processadas','Observadas','Lacunas¹','Pivô–cena'], ...rows]);
  const totals = current.coverage[30].totals;
  text(hist, `${totals.observed.toLocaleString('pt-BR')} posições observadas e ${totals.accepted_pivot_scene_pairs.toLocaleString('pt-BR')} pares pivô–cena aceitos.`, 68, 475, 1138, 107, 32);
  footer(hist, '¹ Posições processadas que não passaram pelos critérios de observação elegível.');
  hist.speakerNotes.text = 'Os cinco pivôs homologados conservam o acervo histórico, com recuperação de 2022. A expansão usa Sentinel-2 Collection 1 e a máscara SCL já documentada.';

  const model = add(deck, 'Como a chuva altera o erro?');
  const lines = Object.entries({A_temporal:'Temporal',B_unseen_pivot:'Pivô inédito',C_unseen_cell:'Célula inédita',D_unseen_cell_and_year:'Célula e ano inéditos'}).map(([id, label]) => {
    const pool = current.development.metrics.filter(r => r.scenario === id && r.comparison === 'rain_ablation' && r.level === 'pooled');
    const score = (target, method) => pool.find(r => r.target === `${target}_median` && r.method === method);
    return [label, String(score('ndvi','harmonic')?.n ?? '—'), ...['ndvi','ndmi'].flatMap(target => ['harmonic','rain'].map(method => {
      const row = score(target, method);
      return row ? fmt(row.mae) : '—';
    }))];
  });
  table(model, [['Protocolo','Pivô-mês¹','NDVI sem','NDVI com','NDMI sem','NDMI com'], ...lines]);
  text(model, 'A ablação usa as mesmas observações elegíveis. As conclusões de 2025 do Ciclo 02 continuam em seu próprio experimento.', 68, 462, 1138, 127, 31);
  footer(model, `¹ Contagem NDVI · MAE por observação · coorte ${current.development.cohort_size} · desenvolvimento 2022–2024.`);
  model.speakerNotes.text = `Protocolo ${current.development.protocol_sha256}. As previsões usam padronização estimada no treino. A comparação não mede desempenho operacional.`;

  const orbital = add(deck, 'Um par orbital, uma área comparável');
  const pair = current.spatial.cases.find(row => row.pivot_id === '12910');
  const orbitalPath = 'docs/evidencias/aquaclima-2/ciclo03/sen2-rgb-ana-12910.png';
  const orbitalManifest = JSON.parse(await fs.readFile(path.join(ROOT, path.dirname(orbitalPath), 'manifest.json')));
  const orbitalBytes = await fs.readFile(path.join(ROOT, orbitalPath));
  if (createHash('sha256').update(orbitalBytes).digest('hex') !== orbitalManifest[path.basename(orbitalPath)].sha256) throw new Error('Figura orbital divergente.');
  await image(orbital, orbitalPath, 62, 153, 709, 404, `RGB do pivô ANA 12910 em ${pair.scenes[0].date} e ${pair.scenes[1].date}`);
  text(orbital, `${pair.comparable_area_ha.toLocaleString('pt-BR')} ha`, 817, 209, 390, 91, 55, true, colors.teal);
  text(orbital, `${pair.comparable_pixels} pixels na grade de 20 m válidos nas duas observações.`, 820, 320, 380, 180, 31);
  footer(orbital, 'Composição B04/B03/B02 sob a mesma escala de reflectância · São Marcos · ANA 12910.');
  orbital.speakerNotes.text = 'As diferenças espectrais descrevem o recorte observado. Confirmação agronômica requer evidência de campo.';

  const signal = add(deck, 'O resultado depende dos resíduos de referência');
  const residuals = current.expanded_residuals;
  text(signal, `${residuals.paired_support} posições-índice comparáveis em 2025`, 68, 162, 1110, 90, 46, true, colors.teal);
  text(signal, `${residuals.paired_flags.harmonic} desvios com Ridge harmônica, ${residuals.paired_flags.rain} com Ridge de chuva e ${residuals.paired_flags_in_common} em comum.`, 68, 288, 1100, 132, 39);
  text(signal, 'O limite local usa resíduos de 2024 e pode se abster quando a calibração é instável.', 68, 473, 1100, 118, 31);
  footer(signal, 'Os 15 registros do Ciclo 02 seguem disponíveis em seu protocolo original.');

  const demo = add(deck, 'Demonstração local e continuidade');
  text(demo, 'Abra o Ciclo 03 no laboratório. Percorra a cobertura de 2025, compare protocolos e exporte a ficha orbital do pivô ANA 12910.', 67, 168, 1120, 175, 39);
  text(demo, 'A referência harmônica de dezembro de 2026 foi emitida antes do mês-alvo. A avaliação depende de observações elegíveis depois do fechamento.', 67, 385, 1110, 177, 34);
  footer(demo, 'O ZIP inclui o roteiro e os arquivos usados na demonstração sem internet.');
  return deck;
}

async function observatory() {
  const folder = path.join(ROOT, 'web/lab/cycle04');
  const currentManifest = JSON.parse(await fs.readFile(path.join(folder, 'manifest.json')));
  async function verified(name) {
    const content = await fs.readFile(path.join(folder, name));
    const record = currentManifest.files[name];
    if (content.length !== record.bytes || createHash('sha256').update(content).digest('hex') !== record.sha256) throw new Error('Evidência divergente no Ciclo 04.');
    return JSON.parse(content);
  }
  const current = await verified('summary.json');
  const replay = await verified('models-replay.json');
  const deck = Presentation.create({slideSize:size});
  cover(deck, 'AquaClima 2.0', 'Observatório agroclimático experimental · Ciclo 04', 'São Marcos e Guadalupe · Future Tech Leaders Brasil');

  const hist = add(deck, 'Cobertura histórica de São Marcos');
  const before = current.coverage.cycle03;
  const after = current.coverage.cycle04;
  const rows = Object.entries(after.year).map(([year, row]) => [year,row.potential,before.year[year].observed,row.observed,row.gaps,row.accepted_pivot_scene_pairs].map(String));
  table(hist, [['Ano · coorte 30','Potencial','Ciclo 03','Ciclo 04','Lacunas','Pivô–cena'],...rows]);
  text(hist, `${after.totals.observed.toLocaleString('pt-BR')} posições observadas em ${Object.keys(after.cells).length} células CHIRPS.`, 68, 470, 1120, 130, 36, true, colors.teal);
  footer(hist, 'O recorte novo de 2022 usa o tile T23KKA, PB 05.10 e máscara conjunta com pelo menos 70% de pixels válidos.');
  hist.speakerNotes.text = `SHA-256 do histórico ${current.history_sha256}. O acervo de 2022 preserva os valores previamente aceitos e usa uma edição separada para a recuperação.`;

  const models = add(deck, 'Contraste retrospectivo de 2025');
  const comparison = replay.metrics.filter(row => row.scenario === 'A_temporal' && row.comparison === 'nonlinear' && row.level === 'pooled');
  const labels = {harmonic:'Ridge harmônica',rain:'Ridge com chuva',temperature:'Ridge com temperatura',agroclimatic:'Ridge agroclimática',
    random_forest:'Random Forest',hist_gradient_boosting:'Hist. Gradient Boosting'};
  const benchmarks = Object.entries(labels).map(([method,label]) => {
    const a = comparison.find(row => row.method === method && row.target === 'ndvi_median');
    const b = comparison.find(row => row.method === method && row.target === 'ndmi_median');
    return [label,String(a.n),fmt(a.mae),fmt(b.mae),fmt(a.pivot_macro_mae),fmt(b.pivot_macro_mae)];
  });
  table(models, [['Modelo','Pivô–mês','MAE NDVI','MAE NDMI','Por pivô¹','Por pivô²'],...benchmarks]);
  text(models, 'A comparação usa os mesmos alvos observados para todos os modelos no contraste.', 68, 478, 1130, 107, 34);
  footer(models, 'Modelos selecionados para o slide. Treino em 2022–2024 e reavaliação pós-exposição. ¹ NDVI. ² NDMI.');
  models.speakerNotes.text = current.experiments.replay.evaluation_scope;

  const flags = add(deck, 'Concordância entre referências');
  const a = current.anomalies;
  const c04 = a.cycle04;
  text(flags, `${a.cycle03.model_evaluation_positions} pontuadas · ${a.cycle03.residual_paired_positions} comparáveis`, 67, 165, 1138, 62, 43, true, colors.teal);
  text(flags, 'No Ciclo 03, 14 posições-índice ficaram abaixo de 80% de qualidade e outras 12 tiveram abstenção harmônica.', 68, 269, 1110, 105, 34);
  text(flags, `Ciclo 04. ${c04.residual_paired_positions} posições comparáveis, ${c04.paired_flags.harmonic} sinalizações harmônicas, ${c04.paired_flags.rain} com chuva e ${c04.agreement_counts.both_same_direction ?? 0} em comum.`, 68, 424, 1122, 136, 37);
  footer(flags, 'A concordância descreve estabilidade metodológica. A confirmação agronômica requer evidência independente.');

  const orbit = add(deck, 'Investigação orbital de ANA 8087');
  const figure = 'docs/evidencias/aquaclima-2/ciclo04/ana-8087-rgb-e-delta.png';
  const proof = JSON.parse(await fs.readFile(path.join(ROOT,path.dirname(figure),'manifest.json')));
  if (createHash('sha256').update(await fs.readFile(path.join(ROOT,figure))).digest('hex') !== proof.files[path.basename(figure)].sha256) throw new Error('Figura orbital divergente.');
  await image(orbit, figure, 67, 156, 1140, 383, 'RGB de julho e outubro de 2026 e diferença do NDVI em ANA 8087');
  text(orbit, '07/07/2026 RGB', 74, 563, 350, 43, 24, true);
  text(orbit, '10/10/2026 RGB', 460, 563, 347, 43, 24, true);
  text(orbit, 'Diferença NDVI · −0,4 a 0,4', 842, 563, 370, 43, 24, true);
  footer(orbit, `${current.orbital.comparable_area_ha.toLocaleString('pt-BR')} ha comuns na grade de 20 m. A diferença usa a máscara conjunta.`);
  orbit.speakerNotes.text = current.orbital.scenes.map(row => `${row.scene_id} · lote ${row.batch_sha256}`).join('\n');

  const obs = add(deck, 'Observatório e piloto multissensor');
  text(obs, 'Sentinel-2 em 2026', 66, 168, 533, 58, 38, true, colors.teal);
  text(obs, `${current.observatory.observed} de ${current.observatory.positions} posições observadas até 26/11. Novembro tem corte parcial. A referência de dezembro fica reservada.`, 68, 265, 524, 242, 31);
  text(obs, 'Sentinel-1C RTC', 664, 168, 531, 58, 38, true, colors.teal);
  text(obs, `${current.radar.eligible_pivot_scenes} pares pivô–cena VV e VH. ${current.radar.paired_optical_rows} têm Sentinel-2 a até quatro dias. Comparação em uma única geometria orbital.`, 666, 265, 520, 242, 31);
  footer(obs, 'O radar descreve retroespalhamento e o observatório registra data de consulta e processamento.');

  const next = add(deck, 'Transferência e demonstração');
  if (current.regional) {
    text(next, `Guadalupe · ${current.regional.observed}/${current.regional.potential} posições`, 66, 164, 1110, 85, 41, true, colors.teal);
    text(next, `Série de dez pivôs em ${current.regional.observed_cells} células CHIRPS. Os modelos foram ajustados em São Marcos e aplicados à série de Guadalupe sem recalibração.`, 68, 273, 1100, 129, 33);
  }
  text(next, 'Abra o laboratório offline. Selecione uma anomalia, confira o pivô no mapa e exporte a ficha com sua proveniência.', 68, 434, 1110, 132, 35);
  footer(next, 'A avaliação em um território informa a transferência nestas condições. Outros territórios exigem validação própria.');
  return deck;
}

const decks = process.argv.includes('--cycle-04') ? [['aquaclima-ciclo-04', await observatory(), [2,3]]]
  : process.argv.includes('--cycle-03') ? [['aquaclima-ciclo-03', await historical(), [2,3]]]
  : [['aquaclima-2-ftl', await research(), [4]], ['aquaclima-2-climate-tech', product(), []]];
for (const [name, deck, nativeTables] of decks) {
  const dir = path.join(BUILD, name);
  await fs.mkdir(dir, { recursive:true });
  await fs.mkdir(OUT, { recursive:true });
  const candidate = path.join(dir, 'candidate.pptx');
  const final = path.join(OUT, `${name}.pptx`);
  await (await PresentationFile.exportPptx(deck)).save(candidate);
  await finalizePresentation({ workspaceDir:ROOT, candidatePath:candidate, finalPath:final, pythonExecutable:PYTHON,
    integrityValidatorPath:path.join(SKILL, 'container_tools/inspect_presentation_package_integrity.py'),
    layoutValidatorPath:path.join(SKILL, 'container_tools/inspect_presentation_layout_geometry.py'),
    layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit',
      ...nativeTables.flatMap(n => ['--require-native-table-slide', String(n)])],
    explicitTotalSlideCount:deck.slides.items.length, requiredNativeTableOwnerSlides:nativeTables,
    fontPolicy:{ basis:'design', families:['Arial'] }, verifyArtifactToolImport:true,
    receiptPath:path.join(dir, 'validation.json') });
  for (const [i, slide] of deck.slides.items.entries()) {
    const image = await deck.export({ slide, format:'png', scale:1 });
    await fs.writeFile(path.join(dir, `slide-${String(i + 1).padStart(2,'0')}.png`), new Uint8Array(await image.arrayBuffer()));
  }
  console.log(`${name}: ${deck.slides.items.length} slides verificados.`);
}
