# Homologação da candidata AquaClima 2.0 Ciclo 05

## Git e arquivos

A candidata fica em `codex/aquaclima-2.0`. O commit `21c56df6498600c84c94faaac632bbd48c38180d` identifica o WebGIS testado. A consolidação do ZIP e da documentação acrescenta evidências a essa revisão. Para obter a lista completa a partir da entrada do ciclo, use `git diff --name-status 2a63130 HEAD`.

| Checkpoint | Conteúdo |
|---|---|
| `2a63130` | Entrada, links de investigação experimental |
| `bd6d5a1` | Auditoria visual inicial e capturador |
| `b889c47` | WebGIS profissional, vistas derivadas, testes e demonstração |
| `19b0b2e` | Verificador de build e regressão de captura cartográfica |
| `1abc85c` | Materiais da banca, roteiros e primeira montagem offline |
| `21c56df` | Correções de identidade, foco, ficha orbital, carregamento e compatibilidade com o acervo |

As mudanças de aplicação estão em `web/src/`, `web/index.html` e `web/lab/cycle05/`. Os testes e verificadores ficam em `web/test/`, `web/e2e/`, `web/scripts/` e `scripts/`. Os materiais editáveis, a matriz e o plano de publicação estão em `docs/ciclo05/`. A entrega independente integra o ZIP, o SHA-256 e o recibo de verificação.

## Funcionalidades e correções

A aplicação integra observatório territorial, investigação mensal, qualidade, contexto climático, resíduos, comparação orbital, radar e transferência regional. A seleção territorial tem exportações CSV e GeoJSON. As fichas preservam a edição e a identidade do recorte. As duas demonstrações avançam manualmente e recuperam a busca, o mapa, a seleção, o endereço e a posição de leitura ao encerrar.

A primeira execução extraída aprovou 46 cenários e encontrou dois atalhos de navegação ausentes no acervo anterior. As duas rotas foram restauradas e passaram na regressão. A revisão crítica também encontrou riscos de mistura de recortes em carregamento, links incompletos, divergência de pivô no laboratório, escala omitida na ficha orbital e perda de foco ou leitura. As correções estão registradas com evidência na [auditoria crítica](auditoria-critica.md).

## Auditoria visual

O ZIP contém 30 capturas anteriores e 36 posteriores. A página inicial e o mapa foram conferidos em 320, 390, 768, 1024, 1440 e 1920 px. A navegação inicial escondia rótulos a 320 px. A candidata usa duas linhas e exibe seis entradas nesse viewport. O observatório passou a apresentar mapa, filtros e lista sincronizados. O laboratório conserva as tabelas de suporte e a proveniência. Foram inspecionados investigação, anomalias, radar, comparador nas duas escalas, fichas e demonstração. Os estados de espera e erro usam resposta controlada do manifesto e HTTP 503. O estado vazio mostra pivô sem par orbital no recorte de 2026.

## Desempenho

O build passou de 17.969.909 para 18.487.408 bytes. No marco inicial equivalente, a transferência foi de 2.029.790 para 2.057.279 bytes, com 26 e 27 requisições. Os perfis alternados mediram 439 e 441 ms até filtros no desktop e 437 e 442 ms em 390 px. O mapa territorial novo ficou disponível em 129 ms no desktop e 133 ms no viewport móvel, após o clique. O comparador teve 76 ms antes e depois no desktop. Medianas, intervalos, heap e metodologia estão em [Desempenho antes e depois](desempenho.md).

## Acessibilidade e fichas

Foram verificados teclado, foco do polígono depois de Enter, retorno ao botão da ficha, fechamento por Escape, navegação nas seis larguras, diálogo, estados de erro e movimento reduzido. As amostras de contraste da identidade ficaram entre 7,0:1 e 13,13:1. Quatro fichas foram renderizadas em A4 e inspecionadas. As investigações de ANA 8087 e ANA 12957 e a ficha orbital têm duas páginas cada. A ficha regional de duas datas de Guadalupe tem quatro páginas. A ficha orbital inclui o delta, a escala ativa, o balanço de saturação e um link identificado de reabertura.

## Preservação científica

Os caminhos já homologados foram conferidos contra `ea5ec28`. Permanecem os 30 pivôs e 26 células CHIRPS de São Marcos, os dez pivôs e cinco células CHIRPS de Guadalupe, 1.245/1.440 posições históricas e 2.297 pares aceitos, 316/330 posições e 610 pares em 2026, 111/120 posições e 198 pares em Guadalupe. Resultados de modelos, qualidade, vazamento, transferência, resíduos e piloto Sentinel-1C seguem na edição congelada. A emissão prospectiva conserva 60 estimativas e zero observações do mês-alvo. A comparação orbital mantém a grade de 20 m, 1.327 pixels conjuntamente válidos e 53,08 ha entre 07/07 e 10/10/2026. Na escala ±0,4 ficam fora 93,9% dos pixels NDVI e 3,5% dos NDMI. Em ±0,6 ficam fora 0% em ambos.

## Testes e homologação isolada

Passaram 273 testes Python, 69 JavaScript, cinco verificações da política CI, 50 cenários Edge e 11 painéis Streamlit. A homologação Edge usou o servidor Python do ZIP extraído em porta efêmera de loopback, com SHA-256 de quatro recursos servidos conferido antes da suíte. O navegador registrou 32 trocas de camada em oito contextos frios e sem erros de página ou solicitações externas no percurso orbital repetido. O recibo identifica o build e os inventários confrontados. CRC, SHA-256 de cada arquivo e identidade do build também foram validados.

## Materiais e demonstração

O relatório científico tem oito páginas, DOCX editável e PDF com texto selecionável. As tabelas e as referências foram conferidas na renderização final. A apresentação tem 12 slides principais e três de apoio, em PPTX editável com notas e PDF com texto selecionável. Os slides foram avaliados em renderização digital de 16:9. O [roteiro](roteiros.md) prevê cinco minutos de apresentação e três de demonstração, com durações alternativas e respostas para a banca. O [resumo executivo](resumo-executivo.md) registra hipóteses de uso e validação, com escopo distinto da conclusão científica.

## Aderência, limitações e publicação

A [matriz de aderência](matriz-de-aderencia.md) cobre os 16 compromissos informados pelo responsável. A avaliação cronológica de 2025 foi concluída com alteração metodológica documentada. O ensaio ao vivo, o projetor, o PowerPoint nativo, o aceite formal e a submissão permanecem sem verificação. As limitações de ciência, dados e execução estão no [registro de limitações](limitacoes.md).

A candidata está tecnicamente preparada para apresentação local e é cientificamente defensável no escopo experimental. A [publicação](publicacao.md) aguarda autorização explícita para prévia, PR, merge, deploy ou entrega formal. A prévia e a validação pública serão executadas no destino aprovado. A validação prospectiva de dezembro, checagem agronômica independente e auditoria radiométrica das lacunas remanescentes são evoluções futuras.
