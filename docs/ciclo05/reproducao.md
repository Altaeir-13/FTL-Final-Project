# Reprodução científica e conferência do AquaClima 2.0

## Verificar o acervo entregue

Com Python 3.10 ou posterior, execute `python VERIFICAR.py` depois de extrair o ZIP. O verificador lê cada arquivo do inventário, o manifesto da candidata e os identificadores da edição científica e de apresentação. `python VERIFICAR.py <arquivo.zip>` também verifica o CRC do ZIP e o SHA-256 do arquivo completo.

Em `offline/FTL-Final-Project/lab/cycle04/`, o histórico, as janelas de 2026, métricas, resíduos, transferência, radar e recortes orbitais pertencem à edição consolidada. Em `lab/cycle05/`, as vistas de produto referenciam o inventário do Ciclo 04. O manifesto de calibração, as tabelas e as imagens permitem rastrear as seleções exibidas. A referência prospectiva de dezembro fica em `science/emissao-prospectiva/` e deve ser conferida somente por leitura.

## Reproduzir os derivados e os materiais

No checkout completo, o Python científico usa 3.12 e o `uv.lock`. Os caminhos abaixo são relativos à raiz do projeto. O cache científico original é necessário para reproduzir bandas, janelas de satélite e a consolidação de dados. As vistas já derivadas estão no pacote e carregam seus hashes de origem.

```powershell
uv sync --locked --python 3.12 --group dev
uv run --no-sync python -m pytest -q
npm.cmd --prefix web ci
npm.cmd --prefix web test
npm.cmd --prefix web run build
npm.cmd --prefix web run verify:dist
```

O preparo de vistas usa os hashes dos insumos e bloqueia HTTP durante a leitura local das grades orbitais. Para reexecutar somente essa etapa com os caches disponíveis, use `uv run --no-sync python scripts/prepare_aquaclima5_views.py`. `scripts/generate_aquaclima5_figures.py` lê os inventários versionados e reproduz as figuras científicas. A reprodução completa do Ciclo 04 usa o roteiro `scripts/reproduce_aquaclima4_science.ps1` com os caches e configurações do checkout original.

## Validar no navegador isolado

O WebGIS do pacote usa o servidor Python de loopback. O ensaio automatizado `node web/scripts/check-offline-cycle05.mjs <pasta-extraida> <recibo.json>` sobe o próprio servidor extraído, confronta os bytes servidos, bloqueia rede externa e repete as trocas de camada em contextos frios do Edge antes da suíte integral. O AppTest `scripts/check_aquaclima5_streamlit.py` aponta para `science/scripts/streamlit_aquaclima2.py` na extração. Dependências do AppTest devem estar instaladas ou no cache local. O [relatório científico](relatorio.md) documenta o escopo dos resultados.
