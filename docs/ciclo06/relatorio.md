---
title: AquaClima 2.0
subtitle: Observação da vegetação irrigada em São Marcos e Guadalupe
author: Randerson Sousa de Sá Nunes
date: Novembro de 2026
lang: pt-BR
---

**Relatório científico final | Future Tech Leaders Brasil**

**Candidata** `2.0.0-ciclo06` · **Edição científica** `aqua4-lab-v1`\
**Commit de código e fontes** `@COMMIT_CICLO06@`

## Resumo

O AquaClima investiga mudanças espectrais em áreas irrigadas com dados Sentinel-2 L2A, geometrias da Agência Nacional de Águas e Saneamento Básico (ANA), precipitação CHIRPS e temperatura NASA POWER. O estudo principal compreende 30 pivôs em São Marcos, com 1.245 de 1.440 posições pivô–mês observadas entre 2022 e 2025. O observatório experimental registrou 316 de 330 posições observadas em 2026 até o corte de 26 de novembro. A transferência exploratória para Guadalupe cobre 111 de 120 posições em dez pivôs em 2025. Em suporte comum de 2024, Histogram Gradient Boosting teve o menor MAE de NDVI e Random Forest o menor MAE de NDMI entre sete modelos. Ridge com temperatura teve o menor erro nos dois índices no replay de 2025, feito após exposição a resultados daquele ano. A contribuição da chuva mudou entre territórios. A plataforma organiza a qualidade, os resíduos, os dados de radar e as evidências orbitais para revisão. A confirmação de eventos agronômicos requer acompanhamento independente.

**Palavras-chave** · sensoriamento remoto, pivôs centrais, NDVI, NDMI, validação espacial, agricultura irrigada.

## Introdução

A observação orbital oferece séries repetidas para acompanhar a resposta espectral da vegetação. A disponibilidade desigual de cenas e a persistência da sazonalidade complicam a interpretação das mudanças. Uma série irregular também dificulta a comparação entre modelos, pois o conjunto avaliado pode variar com a disponibilidade de referência ou covariáveis.

A pesquisa começou pelo estudo publicado de cinco pivôs em Paracatu e por um piloto independente de Guadalupe. A expansão reuniu coortes de 10, 20 e 30 pivôs em São Marcos, testou protocolos espaciais e climáticos e recuperou 155 posições de 2022. A candidata reúne esses resultados da edição científica consolidada no Ciclo 04 em um fluxo verificável de investigação.

## Problema de pesquisa

É possível distinguir lacunas, mudanças espectrais observadas e desvios da referência em áreas irrigadas usando dados orbitais abertos? Que efeito têm sazonalidade, covariáveis meteorológicas e distância entre territórios no erro de reconstrução dos índices?

As hipóteses são que a recuperação radiometricamente verificável aumenta o suporte histórico e que covariáveis climáticas ou modelos não lineares podem reduzir o erro fora do ajuste. A comparação mede se essa contribuição persiste entre índices, protocolos e territórios.

## Justificativa

Geometrias públicas e produtos orbitais repetidos permitem reunir evidências em áreas com histórico de campo incompleto. Uma análise que preserva as lacunas e identifica a origem de cada valor ajuda a selecionar alvos de revisão. O projeto avalia a capacidade de organizar evidências e estimar índices. A utilidade agronômica e operacional exige estudos com rótulos de campo e usuários técnicos.

## Objetivos

Construir séries mensais rastreáveis de NDVI e NDMI. Medir cobertura, qualidade, erro e generalização com protocolos e denominadores explícitos. Investigar posições sinalizadas por resíduos e a heterogeneidade dentro dos pivôs. Avaliar a transferência exploratória para Guadalupe e a complementaridade descritiva de radar e óptico. Disponibilizar as investigações em WebGIS, Streamlit e fichas portáteis.

## Fundamentação teórica

O NDVI responde à estrutura e ao vigor da vegetação [1]. O NDMI responde à estrutura e ao conteúdo de água da vegetação [2]. Nas fórmulas abaixo, ρ representa reflectância de superfície do Sentinel-2 L2A. B08 é o infravermelho próximo, B04 é o vermelho e B11 é a primeira banda do infravermelho de ondas curtas [5].

**NDVI = (ρB08 − ρB04) / (ρB08 + ρB04)**\
**NDMI = (ρB08 − ρB11) / (ρB08 + ρB11)**

Os índices são adimensionais. As bandas de 10 m são agregadas à grade de B11 de 20 m antes do cálculo. A mediana do mesmo mês captura a sazonalidade como referência. A penalização L2 da regressão Ridge estabiliza o ajuste de covariáveis correlacionadas [9]. As dobras por tempo, pivô e célula tratam diferentes dependências de avaliação [10].

O retroespalhamento em micro-ondas responde à estrutura dos alvos, à geometria de aquisição e às propriedades dielétricas. A correção radiométrica de terreno do produto RTC facilita o cotejo das estatísticas. A comparação do piloto usa estatísticas por polígono e proximidade temporal, com incidência local indisponível [3].

## Área de estudo

Os 30 pivôs de São Marcos abrangem o estudo original em Paracatu e a expansão da bacia. Os dez pivôs de Guadalupe, no Piauí, constituem a coorte de transferência de 2025. Caxias, no Maranhão, contextualiza a motivação territorial do pesquisador. As áreas são identificadas por polígonos públicos ANA de 2022 e o universo de inferência se restringe às coortes processadas.

![Localização das duas coortes. Pontos representam os centros dos polígonos ANA 2022 em WGS84. Escalas aproximadas no paralelo central.](../ciclo05/figuras/territorios.png){width=82%}

## Fontes de dados

| Recurso | Escala e unidade | Uso no experimento |
|---|---|---|
| ANA 2022 [4] | Polígonos em WGS84 e área em ha | Delimitação das coortes |
| Sentinel-2 MSI L2A [5] | Reflectância BOA, bandas de 10 e 20 m e SCL a 20 m | Séries espectrais e comparação intrapivô em grade de 20 m |
| CHIRPS v3 Final [6] | Células de 0,05°, acumulado mensal em mm | 26 células em São Marcos e cinco em Guadalupe |
| NASA POWER MERRA-2 [7] | Células de 0,5° × 0,625°, T2M em °C | Cinco células associadas aos pivôs de São Marcos |
| Sentinel-1C RTC [3] | Gamma zero em dB, espaçamento de 10 m | Estatísticas de VV, VH e VH/VV no piloto |

Para o mês-alvo M, a variante com chuva usa o acumulado CHIRPS Final de M−2 e a soma dos três meses M−2, M−3 e M−4, em mm. A variante com temperatura usa a média mensal de temperatura do ar a 2 m (T2M, em °C) de M−6. A variante agroclimática combina as três variáveis. Pivôs da mesma célula compartilham os valores correspondentes. A chuva do próprio mês aparece como contexto descritivo e pode incorporar dias posteriores à cena. As defasagens seguem o protocolo retrospectivo. A latência operacional requer medição própria.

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

![Observação anual em São Marcos sobre 360 posições possíveis. Em 2022 restaram 134 lacunas. Fonte: inventário do Ciclo 04.](../ciclo05/figuras/cobertura.png){width=80%}

| Protocolo | Modelo | N por índice | NDVI MAE | NDVI RMSE | NDMI MAE | NDMI RMSE |
|---|---|---:|---:|---:|---:|---:|
| A · 2024 | Ridge harmônica | 321 | 0,1912 | 0,2321 | 0,1907 | 0,2331 |
| A · 2024 | Hist. Gradient Boosting | 321 | 0,1885 | 0,2248 | 0,1866 | 0,2294 |
| A · 2024 | Random Forest | 321 | 0,1911 | 0,2239 | 0,1761 | 0,2175 |
| Replay 2025 | Ridge harmônica | 352 | 0,1912 | 0,2302 | 0,1825 | 0,2166 |
| Replay 2025 | Ridge com temperatura | 352 | 0,1879 | 0,2291 | 0,1810 | 0,2158 |
| E · 2025 | Ridge harmônica | 111 | 0,2404 | 0,2801 | 0,2042 | 0,2393 |
| E · 2025 | Ridge com chuva | 111 | 0,2323 | 0,2676 | 0,1948 | 0,2261 |

MAE e RMSE agregados são adimensionais. N conta posições pivô–mês em suporte comum por índice. A e o replay exibem linhas do contraste de sete modelos. E compara as duas variantes na transferência direta para Guadalupe. Em A, Histogram Gradient Boosting teve o menor MAE de NDVI. Random Forest teve o menor RMSE de NDVI e os menores MAE e RMSE de NDMI. As referências sazonais em 219 posições comuns constituem um contraste próprio.

Em 2025, Ridge com temperatura teve MAE 0,1879 em NDVI e 0,1810 em NDMI, os menores no conjunto de sete em 352 posições comuns por índice. A análise usou treino de 2022–2024 e repetiu um ano de resultados já explorados. A ausência de suporte temporal para intervalo por blocos limita conclusões sobre os ganhos pequenos. Cada um dos protocolos B e C reúne 748 posições comuns por índice ao longo de 2022–2024. A e D avaliam 321 posições por índice em 2024. Comparações de médias entre esses protocolos exigem atenção aos diferentes suportes.

## Anomalias e concordância

Os resíduos de 2024 fora do treino calibram cada combinação de pivô, índice e modelo. Os limites usam desvio absoluto mediano (MAD) e estabilidade à omissão de um mês. A avaliação pode se abster por suporte ou estabilidade insuficientes, observação ausente ou qualidade abaixo do corte. A prioridade combina magnitude, persistência e concordância.

O Ciclo 03 avaliou 704 de 720 posições-índice e obteve 678 comparáveis no motor de resíduos. Quatorze exigiram revisão de qualidade e doze tiveram abstenção harmônica. Entre as comparáveis, seis sinalizaram pela harmônica, sete com chuva e três concordaram. No Ciclo 04, 690 posições-índice são comparáveis, sete sinalizaram pela harmônica, cinco com chuva e duas concordaram no mesmo sentido. Os 15 registros do Ciclo 02 mantêm a classificação experimental original. ANA 12957 em agosto de 2025 ilustra concordância em NDVI. ANA 16708 em maio de 2025 tem concordância em NDMI e sinal exclusivo da Ridge harmônica em NDVI.

Mudança espectral é diferença observada entre datas ou agregados. Anomalia estatística é desvio em relação a uma referência e a um limiar sob critérios explícitos. Evento agronômico confirmado exige dados independentes. Uma posição dentro dos limites conserva a incerteza sobre a condição agronômica.

## Inteligência intrapivô

ANA 8087 tem um par Sentinel-2 verificado de 07/07/2026 e 10/10/2026 no tile 23KKA, em EPSG:32723. A interseção das máscaras reúne 1.327 pixels de 20 m, equivalentes a 53,08 ha. Nos pixels comuns, as medianas de NDVI foram 0,616 e 0,153 nas duas cenas. Todos os pixels dessa interseção tiveram redução. O delta é outubro menos julho.

Na escala fixa de −0,4 a 0,4, 1.246 pixels NDVI (93,9%) e 46 pixels NDMI (3,5%) ficam abaixo de −0,4. Nenhum excede 0,4. As faixas observadas foram [−0,5848, −0,2922] e [−0,5050, −0,2131], respectivamente. Na escala complementar de ±0,6, zero dos 1.327 pixels (0%) ficam fora da escala em cada índice. As duas visualizações usam os mesmos pixels e a mesma máscara.

![ANA 8087 nas duas datas e delta NDVI. Grade de 20 m, norte para cima. Máscara comum de 53,08 ha. Contains modified Copernicus Sentinel data 2026.](../ciclo05/figuras/orbital.png){width=96%}

| Mês em 2026 | CHIRPS (mm) | NDVI mensal | Mediana histórica | Desvio |
|---|---:|---:|---:|---:|
| Julho | 1,8 | 0,545 | 0,403 | +0,142 |
| Outubro | 142,3 | 0,172 | 0,177 | −0,005 |

O agregado mensal é a mediana das medianas das cenas aceitas. A referência é a mediana do mesmo mês e pivô em pelo menos dois anos de 2022 a 2025. Apesar da queda entre as passagens, outubro ficou próximo ao padrão histórico de outubro. O desvio sazonal é descritivo. Uma sinalização formal do motor multimodelo depende de avaliação elegível e limiares próprios. Colheita, irrigação, estresse hídrico e doença exigem evidências independentes para atribuição.

## Transferência regional

A coorte de Guadalupe reúne 111 observações mensais em 120 posições e cinco células CHIRPS. No protocolo E, o modelo ajustado em São Marcos 2022–2024 foi aplicado diretamente a Guadalupe 2025, sem recalibração local. O piloto anterior da região inclui datas de 2023 e 2024. A validação geográfica desta etapa cobre somente um território externo.

Em São Marcos (352 por índice), a chuva elevou o MAE de 0,1912 para 0,1991 em NDVI (+0,0079) e de 0,1825 para 0,1880 em NDMI (+0,0055). Em Guadalupe (111 por índice), reduziu em −0,0081 e −0,0094, respectivamente, conforme a tabela de resultados. Os deltas usam os MAEs publicados a quatro casas. A ablação mede contribuição preditiva condicional. Colinearidade, mudança de distribuição e manejo são hipóteses para o contraste.

## Piloto multissensor

Cinco passagens Sentinel-1C em cinco pivôs somam 25 pares VV/VH aceitos. A geometria usa órbita relativa 126 descendente, modo IW e visada à direita. O produto RTC tem espaçamento de 10 m e resolução nominal aproximada de 20 × 22 m. O pipeline calcula mediana e IQR de gamma zero em dB sobre a máscara conjunta, excluindo potências não positivas. Vinte pares têm Sentinel-2 a até quatro dias. Cinco ficaram sem par na janela, motivo indeterminado no cotejo. O acervo disponibiliza estatísticas por polígono e não inclui ângulo de incidência local.

## Observatório experimental e referência prospectiva

O corte de aquisição é 26/11/2026, com a última observação aceita em 16/11. Novembro é um mês parcial. O CHIRPS Final do acervo cobre janeiro a outubro. Os recibos registram catálogo consultado e processamento efetivo, com datas distintas da aquisição. A mediana histórica do mês é a referência descritiva do observatório.

O registro de dezembro de 2026 emitiu 60 estimativas harmônicas antes do mês-alvo, a partir do treino de 2022–2024. A emissão registrou zero observações de dezembro e permanece congelada. A validação depende da aceitação posterior de observações e de um relatório separado.

## Discussão

A recuperação aumentou a cobertura de 2022 preservando as observações já aceitas. A amostra melhorou sem resolver a disponibilidade desigual entre estações. Os vencedores em MAE mudaram por índice e recorte. O contraste territorial demonstra que a contribuição da precipitação depende das condições da avaliação. A medição de efeito agronômico requer dados adicionais sobre cultura, manejo, chuva local e equipamento.

A concordância ajuda a selecionar casos com evidência consistente sob duas especificações. O comparador de ANA 8087 preserva a distribuição espacial, e a referência de outubro informa se o agregado ficou próximo do histórico sazonal. Os registros de radar ampliam o contexto para os pivôs amostrados e motivam uma avaliação com observações de campo.

## Limitações

A seleção de cenas elegíveis preserva lacunas e assimetria sazonal. A geografia e as células compartilhadas reduzem a independência das amostras. Guadalupe e radar são exploratórios. Dezembro aguarda avaliação. Identificação de cultura, funcionamento do equipamento, consumo de água e resposta agronômica exigem evidência independente.

## Reprodutibilidade

O manifesto da edição científica do Ciclo 04 tem SHA-256 `487517f974e5131760b698007e04c5b3469b7f5b2186c9a8718321f2fee4910e`. O histórico tem SHA-256 `b9366ac7496115467ffd59d798dfd886b12f33d4edd0520a817a01547badbb1b`. O recibo e o inventário do complemento `2.0.0-ciclo06` vinculam o commit de fontes da capa, o WebGIS, os materiais e o pacote base do Ciclo 05. A reprodução da aquisição requer os caches verificados ou acesso às fontes. [Código do projeto e documentação](https://github.com/Altaeir-13/FTL-Final-Project).

## Aderência aos Objetivos de Desenvolvimento Sustentável

O estudo de irrigação e clima se relaciona aos ODS 6 e 13. A pesquisa agrícola e a infraestrutura reprodutível se relacionam aos ODS 2 e 9. A aderência é temática [8].

## Conclusão e trabalhos futuros

O AquaClima reúne séries, mede erro por protocolo e preserva a proveniência até a ficha. A escolha do modelo depende do índice, recorte e território. A avaliação futura inclui a referência de dezembro, registros de campo, auditoria de PB 04.00 e 03.00 e cotejo óptico e radar com incidência documentada. O valor comercial é hipótese a testar com equipes técnicas.

## Referências

1. Tucker, C. J. (1979). Red and photographic infrared linear combinations for monitoring vegetation. *Remote Sensing of Environment*, 8(2), 127–150. DOI 10.1016/0034-4257(79)90013-0. [Versão técnica NASA NTRS](https://ntrs.nasa.gov/citations/19780024582).
2. U.S. Geological Survey. Normalized Difference Moisture Index. [Fórmula e definição do NDMI](https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index).
3. Copernicus Data Space Ecosystem. [Documentação de Sentinel-1](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-1). Microsoft Planetary Computer. [Coleção Sentinel-1 RTC usada no piloto](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc).
4. Agência Nacional de Águas e Saneamento Básico. Pivôs Centrais de 2022. [Catálogo do serviço geoespacial](https://portal1.snirh.gov.br/server/rest/services/SFI/PIVOS_2022_SNIRH/MapServer/0).
5. Copernicus Data Space Ecosystem. Sentinel-2 MSI Level-2A. [Especificação do produto](https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel2.html).
6. Funk, C., Peterson, P., Harrison, L. et al. (2026). The Climate Hazards Center Infrared Precipitation with Stations, Version 3. *Scientific Data*, 13, 718. [DOI 10.1038/s41597-026-07096-4](https://www.nature.com/articles/s41597-026-07096-4). [Dados CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3).
7. NASA POWER. Meteorological Data Sources. [Metodologia MERRA-2](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/).
8. Organização das Nações Unidas. Objetivos de Desenvolvimento Sustentável. [Agenda 2030](https://sdgs.un.org/goals).
9. Hoerl, A. E. e Kennard, R. W. (1970). Ridge Regression: Biased Estimation for Nonorthogonal Problems. *Technometrics*, 12(1), 55–67. DOI 10.1080/00401706.1970.10488634. [Registro Crossref](https://api.crossref.org/works/10.1080/00401706.1970.10488634).
10. Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929. DOI 10.1111/ecog.02881. [Artigo no repositório da Universidade de Freiburg](https://www.biom.uni-freiburg.de/mitarbeiter/dormann/roberts-et-al-2017-ecography.pdf/at_download/file).
