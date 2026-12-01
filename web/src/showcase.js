import { currentCycle04 } from './cycle04-data.js';
import { mountDemoMode } from './demo-mode.js';

let tour;
export const endShowcase = () => tour?.getState().active ? tour.end() : undefined;

export async function startShowcase({button,workspace,laboratory}) {
  if (tour?.getState().active) return;
  const length = document.querySelector('#showcase-length').value;
  const saved = {url:location.href,scroll:scrollY,lab:laboratory.getController()?.capture(),
    mapHidden:document.querySelector('#observatorio').hidden};
  const [{data}, portal] = await Promise.all([currentCycle04(),workspace()]);
  await portal.ready();
  if (!button.isConnected) return;
  if (document.querySelector('.work-controls').hidden) throw new Error('Abra a edição disponível antes da demonstração.');
  const example = data.anomalies.cases.find(row => row.agreement === 'both_same_direction');
  if (!example) throw new Error('A edição não contém o caso temporal usado nesta demonstração.');
  const temporal = {region:'sao-marcos',pivot:example.pivot_id,month:example.month,index:example.target.split('_')[0]};
  const pair = data.orbital;
  const orbital = {region:'sao-marcos',pivot:pair.pivot_id,month:pair.scenes[1].date.slice(0,7),index:'ndvi'};
  const radar = {...orbital,month:'2025-07'};
  const regional = {region:'guadalupe',month:'2025-07',index:'ndvi'};
  const short = [
    {id:'temporal',title:'Um desvio que merece revisão',text:'Confronte o valor observado, os resíduos, os limiares e a qualidade. Dois modelos apontam na mesma direção para esta posição. A causa agronômica requer verificação em campo.'},
    {id:'orbital',title:'O que mudou dentro do pivô',text:`Compare ${pair.scenes[0].date} e ${pair.scenes[1].date} no pivô ANA ${pair.pivot_id}. Use a escala complementar e confronte as medianas das cenas com a referência mensal de outubro. O desvio sazonal é descritivo.`},
    {id:'radar',title:'Radar e óptico medem propriedades diferentes',text:`Ainda em ANA ${pair.pivot_id}, volte de 2026 ao piloto RTC de 2025. Veja VV e VH por pivô e o intervalo até a passagem óptica próxima.`},
    {id:'regional',title:'O papel da chuva muda entre territórios',text:'Compare a ablação em São Marcos e a transferência para Guadalupe. Os erros são pareados dentro de cada território. Estes resultados orientam a próxima validação.'},
  ];
  const expanded = [
    {id:'territory',title:'Onde existe evidência para investigar',text:'Confira os pivôs no mapa e o calendário de observações. A cobertura muda entre regiões, datas e produtos.'},
    short[0], {id:'sheet',title:'Uma investigação que pode ser reaberta',text:'A ficha A4 conserva o recorte, os dados e a edição. Use as instruções da ficha para reabrir a investigação.'},
    short[1],short[2],short[3],
    {id:'limits',title:'O que a evidência sustenta',text:'A plataforma indica onde revisar uma mudança espectral. Cultura, manejo, volume de água e eventos confirmados exigem fontes independentes.'},
  ];
  const steps = length === 'full' ? expanded : short;
  tour?.destroy();
  tour = mountDemoMode({button,steps,id:'showcase-title',label:length === 'full' ? 'Roteiro completo' : 'Cerca de 3 minutos',bindStart:false,
    captureState:() => ({...saved,workspace:portal.capture()}),
    async onStep(step) {
      if (step.id === 'territory' || step.id === 'temporal' || step.id === 'sheet') {
        const tab = step.id === 'temporal' || step.id === 'sheet' ? 'residuals' : 'series';
        await portal.select({...temporal,tab,layer:step.id === 'temporal' ? 'agreement' : 'coverage'});
        location.hash = step.id === 'territory' ? 'observatorio' : 'pivo';
        document.querySelector(location.hash).scrollIntoView({block:'start',behavior:'instant'});
      } else if (step.id === 'limits') {
        location.hash = 'proveniencia';
      } else {
        const selection = {orbital,radar,regional}[step.id];
        await portal.select(selection);
        await laboratory.open(step.id,selection);
      }
    },
    async onRestore(previous) {
      await portal.restore(previous.workspace);
      laboratory.getController()?.restore(previous.lab);
      history.replaceState(null,'',previous.url);
      if (previous.mapHidden) for (const id of ['observatorio','pivo']) document.getElementById(id).hidden = true;
      window.dispatchEvent(new CustomEvent('hashchange',{detail:{preserveScroll:true}}));
      window.scrollTo({top:previous.scroll,behavior:'instant'});
    },
  });
  button.disabled = false;
  button.focus({preventScroll:true});
  await tour.start();
}
