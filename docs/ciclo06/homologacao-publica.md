# Homologação do WebGIS público

Estado inicial do Ciclo 06: **pendente de publicação autorizada**. Execute no endereço HTTPS do Pages logo após o workflow autorizado concluir. Use o `webgis.sha256` do manifesto da candidata e o commit efetivo do job de Pages. Preserve, com o relatório de QA, os logs, as quatro fichas exportadas, as capturas e o resultado abaixo.

## Verificação dos bytes e da edição

1. Confirme no workflow que o commit em `main` corresponde à árvore pública revisada e que a verificação do SHA-256 passou antes de carregar o artefato. Anote o ID do run e a URL do deployment.
2. Compare o ZIP estático aprovado com os bytes servidos. O verificador exige HTTP 200, URL final idêntica e bytes iguais para cada arquivo de runtime. O `.nojekyll` pode retornar 404. Confirme também os bytes da página na raiz do subcaminho e do `index.html`.

```powershell
python scripts/verify_aquaclima6_release.py pages $zipPages $shaWebgis --publico
```

3. Confira no HTML servido `aquaclima-release=2.0.0-ciclo06`, o manifesto público `data/manifest.json` e os inventários `lab/cycle04/manifest.json` e `lab/cycle05/manifest.json`. O segundo e o terceiro devem corresponder aos SHA-256 registrados no complemento. Abra **Licenças e atribuições** e confira `NOTICE.txt`.

## Edge no endereço publicado

Na árvore pública revisada, com Node 22 e Microsoft Edge instalado, execute os testes diretamente no Pages. Guarde a saída integral e o JSON do Playwright. Confirme zero falhas, zero saltos e zero testes instáveis. A variável `PLAYWRIGHT_BASE_URL` desativa o servidor local da configuração de testes.

```powershell
Push-Location web
npm.cmd ci
$env:PLAYWRIGHT_BASE_URL = 'https://altaeir-13.github.io/FTL-Final-Project/'
$env:PLAYWRIGHT_CHANNEL = 'msedge'
Remove-Item Env:PLAYWRIGHT_OFFLINE_NETWORK -ErrorAction SilentlyContinue
$env:PLAYWRIGHT_JSON_OUTPUT_FILE = 'test-results/pages-edge.json'
npm.cmd run test:browser -- --reporter=line,html,json
Pop-Location
```

| Percurso | Resultado a confirmar |
|---|---|
| Desktop e mobile | 320, 390, 768, 1.024, 1.440 e 1.920 px. Foco visível, navegação por teclado e controles dentro da tela. Registre em separado o aparelho físico. |
| Mapa e filtros | 30 pivôs em São Marcos e dez na coorte de Guadalupe. Região, mês, índice, busca e elegibilidade sincronizados com lista, mapa e CSV/GeoJSON. |
| Investigação | ANA 8087, ANA 12957 e Guadalupe. Conferir séries, qualidade, lacunas, clima, resíduos e atribuições com os inventários. |
| Óptico e comparador | ANA 8087, 07/07 e 10/10/2026. RGB, falsa cor, NDVI e NDMI decodificados. Deslizador e lado a lado. Área comum 53,08 ha e 1.327 pixels. Conferir escala fixa e ±0,6 complementar, barras e ausência de saturação na escala complementar. |
| Radar e laboratório | Valores VV/VH, datas, intervalos e qualificação exploratória. Modelos, anomalias, transferência e abstenções coerentes com o recorte e a edição. |
| Fichas e links | Gere as fichas no Pages. Abra os hyperlinks HTTPS em novo contexto e compare identificador, região, pivô, cenas, filtros, escala, modo, posição e hashes com a seleção de origem. Confira impressão A4 e que nenhuma ficha aponta para loopback. A edição divergente deve pedir decisão explícita. |
| Demonstração | Percorra as etapas curta e completa do início ao fim. Exporte uma ficha, avance, volte e encerre. A seleção anterior deve ser restaurada. |
| Erros e atribuições | Os testes simulam arquivo ausente, bytes divergentes e 503 no navegador. Confirme erro visível, tentativa de recuperação e abstenção de exibir dado inválido. Inspecione citações ANA, IBGE, Copernicus, CHIRPS, NASA POWER e avisos de licença. |

## Critérios de decisão

**Bloqueante imediato** se o commit, SHA-256, identidade científica ou qualquer byte de runtime divergir, houver exposição de artefato privado, uma seleção aparecer com dados de outro recorte, um link público reabrir a edição errada, ou um controle principal ficar inacessível no desktop ou mobile. Capture a evidência, suspenda a release pública e solicite a autorização de restauração da 1.1.0.

**Falha de disponibilidade ou de fluxo** requer duas confirmações em contextos novos do Edge, com cache limpo, separadas por cinco minutos. Se persistir HTTP 404/5xx em recurso obrigatório, erro de execução, impossibilidade de navegar, de comparar ou de exportar ficha coerente, aplique o rollback autorizado. A resposta do marcador `.nojekyll` e falha isolada de fonte bibliográfica externa ficam registradas como verificações separadas.

Registre homologação concluída somente com comparação integral de bytes e cenários obrigatórios aprovados. A verificação em aparelho físico, leitor de tela dedicado, PowerPoint, projetor e ensaio oral tem registro próprio.
