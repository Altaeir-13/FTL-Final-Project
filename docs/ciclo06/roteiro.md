# AquaClima 2.0 em oito minutos

Abra a apresentação pelo PPTX. Tenha a versão PDF, a ficha orbital ANA 8087 e o WebGIS do complemento já aberto. Os slides 1 a 12 formam a apresentação e 13 a 15 são apoio. Para caber no tempo, avance pelos slides **1 → 2 → 4 → 5 → 6 → 7 → 9 → 11 → 12**. Deixe 3, 8 e 10 à mão se a banca pedir método, resíduos ou radar.

## Exposição de cinco minutos

| Tempo | Slide | Fala e ação |
|---|---:|---|
| 0:00–0:22 | 1 | “Em um pivô irrigado, uma queda do índice de vegetação pede contexto. O AquaClima reúne observações de satélite, clima e histórico de qualidade para priorizar a revisão.” |
| 0:22–0:54 | 2 | Explique o problema de comparar datas com nuvens e lacunas. Mostre a proposta de valor. O técnico abre o mapa, escolhe o pivô e confere o que foi observado e o que merece revisão. |
| 0:54–1:48 | 4 e 5 | Localize São Marcos e Guadalupe. Em São Marcos, são 30 pivôs e 1.245 de 1.440 posições observadas de 2022 a 2025. Guadalupe soma 111 de 120 posições em dez pivôs em 2025. Identifique geometrias ANA/SNIRH, Sentinel-2 L2A, CHIRPS Final e temperatura NASA POWER. Explique a agregação das cenas aceitas e as lacunas explícitas. |
| 1:48–2:37 | 6 | Em 2024, Histogram Gradient Boosting teve o menor MAE de NDVI e Random Forest o menor de NDMI, sobre 321 posições comuns por índice. Ridge com temperatura teve os menores MAE no replay de 2025, com 352 posições por índice. Esse replay é retrospectivo e pós-exposição. |
| 2:37–3:08 | 7 | Mostre a ablação. Com chuva, o MAE aumentou no replay de São Marcos e caiu na transferência direta para Guadalupe. Fale dos suportes pareados em cada recorte. A transferência é exploratória. |
| 3:08–4:10 | 9 | “No ANA 8087, comparamos as cenas de 7 de julho e 10 de outubro de 2026. Os 1.327 pixels comuns cobrem 53,08 hectares. Todos reduziram NDVI, com medianas de 0,616 e 0,153. A escala complementar de ±0,6 mostra toda a faixa. No agregado mensal de outubro, o NDVI foi 0,172 frente à referência 0,177. Uma queda grande entre cenas pode terminar perto do padrão do mês. A diferença sazonal é descritiva e uma sinalização formal exige avaliação própria.” |
| 4:10–5:00 | 11 e 12 | Mostre como passar do mapa à ficha e recuperar a seleção. Reforce o escopo exploratório do radar, a necessidade de dados independentes para atribuir causas e a avaliação de dezembro em aberto. Como Climate Tech, o próximo teste é medir quanto o percurso ajuda uma equipe a revisar casos reais. |

## Demonstração de três minutos

Escolha **Demonstração guiada**, **Cerca de 3 minutos** e **Começar**. O roteiro avança manualmente.

| Tempo | Caso e ação |
|---|---|
| 0:00–0:30 | **Concordância em 2025.** Mostre o NDMI de ANA 16708 em maio, com observado, resíduos, limiares e qualidade. Explique por que esse caso é elegível para o motor de resíduos. |
| 0:30–1:48 | **ANA 8087.** Mova o deslizador, selecione NDVI e alterne da escala fixa para a complementar. Mostre os 1.327 pixels comuns e as duas medianas de cena. Abra a ficha orbital pré-carregada. Leia a tabela mensal abaixo. Em julho o agregado estava acima da referência. Em outubro estava próximo da mediana histórica, embora as duas imagens mostrem uma queda generalizada. Colheita, irrigação, estresse hídrico e doença exigem evidência independente para atribuição. |
| 1:48–2:13 | **Radar.** Avance para o piloto de 2025 no mesmo pivô. Leia VV/VH e o intervalo até a cena óptica. Explique a estatística por polígono e a falta do ângulo de incidência local. |
| 2:13–3:00 | **Guadalupe.** Aponte os resultados do contraste pareado com São Marcos, a transferência sem recalibração e o caráter exploratório. Use **Encerrar** e confirme o retorno à seleção anterior. |

| Mês de 2026 | CHIRPS (mm) | NDVI mensal observado | Mediana histórica | Desvio sazonal |
|---|---:|---:|---:|---:|
| Julho | 1,8 | 0,545 | 0,403 | +0,142 |
| Outubro | 142,3 | 0,172 | 0,177 | −0,005 |

A referência mensal usa o mesmo mês e pivô em pelo menos dois anos de 2022 a 2025. CHIRPS descreve a célula meteorológica. Se a navegação falhar, use o slide 9 para as imagens e a ficha orbital para os valores mensais. O roteiro de cinco mais três minutos distribui o tempo de fala. O ensaio cronometrado em voz alta permanece pendente.

## Perguntas da banca

| Pergunta | Resposta |
|---|---|
| Qual é a contribuição do AquaClima? | O fluxo relaciona geometria, séries, qualidade, clima, imagens e ficha com a identidade da edição. Isso permite reproduzir a seleção usada para uma revisão. |
| Por que usar NDVI e NDMI? | São razões adimensionais com resposta complementar. NDVI usa B08 e B04. NDMI usa B08 e B11. Os índices são calculados na grade de 20 m. |
| Qual é a função das defasagens? | Para o mês M, o modelo usa chuva de M−2, soma de M−2 a M−4 e, nas variantes pertinentes, temperatura T2M de M−6. A chuva do mês observado é contexto descritivo. |
| Qual é a diferença entre MAE e RMSE? | Ambos medem erro de reconstrução. RMSE pesa mais erros grandes. Em 2024, em NDVI, o menor MAE e o menor RMSE vieram de modelos diferentes. |
| Por que 2025 é retrospectivo? | O ajuste usa 2022 a 2024 e a avaliação usa 2025. Resultados de 2025 já haviam sido examinados, o que torna o replay pós-exposição. |
| O ANA 8087 foi sinalizado como anomalia? | O caso de 2026 compara duas passagens e suas referências mensais. A diferença entre observado e mediana histórica é descritiva. A classificação formal do motor usa resíduos e limiares calibrados. |
| O caso prova uma causa? | A queda espectral é observada. Colheita, irrigação, estresse hídrico ou doença exigem evidência de campo ou manejo. |
| Por que a chuva apresentou efeitos distintos? | A ablação mediu a contribuição preditiva em cada suporte. A direção mudou entre o replay de São Marcos e a transferência a Guadalupe. O desenho permite relatar o contraste observado. |
| O piloto de radar valida o monitoramento? | O piloto soma 25 pares válidos de radar e 20 cotejos com óptico a até quatro dias. A avaliação exploratória carece de ângulo de incidência local e verificação independente. |
| Qual é a evidência comercial? | O possível ganho é reunir evidências com menos trabalho. Medições com equipes, tempo de revisão, utilidade e custo permitirão testar a hipótese. |
| Como conferir a edição? | Use o SHA-256 da ficha e o recibo do complemento. As fichas offline trazem o trecho de reabertura, e as produzidas na edição pública correspondente trazem o endereço HTTPS. |
