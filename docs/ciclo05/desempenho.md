# Desempenho antes e depois

Dois builds verificados do WebGIS foram servidos em loopback na mesma máquina Windows. As versões são `2a63130` e `21c56df`. O Edge 158.0.4370.45 abriu contextos frios, com movimento reduzido e a rede externa bloqueada. A ordem alternou entre versões. Foram cinco execuções por versão em 1440 × 1000 e três por versão em 390 × 844, totalizando 16 perfis. O servidor de benchmark responde HTTP sem compressão. O pacote de homologação tem uma avaliação independente sobre o servidor Python extraído.

## Tempos em milissegundos

Cada célula informa mediana e intervalo observado. Mapa e filtros medem os mesmos marcos da aplicação legada, desde a navegação. Troca de pivô mede a opção selecionada até a atualização da identificação. Série histórica e orbital medem o acionamento até gráfico ou imagens decodificadas. A abertura da investigação parte de uma ação na interface e termina quando os controles ou o primeiro gráfico aparecem. A navegação abre uma experiência diferente depois da integração. O mapa territorial novo mede clique até disponibilidade do mapa e dos controles.

| Operação | Antes 1440 | Depois 1440 | Antes 390 | Depois 390 |
|---|---:|---:|---:|---:|
| Mapa legado | 276 (271–365) | 286 (285–289) | 276 (275–289) | 285 (278–289) |
| Filtros legados | 439 (424–539) | 441 (440–444) | 437 (434–450) | 442 (442–448) |
| Troca de pivô | 67 (65–72) | 74 (69–86) | 66 (64–68) | 72 (71–75) |
| Abertura da investigação | 42 (35–45) | 54 (35–57) | 46 (41–48) | 50 (34–55) |
| Série histórica | 135 (102–137) | 105 (100–110) | 101 (98–102) | 100 (99–107) |
| Comparador orbital | 76 (72–77) | 76 (73–78) | 76 (59–79) | 79 (77–85) |
| Mapa territorial novo | — | 129 (119–147) | — | 133 (129–185) |

## Recursos e memória

| Medida | Antes | Depois |
|---|---:|---:|
| Arquivos WebGIS compilados | 88 | 99 |
| Bytes do WebGIS | 17.969.909 | 18.487.408 |
| Requisições até filtros legados | 26 | 27 |
| Transferência até filtros legados | 2.029.790 bytes | 2.057.279 bytes |
| Heap JavaScript após o comparador, mediana 1440 px | 24.439.504 bytes | 24.399.956 bytes |
| Heap JavaScript após o comparador, mediana 390 px | 35.363.728 bytes | 37.116.048 bytes |

O acréscimo de aproximadamente 2,9% no build inclui geometrias, vistas, dados climáticos e novas experiências da candidata. No marco inicial equivalente, a transferência subiu aproximadamente 1,35%. Com o resumo e a imagem de abertura completos, a candidata fez 30 requisições e transferiu 2.110.546 bytes nos três perfis de captura. Geometrias e calendários do observatório, resíduos, modelos e imagens do comparador carregam sob demanda.

A primeira rodada de captura posterior mostrou tempos maiores de mapa e filtros com tarefas simultâneas na máquina. A medição alternada, sem tarefas de renderização em paralelo, encontrou diferenças de 9–10 ms no mapa e 2–5 ms nos filtros. A maior diferença de abertura ficou em 12 ms no desktop. O aumento de heap no recorte de 390 px foi de cerca de 1,75 MB. As amostras medem heap de um contexto JavaScript. O total de memória do navegador e a experiência em celular físico ficam fora da medição. Os intervalos observados orientam a comparação local e variam com ambiente, navegador e carga da máquina.
