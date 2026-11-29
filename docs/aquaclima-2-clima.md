# AquaClima 2.0 — Dados ambientais e precipitação antecedente

## Experimento e evidências do primeiro ciclo

A hipótese a testar é que a precipitação regional antecedente acrescenta informação à reconstrução sazonal de NDVI e NDMI em avaliações cronológicas. O primeiro ciclo construiu e verificou os preditores. A comparação de modelos exige observações espectrais elegíveis, as mesmas datas para todos os métodos e controle da dependência entre pivôs na mesma célula.

Foram adquiridos nove rasters CHIRPS v3.0 Final mensais de 2025 pelo endpoint LATAM da UCSB. Junho, julho e agosto vieram do cache íntegro do piloto. A aquisição fez 18 requisições em aproximadamente 30 segundos, sem falhas, e gravou 37.783.104 bytes. O reaproveitamento evitou transferir outros 12.551.100 bytes. O histórico e o piloto ficaram em seus diretórios originais. [Comprovante da aquisição](evidencias/aquaclima-2/clima-aquisicao-2025.json), [manifesto da amostra histórica](evidencias/aquaclima-2/clima-manifesto-sao-marcos.json).

| Geometrias de 2022 | Células nativas | Amostras de chuva válidas em 2022–2025 | Amostras de chuva válidas em 2025 | Slots com ambos os preditores em 2025 |
| --- | ---: | ---: | ---: | ---: |
| São Marcos, estudo histórico — 5 pivôs | 1 | 240 | 60 | 60/60 |
| São Marcos, coorte 10 | 6 | 480 | 120 | 120/120 |
| São Marcos, coorte 20 | 16 | 960 | 240 | 240/240 |
| São Marcos, coorte 30 | 26 | 1.440 | 360 | 360/360 |
| Guadalupe, coorte 10 | 5 | 480 | 120 | 120/120 |

Cada execução amostrou 48 rasters, de janeiro de 2022 a dezembro de 2025. São Marcos tem coortes aninhadas. O total de 3.600 amostragens inclui repetições entre coortes e células compartilhadas. A cobertura de chuva das coortes é independente da aceitação espectral. Para o estudo histórico, 141 meses-pivô satisfazem os critérios espectrais publicados. Todos têm chuva de M−2 disponível e 131 têm o acumulado completo de três meses. As dez lacunas do acumulado estão nos meses iniciais de 2022, pela ausência de dados de 2021 no recorte do cache. [Contagens e hashes das coortes](evidencias/aquaclima-2/clima-coortes.json).

Em 26/11/2026, o GeoTIFF Final LATAM de outubro de 2026 respondeu HTTP 200 e o de novembro respondeu HTTP 404. A checagem consultou os cabeçalhos e o produto de outubro não foi baixado neste experimento. As versões preliminares têm regime de atualização próprio. [Endpoint LATAM](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/latam/tifs/), [metodologia CHIRPS v3](https://chc.ucsb.edu/data/chirps3).

## Contrato dos preditores

O mês-alvo é `M` e sua data de decisão nominal é o primeiro dia do mês. A granularidade é `pivot_id, month`. Denote por `P(m)` o total de precipitação CHIRPS Final do mês civil `m` na célula nativa de 0,05° que contém o ponto representativo do polígono.

| Campo | Cálculo e elegibilidade |
| --- | --- |
| `precip_lag2_mm` | `P(M−2)`, em mm, quando a amostra é válida. |
| `precip_lag2_4_total_mm` | `P(M−2) + P(M−3) + P(M−4)`, em mm, somente com os três meses válidos. |
| `precip_months_available` | Quantidade de meses válidos entre M−4 e M−2, incluindo eventos de chuva zero. |
| `precip_feature_status` | `complete` com três meses, `partial` com um ou dois, `missing` com zero. |
| `chirps_cell_id` | Centro de célula `lon,lat` a quatro casas decimais para reconciliar diferenças de precisão entre geotransformações LATAM e global. |

O CHIRPS Final geralmente sai na terceira semana do mês seguinte. O protocolo mensal exclui `M−1`, cujo produto Final normalmente chega depois da data de decisão, além de excluir `M` e os meses posteriores. Ausências permanecem vazias e nenhuma estimativa é preenchida com observações de meses futuros. O mesmo `chirps_cell_id` indica informação meteorológica compartilhada. O arredondamento harmoniza o identificador da célula e preserva a escala nativa do raster. [Calendário do produtor](https://chc.ucsb.edu/data/chirps3).

O experimento usa um arquivo retrospectivo com defasagem nominal. O produtor disponibilizou CHIRPS v3 ao público em janeiro de 2025. Além disso, os rasters de novembro e dezembro de 2025 adquiridos nesta execução reportavam `Last-Modified` em 02/11/2026. Esse cabeçalho registra a versão servida e não estabelece sua primeira publicação. Um teste operacional futuro exigirá versões imutáveis com data de disponibilidade verificada. Um aviso do produtor também relata ausência de parte das estações no Final de setembro de 2025. A inferência segue na escala da célula e depende da qualidade espacial da estimativa. [Transição para CHIRPS v3](https://wiki.chc.ucsb.edu/CHIRPS2_FAQ), [avisos de qualidade do produtor](https://wiki.chc.ucsb.edu/CHIRPS_Reality_Checks).

## Triagem de fontes ambientais

As estimativas de custo abaixo comparam estratégias de recorte. Valores financeiros e tempo de execução das fontes candidatas dependem do serviço e dos dados efetivamente adquiridos. Este ciclo adquiriu apenas CHIRPS. Sentinel-2 e ANA/SNIRH continuam como fonte espectral e territorial do projeto. [Metodologia do baseline](metodologia.md).

| Fonte e finalidade | Escala, cobertura e unidade | Acesso e atribuição | Harmonização, custo e limite |
| --- | --- | --- | --- |
| **CHIRPS v3.0 Final**. Precipitação regional antecedente. | 0,05°, total por mês civil em mm, terrestre entre 60° S e 60° N, série de 1981 em diante. | GeoTIFF público UCSB e espelho USGS FEWS NET. O produtor indica CC BY 4.0. Atribuir CHIRPS3 Data Repository e Funk et al. (2026). | Implementado neste ciclo. Amostra nativa e reutilização de raster por pivô, com verificação de hash e sem interpolação. LATAM de 2025 custou cerca de 4,2 MB por raster. A escala é regional e a qualidade depende da rede de estações e do algoritmo. [Produto e licença](https://chc.ucsb.edu/data/chirps3), [artigo](https://doi.org/10.1038/s41597-026-07096-4). |
| **ERA5-Land, temperatura do ar a 2 m**. Avaliar informação térmica além de sazonalidade e chuva. | 0,1° na grade distribuída, cerca de 9 km nativos, horário, janeiro de 1950 em diante. Kelvin convertível para °C por `K − 273,15`. | CC BY 4.0. Citar Copernicus Climate Change Service/ECMWF e DOI da coleção. A rota oficial de séries ARCO requer chave CDS. A edição ERA5-Land-T costuma sair após cinco dias e ser substituída pela final cerca de dois meses depois. | Prioridade seguinte se houver acesso. Consultar uma vez por célula e deduplicar o cache. Uma série horária por célula em 2022–2025 tem 35.064 valores antes da agregação. Manter versão final e disponibilidade no corte. Validar médias e extremos mensais antes da ablação, com a célula explícita. A reanálise representa estado regional estimado. [Dados e acesso ARCO](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-timeseries?tab=analysis_ready_data), [variáveis](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-timeseries?tab=overview), [latência](https://confluence.ecmwf.int/pages/viewpage.action?pageId=402632724), [licença](https://cds.climate.copernicus.eu/licences/cc-by). |
| **Sentinel-1 GRD IW**. Retroespalhamento de radar como evidência complementar em épocas nubladas. | Passo de grade de 10 m no produto IW de alta resolução, distinguível da resolução espacial efetiva. Arquivo mundial desde outubro de 2014, revisita local variável. VV/VH em potência linear adimensional ou dB com `10 log10(potência)`. | Dados Copernicus abertos. A atribuição deve identificar a origem e as modificações. A rota S3 oficial requer conta e credenciais. | Custo relativo alto por cena se o processamento usar produtos inteiros. Fixar órbita relativa, direção, polarização, correção radiométrica e modelo de elevação. Usar janelas pequenas ou RTC com proveniência. Antes de modelar, medir disponibilidade local e efeitos de umidade, estrutura e geometria de observação. [Arquivo](https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel1.html), [produto GRD](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S1GRD.html), [acesso S3](https://documentation.dataspace.copernicus.eu/APIs/S3.html), [aviso legal](https://cds.climate.copernicus.eu/licences/ec-sentinel). |
| **MapBiomas Brasil, Cobertura 30 m, Coleção 11**. Contexto de ocupação e fração de classes no entorno. | 30 m, anual, Brasil, 1985–2025. Códigos categóricos de classe e áreas derivadas em hectares. | A versão da coleção foi publicada em agosto de 2026 sob CC BY, com atribuição a MapBiomas Brasil e à coleção. A página do produto informa suspensão do link de download dos mapas e oferece assets e recortes pelo Earth Engine. | Custo relativo baixo por recorte, alto para o raster nacional completo. Usar vizinho mais próximo para classes e calcular proporções em áreas válidas. Registrar coleção, ano observado e data de publicação antes de decidir elegibilidade para previsões. Classes anuais não identificam a cultura observada em uma cena. [Produto e acesso](https://brasil.mapbiomas.org/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/), [atribuição](https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/Factsheet-Colecao-11-12082026-1.pdf). |
| **NASA SMAP, SPL3SMP_E v6**. Contexto regional de umidade superficial do solo. | Grade EASE de 9 km, diária, quase global, março de 2015 em diante. Umidade volumétrica em m³/m³. | NASA Earthdata Login gratuito. Citar O’Neill et al. (2023), coleção v6 e subconjunto NSIDC DAAC usado. | Custo relativo médio no download de granulações HDF5, reduzido por recorte e cache por célula. Usar flags de recuperação e manter passagens e célula nativas. A pegada efetiva do radiômetro é maior que o espaçamento da grade. Deduplicar a exposição de pivôs da mesma célula. [Catálogo e citação](https://nsidc.org/data/spl3smp_e/versions/6), [guia de versão](https://nsidc.org/sites/default/files/documents/user-guide/spl3smp_e-v006-userguide.pdf). |
| **FAO WaPOR v3, L1 AETI**. Evapotranspiração real mais interceptação, em contexto regional. | Nível global nominal de 300 m, desde 2018. Taxa média diária em mm/dia por decêndio, com agregações mensal e anual. | API WaPOR v3 documentada sem token. A FAO disponibiliza os dados gratuitamente sob seus termos e pede atribuição à FAO/WaPOR. Uso em produto comercial deve conferir os termos do canal e da camada. | Custo relativo médio via recortes espaciais. Respeitar escala, comprimento variável dos decêndios e estágio preliminar ou final. Pixels mistos e dependência de outros dados modelados limitam interpretação no pivô. [Dados e latência](https://www.fao.org/in-action/remote-sensing-for-water-productivity/wapor-data/en), [API](https://www.fao.org/in-action/remote-sensing-for-water-productivity/wapor-data-access/en), [unidades e termos](https://developers.google.com/earth-engine/datasets/catalog/FAO_WAPOR_3_L1_AETI_D). |
| **NASA MODIS/Terra MOD16A2GF v6.1**. Comparação retrospectiva de evapotranspiração terrestre. | 500 m nominais, composições de oito dias, cobertura terrestre vegetada, série desde 2000. ET em `kg/m²` por composição após escala de 0,1, equivalente a mm de água. | NASA Earthdata Login e NASA LP DAAC. A política NASA oferece dados científicos abertos e requer crédito adequado ao produto. Citar MOD16A2GF.061 e o subconjunto. | Custo relativo médio por recorte com máscara QA, grade sinusoidal e composições de fim de ano mais curtas. O preenchimento de lacunas usa o conjunto anual e só é distribuído depois. Restringir esta edição a análise retrospectiva, com controle de pixels mistos e dos insumos do modelo. [Catálogo](https://cmr.earthdata.nasa.gov/search/site/collections/directory/LPCLOUD/gov.nasa.eosdis), [guia MOD16](https://lpdaac.usgs.gov/documents/931/MOD16_User_Guide_V61.pdf), [política NASA](https://wiki.earthdata.nasa.gov/spaces/ESDSWG/pages/378738424/A%2BPractical%2BGuide%2Bfor%2BOpen%2BFree%2BFAIR%2BNASA%2BEarth%2BScience%2BData%2BProducts). |

## Reprodução local

Execute na raiz do projeto com o ambiente Python do repositório. A aquisição usa rede pública, orçamento de 45 MB e pausas entre requisições. A etapa de construção usa apenas caches locais íntegros e grava os arquivos em um diretório próprio.

```powershell
.\.venv\Scripts\python.exe scripts/acquire_climate_2025.py
$mensal = (Get-Item 'web/data/packages/*/monthly.csv').FullName | Resolve-Path -Relative
.\.venv\Scripts\python.exe scripts/build_antecedent_climate.py --pivots data/processed/pivots.geojson --spectral-monthly $mensal --output data/aquaclima-2.0/chirps/sao-marcos-5 --precipitation-year 2025
.\.venv\Scripts\python.exe -m pytest -q tests/test_antecedent_precipitation.py
```

O processamento gera `precipitation.csv` com todo o histórico climático, `precipitation-2025.csv` com o recorte anual do contrato de ingestão, `antecedent-features.csv` e `climate-manifest.json`. Por padrão, lê os manifestos `data/history/chirps.json`, `data/raw/chirps/manifest.json` e `data/aquaclima-2.0/chirps/2025/manifest.json`. Para as coortes, use `--pivots` com cada `cohort-*.geojson` e um diretório de saída correspondente. Cada execução verifica o SHA-256 dos rasters antes de amostrar a grade.

## Complementos do ciclo retomado

A API pública NASA POWER respondeu às cinco consultas da coorte de 30 pivôs de São Marcos. As respostas identificam MERRA-2, parâmetro `T2M` a 2 m e temperatura em °C. São 240 células-mês válidas de 2022 a 2025 na rede nativa de 0,5° em latitude e 0,625° em longitude. A consulta usa o centro da célula mais próxima do ponto representativo, uma requisição por célula. O acesso é gratuito e sem conta, com crédito ao NASA Langley Research Center POWER conforme sua orientação. O produto pode passar por revisões e tem resolução regional. O laboratório usa temperatura como contexto. Os ajustes de 2022–2024 continuam usando apenas os preditores CHIRPS selecionados no protocolo. [Dados NASA POWER](https://power.larc.nasa.gov/docs/services/), [atribuição NASA](https://power.larc.nasa.gov/docs/referencing/), [manifesto de temperatura](evidencias/aquaclima-2/ciclo01-temperatura.json).

O complemento de 2026 adquiriu dez rasters CHIRPS Final de janeiro a outubro. O arquivo de novembro do produtor não estava disponível no momento da consulta. A cobertura de contexto de chuva é 50/55 posições. Os dois preditores defasados estão disponíveis para todas as 55 posições, pois novembro usa dados até setembro. Nenhum valor posterior a 2024 participou do cálculo dos parâmetros dos modelos.

```powershell
.\.venv\Scripts\python.exe scripts/acquire_climate_2025.py --year 2026
.\.venv\Scripts\python.exe scripts/acquire_power_temperature.py
.\.venv\Scripts\python.exe scripts/acquire_power_temperature.py --offline
```
