# AquaClima 2.0 · Ciclo 04

## Checkpoint de retomada

Checkout inicial limpo em `codex/aquaclima-2.0`, commit `65fb5df`. A `main` remota servia `ad107d0c29c63ad9eb9f91a5970d96906676e3df`. O manifesto servido pela versão pública 1.1.0 conferiu com o SHA-256 registrado no Ciclo 03. O pacote offline do Ciclo 03 passou a leitura de CRC e a conferência de 151 arquivos contra o inventário SHA-256. Os 33 itens do manifesto científico portátil conferiram localmente.

São Marcos iniciou com 30 pivôs, 1.090 posições observadas de 1.440, 2.011 pares pivô–cena e 352 posições em 2025. Julho e outubro de 2026 somam 60 posições. O manifesto histórico aponta o SHA-256 `207c073b20c55e3243be947f5965e2b2ca155534ad6b5f549471165ac1040773` para `monthly.csv`. [Ciclo 03](aquaclima-2-ciclo-03.md).

O registro prospectivo de dezembro tem 60 estimativas emitidas em 27/11/2026 às 23h38, horário de Brasília, com zero observações do alvo. Conferidos o relatório (`55e1622c67efdbc3ad0e383a175055e8eef87b67b8128c13bef60d27f1c99b6d`) e as estimativas (`3a9832c4c6016b14563f8292383b6e05d8620aed6e66e291ce335da67b08854f`). O emissor valida o relatório e a tabela existentes sob bloqueio e retorna a referência existente. A inspeção deste ciclo foi somente leitura.

O ambiente disponibilizava Ryzen 5 5600 com 6 núcleos e 12 threads, ambiente Python local e 19,49 GiB livres. Inspeção inicial sem aquisições do projeto em andamento ou arquivos `.part` nas raízes de dados. O acesso às fontes é feito sob limites de requisições, tráfego e armazenamento por execução.

| Frente | Estado inicial | Registro de execução |
| --- | --- | --- |
| Recuperação de 2022 | Lote em execução. Março concluiu as cinco posições-alvo. A ponte de 20/03 conferiu 56.082 DN em ANA 7036 e ANA 9955, além do teste anterior em ANA 12910. | `data/aquaclima-2/cycle04/recovery-2022/` |
| Guadalupe | Aquisição 2025 lançada para a coorte territorial de 10 pivôs, com retomada por lote C1. | `data/aquaclima-2/sentinel/cycle04-guadalupe-10/2025-12-31/` |
| Modelagem e resíduos | Controle sobre a base do Ciclo 03 produziu 102 métricas agregadas. A auditoria inicial confirmou 704 posições-índice pontuadas e 678 elegíveis para comparar resíduos. | `data/aquaclima-2/cycle04/validation-before/` e `anomaly-checkpoint/` |
| Observatório de 2026 | Aquisição em andamento em três trabalhadores, com julho e outubro referenciados no acervo do Ciclo 03. | `data/aquaclima-2/cycle04/observatory/` |
| Sentinel-1 | Cinco passagens Sentinel-1C, órbita relativa 126 descendente. 25 pares pivô–cena com VV/VH válidos, 20 pareados com Sentinel-2 a até quatro dias. | `data/aquaclima-2/cycle04/sentinel1/` |

Consulte processos e o log antes de relançar Guadalupe. Cada mês concluído é validado e reutilizado pelo fluxo.

```powershell
Get-Content .local-review/cycle04/guadalupe-2025.log -Tail 20
.\.venv\Scripts\python.exe -m aquaclima.expansion --cohort cycle04-guadalupe-10 --pivots docs/evidencias/aquaclima-2/territorio/guadalupe-v1/cohort-10.geojson --through 2025-12-31 --precipitation data/aquaclima-2.0/chirps/guadalupe-10/precipitation-2025.csv
```

A recuperação usa o tile `23KKA`, presente nas 155 posições-alvo, e PB 05.10. O catálogo verificado é deduplicado por evento de aquisição. Cada produto passa pelo XML SAFE e pela verificação de bandas, tipo, resolução, máscaras, escala e offsets. Cada pivô recebe triagem SCL própria, até duas cenas e fração mínima de 70% na estatística espectral conjunta. Posições anteriormente observadas são vetadas na consolidação. A ponte compara janelas do mesmo SAFE entre os dois provedores e seus resultados se restringem às janelas conferidas. [Sentinel-2 L2A no Planetary Computer](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a), [Earth Search C1](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md).

```powershell
Get-Content .local-review/cycle04/recovery-2022.log -Tail 20
.\.venv\Scripts\python.exe scripts/recover_aquaclima4_2022.py --workers 2
.\.venv\Scripts\python.exe scripts/recover_aquaclima4_2022.py --offline --workers 2
.\.venv\Scripts\python.exe scripts/pilot_aquaclima4_sentinel1.py --offline
.\.venv\Scripts\python.exe scripts/run_aquaclima2_groups.py --observatory --size 30 --mode annual --year 2026 --through 2026-11-26 --workers 3 --month 2026-01 --month 2026-02 --month 2026-03 --month 2026-04 --month 2026-05 --month 2026-06 --month 2026-08 --month 2026-09 --month 2026-11
```

O piloto de radar agrega mediana e IQR de gamma zero em dB no interior da mesma geometria ANA, com máscara conjunta VV e VH. O produto RTC via Planetary Computer é derivado de GRD, com correção radiométrica de terreno, espaçamento de 10 m e resolução nominal de aproximadamente 20 × 22 m. A unidade de entrada é potência linear. Valores não positivos ou inválidos ficam fora da transformação `10 log₁₀`. O cotejo é por pivô e data próxima. Sem camada local de incidência, não há fusão pixel a pixel. A variabilidade inclui speckle, estrutura da vegetação e fatores de aquisição. [Coleção STAC Sentinel-1 RTC](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc).

## Checkpoint de integração

- `1795cb2` registrou os scripts de aquisição e validação. Os originais do Ciclo 03 seguem no commit `65fb5df` e no pacote verificado.
- Guadalupe concluiu os 12 lotes de 2025. São 111/120 posições, cinco células CHIRPS e 198 pares pivô–cena. A primeira execução recebeu uma tabela CHIRPS de 48 meses e parou na consolidação. A retomada usou a tabela de 12 meses e manteve os lotes já aceitos. A repetição offline confirmou as três tabelas sem HTTP.
- Março, abril, maio, julho e agosto de 2022 têm recibos completos. A ponte adicional inspecionou quatro datas. Nenhum SAFE adicional era idêntico entre os provedores. O teste diagnóstico sobre duas edições do Sentinel-2B de 15/12/2023 encontrou 15.868 DN distintos. A aquisição usa a ponte principal e validações por produto SAFE. Essa diferença impede transportar a equivalência entre edições pela data ou pelo baseline sozinho.
- ANA 8087 acrescentou dez imagens verificadas de duas datas de 2026. A máscara conjunta conserva 53,08 ha comparáveis. A reprodução em cache recompôs os dez PNGs e o manifesto.
- A primeira edição integrada usa um checkpoint intermediário. O painel carrega resultados, imagens e inventários sob demanda, permite escolher protocolos e níveis de agregação e exporta fichas. A primeira execução Edge expôs um rótulo exato ausente e a perda da seleção de um pivô ao abrir um recorte menor. Ambos foram corrigidos. Os dois cenários Edge específicos e os 67 testes JavaScript passaram.
- Uma regressão da ordem de validação na reavaliação de 2025 foi detectada na suíte Python. O contrato voltou a recusar o calendário pendente antes de consultar características meteorológicas. A suíte integral deve ser reexecutada após a correção.

### Próxima ação neste checkpoint

Conferir a conclusão de setembro e outubro de 2022 e dos grupos de 2026. Usar o SHA-256 da edição consolidada para repetir os experimentos, a transferência, as anomalias, o observatório, a interface e a candidata offline. Os recortes mais pesados só são repetidos em modo offline para validar integridade e reprodutibilidade.

[Roteiro da demonstração](aquaclima-2-ciclo-04-demo.md) · [Fichas de dados e modelos](aquaclima-2-ciclo-04-fontes.md).

## Reprodução local da análise e da candidata

O ambiente usa o Python do projeto e caches verificados. A comparação de árvores usa scikit-learn 1.7.2 em um ambiente `uv` isolado e com duas threads configuradas, sem mudança no lockfile. Para o primeiro preparo da dependência em um ambiente novo, execute `uv --cache-dir .uv-cache run --no-sync --with scikit-learn==1.7.2 python -c "import sklearn"`. A reprodução abaixo usa o cache e não consulta o catálogo.

```powershell
.\.venv\Scripts\python.exe scripts/recover_aquaclima4_2022.py --offline --workers 2
.\.venv\Scripts\python.exe scripts/recover_aquaclima4_2022.py --additional-bridge --offline
.\.venv\Scripts\python.exe scripts/render_aquaclima4_orbital.py --offline
.\.venv\Scripts\python.exe scripts/pilot_aquaclima4_sentinel1.py --offline
.\scripts\reproduce_aquaclima4_science.ps1 -ExportLab
npm.cmd --prefix web run build
```

O estudo de 2026 registra a data de aquisição, o horário de publicação declarado no item quando informado, a consulta em que o item foi encontrado e o recibo local de processamento. A execução mensal é retrospectiva. Para um agendamento Windows local, configure `pwsh.exe` com diretório de trabalho igual ao checkout e parâmetros `-NoProfile -File` apontando para um script local que contenha a linha `run_aquaclima2_groups.py --observatory` acima, seguido de `snapshot_aquaclima4_observatory.py`. Os parâmetros de meses e corte devem corresponder à edição demonstrada. A política de bloqueio impede gravações concorrentes no mesmo grupo e os recibos verificados permitem recomeçar uma execução interrompida. A tarefa agendada permanece desativada neste ciclo. Uma edição com outro corte exige novo inventário e checagem de versões e disponibilidade dos meses de interesse.

Os procedimentos de apresentação partem do contrato local do WebGIS já verificado. A configuração do runtime é a descrita no [procedimento FTL](apresentacao/README.md).

```powershell
$stamp = [guid]::NewGuid().ToString('N')
$env:AQUACLIMA2_DECK_BUILD = "build/aquaclima-2/ciclo04-slides-$stamp"
$env:AQUACLIMA2_DECK_OUTPUT = "$env:AQUACLIMA2_DECK_BUILD/verified"
node scripts/generate_aquaclima2_decks.mjs --cycle-04
Copy-Item -LiteralPath "$env:AQUACLIMA2_DECK_OUTPUT/aquaclima-ciclo-04.pptx" -Destination 'entrega/aquaclima-2-ciclo04/aquaclima-ciclo-04.pptx' -Force
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_ftl_pdf.py --renders "$env:AQUACLIMA2_DECK_BUILD/aquaclima-ciclo-04" --pages 7 --output entrega/aquaclima-2-ciclo04/aquaclima-ciclo-04.pdf
& $env:AQUACLIMA_RUNTIME_PYTHON scripts/export_final_report.py --research-2 --research-date 2026-11-28 --research-scope 'Observatório experimental | Ciclo 04' --relative-link-prefix docs/ --source docs/aquaclima-2-adendo-ciclo-04.md --output entrega/aquaclima-2-ciclo04/relatorio-ciclo-04.pdf --build-dir build/aquaclima-2/ciclo04-relatorio
.\.venv\Scripts\python.exe scripts/prepare_aquaclima2_delivery.py --cycle 4
```

## Consolidação científica de 28/11/2026

O checkout da retomada estava em `6315010`, após `1795cb2`. Setembro, outubro e os 25 grupos adicionais de 2026 já tinham encerrado com recibos completos e sem processos ativos. As raízes verificadas estavam sem arquivos `.part` ou `.tmp`. Os hashes do ZIP do Ciclo 03, da emissão de dezembro e do manifesto publicado conferiram. O acesso à `main` remota foi somente leitura e retornou `ad107d0c29c63ad9eb9f91a5970d96906676e3df`.

| Medida | Antes | Ciclo 04 |
| --- | ---: | ---: |
| Posições observadas em 2022 | 71/360 | 226/360 |
| Posições observadas em 2022–2025 | 1.090/1.440 | 1.245/1.440 |
| Pares pivô–cena no histórico | 2.011 | 2.297 |
| Posições observadas nos recortes de 2026 | 60 | 316/330 no novo calendário |

As 155 chaves novas foram recuperadas nos sete lotes do Planetary Computer. Cada chave é única. A leitura literal das 1.090 linhas anteriormente aceitas confirmou todos os campos iguais entre o snapshot-base e a edição consolidada. Das 134 lacunas restantes de 2022, 100 vieram de catálogo C1 vazio, nove de triagem local e 25 do acervo congelado. A inspeção offline dos footprints encontrou PB 04.00 nas 134 chaves e PB 03.00 em 30 delas. São interseções de catálogo que ainda exigem auditoria radiométrica e triagem. A contagem de IDs de produtos no manifesto distingue edições e provedores.

Para ANA 7036, as duas edições Sentinel-2B de 15/12/2023 têm identidade de aquisição e baseline iguais e geração SAFE em dias distintos. Após escala, offset e máscaras de cada SAFE, a diferença de medianas foi −0,000434 em NDVI e −0,000320 em NDMI. A comparação não localiza a etapa interna responsável pela discrepância. O mesmo SAFE de março, comparado em ANA 7036 e 9955, reproduziu 56.082 DN. Os dois testes cobrem perguntas diferentes sobre identidade do produto e estabilidade das edições. [Impacto após correção](evidencias/aquaclima-2/ciclo04/radiometric-impact.json) · [Cobertura e lacunas](evidencias/aquaclima-2/ciclo04/coverage-sources-and-gaps.json).

O observatório registra 610 pares pivô–cena aceitos, 19 posições em janeiro, 30 em cada mês de fevereiro a outubro e 27 no recorte parcial de novembro. A última observação aceita é de 16/11. CHIRPS Final cobre janeiro a outubro. O recorte de 2026 usa o corte de 26/11 para data de observação. Os recibos conservam a consulta efetiva, feita durante os lotes, sem inferir disponibilidade operacional a partir do corte. Dezembro foi conferido somente pela referência emitida.

O modelo com temperatura teve o menor MAE no contraste de sete modelos do replay de 2025 em ambos os índices. A Ridge com chuva teve MAE maior que a harmônica nesse recorte e menor em Guadalupe. Em 2024, Histogram Gradient Boosting obteve o menor MAE NDVI e Random Forest o menor MAE NDMI no contraste temporal de sete modelos. As posições comuns são 321 no contraste de 2024 e 352 no de 2025 por índice. A mudança de ordenação desaconselha uma conclusão geral de superioridade. Guadalupe conserva a transferência direta com dez geometrias elegíveis da seleção ANA e cinco células. Recalibração e treinamento multirregional continuam pendentes por falta de séries regionais independentes adequadas ao protocolo. O inventário territorial validado cobre dez pivôs no recorte atual. [Modelos e resultados](aquaclima-2-adendo-ciclo-04.md) · [Guadalupe](evidencias/aquaclima-2/ciclo04/guadalupe.json).

A auditoria de resíduos do Ciclo 03 preserva seis sinalizações harmônicas, sete com chuva e três comuns, em 678 posições-índice. A recuperação resulta em 690 posições-índice comparáveis, sete sinalizações harmônicas, cinco com chuva e duas em comum. O painel investiga as chaves de ANA 12957 em agosto de 2025 no NDVI, concordante, e ANA 16708 em maio de 2025 no NDVI, exclusiva da harmônica. A camada apresenta limites, magnitude, meses de calibração, persistência, qualidade, cena e CHIRPS quando disponíveis. O par orbital específico da demonstração usa ANA 8087 e datas de 2026. O piloto radar do mesmo pivô usa outra janela, de 2025, identificada na interface. [Suporte, sensibilidade e chaves](evidencias/aquaclima-2/ciclo04/anomalies.json).

Os ledgers registraram 33.757 requisições e 3.788.178.754 bytes de payload cumulativo nas frentes de recuperação, Guadalupe, observatório, radar e RGB. Foram usadas duas execuções mensais concorrentes na recuperação e três trabalhadores no observatório, com janelas limitadas. Os recibos distinguem tráfego acumulado e novas execuções offline. A reprodução dos 155 lotes recuperados e dos 25 grupos de 2026 validou os checksums das tabelas calculadas. Guadalupe, radar e o par de ANA 8087 também foram recalculados sem acesso às fontes. [Consumo medido](evidencias/aquaclima-2/ciclo04/resources.json).

```powershell
.\.venv\Scripts\python.exe scripts/recover_aquaclima4_2022.py --corrected-editions
.\.venv\Scripts\python.exe scripts/run_aquaclima2_groups.py --observatory --size 30 --mode annual --year 2026 --through 2026-11-26 --workers 3 --offline --month 2026-01 --month 2026-02 --month 2026-03 --month 2026-04 --month 2026-05 --month 2026-06 --month 2026-08 --month 2026-09 --month 2026-11
```

## Verificação da candidata local

A suíte registrou 273 testes Python e 67 JavaScript aprovados. O Edge aprovou os 35 cenários do checkout. A revisão seguinte do painel concentrou o cabeçalho no pivô aberto e exercitou os casos concordante e discordante em três testes de regressão. Foram conferidos carregamento sob demanda, teclado, movimento reduzido, foco, contraste dos textos, viewport de 390 px, controle deslizante, CSV e ficha HTML. As imagens são capturas do navegador local em desktop e viewport móvel emulado. [Investigação no desktop](evidencias/aquaclima-2/ciclo04/edge-investigacao.png) · [Centro orbital no móvel](evidencias/aquaclima-2/ciclo04/edge-mobile-orbital.png).

O relatório tem cinco páginas com texto selecionável. A apresentação contém sete slides, texto e duas tabelas editáveis, validados estruturalmente e renderizados. O PDF da apresentação reproduz os slides como contingência visual. O ZIP inclui os dois aplicativos, tabela e imagens derivadas, ciência em `science/`, configurações, relatórios e manifestos. A verificação pós-empacotamento fica no recibo externo `entrega/aquaclima-2-ciclo04-verificacao.json` ao lado do checksum do ZIP.

A primeira extração passou os checksums e 34 de 35 cenários Edge. O servidor offline retornou `Failed to fetch` em uma das imagens de Guadalupe, embora os arquivos estivessem íntegros e o mesmo cenário passasse no servidor de desenvolvimento. O servidor da candidata passou a usar conexões HTTP/1.1 persistentes e uma fila de até 64 conexões. A verificação do ZIP revisado executa o mesmo launcher e um proxy local de descarte para bloquear a rede externa e deixar o loopback acessível.
