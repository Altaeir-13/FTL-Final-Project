# Publicação e rollback do AquaClima 2.0

O manifesto do complemento identifica `commit_fontes`, `commit_publico_preparado` e `webgis.sha256`. O ZIP `aquaclima-2.0.0-pages.zip` é o artefato estático autorizado para revisão. A candidata acadêmica permanece em `codex/aquaclima-2.0`. A branch local `codex/aquaclima-2.0-publicacao` contém o commit público preparado, com o mesmo WebGIS e a seleção de arquivos descrita no [escopo de distribuição](distribuicao.md).

## Estado de partida verificado em 28 de novembro de 2026

| Referência | Estado observado |
|---|---|
| `main` pública | `ad107d0c29c63ad9eb9f91a5970d96906676e3df`. Nenhuma proteção clássica ou regra de branch aplicável foi retornada na consulta pública. |
| PR #4 | Aberto e sem conflito, `d899f76f3a652a5e4f4e683ecc847e63a0e47ca4`. A CI `44075135131` aprovou ciência e frontend, com deploy ignorado. O head já integra a ancestralidade do Ciclo 06 e da árvore pública preparada. |
| GitHub Pages | O deployment `7850942352` do workflow `44067496065` concluiu com sucesso. O ambiente `github-pages` permite somente `main`. O endpoint de configuração Pages retornou 404 sem autenticação. Confira a fonte GitHub Actions no painel de administração antes de publicar. |
| Site servido | Versão 1.1.0. Os 24 arquivos de runtime conferiram byte a byte com a evidência histórica. O ZIP de rollback inclui esses bytes e o marcador vazio `.nojekyll`, tratado à parte pelo Pages. |

[PR #4](https://github.com/Altaeir-13/FTL-Final-Project/pull/4) · [CI do PR #4](https://github.com/Altaeir-13/FTL-Final-Project/actions/runs/44075135131) · [Deployment 1.1.0](https://github.com/Altaeir-13/FTL-Final-Project/actions/runs/44067496065) · [Configuração Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Sequência após autorização

1. Verifique os checksums do complemento e do ZIP do Pages. Extraia o `MANIFESTO.json` do complemento. Use um clone de revisão com a branch pública preparada. Confirme que `main` permanece no commit de partida e que o PR #4 preserva seu head. Se houver nova revisão remota, revise o conjunto novamente antes de aprovar.
2. Depois de autorização para push e PR, suba somente `codex/aquaclima-2.0-publicacao` e abra um PR para `main`. O PR #4 já está contido pelo ancestral comum. Registre a inclusão no PR novo e trate o PR anterior de acordo com a decisão do responsável.
3. Aguarde a CI do PR e a aprovação do responsável. Use merge commit com a opção `--match-head-commit`. Conserve o commit único de integração para rollback. Compare a árvore de `main` após o merge com a árvore pública aprovada. A atualização de `main` pelo novo workflow executa CI. A publicação depende de acionamento manual separado.
4. Após autorização explícita de deploy, acione `webgis.yml` em `main`, informando o commit da integração e o SHA-256 do WebGIS. O workflow refaz os testes, compara ambas as entradas e carrega apenas `web/dist`. Se o hash divergir, revise a origem da diferença e preserve o artefato local aprovado.
5. Execute [a homologação diretamente no Pages](homologacao-publica.md). Depois da aprovação pública e autorização de release, crie `v2.0.0` no commit efetivamente servido. Anexe o ZIP estático, o inventário e checksum, o complemento adequado, o DOCX/PDF e o PPTX/PDF conforme a decisão de distribuição. Os materiais já disponíveis no complemento podem ser entregues por esse único anexo para evitar duplicação. Use [as notas preparadas](notas-2.0.0.md).

### Comandos de revisão e publicação

Use o manifesto extraído e a variável `$zipPages` preenchida com o caminho do artefato aprovado. Execute os comandos remotos somente com a autorização da etapa correspondente. Os comandos abortam se o Git identificar divergência. `$pr` é o número do novo PR após criação.

```powershell
$m = Get-Content -Raw -LiteralPath $manifesto | ConvertFrom-Json
$candidato = $m.commit_publico_preparado
$shaWebgis = $m.webgis.sha256
$mainAnterior = 'ad107d0c29c63ad9eb9f91a5970d96906676e3df'
python scripts/verify_aquaclima6_release.py pages $zipPages $shaWebgis
if ($LASTEXITCODE -ne 0) { throw 'Artefato divergente' }
git fetch origin main
if ($LASTEXITCODE -ne 0 -or (git rev-parse origin/main) -ne $mainAnterior) { throw 'Base pública mudou' }
git merge-base --is-ancestor origin/main $candidato
if ($LASTEXITCODE -ne 0) { throw 'Candidata tem outra base' }
git merge-base --is-ancestor d899f76f3a652a5e4f4e683ecc847e63a0e47ca4 $candidato
if ($LASTEXITCODE -ne 0) { throw 'Alterações do PR 4 ausentes' }

# Após autorização de push e abertura de PR
git push origin codex/aquaclima-2.0-publicacao
gh pr create --base main --head codex/aquaclima-2.0-publicacao --title 'AquaClima 2.0.0' --body-file docs/ciclo06/notas-2.0.0.md
gh pr checks $pr --watch

# Após aprovação e autorização de merge
gh pr merge $pr --merge --match-head-commit $candidato
git fetch origin main
$integrado = git rev-parse origin/main
git diff --exit-code $candidato $integrado
if ($LASTEXITCODE -ne 0) { throw 'Árvore integrada diverge da aprovada' }

# Após autorização específica de deploy
gh workflow run webgis.yml --ref main -f "approved_commit=$integrado" -f "artifact_sha256=$shaWebgis"
```

Após homologação e autorização da release, use `gh release create v2.0.0 $zipPages $checksums $zipComplemento --target $integrado --title 'AquaClima 2.0.0' --notes-file docs/ciclo06/notas-2.0.0.md`. Guarde o identificador do run aprovado e a associação entre commit, tag, edição e SHA-256.

## Rollback autorizado para 1.1.0

O fingerprint estático da 1.1.0 é `30c96116b9f84daa8dfee0fe4fa3dbd4a7457d2895524d423e56c44f89f8ba3f`. O arquivo `rollback/aquaclima-1.1.0-pages-rollback.zip` e seu recibo ficam no complemento. Preserve a 2.0 e suas provas no Git e nos arquivos de release.

Para regressão imediata, com `main` ainda no merge da 2.0, use uma branch de correção e reverta esse merge com primeiro pai. O primeiro pai precisa ser o commit 1.1.0 verificado. A reversão mantém o histórico e restaura a árvore que produziu a 1.1.0. Em um ambiente limpo, compile a reversão e compare o fingerprint com o ZIP de rollback antes de aprovar a integração. O workflow 1.1.0 voltará a publicar em atualizações de `main`. A autorização de rollback deve abranger esse deploy. Se `main` mudou após a integração, revise a reversão junto às mudanças posteriores e verifique o mesmo artefato estático antes da publicação.

```powershell
# Em um clone de revisão limpo, após autorização do rollback
git fetch origin main
if ((git rev-parse origin/main) -ne $integrado) { throw 'Há alterações posteriores em main' }
if ((git rev-parse "$integrado^1") -ne $mainAnterior) { throw 'Primeiro pai inesperado' }
git switch -c codex/rollback-aquaclima-1.1.0 origin/main
git revert -m 1 $integrado
git diff --exit-code $mainAnterior HEAD
if ($LASTEXITCODE -ne 0) { throw 'A reversão diverge da árvore 1.1.0' }
npm.cmd --prefix web ci
npm.cmd --prefix web run build
node web/scripts/verify-dist.mjs
```

Compare o resultado do build ao fingerprint da 1.1.0. Após a integração autorizada do rollback, confira os 24 arquivos, o manifesto 1.1.0 e os 25 cenários do Edge a partir da árvore antiga, diretamente no endereço público. Use a cópia do `VERIFICAR.py` no complemento para comparar o ZIP arquivado com os bytes servidos. Registre horário, origem da regressão, run e HTTPS restaurado.
