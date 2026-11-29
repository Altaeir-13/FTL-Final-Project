# Demonstração do AquaClima 2.0 · Ciclo 03

## Roteiro de quatro minutos

1. No laboratório, selecione **Série anual 2025** e o pivô **ANA 17373**. Mostre a geometria e o mês da observação.
2. Abra **Experimentos e evidências do Ciclo 03**. Compare as coortes 10, 20 e 30. Alterne para **Mês** e **Célula CHIRPS**. Uma posição pivô-mês pode reunir mais de uma cena aceita. Lacunas processadas e lotes pendentes têm contagens distintas.
3. Em **Protocolo**, passe de **Temporal · pivôs conhecidos** para **Espaço-temporal · célula e ano inéditos**. Compare **Ridge harmônica** e **Ridge com chuva**. A tabela usa as mesmas posições para as duas estimativas. Mostre a agregação por célula.
4. Abra **Resíduos do histórico ampliado** e compare as estimativas de 2025. Selecione ANA 12910 no filtro principal e abra **Camadas e diferença orbital**. Use o controle deslizante entre as duas datas de 2024. O par compartilha 1.902 pixels válidos, equivalentes a 76,08 ha na grade de 20 m.

Use **CSV de cobertura** para exportar o recorte exibido. Em **CSV de métricas**, o arquivo inclui protocolo, coorte, método e nível de agregação. **Baixar ficha orbital** incorpora imagens verificadas, contexto mensal e proveniência em HTML imprimível.

## Perguntas da banca

- **A chuva melhora o modelo?** O contraste depende do recorte e da disponibilidade das covariáveis. A avaliação de 2025 do Ciclo 02 encontrou maior MAE com chuva. O Ciclo 03 avalia separadamente desempenho em pivôs conhecidos, pivôs inéditos e células inéditas, usando apenas o desenvolvimento de 2022–2024.
- **Por que o mapa de diferença usa uma área menor que o pivô?** Cada pixel precisa estar dentro do polígono e passar pelas máscaras nas duas datas. As áreas, distribuições e diferenças usam esse mesmo conjunto comparável.
- **É possível identificar uma falha de irrigação?** A análise identifica desvios espectrais para investigação. A identificação de uma falha exige evidência independente de campo ou operação.
- **O laboratório já funciona como previsão operacional?** As comparações são retrospectivas. Um ensaio operacional exigirá registrar as datas reais de disponibilidade dos produtos climáticos e congelar o protocolo para observações futuras.

## Contingência offline

Extraia o pacote, execute `offline/INICIAR.cmd` no Windows ou `python3 offline/servir.py` no terminal e abra `http://127.0.0.1:4173/FTL-Final-Project/#laboratorio`. O laboratório, as tabelas, a cartografia local e as imagens verificadas ficam no pacote. O PDF da apresentação permite seguir o roteiro sem iniciar o servidor.

Veja o [relatório de execução](aquaclima-2-ciclo-03.md) e o [adendo científico](aquaclima-2-adendo-ciclo-03.md).
