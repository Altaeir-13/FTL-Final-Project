# Escopo da distribuição

O Pages recebe apenas a pasta compilada `web/dist`. Seu inventário admite o HTML, recursos locais referenciados, manifestos, derivados declarados e `NOTICE.txt`. A aplicação conserva o subcaminho `/FTL-Final-Project/`. O aviso identifica a licença MIT do código, a BSD 2-Clause do Leaflet e as atribuições dos dados derivados.

O acervo científico do Ciclo 04 é a referência da candidata. Os manifestos web de Paracatu, Guadalupe, do laboratório e do produto são conferidos byte a byte. A CI publica por acionamento manual em `main`, com o commit e o SHA-256 aprovados como entradas. Os jobs de ciência e navegador continuam executando em PRs e em atualizações de `main`.

## Proveniência de circulação restrita

A branch acadêmica conserva todos os snapshots originais. A preparação pública usa uma árvore com ancestral no PR #4 e conserva as alterações válidas da entrega anterior. A árvore de distribuição omite os pacotes, cópias de materiais e checksums dos Ciclos 01 a 04 sob `entrega/aquaclima-2-ciclo0[1-4]`. O recibo lista as exclusões e registra a árvore Git e o inventário SHA-256 de todos os arquivos incluídos.

Três registros contêm um caminho absoluto no campo `document_name`. O valor é a tag `TIFFTAG_DOCUMENTNAME` do raster CHIRPS v3, registrada no produto pelo provedor. É metadado de origem e o WebGIS usa os derivados verificados. A coorte de Guadalupe é referenciada pelo SHA-256 original no laboratório. A árvore preparada conserva `guadalupe-v1/cohort-10.geojson`, `guadalupe-v1/manifest.json` e `sao-marcos-v1/manifest.json` byte a byte. A reprodução integral de aquisição usa os insumos científicos e caches controlados pelo responsável.

A seleção é reproduzível a partir de `fontes_arvore` em `evidencias/arvore-publica.json`. Carregue a revisão em um `GIT_INDEX_FILE` novo com `git read-tree`, remova exclusivamente os caminhos de `excluidos` com `git update-index --force-remove` e compare a saída de `git write-tree` com `arvore_publica`. O pai do commit preparado é `parent_pr4`. A lista `evidencias/arvore-publica.sha256` confere a exportação obtida com `git archive`, arquivo por arquivo. As entradas conservadas usam os blobs originais.

Credenciais, chaves, rasters de aquisição, caches, relatórios internos de navegador e diretórios de trabalho ficam no ambiente local. Faça a revisão no conteúdo exato da árvore preparada e de cada anexo de release.

## Fontes e atribuições

- ANA/SNIRH fornece as geometrias de pivôs centrais de 2022. IBGE fornece o contexto cartográfico das unidades da federação. [Camada ANA](https://portal1.snirh.gov.br/server/rest/services/SFI/PIVOS_2022_SNIRH/MapServer/0) · [Dados abertos ANA](https://www.gov.br/ana/pt-br/acesso-a-informacao/dados-abertos/dados-abertos) · [API de malhas IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3).
- Os recortes ópticos mantêm a atribuição “Contains modified Copernicus Sentinel data” com o ano das cenas. O piloto Sentinel-1 RTC cita ESA/Copernicus, Catalyst e Microsoft Planetary Computer. A coleção RTC declara CC BY 4.0. [Termos Copernicus](https://dataspace.copernicus.eu/terms-and-conditions) · [Metadados RTC](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc).
- A precipitação é CHIRPS v3 Final, do Climate Hazards Center. A temperatura é T2M MERRA-2, do NASA POWER/GMAO. Preserve as fontes ao redistribuir as tabelas e o crédito próprio em arquivos de imagem e mapas. [CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) · [Créditos NASA POWER](https://power.larc.nasa.gov/docs/acknowledgements/).
