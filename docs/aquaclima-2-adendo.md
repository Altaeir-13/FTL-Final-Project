# AquaClima 2.0 · Adendo científico

## Cobertura de 2025

A coorte de 20 completou os doze meses. Os pivôs ANA 7036, 12913 e 8257 ficaram sem observação em janeiro. Os seis candidatos de cada grupo ficaram abaixo do corte SCL de 70%. Os onze meses seguintes tiveram cobertura completa. Os índices e tabelas dos 16 grupos foram reproduzidos sem rede. [Recibos e hashes](evidencias/aquaclima-2/ciclo02-aquisicao.json).

| Recorte | Posições cobertas | Observações aceitas |
| --- | ---: | ---: |
| Série anual · 10 pivôs | 119 de 120 | 228 |
| Série anual · 20 pivôs | 237 de 240 | 451 |
| Julho · seleção mensal por grupo, 30 pivôs | 30 de 30 | 60 |

As cenas comuns de julho e novembro são recortes separados, com 30 e 29 observações aceitas. A série anual de 30 permanece pendente.

## Transferência para células inéditas

O treinamento usou 26 meses agregados em uma célula CHIRPS. Em 2025, os três métodos foram avaliados em 150 posições comuns por índice, distribuídas em quinze pivôs e células inéditas. Valores em MAE macro por pivô. [Parâmetros e métricas](evidencias/aquaclima-2/ciclo02-transferencia.json).

| Índice | Mediana sazonal | Ridge harmônica | Ridge com chuva |
| --- | ---: | ---: | ---: |
| NDVI | 0,26540 | 0,25324 | 0,28305 |
| NDMI | 0,23508 | 0,22582 | 0,24511 |

## Sensibilidade térmica

A temperatura a 2 m, defasada em seis meses, foi testada nos mesmos meses dos demais métodos. Em 2025, o MAE do NDMI caiu de 0,16344 para 0,16075 e o do NDVI subiu de 0,18809 para 0,18894. Em 2024, os dois aumentaram. Os cinco pivôs compartilham uma célula POWER. [Fonte NASA](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/), [métricas](evidencias/aquaclima-2/ciclo02-temperatura.json).

## Limites da avaliação

A transferência combina ano e geografia, com uma única célula de treinamento. A meteorologia usa um arquivo retrospectivo com defasagens nominais. A interpretação agronômica dos resíduos exige evidência de campo.

## Evidência e reprodução

O laboratório inclui a série de 20 pivôs, exportações e recortes Sentinel-2. Os protocolos e comandos ficam no registro do ciclo. [Registro do ciclo 02](aquaclima-2-ciclo-02.md), [relatório do ciclo 01](relatorio-cientifico-aquaclima-2.md).
