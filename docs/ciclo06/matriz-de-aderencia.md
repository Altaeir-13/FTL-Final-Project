# Matriz de aderência à proposta original

A matriz usa os 16 compromissos informados pelo responsável. Segundo seu relato, a proposta original foi encaminhada em 9 de novembro de 2026 e recebeu aprovação explícita por e-mail em 18 de novembro de 2026. A proposta e a mensagem de aprovação não foram localizadas no ambiente consultado. A aprovação relatada se refere à proposta original. As classificações abaixo expressam a revisão técnica da candidata. Aceite das alterações, submissão formal e avaliação da banca permanecem sem comprovação documental.

| Item | Compromisso | Classificação | Evidência e alcance |
|---:|---|---|---|
| 1 | 20–30 pivôs em São Marcos | Concluído | A coorte histórica contém 30 polígonos e 30 chaves de pivô no calendário. |
| 2 | Sentinel-2 entre 2022 e 2025 | Concluído | Histórico de 48 meses, 1.245 de 1.440 posições observadas e lacunas explícitas. |
| 3 | Precipitação CHIRPS v3 | Concluído | Produto mensal Final, 26 células CHIRPS no estudo principal, valores em milímetros. |
| 4 | Geometrias ANA/SNIRH | Concluído | Polígonos ANA 2022 verificados. A vista cartográfica conserva as coordenadas e publica atributos do recorte. |
| 5 | Séries NDVI e NDMI | Concluído | Histórico por pivô e mês, aceite por qualidade e tabelas de índices versionadas. |
| 6 | Referência sazonal | Concluído | Mediana sazonal e persistência anual com suporte comum próprio. |
| 7 | Ridge com características temporais e meteorológicas | Concluído | Ridge harmônica e variantes com chuva CHIRPS Final e temperatura T2M NASA POWER defasadas. Configuração e resultados estão nos inventários e na seção de métodos. |
| 8 | Desenvolvimento de 2022 a 2024 | Concluído | O protocolo A ajusta 2022–2023 e avalia 2024. Os protocolos espaciais usam as janelas de desenvolvimento sob suas próprias regras. |
| 9 | Avaliação cronológica de 2025 | Realizada com ressalva metodológica | Ajuste de 2022–2024 e 352 posições comuns por índice em 2025. A avaliação cronológica foi um replay retrospectivo e pós-exposição. A emissão prospectiva de dezembro tem protocolo próprio e aguarda observações. |
| 10 | MAE e RMSE | Concluído | Métricas de ambos os índices preservadas para os suportes de cada contraste. O inventário também documenta viés e distribuição dos resíduos. |
| 11 | Investigação exploratória de anomalias | Concluído | Resíduos calibrados, qualidade, abstenção e concordância em 690 posições-índice comparáveis no Ciclo 04. |
| 12 | Streamlit local | Concluído | Aplicação incluída e verificada lendo a edição extraída do ZIP. O ambiente precisa de Streamlit e pandas disponíveis. |
| 13 | WebGIS estático | Concluído para demonstração offline | Versão 1.1.0 verificável publicamente. Candidata 2.0 em build estático com protocolo de homologação pública preparado. |
| 14 | Repositório aberto | Concluído para a versão publicada | O código público tem licença MIT. O material da candidata 2.0 está na branch local para revisão. |
| 15 | Documentação científica | Concluído | [Relatório editável](relatorio.md), PDF e DOCX, fontes e inventários reprodutíveis. |
| 16 | Apresentação oral e demonstração | Materiais preparados | 12 slides principais e três de apoio. O roteiro seleciona os slides para cinco minutos e reserva três minutos para demonstração. O ensaio e a apresentação à banca dependem de execução humana. |

## Expansões adicionais ao escopo original

Os ciclos do AquaClima 2.0 acrescentaram a transferência exploratória para Guadalupe, o observatório de 2026, protocolos espaciais e espaço-temporais, temperatura NASA POWER, sete modelos no contraste principal, piloto Sentinel-1C RTC, comparador intrapivô, calibração de resíduos com abstenção, fichas e compartilhamento com identificação da edição, exportações CSV e GeoJSON, demonstração guiada e emissão prospectiva de dezembro. O Ciclo 06 revisa a comunicação e a portabilidade das fichas. A emissão permanece congelada para avaliação futura. [Relatório](relatorio.md) · [Roteiro](roteiro.md).
