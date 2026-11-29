# AquaClima 2.0 · Demonstração do Ciclo 04

## Percurso de sete minutos

1. **Território, 45 segundos.** Abra o Laboratório 2.0 e mostre a bacia e seus 30 polígonos ANA. Abra **Observatório e experimentos do Ciclo 04**, compare as duas edições na tabela de cobertura e use **Explorar o caso ANA 8087**. O atalho seleciona o mesmo pivô no laboratório e no observatório. A lacuna mensal continua visível no CSV.
2. **Metodologia, 90 segundos.** Em **Modelos**, selecione primeiro pivôs conhecidos e depois célula e ano inéditos. Mostre o denominador comum do MAE. Troque para o replay de 2025 e leia a classificação retrospectiva. Use a distinção entre célula CHIRPS e pivô para explicar a dependência espacial.
3. **Investigação, 90 segundos.** Abra **Anomalias** no NDVI. Mostre ANA 12957 em agosto de 2025, concordante, e ANA 16708 em maio de 2025, exclusivo da Ridge harmônica. São exemplos com chaves, suporte, qualidade e resíduos conferidos. Use **Baixar ficha de resíduos** e confira os mesmos pivô e mês no HTML.
4. **Evidência orbital, 90 segundos.** Volte ao caso ANA 8087. Compare julho e outubro de 2026 e use as setas no controle deslizante. Consulte o mapa de diferenças e os percentis nas duas datas. Troque para RGB e baixe a ficha local, que incorpora imagens, precipitação mensal, mediana histórica, desvio sazonal e proveniência.
5. **Observatório e radar, 75 segundos.** Em **Observatório**, aponte o corte de novembro e a emissão reservada de dezembro. Em **Sentinel-1**, compare passagens da mesma órbita e veja o par por data. Apresente **Guadalupe** como teste de transferência em dois territórios observados, com erro documentado e amostra regional limitada.

## Contingência offline

Extraia o ZIP e execute `offline/INICIAR.cmd`. O atalho usa Python local e serve o WebGIS em `http://127.0.0.1:4173/FTL-Final-Project/#laboratorio`. Use o ponteiro ou Tab para abrir o painel do Ciclo 04. As páginas, cartografia, imagens e dados necessários ficam no ZIP. Com a porta ocupada ou sem Python, apresente o PDF da apresentação e abra os CSVs de `offline/FTL-Final-Project/lab/cycle04/` para mostrar as chaves da análise. A apresentação editável conserva tabelas nativas.

## Perguntas da banca

- **Por que fevereiro de 2022 não aparece como recuperado?** O lote usa os produtos PB 05.10 do tile auditado que intersectavam as lacunas. Cada mês tem uma situação verificável. A qualidade óptica restringe a cobertura efetiva.
- **O clima melhora a previsão?** Depende do protocolo, suporte, índice e período. Mostre o MAE comum das variantes da Ridge. O contraste avalia contribuição preditiva das variáveis disponíveis. O projeto ainda carece de registros independentes de cultura e manejo.
- **As árvores foram escolhidas porque venceram em 2025?** Os hiperparâmetros foram fixados como contraste exploratório. O replay de 2025 continua pós-exposição, e o relatório preserva as variações de desempenho entre protocolos.
- **Por que 704 e 678?** Entre as 704 posições-índice modeladas no Ciclo 03, 14 não atingiram o corte de 80% e 12 tiveram abstenção harmônica. A auditoria contém as chaves exatas.
- **A concordância confirma uma falha?** Ela mede estabilidade entre duas referências estatísticas. Eventos agronômicos exigem confirmação independente.
- **O radar mede umidade de solo do pivô?** O piloto mede gamma zero RTC em VV e VH. A morfologia do dossel, a geometria e as condições de superfície influenciam o sinal. O acervo RTC usado não traz dados locais de incidência para fusão por pixel.
- **Por que dezembro está ausente?** A referência foi emitida antes do mês-alvo. A avaliação depende de observações elegíveis efetivamente disponíveis e de um artefato separado da emissão.

## Produto e sequência de validação

O fluxo verificável permite a um técnico delimitar o caso, revisar qualidade e evidências orbitais e compartilhar uma ficha com a origem dos números. Hipóteses de uso incluem triagem de vistorias e organização de investigações para equipes de agronomia, cooperativas ou gestão de bacias. Para validar demanda e custo operacional, meça tempo de revisão por caso, taxa de abstenção, custo de regeneração e concordância com vistorias independentes sob protocolo registrado. A demonstração não quantifica economia hídrica ou retorno financeiro. [Visão de produto](aquaclima-2-produto.md).
