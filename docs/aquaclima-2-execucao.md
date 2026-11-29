# AquaClima 2.0 · Execução e retomada

## Baseline verificado em 26/11/2026

A branch local `codex/aquaclima-2.0` parte de `d899f76f3a652a5e4f4e683ecc847e63a0e47ca4`, ponta da branch de entrega FTL. A árvore inicial estava limpa. As seis branches locais com referência remota correspondiam às respectivas pontas publicadas. `main` local, `main` remota e o deploy mais recente do ambiente `github-pages` apontavam para `ad107d0c29c63ad9eb9f91a5970d96906676e3df`. O [PR #4](https://github.com/Altaeir-13/FTL-Final-Project/pull/4) estava aberto e o deploy consultado tinha ID `7850942352`.

O WebGIS 1.1.0 compilou com o mesmo digest da auditoria, `30c96116b9f84daa8dfee0fe4fa3dbd4a7457d2895524d423e56c44f89f8ba3f`. A leitura HTTPS de `data/manifest.json` no Pages retornou 200 e SHA-256 `69fb2f8083daaf2cc8bcb4b062bb922d36b40ea849468b778d3397aae1ae49b8`, igual ao arquivo versionado. A versão de contrato é 1.0.0. O verificador da entrega conferiu 27 arquivos. O ZIP oficial tem SHA-256 `053eb47265998dbf8a6100619bb5f8a5141ce2e15fe880c47686109d51a60551`. [Aplicação pública](https://altaeir-13.github.io/FTL-Final-Project/)

| Artefato | Identidade inicial |
| --- | --- |
| Pacote Paracatu | `7a072a6e29688039b5b775663262ecf6338b35c41386264e75ee789f93068a4d` |
| Pacote Guadalupe | `8d7a54f09174e5890f8a8babf153df855699c727d639b7868a94a658a7495131` |
| Catálogo regional | `afda1abd42ddc472c83db3f6b3953f18e86b19dea954200731f7fb4e70b7384b` |
| CSV local do piloto de 2025 | `663e37b8e5eda40922d199bb478ff153516779bba92bb20b57f0fd994de963c5` |

O checkout usa Windows/PowerShell, Ryzen 5 5600 (6 núcleos, 12 threads), 31,9 GiB de RAM visíveis, dos quais 10,1 GiB livres na leitura inicial, e 31,9 GiB livres em `E:`. Python 3.12.13 está em `.venv`, com Node 24.16.0 e dependências frontend presentes. DNS de rede e inicialização de navegador/loopback requereram execução fora do sandbox. A primeira execução de `pytest` no sandbox encontrou erros de permissões em testes com temporários. Com acesso ao host, passaram 216 testes Python em 18,74 s, 60 testes JS em 5,72 s, 5 da política de CI e 25 cenários Edge em 38,9 s.

O cache local inclui inventário ANA da bacia, recortes C1, catálogos e inventários históricos, recuperação Planetary Computer de 2022, CHIRPS regional/global, piloto de 2025 e estudo Guadalupe. Os hashes públicos e os resultados homologados são referências. Os experimentos 2.0 escrevem em diretórios próprios. As consultas passam por orçamentos e registram requisições no ledger local. As aquisições podem avançar em paralelo quando cada processo possui raiz independente.

## Ordem de execução

| Fase | Marco deste ciclo | Dependência para avançar |
| --- | --- | --- |
| A | Inventário, seleção territorial, cobertura, lotes 2025 e catálogo 2026 | Janelas compactas e consistência radiométrica por produto |
| B | CHIRPS de 2025 e teste de disponibilidade de fontes | Compatibilidade temporal, licença e dados oficiais de temperatura |
| C | Reutilização do contrato espectral e das máscaras do baseline | Bandas extras com calibração e comparação em amostras comuns |
| D | Protocolo fixo para os cinco pivôs históricos. Desenvolvimento em 2024, avaliação retrospectiva em 2025 | Tabela de cenas e cobertura auditadas com saídas isoladas |
| E | Resíduos por pivô e mês disponíveis via protocolo D | Calibração fora da amostra com quantidade suficiente de meses independentes |
| F | Geometrias, células meteorológicas e limites de janela reproduzíveis | Amostras equivalentes e evidências pixel a pixel |
| G, H e J | Verificação do WebGIS 1.1.0 | Contratos experimentais e evidência em quantidade suficiente para integrar uma interface |
| I e K | Bloqueio de escrita por raiz, retomada e verificação de contrato | Medição de desempenho representativa e expansão das verificações para funções futuras |
| L | Registros de ciclo, disponibilidade, protocolos e proveniência | Resultados consolidados para relatório de pesquisa |
| M e N | Pacote FTL original conferido | Evidências novas para formulários de validação, materiais atualizados e pacote 2.0 |

## Retomada

Execute os comandos na raiz. O Python abaixo é o ambiente bloqueado pelo `uv.lock`. A reprodução de rastros órbitais depende dos rasters no cache local. O inventário de cobertura tem uma via que usa somente arquivos Git.

```powershell
git switch codex/aquaclima-2.0
.\.venv\Scripts\python.exe -m aquaclima.reporting.coverage --verify-pilot-csv data/curated/observacoes.csv
.\.venv\Scripts\python.exe -m pytest --basetemp=.local-review/pytest-aquaclima2 -q
npm.cmd --prefix web test
npm.cmd --prefix web run build
npm.cmd --prefix web run verify:dist
```

Os resultados, comandos de cada aquisição e pendências do ciclo ficam no [relatório de ciclo](aquaclima-2-ciclo-01.md). As evidências compactas de cada execução ficam em [evidencias/aquaclima-2](evidencias/aquaclima-2/).
