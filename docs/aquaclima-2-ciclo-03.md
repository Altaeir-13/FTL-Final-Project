# AquaClima 2.0 · Ciclo 03

## Checkpoint de partida

O checkout iniciou em `eb1e2bc`, na branch `codex/aquaclima-2.0`. A árvore estava limpa. Os pacotes congelados do WebGIS e a entrega FTL conferiram com `d899f76`. A inspeção do ZIP do Ciclo 02 conferiu 95 arquivos pela lista SHA-256 e CRC. O manifesto científico 1.0.0 publicado tem SHA-256 `69fb2f8083daaf2cc8bcb4b062bb922d36b40ea849468b778d3397aae1ae49b8`. A `main` remota apontava para `ad107d0c29c63ad9eb9f91a5970d96906676e3df` e o PR #4 permanecia aberto. A inspeção inicial não encontrou processos de aquisição do AquaClima nem downloads parciais nas raízes de Sentinel-2 e CHIRPS. [Ciclo 01](aquaclima-2-ciclo-01.md), [Ciclo 02](aquaclima-2-ciclo-02.md).

O ambiente tem Ryzen 5 5600, seis núcleos, 12 threads lógicas, 31,91 GiB de RAM e 68,18 GiB livres na unidade do projeto. Python 3.12.13 está disponível no ambiente `.venv`, e Node.js 24.16.0 no host.

## Protocolo de aquisição histórica

As âncoras do grupo 01 usam o acervo homologado de 2022–2024. Os demais grupos usam Sentinel-2 Collection 1 no protocolo mensal existente, com até seis candidatos, até duas datas aceitas, validação radiométrica e mínimo de 70% dos pixels válidos. Cada grupo e ano tem sua própria raiz. As observações consolidadas distinguem a origem homologada da expansão C1. Os produtos mensais com lacunas conservam o motivo de exclusão. O limite de memória do cache de intervalos COG é 256 MiB por execução. [Coleção Sentinel-2 C1](https://sentinels.copernicus.eu/sentinel-data-access/sentinel-products/sentinel-2-data-products/collection-1-level-2a), [inventário Earth Search](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md).

O lote inicial usa quatro trabalhadores e começa pelos cinco grupos adicionais da coorte 10. Os recibos ficam em `data/aquaclima-2/runs/annual-10-AAAA.json`. Os lotes mensais e o ledger de cada grupo são gravados durante a aquisição. A série de 2025 segue a estratégia que produziu os recortes do Ciclo 02.

```powershell
$py = '.\.venv\Scripts\python.exe'
foreach ($year in 2022,2023,2024) {
    & $py scripts/run_aquaclima2_groups.py --size 10 --mode annual --year $year --workers 4
    if ($LASTEXITCODE) { break }
}
```

Após a coorte 10, o mesmo comando com `--size 20` retoma as raízes já completas e acrescenta os grupos da etapa seguinte. O protocolo de 2025 usa `--year 2025`. Seu recibo continua com o nome usado nos ciclos anteriores.

Em 2022, os cinco grupos da expansão 10 concluíram os 60 lotes, com 9 pares pivô–cena aceitos distribuídos em 8 posições mensais. A consulta ao Planetary Computer no grupo 02 em janeiro de 2022 retornou 12 produtos, dos quais dez tinham baseline 03.00 e dois 04.00. A auditoria radiométrica reutilizada aprova apenas 05.10. Nenhum produto desse teste foi aprovado para preencher a lacuna. Os grupos da etapa 20 ampliaram 2022 depois da primeira rodada, enquanto o último grupo de 2023 usava outra raiz. [Acesso a dados Planetary Computer](https://planetarycomputer.microsoft.com/docs/concepts/sas/).

O comando `python -m aquaclima.reporting.history_cohort --size 30` reúne os dados por ano, mês, pivô e célula CHIRPS. Ele registra até 1.440 posições potenciais e mantém vazios os índices de lotes pendentes. Os arquivos saem em `data/aquaclima-2/consolidated/history-30/`. As coortes de 10 e 20 usam o mesmo contrato e diretórios próprios.

## Checkpoint da coorte de 10

As 480 posições da coorte de 10 foram processadas em 2022–2025. Em 2022, os cinco pivôs homologados respondem por 35 das 43 posições observadas. A série de 2025 reutiliza a aquisição do Ciclo 02. O piloto reprocessado de ANA 12910 permanece fora destas contagens.

| Ano | Observadas | Processadas | Pares pivô–cena | Cenas distintas |
|---|---:|---:|---:|---:|
| 2022 | 43 | 120 | 67 | 16 |
| 2023 | 116 | 120 | 222 | 50 |
| 2024 | 105 | 120 | 188 | 51 |
| 2025 | 119 | 120 | 228 | 61 |

O manifesto público foi consultado novamente por HTTPS. O site devolveu HTTP 200, 5.836 bytes e o mesmo SHA-256 do arquivo congelado. A raiz `data/aquaclima-2/pc-2022-probe/ana-12910` guarda o teste radiométrico de 2022, incluindo o recorte de julho com 100% de pixels válidos. A comparação de março confere o mesmo SAFE PB05.10 e as mesmas grades em quatro bandas. Dois catálogos e os XMLs já verificados foram reaproveitados. A reprodução local consumiu zero requisições. [Manifesto público](https://altaeir-13.github.io/FTL-Final-Project/data/manifest.json).

## Diagnóstico climático e assimetria da cobertura

A análise do Ciclo 02 confronta 150 posições comuns por índice em 2025. O MAE subiu de 0,25324 para 0,28305 em NDVI e de 0,22582 para 0,24511 em NDMI com a inclusão de chuva. Os 26 pares célula-mês de treinamento pertencem a uma única célula CHIRPS, enquanto a avaliação alcança 15 células. O VIF chegou a 16,09 no acumulado de M−2 a M−4. A correlação desse acumulado com o primeiro termo seno foi 0,943. Computamos a sensibilidade a quatro penalidades e a três defasagens no desenvolvimento de 2022–2024. Os resultados de 2025 são uma revisão pós-hoc do contraste congelado.

Na sensibilidade de desenvolvimento, o acréscimo de chuva alterou o MAE médio por pivô de −0,01046 a +0,01693 para NDVI e de −0,00111 a +0,03576 para NDMI. Os extremos aparecem entre as combinações de defasagem e penalidade registradas. A amplitude mostra que a conclusão é sensível à configuração e à amostra de desenvolvimento. Nenhuma combinação foi escolhida a partir dos erros de 2025. [Combinações e métricas](evidencias/aquaclima-2/ciclo03/sensibilidade-chuva.csv).

O pacote climático mensal já contém os doze meses CHIRPS Final de 2025 nas três coortes. O CHIRPS v3 trabalha fundamentalmente em pentadas e meses, à resolução de 0,05°. A versão diária reparte o total de uma pentada com ERA5 no produto `rnl` ou IMERG Late no `sat`. O dia representa um rótulo consistente da desagregação. O Final costuma sair na terceira semana do mês seguinte e o preliminar tem outra cadência. Uma janela diária prospectiva precisa da data registrada de disponibilidade, da versão do produto e de uma regra de corte por observação. Este ciclo mantém o CHIRPS Final mensal como insumo de modelagem. Atribuição ao Climate Hazards Center, UCSB, CC BY 4.0. [CHIRPS v3, distribuição e atribuição](https://www.chc.ucsb.edu/data/chirps3).

O NASA POWER oferece temperatura regional de 2 m em cinco células MERRA-2, cada uma com resolução nativa de 0,5° × 0,625°. O acervo novo reúne 240 células-mês de 2022 a 2025 com `T2M`, `T2M_MIN`, `T2M_MAX` e a amplitude derivada `T2M_MAX − T2M_MIN`. As unidades são graus Celsius e o padrão temporal é hora solar local. A reexecução offline validou as cinco respostas em cache. A defasagem de seis meses na ablação com temperatura se refere ao calendário nominal. A ablação usa `T2M` já congelado. A disponibilidade original mês a mês permanece por verificar para qualquer alegação operacional. [Documentação NASA POWER](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/) · [Agregações temporais](https://power.larc.nasa.gov/docs/methodology/data/processing/).

## Desenvolvimento de modelos e resíduos

O protocolo `sao-marcos-development-lab-v1` foi registrado em `736946b` antes da execução. A classificação é desenvolvimento retrospectivo de 2022–2024, com todas as observações de 2025 e 2026 fora do ajuste e da avaliação nova. Para generalização temporal, os pivôs são conhecidos e o ano separado é 2024. Os dois recortes espaciais reservam um pivô ou uma célula por vez. O recorte combinado reserva uma célula e 2024 simultaneamente. Exclusões espaciais usam as células CHIRPS. Células POWER maiores podem continuar compartilhadas. Normalização, pesos e ajuste usam somente as linhas elegíveis do treinamento. As ablações comparam o mesmo suporte e exibem médias por observação, pivô e célula. Intervalos pareados por blocos são exploratórios e exigem ao menos oito células e oito trimestres.

A coorte 20 concluiu as 960 posições de 2022–2025. O desenvolvimento usa 500 posições observadas entre 720 potenciais, com 16 células CHIRPS elegíveis. Foram produzidos 54 contrastes agregados. A tabela mostra MAE por observação na ablação exclusiva de chuva. No recorte espaço-temporal, a célula CHIRPS e o ano de avaliação ficam fora do treinamento.

| Contraste | Posições por índice | NDVI harmônica | NDVI com chuva | NDMI harmônica | NDMI com chuva |
|---|---:|---:|---:|---:|---:|
| A · 2024, pivôs conhecidos | 212 | 0,17970 | 0,18788 | 0,18654 | 0,19970 |
| B · pivô inédito, 2022–2024 | 478 | 0,19523 | 0,19490 | 0,19092 | 0,19126 |
| C · célula CHIRPS inédita, 2022–2024 | 478 | 0,19631 | 0,19614 | 0,19218 | 0,19288 |
| D · célula e 2024 inéditos | 212 | 0,18128 | 0,18980 | 0,18853 | 0,20104 |
| Reavaliação de 2025 | 237 | 0,20190 | 0,20997 | 0,19194 | 0,19704 |

As partições estritamente temporais tiveram zero cenas repetidas entre treino e avaliação. Nas partições espaciais, a maior interseção de cenas foi de 52 por pivô reservado e 47 por célula reservada. Assim, esses dois esquemas medem transferência espacial dentro do mesmo intervalo histórico. O bootstrap pareado reamostra células e trimestres, com referência harmônica. Os contrastes restritos a um ano se abstêm do intervalo por conter apenas quatro trimestres. A tabela [por protocolo](evidencias/aquaclima-2/ciclo03/modelos.json) registra os suportes e métricas.

A reavaliação `sao-marcos-temporal-replay-2025-v1` foi congelada em `5922ba1` antes desta execução. Treinou em 2022–2024 e marcou 2025 como previamente explorado. O piloto de cinco pivôs examinou junho, julho e agosto. O Ciclo 02 analisou o calendário de 2025 na coorte 20 e cenas comuns de julho e novembro. Nenhuma nova escolha de modelo, penalidade ou limiar decorreu dos erros de 2025. Na ablação combinada, a Ridge com temperatura teve MAE 0,20122 no NDVI e 0,19147 no NDMI, frente a 0,20197 e 0,19211 da harmônica sobre as mesmas posições. A amplitude das diferenças, o suporte temporal e a ausência de ensaio independente exigem prudência na interpretação. [Métricas da reavaliação](evidencias/aquaclima-2/ciclo03/reavaliacao-2025.json).

Os seis cenários de sensibilidade de 2025 usam resíduos de calibração de 2024 fora do ajuste. O modelo climático produziu 19, 17 e 15 marcações nos três pares de multiplicador MAD e piso de magnitude do resíduo centrado. Cada cenário teve 24 abstenções por calibração e quatro revisões por qualidade. Os 15 registros congelados apareceram nos três cenários climáticos. A Ridge harmônica individual do Ciclo 02 deixou 72 registros sem estimativa nos cenários. Com isso, a contagem de desvios descreve a sensibilidade de cada cenário no suporte que obteve. A prioridade discreta soma persistência no mês anterior com mesmo sinal, concordância contemporânea entre índices e |z robusto| de pelo menos o multiplicador acrescido de um.

## Evidências espaciais e reprodução

Os pares ANA 8087 (02/07 e 22/07 de 2025) e ANA 17373 (04/03 e 03/04 de 2025) têm, respectivamente, 1.327 e 697 pixels válidos nas duas cenas. Em ANA 8087, 87,57% da área comparável diminuiu em pelo menos 0,15 de NDVI. Em ANA 17373, 99,28% aumentou em pelo menos 0,15 no mesmo índice. Os níveis de mudança são descritivos. O cálculo preserva a grade comum de 20 m, os pixels válidos, as escalas de exibição e os metadados radiométricos. Os quatro recortes RGB usam as bandas B04, B03 e B02 das datas indicadas.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py scripts/audit_aquaclima3_pc.py --offline
& $py scripts/acquire_power_temperature.py --extremes --offline
& $py -m aquaclima.reporting.orbital_details --offline
& $py -m aquaclima.modeling.climate_diagnostics
& $py -m aquaclima.modeling.residual_sensitivity
foreach ($size in 10,20,30) { & $py -m aquaclima.reporting.history_cohort --size $size }
& $py -m aquaclima.modeling.development_lab --size 20
& $py -m aquaclima.modeling.development_lab --size 20 --replay-2025
& $py scripts/export_aquaclima3_lab.py --model-size 20
& $py scripts/prepare_aquaclima2_figures.py --cycle-03
& $py scripts/record_aquaclima3_evidence.py --model-size 20
npm.cmd --prefix web run build
npm.cmd --prefix web run verify:dist
```

Os [recibos](evidencias/aquaclima-2/ciclo03/manifest.json) reúnem hashes, auditorias e recortes de métricas. O [adendo](aquaclima-2-adendo-ciclo-03.md) e o [roteiro de demonstração](aquaclima-2-ciclo-03-demo.md) registram os resultados a apresentar.

## Catálogo experimental de 2026

A consulta de 2026 examinou 381 produtos de janeiro a 26 de novembro. Todos os 30 pivôs intersectam ao menos um footprint candidato em cada mês consultado. Novembro tem corte parcial. Em etapa separada, julho e outubro foram processados com 30 observações mensais e 60 pares pivô–cena em cada mês. São 50 posições e 100 pares novos nos 25 pivôs da expansão. Os cinco pivôs do Ciclo 02 fornecem os demais registros. Os XMLs SAFE e a máscara de saturação definida pelo produto sustentam o recorte experimental de PB 05.13. Ele foi reproduzido em cache com zero HTTP. O recorte é retrospectivo, usa os produtos orbitais disponibilizados e preserva a edição CHIRPS de 2026 do Ciclo 02. [Catálogo de 2026](evidencias/aquaclima-2/ciclo03/disponibilidade-2026.json) · [Recortes efetivamente processados](evidencias/aquaclima-2/ciclo03/recortes-processados-2026.json).

O protocolo `65e3293` reservou dezembro de 2026. A referência foi emitida às 23h38 de 27/11 em São Paulo, antes do mês-alvo. São 60 estimativas de NDVI e NDMI. O modelo harmônico compartilhado gera o mesmo valor por índice para todos os pivôs no mesmo mês. Usa apenas treino de 2022–2024 e não depende da data de publicação de informações meteorológicas. A avaliação aguarda observações elegíveis após o fechamento de dezembro. Nenhuma meta de erro operacional foi validada. [Registro de emissão](evidencias/aquaclima-2/ciclo03/referencia-prospectiva-2026-12.json) · [Estimativas emitidas](evidencias/aquaclima-2/ciclo03/estimativas-prospectivas-2026-12.csv).

```powershell
& $py -m aquaclima.expansion --cohort sao-marcos-ciclo03-2026-catalogo --pivots docs/evidencias/aquaclima-2/territorio/sao-marcos-v1/cohort-30.geojson --through 2026-11-26 --catalog-only --no-reuse
& $py scripts/run_aquaclima2_groups.py --size 30 --mode annual --year 2026 --through 2026-11-26 --month 2026-07 --month 2026-10 --offline
& $py scripts/issue_aquaclima3_prospective.py
```

## Consolidação das três coortes

Na retomada, encontrei `5922ba1` na branch de desenvolvimento, dez arquivos rastreados com alterações e os materiais novos ainda fora do Git. Os recibos confirmaram o fim dos lotes adicionais de 2023, 2024 e 2025. O consolidado de 30 ainda refletia um checkpoint de 1.136 posições processadas. Reuni os caches, conferi as tabelas e reproduzi offline os dez grupos adicionais de cada ano. Não havia transferências parciais. [Inventário dos lotes](evidencias/aquaclima-2/ciclo03/aquisicao.json).

| Coorte | 2022 | 2023 | 2024 | 2025 | Observadas no total | Pares pivô–cena |
|---|---:|---:|---:|---:|---:|---:|
| 10 | 43/120 | 116/120 | 105/120 | 119/120 | 383/480 | 705 |
| 20 | 57/240 | 231/240 | 212/240 | 237/240 | 737/960 | 1.359 |
| 30 | 71/360 | 346/360 | 321/360 | 352/360 | 1.090/1.440 | 2.011 |

Cada denominador da tabela foi processado. A coorte 30 tem 350 lacunas. Em 2022, das 289 lacunas, 250 vieram de consultas Earth Search C1 sem candidatos, 14 ficaram sem cena elegível após a triagem local e 25 pertencem ao acervo congelado. O catálogo do Planetary Computer encontrou cobertura potencial em 155 lacunas da expansão com PB 05.10. Cobertura por footprint e versão de processamento são critérios de triagem. A prova de igualdade de DN permanece restrita ao produto coincidente e ao recorte ANA 12910. O catálogo mais amplo foi reproduzido com zero HTTP e segue separado da série consolidada. [Diagnóstico das lacunas de 2022](evidencias/aquaclima-2/ciclo03/lacunas-2022.json).

## Suporte meteorológico e regularização

Na coorte de 20, 473 posições observadas em 2022–2024 continham todas as covariáveis meteorológicas da ablação. Elas representam 373 combinações das células meteorológicas e do mês. A precipitação acumulada de M−2 a M−4 tem mediana 290,71 mm no desenvolvimento e 223,02 mm nas 189 combinações de 2025. A mediana da temperatura T2M defasada variou de 23,80 °C a 24,21 °C em cinco células POWER. O VIF da precipitação acumulada permaneceu alto nos dois intervalos, 16,36 e 66,57. São diagnósticos descritivos sujeitos à sazonalidade, à distribuição de lacunas e à dependência entre células e meses. [Suporte climático de 20](evidencias/aquaclima-2/ciclo03/suporte-climatico-20.json) · [Suporte de 30](evidencias/aquaclima-2/ciclo03/suporte-climatico-30.json).

O contraste de Elastic Net congelou as penalidades L1 de 0,25 e L2 de 0,75 em `47eaaf8`, com intercepto livre. Na avaliação temporal de 2024 da coorte 20, seu MAE foi 0,18421 para NDVI e 0,19445 para NDMI. Nas 212 posições pareadas, a Ridge agroclimática obteve 0,19184 e 0,20418, e a Ridge harmônica 0,17947 e 0,18650. Na coorte de 30, a diferença de MAE entre Elastic Net e harmônica temporal foi −0,00027 no NDVI e +0,00543 no NDMI. A comparação de 2025 da coorte 30 preserva 352 posições comuns por índice. A chuva elevou o MAE de 0,18906 a 0,19835 no NDVI e de 0,18128 a 0,18620 no NDMI. Essas observações foram usadas apenas no replay retrospectivo. [Elastic Net de 20](evidencias/aquaclima-2/ciclo03/elastic-net-20.json) · [Elastic Net de 30](evidencias/aquaclima-2/ciclo03/elastic-net-30.json) · [Reavaliação de 30](evidencias/aquaclima-2/ciclo03/reavaliacao-2025-30.json).

## Resíduos da expansão e terceiro caso orbital

A política `75b9a6e` requer ao menos oito resíduos elegíveis de 2024 por pivô e índice e mede estabilidade ao remover um mês. O limiar usa três vezes o MAD escalado e piso de 0,15 do resíduo centrado. Posições abaixo de 80% de qualidade entram em revisão. Na coorte 30, houve 678 posições-índice elegíveis nos dois modelos. A harmônica marcou seis desvios e a Ridge com chuva, sete. Três posições-índice foram comuns. Na harmônica houve 12 abstenções por calibração. Cada modelo teve 16 posições-índice sem observação e 14 em revisão por qualidade. Os dois esquemas atuais mantêm os 15 registros históricos no acervo de origem. [Resíduos de 30](evidencias/aquaclima-2/ciclo03/residuos-30.json) · [Limiares](evidencias/aquaclima-2/ciclo03/thresholds-30.json).

O terceiro caso usa ANA 12910 em 28/02 e 19/03 de 2024, duas datas em meses sucessivos e no mesmo tile T23KKA. A seleção priorizou pelo menos 90% de pixels válidos e distância temporal de 20 a 50 dias. Foram efetivamente comparados 1.902 pixels, com 76,08 ha. Mapas de NDVI, NDMI e falsa cor usam a mesma grade de 20 m. Os mapas de diferença conservam apenas pixels válidos nas duas cenas. Os três casos e as 14 imagens reproduziram o mesmo inventário sem rede. [Recortes orbitais](evidencias/aquaclima-2/ciclo03/orbital.json).

## Estado das frentes no checkpoint de consolidação

| Frente | Estado | Evidência |
|---|---|---|
| P0 · histórico de 10 | Concluído | 480 posições processadas, incluindo as 120 de 2025 do Ciclo 02. |
| P0 · histórico de 20 | Concluído | 960 posições processadas, 737 observadas e 1.359 pares pivô–cena aceitos. Reprodução histórica em cache conferida. |
| P1 · histórico de 30 | Concluído | 1.440 posições processadas, reproduzidas a partir dos caches. |
| P2 · modelos e clima | Implementado | Quatro esquemas, suporte climático, Elastic Net e replay retrospectivo, com configuração independente de 2025. |
| P3 · resíduos | Implementado | Diagnóstico recalibrado nos 20 e 30 pivôs e as 15 sinalizações do Ciclo 02 verificadas. |
| P4 · imagens | Implementado para três pivôs | Recortes RGB, estatísticas de pixels comuns, falsa cor e diferenças em ANA 12910. |
| P5 · interfaces | Implementado | Mapa temporal, comparação com slider, laboratório WebGIS e Streamlit, CSV, GeoJSON e ficha orbital imprimível. |
| P6 · 2026 | Concluído para julho e outubro | 60 posições observadas em 30 pivôs. Outros meses têm inventário ou pertencem ao conjunto original de cinco pivôs. Dezembro está reservado. |
| P7 · materiais | Concluído | Adendo, seis slides editáveis, PDF, roteiro e pacote offline com inventário SHA-256. |

Foram verificados 266 testes Python, 65 JavaScript e 32 cenários Edge. A revisão incluiu viewport emulada de 390 px, navegação por teclado, contraste, movimento reduzido, slider, CSV de resíduos, GeoJSON e ficha HTML com imagens incorporadas. O Streamlit leu as 48 posições de ANA 12910, os resíduos selecionados e as métricas do mesmo pacote.

A recomputação em uma raiz nova produziu 30 arquivos byte a byte idênticos entre os experimentos de desenvolvimento, reavaliação, Elastic Net e resíduos das duas coortes. O ZIP de contingência tem 151 entradas cobertas por SHA-256 e o manifesto do inventário. Sua aplicação extraída carregou o mapa de 30 pivôs, o par orbital e a ficha sem acesso a origens externas.

## Recursos, checkpoints e próximos testes

Os recibos de 2022–2024 registram 53.334 requisições e 5.741.480.264 bytes de payload nos grupos ampliados. Os dez grupos que completaram 2025 registram 10.148 requisições e 1.122.306.523 bytes nas execuções anuais. A ampliação espectral de 2026 consumiu 4.608 requisições e 507.220.878 bytes nos 25 pivôs adicionais. O inventário de catálogo de 2026 usou 22 requisições e 8.642.978 bytes. Os três casos orbitais somaram 154 requisições e 18.612.224 bytes entre aquisições. O inventário ampliado do Planetary Computer usou doze consultas e 5.981.587 bytes. Os arquivos na raiz Sentinel-2, incluindo acervos anteriores e cópias de reprodução, totalizaram 1.774.872.547 bytes. A reprodução em cache dispensou transferências. As contagens de payload excluem cabeçalhos HTTP e TLS.

Uma execução paralela de 2026 emitiu `NotGeoreferencedWarning` ao rasterizar. A revisão usou as georreferências associadas ao recorte e a recomputação serial em cache reproduziu os hashes. A reedição da apresentação precisou de uma raiz de geração nova porque o verificador preserva o arquivo final e o recibo existentes. A auditoria do CSV, a verificação SHA-256 e a inspeção do PDF fazem parte do checkpoint.

Os próximos testes científicos são auditar a compatibilidade de outros produtos Planetary Computer nas lacunas de 2022 e avaliar dezembro com o protocolo emitido e o conjunto reservado. Random Forest e Histogram Gradient Boosting continuam pendentes. O suporte atual envolve 26 células CHIRPS, cinco células POWER e três anos de desenvolvimento. A comparação entre regiões continua dependente de uma série equivalente para Guadalupe. O calendário de 2026 além dos dois recortes ainda não sustenta uma avaliação ampliada.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py scripts/audit_aquaclima3_coverage_2022.py --offline
$groups = 17..26 | ForEach-Object { '--group'; 'sao-marcos-grupo-{0:D2}' -f $_ }
foreach ($year in 2023,2024,2025) {
    & $py scripts/run_aquaclima2_groups.py --size 30 --mode annual --year $year --offline @groups
    if ($LASTEXITCODE) { break }
}
foreach ($size in 20,30) {
    & $py -m aquaclima.modeling.development_lab --size $size
    & $py -m aquaclima.modeling.development_lab --size $size --replay-2025
    & $py -m aquaclima.modeling.development_lab --size $size --elastic-net
    & $py -m aquaclima.modeling.expanded_residuals --size $size
    & $py scripts/audit_aquaclima3_climate_support.py --size $size
    if ($LASTEXITCODE) { break }
}
```

Os commits de aquisição e modelagem incluem `6ea2ffa`, `736946b`, `4573b68`, `5922ba1`, `75b9a6e`, `47eaaf8` e `65e3293`. O mapa e a investigação local foram encadeados em `33e5431`, `fc9aaef`, `7baf283` e `d4fcddf`. O fechamento está no histórico da branch `codex/aquaclima-2.0`.

A verificação final conferiu os SHA-256 dos arquivos dos dois ZIPs anteriores, o conteúdo congelado no Git e a resposta HTTP do manifesto da versão pública 1.1.0. A `main` remota continuava em `ad107d0c29c63ad9eb9f91a5970d96906676e3df`. [Manifesto científico publicado](https://altaeir-13.github.io/FTL-Final-Project/data/manifest.json).

## Edição offline e reprodução dos materiais

Use o runtime de documentos e apresentações indicado no [procedimento FTL](apresentacao/README.md). Prepare a apresentação e seus recibos em uma pasta nova a cada geração. O empacotador verifica os arquivos antes de substituir o ZIP do ciclo.

```powershell
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_final_report.py --research-2 --research-scope 'São Marcos | Desenvolvimento 2022–2024' --relative-link-prefix docs/ --source docs/aquaclima-2-adendo-ciclo-03.md --output entrega/aquaclima-2-ciclo03/adendo-ciclo-03.pdf --build-dir build/aquaclima-2/ciclo03-relatorio
$stamp = [guid]::NewGuid().ToString('N')
$env:AQUACLIMA2_DECK_BUILD = "build/aquaclima-2/ciclo03-slides-$stamp"
$env:AQUACLIMA2_DECK_OUTPUT = "$env:AQUACLIMA2_DECK_BUILD/verified"
node scripts/generate_aquaclima2_decks.mjs --cycle-03
Copy-Item -LiteralPath "$env:AQUACLIMA2_DECK_OUTPUT/aquaclima-ciclo-03.pptx" -Destination 'entrega/aquaclima-2-ciclo03/aquaclima-ciclo-03.pptx' -Force
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_ftl_pdf.py --renders "$env:AQUACLIMA2_DECK_BUILD/aquaclima-ciclo-03" --pages 6 --output entrega/aquaclima-2-ciclo03/aquaclima-ciclo-03.pdf
& $py scripts/prepare_aquaclima2_delivery.py --cycle 3
```

O teste de contingência extraiu o ZIP, conferiu seus hashes, abriu o laboratório no Edge e carregou o mapa histórico e as imagens RGB com todas as origens externas bloqueadas. O verificador da apresentação exige seis slides e tabelas nativas nos slides 2 e 3. O PDF da apresentação é a cópia visual de contingência.
