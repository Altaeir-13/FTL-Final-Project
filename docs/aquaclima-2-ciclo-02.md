# AquaClima 2.0 · Ciclo 02

## Checkpoint em 27/11/2026

O [ciclo 01](aquaclima-2-ciclo-01.md) foi consolidado em `2d0e2f8` com o ZIP de contingência validado. A segunda etapa começou na mesma branch. O pacote preserva o estado e os resultados daquele ciclo.

| Fase | Estado deste ciclo |
| --- | --- |
| A · Série mensal da coorte 20 | Concluída. O calendário tem 237/240 posições cobertas e 451 observações aceitas. A aquisição aproveitou os seis grupos da coorte 10 com zero HTTP nesses grupos. |
| A · Coorte 30 | Duas cenas comuns verificadas no ciclo 01. A triagem mensal de julho cobriu 30/30 posições com 60 observações aceitas. A série anual permanece pendente. |
| B e D · Sensibilidade à temperatura | Concluída com dois cortes cronológicos, parâmetros e métricas em diretório separado. |
| D e F · Transferência espacial | Concluída para cinco e quinze novos pivôs, em células CHIRPS inéditas. |
| G, H e J · Laboratório e Streamlit | Coorte anual de 20 e comparações científica e espacial integradas. |
| I e K · Retomada e integridade | A aquisição mensal reaproveita XML e janelas verificadas. Os 16 grupos do ano reproduziram as tabelas sem HTTP. A suíte completa chegou a 258 testes Python aprovados. |
| L e N · Documentação e entrega | Adendo científico, evidências reproduzíveis e pacote de demonstração atualizados. |

Os comandos gravam os checkpoints em `data/aquaclima-2/sentinel/`. O recibo incremental `data/aquaclima-2/runs/annual-20.json` indica os grupos previstos e os que já produziram saída. Cada lote mensal completo preserva `batch.json`, os hashes associados e o ledger por grupo. Se uma execução estiver ativa, aguarde a liberação daquela raiz antes de disparar outra para o mesmo grupo.

## Série de 2025 em 20 pivôs

Os 16 grupos processaram janeiro a dezembro. Janeiro teve 17/20 posições com observação. Os outros onze meses tiveram 20/20. Os pivôs ANA 7036, 12913 e 8257 ficaram sem uma observação em janeiro, pois nenhuma das seis cenas da triagem de cada grupo atingiu a validade SCL mínima de 70%. A falta foi preservada nos índices, no mapa e na exportação. Os dados de chuva continuaram disponíveis nas 240 posições, associados às 16 células nativas CHIRPS.

Os dez novos grupos consumiram 11.324 requisições e 1.259.571.869 bytes HTTP. A fila principal concluiu em 2.233 s e a fila de duas raízes independentes para os grupos 15 e 16 levou 561 s, em paralelo. A reprodução offline levou 75,2 s. O Rasterio emitiu um aviso de georreferenciamento durante o processamento concorrente. A inspeção posterior confirmou CRS e transformação geográfica em 1.389 recortes dos grupos novos. Os índices e as três tabelas de todos os grupos conferiram byte a byte na reprodução. [Comprovantes de aquisição e reprodução](evidencias/aquaclima-2/ciclo02-aquisicao.json).

Para julho, os dez grupos adicionais da coorte de 30 fizeram 629 requisições e receberam 67.956.205 bytes HTTP. As 120 janelas novas inspecionadas tinham CRS e transformação espacial. Os 26 grupos com observações em julho reproduziram os dados disponíveis em 45,5 s e zero HTTP. A soma deste ciclo é de 11.953 requisições, cerca de 1,33 GB de corpo HTTP e 23,46 MB reaproveitados por ETag. O CHIRPS de 2025 já tinha os 12 rasters nos manifestos complementares, incluindo os três meses do piloto. Nenhum mês climático foi baixado de novo neste ciclo. [Recibos orbitais](evidencias/aquaclima-2/ciclo02-aquisicao.json), [manifesto CHIRPS da coorte 20](evidencias/aquaclima-2/clima-coortes.json).

## Reaproveitamento de blocos COG

Os ledgers de oito grupos mensais completos continham 6.695 respostas HTTP 206. O cruzamento de URL e intervalo bruto indicou cerca de 101,5 MB de payload potencialmente repetido entre grupos. Esse valor descreve o inventário e depende de a versão do objeto continuar idêntica. O cache compartilhado usa ETag forte verificado por HEAD, URL HTTPS sem credencial, intervalo exato e limite de 256 MiB em memória. O ledger diferencia bytes recebidos por HTTP e bytes reaproveitados. As janelas e os hashes persistentes continuam disponíveis após a finalização do processo.

O teste operacional de julho nos grupos 17 e 18 produziu quatro observações aceitas. Foram 168 requisições, 18.892.695 bytes HTTP e um bloco reaproveitado de 131.072 bytes. Na série anual, a fila dos grupos 15 e 16 reutilizou 97 blocos, 12.713.984 bytes. O commit `343b198` registra a otimização. Os testes sintéticos conferem versões diferentes, descarte ao atingir o limite, identificação forte e exclusão de URLs parametrizadas.

## Protocolo térmico

O arquivo `configs/aquaclima-2-temperature-v1.json` fixa T2M em `M−6`, com a data de decisão nominal no primeiro dia de `M`. Esse intervalo deixa cinco meses completos desde o fim do mês de origem. A NASA descreve latências de dois a cinco meses para a continuidade climática de meteorologia. A defasagem é uma regra retrospectiva. A data da primeira disponibilidade de cada versão mensal continua sem comprovação. [Nota técnica NASA POWER](https://power.larc.nasa.gov/resources/power-one-pager.pdf), [fontes meteorológicas POWER](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/).

As três variantes Ridge usam os mesmos meses completos de treinamento e avaliação. Comparam harmônicos, harmônicos com CHIRPS e harmônicos com CHIRPS e T2M. A padronização se ajusta apenas aos dados de treinamento. A métrica de ganho usa a variante com CHIRPS como referência. Os alvos de 2024 são avaliados com parâmetros de 2022–2023. A análise de 2025 é uma sensibilidade retrospectiva sobre um ano já examinado. O laboratório e o pacote do ciclo 01 continuam com a avaliação original. O commit `f5e2b40` congelou o protocolo antes de rodar este experimento. O commit `f2b488d` incluiu o reaproveitamento de janelas entre estratégias e a atualização concorrente de recibos por grupo.

| Avaliação | Índice | Posições avaliadas | MAE harmônico | MAE com CHIRPS | MAE com CHIRPS e T2M |
| --- | --- | ---: | ---: | ---: | ---: |
| 2024 | NDVI | 49 | 0,17686 | 0,17135 | 0,19171 |
| 2024 | NDMI | 49 | 0,16274 | 0,15314 | 0,17267 |
| 2025 | NDVI | 60 | 0,18592 | 0,18809 | 0,18894 |
| 2025 | NDMI | 60 | 0,16048 | 0,16344 | 0,16075 |
| 2025 fora dos meses do piloto | NDVI | 45 | 0,19530 | 0,19467 | 0,19759 |
| 2025 fora dos meses do piloto | NDMI | 45 | 0,16991 | 0,17041 | 0,16974 |

Os cinco pivôs avaliados compartilham uma célula POWER. Em 2025, o ganho em NDMI foi de 0,00269 em MAE frente ao modelo com chuva. Nos meses fora do piloto, o ganho foi de 0,00067, e o MAE de NDVI aumentou 0,00292. A degradação em ambos os índices em 2024 e os resultados distintos por índice em 2025 não sustentam acrescentar T2M ao modelo de referência. A defasagem e a escala da grade limitam a hipótese térmica testada. O estudo com T2M reutilizou o cache verificado, com zero HTTP. A reexecução do protocolo original de 2025 em outro diretório reproduziu o relatório byte a byte, com SHA-256 `91e312634f2f0e10a2e8e454c8051376ea501dcac6fb3b6351e5cd4d17eecb02`. [Métricas, parâmetros e hashes](evidencias/aquaclima-2/ciclo02-temperatura.json).

## Protocolo de transferência

O experimento `sao-marcos-spatial-transfer-v1` ajusta modelos em 2022–2024 sobre medianas dos pivôs históricos por mês e célula CHIRPS. Cada mês de ajuste requer no mínimo três medidas espectrais aceitas e precipitação defasada completa. Cinco pivôs que compartilham a mesma informação climática contam como uma unidade mensal. A avaliação usa exclusivamente os pivôs adicionais e suas células inéditas em 2025. Mediana sazonal e variantes Ridge são comparadas sobre a interseção de meses observados. O relatório registra o alcance das variáveis de chuva, os meses elegíveis por pivô, a dispersão do MAE e os parâmetros ajustados.

A comparação é retrospectiva. Os conjuntos da coorte 10 já foram processados e seus mapas explorados. O desenho muda o ano, a localização e as células simultaneamente. Há uma única célula de treinamento, portanto eventuais ganhos correspondem a este recorte e não isolam o efeito de cada mudança. A geometria ANA e os critérios de qualidade de cada grupo seguem o plano e os recibos de aquisição.

O treinamento teve 26 posições mensais na célula histórica. Dos 59 meses com previsão climática e observação aceitas em cada índice, 58 ficam dentro dos intervalos dos dois preditores CHIRPS. A comparação das três referências usa 50 posições por índice e cinco pivôs novos, pois a mediana sazonal exige dois anos observados no mês correspondente. Em todos os meses comuns, a Ridge harmônica teve menor MAE nos dois índices. [Métricas e parâmetros](evidencias/aquaclima-2/ciclo02-transferencia.json).

| Recorte | Índice | Posições comuns | MAE da mediana sazonal | MAE Ridge harmônica | MAE Ridge com chuva |
| --- | --- | ---: | ---: | ---: | ---: |
| 2025 | NDVI | 50 | 0,25332 | 0,24494 | 0,27691 |
| 2025 | NDMI | 50 | 0,22616 | 0,22248 | 0,24537 |
| 2025 fora dos meses do piloto | NDVI | 35 | 0,26095 | 0,25869 | 0,29536 |
| 2025 fora dos meses do piloto | NDMI | 35 | 0,24811 | 0,24186 | 0,27206 |

A segunda avaliação ampliou o teste para quinze pivôs em quinze células inéditas. Reproduziu byte a byte os parâmetros ajustados na primeira, SHA-256 `e0adb79e5936b04afb614ccc76de42073086a73f07edfb4bc5be5990946a87b0`. Dos 177 meses com observação e previsão climática, 173 estão no intervalo dos preditores de treinamento. Os três métodos têm 150 meses-pivô em comum por índice.

| Recorte da transferência ampliada | Índice | Posições comuns | MAE da mediana sazonal | MAE Ridge harmônica | MAE Ridge com chuva |
| --- | --- | ---: | ---: | ---: | ---: |
| 2025 | NDVI | 150 | 0,26540 | 0,25324 | 0,28305 |
| 2025 | NDMI | 150 | 0,23508 | 0,22582 | 0,24511 |
| 2025 fora dos meses do piloto | NDVI | 105 | 0,25588 | 0,25267 | 0,28659 |
| 2025 fora dos meses do piloto | NDMI | 105 | 0,22510 | 0,21881 | 0,24341 |

Os commits `54bf1d7` e `12ac629` registram a consolidação verificada e o protocolo de transferência antes das métricas. O commit `9e7a98b` guarda a primeira parte das evidências do ciclo. As duas comparações ficam acessíveis no laboratório pelo painel **Temperatura e transferência entre pivôs**. Ele acompanha o índice e o corte de meses do seletor da avaliação. As tabelas de transferência usam as observações consolidadas locais e a série CHIRPS do ciclo 01, com zero HTTP.

O teste local do Streamlit verificou três conjuntos e a seleção anual de 20. A primeira tentativa usou o cache padrão do `uv`, que não continha o pacote. O cache `.uv-cache` do projeto forneceu Streamlit 1.67.0 e permitiu executar os testes com `--offline`. [Captura do painel](evidencias/aquaclima-2/capturas/modelos-ciclo02.png).

## Verificação e entrega

Passaram 258 testes Python, 64 testes JavaScript e 30 cenários de navegador Edge. Os cinco testes de política de CI do ciclo 01 também passaram. O WebGIS compilado contém 44 arquivos e quatro assets, SHA-256 `2fa8759c8a694adc975783e8fc0f88b7d29481df07d7d66cbad659b349af74e7`. A inspeção do mapa de janeiro confirmou a lacuna de ANA 12913 em desktop. O teste de navegador verificou a exportação dos 20 polígonos, valores vazios nas lacunas e restauração dos filtros. A avaliação em dispositivos móveis usou viewport emulado. [Captura da série de 20](evidencias/aquaclima-2/capturas/serie-anual-20.png).

O commit `c584761` integra a série verificada, os painéis de sensibilidade, o mapa e a aplicação local. O commit final `docs(delivery)` registra este relatório, o adendo e a edição offline do ciclo 02. Os arquivos modificados desde a retomada podem ser inventariados por `git diff --name-status 51ee976..HEAD`, e os commits por `git log --oneline 51ee976..HEAD`. Os scripts de experimento, aquisição e montagem ficam em `src/aquaclima/` e `scripts/`. Os instantâneos derivados ficam em `web/lab/` e `docs/evidencias/aquaclima-2/`. Os caches brutos ficam no workspace local.

O adendo científico foi conferido em uma página A4, com 36 blocos de texto pesquisável, duas tabelas e cinco referências internas presentes no ZIP. O pacote inclui o WebGIS atual e os materiais editáveis e em PDF do ciclo 01. A cópia extraída abriu no Edge com zero requisições externas, apresentou a lacuna de janeiro, exportou 20 geometrias e exibiu as avaliações e os recortes orbitais. O ZIP contém 95 arquivos inventariados por SHA-256 e o próprio inventário. O SHA-256 do ZIP fica no arquivo adjacente com extensão `.sha256`. [Fonte do adendo](aquaclima-2-adendo.md).

O manifesto publicado voltou a conferir byte a byte com o baseline. A referência remota `main` apontava para `ad107d0c29c63ad9eb9f91a5970d96906676e3df`, e o PR #4 permanecia aberto. As aquisições do ciclo terminaram. A inspeção não encontrou arquivos `.part` ou `.tmp` nas raízes orbitais e CHIRPS. Os marcadores persistentes do bloqueio de escrita ficam nas raízes. [Aplicação pública 1.1.0](https://altaeir-13.github.io/FTL-Final-Project/), [PR #4](https://github.com/Altaeir-13/FTL-Final-Project/pull/4).

## Próxima aquisição

Faltam os outros onze meses dos dez grupos novos da coorte 30, a extensão de 2022–2024 e a validação espacial com várias células de treinamento. Guadalupe permanece com uma cena validada nos dez pivôs da sua coorte. Caxias segue sem observações processadas. As hipóteses com modelos não lineares, novos sensores, atualização operacional e confirmação de campo estão no [plano de execução original](aquaclima-2-execucao.md) e nos [limites do ciclo 01](aquaclima-2-ciclo-01.md).

## Retomada

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py scripts/plan_aquaclima2_groups.py --size 20
& $py scripts/run_aquaclima2_groups.py --size 20 --mode annual --workers 2
& $py scripts/run_aquaclima2_groups.py --size 20 --mode annual --offline
& $py scripts/assemble_aquaclima2_cohort.py --size 20
& $py scripts/run_aquaclima2_groups.py --size 30 --mode annual --month 2025-07 --offline
```

Para iniciar os meses pendentes, execute `& $py scripts/run_aquaclima2_groups.py --size 30 --mode annual --workers 2`. O comando verifica os grupos e meses concluídos antes de buscar dados. Os resultados seguem em `data/aquaclima-2/runs/annual-30.json`.

Para a sensibilidade térmica, execute a partir da raiz com os caches do ciclo 01.

```powershell
$historico = 'web/data/packages/7a072a6e29688039b5b775663262ecf6338b35c41386264e75ee789f93068a4d/monthly.csv'
$chuva = 'data/aquaclima-2.0/chirps/sao-marcos-5/precipitation.csv'
$temperatura = 'data/aquaclima-2.0/temperature/power-2022-2025'
$avaliacao = 'data/aquaclima-2/sentinel/paracatu-5/2025-12-31/consolidated/monthly.csv'
& $py -m aquaclima.modeling.temperature_experiment --development $historico --rain $chuva --temperature $temperatura --output data/aquaclima-2/models/temperature-2024
& $py -m aquaclima.modeling.temperature_experiment --development $historico --rain $chuva --temperature $temperatura --evaluation $avaliacao --output data/aquaclima-2/models/temperature-2025
& $py scripts/record_aquaclima2_cycle.py --cycle 2
```

Para reproduzir o primeiro recorte de transferência e conferir os hashes das tabelas.

```powershell
& $py scripts/assemble_aquaclima2_cohort.py --size 10
& $py -m aquaclima.modeling.spatial_transfer --development $historico --cohort data/aquaclima-2/consolidated/annual-10 --rain data/aquaclima-2.0/chirps/sao-marcos-10/precipitation.csv --output data/aquaclima-2/models/spatial-transfer-10
& $py -m aquaclima.modeling.spatial_transfer --development $historico --cohort data/aquaclima-2/consolidated/annual-20 --rain data/aquaclima-2.0/chirps/sao-marcos-20/precipitation.csv --output data/aquaclima-2/models/spatial-transfer-20
& $py scripts/record_aquaclima2_cycle.py --cycle 2
& $py scripts/export_aquaclima2_lab.py --with-sensitivity --annual-size 20
npm.cmd --prefix web run build
npm.cmd --prefix web run verify:dist
```

O Streamlit usa o instantâneo verificado do WebGIS. Com o cache de dependências disponível, execute `uv --cache-dir .uv-cache run --offline --no-sync --with streamlit==1.67.0 streamlit run scripts/streamlit_aquaclima2.py --server.address 127.0.0.1 --browser.gatherUsageStats false`.

O runtime de documentos segue o [procedimento de apresentação FTL](apresentacao/README.md). Gere o adendo e o ZIP a partir da raiz, depois da compilação estática verificada.

```powershell
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_final_report.py --research-2 --relative-link-prefix docs/ --source docs/aquaclima-2-adendo.md --output entrega/aquaclima-2-ciclo02/adendo-cientifico.pdf --build-dir build/aquaclima-2/adendo-final
& $py scripts/prepare_aquaclima2_delivery.py --cycle 2
```
