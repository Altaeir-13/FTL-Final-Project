/** A local, editable FTL deck with figures from the Cycle 04 scientific inventory. */
import {readFile,mkdir} from 'node:fs/promises';
import {resolve,extname} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

const runtime = process.env.AQUACLIMA_ARTIFACT_MODULES;
if (!runtime) throw new Error('Defina AQUACLIMA_ARTIFACT_MODULES com o runtime de apresentações.');
const {Presentation,PresentationFile} = await import(pathToFileURL(resolve(runtime,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const revised = process.argv.includes('--cycle06');
const figures = 'docs/ciclo05/figuras';
const build = `build/${revised ? 'cycle06' : 'cycle05'}`;
const captures = `${build}/auditoria/depois`;
const output = `${build}/materiais`;
const lab = 'web/lab/cycle04';
const inventory = JSON.parse(await readFile(`${lab}/manifest.json`));
async function verified(name) {
  const bytes = await readFile(`${lab}/${name}`);
  const {bytes:expected,sha256} = inventory.files[name];
  if (bytes.length !== expected || createHash('sha256').update(bytes).digest('hex') !== sha256) throw new Error(`Insumo divergente: ${name}`);
  return bytes;
}
const data = JSON.parse(await verified('summary.json'));
const development = JSON.parse(await verified('models-development.json')).metrics;
const replay = JSON.parse(await verified('models-replay.json')).metrics;
const fmt = (value,digits=0) => value.toLocaleString('pt-BR',{minimumFractionDigits:digits,maximumFractionDigits:digits});
const best = (pool,target) => pool.filter(row => row.target === `${target}_median` && row.scenario === 'A_temporal' && row.comparison === 'nonlinear' && row.level === 'pooled')
  .sort((a,b) => a.mae-b.mae)[0];
const palette = {navy:'#102f3b',ink:'#142e3a',muted:'#435d67',blue:'#176d81',tint:'#e4f2f3',white:'#ffffff',paper:'#f4f8f8',aqua:'#97d6d9',orange:'#a4522b',light:'#c9dce2'};
const deck = Presentation.create({slideSize:{width:1280,height:720}});

function shape(slide, geometry, x,y,w,h,fill) {
  return slide.shapes.add({geometry,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});
}
function text(slide,value,x,y,w,h,{size=26,bold=false,color=palette.ink}={}) {
  const box = shape(slide,'textbox',x,y,w,h,'none');
  box.text = value;
  box.text.style = {typeface:'Arial',fontSize:size,bold,color,wrap:'square',autoFit:'none',insets:0,verticalAlignment:'top'};
  return box;
}
function footer(slide,label,dark=false) {
  shape(slide,'rect',62,658,1156,1,dark ? '#5d7a86' : '#bacdd3');
  text(slide,label,62,670,1060,24,{size:16,color:dark ? palette.light : palette.muted});
  text(slide,String(deck.slides.items.length).padStart(2,'0'),1166,669,52,25,{size:17,bold:true,color:dark ? palette.aqua : palette.blue});
}
function page(title, section, notes, source) {
  const slide = deck.slides.add();
  slide.background.fill = palette.paper;
  shape(slide,'rect',0,0,1280,8,palette.navy);
  text(slide,section.toUpperCase(),62,42,1150,28,{size:17,bold:true,color:palette.blue});
  text(slide,title,62,78,1156,82,{size:46,bold:true});
  slide.speakerNotes.text = notes;
  footer(slide,source);
  return slide;
}
function statement(slide,head,body,x,y,w) {
  shape(slide,'rect',x,y,5,98,palette.blue);
  text(slide,head,x+17,y,w-17,39,{size:28,bold:true});
  text(slide,body,x+17,y+42,w-17,80,{size:23,color:palette.muted});
}
function metric(slide,value,label,x,y,w) {
  text(slide,value,x,y,w,78,{size:62,bold:true,color:palette.blue});
  text(slide,label,x,y+82,w,88,{size:22,color:palette.muted});
}
async function picture(slide, path, x,y,w,h,alt, bytes) {
  const asset = bytes ?? await readFile(path);
  slide.images.add({blob:asset.buffer.slice(asset.byteOffset,asset.byteOffset+asset.byteLength),
    contentType:extname(path) === '.jpg' ? 'image/jpeg' : 'image/png',alt,fit:'contain',position:{left:x,top:y,width:w,height:h}});
}

{
  const slide = deck.slides.add();
  slide.background.fill = palette.navy;
  shape(slide,'rect',780,0,500,657,'#183f4d');
  shape(slide,'ellipse',62,56,35,35,palette.aqua);
  shape(slide,'ellipse',69,63,21,21,palette.navy);
  text(slide,'FUTURE TECH LEADERS BRASIL',111,63,600,35,{size:18,bold:true,color:palette.aqua});
  text(slide,'AquaClima 2.0',62,173,700,117,{size:83,bold:true,color:palette.white});
  text(slide,'Investigação geoespacial\nda vegetação irrigada',64,290,676,135,{size:43,color:palette.white});
  text(slide,'Randerson Sousa de Sá Nunes',65,500,620,48,{size:25,color:palette.light});
  const asset = data.orbital.products.false_colour.first;
  await picture(slide,asset,832,128,385,375,'Recorte Sentinel-2 L2A em falsa cor, ANA 8087 em 07/07/2026',await verified(`orbital/${asset}`));
  text(slide,'ANA 8087 · Sentinel-2 L2A · 07/07/2026',795,534,475,58,{size:19,color:palette.light});
  footer(slide,'São Marcos e Guadalupe · Contains modified Copernicus Sentinel data 2026',true);
  slide.speakerNotes.text = 'Qual área merece revisão em campo? O projeto organiza observações espectrais, contexto meteorológico e evidências com origem verificável. Arte orbital verdadeira, em grade de 20 m e falsa cor.';
}

{
  const slide = page('Qual pivô merece revisão em campo?','Problema','Abra com a decisão do técnico. Mudanças em imagens podem ter causas diversas. O primeiro passo é verificar se o dado e a comparação existem.', 'Escopo · triagem técnica com observações orbitais');
  text(slide,'Uma queda no índice\npede contexto.',62,216,580,150,{size:53,bold:true});
  text(slide,'A série pode ter lacunas. A qualidade varia por data. Fenologia e manejo também mudam o sinal.',65,388,545,170,{size:31,color:palette.muted});
  statement(slide,'Onde?','Localize o polígono e a observação com qualidade suficiente.',700,188,475);
  statement(slide,'Quando?','Veja a data, as lacunas e a referência de época.',700,330,475);
  statement(slide,'Que evidência?','Reúna as cenas, os resíduos e a origem dos valores.',700,472,475);
}

{
  const slide = page('O satélite registra o comportamento espectral','Observação da Terra','NDVI usa vermelho e NIR. NDMI usa NIR e SWIR. As razões são adimensionais e descrevem propriedades da vegetação. Radar acrescenta retroespalhamento.', 'Copernicus Sentinel-2 MSI L2A · fórmula NDMI USGS · CHIRPS v3 · NASA POWER');
  for (const [i,[label,formula,body]] of [['NDVI','(NIR − vermelho) / (NIR + vermelho)','Resposta à vegetação e à estrutura do dossel.'],
    ['NDMI','(NIR − SWIR) / (NIR + SWIR)','Sensibilidade à estrutura e ao conteúdo de água da vegetação.']].entries()) {
    const x = i ? 650 : 64;
    shape(slide,'rect',x,200,540,270,palette.tint);
    text(slide,label,x+22,226,495,61,{size:52,bold:true,color:palette.blue});
    text(slide,formula,x+23,304,498,61,{size:29,bold:true});
    text(slide,body,x+23,381,490,71,{size:25,color:palette.muted});
  }
  text(slide,'Chuva e temperatura ajudam a contextualizar o comportamento medido por célula meteorológica.',66,512,1128,74,{size:27,color:palette.muted});
}

{
  const slide = page('Da geometria ao caso investigável','Método','Mostre como as fontes entram e a qualidade remove pixels. O agregado mensal dá pesos iguais às cenas aceitas e mantém lacunas no calendário.', 'ANA 2022 · Sentinel-2 L2A · CHIRPS Final · NASA POWER');
  const steps = [['1','Delimitar','Polígonos ANA e coortes por território.'],['2','Observar','Sentinel-2 L2A, SCL e triagem de pixels.'],['3','Comparar','Séries mensais, clima e referências em suporte comum.'],['4','Investigar','Resíduos, imagens, radar e ficha com origem verificável.']];
  steps.forEach(([num,head,body],i) => {
    const x = 63+291*i;
    shape(slide,'rect',x,206,271,286,i % 2 ? '#edf5f6' : palette.tint);
    text(slide,num,x+18,224,230,54,{size:42,bold:true,color:palette.blue});
    text(slide,head,x+18,295,237,51,{size:32,bold:true});
    text(slide,body,x+18,365,230,102,{size:23,color:palette.muted});
  });
  text(slide,'Aceitação por cena: pelo menos 70% de pixels conjuntamente válidos.',65,540,1120,52,{size:26,bold:true});
}

{
  const slide = page('Dois territórios com papéis distintos','Dados','São Marcos é o estudo principal. Guadalupe é a coorte de transferência. Os pontos no mapa são centros dos polígonos. A grade de precipitação é mais fina que a de temperatura.', 'Geometrias ANA 2022 · cobertura do manifesto científico do Ciclo 04');
  await picture(slide,`${figures}/territorios.png`,52,168,805,405,'Mapas das coortes de São Marcos e Guadalupe, norte, escala e coordenadas');
  const coverage = data.coverage.cycle04.totals;
  metric(slide,`${fmt(coverage.observed)}/${fmt(coverage.potential)}`,'posições observadas em São Marcos, 2022–2025',885,188,335);
  metric(slide,`${data.regional.observed}/${data.regional.potential}`,'posições observadas em Guadalupe, 2025',885,371,335);
  text(slide,'26 células CHIRPS em São Marcos e 5 em Guadalupe. A temperatura do estudo principal ocupa 5 células NASA POWER.',63,585,1156,51,{size:21,color:palette.muted});
}

{
  const slide = page('O menor erro mudou por índice e por ano','Resultados','Sete modelos de mesmo suporte dentro de cada recorte. 2025 já havia sido explorado. Outros protocolos avaliam retenção de pivô, célula ou célula e ano, com denominadores diferentes.', 'MAE adimensional · protocolo A · contraste de sete modelos em suporte comum');
  const values = [[best(development,'ndvi'),'2024 · NDVI','Histogram Gradient Boosting'],[best(development,'ndmi'),'2024 · NDMI','Random Forest'],
    [best(replay,'ndvi'),'2025 · NDVI','Ridge com temperatura'],[best(replay,'ndmi'),'2025 · NDMI','Ridge com temperatura']];
  values.forEach(([row,scope,model],i) => {
    const x = i%2 ? 646 : 63, y = i>1 ? 391 : 190;
    shape(slide,'rect',x,y,553,176,i>1 ? '#eaf1f3' : palette.tint);
    text(slide,scope,x+15,y+10,480,35,{size:22,bold:true});
    text(slide,model,x+15,y+57,320,64,{size:27,bold:true});
    text(slide,fmt(row.mae,4),x+348,y+44,186,67,{size:47,bold:true,color:palette.blue});
    text(slide,`${row.n} posições comuns`,x+15,y+134,470,29,{size:19,color:palette.muted});
  });
  text(slide,'A reavaliação de 2025 é retrospectiva e pós-exposição.',63,587,1140,41,{size:24,color:palette.muted});
}

{
  const slide = page('O efeito da chuva mudou entre territórios','Transferência regional','A ablação mede contribuição preditiva condicional. Nos pivôs de São Marcos o erro subiu e, na transferência direta para Guadalupe, caiu. Os ganhos são modestos e o desenho é exploratório.', 'Ciclo 04 · Δ MAE calculado sobre valores arredondados a quatro casas');
  await picture(slide,`${figures}/transferencia.png`,68,181,800,410,'Barras dos deltas pareados da chuva em São Marcos e Guadalupe em 2025');
  statement(slide,'São Marcos','A chuva elevou o erro no replay de 2025.',897,195,308);
  statement(slide,'Guadalupe','A chuva reduziu o erro na transferência direta.',897,349,308);
  text(slide,'Cada diferença usa observações comuns dentro do próprio território.',70,603,1130,38,{size:22,color:palette.muted});
}

{
  const slide = page('A concordância ajuda a priorizar revisão','Anomalias','Calibração por pivô, índice e método em resíduos de 2024 fora do treino. Cite MAD, estabilidade à omissão e qualidade. Em agosto de 2025, ANA 12957 sinalizou em NDVI pelos dois modelos.', 'Motor de resíduos do Ciclo 04 · posições-índice em suporte comum');
  const a = data.anomalies.cycle04;
  metric(slide,fmt(a.residual_paired_positions),'posições-índice comparáveis',68,190,306);
  metric(slide,fmt(a.paired_flags.harmonic),'sinalizações harmônicas',395,190,230);
  metric(slide,fmt(a.paired_flags.rain),'sinalizações com chuva',650,190,230);
  metric(slide,fmt(a.agreement_counts.both_same_direction),'concordantes no mesmo sentido',916,190,292);
  shape(slide,'rect',64,420,1154,155,palette.tint);
  text(slide,'ANA 12957 · agosto de 2025 · NDVI',86,450,1100,40,{size:34,bold:true});
  text(slide,'Confira observado, estimativas, limiares e qualidade no mesmo recorte.',86,510,1075,53,{size:26,color:palette.muted});
  text(slide,'A confirmação da causa exige evidência de campo.',67,603,1115,35,{size:22,color:palette.muted});
}

if (revised) {
  const slide = page('ANA 8087 no contexto sazonal','Centro orbital',
    'Mascaramos as duas cenas na mesma grade de 20 m. Julho registrou 1,8 mm, NDVI mensal 0,545, referência 0,403 e desvio +0,142. Outubro registrou 142,3 mm, NDVI mensal 0,172, referência 0,177 e desvio −0,005. O agregado mensal reúne as cenas aceitas. O desvio sazonal é descritivo. A sinalização do motor requer avaliação e limiares próprios. As evidências de campo são necessárias para atribuir colheita, irrigação, estresse hídrico ou doença.',
    'Ciclo 04 · Contains modified Copernicus Sentinel data 2026 · CHIRPS v3 Final');
  await picture(slide,`${figures}/orbital.png`,56,158,1166,282,'RGB em 07/07 e 10/10/2026 e delta NDVI nas escalas fixa e complementar');
  statement(slide,'Medianas das cenas  0,616 → 0,153','1.327 pixels comuns em 53,08 ha. Todos reduziram NDVI.',66,449,573);
  statement(slide,'NDVI mensal de outubro  0,172','Referência histórica 0,177. Desvio sazonal −0,005.',664,449,540);
  text(slide,'07/07 e 10/10/2026 · A escala de ±0,6 inclui toda a faixa de diferenças.',67,601,1140,37,{size:22,color:palette.muted});
} else {
  const slide = page('A mudança varia dentro do pivô ANA 8087','Centro orbital','A comparação preserva a mesma grade EPSG:32723, com máscara conjunta. O dia final menos inicial vale por pixel. A escala fixa recorta 1.246 pixels de NDVI abaixo do limite e a complementar usa os mesmos pixels.', 'Sentinel-2 MSI L2A · Contains modified Copernicus Sentinel data 2026');
  await picture(slide,`${figures}/orbital.png`,56,182,1166,336,'RGB nas duas datas e delta NDVI nas escalas fixa e complementar');
  text(slide,'53,08 ha válidos nas duas datas',63,536,750,52,{size:37,bold:true,color:palette.blue});
  text(slide,'1.327 pixels comuns · 20 m · 07/07 e 10/10/2026',64,593,1130,42,{size:24,color:palette.muted});
}

{
  const slide = page('Radar e óptico ampliam a evidência','Piloto multissensor','O RTC usado tem espaçamento de 10 m e resolução nominal aproximada de 20 × 22 m. VV e VH são medianas de gamma zero em dB por polígono. Cinco passagens sem par óptico próximo têm causa indeterminada.', 'Sentinel-1C RTC · Sentinel-2 L2A · estatísticas por polígono ANA');
  statement(slide,'Radar · Sentinel-1C','VV e VH em dB. Órbita relativa 126 descendente, modo IW.',66,204,540);
  statement(slide,'Óptico · Sentinel-2','NDVI e NDMI nas observações elegíveis mais próximas.',655,204,535);
  metric(slide,fmt(data.radar.eligible_pivot_scenes),'pares pivô–cena VV/VH válidos',66,378,550);
  metric(slide,fmt(data.radar.paired_optical_rows),'pares com óptico a até quatro dias',655,378,520);
  text(slide,'O acervo RTC não contém ângulo de incidência local.',66,603,1115,32,{size:22,color:palette.muted});
}

{
  const slide = page('Do mapa à ficha em uma edição verificável','Plataforma WebGIS','Use a captura para explicar a seleção sincronizada. O link da investigação vincula os inventários científico e de apresentação e a identidade do recorte. O pacote funciona em loopback com rede externa bloqueada.', 'Captura real da candidata AquaClima 2.0 · Microsoft Edge');
  await picture(slide,`${captures}/mapa-1440.jpg`,59,166,788,465,'Captura real do observatório territorial AquaClima em 1440 px');
  statement(slide,'Encontre um pivô','Filtre território, mês, índice e elegibilidade.',875,210,329);
  statement(slide,'Examine a evidência','Leia séries, clima, resíduos e imagens disponíveis.',875,365,329);
  statement(slide,'Compartilhe a seleção','Exporte a ficha A4 ou use o link da mesma edição.',875,517,329);
}

{
  const slide = page('A evidência orienta a próxima investigação','Conclusão','Feche com a clareza científica. Aderência temática aos ODS, sem medida de impacto. Próximas validações em campo, avaliação prospectiva de dezembro e replicação territorial.', 'ODS 6 e 13 · relação temática com ODS 2 e 9 · documentação ONU');
  text(slide,'Onde revisar, quando revisar\ne quais dados sustentam a decisão.',63,205,1145,151,{size:58,bold:true});
  statement(slide,'Limites atuais','Lacunas ópticas, clima por célula e transferência exploratória.',64,409,553);
  statement(slide,revised ? 'Perspectiva Climate Tech' : 'Próxima validação',
    revised ? 'Medir tempo e utilidade da triagem com equipes. Validar dezembro com observações.' : 'Dezembro prospectivo e cotejo com observações de campo.',650,409,556);
  text(slide,'AquaClima 2.0 · demonstração guiada disponível no pacote offline.',65,596,1120,41,{size:24,color:palette.blue});
}

{
  const slide = page('O que muda em cada protocolo','Apoio · validação','A e D separam 2024. B retém o pivô e C retém a célula CHIRPS. Há expurgo de aquisições comuns por data UTC e plataforma. O replay é pós-exposição.', 'Inventários de experimentos do Ciclo 04 · treinamento dentro da partição');
  [['A · Temporal','Ano posterior em pivôs conhecidos.'],['B · Espacial','Pivô inédito com exclusão de aquisições comuns.'],
    ['C · Multicélula','Célula CHIRPS inédita.'],['D · Espaço-temporal','Célula inédita e ano posterior.']].forEach(([head,body],i) =>
      statement(slide,head,body,i%2 ? 648 : 64,i>1 ? 386 : 190,536));
  text(slide,'Dezembro de 2026 tem emissão anterior ao mês-alvo e aguarda avaliação.',65,563,1138,66,{size:26,bold:true});
}

{
  const slide = page('A cobertura manteve as lacunas explícitas','Apoio · qualidade e calendário','A recuperação de 155 chaves acrescentou observações de 2022. Os produtos dos baselines 04.00 e 03.00 aguardam auditoria própria. O ano de 2026 tem corte parcial em novembro.', 'Manifesto de São Marcos · posições mensais observadas e calendário potencial');
  await picture(slide,`${figures}/cobertura.png`,64,175,826,415,'Cobertura observada de São Marcos de 2022 a 2025 sobre 360 posições por ano');
  metric(slide,`${data.observatory.observed}/${data.observatory.positions}`,'posições no observatório de 2026 até 26/11',916,210,301);
  text(slide,'Última observação aceita em 16/11. CHIRPS Final até outubro no acervo.',916,406,292,143,{size:23,color:palette.muted});
}

{
  const slide = page('Como conferir a mesma investigação','Apoio · reprodutibilidade','Mostre SHA-256, data e edição. A validação de produto foi feita na candidata offline; produção continua na versão autorizada.', 'Guia do pacote offline · manifestos científico e de apresentação');
  statement(slide,'Edição','Os manifestos ligam tabelas e rasters ao snapshot científico.',65,189,726);
  statement(slide,'Recorte','O endereço conserva território, pivô, mês, índice e identidade.',65,334,726);
  statement(slide,'Conferência','O verificador compara o inventário SHA-256 e a ficha pode ser reaberta.',65,476,726);
  await picture(slide,`${captures}/ficha-integrada.jpg`,813,175,404,445,'Prévia A4 da ficha integrada de ANA 8087');
}

await mkdir(output,{recursive:true});
const file = await PresentationFile.exportPptx(deck);
await file.save(`${output}/apresentacao-ftl.pptx`);
console.log(`${deck.slides.items.length} slides editáveis.`);
