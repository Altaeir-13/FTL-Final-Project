# Cobertura de referência do AquaClima 2.0

A auditoria cruza o inventário de cenas aceitas com a grade mensal de cada estudo. Cada linha aceita representa um par pivô–cena. Um pivô-mês fica coberto quando há ao menos uma cena aceita. Os calendários e as máscaras de qualidade seguem os estudos originais.

| Recorte | Calendário | Pivôs | Cenas aceitas distintas | Observações aceitas | Pivôs-mês cobertos |
| --- | --- | ---: | ---: | ---: | ---: |
| Paracatu histórico | 2022-01 a 2024-12 | 5 | 57 | 256 | 141/180 (78,3%) |
| Guadalupe exploratório | 2023-01 a 2024-11 | 5 | 6 | 29 | 29/115 (25,2%) |
| Piloto de Paracatu | 2025-01 a 2025-12 | 5 | 3 | 15 | 15/60 (25,0%) |

Em Paracatu, 39 pivôs-mês foram consultados e ficaram sem cena aceita. Em Guadalupe, 85 pivôs-mês ficaram fora do protocolo de aquisição e um entre os 30 previstos ficou sem cena aceita. O piloto de 2025 requisitou junho, julho e agosto. A grade anual inclui 45 pivôs-mês fora desse recorte. Seu relatório registra `query_complete: null` nos meses do piloto, pois a seleção de cenas segue o protocolo piloto e o contrato de consulta mensal histórica tem comprovação própria.

## Exposição de 2025

As datas 27/06, 02/07 e 26/08/2025 tiveram observações examinadas nos cinco pivôs originais. O registro lista as 15 chaves pivô–data–cena e o baseline radiométrico, com o tamanho e o SHA-256 do CSV congelado. Na avaliação mensal, assinale junho, julho e agosto como meses com exposição conhecida. A ausência de uma chave no registro apenas indica ausência de exposição documentada nesta fonte. [Registro de exposição](evidencias/aquaclima-2/piloto-2025-exposicao.json) · [Resultado original do piloto](resultado-piloto.md)

## Reprodução offline

Execute a partir da raiz com o ambiente Python do projeto instalado.

```powershell
.venv/Scripts/python.exe -m aquaclima.reporting.coverage
.venv/Scripts/python.exe -m pytest -q tests/test_coverage_report.py
```

Se o CSV original estiver disponível localmente, confira a correspondência exata do arquivo e das chaves com o registro de exposição.

```powershell
.venv/Scripts/python.exe -m aquaclima.reporting.coverage --verify-pilot-csv data/curated/observacoes.csv
```

O comando valida os SHA-256 dos manifestos congelados e confere tamanho e hash dos arquivos históricos utilizados. O relatório `build/aquaclima-2/cobertura-v1.json` contém proveniência, cobertura por estudo e pivô, o estado de cada pivô-mês e as identidades das observações aceitas. Uma reexecução com os mesmos insumos reaproveita o resultado existente. Use `--output` para gravar em outro destino. A auditoria lê tabelas e metadados e executa zero requisições externas. [Contrato público de Paracatu](../web/data/manifest.json) · [Manifesto de Guadalupe](evidencias/guadalupe-pi/manifest.json)
