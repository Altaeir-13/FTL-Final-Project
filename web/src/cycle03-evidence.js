import { AQUACLIMA_VERSION, evidenceReopening } from './evidence-report.js';

const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const num = (value, digits = 3) => Number.isFinite(value) ? value.toLocaleString('pt-BR', {maximumFractionDigits:digits}) : '—';

// Matplotlib palettes of the verified PNGs, from their lower to upper limits.
const colors = {
  ndvi: '#8e0152,#c51b7d,#de77ae,#f1b6da,#fde0ef,#f7f7f7,#e6f5d0,#b8e186,#7fbc41,#4d9221,#276419',
  ndmi: '#543005,#8c510a,#bf812d,#dfc27d,#f6e8c3,#f5f5f5,#c7eae5,#80cdc1,#35978f,#01665e,#003c30',
  difference: '#7f3b08,#b35806,#e08214,#fdb863,#fee0b6,#f7f7f7,#d8daeb,#b2abd2,#8073ac,#542788,#2d004b',
};

function orbitalScale(palette, limit) {
  const caption = palette === 'difference' ? 'Δ índice' : palette.toUpperCase();
  return `<div class="orbital-scale" role="img" aria-label="${caption}, de −${num(limit)} a ${num(limit)}">
    <div class="scale-bar" style="background:linear-gradient(to right,${colors[palette]})"></div>
    <div class="scale-ticks"><span>−${num(limit)}</span><span>0</span><span>+${num(limit)}</span></div></div>`;
}

export function orbitalClipping(scale) {
  const {below,above,min,max,common_pixels:common,limit} = scale;
  if (![below,above,common].every(Number.isSafeInteger) || below < 0 || above < 0 || common <= 0 || below+above > common ||
    ![limit,min,max].every(Number.isFinite) || min > max || min < -limit || max > limit) {
    throw new Error('A faixa complementar diverge da auditoria dos pixels comparáveis.');
  }
  return `Escala fixa (−0,4 a 0,4): ${num(below,0)} pixels ficam abaixo e ${num(above,0)} acima, de ${num(common,0)} (${num(100*(below+above)/common,1)}%). ` +
    `Escala complementar (−${num(limit,1)} a ${num(limit,1)}): 0 pixels fora da escala (0%). Intervalo medido: ${num(min,4)} a ${num(max,4)}.`;
}

export async function orbitalEvidence({ pair, index, history, residuals, model, image, seasonalReference = false, visual }) {
  const assetURL = async name => {
    const {bytes} = await image(name);
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error('Falha ao incorporar imagem orbital.'));
      reader.readAsDataURL(new Blob([bytes], {type:'image/png'}));
    });
  };
  const [assets, delta] = await Promise.all([
    Promise.all((visual?.dates ?? pair.rgb.map(item => item.asset)).map(assetURL)),
    visual?.difference ? assetURL(visual.difference) : null,
  ]);
  const statistics = pair.indices[index];
  const change = statistics.changes.find(item => item.threshold === .15);
  const pivot = pair.pivot_id;
  const seasons = pair.scenes.map(scene => {
    const month = scene.date.slice(0, 7);
    const context = history.positions.find(row => row.pivot_id === pivot && row.month === month);
    const signal = residuals?.rows.find(row => row.pivot_id === pivot && row.month === month && row.target === `${index}_median` && row.model === model);
    const expected = seasonalReference ? context?.[`historical_${index}_median`] : signal?.predicted;
    const deviation = seasonalReference ? context?.[`delta_${index}_median`] : signal?.residual;
    return {scene, context, expected, deviation};
  });
  return `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
    <title>AquaClima · Ficha ANA ${escape(pivot)}</title><style>
    body{max-width:820px;margin:2rem auto;padding:0 1.2rem;font:15px/1.5 system-ui;color:#183a34} h1,h2{line-height:1.15}
    table{border-collapse:collapse;width:100%;font-size:.93rem}td,th{border-bottom:1px solid #9eb4aa;padding:.45rem;text-align:left}
    .pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.2rem} figure{margin:0}img{display:block;width:100%;max-height:290px;object-fit:contain;image-rendering:pixelated}
    code{overflow-wrap:anywhere}section,figure{break-inside:avoid}@page{size:A4;margin:12mm}
    .orbital-scale{width:min(100%,48mm);margin:5px auto 0;font:12px/1.2 system-ui}
    .scale-bar{height:8px;border:1px solid #9eb4aa;print-color-adjust:exact;-webkit-print-color-adjust:exact}
    .scale-ticks{display:flex;justify-content:space-between}
    @media print{body{margin:0;padding:0;color:black} .pair img{max-height:52mm} .delta img{max-height:50mm}}
    </style></head><body><header><h1>Investigação orbital · ANA ${escape(pivot)}</h1>
    <p>AquaClima ${AQUACLIMA_VERSION} · Bacia do São Marcos · ${escape(index.toUpperCase())} · grade Sentinel-2 MSI de 20 m</p></header>
    <section><h2>Área comparada</h2><p>${num(pair.comparable_pixels, 0)} pixels válidos nas duas cenas, equivalentes a ${num(pair.comparable_area_ha, 2)} ha.
    ${num(change.changed_fraction * 100, 1)}% da área comum mudou em magnitude de pelo menos 0,15. Houve ${num(change.increase_pixels,0)} pixels com aumento e ${num(change.decrease_pixels,0)} com redução.</p>
    <p>Medianas das cenas nos pixels comuns de ${num(statistics.common_dates[0].percentiles[50])} e ${num(statistics.common_dates[1].percentiles[50])} na ordem das datas. A interpretação agronômica requer evidência independente.</p></section>
    <section><h2>Imagens ${escape(visual?.layer ?? 'RGB')} verificadas</h2><div class="pair">${seasons.map(({scene}, i) => `<figure><img src="${assets[i]}" alt="Sentinel-2 ${escape(visual?.layer ?? 'RGB')} em ANA ${escape(pivot)}, ${escape(scene.date)}"><figcaption>${escape(scene.date)} · ${escape(scene.scene_id)} · ${num(scene.valid_pixel_pct, 1)}% válidos</figcaption></figure>`).join('')}</div>
    ${visual?.indexLayer ? orbitalScale(index, 1) : ''}
    ${visual ? `<p>Comparador ao exportar: ${escape(visual.mode)}${visual.split == null ? '' : ` · divisão em ${visual.split}%`}.</p>` : ''}</section>
    ${delta ? `<section><h2>Mapa de diferenças · ${escape(index.toUpperCase())}</h2><figure class="delta"><img src="${delta}" alt="Diferença ${escape(index.toUpperCase())}, data final menos inicial">${orbitalScale('difference', visual.extent)}<figcaption>${escape(visual.legend)} · final menos inicial. Transparência indica área fora da geometria ou pixels excluídos pela máscara conjunta.</figcaption></figure><p>${escape(visual.clipping)}</p></section>` : ''}
    <section><h2>Contexto dos meses observados</h2><table><thead><tr><th>Mês</th><th>CHIRPS Final</th><th>Observado mensal</th><th>${seasonalReference ? 'Mediana histórica' : 'Estimado mensal'}</th><th>${seasonalReference ? 'Desvio sazonal' : 'Resíduo'}</th></tr></thead><tbody>
    ${seasons.map(({scene, context, expected, deviation}) => `<tr><th scope="row">${escape(scene.date.slice(0,7))}</th><td>${Number.isFinite(context?.precip_mm) ? `${num(context.precip_mm, 1)} mm` : '—'}</td><td>${num(context?.[`${index}_median`])}</td><td>${num(expected)}</td><td>${deviation > 0 ? '+' : deviation < 0 ? '−' : ''}${num(Number.isFinite(deviation) ? Math.abs(deviation) : null)}</td></tr>`).join('')}
    </tbody></table><p>CHIRPS retrata a célula meteorológica. ${seasonalReference ? 'Os agregados mensais usam as cenas aceitas. A mediana histórica usa o mesmo mês e pivô em pelo menos dois anos de 2022 a 2025. O desvio sazonal é descritivo. Uma sinalização do motor de resíduos exige avaliação e limiares próprios.' : `Quando disponível, o resíduo é mensal e pertence à reavaliação retrospectiva de 2025 pela ${model === 'rain' ? 'Ridge com chuva' : 'Ridge harmônica'}.`}</p></section>
    <section><h2>Proveniência</h2><ul>${seasons.map(({scene}, i) => `<li>${escape(scene.scene_id)} · ${escape(scene.grid_crs)} · PB ${escape(scene.baseline)} · lote <code>${escape(scene.batch_sha256)}</code> · XML <code>${escape(pair.rgb[i].calibration_sha256)}</code></li>`).join('')}</ul><p>Histórico <code>${escape(history.monthly_sha256)}</code></p>
    ${visual ? `<p>Inventário científico <code>${escape(visual.inventory)}</code><br>Inventário de apresentação <code>${escape(visual.presentation)}</code></p>` : ''}
    <p>Contains modified Copernicus Sentinel data ${escape(pair.scenes[0].date.slice(0,4))}.</p></section>
    ${visual ? `<section><h2>Reabertura do comparador</h2>${evidenceReopening(visual.href, 'Reabrir o comparador e a seleção exportada')}</section>` : ''}</body></html>`;
}
