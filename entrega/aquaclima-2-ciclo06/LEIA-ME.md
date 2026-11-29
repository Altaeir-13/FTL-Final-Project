# Entrega AquaClima 2.0 Ciclo 06

A candidata `2.0.0-ciclo06` usa o ZIP homologado do Ciclo 05 como base. O complemento traz o WebGIS atualizado e os materiais desta revisão. Os dois ZIPs mantêm inventários próprios.

## Apresentar e entregar

| Tarefa | Arquivos |
|---|---|
| Apresentar | `materiais/apresentacao-ftl.pptx` e PDF de contingência. `docs/roteiro.md` indica a sequência de slides para cinco minutos e a demonstração de três minutos. |
| Demonstrar | WebGIS offline e `materiais/ficha-orbital-ana-8087.pdf`. A ficha HTML autônoma correspondente permite copiar o trecho de reabertura. Há fichas mensais de ANA 8087 e ANA 12957 e uma ficha de cenas do primeiro piloto de Guadalupe. |
| Entregar | `materiais/relatorio-cientifico.pdf`, o DOCX editável, os slides, a matriz de aderência, o resumo Climate Tech da base e o recibo. |
| Reproduzir | WebGIS estático montado, código e configurações em `science/`, inventários, instruções em `docs/ciclo05/reproducao.md`. O Git registra os commits das fontes e da distribuição. |
| Publicar após autorização | `docs/publicacao.md`, `docs/homologacao-publica.md`, `docs/notas-2.0.0.md` e o ZIP estático identificado no manifesto. A pasta `rollback/` do complemento contém o ZIP e o recibo da versão 1.1.0. |

## Montar e abrir o WebGIS offline

Mantenha os ZIPs do Ciclo 05 e do complemento na mesma pasta. Confira os SHA-256 externos. Extraia o complemento em pasta nova. A partir dessa extração, em um terminal PowerShell, execute com Python 3.10 ou superior. Ajuste os caminhos relativos conforme a pasta de extração.

```powershell
python VERIFICAR.py montar ..\aquaclima-2-ciclo05.zip ..\aquaclima-2-ciclo06-complemento.zip ..\AquaClima-2-Ciclo06
Set-Location ..\AquaClima-2-Ciclo06
python offline\servir.py
```

No Windows, `offline/INICIAR.cmd` também abre o servidor. Use a URL impressa no terminal. Para escolher outra porta, defina `AQUACLIMA_OFFLINE_PORT` antes de iniciar. Para reabrir uma ficha local, copie o trecho a partir de `?` após a barra final da URL servida. Esse trecho preserva a seleção, os hashes e os parâmetros do comparador mesmo em outra porta.

Para Streamlit, com Streamlit 1.67.0 e pandas instalados ou disponíveis no cache, use o terminal na pasta montada. O painel lê o acervo estático da mesma edição.

```powershell
python -m streamlit run science/scripts/streamlit_aquaclima2.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

A análise óptica e os mapas usam as fontes e as licenças registradas em `offline/FTL-Final-Project/NOTICE.txt`. `MANIFESTO.json` e `RECIBO.json` identificam acervo, WebGIS, materiais e testes. Use o `SHA256SUMS.txt` da extração do complemento para conferir seus arquivos de origem.
