# Roteiros e perguntas da banca

## Apresentação de um minuto

Uma queda no índice de vegetação de um pivô pode ter várias causas. Às vezes, o primeiro problema é que falta uma observação de qualidade. O AquaClima reúne satélites, registros públicos e clima para decidir onde revisar essas mudanças. Em São Marcos, temos 1.245 posições mensais observadas entre 2022 e 2025. Guadalupe acrescenta uma avaliação em outro território. O melhor modelo mudou por índice, e a chuva elevou o erro em São Marcos em 2025, mas reduziu o erro na transferência direta para Guadalupe. No WebGIS, escolho um pivô, confiro valores e resíduos e salvo uma ficha que reabre na mesma edição. Em ANA 8087, comparo 53,08 hectares válidos nas duas datas. O sistema apoia a triagem de campo. A confirmação de uma causa exige investigação agronômica independente.

## Apresentação de três minutos

| Tempo | Fala e ação |
|---|---|
| 0:00–0:35 | Slides 1–3. “Um técnico precisa decidir quais áreas e datas merecem revisão. O satélite ajuda a observar mudanças na vegetação. A investigação preserva a data, a qualidade e as lacunas, para que a comparação faça sentido.” |
| 0:35–1:05 | Slides 4–5. “Partimos de polígonos ANA e Sentinel-2, agregamos cenas aceitas por mês e ligamos cada pivô ao contexto meteorológico da sua célula. São Marcos tem 30 pivôs e Guadalupe tem dez. Temos 1.245 de 1.440 posições observadas no histórico principal.” |
| 1:05–1:45 | Slides 6–7. “Em 2024, modelos diferentes tiveram menor MAE em NDVI e NDMI. Em 2025, que já havia sido explorado, Ridge com temperatura teve menor erro nos dois índices. Na ablação, a chuva elevou o erro em São Marcos e reduziu na transferência direta. As comparações usam suporte igual dentro de cada contraste.” |
| 1:45–2:30 | Slides 8–10. “Duas posições-índice sinalizaram no mesmo sentido pelos dois modelos. Em ANA 8087, temos um caso espacial distinto em duas datas de 2026. A área comum é 53,08 ha. O piloto RTC soma 25 pares de VV e VH e permite cotejo temporal com o óptico.” |
| 2:30–3:00 | Slides 11–12. “A interface organiza dados, qualidade e ficha com edição rastreável. O que temos é evidência para triagem. Para validar uma causa, precisamos de observações de campo. A avaliação prospectiva de dezembro permanece reservada.” |

## Roteiro científico de cinco minutos

| Tempo | Ponto a defender |
|---|---|
| 0:00–0:45 | Apresente o problema de interpretação espectral e a pergunta sobre efeito da sazonalidade, clima e território no erro. |
| 0:45–1:30 | Explique a geometria ANA, os índices, a máscara SCL, o corte de 70% por cena e a mediana mensal com pesos iguais. Compare posição pivô–mês com par pivô–cena. |
| 1:30–2:15 | Mostre as coortes e as células. Explique a separação temporal, exclusão espacial e expurgo de aquisições compartilhadas. Reserve o slide 13 para detalhar os protocolos se a banca perguntar. |
| 2:15–3:10 | Compare os menores MAEs em 2024 e no replay de 2025. Declare a exposição anterior a 2025. Mostre somente contrastes pareados. Leia as duas direções da contribuição da chuva no slide 7. |
| 3:10–4:00 | Mostre 690 posições-índice comparáveis. Explique 7/5/2 sobre esse suporte. Leia um limiar local e uma abstenção. Apresente o par orbital de ANA 8087 e a fração saturada. |
| 4:00–5:00 | Mostre a proximidade VV/VH e Sentinel-2 no piloto e a limitação da incidência local. Encerramento com o observatório congelado, a emissão prospectiva e a necessidade de evidência independente. |

## Demonstração de três minutos

Abra o WebGIS local e escolha **Demonstração guiada**, **Cerca de 3 minutos** e **Começar**. Use **Avançar** somente ao terminar a fala de cada etapa.

| Tempo | Caso e ação |
|---|---|
| 0:00–0:45 | Caso temporal. Em ANA 16708, maio de 2025, leia o NDMI observado e os dois resíduos. Mostre a qualidade e a concordância. Abra a ficha ou indique o link. O slide 8 apresenta outro caso concordante, em NDVI no ANA 12957. |
| 0:45–1:35 | Caso ANA 8087. Use uma seta no deslizador, alterne RGB e NDVI, mostre a área comum e troque a escala do delta fixa pela complementar. Os pixels saturados são do mapa fixo. |
| 1:35–2:10 | Caso multissensor. “Ainda em ANA 8087, passo do comparador óptico de 2026 ao piloto RTC de 2025.” Leia as datas, VV e VH e o intervalo até Sentinel-2. Identifique as estatísticas por polígono e o limite de incidência local. |
| 2:10–3:00 | Transferência regional. Mostre as linhas pareadas de São Marcos e Guadalupe. Termine em **Encerrar**, que recupera a seleção anterior. |

No roteiro completo do WebGIS, há etapas adicionais para enquadrar a coorte, inspecionar a ficha e discutir limites. Para ensaiar sem rede, extraia o ZIP e inicie o servidor. Os PDFs e capturas incluídos oferecem contingência para o caso de indisponibilidade do navegador ou do Python.

## Apresentação completa de oito minutos

Reserve cinco minutos para o roteiro científico e três para a demonstração. Nos slides 1–5, faça a transição do problema para o método e as regiões em 1:25. Use 1:30 nos slides 6–8 para modelos, transferência e concordância. Use 1:20 nos slides 9–11 para o caso intrapivô, radar, plataforma e limites. Conclua o slide 12 até 5:00 e abra a demonstração. Reserve os slides de apoio para perguntas.

## Perguntas prováveis

| Pergunta | Resposta |
|---|---|
| O que o AquaClima resolve? | Reúne observações verificáveis por pivô e mês para priorizar o que revisar. Mostra quando existe uma medida, quando há lacuna e quando o modelo se abstém. |
| Qual é a inovação? | O diferencial implementado é o percurso integrado entre calendário observado, protocolo, geometria, evidência orbital e ficha com edição vinculada. O trabalho combina métodos publicados e desenho experimental explícito. |
| Por que Sentinel-2? | O MSI oferece bandas ópticas úteis, repetição temporal e máscara SCL no produto L2A. Usamos grade de 20 m e filtros locais de qualidade. |
| Por que NDVI e NDMI? | NDVI caracteriza a resposta associada à vegetação. NDMI usa o contraste com SWIR e responde à estrutura e ao conteúdo de água no dossel. Os dois são razões espectrais adimensionais. |
| Qual a função do Sentinel-1? | O piloto acrescenta estatísticas de retroespalhamento VV/VH em dB. As passagens têm geometria fixa. A comparação com óptico usa o mesmo pivô e até quatro dias de intervalo. |
| Por que a chuva piorou em São Marcos? | O resultado é da ablação no replay e não identifica o mecanismo. Covariáveis podem repetir a sazonalidade. Diferenças de cultura e manejo são hipóteses. |
| Por que a chuva melhorou em Guadalupe? | Neste suporte externo, a variante com chuva teve menor erro. A transferência avalia dez pivôs em um ano e uma região. A causa e a repetibilidade pedem novas avaliações. |
| Como evitar vazamento? | Usamos dobras por tempo, pivô e célula conforme o protocolo, expurgamos aquisições comuns e ajustamos escalas e modelos no treino. A exposição anterior a 2025 torna o replay pós-exposição. |
| Como calibram as anomalias? | Os resíduos fora do treino de 2024 calibram limiares por pivô, modelo e índice. O MAD, a omissão de mês e o corte de qualidade governam elegibilidade e abstenção. |
| Como é controlada a qualidade? | Conferimos produto SAFE, escala e offset, saturação, classes SCL e ao menos 70% de pixels conjuntos válidos por cena. A análise de resíduos exige o corte local de 80%. |
| O sistema identifica falhas de irrigação? | Identifica desvios espectrais e estatísticos para priorizar revisão. A confirmação de falha requer registros de equipamento, manejo e observação de campo. |
| Mede consumo de água? | Consumo e lâmina aplicada exigem medições ou modelos hidrológicos validados. Os produtos atuais descrevem a resposta espectral e o contexto de chuva e temperatura. |
| Como reproduzir? | Use o inventário SHA-256, configurações e código para verificar a edição. O WebGIS consulta derivados do pacote. Reprocessar o insumo exige cache verificado ou acesso controlado ao catálogo. |
| Qual é o potencial comercial? | A hipótese é reduzir o esforço de reunir evidências para cooperativas e equipes técnicas. Um piloto comparativo deve medir tempo, utilidade e custo. |
| Quais são as limitações? | Lacunas ópticas e sazonalidade, dependência de células meteorológicas, escopo regional e ausência de rótulos de campo. A emissão de dezembro aguarda teste prospectivo e o radar não traz incidência local. |
