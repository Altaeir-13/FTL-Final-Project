---
title: AquaClima 2.0
subtitle: Observação da vegetação irrigada em São Marcos e Guadalupe
author: Randerson Sousa de Sá Nunes
date: Novembro de 2026
lang: pt-BR
---

**Relatório científico final | Future Tech Leaders Brasil**

## Resumo

O AquaClima investiga mudanças espectrais em áreas irrigadas com dados Sentinel-2 L2A, geometrias da Agência Nacional de Águas e Saneamento Básico (ANA), precipitação CHIRPS e temperatura NASA POWER. O estudo principal compreende 30 pivôs em São Marcos, com 1.245 de 1.440 posições pivô–mês observadas entre 2022 e 2025. O observatório experimental registrou 316 de 330 posições observadas em 2026 até o corte de 26 de novembro. A transferência exploratória para Guadalupe cobre 111 de 120 posições em dez pivôs em 2025. Em suporte comum de 2024, Histogram Gradient Boosting teve o menor MAE de NDVI e Random Forest o menor MAE de NDMI entre sete modelos. Ridge com temperatura teve o menor erro nos dois índices no replay de 2025, feito após exposição a resultados daquele ano. A contribuição da chuva mudou entre territórios. A plataforma organiza a qualidade, os resíduos, os dados de radar e as evidências orbitais para revisão. A confirmação de eventos agronômicos requer acompanhamento independente.

**Palavras-chave** · sensoriamento remoto, pivôs centrais, NDVI, NDMI, validação espacial, agricultura irrigada.

## Introdução

A observação orbital oferece séries repetidas para acompanhar a resposta espectral da vegetação. A disponibilidade desigual de cenas e a persistência da sazonalidade complicam a interpretação das mudanças. Uma série irregular também dificulta a comparação entre modelos, pois o conjunto avaliado pode variar com a disponibilidade de referência ou covariáveis.

A pesquisa começou pelo estudo publicado de cinco pivôs em Paracatu e por um piloto independente de Guadalupe. A expansão reuniu coortes de 10, 20 e 30 pivôs em São Marcos, testou protocolos espaciais e climáticos e recuperou 155 posições de 2022. O Ciclo 05 integra os mesmos resultados em um fluxo de investigação com edição verificável. As evidências têm a edição científica consolidada no Ciclo 04 como referência.

## Problema de pesquisa

É possível distinguir lacunas, mudanças espectrais observadas e desvios da referência em áreas irrigadas usando dados orbitais abertos? Que efeito têm sazonalidade, covariáveis meteorológicas e distância entre territórios no erro de reconstrução dos índices?

As hipóteses são que a recuperação radiometricamente verificável aumenta o suporte histórico e que covariáveis climáticas ou modelos não lineares podem reduzir o erro fora do ajuste. A comparação mede se essa contribuição persiste entre índices, protocolos e territórios.

## Justificativa

Geometrias públicas e produtos orbitais repetidos permitem reunir evidências em áreas com histórico de campo incompleto. Uma análise que preserva as lacunas e identifica a origem de cada valor ajuda a selecionar alvos de revisão. O projeto avalia a capacidade de organizar evidências e estimar índices. A utilidade agronômica e operacional exige estudos com rótulos de campo e usuários técnicos.

## Objetivos

Construir séries mensais rastreáveis de NDVI e NDMI. Medir cobertura, qualidade, erro e generalização com protocolos e denominadores explícitos. Investigar posições sinalizadas por resíduos e a heterogeneidade dentro dos pivôs. Avaliar a transferência exploratória para Guadalupe e a complementaridade descritiva de radar e óptico. Disponibilizar as investigações em WebGIS, Streamlit e fichas portáteis.

## Fundamentação teórica

O NDVI usa a razão normalizada entre infravermelho próximo e vermelho. A estrutura e o vigor da vegetação influenciam a resposta [1]. O NDMI usa infravermelho próximo e infravermelho de ondas curtas e responde à estrutura e ao conteúdo de água da vegetação [2]. Os dois índices são adimensionais. Suas diferenças entre épocas podem refletir fenologia, manejo, colheita, solo exposto, atmosfera ou condições de umidade.

O retroespalhamento em micro-ondas responde à estrutura dos alvos, à geometria de aquisição e às propriedades dielétricas. A correção radiométrica de terreno do produto RTC facilita o cotejo das estatísticas. A comparação do piloto usa estatísticas por polígono e proximidade temporal, com incidência local indisponível [3].

## Área de estudo

Os 30 pivôs de São Marcos abrangem o estudo original em Paracatu e a expansão da bacia. Os dez pivôs de Guadalupe, no Piauí, constituem a coorte de transferência de 2025. Caxias, no Maranhão, contextualiza a motivação territorial do pesquisador. As áreas são identificadas por polígonos públicos ANA de 2022 e o universo de inferência se restringe às coortes processadas.

![Localização das duas coortes. Pontos representam os centros dos polígonos ANA 2022 em WGS84. Escalas aproximadas no paralelo central.](figuras/territorios.png){width=90%}

## Fontes de dados

| Recurso | Escala e unidade | Uso no experimento |
|---|---|---|
| ANA 2022 [4] | Polígonos em WGS84 e área em ha | Delimitação das coortes |
| Sentinel-2 MSI L2A [5] | Reflectância BOA, bandas de 10 e 20 m e SCL a 20 m | Séries espectrais e comparação intrapivô em grade de 20 m |
| CHIRPS v3 Final [6] | Células de 0,05°, acumulado mensal em mm | 26 células em São Marcos e cinco em Guadalupe |
| NASA POWER MERRA-2 [7] | Células de 0,5° × 0,625°, T2M em °C | Cinco células associadas aos pivôs de São Marcos |
| Sentinel-1C RTC [3] | Gamma zero em dB, espaçamento de 10 m | Estatísticas de VV, VH e VH/VV no piloto |

Pivôs da mesma célula compartilham os valores meteorológicos correspondentes. A quantidade de células decorre da grade de cada fonte. O produto mensal pode incorporar dias posteriores à aquisição óptica. As defasagens M−2, M−2 a M−4 e M−6 descrevem a especificação dos experimentos. A avaliação de latência operacional ficou fora do desenho.

## Engenharia geoespacial

A aquisição usa catálogos STAC e janelas locais. O pipeline registra o identificador de cada produto, baseline, metadados SAFE, bandas, máscara e hashes dos artefatos. A triagem verifica escala, offset, saturação e identidade radiométrica. O processamento preserva a geometria e alinha as bandas na grade de análise de 20 m. Os comparadores ampliam os pixels existentes somente para visualização.

A recuperação de 2022 usou produtos PB 05.10 e o tile 23KKA. A comparação de um mesmo SAFE em duas geometrias reproduziu 56.082 DN. Outro teste, com edições diferentes da mesma passagem de 15/12/2023, encontrou 15.868 DN distintos. Em ANA 7036, a calibração individual deixou diferenças de medianas de −0,000434 em NDVI e −0,000320 em NDMI em 1.307 pixels comuns. A equivalência se restringe ao produto e recorte comparados.

## Metodologia científica

A classificação SCL aceita as classes 4 e 5 na área do pivô. Cada cena aceita exige pelo menos 70% de pixels conjuntamente válidos. A seleção padrão usa até duas datas distintas por mês. A mediana mensal agrega medianas espaciais de cenas aceitas com pesos iguais. O painel conserva a menor fração de pixels válidos para revisar a qualidade da posição. A política de resíduos usa 80% como corte de qualidade local. Lacunas permanecem explícitas, sem imputação.

Uma posição pivô–mês representa um pivô em um mês. Um par pivô–cena representa um produto aceito sobre uma geometria. A mesma cena pode contar em mais de um par. O suporte dos resíduos conta posições-índice e tem critérios adicionais. A presença no calendário e a conclusão do lote são registradas mesmo quando nenhuma observação é aceita.

## Protocolos de Machine Learning

As referências incluem Ridge harmônica, variantes com chuva, temperatura ou ambas, Elastic Net, Random Forest e Histogram Gradient Boosting. Mediana sazonal e persistência anual são referências adicionais e exigem suporte próprio. Os modelos usam quatro termos harmônicos quando aplicável. Padronização, ajuste, recorte temporal e ponderação por célula CHIRPS e mês são tratados dentro do treino. Chaves de aquisição Sentinel-2 em comum com a avaliação são expurgadas do treino por dia UTC e plataforma.

| Protocolo | O que fica retido | Leitura |
|---|---|---|
| A, temporal | 2024, com pivôs conhecidos | Ajuste de desenvolvimento em 2022–2023 |
| B, espacial | Pivô | Pode compartilhar meses com outros pivôs, com expurgo de aquisição |
| C, multicélula | Célula CHIRPS | Dependência POWER pode persistir em razão da grade mais grosseira |
| D, espaço-temporal | Célula CHIRPS e 2024 | Teste simultâneo de território retido e ano posterior |
| Replay 2025 | 2025, treino em 2022–2024 | Retrospectivo e pós-exposição aos resultados dos ciclos anteriores |
| E, transferência | Guadalupe 2025 | Ajuste em São Marcos, avaliação regional sem recalibração local |

MAE mede erro absoluto médio. RMSE dá mais peso a erros grandes. O viés adotado é observado menos estimado. A plataforma conserva métricas agregadas, por pivô e por célula, quantis de resíduo e suporte comum. O bootstrap por célula e trimestre tem caráter exploratório e exige pelo menos oito agrupamentos de cada tipo. A comparação entre variantes deve ficar dentro da interseção do contraste e do protocolo.

## Resultados de cobertura e modelagem

| Recorte | Posições observadas | Pares pivô–cena aceitos |
|---|---:|---:|
| São Marcos 2022 | 226/360 | 385 |
| São Marcos 2023 | 346/360 | 665 |
| São Marcos 2024 | 321/360 | 574 |
| São Marcos 2025 | 352/360 | 673 |
| São Marcos 2022–2025 | 1.245/1.440 | 2.297 |
| São Marcos 2026 até 26/11 | 316/330 | 610 |
| Guadalupe 2025 | 111/120 | 198 |

![Observação por ano no histórico de São Marcos. As barras usam o calendário fixo de 360 posições anuais. A recuperação de 2022 melhorou o suporte, com 134 lacunas remanescentes. Fonte: inventário científico do Ciclo 04.](figuras/cobertura.png){width=90%}

Em 2024, Histogram Gradient Boosting teve MAE NDVI 0,1885 e Random Forest teve MAE NDMI 0,1761, os menores entre os sete sob protocolo A em 321 posições comuns por índice. Ridge harmônica teve 0,1912 e 0,1907, respectivamente. A comparação adicional de referências sazonais em 219 posições comuns é um contraste próprio.

Em 2025, Ridge com temperatura teve MAE 0,1879 em NDVI e 0,1810 em NDMI, os menores no conjunto de sete em 352 posições comuns por índice. A análise usou treino de 2022–2024 e repetiu um ano de resultados já explorados. A ausência de suporte temporal para intervalo por blocos limita conclusões sobre os ganhos pequenos. Cada um dos protocolos B e C reúne 748 posições comuns por índice ao longo de 2022–2024. A e D avaliam 321 posições por índice em 2024. Comparações de médias entre esses protocolos exigem atenção aos diferentes suportes.

## Anomalias e concordância

Os resíduos de 2024 fora do treino calibram cada combinação de pivô, índice e modelo. Os limites usam desvio absoluto mediano (MAD) e estabilidade à omissão de um mês. A avaliação pode se abster por suporte ou estabilidade insuficientes, observação ausente ou qualidade abaixo do corte. A prioridade combina magnitude, persistência e concordância.

O Ciclo 03 avaliou 704 de 720 posições-índice e obteve 678 comparáveis no motor de resíduos. Quatorze exigiram revisão de qualidade e doze tiveram abstenção harmônica. Entre as comparáveis, seis sinalizaram pela harmônica, sete com chuva e três concordaram. No Ciclo 04, 690 posições-índice são comparáveis, sete sinalizaram pela harmônica, cinco com chuva e duas concordaram no mesmo sentido. Os 15 registros do Ciclo 02 mantêm a classificação experimental original. ANA 12957 em agosto de 2025 ilustra concordância em NDVI. ANA 16708 em maio de 2025 tem concordância em NDMI e sinal exclusivo da Ridge harmônica em NDVI.

Mudança espectral é diferença observada entre datas ou agregados. Anomalia estatística é desvio em relação a uma referência e a um limiar sob critérios explícitos. Evento agronômico confirmado exige dados independentes. Uma posição dentro dos limites conserva a incerteza sobre a condição agronômica.

## Inteligência intrapivô

ANA 8087 tem um par Sentinel-2 verificado entre 07/07 e 10/10/2026. Os produtos pertencem ao tile 23KKA, em EPSG:32723, com o mesmo alinhamento e pixels de 20 m. A área conjunta válida soma 53,08 ha, equivalentes a 1.327 pixels. Os valores comparáveis e os percentis foram calculados na interseção das máscaras. O delta é outubro menos julho.

Na escala fixa de −0,4 a 0,4, 1.246 pixels NDVI (93,9%) e 46 pixels NDMI (3,5%) ficam abaixo de −0,4. Nenhum excede 0,4. As faixas observadas foram [−0,5848, −0,2922] e [−0,5050, −0,2131], respectivamente. Na escala complementar de ±0,6, zero dos 1.327 pixels (0%) ficam fora da escala em cada índice. As duas visualizações usam os mesmos pixels e a mesma máscara.

![ANA 8087 nas duas datas e delta NDVI. Comparação na grade original de 20 m, norte para cima. Máscara comum de 53,08 ha. Contains modified Copernicus Sentinel data 2026.](figuras/orbital.png){width=96%}

## Transferência regional

A coorte de Guadalupe reúne 111 observações mensais em 120 posições e cinco células CHIRPS. No protocolo E, o modelo ajustado em São Marcos 2022–2024 foi aplicado diretamente a Guadalupe 2025, sem recalibração local. O piloto anterior da região inclui datas de 2023 e 2024. A validação geográfica desta etapa cobre somente um território externo.

| Região e avaliação | Índice | N comum | Harmônica | Com chuva | Δ MAE |
|---|---|---:|---:|---:|---:|
| São Marcos, replay 2025 | NDVI | 352 | 0,1912 | 0,1991 | +0,0079 |
| São Marcos, replay 2025 | NDMI | 352 | 0,1825 | 0,1880 | +0,0055 |
| Guadalupe, transferência | NDVI | 111 | 0,2404 | 0,2323 | −0,0081 |
| Guadalupe, transferência | NDMI | 111 | 0,2042 | 0,1948 | −0,0094 |

Os deltas usam os MAEs publicados arredondados na tabela. A chuva elevou o erro no replay e reduziu o erro na transferência direta. Colinearidade com sazonalidade, mudança de distribuição e manejo podem contribuir para o resultado. A ablação avalia contribuição preditiva condicional, com generalização limitada ao desenho e sem inferência causal.

## Piloto multissensor

Cinco passagens Sentinel-1C em cinco pivôs somam 25 pares VV/VH aceitos. A geometria usa órbita relativa 126 descendente, modo IW e visada à direita. O produto RTC tem espaçamento de 10 m e resolução nominal aproximada de 20 × 22 m. O pipeline calcula mediana e IQR de gamma zero em dB sobre a máscara conjunta, excluindo potências não positivas. Vinte pares têm Sentinel-2 a até quatro dias. Cinco ficaram sem par na janela, motivo indeterminado no cotejo. O acervo disponibiliza estatísticas por polígono e não inclui ângulo de incidência local.

## Observatório experimental e referência prospectiva

O corte de aquisição é 26/11/2026, com a última observação aceita em 16/11. Novembro é um mês parcial. O CHIRPS Final do acervo cobre janeiro a outubro. Os recibos registram catálogo consultado e processamento efetivo, com datas distintas da aquisição. A mediana histórica do mês é a referência descritiva do observatório.

O registro de dezembro de 2026 emitiu 60 estimativas harmônicas antes do mês-alvo, a partir do treino de 2022–2024. A emissão registrou zero observações de dezembro e permanece congelada. A validação depende da aceitação posterior de observações e de um relatório separado.

## Discussão

A recuperação aumentou a cobertura de 2022 preservando as observações já aceitas. A amostra melhorou sem resolver a disponibilidade desigual entre estações. Os vencedores em MAE mudaram por índice e recorte. O contraste territorial demonstra que a contribuição da precipitação depende das condições da avaliação. A medição de efeito agronômico requer dados adicionais sobre cultura, manejo, chuva local e equipamento.

A concordância ajuda a selecionar casos com evidência consistente sob duas especificações. O comparador de ANA 8087 mostra heterogeneidade que a mediana não descreve. Os registros de radar ampliam o contexto para os pivôs amostrados e motivam um protocolo futuro para avaliar complementaridade com observações de campo.

## Limitações

A série favorece cenas elegíveis, com lacunas, revisões de produto e assimetria sazonal. A geografia das coortes e o compartilhamento de células reduzem a independência das amostras. A transferência e o radar têm dimensão exploratória. Dezembro aguarda avaliação prospectiva. O projeto carece de identificação de cultura e de rótulos independentes sobre funcionamento do equipamento, irrigação aplicada, consumo de água e resposta agronômica. As conclusões se referem à cobertura, aos índices e aos erros observados no experimento.

## Reprodutibilidade

O pacote acompanha os manifestos das edições, os derivados cartográficos e orbitais, configurações, código e `SHA256SUMS.txt`. Os manifestos e o verificador ficam junto ao WebGIS offline. O hash do histórico científico é `b9366ac7496115467ffd59d798dfd886b12f33d4edd0520a817a01547badbb1b`. Use o recibo da candidata para confirmar build, dados e testes. A reprodução de aquisição e pré-processamento exige os caches verificados ou acesso às fontes. A navegação, as fichas e as comparações publicadas usam os recursos locais do pacote. [Código do projeto e documentação](https://github.com/Altaeir-13/FTL-Final-Project).

## Aderência aos Objetivos de Desenvolvimento Sustentável

Há aderência metodológica aos ODS 6 e 13 pelo estudo de áreas irrigadas e do contexto climático. Os ODS 2 e 9 se relacionam à pesquisa agrícola e à infraestrutura de dados reprodutível. O ciclo não estimou indicadores de impacto e a relação com os objetivos não implica endosso institucional [8].

## Conclusão

O AquaClima mostrou que é possível organizar séries espectrais e meteorológicas, medir erro em protocolos explícitos e examinar evidências por pivô com proveniência. As comparações em São Marcos e Guadalupe indicam que as escolhas de modelo dependem do índice, do recorte e do território. O WebGIS preserva esse contexto na investigação, na seleção compartilhada e na ficha imprimível.

## Trabalhos futuros

Avaliar a referência prospectiva de dezembro em relatório próprio. Repetir avaliações em outras bacias e com registros de campo. Auditar PB 04.00 e PB 03.00 antes de qualquer recuperação adicional de 2022. Estudar qualidade do cotejo óptico e radar com geometria e incidência documentadas. Medir tempo de triagem e estabilidade de decisões em tarefas reais de equipes técnicas.

## Referências

1. Tucker, C. J. (1979). Red and photographic infrared linear combinations for monitoring vegetation. *Remote Sensing of Environment*, 8(2), 127–150. DOI 10.1016/0034-4257(79)90013-0. [Versão técnica NASA NTRS](https://ntrs.nasa.gov/citations/19780024582).
2. U.S. Geological Survey. Normalized Difference Moisture Index. [Fórmula e definição do NDMI](https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index).
3. Copernicus Data Space Ecosystem. Sentinel-1, documentação de produtos. [Especificação de radar e RTC](https://documentation.v1.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel1.html). [Coleção Sentinel-1 RTC usada no projeto](https://planetarycomputer.microsoft.com/dataset/sentinel-1-rtc).
4. Agência Nacional de Águas e Saneamento Básico. Pivôs Centrais de 2022. [Catálogo do serviço geoespacial](https://portal1.snirh.gov.br/server/rest/services/SFI/PIVOS_2022_SNIRH/MapServer/0).
5. Copernicus Data Space Ecosystem. Sentinel-2 MSI Level-2A. [Especificação do produto](https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel2.html).
6. Funk, C., Peterson, P., Harrison, L. et al. (2026). The Climate Hazards Center Infrared Precipitation with Stations, Version 3. *Scientific Data*, 13, 718. DOI 10.1038/s41597-026-07096-4. [Dados e referência CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3).
7. NASA POWER. Meteorological Data Sources. [Metodologia MERRA-2](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/).
8. Organização das Nações Unidas. Objetivos de Desenvolvimento Sustentável. [Agenda 2030](https://sdgs.un.org/goals).
