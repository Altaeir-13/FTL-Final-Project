# AquaClima 2.0 · Ciclo 05

## Candidata profissional

A branch começou limpa em `2a63130`, imediatamente após a candidata `ea5ec28`. A auditoria inicial abriu esse build no Edge e documentou as seis larguras e os estados obtidos por respostas controladas. A revisão usou as diretrizes registradas no pedido e na documentação dos ciclos. O checkout não continha um arquivo independente com o título *Master Development Directive*.

- `bd6d5a1` — capturador e diagnóstico inicial. [Auditoria inicial](aquaclima-2-ciclo-05-auditoria.md).
- `b889c47` — navegação de produto, mapa territorial, séries e clima, compartilhamento com identidade, comparador, fichas e demonstrações. As duas escalas do delta vêm da grade e da máscara já verificadas.
- `19b0b2e` — regressão do verificador para comparações JavaScript minificadas e captura cartográfica em escalas em que os polígonos ficam representados por pontos.

O WebGIS continua lendo os inventários científicos consolidados. `web/lab/cycle05/` reúne apresentações derivadas com proveniência e identidade próprias. A geometria mantém as coordenadas originais e publica somente os atributos necessários à investigação. Os valores de Guadalupe foram selecionados do calendário mensal de 2025 após conferência do hash publicado. O [relatório editável em Markdown](ciclo05/relatorio.md) explica o desenho, os resultados e os limites. [Identidade visual](ciclo05/identidade.md) · [Roteiros](ciclo05/roteiros.md) · [Visão Climate Tech](ciclo05/resumo-executivo.md) · [Publicação e rollback](ciclo05/publicacao.md).

### Retomada local

```powershell
git status --short --branch
npm.cmd --prefix web run build
npm.cmd --prefix web test
.\.venv\Scripts\python.exe -m pytest -q
node web/scripts/capture-cycle05.mjs depois
```

O pacote independente é construído por `scripts/prepare_aquaclima5_delivery.py`. Abra o [guia do ZIP](../entrega/aquaclima-2-ciclo05/LEIA-ME.md) para ver a navegação offline e o Streamlit. As instruções de publicação ficam condicionadas à autorização explícita.

## Abertura de uma investigação compartilhada

O ponto de partida é a candidata do Ciclo 04 em `ea5ec28`. Nas capturas da demonstração, a interface mostrou a utilidade de chegar ao mesmo recorte com a seleção já carregada. O laboratório agora oferece **Link deste recorte** em Anomalias, Observatório, Centro orbital e Sentinel-1. O endereço abre a área correspondente, restabelece pivô e índice e verifica a edição científica antes de mostrar resultados. Em Anomalias, o link retém o mês. No Centro orbital, retém camada e posição do comparador.

Quando a edição indicada no endereço diverge da disponível, a interface pede uma escolha explícita antes de abrir o recorte atual. O link só envolve arquivos e identificação da edição servidos pela aplicação. A candidata reproduzível do Ciclo 04 está registrada no próprio commit e em seu pacote offline. [Entrega do Ciclo 04](../entrega/aquaclima-2-ciclo04.zip) · [Recibo isolado](../entrega/aquaclima-2-ciclo04-verificacao.json).

O primeiro teste de reabertura revelou que a normalização de endereços removia os parâmetros novos. O contrato de URLs foi estendido aos valores válidos do recorte. O Edge reabriu ANA 8087 com NDMI e a mesma posição do controle, detectou uma edição divergente e abriu a edição disponível após escolha explícita. Passaram os quatro cenários focados e os 67 testes JavaScript.

As próximas verificações de produto são comparar o tempo para iniciar uma investigação no desktop e em viewport móvel, revisar a leitura das séries em telas estreitas e testar a recuperação de contexto em fichas enviadas a outro usuário. As evidências e a nomenclatura científica do Ciclo 04 seguem como base das avaliações de experiência.

```powershell
npm.cmd --prefix web run build
$env:PLAYWRIGHT_CHANNEL = 'msedge'
$env:PLAYWRIGHT_OFFLINE_NETWORK = '1'
npm.cmd --prefix web run test:browser -- cycle04.spec.js
```
