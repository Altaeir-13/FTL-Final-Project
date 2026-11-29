# Proposta de publicação do AquaClima 2.0

## Branches e revisão remota

Na consulta pública de 28/11/2026, `main` e `origin/main` apontavam para `ad107d0c29c63ad9eb9f91a5970d96906676e3df`. A versão pública serviu o manifesto 1.1.0 com SHA-256 `69fb2f8083daaf2cc8bcb4b062bb922d36b40ea849468b778d3397aae1ae49b8`, igual ao arquivo local. A referência remota `codex/aquaclima-2.0` não apareceu na consulta e não havia PR público dessa branch. O PR de materiais da versão anterior segue aberto e separado. [PR 4](https://github.com/Altaeir-13/FTL-Final-Project/pull/4).

O Ciclo 05 depende da candidata científica `ea5ec28` e dos links iniciados em `2a63130`. Os commits seguintes registram auditoria inicial, integração de produto, materiais e correções de homologação. Leve a cadeia revisada à prévia e mantenha o identificador do build usado no ZIP. A referência `webgis_commit` está no `MANIFESTO.json`. O commit da entrega pode acrescentar apenas documentação, provas e arquivos empacotados depois da geração do build.

## Preparação da candidata

A publicação deve usar o build estático que corresponde ao manifesto da candidata local. O WebGIS 1.1.0 e o pacote homologado do Ciclo 04 são os pontos de retorno. A versão científica do Ciclo 04 continua identificada pelos mesmos manifestos e pelo hash `b9366ac7496115467ffd59d798dfd886b12f33d4edd0520a817a01547badbb1b` do histórico.

1. Identificar o commit e o artefato do deployment efetivamente servido em produção. O último ponto conhecido é `ad107d0c29c63ad9eb9f91a5970d96906676e3df`. Arquivar o build estático 1.1.0, seu SHA-256 e suas URLs antes de mudar o canal público.
2. Conferir o ZIP do Ciclo 05, as variantes da ficha e os testes em um ambiente extraído. Validar os links compartilhados em subcaminho e a diferença de edição. Conferir atribuições das fontes, licenças, ausência de assinatura temporária e caminhos privados.
3. Após aprovação específica, disponibilizar a candidata em um endereço de prévia com subcaminho estável. Repetir a auditoria dos bytes servidos, os fluxos Edge e os casos de retorno. Fixar as versões científicas usadas pelos links.
4. Autorizar a promoção da candidata para a versão 2.0 em revisão humana. O workflow deploy só publica em `main`. Registre o manifesto servido, o commit, o horário, o artefato e o resultado dos testes públicos após a promoção.

## CI e compatibilidade com Pages

Abra PR revisável somente após autorização. Confira o ancestral comum, resolva conflitos em branch de revisão e preserve os snapshots e as rotas da 1.1.0 conforme o plano. No workflow, os jobs de ciência e frontend validam Python, contratos, build, integridade e cenários de navegador. Um merge que atualiza `main` pode acionar a publicação automaticamente. Coordene essa autorização antes do merge e confira a proteção do ambiente `github-pages` na configuração efetiva do repositório.

O artefato publicável é `web/dist`, com base `/FTL-Final-Project/` e `.nojekyll`. O build verificável fica em torno de 18,5 MB. O ZIP de demonstração e os materiais para banca são anexos de release. Os testes pós-deploy devem consultar o subcaminho público diretamente e confrontar os bytes de cada recurso servido com o build aprovado. O marcador `.nojekyll` é verificado no artefato. Em seguida, repita mapa, troca de região, compartilhamento com edição divergente, comparação orbital, radar, exportação e visualização móvel.

## Licenças, atribuições e segurança

- O código do projeto conserva a licença MIT. Geometrias identificam ANA/SNIRH 2022, e a cartografia de contexto identifica IBGE. Use as indicações de origem no mapa e no manifesto. [Catálogo ANA](https://portal1.snirh.gov.br/server/rest/services/SFI/PIVOS_2022_SNIRH/MapServer/0).
- Preserve a atribuição Copernicus nos derivados Sentinel-2, com o ano da aquisição. A coleção Sentinel-1 RTC declara CC BY 4.0, com Catalyst no processamento, Microsoft na hospedagem e licenciamento e origem ESA/Copernicus. [Termos Copernicus](https://dataspace.copernicus.eu/terms-and-conditions) · [Coleção RTC](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc).
- Mantenha a referência de CHIRPS v3 Final e NASA POWER MERRA-2 nos dados de clima e nos materiais que os citam. [CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) · [NASA POWER](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/).
- Confirme que o artefato publicado contém apenas os arquivos do manifesto. Use os derivados verificados e exclua caches de aquisição, assinaturas temporárias e caminhos privados. O servidor de demonstração vincula somente `127.0.0.1`. As fichas orbitais locais incorporam os PNGs verificados e usam uma política de conteúdo restrita.

## Versionamento e notas da release

A candidata local usa a identificação `2.0.0-ciclo05`. Após promoção autorizada, fixe `v2.0.0` no commit aprovado e anexe ZIP, checksums, recibo, relatório e apresentação. As notas incluem observatório com duas regiões, investigação com contexto preservado, novos links identificados, comparador de resolução original, escala complementar, fichas imprimíveis, demonstrações e homologação offline. Registre o corte de 26/11, as limitações de 2025 pós-exposição, os limites agronômicos e a inexistência de avaliação da referência prospectiva.

## Retorno à versão 1.1.0

Restaure o artefato estático arquivado de 1.1.0 em uma publicação aprovada. Se a equipe optar por rollback via Git, use um commit ou reversão revisada com o mesmo conteúdo do build arquivado. Compare o inventário público e valide as URLs da 1.1.0 novamente. Preserve a candidata 2.0 com seus ZIPs e provas para auditoria. Um link que dependa da edição em revisão deve abrir o pacote correspondente. As aplicações do Ciclo 05 bloqueiam a substituição silenciosa de uma edição compartilhada.

## Autorizações

Seleção do destino de prévia, push e PR remoto, merge definitivo, promoção pública, rollback público e envio formal ao Future Tech Leaders seguem sob autorização do responsável. A entrega offline local permite ensaio e revisão após a extração.
