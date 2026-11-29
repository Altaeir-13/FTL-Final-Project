# AquaClima 2.0 · Ciclo 04

## Pergunta e escopo

O estudo examina se recuperar cenas de 2022 amplia a base de desenvolvimento e se covariáveis meteorológicas e modelos não lineares reduzem o erro fora do ajuste. O produto final é um observatório experimental com rastreabilidade por pivô, mês, sensor e lote. O Ciclo 03, a versão pública 1.1.0 e a emissão prospectiva de dezembro de 2026 formam referências preservadas.

## Recuperação histórica

| Ano | Possíveis | Ciclo 03 | Ciclo 04 | Pares pivô–cena no Ciclo 04 |
| --- | ---: | ---: | ---: | ---: |
| 2022 | 360 | 71 | 226 | 385 |
| 2023 | 360 | 346 | 346 | 665 |
| 2024 | 360 | 321 | 321 | 574 |
| 2025 | 360 | 352 | 352 | 673 |

A coorte de 30 pivôs ocupa 26 células CHIRPS. A edição passa de 1090 para 1245 observadas, com 2297 pares aceitos e 195 lacunas no calendário todo. O recorte de 2025 preserva 352 posições.

Os produtos Planetary Computer foram selecionados para lacunas registradas, com o tile 23KKA e o baseline 05.10. A triagem manteve a máscara SCL, até duas cenas mensais e 70% de pixels válidos. Escala, offset e saturação vêm do XML SAFE por produto. A ponte no mesmo SAFE encontrou DN coincidentes. O teste separado em outra aquisição encontrou diferenças entre duas edições do mesmo evento. A equivalência depende do produto e do recorte. [Recibos de dados](evidencias/aquaclima-2/ciclo04/manifest.json).

Em ANA 7036, a comparação das edições Sentinel-2B de 15/12/2023 encontrou 15.868 DN diferentes e a mesma máscara SCL nativa. Com calibração BOA de cada XML e 1307 pixels válidos em comum, a diferença de medianas Planetary Computer menos C1 foi -0,000434 em NDVI e -0,000320 em NDMI. A diferença absoluta média entre os pixels das edições foi 0,000438 e 0,001093. Os SAFEs registram momentos de geração distintos. O efeito tem caráter local e os metadados disponíveis não identificam a etapa interna que o gerou. [Radiometria corrigida](evidencias/aquaclima-2/ciclo04/radiometric-impact.json).

Após a recuperação, 2022 preserva 134 lacunas. Nas classificações originais, 100 não tinham candidatos C1, 9 ficaram sem cena elegível após triagem e 25 pertenciam ao acervo homologado. Há interseções de catálogo Planetary Computer em 134 chaves para PB 04.00 e em 30 para PB 03.00. Esses baselines aguardam validação própria de radiometria e qualidade. [Cobertura por protocolo e lacunas](evidencias/aquaclima-2/ciclo04/coverage-sources-and-gaps.json).

## Protocolo multicélula

A avalia pivôs conhecidos em ano posterior. B deixa um pivô de fora. C deixa uma célula CHIRPS de fora. D combina célula retida e 2024. B e C podem compartilhar mês-calendário com o treino, mas expurgam posições com o mesmo dia UTC e plataforma Sentinel-2 da avaliação. A e D também separam anos. C e D agrupam pela grade CHIRPS e registram a eventual sobreposição das células POWER, cuja resolução é mais grosseira. O ajuste distribui um peso por célula CHIRPS e mês. Normalização, penalização e árvores são calculadas só com treino e hiperparâmetros registrados. As comparações usam o mesmo suporte entre variantes de cada contraste. A reavaliação de 2025 é retrospectiva e pós-exposição aos ciclos anteriores.

A chuva usa M−2 e a soma de M−2 a M−4 em milímetros. A temperatura média a 2 m vem de M−6 em °C. Os atrasos são nominais. O experimento não mede desempenho prospectivo com prazos de disponibilização reais. O acervo não informa cultura, sucessão, manejo ou irrigação efetivamente aplicada. [Configuração](../configs/aquaclima-2-cycle04-validation-v1.json).

## Desenvolvimento e generalização em 2024

MAE por observação. Cada coluna de um índice usa as mesmas posições dentro do contraste correspondente.

| Comparação | Modelo | NDVI (N) | MAE NDVI | NDMI (N) | MAE NDMI |
| --- | --- | ---: | ---: | ---: | ---: |
| Sete modelos | Ridge harmônica | 321 | 0,1912 | 321 | 0,1907 |
| Sete modelos | Ridge com chuva | 321 | 0,1916 | 321 | 0,1951 |
| Sete modelos | Ridge com temperatura | 321 | 0,2008 | 321 | 0,1945 |
| Sete modelos | Ridge agroclimática | 321 | 0,1947 | 321 | 0,1954 |
| Sete modelos | Elastic Net | 321 | 0,1918 | 321 | 0,1939 |
| Sete modelos | Random Forest | 321 | 0,1911 | 321 | 0,1761 |
| Sete modelos | Histogram Gradient Boosting | 321 | 0,1885 | 321 | 0,1866 |
| Referências sazonais | Ridge harmônica | 219 | 0,1826 | 219 | 0,1842 |
| Referências sazonais | Mediana sazonal | 219 | 0,1855 | 219 | 0,1904 |
| Referências sazonais | Persistência anual | 219 | 0,2152 | 219 | 0,2255 |

Viés, RMSE, erro absoluto mediano, quantis, MAE por pivô, MAE por célula e partições estão no [resultado versionado](evidencias/aquaclima-2/ciclo04/validation-development.json). A comparação antes/depois usa chaves e observações equivalentes. [Métricas antes e depois](evidencias/aquaclima-2/ciclo04/paired-before-after.json).

## Reavaliação de 2025 em pivôs conhecidos

MAE por observação. Cada coluna de um índice usa as mesmas posições dentro do contraste correspondente.

| Comparação | Modelo | NDVI (N) | MAE NDVI | NDMI (N) | MAE NDMI |
| --- | --- | ---: | ---: | ---: | ---: |
| Sete modelos | Ridge harmônica | 352 | 0,1912 | 352 | 0,1825 |
| Sete modelos | Ridge com chuva | 352 | 0,1991 | 352 | 0,1880 |
| Sete modelos | Ridge com temperatura | 352 | 0,1879 | 352 | 0,1810 |
| Sete modelos | Ridge agroclimática | 352 | 0,1966 | 352 | 0,1866 |
| Sete modelos | Elastic Net | 352 | 0,1970 | 352 | 0,1869 |
| Sete modelos | Random Forest | 352 | 0,1940 | 352 | 0,1830 |
| Sete modelos | Histogram Gradient Boosting | 352 | 0,1938 | 352 | 0,1832 |
| Referências sazonais | Ridge harmônica | 316 | 0,1854 | 316 | 0,1770 |
| Referências sazonais | Mediana sazonal | 316 | 0,1923 | 316 | 0,1813 |
| Referências sazonais | Persistência anual | 316 | 0,2185 | 316 | 0,2082 |

Viés, RMSE, erro absoluto mediano, quantis, MAE por pivô, MAE por célula e partições estão no [resultado versionado](evidencias/aquaclima-2/ciclo04/validation-replay.json). A comparação antes/depois usa chaves e observações equivalentes. [Métricas antes e depois](evidencias/aquaclima-2/ciclo04/paired-before-after.json).

## Dependência espacial, sazonalidade e ablação

A amostra de temperatura ocupa 5 células NASA POWER. A correlação de Pearson entre os dois termos de chuva no desenvolvimento é 0,740. A maior correlação absoluta entre o acumulado e um termo harmônico é 0,945. O cálculo agrega por célula CHIRPS e mês. Colinearidade, fenologia e mudança de distribuição podem afetar o erro. A ablação compara contribuição preditiva condicional à especificação.

| Protocolo | Índice | Posições comuns | Células | MAE harmônica | MAE chuva |
| --- | --- | ---: | ---: | ---: | ---: |
| A | NDMI | 321 | 26 | 0,1907 | 0,1951 |
| A | NDVI | 321 | 26 | 0,1912 | 0,1916 |
| B | NDMI | 748 | 24 | 0,2224 | 0,2266 |
| B | NDVI | 748 | 24 | 0,2270 | 0,2343 |
| C | NDMI | 748 | 24 | 0,2205 | 0,2268 |
| C | NDVI | 748 | 24 | 0,2246 | 0,2342 |
| D | NDMI | 321 | 26 | 0,1917 | 0,1955 |
| D | NDVI | 321 | 26 | 0,1921 | 0,1923 |

As células são agrupamentos da grade e podem compartilhar condições meteorológicas e temporais. O bootstrap pareado por célula e trimestre é exploratório, com abstenção abaixo de oito grupos de cada tipo. Restam poucas janelas para intervalos em testes anuais. O suporte é contado por posição, célula e bloco, com resultados por pivô e mês no laboratório.

## Teste regional em Guadalupe

A coorte com 10 pivôs apresentou 111/120 posições observadas em 5 células CHIRPS. Transferência geográfica exploratória. Ajuste em São Marcos 2022–2024 e avaliação em Guadalupe 2025, sem recalibração local. A região já foi estudada no piloto de 2024. A avaliação se restringe às datas e à coorte observadas.

| Índice | Modelo | Posições comuns | MAE |
| --- | --- | ---: | ---: |
| NDVI | Ridge harmônica | 111 | 0,2404 |
| NDVI | Ridge com chuva | 111 | 0,2323 |
| NDMI | Ridge harmônica | 111 | 0,2042 |
| NDMI | Ridge com chuva | 111 | 0,1948 |

O protocolo tem um território de avaliação e não sustenta extrapolação para outros municípios. A portabilidade de aquisição e processamento foi reproduzida offline. [Resultados regionais](evidencias/aquaclima-2/ciclo04/guadalupe.json).

## Concordância e abstenção

No Ciclo 03 há 720 posições-índice potenciais, 704 avaliadas pelos modelos e 678 comparáveis no motor de resíduos. A diferença de 26 decorre de 14 chaves com qualidade abaixo de 80% e 12 com abstenção harmônica. Entre as comparáveis, seis sinalizaram pela Ridge harmônica e sete pela Ridge com chuva, três em comum. Os 15 registros experimentais do Ciclo 02 mantêm sua própria versão.

Com o histórico recuperado, 690 posições-índice são comparáveis. Há 7 sinalizações harmônicas, 5 pela Ridge com chuva e 2 em comum com o mesmo sentido. Os limites de MAD local usam resíduos fora do treino em 2024, com abstensão quando o suporte ou a estabilidade são insuficientes. As contagens variam com os limiares registrados. [Identidades, casos e sensibilidade](evidencias/aquaclima-2/ciclo04/anomalies.json).

## Evidências orbitais e multissensor

O pivô ANA 8087 tem 53,08 ha comparáveis em 07/07 e 10/10 de 2026. Da esquerda para a direita, RGB da primeira data, RGB da segunda e diferença NDVI. A diferença usa apenas pixels elegíveis nas duas cenas e escala de −0,4 a 0,4. Os recortes RGB mantêm o mesmo realce.

![Sentinel-2 em ANA 8087 nas duas datas e diferença NDVI](evidencias/aquaclima-2/ciclo04/ana-8087-rgb-e-delta.png)

O radar Sentinel-1C RTC soma 25 pares pivô–cena de VV/VH, dos quais 20 têm uma cena óptica a até quatro dias e 5 têm somente radar nesta janela de comparação. O piloto usa a mesma órbita relativa e direção, com estatísticas por polígono. O sinal de radar descreve retroespalhamento e a avaliação agronômica depende de evidência independente. [Radar](evidencias/aquaclima-2/ciclo04/radar.json) · [Par orbital](evidencias/aquaclima-2/ciclo04/orbital.json).

## Observatório de 2026

A janela até 2026-11-26 contém 316 posições observadas, 330 processadas de 330 possíveis e 610 pares aceitos. A última data observada é 2026-11-16. Julho e outubro conservam os lotes anteriores. Novembro tem corte parcial e o CHIRPS Final de novembro ainda está ausente no acervo da edição. O registro de dezembro continua reservado. [Inventário do observatório](evidencias/aquaclima-2/ciclo04/observatory.json).

## Reprodução e limites de aplicação

O WebGIS e o Streamlit usam o mesmo contrato verificado. O pacote offline contém evidências, exportações e instruções. Escalas meteorológicas, cobertura sazonal, dependência entre pivôs e ausência de confirmação em campo limitam a interpretação. Qualidade espectral, erro de modelo e evidência agronômica devem ser avaliados com critérios próprios.

[Métodos, comandos, testes e decisões do Ciclo 04](aquaclima-2-ciclo-04.md) · [Recursos medidos](evidencias/aquaclima-2/ciclo04/resources.json).
