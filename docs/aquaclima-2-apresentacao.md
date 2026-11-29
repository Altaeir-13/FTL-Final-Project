# AquaClima 2.0 · Roteiro e demonstração

## Resumo executivo

O ciclo ampliou o estudo em São Marcos para 30 pivôs em uma cena comum e completou 12 meses de aquisição na coorte de 10. Foram aceitas 228 observações em 2025, com 119/120 posições pivô-mês cobertas. A expansão regional independente de Guadalupe obteve dez observações na mesma cena de 22/07/2024. O experimento cronológico mostrou que os preditores de chuva não reduziram o erro de forma consistente em 2025 e 2026. O laboratório apresenta os resíduos com critérios explícitos e liga a investigação às imagens verificadas.

## Roteiro oral de cinco minutos

- **0:00–0:35.** Apresente o problema. Entre passagens orbitais, nuvens e mudanças no cultivo, é difícil saber quais observações sustentam uma comparação. A rastreabilidade é parte do resultado.
- **0:35–1:20.** Mostre as coortes ANA e a cena comum. São 30 observações no mesmo dia de julho e 29 em novembro. A posição dos pivôs é real e a célula de precipitação continua em escala regional.
- **1:20–2:00.** Explique a cobertura. A coorte de dez tem 119 posições observadas de 120 em 2025. Em 2026, os cinco pivôs históricos têm 49 de 55 posições e novembro permanece parcial para avaliação.
- **2:00–3:15.** Mostre a ablação. Os mesmos pivôs, meses e arquiteturas são comparados com e sem preditores CHIRPS antecedentes. Em 2025, o MAE de NDVI foi de 0,1847 sem chuva e 0,1870 com chuva. A vantagem observada no desenvolvimento não se confirmou no teste.
- **3:15–4:15.** Abra o caso 17373. Isso conecta o resíduo de março e abril com duas cenas reais, qualidade e diferença na grade comum. Explique a decisão de revisão condicionada à persistência e à concordância entre índices.
- **4:15–5:00.** Conclua com o que já existe e o próximo teste. Os dados e a avaliação podem ser reproduzidos. Para decidir causas, faltam registros de cultivo e manejo, medições independentes e validação em outros territórios.

## Demonstração guiada em três minutos

1. Abra `#laboratorio` no WebGIS local. Alterne as coortes de 10, 20 e 30 e leia a legenda de pixels válidos.
2. Troque a cena de 02/07 para 14/11. O mapa mantém a geometria e sinaliza a ausência na segunda data. Em seguida, abra a série de 2025, selecione ANA 17373 e escolha abril.
3. Em avaliação cronológica, mantenha a comparação da contribuição da chuva. Troque para o período fora dos meses do piloto e compare os erros em 45 posições. Em resíduos, confira o sinal, a qualidade mínima e a prioridade.
4. Abra os recortes orbitais de ANA 17373. Use o deslizador de março a abril e examine a imagem de diferença. Mostre os identificadores de cena e a resolução.
5. Baixe o GeoJSON do recorte, ou gere a ficha imprimível. Abra a proveniência para identificar o pacote e o protocolo.

Se faltar internet, use `offline/INICIAR.cmd` do pacote extraído e abra a URL de loopback indicada. O WebGIS empacotado usa seus próprios recursos. Se o computador não tiver Python, use a apresentação PDF e as figuras verificadas para apresentar os mesmos casos.

## Perguntas prováveis

**Os 30 pivôs têm série completa?** A coorte maior tem duas cenas comparáveis, com 30 e 29 aceitos. A série anual completa de calendário é da coorte de dez, com uma lacuna preservada.

**2025 foi um teste cego?** Junho, julho e agosto já haviam sido amostrados no piloto. O protocolo foi congelado antes da avaliação consolidada. O relatório traz uma análise dos demais meses separadamente.

**O que a versão encontrou sobre a chuva?** O ganho de desenvolvimento não se repetiu consistentemente. Isso é um resultado sobre dois preditores e uma coorte pequena. O experimento seguinte pode estudar outras células, temperatura e séries maiores.

**Por que o laboratório marca alguns resíduos e não outros?** Os limites são estimados só em 2024. Se a amostra é insuficiente, o MAD é degenerado ou o limite muda muito ao omitir um mês, o diagnóstico fica inelegível. Qualidade abaixo de 80% recebe revisão própria.

**É possível diagnosticar falha de irrigação?** Os índices mostram variação de reflectância. A confirmação exige informações independentes sobre manejo, equipamento ou água. A demonstração usa o sinal para orientar revisão.

**O que mudou em 2026?** O processamento experimental tratou a saturação definida nos XMLs do PB 05.13 e preservou o estudo anterior. Novembro tem janela parcial e ficou fora das métricas. O ajuste parou em 2024.

**Caxias está sendo monitorada?** O inventário consultado não identificou pivôs no recorte de Caxias. O projeto apresentou o contexto regional, uma investigação separada em Guadalupe e o estudo expandido em São Marcos.
