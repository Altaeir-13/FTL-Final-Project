# AquaClima 2.0 · Fichas de dados, modelos e evidências

## Conjuntos de dados

| Identidade | Unidade e período | Origem e uso |
| --- | --- | --- |
| Histórico 1.1.0 | Cinco pivôs, 180 posições em 2022–2024, 256 linhas aceitas por cena | Pacote congelado. Desenvolvimento, referência de proveniência e avaliação original de 2024. |
| Piloto original | Cinco pivôs, 15 observações em três datas de 2025 | Experimento conservado separadamente. Os meses de exposição informam a análise complementar. |
| São Marcos 2025 | Dez pivôs, 120 posições mensais, 228 observações aceitas | Aquisição por grupos compactos com estágio e hashes. A avaliação de modelos usa os cinco pivôs históricos. |
| São Marcos em cena comum | Mesmas 30 geometrias em 02/07 e 14/11/2025, 30 e 29 aceitas | Comparação transversal com tile e data iguais dentro de cada cena. A amostra ocupa 26 células CHIRPS. |
| São Marcos 2026 | Cinco pivôs, 55 posições até 26/11, 97 observações aceitas | Experimento de saturação SAFE com mistura de versões da coleção C1. Novembro é parcial. |
| Guadalupe independente | Dez pivôs, cena única de 22/07/2024, dez aceitas | Expansão da amostra municipal com geometria ANA e critério espectral local. |
| CHIRPS v3 Final | Total mensal em mm nas células de 0,05° | Chuva contextual e preditores antecedentes, revisão retrospectiva, latência registrada quando observável. |
| POWER / MERRA-2 | T2M mensal em °C, 2022–2025, cinco células da coorte 30 | Média de reanálise na resolução 0,5° × 0,625°, usada como contexto de escala regional. |

## Modelos

| Modelo | Insumos | Elegibilidade e limites |
| --- | --- | --- |
| Mediana sazonal | Índices observados no mesmo mês em anos de desenvolvimento | Exige pelo menos dois anos com valor aceito naquele mês. |
| Persistência | Valor aceito no mesmo mês do ano anterior | Não estima em caso de lacuna naquele mês. Em 2026 lê 2025 exclusivamente para essa referência. |
| Ridge harmônica | Mês do ano, dois pares seno/cosseno e intercepto | Exige 18 observações e os 12 meses do calendário no treino. Penalidade 1 com intercepto livre. |
| Ridge climática | Harmônicos, chuva de M−2 e acumulado M−4 a M−2 | Exige pelo menos 15 observações de treino e 10 meses do calendário distintos. Normalização ajustada no treino. |
| Ablação da Ridge climática | Harmônicos nas mesmas linhas de treino da Ridge climática | Isola o contraste dos preditores de chuva. Usa interseção equivalente de avaliações. |

As saídas incluem parâmetros e coeficientes das variáveis de chuva padronizadas. Interpretação dos coeficientes deve considerar redundância entre M−2 e o acumulado, compartilhamento de células e sazonalidade. A comparação é descritiva e cronológica. O protocolo não treinou em 2025 nem em 2026 e os parâmetros permaneceram idênticos nos dois experimentos.

## Casos com recortes orbitais

**ANA 17373.** NDVI mediano de cena 0,1643 em 04/03/2025 e 0,7645 em 03/04/2025. Sentinel-2C L2A, tile 23KKA. Na primeira cena, 96,7% dos pixels foram válidos, e na segunda, 100%. O mapa de diferença usa 697 pixels válidos em ambas. Os agregados do modelo unem as cenas aceitas de cada mês e possuem escala temporal distinta.

**ANA 8087.** Comparação entre 02/07/2025 e 22/07/2025, Sentinel-2C no mesmo tile, 1.327 pixels compartilhados. A mediana pixel a pixel da mudança de NDVI é aproximadamente −0,199. As bandas B11, B08 e B04 formam a falsa cor de estiramento fixo. NDVI e NDMI usam escala absoluta fixa por índice.

Os produtos no laboratório trazem arquivos por imagem, identificadores SAFE/STAC, transformação afim, CRS, pixel de 20 m, validade e hashes. O CSV e GeoJSON do recorte seguem a seleção efetiva do mapa. A ficha imprimível conserva a seleção corrente.
