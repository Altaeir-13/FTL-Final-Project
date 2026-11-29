# AquaClima 2.0 · Ciclo 03

## Questão de pesquisa

A expansão amostral de São Marcos permite testar se uma diferença de erro observada em cinco pivôs persiste quando a avaliação atravessa células meteorológicas ou combina extrapolação espacial e temporal. A unidade de observação é o pivô-mês. As células CHIRPS e os períodos de aquisição agrupam observações dependentes.

## Cobertura e recuperação histórica

A consolidação utiliza 48 meses para cada pivô ANA. O acervo homologado fornece os cinco pivôs centrais de 2022–2024. Os outros grupos usam Sentinel-2 Collection 1, com seleção de candidatos por mês e fração mínima de 70% de pixels válidos. Os recibos distinguem posições potenciais, processadas, observadas e pares pivô–cena. [Cobertura por coorte](evidencias/aquaclima-2/ciclo03/cobertura.json).

As 1.440 posições da coorte de 30 foram processadas. Há 1.090 posições observadas e 2.011 pares pivô–cena aceitos. Em 2025, foram observadas 352 de 360 posições. Em 2022, 250 das 289 lacunas vieram de consultas C1 sem candidatos. O catálogo alternativo indicou cobertura potencial PB 05.10 em 155 lacunas da expansão. A aceitação depende de auditoria radiométrica e triagem local por produto. [Diagnóstico de 2022](evidencias/aquaclima-2/ciclo03/lacunas-2022.json).

![Posições pivô-mês potenciais, processadas e observadas de 2022 a 2025 nas três coortes.](evidencias/aquaclima-2/ciclo03/cobertura-por-ano.png)

Em ANA 12910, o mesmo produto reprocessado de 20/03/2022, baseline 05.10, apresentou 27.040 valores digitais idênticos em B04, B08, B11 e SCL entre Earth Search e Planetary Computer. Um recorte separado de 28/07/2022 passou com 100% de pixels válidos, NDVI 0,4083 e NDMI −0,1323. O teste abrange um pivô e permanece separado da consolidação C1. [Auditoria do ANA 12910](evidencias/aquaclima-2/ciclo03/radiometria-pc-12910.json).

## Chuva, sazonalidade e temperatura

A avaliação retrospectiva de 2025 do Ciclo 02 usou 150 posições comuns por índice. A entrada de chuva aumentou o MAE em 0,0298 no NDVI e 0,0193 no NDMI. O conjunto histórico continha 26 combinações célula-mês em uma célula CHIRPS. O acumulado M−2 a M−4 teve correlação de 0,943 com o primeiro termo seno e fator de inflação da variância de 16,09. A redundância e o baixo suporte espacial são explicações estatísticas plausíveis e requerem avaliação em diferentes amostras. [Diagnóstico de chuva](evidencias/aquaclima-2/ciclo03/diagnostico-climatico.json).

O laboratório avalia a chuva CHIRPS Final de M−2 e M−2 a M−4 e a temperatura NASA POWER T2M de M−6. As defasagens descrevem o calendário do experimento retrospectivo. O novo acervo POWER reúne média, mínima e máxima em cinco células de 0,5° × 0,625°, com 240 células-mês de 2022 a 2025. A saída inclui amplitude calculada a partir dos parâmetros mensais. As grades caracterizam o entorno meteorológico. [Metodologia CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) · [API mensal NASA POWER](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/) · [Manifesto de temperatura](evidencias/aquaclima-2/ciclo03/temperatura.json).

## Validação de desenvolvimento

Há quatro esquemas. O temporal treina em 2022–2023 e compara previsões para 2024 em pivôs conhecidos. Os esquemas espaciais excluem do treinamento o pivô ou a célula de avaliação. O esquema espaço-temporal combina a exclusão da célula e a avaliação em 2024. O ajuste distribui um peso unitário por célula CHIRPS e mês entre as observações elegíveis. A normalização usa apenas o treinamento e as ablações são pareadas.

A mediana sazonal e a persistência anual integram o contraste temporal de referências quando elegíveis. Os resíduos e as métricas das ablações de Ridge harmônica, chuva, temperatura e características combinadas são preservados. O intervalo exploratório por dois conjuntos de blocos requer ao menos oito células e oito trimestres. 2025 e 2026 ficaram fora dessa análise. [Métricas de desenvolvimento](evidencias/aquaclima-2/ciclo03/modelos.json).

O estudo de 20 pivôs reuniu 500 posições observadas no desenvolvimento e 16 células CHIRPS. A ablação de chuva, expressa em MAE por observação, foi avaliada nos mesmos pivôs-mês em cada contraste.

| Avaliação | Posições | NDVI sem chuva | NDVI com chuva | NDMI sem chuva | NDMI com chuva |
|---|---:|---:|---:|---:|---:|
| Temporal 2024 | 212 | 0,17970 | 0,18788 | 0,18654 | 0,19970 |
| Célula e ano inéditos | 212 | 0,18128 | 0,18980 | 0,18853 | 0,20104 |
| Reavaliação retrospectiva 2025 | 237 | 0,20190 | 0,20997 | 0,19194 | 0,19704 |

O contraste de 2025 usa treino de 2022–2024 e mantém os resultados já explorados no Ciclo 02 sob a classificação retrospectiva. No contraste combinado, a temperatura reduziu o MAE em menos de 0,001 em ambos os índices, sem suporte temporal suficiente para estimar intervalo por blocos. [Métricas de 2025](evidencias/aquaclima-2/ciclo03/reavaliacao-2025.json).

Em 2024, a Elastic Net obteve MAE de 0,18421 para NDVI e 0,19445 para NDMI em 212 posições da coorte de 20. A regularização melhorou os dois índices frente à Ridge agroclimática e ficou atrás da referência harmônica. Na repetição retrospectiva de 2025 com 30 pivôs, a chuva elevou o MAE de 0,18906 a 0,19835 no NDVI e de 0,18128 a 0,18620 no NDMI em 352 posições comuns. [Regularização](evidencias/aquaclima-2/ciclo03/elastic-net-20.json) · [Reavaliação de 30](evidencias/aquaclima-2/ciclo03/reavaliacao-2025-30.json).

## Sensibilidade dos resíduos

Os limiares experimentais usam mediana e MAD dos resíduos de 2024 obtidos fora do ajuste. Os seis cenários de 2025 cruzam dois modelos com três pares de multiplicador e piso de magnitude. No modelo com chuva, 19, 17 e 15 desvios foram sinalizados nos três cenários. Houve 24 abstenções por calibração e quatro revisões por qualidade em cada cenário. Os cenários harmônicos tiveram 72 estimativas indisponíveis e quatro revisões por qualidade. As 15 sinalizações do Ciclo 02 permanecem no experimento original. [Recibos da sensibilidade](evidencias/aquaclima-2/ciclo03/sensibilidade-residuos.json).

Na calibração ampliada, a harmônica sinalizou seis desvios e a Ridge com chuva, sete, em 678 posições-índice comparáveis de 2025. Três foram comuns. A estabilidade é conferida removendo um mês de cada vez. A harmônica se absteve em 12 posições-índice por calibração insuficiente ou instável. A prioridade é ordinal e usa persistência, concordância entre índices e intensidade robusta. [Resíduos de 30](evidencias/aquaclima-2/ciclo03/residuos-30.json).

## Heterogeneidade intrapivô

A comparação exige projeção, transformação, resolução e máscara espacial coincidentes. A interseção das máscaras de qualidade define os pixels comparáveis. Em ANA 17373, entre 04/03 e 03/04 de 2025, foram comparados 697 pixels de 20 m, equivalentes a 27,88 ha. Em ANA 8087, entre 02/07 e 22/07, a área comparável foi 53,08 ha. Nos dois recortes, as estatísticas incluem percentis, intervalo interquartil, MAD e frações de mudança nas mesmas unidades que os índices.

As composições RGB usam B04, B03 e B02 com limite de reflectância fixo em 0,35 e gama 2,2. O cálculo de diferença conserva o sinal de data final menos inicial e identifica a fração de área analisável. [Inventário orbital](evidencias/aquaclima-2/ciclo03/orbital.json).

O recorte adicional de ANA 12910 reuniu 1.902 pixels válidos nas duas datas, equivalentes a 76,08 ha. O comparador inclui RGB, falsa cor, NDVI, NDMI e mapas de diferenças. A seleção demonstrativa usou qualidade, distância temporal e tile comum em 2024.

![Sentinel-2 RGB em ANA 12910 em fevereiro e março de 2024, sob a mesma escala e com máscaras de qualidade.](evidencias/aquaclima-2/ciclo03/sen2-rgb-ana-12910.png)

## Dois recortes experimentais de 2026

Julho e outubro têm 60 posições observadas nas duas janelas completas da coorte 30. A expansão acrescentou 50 posições e 100 pares pivô–cena. As dez posições restantes pertencem aos cinco pivôs do Ciclo 02. Dezembro recebeu uma referência harmônica compartilhada emitida antes do mês-alvo, com treino de 2022–2024 e sem covariáveis de disponibilidade operacional incerta. O resultado da validação aguarda observações de dezembro. [Recortes processados](evidencias/aquaclima-2/ciclo03/recortes-processados-2026.json) · [Emissão prospectiva](evidencias/aquaclima-2/ciclo03/referencia-prospectiva-2026-12.json).

## Limitações e reprodução

A cobertura escassa de 2022 restringe as comparações interanuais. O contraste regional exige histórico observado suficiente por região. A validação prospectiva requer observações reservadas e calendários verificáveis para eventual inclusão de covariáveis. A confirmação de eventos agronômicos continua dependente de evidência independente.

As referências sazonais, Ridge e Elastic Net medem desempenho em suporte comum. O número de ciclos anuais e de células meteorológicas limita comparações com Random Forest e Histogram Gradient Boosting.

Os comandos de aquisição, consolidação, verificação e execução estão no [registro do Ciclo 03](aquaclima-2-ciclo-03.md). O [roteiro](aquaclima-2-ciclo-03-demo.md) utiliza o mesmo snapshot no WebGIS local.

## Distribuição territorial da cobertura

A figura mostra os meses observados em cada ponto representativo da coorte de 30. A cor usa a mesma escala de zero a doze nos quatro anos.

![Número de meses observados de 2022 a 2025, por ponto representativo do pivô ANA.](evidencias/aquaclima-2/ciclo03/cobertura-territorial.png)
