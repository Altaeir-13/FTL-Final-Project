# AquaClima 2.0 · Inteligência geoespacial agroclimática

Randerson Sousa de Sá Nunes · Future Tech Leaders Brasil · Relatório do ciclo de desenvolvimento de 27/11/2026.

## Resumo

O AquaClima 2.0 ampliou a amostra na bacia do rio São Marcos de cinco para 30 pivôs observados em uma cena comum. A coorte de dez tem 228 observações aceitas em 2025 e cobre 119/120 posições pivô-mês. A avaliação retrospectiva comparou quatro referências em meses comuns e isolou a contribuição da chuva em uma ablação. A Ridge com chuva antecedente elevou o MAE macro de 0,18469 para 0,18696 em NDVI e de 0,15875 para 0,16160 em NDMI nos 60 pivô-mês comuns de 2025. Um módulo de resíduos marcou 15 desvios experimentais em 2025. O laboratório preserva dados, lacunas, critérios e evidências de cada resultado. O experimento identifica variação espectral. Confirmações agronômicas dependem de registros e medições independentes.

## Problema e hipóteses

O objetivo é tornar investigável a variação espectral de áreas agrícolas delimitadas como pivôs. O problema combina disponibilidade orbital irregular, diferenças de qualidade entre cenas, sazonalidade complexa e escalas climáticas maiores que as geometrias de interesse. A primeira hipótese propõe que precipitação antecedente reduz erro fora do ajuste quando comparada à mesma Ridge em iguais linhas. A segunda propõe que percentis intrapivô acrescentam informação espacial que a mediana sozinha não representa. A terceira pergunta se resíduos grandes e persistentes podem priorizar uma revisão de evidências. A terceira hipótese carece de validação em campo.

## Dados e desenho amostral

O estudo público 1.1.0 é uma referência congelada. Ele inclui 256 observações de cinco pivôs em São Marcos, 29 em Guadalupe e 15 no piloto de 2025. A expansão 2.0 partiu de geometrias públicas ANA/SNIRH, referência de 2022. O filtro territorial aplicou contenção na bacia e área de pelo menos 25 hectares. A seleção exigiu footprints de cenas em pelo menos seis meses por ano no desenvolvimento e priorizou novas células de precipitação e dispersão espacial. O recorte disponível favorece o tile 23KKA e a densidade local de passagens. [Camada oficial de pivôs ANA](https://portal1.snirh.gov.br/server/rest/services/SFI/PIVOS_2022_SNIRH/MapServer/0), [Earth Search C1](https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a).

| Coorte cumulativa em São Marcos | Municípios | Células CHIRPS | Observados na cena de 02/07/2025 |
| --- | ---: | ---: | ---: |
| 10 | 4 | 6 | 10 |
| 20 | 5 | 16 | 20 |
| 30 | 6 | 26 | 30 |

![Distribuição dos pontos representativos das geometrias ANA. As cores indicam a etapa de inclusão.](evidencias/aquaclima-2/figuras/coortes-sao-marcos.png)

O identificador `S2C_T23KKA_20250702T132518_L2A` corresponde à mesma aquisição nos 30 pivôs. Em novembro, 29 pivôs tiveram observação aceita na cena `S2B_T23KKA_20251114T132456_L2A`. Entre os 29 pivôs observados nas duas datas, a mediana das diferenças de novembro menos julho foi −0,396 em NDVI e −0,251 em NDMI. A variação resume essas duas datas e pode refletir fenologia, colheita ou manejo. A série mensal de dez pivôs foi adquirida por grupo e seus agregados podem usar outros tiles e datas. Em Guadalupe, a expansão municipal produziu dez observações aceitas na cena `S2B_T23MPN_20240722T132235_L2A` em 22/07/2024. O estudo regional tem contrato independente. A edição ANA consultada não registrou pivôs em Caxias.

## Engenharia de dados espectrais e clima

O pipeline verifica coleção, geometria, identidade do produto, XML SAFE e escala e offset STAC antes do uso. As janelas COG são recortadas em suas grades nativas. B04, B08 e B11 fornecem reflectância de superfície. A SCL retém classes 4 e 5 e a análise usa a grade B11 de 20 metros com B04 e B08 agregadas. NDVI usa B08 e B04, NDMI usa B08 e B11. Os dois índices são razões adimensionais e a máscara conjunta exige pelo menos 70% dos centros de pixel válidos. O agregado mensal é a mediana dos valores de cena aceitos com pesos iguais. Em 2026 o PB 05.13 usa a saturação declarada no XML, 32767 DN, aplicada antes da reflectância. Esse processamento fica em um experimento distinto. [Produtos Sentinel-2](https://sentiwiki.copernicus.eu/web/s2-products), [Introdução do PB 05.13](https://sentinels.copernicus.eu/web/sentinel/-/introduction-of-copernicus-sentinel-2-processing-baseline-05.13).

Em julho de 2025, a mediana de SAVI teve correlação de Pearson 0,9665 com a de NDVI nos 30 pivôs. Foi usada a mesma máscara e o fator de ajuste de solo L=0,5. O teste espacial inclui P10, P50, P90 e MAD de cada índice. A forte associação em uma única cena indica redundância naquele recorte. SAVI permanece uma característica exploratória. EVI requer B02, NDRE exige bandas de borda vermelha e NBR exige B12. As finalidades agronômicas desses índices serão avaliadas com suas bandas e alvos específicos. [Huete, SAVI](https://doi.org/10.1016/0034-4257(88)90106-X).

CHIRPS v3 Final é precipitação mensal em milímetros, com células de 0,05°. A climatologia de cada pivô vem da célula de seu ponto interno representativo. O modelo usa o total de M−2 e o acumulado M−4 a M−2, com decisão nominal no início de M. A defasagem considera a latência típica. O arquivo científico é retrospectivo e pode conter revisões publicadas depois da data simulada. O NASA POWER acrescentou temperatura média de 2 m em °C de 2022 a 2025. Os 30 pivôs correspondem a cinco células nativas de 0,5° por 0,625°. A temperatura é contexto exploratório e não entrou nos ajustes congelados. [Funk et al., CHIRPS v3](https://doi.org/10.1038/s41597-026-07096-4), [NASA POWER mensal](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/), [resolução dos dados POWER](https://power.larc.nasa.gov/docs/services/).

## Modelagem e prevenção de vazamento

O desenvolvimento ajustou 2022–2023 e verificou 2024. O protocolo de 2025 foi congelado em `47bcbf3`; o ajuste final usou 2022–2024. As referências são a mediana sazonal de dois ou mais anos, a persistência anual, a Ridge com dois harmônicos e a Ridge com chuva antecedente. A ablação ajusta a Ridge sem chuva nas mesmas linhas da Ridge climática. Ambas usam penalidade quadrática 1 e intercepto livre. Somente o treino calcula média e desvio-padrão dos preditores de chuva. O procedimento dispensa imputação. Os mesmos parâmetros avaliaram 2026, com o mês correspondente de 2025 disponível apenas para a persistência. Novembro de 2026 foi observado parcialmente até 26/11 e ficou fora das métricas. [Tashman, avaliação fora da amostra](https://doi.org/10.1016/S0169-2070(00)00065-0).

As métricas são MAE, RMSE, viés observado menos estimado, mediana do erro absoluto e R² quando há variabilidade. Cada contraste usa a interseção das observações pontuadas pelos métodos. Exige seis meses para publicar a métrica de um pivô e índice. A agregação dá o mesmo peso aos pivôs elegíveis. A exposição histórica a junho, julho e agosto de 2025 foi registrada. Uma análise complementar retira esses meses inteiros. Os pivôs históricos compartilham uma célula de chuva. As contagens são de posições pivô-mês dependentes e servem à descrição. Modelos mais flexíveis e testes de generalização requerem cobertura multianual em várias células.

## Resultados da ablação

| Recorte | Pivô-mês por índice | MAE NDVI sem chuva | MAE NDVI com chuva | MAE NDMI sem chuva | MAE NDMI com chuva |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2024 desenvolvimento | 49 | 0,17510 | 0,16966 | 0,16146 | 0,15236 |
| 2025 integral | 60 | 0,18469 | 0,18696 | 0,15875 | 0,16160 |
| 2025 fora dos meses do piloto | 45 | 0,19434 | 0,19369 | 0,16797 | 0,16816 |
| 2026 até outubro | 45 | 0,25205 | 0,25676 | 0,24745 | 0,24896 |
| 2026 antes da transição PB 05.13 | 35 | 0,30172 | 0,30788 | 0,28580 | 0,28781 |

![MAE macro por pivô na ablação de chuva. Cada par usa as mesmas linhas.](evidencias/aquaclima-2/figuras/ablacao-chuva.png)

A vantagem de 2024 não se repetiu de modo consistente. Fora dos meses do piloto de 2025, a diferença de MAE ficou abaixo de 0,001 em cada índice. O RMSE aumentou com chuva nesse corte. Na comparação mais restritiva de quatro referências em 2025, dois pivôs reuniram 20 posições comuns por índice. Nesse conjunto, a menor MAE de NDVI foi da mediana sazonal (0,11780), enquanto a menor de NDMI foi da Ridge harmônica (0,09109). A comparação por ablação usa cinco pivôs e responde a outra pergunta. A série 2026 teve 97 observações aceitas, 49/55 posições com cobertura orbital e 45 posições avaliadas após excluir novembro. Sensibilidade à transição PB 05.13 segue descritiva, sem atribuir a mudança de erro à radiometria ou ao clima.

## Diagnóstico e investigação

Resíduo é observado menos estimado. O módulo usa resíduos de 2024 produzidos no desenvolvimento fora do ajuste. O limiar experimental por pivô e índice combina mediana, MAD calibrado por fator 1,4826 e multiplicador 3,5. Exige nove meses, MAD não degenerado e amplitude máxima de 1,75 vez a amplitude original ao omitir cada mês. O intervalo final contém todos os intervalos das omissões. Na avaliação, observações com menos de 80% de pixels válidos no mínimo mensal seguem para revisão de qualidade. Desvios de mesmo sinal em dois meses consecutivos ou nos dois índices elevam a prioridade da revisão. A calibração por meses é sensível à dependência e ao tamanho da amostra. Os limites não têm interpretação de taxa formal de falsos positivos. [Rousseeuw e Croux, medidas robustas](https://doi.org/10.1080/01621459.1993.10476408).

Oito séries foram elegíveis, duas não atingiram estabilidade. Entre 120 combinações pivô–mês–índice, houve 15 desvios experimentais, 4 revisões de qualidade, 24 registros sem calibração estável e 77 dentro do intervalo. O pivô ANA 17373 tem cinco meses com concordância ou persistência em NDMI e permite examinar a transição de março a abril. A comparação orbital mostra apenas pixels válidos nas duas datas e conserva CRS, transformação, sensor e data. O mapa de diferença retrata a mudança medida pixel a pixel. Cultura, colheita, manejo e água exigem evidência externa para interpretação.

![Resíduos em ANA 17373. A faixa mostra o intervalo experimental congelado para cada índice.](evidencias/aquaclima-2/figuras/residuos-17373.png)

## Reprodutibilidade e continuidade

As aquisições preservam lotes mensais, hashes, identificadores e inventários de cache. A reprodução recomputa os índices a partir dos recortes verificados e compara as tabelas. A contribuição da precipitação pode ser conferida nas métricas por pivô, índice e meses comuns. O pacote do laboratório inclui geometrias, mapas, séries e 16 recortes orbitais com SHA-256. O pacote de contingência contém a aplicação estática e recursos locais. O colegiado pode comparar a entrega experimental com a [versão pública 1.1.0](https://altaeir-13.github.io/FTL-Final-Project/). O plano de continuidade prioriza mais anos nas novas células, verificação de versões climáticas disponíveis em cada data e evidências agronômicas independentes.
