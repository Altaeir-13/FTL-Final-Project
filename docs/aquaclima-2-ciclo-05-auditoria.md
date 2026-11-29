# Auditoria inicial do AquaClima 2.0

O build local de `2a63130` foi aberto no Microsoft Edge 158.0.4370.45. A execução registrou 30 capturas com rede externa bloqueada e verificou a página inicial e o mapa em 320, 390, 768, 1024, 1440 e 1920 px. Os estados de espera e erro foram capturados segurando a resposta do manifesto e depois respondendo HTTP 503. O estado vazio é o centro orbital para ANA 12910, que não tem o par de 2026.

| Fluxo | Observação no navegador |
| --- | --- |
| Página inicial | A proposta de valor divide o topo com os ODS. O estudo de 30 pivôs e o recorte de 2026 aparecem depois dos cinco pivôs legados e exigem abrir o laboratório. |
| Navegação móvel | Em 320 e 390 px, só os primeiros itens da faixa horizontal ficam visíveis. Os ODS deslocam a ação principal para o fim do primeiro quadro. |
| Território e investigação | O mapa nacional explica a trajetória do projeto. Os mapas de estudos e laboratório usam seleções distintas. A investigação pública de duas datas cobre os cinco pivôs de cada estudo legado. |
| Experimentos | O laboratório reúne mapa, clima, modelos e duas edições históricas na mesma página. A tabela de cobertura antecede a série do pivô selecionado. |
| Centro orbital | A divisão com teclado funciona. O delta NDVI de ANA 8087 aparece quase uniforme na escala de −0,4 a 0,4. A quantidade de pixels saturados precisa ser calculada sobre a grade original. |
| Ficha e estados | A ficha regional abre em diálogo e exporta A4. A espera e a falha de manifesto exibem texto. A ausência de par orbital indica o caso existente. |

## Medições iniciais

Três contextos frios do Edge em 1440 × 1000 px, com movimento reduzido, mesma máquina e servidor HTTP local. Transferências do navegador incluem cabeçalhos e não usam compressão HTTP. O heap foi medido após abrir os rasters e é específico do contexto JavaScript avaliado. Os tempos incluem a espera do Playwright pelo elemento que confirma cada ação.

| Medida | Mediana |
| --- | ---: |
| Artefato WebGIS | 17.969.909 bytes |
| Requisições iniciais | 26 |
| Transferência inicial | 2.029.790 bytes |
| Mapa de Paracatu legado | 311 ms |
| Filtros de investigação legados | 470 ms |
| Troca de pivô legado | 75 ms |
| Série histórica da edição 04 | 149 ms |
| Comparador orbital da edição 04 | 73 ms |
| Heap após o comparador | 24.865.124 bytes |

As 30 capturas, a ficha A4 e as três amostras estão em `build/cycle05/auditoria/antes/`. O procedimento pode ser repetido sobre o build inicial com `node web/scripts/capture-cycle05.mjs antes`. O SHA-256 do build foi `2b933e326cc8407c4a692c33dc1699258d5a425fc4bff4aa69e822768d3f8951`.
