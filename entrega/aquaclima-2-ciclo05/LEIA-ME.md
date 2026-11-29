# AquaClima 2.0 Ciclo 05

Este pacote reúne o WebGIS profissional, o acervo científico de referência, uma aplicação complementar em Streamlit, as fichas, o relatório científico e a apresentação final editável.

## Começar sem conexão externa

1. Extraia o ZIP em uma pasta local e execute `python VERIFICAR.py` na raiz. Também é possível verificar o ZIP fechado com `python VERIFICAR.py <arquivo.zip>`.
2. No Windows, abra `offline/INICIAR.cmd`. Alternativamente, execute `python offline/servir.py` com Python 3.10 ou posterior. O servidor escuta somente em `127.0.0.1`, porta 4173 por padrão.
3. Abra [o WebGIS local](http://127.0.0.1:4173/FTL-Final-Project/). Use **Observatório**, selecione o pivô e abra a investigação. Para o roteiro guiado, escolha **Demonstração guiada** na página inicial.
4. Para usar outra porta, defina `AQUACLIMA_OFFLINE_PORT` antes de iniciar o servidor. Os links de exemplos e fichas incluídos usam 4173. Os links gerados na sua sessão usam a porta que realmente serviu a aplicação.

## Materiais e evidências

| Conteúdo | Local |
|---|---|
| Relatório científico | [DOCX](materiais/relatorio-cientifico.docx) e [PDF](materiais/relatorio-cientifico.pdf) |
| Apresentação FTL | [PPTX](materiais/apresentacao-ftl.pptx) e [PDF](materiais/apresentacao-ftl.pdf) |
| Roteiros e perguntas da banca | [Roteiros](docs/ciclo05/roteiros.md) |
| Visão Climate Tech | [Resumo executivo](docs/ciclo05/resumo-executivo.md) |
| Fichas de exemplo | [ANA 8087](materiais/ficha-ana-8087.pdf), [comparação orbital](materiais/ficha-orbital-ana-8087.pdf), [ANA 12957](materiais/ficha-ana-12957.pdf) e [Guadalupe](materiais/ficha-guadalupe.pdf) |
| Auditoria de produto | [Antes](auditoria/antes/auditoria.json), [depois](auditoria/depois/auditoria.json) e [medições pareadas](auditoria/desempenho-pareado.json) |
| Verificação crítica e aderência | [Achados](docs/ciclo05/auditoria-critica.md) e [matriz de aderência](docs/ciclo05/matriz-de-aderencia.md) |
| Reprodução | [Guia científico](docs/ciclo05/reproducao.md) |
| Fechamento da versão | [Relatório de homologação](docs/ciclo05/encerramento.md) e [limitações](docs/ciclo05/limitacoes.md) |
| Proveniência | [Manifesto da candidata](MANIFESTO.json), [SHA-256](SHA256SUMS.txt) e [publicação](docs/ciclo05/publicacao.md) |

## Streamlit e reprodução

Com Streamlit 1.67.0 e pandas instalados no Python, execute `python -m streamlit run science/scripts/streamlit_aquaclima2.py --server.address 127.0.0.1 --browser.gatherUsageStats false`. O Streamlit lê o acervo em `offline/FTL-Final-Project/lab/`. O WebGIS usa somente Python padrão para servir os arquivos. A instalação inicial das dependências do Streamlit depende do ambiente ou de um cache local de pacotes.

O pacote contém os derivados verificados, o código de reprodução e as configurações. A reprodução de aquisição e processamento integral usa o checkout e os caches científicos originais. As referências bibliográficas externas requerem conexão no momento da consulta.

As imagens Sentinel-2 deste pacote contêm dados Copernicus Sentinel modificados das datas identificadas em cada recorte. A coleção Sentinel-1 RTC usada no piloto declara licença CC BY 4.0, com processamento Catalyst, hospedagem Microsoft e origem ESA/Copernicus. [Termos Copernicus](https://dataspace.copernicus.eu/terms-and-conditions) · [Coleção RTC](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc).
