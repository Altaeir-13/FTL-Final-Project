# AquaClima 2.0 · Ciclo 01

## Retomada em 27/11/2026

O checkout retomou em `51ee976`, com a branch `codex/aquaclima-2.0` limpa e sem upstream. `6390b0f` registrou o baseline, `47bcbf3` congelou o protocolo antes da primeira avaliação de 2025 e `51ee976` integrou a seleção territorial, aquisição e clima. O diff desde `d899f76` tinha 36 arquivos. `web/`, `entrega/` e os arquivos de configuração do estudo histórico conferiam com `d899f76`. A suíte completa nesse ponto teve 248 aprovados. [Baseline e plano](aquaclima-2-execucao.md)

O exame inicial encontrou sete raízes orbitais já consolidadas, sem processo Python ou Node ativo e sem arquivos `.part` ou `.tmp` naquelas raízes. Foram validados 802 registros de arquivo pelos tamanhos e hashes dos ledgers. A reexecução recalculou os índices e comparou as três tabelas em cada raiz sem HTTP. Em Paracatu 2025 e no grupo 02, os três CSVs e o sumário tinham sido produzidos antes da gravação do ledger dos consolidados. Esses dois casos foram reproduzidos com o esquema anterior e as três tabelas conferiram byte a byte. Os resultados receberam um diretório novo `reproduced/`. Nenhum download verificado da execução anterior foi solicitado de novo nos comandos de retomada offline.

| Experimento recuperado | Estado observado antes das novas aquisições |
| --- | --- |
| CHIRPS 2025 | Nove GeoTIFFs novos, 18 requisições, 37.783.104 bytes. Junho a agosto reutilizados. Retomada com zero HTTP. |
| Paracatu 2025 | 12/12 lotes completos. 117/120 tentativas aceitas, 24 cenas, 60/60 pivô-mês, 1.014 requisições e 109.052.376 bytes. Doze recortes reaproveitados. |
| Cinco pivôs adicionais | Cinco lotes completos em julho de 2025. Dez observações aceitas, duas em cada pivô. 501 requisições e 56.013.508 bytes. A seleção independente por grupo produziu itens de tiles distintos. |
| Paracatu 2026 até 26/11 | 11 meses catalogados, três processados. Janeiro ficou abaixo do corte local, julho teve dez observações aceitas e novembro excluiu seis itens PB 05.13 pela mudança da declaração de saturação. 145 requisições e 14.219.913 bytes. |

## Checkpoints após a retomada

- Aquisição sucessiva das coortes de 10, 20 e 30 concluída em uma cena comum, com 10/10, 20/20 e 30/30 aceitos nos respectivos recortes cumulativos. O item `S2C_T23KKA_20250702T132518_L2A`, selecionado por qualidade na amostra histórica, cobre os 30 polígonos. Cada grupo mantém seus próprios checkpoints. Esse mês já havia sido amostrado no piloto. A cena comum de 14/11 concluiu com 29/30 aceitos. O pivô 7033 não cumpriu o corte SCL no recorte fixo. Em Guadalupe, dez de dez foram aceitos na cena independente de 22/07/2024.
- A coorte de dez completou os 12 lotes mensais em cada um dos seis grupos de 2025. O resultado foi 228 observações aceitas de 231 tentativas e 119/120 posições pivô-mês cobertas. Janeiro ficou com 9/10, por ausência de cena que atingisse o corte no grupo do pivô 7036. Os cinco novos grupos conservaram o primeiro julho e as tabelas iniciais em checkpoints por hash. A fila de execução está em `data/aquaclima-2/runs/annual-10.json`.
- Recomputação e consolidação de Paracatu 2025 com CHIRPS em `data/aquaclima-2/sentinel/paracatu-5/2025-12-31/consolidated`. Avaliação executada em `data/aquaclima-2/models/evaluation-2025` depois do commit de congelamento.
- O protocolo de resíduos usou a Ridge climática fora da amostra em 2024. Oito das dez séries pivô–índice passaram os critérios de estabilidade. Em 2025, a camada marcou 15 desvios experimentais, 4 revisões de qualidade, 24 casos sem calibração estável e 77 valores dentro dos intervalos. Quatorze dos 15 desvios recaem fora dos meses do piloto. São registros espectrais, sem rótulos de confirmação em campo.
- O laboratório local tem mapa de quatro temas, filtros, modelos em meses comparáveis, séries, diagnóstico de resíduos, 16 recortes orbitais, exportação CSV e GeoJSON, ficha imprimível e proveniência. A verificação encontrou perda de parâmetros de URL, dois rótulos programáticos e um seletor que transbordava a tela móvel. As correções foram revalidadas em Edge. O limite da bacia foi simplificado em 0,0005° para exibição. As geometrias dos pivôs continuam com seus vértices originais.
- O experimento independente 2026 processou 11/11 lotes até 26/11, com 97/100 observações aceitas, 20 cenas e 49/55 posições pivô-mês. Novembro tem corte parcial e fica fora do cálculo de métricas. A aquisição reaproveitou os catálogos existentes e gravou 91.032.672 bytes HTTP em 830 requisições. O CHIRPS Final de janeiro a outubro acrescentou dez rasters, 42.134.964 bytes e 20 requisições. Novembro permanece com lacuna de chuva mensal. A reprodução Sentinel-2 e CHIRPS de 2026 fez zero HTTP.
- O NASA POWER foi verificado para a coorte 30. Cinco requisições, 6.288 bytes e 240 células-mês de `T2M` de 2022 a 2025. A execução a partir do cache fez zero HTTP. O Streamlit local usa o mesmo pacote, com três fluxos testados por AppTest e dependência isolada.

O commit `77513b4` guarda a retomada e a aquisição da cena comum. O commit `f667169` congelou as regras de resíduos antes da classificação e isolou a máscara de saturação SAFE do processamento PB 05.13 de 2026. O commit `0eaf2d3` reúne as avaliações, os experimentos regionais, a temperatura e os recibos de aquisição. O commit `7b9a867` integra o laboratório, os recortes e a aplicação científica local. A documentação e o pacote ficam no commit `docs(delivery)` seguinte.

## Verificação final

| Verificação | Resultado |
| --- | --- |
| Python | 253 testes aprovados, incluindo máscaras, critérios de qualidade, integridade de checkpoints e prevenção de vazamento |
| JavaScript | 63 testes aprovados, incluindo contratos, filtros, estado e exportação |
| Edge com Playwright | 28 cenários aprovados, com 25 do baseline e 3 do laboratório. Incluiu teclado, viewports de 1440 e 390 px, exportações e estado de erro. |
| Aplicação científica | Três modos verificados por AppTest, com a dependência Streamlit isolada do ambiente do pipeline |
| CI e distribuição | Cinco testes da política de CI aprovados. Verificador conferiu 44 arquivos e quatro assets gerados. SHA-256 da distribuição `3306ef2402333eec5c96bf098c481b332add1591efaa6682ddfa71305b621275`. |
| Entrega offline | ZIP e 87 hashes internos verificados. Edge abriu a cópia extraída, carregou três PNGs do par orbital e exportou o GeoJSON de dez pivôs, com zero requisições externas. |
| Preservação | As árvores `web/data`, `web/regions` e `entrega/aquaclima-ftl-2026` conferem com o baseline. O manifesto público continuou com o SHA-256 anterior. O PR #4 seguia aberto na consulta. |

O carregamento inicial do resumo do laboratório na rede de loopback levou 741 ms em uma amostra desktop e 545 ms em uma amostra com viewport móvel. São medições pontuais de desenvolvimento. Foram inspecionadas as renderizações das cinco páginas do relatório, sete slides FTL e quatro slides Climate Tech. A apresentação editável foi reimportada pelo runtime de geração. A validação móvel usou viewport emulado e permanece pendente em aparelho físico. [Desktop](evidencias/aquaclima-2/capturas/webgis-desktop.png), [móvel](evidencias/aquaclima-2/capturas/webgis-mobile.png).

As mudanças no ciclo abrangem `src/aquaclima/` (seleção, ingestão, modelagem e mapas orbitais), `configs/`, `scripts/`, `tests/`, `web/`, `docs/` e a nova entrega. Para inventariar os arquivos e os commits, execute `git diff --name-status 51ee976..HEAD` e `git log --oneline 51ee976..HEAD` na branch. Os rasters originais e catálogos extensos ficam no cache local. Os instantâneos derivados, métricas e hashes que sustentam a leitura dos resultados estão versionados.

## Estado por fase

| Fase | Estado e evidência |
| --- | --- |
| A | Concluídos a seleção progressiva, o ano 2025 na coorte 10, as duas cenas comuns e Guadalupe-10. Séries multianuais das coortes 20/30 e outras regiões aguardam aquisição. |
| B | CHIRPS Final 2025 e jan–out de 2026, além de T2M de 2022–2025, concluídos. ERA5-Land oficial requer credencial CDS. Outras fontes permanecem avaliadas em ficha. |
| C | NDVI, NDMI, percentis intrapivô, dispersão, validade e SAVI exploratório com máscaras verificadas. EVI, NDRE e NBR aguardam bandas e hipóteses adicionais. |
| D | Avaliações de 2024, 2025 e 2026 concluídas com baselines e ablação. Generalização para áreas inéditas e modelos não lineares dependem das séries multianuais ampliadas. |
| E | Diagnóstico experimental de resíduos implementado e calibrado em 2024. Validação agronômica externa pendente. |
| F | Mapas temáticos, recortes pareados, comparações de datas e heterogeneidade de pixels concluídos. Inferência de agrupamentos territoriais depende de desenho espacial adicional. |
| G e J | Laboratório integrado, controles responsivos, navegação direta, séries, mapa, recortes, resíduos e exportações locais. Duas fichas possuem evidência orbital derivada. |
| H | Aplicação Streamlit complementar com três modos e leitura do contrato do laboratório. |
| I e K | Orçamento, backoff, janela COG, checkpoints, reprodução, integridade e regressão verificadas. Rotina de atualização contínua ainda pendente. |
| L | Relatório, fichas, métricas, contratos e manifestos do ciclo. |
| M | Hipótese de produto, piloto e cuidados regulatórios documentados. Demanda comercial e impactos requerem evidências. |
| N | Material de pesquisa e produto, roteiro e demonstração de contingência em pacote local. |

## Recursos e evidências

| Recorte orbital | Requisições inventariadas | Payload HTTP em bytes |
| --- | ---: | ---: |
| Série anual 2025, coorte 10 | 6.991 | 778.721.683 |
| Cena comum de julho, 30 pivôs | 852 | 98.770.158 |
| Cena comum de novembro, 30 pivôs | 950 | 109.893.891 |
| Guadalupe | 210 | 27.000.832 |
| Experimento PB 05.13, 2026 | 830 | 91.032.672 |

As cinco linhas agrupam ledgers cumulativos, inclusive etapas da sessão anterior, e somam 9.833 requisições e 1.105.419.236 bytes. CHIRPS e temperatura acrescentaram 43 requisições e 79.924.356 bytes. O levantamento de catálogo e primeiro piloto separado de 2026 fica fora desses totais. A fila anual da coorte de dez levou 1.942,7 s, com até dois grupos independentes ativos. O ambiente conta com seis núcleos, 12 threads e 31,9 GiB de RAM. Foram conferidos rasters, XMLs, cenas e índices por SHA-256. A reprodução das duas cenas comuns, coorte anual, Guadalupe e PB 05.13 recompôs as três tabelas de cada raiz sem HTTP. [Comprovante de aquisição](evidencias/aquaclima-2/ciclo01-aquisicao.json), [modelos e parâmetros](evidencias/aquaclima-2/ciclo01-modelos.json), [evidência orbital](evidencias/aquaclima-2/ciclo01-orbital.json).

### Comparação de modelos em meses comuns

A ablação pareia as linhas de treinamento e avaliação. Os valores da tabela são MAE macro por pivô. O corte de 2025 sem junho, julho e agosto preserva o registro de exposição anterior. Em 2026, a referência para persistência veio do mês equivalente de 2025, e todos os parâmetros ajustados permaneceram idênticos aos da avaliação de 2025 (`a1d8a4ed276f530d747edf9c5ef9637cf08bcab75db3430aa2bcc8c6e2d81cf0`).

| Recorte | Pivô-mês por índice | NDVI sem chuva | NDVI com chuva | NDMI sem chuva | NDMI com chuva |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desenvolvimento 2024 | 49 | 0,17510 | 0,16966 | 0,16146 | 0,15236 |
| Avaliação 2025 | 60 | 0,18469 | 0,18696 | 0,15875 | 0,16160 |
| 2025 fora dos meses do piloto | 45 | 0,19434 | 0,19369 | 0,16797 | 0,16816 |
| 2026 até outubro | 45 | 0,25205 | 0,25676 | 0,24745 | 0,24896 |
| 2026 antes da transição PB 05.13 | 35 | 0,30172 | 0,30788 | 0,28580 | 0,28781 |

O ganho observado em 2024 não se repetiu consistentemente. Os cinco pivôs históricos compartilham uma célula meteorológica. A análise fora dos meses do piloto apresenta diferença abaixo de 0,001 em MAE para cada índice e aumento em RMSE com chuva. A avaliação das 4 referências usa uma interseção adicional e reúne somente dois pivôs elegíveis em 2025. Algoritmos mais complexos e generalização espacial aguardam séries adequadas em múltiplas células e anos.

## Continuidade

A próxima etapa de aquisição é a série mensal de 2025 da coorte 20. Ela deve seguir em grupos e depois avançar para 30, mantendo os recortes de cena comum e as séries mensais em raízes próprias. As séries de 2022–2024 da amostra ampliada são o próximo insumo do desenho de validação temporal e espacial. O procedimento atual usa duas filas independentes, checkpoints por mês e orçamento comum de rede por grupo. Os modelos com temperatura, a validação espacial, as análises de agrupamento e a aquisição regular de outras regiões aguardam esse conjunto. A integração ERA5-Land depende de acesso ao CDS. Classificações de manejo ou irrigação dependem de evidência externa de campo. A rotina recorrente de operação e aquisição, o RGB e o teste móvel físico permanecem pendentes para um ciclo seguinte.

## Comandos de retomada

```powershell
$py = '.\.venv\Scripts\python.exe'
$clima = 'data/aquaclima-2.0/chirps/sao-marcos-5'
$cenas = 'data/aquaclima-2/sentinel/paracatu-5/2025-12-31'
$historico = 'web/data/packages/7a072a6e29688039b5b775663262ecf6338b35c41386264e75ee789f93068a4d/monthly.csv'
& $py scripts/acquire_climate_2025.py
& $py -m aquaclima.expansion --cohort paracatu-5 --pivots data/processed/pivots.geojson --through 2025-12-31 --offline
& $py -m aquaclima.expansion --cohort paracatu-5 --pivots data/processed/pivots.geojson --through 2025-12-31 --consolidate-only --precipitation "$clima/precipitation-2025.csv"
& $py -m aquaclima.modeling.experiment_v2 --development $historico --rain "$clima/precipitation.csv" --evaluation "$cenas/consolidated/monthly.csv" --output data/aquaclima-2/models/evaluation-2025
foreach ($size in 10,20,30) {
  & $py scripts/plan_aquaclima2_groups.py --size $size
  if ($LASTEXITCODE) { break }
  & $py scripts/run_aquaclima2_groups.py --size $size --mode common-date --workers 2
  if ($LASTEXITCODE) { break }
}
& $py scripts/run_aquaclima2_groups.py --size 10 --mode annual --workers 2
& $py scripts/run_aquaclima2_groups.py --size 10 --mode annual --offline
& $py scripts/run_aquaclima2_groups.py --size 30 --mode common-date --shared-month 2025-11 --workers 2
& $py scripts/run_aquaclima2_groups.py --size 30 --mode common-date --shared-month 2025-11 --offline
& $py scripts/run_guadalupe_aquaclima2.py --offline
& $py -m aquaclima.reporting.orbital
& $py scripts/export_aquaclima2_lab.py
& $py scripts/prepare_aquaclima2_figures.py
npm.cmd --prefix web run build
npm.cmd --prefix web run verify:dist
```

Para iniciar o próximo lote anual, use `& $py scripts/run_aquaclima2_groups.py --size 20 --mode annual --workers 2`. O progresso fica em `data/aquaclima-2/runs/annual-20.json`. O mesmo comando retoma os lotes pendentes. A opção `--offline` verifica os CSVs contra os caches e grava um recibo separado. Em seguida, `--size 30` aplica o procedimento à próxima coorte.

### Reprodução da avaliação de 2026 e dos resíduos

```powershell
$met25 = 'data/aquaclima-2.0/chirps/2025'
$met26 = 'data/aquaclima-2.0/chirps/2026'
$serie26 = 'data/aquaclima-2.0/chirps/sao-marcos-5-2026'
$orbit26 = 'data/aquaclima-2/sentinel/paracatu-pb513/2026-11-26'
& $py scripts/acquire_climate_2025.py --year 2026
& $py scripts/acquire_power_temperature.py --offline
& $py scripts/build_antecedent_climate.py --pivots data/processed/pivots.geojson --output $serie26 --end 2026-11 --manifest data data/history/chirps.json --manifest data data/raw/chirps/manifest.json --manifest $met25 "$met25/manifest.json" --manifest $met26 "$met26/manifest.json" --precipitation-year 2026
& $py -m aquaclima.expansion --cohort paracatu-pb513 --pivots data/processed/pivots.geojson --through 2026-11-26 --experimental-pb513 --offline
& $py -m aquaclima.expansion --cohort paracatu-pb513 --pivots data/processed/pivots.geojson --through 2026-11-26 --experimental-pb513 --consolidate-only --precipitation "$serie26/precipitation-2026.csv"
& $py -m aquaclima.modeling.experiment_v2 --development $historico --rain "$serie26/precipitation.csv" --evaluation "$orbit26/consolidated/monthly.csv" --preceding-2025 "$cenas/consolidated/monthly.csv" --output data/aquaclima-2/models/evaluation-2026
& $py -m aquaclima.modeling.residuals --calibration data/aquaclima-2/models/development-2024 --evaluation data/aquaclima-2/models/evaluation-2025 --monthly "$cenas/consolidated/monthly.csv" --output data/aquaclima-2/models/residuals-2025
& $py scripts/record_aquaclima2_cycle.py
```

### Aplicações e documentos

O WebGIS de desenvolvimento tem os snapshots versionados e pode ser compilado sem os rasters originais. Com `npm.cmd --prefix web run preview`, abra `http://127.0.0.1:4173/FTL-Final-Project/#laboratorio`. Para o Streamlit opcional, use `uv run --no-sync --with streamlit==1.67.0 streamlit run scripts/streamlit_aquaclima2.py --server.address 127.0.0.1 --browser.gatherUsageStats false`. Após a preparação do cache, inclua `--offline` no comando `uv run` para executá-lo sem rede.

Use o runtime de documentos retornado por `load_workspace_dependencies`. Defina `AQUACLIMA_ARTIFACT_MODULES`, `AQUACLIMA_PRESENTATIONS_SKILL` e `AQUACLIMA_RUNTIME_PYTHON` como no [procedimento de apresentação FTL](apresentacao/README.md). Execute `node scripts/generate_aquaclima2_decks.mjs` com o Node do runtime. Para uma revisão, indique novos diretórios em `AQUACLIMA2_DECK_OUTPUT` e `AQUACLIMA2_DECK_BUILD`. O padrão de renderização é `build/aquaclima-2/decks`. Ajuste o argumento `--renders` quando usar outro destino.

```powershell
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_final_report.py --research-2 --source docs/relatorio-cientifico-aquaclima-2.md --output entrega/aquaclima-2-ciclo01/relatorio-aquaclima-2.pdf --build-dir build/aquaclima-2/pdf
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_ftl_pdf.py --renders build/aquaclima-2/decks/aquaclima-2-ftl --pages 7 --output entrega/aquaclima-2-ciclo01/aquaclima-2-ftl.pdf
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_ftl_pdf.py --renders build/aquaclima-2/decks/aquaclima-2-climate-tech --pages 4 --output entrega/aquaclima-2-ciclo01/aquaclima-2-climate-tech.pdf
& $py scripts/prepare_aquaclima2_delivery.py
```
