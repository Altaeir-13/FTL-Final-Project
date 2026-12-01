# AquaClima na apresentação do Future Tech Leaders

Prévia local de 1º de dezembro de 2026 na branch `codex/aquaclima-experiencia-simplificada`.

## Abrir a prévia

Execute os comandos a partir da raiz do checkout com as dependências do WebGIS instaladas.

```powershell
Set-Location .\web
npm.cmd run build
npm.cmd run preview
```

Abra o endereço abaixo no navegador e mantenha o terminal do servidor aberto. O servidor fornece as páginas, mapas, dados e imagens pelo próprio computador. A demonstração funciona com a Internet desconectada. [Abrir prévia local](http://127.0.0.1:4173/FTL-Final-Project/)

## Roteiro oral

| Tempo | Clique | O que dizer |
| --- | --- | --- |
| 0:00–0:30 | Abra **Início**. Mostre a imagem e clique em **Explorar áreas estudadas**. | “O AquaClima investiga mudanças na vegetação irrigada juntando imagens de satélite, clima e padrões históricos. São Marcos, entre Goiás e Minas Gerais, é o estudo principal, com 30 pivôs. Em Guadalupe, aplicamos o método a dez pivôs em um teste regional de 2025. Caxias faz parte da motivação territorial.” |
| 0:30–1:25 | Na navegação, clique em **Início** e depois em **Investigue um exemplo real — ANA 8087**. Aponte para as imagens e desça até as barras. | “Este é o mesmo pivô em duas datas. Nas imagens de julho e outubro, o índice de vegetação caiu de 0,616 para 0,153 na área comparável de 53,08 hectares. Cada imagem registra um dia. Outubro, considerando as imagens aceitas do mês, deu 0,172, perto do padrão de outros outubros de 0,177. A chuva estimada passou de 1,8 para 142,3 milímetros. Para explicar a mudança, precisaríamos de registros de cultura, manejo e irrigação e de uma verificação em campo.” |
| 1:25–2:00 | Clique em **Conhecer os resultados da pesquisa** ao fim do caso. Aponte para os quadros da chuva e dos modelos. | “O histórico muda a leitura das imagens. Incluir chuva ajudou no teste de Guadalupe e aumentou o erro em São Marcos. O melhor modelo mudou conforme o teste. O radar acrescentou outra forma de observar em um piloto. A plataforma organiza essas evidências para orientar o que vale investigar.” |

Se perguntarem pela ficha original, abra **Detalhes científicos e ficha original** no caso ANA 8087, clique em **Abrir comparador e ficha orbital original** e selecione **Baixar ficha orbital de 2026**.

## Cartografia

A prévia usa a malha estadual do IBGE e os contornos dos pivôs da ANA que já faziam parte do acervo. O mapa regional inclui escala, norte, coordenadas e o contorno da bacia em São Marcos. O serviço padrão de tiles do OpenStreetMap veda o empacotamento offline. Natural Earth permite redistribuição, mas acrescentar outro acervo cartográfico exigiria empacotamento e revisão nesta entrega. [Malhas do IBGE](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/) · [Política de tiles do OpenStreetMap](https://operations.osmfoundation.org/policies/tiles/) · [Termos do Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/)

## Integridade científica

A tag `v2.0.0` continua apontando para `b921b85786131804b38272a8b933a3ce9035e86b`. Os diretórios de dados, configurações, código científico, pacotes WebGIS e evidências foram comparados com a base `2431945`. A referência de dezembro continua com os dois hashes registrados no resumo científico e com zero observações do mês-alvo. O build verificou os arquivos estáticos e seus inventários. [Relatório científico](ciclo06/relatorio.md)

## Filtros, estilos e disponibilidade

Região, mês e visualização atualizam o mapa e a lista. O teste conferiu valores da fonte e a mudança de preenchimento em SVG, inclusive para o mesmo pivô ao trocar o mês, NDVI, NDMI e qualidade. A porcentagem de qualidade tem escala própria. Pivôs sem dados recebem contorno tracejado e texto de indisponibilidade. Desvios e concordância só aparecem na experiência principal quando o recorte tem dados correspondentes. São Marcos chega ao mês parcial de novembro de 2026. Guadalupe oferece os doze meses de 2025.

## ANA 8087 e navegação

O teste confirmou as duas imagens de 42 × 43 pixels, datas, valores das cenas, dados mensais, chuva e máscara comum. A ficha orbital original foi baixada pelo comparador. A investigação mensal também foi testada em um pivô com imagem de 2024, e em Guadalupe num mês sem imagem aceita. Início, áreas, resultados e método foram percorridos por links e pelo histórico do navegador.

## Responsividade, acessibilidade e rede

Testei a página inicial, o caso, o mapa e os resultados em telas emuladas de 320, 390, 768 e 1.440 px. O percurso verificou foco no título após a navegação, o atalho **Ir para o conteúdo** e a seleção por teclado. Servi o build no loopback com conexões externas bloqueadas. Os mapas, imagens, dados e controles funcionaram com os arquivos locais. O teste de responsividade usou emulação de viewport.

## Laboratório e hotfix

O acervo avançado preserva modelos, métricas, ablação, regularização, referências sazonais, protocolos, cobertura, resíduos, concordância, radar, transferência, inventários e exportações. Os testes de inicialização cobriram acesso ao comparador enquanto o catálogo regional carregava, retomada após falha regional e a reabertura de links da edição verificada.

## CI local

Foram aprovados 273 testes científicos Python, 70 testes unitários do WebGIS, cinco testes da política de CI e a suíte de 74 cenários Playwright no Edge. Após os ajustes visuais, repeti com sucesso 24 cenários da experiência principal e do hotfix no build final. As verificações de contratos, hashes regionais e artefato estático também passaram. O SHA-256 do build final é `0cac65fd4fc8cb300d76f767b64582c2d7356b7289e09e746a7dbee7ea11c37d`. A execução hospedada no GitHub fica para a homologação da publicação. [Workflow do WebGIS](../.github/workflows/webgis.yml)

As nove capturas do build final estão na pasta local `.local-review/aquaclima-experiencia`.

## Usabilidade simulada

Na simulação de primeira visita, a pessoa entra nas áreas pelo Início, volta e chega ao exemplo com um clique, encontra a comparação mensal logo depois das imagens e segue aos resultados com a ação do fim do caso. Na tela móvel, é preciso rolar para ver clima e conclusão. A fala do caso ocupa cerca de 55 segundos no roteiro. A avaliação foi uma simulação com o navegador, sem participantes. Testes com produtores e outros usuários reais continuam necessários para medir compreensão e tempo de uso.

## Parecer

**GO para a demonstração local. NO-GO para produção até homologação e autorização específica.**
