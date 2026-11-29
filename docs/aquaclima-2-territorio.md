# AquaClima 2.0 — Seleção territorial e janelas Sentinel-2

## São Marcos

A bacia oficial é a unidade `SMA` do SNIRH, FID 16, vinculada à divisão hidrográfica `06_02_04`. O inventário de pivôs centrais tem 2022 como ano de referência. As geometrias identificam equipamentos mapeados na edição consultada. Atividade agrícola, manejo e estado de irrigação requerem evidências específicas. [Camada de pivôs ANA/SNIRH](https://portal1.snirh.gov.br/server/rest/services/SFI/PIVOS_2022_SNIRH/MapServer/0), [Resolução ANA nº 188/2024](https://www.gov.br/ana/pt-br/legislacao/resolucoes/resolucoes-regulatorias/2024/188), [delimitação do estudo](ana.md).

O script conferiu tamanho, SHA-256 e identidade da consulta para 16 respostas ANA, incluindo os 11 lotes de geometrias, sem reabrir a aquisição. A seleção reteve os pivôs integralmente contidos na bacia, com geometria válida de origem e área geodésica ≥25 ha no elipsoide GRS80. Dos 2.661 polígonos do envelope, 1.496 estavam na bacia e 1.374 passaram o corte de área. A regra geométrica preserva a escala mínima de análise do estudo anterior.

O filtro de catálogo requer pelo menos seis meses por ano entre 2022 e 2024 com algum footprint Sentinel-2 L2A cobrindo integralmente o pivô e `eo:cloud_cover` de até 40%. Ele usa itens verificados dos catálogos Earth Search C1 e Microsoft Planetary Computer, deduplicados por coleção e ID, com meses únicos por pivô. O limiar de nuvem retoma a referência da triagem regional. Nuvem da cena, cobertura geométrica e disponibilidade de um item são indicadores de planejamento. A validade de pixels, a compatibilidade radiométrica e a aceitação espectral são aferidas no processamento. O piloto 2025 informa apenas a estimativa de cobertura local desse período e fica fora da seleção. [Coleção Earth Search C1](https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a), [coleção Planetary Computer](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a), [triagem regional de referência](selecao-regional-ma-pi.md).

Dos 1.374 pivôs elegíveis em geometria, 252 passaram a triagem de cobertura em 163 itens com nuvem de cena até 40%. A quantidade de itens inclui o catálogo do piloto de junho a agosto de 2025. A consulta histórica que abasteceu esses caches partiu do grupo anterior, portanto a seleção permanece no tile `23KKA`. Entre os selecionados, a triagem local encontrou 11 meses em cada ano de desenvolvimento. As lacunas em relação ao corte de catálogo foram dezembro de 2022, janeiro de 2023 e novembro de 2024. Para 2025, o cache encontrou footprints adequados em junho, julho e agosto. Para verificar os demais meses e áreas fora de `23KKA` são necessárias outras consultas de catálogo.

As três amostras são cumulativas e mantêm as cinco âncoras históricas com as mesmas geometrias. A cada inclusão, o algoritmo prioriza nova célula CHIRPS, depois maximiza a distância até o centroide selecionado mais próximo em SIRGAS 2000 / UTM 23S. Mais meses de cobertura no desenvolvimento e menor FID resolvem empates. A regra favorece diversidade territorial e meteorológica dentro do recorte elegível. A grade CHIRPS v3 Final de 0,05° é identificada pelo ponto interno representativo do polígono, como no pipeline anterior. Pivôs com a mesma célula compartilham a escala da informação meteorológica. [CHIRPS v3, UC Santa Barbara](https://www.chc.ucsb.edu/data/chirps3).

| Coorte proposta | Municípios | Células CHIRPS | Tile |
| --- | ---: | ---: | --- |
| 10 pivôs | 4 | 6 | `23KKA` |
| 20 pivôs | 5 | 16 | `23KKA` |
| 30 pivôs | 6 | 26 | `23KKA` |

A amostra maior cobre Campo Alegre de Goiás, Catalão, Cristalina, Guarda-Mor, Ipameri e Paracatu. Ela está entre aproximadamente 47,818° O e 47,123° O e 17,962° S e 17,170° S. A estratégia favorece a dispersão no subconjunto do tile. A inferência para a bacia ou para grupos de pivôs ausentes desse subconjunto exige nova cobertura amostral. As coordenadas originais em EPSG:4674 foram transformadas para WGS84 nos GeoJSONs.

## Agrupamento para aquisição

A coorte completa de 10 pivôs ocupa uma caixa de dezenas de quilômetros. O planejamento cria janelas separadas em WGS 84 / UTM 23S, `EPSG:32723`, com até 10 km por lado. As cinco âncoras ficam juntas no grupo `sao-marcos-grupo-01`, com um GeoJSON idêntico ao original byte a byte para reaproveitar a identidade de cache. Para cada nova etapa, os pivôs restantes são ordenados pela posição na coorte e alocados ao primeiro grupo daquela etapa que respeite o limite de dimensões. Grupos existentes preservam identidade e membros nas ampliações.

O orçamento de pixels inclui a margem de dois pixels de cada lado do pipeline e a folga para alinhamento da grade. A estimativa de bytes decodificados soma B04 e B08 a 10 m e B11 e SCL a 20 m. O volume HTTP depende dos blocos do COG e é contabilizado separadamente pela aquisição. Os pivôs selecionados ocupam janelas compactas, mas cada novo pivô resultou em um grupo individual neste recorte, dada a dispersão e o limite de 10 km.

| Coorte | Grupos | Maior janela por banda de 10 m | Limite estimado de bytes decodificados por cena, total |
| --- | ---: | ---: | ---: |
| 10 | 6 | 34.848 pixels | 394.881 |
| 20 | 16 | 34.848 pixels | 1.117.636 |
| 30 | 26 | 34.848 pixels | 1.717.847 |

## Guadalupe e alternativas no Maranhão

O inventário independente de Guadalupe, `2204501`, identificou 12 pivôs ANA. Dez atendem ao corte de 25 ha e estão integralmente contidos na malha municipal. Os dez passaram a triagem da primeira expansão regional, com 10 meses em 2023 e nove meses em 2024 entre os 68 itens que atendem ao corte de nuvem. A coorte preserva os cinco pivôs já investigados, soma cinco candidatos e ocupa cinco células CHIRPS no tile `23MPN`. A etapa 20 está bloqueada pela quantidade de geometrias elegíveis do município. [Inventário regional e auditoria da malha](selecao-regional-ma-pi.md).

Em Caxias, `2103000`, a edição ANA consultada retornou zero pivôs no atributo municipal e zero interseções na malha. Na avaliação anterior, Timon teve três elegíveis e Parnarama dois. Balsas e Riachão tiveram 45 e 33 candidatos geométricos, respectivamente, com evidência STAC preliminar sobre as amostras originais de cada município e a mais de 400 km da sede de Caxias. Cada extensão para essas regiões exige seu próprio protocolo e execução orbital.

## Evidências e retomada

Os [artefatos de São Marcos](evidencias/aquaclima-2/territorio/sao-marcos-v1/) e de [Guadalupe](evidencias/aquaclima-2/territorio/guadalupe-v1/) incluem as geometrias para aquisição, hashes dos GeoJSONs e proveniência dos insumos. São Marcos verificou 77 registros de cache, 38.715.317 bytes inventariados incluindo registros de catálogos duplicados que foram deduplicados no resultado. Guadalupe verificou quatro artefatos derivados do inventário, três páginas STAC e o raster de referência de grade. As duas seleções foram executadas integralmente offline e utilizaram os caches como fonte geográfica e temporal para planejar a aquisição.

Com os caches do estudo, reproduza a seleção e o agrupamento no namespace do AquaClima 2.0:

```powershell
.venv/Scripts/python.exe scripts/select_aquaclima2_cohorts.py
.venv/Scripts/python.exe scripts/select_aquaclima2_cohorts.py --region guadalupe
.venv/Scripts/python.exe scripts/plan_aquaclima2_groups.py --size 10
.venv/Scripts/python.exe scripts/plan_aquaclima2_groups.py --size 20
.venv/Scripts/python.exe scripts/plan_aquaclima2_groups.py --size 30
.venv/Scripts/python.exe -m pytest -q tests/test_territory_expansion.py
```

Um clone limpo contém os seis arquivos de grupos da coorte de 10 e consegue usá-los diretamente no comando de aquisição. Para regenerar os grupos de 20 ou 30 sem o cache geoespacial bruto, copie os artefatos portáteis para `data/aquaclima-2/territory/sao-marcos-v1` e indique a geometria histórica:

```powershell
.venv/Scripts/python.exe scripts/plan_aquaclima2_groups.py --size 30 --baseline docs/evidencias/aquaclima-2/territorio/sao-marcos-v1/groups-10/pivots-01.geojson
```
