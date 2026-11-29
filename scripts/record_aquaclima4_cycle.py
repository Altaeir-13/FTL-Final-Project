"""Archive Cycle 04 receipts and a quantitative report from the verified outputs."""

import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

import pandas as pd
from PIL import Image
from shapely.geometry import shape

from export_aquaclima4_lab import C04, DATA, OUTPUT as LAB, _clean
from aquaclima.modeling.experiment_v2 import _scores
from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, read_ledger, write_atomic, write_json


EVIDENCE = Path("docs/evidencias/aquaclima-2/ciclo04")
REPORT = Path("docs/aquaclima-2-adendo-ciclo-04.md")
NAMES = {"harmonic":"Ridge harmônica", "rain":"Ridge com chuva", "temperature":"Ridge com temperatura",
         "agroclimatic":"Ridge agroclimática", "elastic_net":"Elastic Net", "random_forest":"Random Forest",
         "hist_gradient_boosting":"Histogram Gradient Boosting", "seasonal_median":"Mediana sazonal", "annual_persistence":"Persistência anual"}


def _paired(history: Path, compared: Path) -> list[dict]:
    columns = ["scenario", "comparison", "target", "pivot_id", "month", "observed", *NAMES]
    keys = columns[:5]
    tables = []
    for dataset in (history, compared):
        path = verified_file(dataset / "paired_predictions.csv", read_json(dataset / "report.json")["files"]["paired_predictions.csv"])
        table = pd.read_csv(path, dtype={"pivot_id": str}, usecols=columns)
        tables.append(table)
    common = tables[0].merge(tables[1], on=keys, suffixes=("_before", "_after"), validate="one_to_one")
    if not common["observed_before"].eq(common["observed_after"]).all():
        raise ValueError("A comparação antes/depois exige os mesmos valores observados")
    result = []
    for labels, rows in common.groupby(keys[:3]):
        for method in NAMES:
            valid = rows.dropna(subset=[f"{method}_before", f"{method}_after"])
            if len(valid):
                metrics = {tag: _scores(valid["observed_before"].to_numpy(), valid[f"{method}_{tag}"].to_numpy()) for tag in ("before", "after")}
                result.append(dict(zip(keys[:3], labels, strict=True)) | {"method": method, "n": len(valid)} | metrics)
    return result


def _resources() -> dict:
    roots = {"recuperacao": list((C04 / "recovery-2022").glob("*/acquisition.jsonl")),
             "guadalupe": [DATA / "sentinel/cycle04-guadalupe-10/2025-12-31/acquisition.jsonl"],
             "observatorio": list((C04 / "observatory").glob("*/2026-11-26/acquisition.jsonl")),
             "radar": [C04 / "sentinel1/acquisition.jsonl"], "orbital": [C04 / "orbital/acquisition.jsonl"]}
    result = {}
    for label, ledgers in roots.items():
        entries = [event for ledger in ledgers for event in read_ledger(ledger) if event["event"] == "http"]
        result[label] = {"requests": len(entries), "bytes": sum(event["bytes"] for event in entries), "ledger_count": len(ledgers),
                         "first_utc": min((event["at_utc"] for event in entries), default=None), "last_utc": max((event["at_utc"] for event in entries), default=None)}
    byte_total = sum(path.stat().st_size for path in C04.rglob("*") if path.is_file())
    return {"acquisition": result, "cycle04_working_cache_bytes": byte_total,
            "free_bytes_at_report": shutil.disk_usage(C04).free}


def _number(value, precision=0):
    return format(value, f",.{precision}f").replace(",", "_").replace(".", ",").replace("_", ".")


def _figure(summary: dict, manifest: dict, destination: Path) -> None:
    assets = [f"orbital/{row['asset']}" for row in summary["orbital"]["rgb"]]
    plus = f"orbital/{summary['orbital']['products']['ndvi']['difference']}"
    canvas = Image.new("RGB", (1056, 356), "#e7eee8")
    for index, name in enumerate([*assets, plus]):
        with Image.open(verified_file(LAB / name, manifest["files"][name])) as image:
            image = image.convert("RGBA")
            ratio = min(340 / image.width, 340 / image.height)
            enlarged = image.resize((round(image.width * ratio), round(image.height * ratio)), Image.Resampling.NEAREST)
            shift = (index * 352 + (352 - enlarged.width) // 2, (356 - enlarged.height) // 2)
            canvas.paste(enlarged, shift, enlarged)
    canvas.save(destination, optimize=True)


def run(history: Path, results: Path, out: Path, report_path: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    manifest = read_json(LAB / "manifest.json")
    summary = read_json(verified_file(LAB / "summary.json", manifest["files"]["summary.json"]))
    for file, record in manifest["files"].items():
        verified_file(LAB / file, record)
    recovered = read_json(history / "manifest.json")
    if manifest["history_sha256"] != checksum(verified_file(history / "monthly.csv", recovered["monthly"])):
        raise ValueError("Histórico do laboratório incompatível com o relatório")
    docs = {"recovery": history / "manifest.json", "bridge": C04 / "recovery-2022/bridge/bridge.json",
            "bridge-variants": C04 / "recovery-2022/bridge-additional/bridge.json", "observatory": results / "observatory-snapshot/report.json",
            "radiometric-impact": C04 / "recovery-2022/bridge-additional/corrected-impact.json",
            "validation-development": results / "validation-development/report.json", "validation-replay": results / "validation-replay/report.json",
            "anomalies": results / "anomalies/report.json", "radar": C04 / "sentinel1/report.json", "orbital": C04 / "orbital/manifest.json"}
    if "regional" in summary:
        docs["guadalupe"] = results / "guadalupe-transfer/report.json"
    for label, source in docs.items():
        write_json(out / f"{label}.json", _clean(read_json(source)))
    candidates = {(row["pivot_id"], row["month"]): row for row in recovered["recovery_positions"]}
    archived = read_json(DATA / "pc-2022-probe/cohort-30/report.json")
    archive = DATA / "pc-2022-probe/cohort-30/catalogs"
    geometries = dict(read_pivots(DATA / "territory/sao-marcos-v1/cohort-30.geojson"))
    footprint_catalog = {}
    for month, receipt in archived["pc"].items():
        catalog = archive / f"{month}.json"
        verified_file(catalog, {"sha256": receipt["catalog_sha256"], "bytes": catalog.stat().st_size})
        footprint_catalog[month] = [(item, shape(item["geometry"])) for item in read_json(catalog)["candidates"]]
    unresolved = []
    for row in archived["c1"]["positions"]:
        key = (row["pivot_id"], row["month"])
        evaluated = candidates.get(key, {})
        if row["reason"] != "observed" and not (evaluated.get("status") == "complete" and evaluated.get("reason") == "accepted"):
            available = [item["properties"] for item, footprint in footprint_catalog[row["month"]]
                         if footprint.intersection(geometries[row["pivot_id"]]).area > 0]
            baselines = Counter(item["s2:processing_baseline"] for item in available)
            unresolved.append(row | {"cycle04_disposition": evaluated.get("reason", "no_confirmed_pc_candidate_in_audited_scope"),
                                     "pc_intersections_by_baseline": dict(baselines)})
    counts = Counter(row["reason"] for row in unresolved)
    pending_baselines = Counter(baseline for row in unresolved for baseline in row["pc_intersections_by_baseline"])
    table = pd.read_csv(history / "monthly.csv", dtype={"pivot_id": str})
    by_protocol = table.assign(observed=table["monthly_status"].eq("ok")).groupby(["year", "spectral_protocol"]).agg(
        potential=("pivot_id","size"),observed=("observed","sum"),accepted_pairs=("n_accepted_scenes","sum")).reset_index().to_dict("records")
    write_json(out / "coverage-sources-and-gaps.json", {"remaining_2022_by_original_reason": dict(counts), "remaining_2022": unresolved,
               "remaining_with_pc_footprint_in_archived_catalog": sum(bool(row["pc_intersections_by_baseline"]) for row in unresolved),
               "remaining_positions_with_footprint_by_baseline": dict(pending_baselines),
               "by_spectral_protocol": by_protocol,
               "providers": {"cycle04_pc_t23kka_pb0510_gap_recovery":"Microsoft Planetary Computer",
                             "sentinel_c1_monthly_v1":"Element 84 Earth Search C1", "frozen_2022_2024_recovery_v1":"Acervo homologado, proveniência por cena"}})
    paired = {}
    for scope, old in (("development", "validation-before"), ("replay", "validation-before-replay")):
        paired[scope] = _paired(C04 / old, results / f"validation-{scope}")
    write_json(out / "paired-before-after.json", paired)
    resources = _resources()
    write_json(out / "resources.json", resources)
    _figure(summary, manifest, out / "ana-8087-rgb-e-delta.png")
    write_json(out / "manifest.json", {"history_sha256": manifest["history_sha256"], "web_manifest_sha256": checksum(LAB / "manifest.json"),
        "files": {path.name: {"bytes": path.stat().st_size, "sha256": checksum(path)} for path in sorted(out.iterdir()) if path.name != "manifest.json"}})

    old, new = summary["coverage"]["cycle03"], summary["coverage"]["cycle04"]
    lines = ["# AquaClima 2.0 · Ciclo 04", "", "## Pergunta e escopo", "",
             "O estudo examina se recuperar cenas de 2022 amplia a base de desenvolvimento e se covariáveis meteorológicas e modelos não lineares reduzem o erro fora do ajuste. O produto final é um observatório experimental com rastreabilidade por pivô, mês, sensor e lote. O Ciclo 03, a versão pública 1.1.0 e a emissão prospectiva de dezembro de 2026 formam referências preservadas.", "",
             "## Recuperação histórica", "", "| Ano | Possíveis | Ciclo 03 | Ciclo 04 | Pares pivô–cena no Ciclo 04 |", "| --- | ---: | ---: | ---: | ---: |"]
    for year, row in new["year"].items():
        lines.append(f'| {year} | {row["potential"]} | {old["year"][year]["observed"]} | {row["observed"]} | {row["accepted_pivot_scene_pairs"]} |')
    impact = read_json(docs["radiometric-impact"])
    effect = impact["physical_variables"]
    lines += ["", f'A coorte de 30 pivôs ocupa {len(new["cells"])} células CHIRPS. A edição passa de {old["totals"]["observed"]} para {new["totals"]["observed"]} observadas, com {new["totals"]["accepted_pivot_scene_pairs"]} pares aceitos e {new["totals"]["gaps"]} lacunas no calendário todo. O recorte de 2025 preserva {new["year"]["2025"]["observed"]} posições.', "",
              "Os produtos Planetary Computer foram selecionados para lacunas registradas, com o tile 23KKA e o baseline 05.10. A triagem manteve a máscara SCL, até duas cenas mensais e 70% de pixels válidos. Escala, offset e saturação vêm do XML SAFE por produto. A ponte no mesmo SAFE encontrou DN coincidentes. O teste separado em outra aquisição encontrou diferenças entre duas edições do mesmo evento. A equivalência depende do produto e do recorte. [Recibos de dados](evidencias/aquaclima-2/ciclo04/manifest.json).", "",
              f'Em ANA {impact["pivot_id"]}, a comparação das edições Sentinel-2B de 15/12/2023 encontrou 15.868 DN diferentes e a mesma máscara SCL nativa. Com calibração BOA de cada XML e {impact["joint_valid_both"]} pixels válidos em comum, a diferença de medianas Planetary Computer menos C1 foi {_number(effect["ndvi"]["difference_of_medians_pc_minus_c1"],6)} em NDVI e {_number(effect["ndmi"]["difference_of_medians_pc_minus_c1"],6)} em NDMI. A diferença absoluta média entre os pixels das edições foi {_number(effect["ndvi"]["delta_mean_abs"],6)} e {_number(effect["ndmi"]["delta_mean_abs"],6)}. Os SAFEs registram momentos de geração distintos. O efeito tem caráter local e os metadados disponíveis não identificam a etapa interna que o gerou. [Radiometria corrigida](evidencias/aquaclima-2/ciclo04/radiometric-impact.json).', "",
              f'Após a recuperação, 2022 preserva {len(unresolved)} lacunas. Nas classificações originais, {counts.get("empty_c1_catalog",0)} não tinham candidatos C1, {counts.get("local_screening_no_eligible_scene",0)} ficaram sem cena elegível após triagem e {counts.get("frozen_acquisition_gap",0)} pertenciam ao acervo homologado. Há interseções de catálogo Planetary Computer em {pending_baselines.get("04.00",0)} chaves para PB 04.00 e em {pending_baselines.get("03.00",0)} para PB 03.00. Esses baselines aguardam validação própria de radiometria e qualidade. [Cobertura por protocolo e lacunas](evidencias/aquaclima-2/ciclo04/coverage-sources-and-gaps.json).', "",
              "## Protocolo multicélula", "",
              "A avalia pivôs conhecidos em ano posterior. B deixa um pivô de fora. C deixa uma célula CHIRPS de fora. D combina célula retida e 2024. B e C podem compartilhar mês-calendário com o treino, mas expurgam posições com o mesmo dia UTC e plataforma Sentinel-2 da avaliação. A e D também separam anos. C e D agrupam pela grade CHIRPS e registram a eventual sobreposição das células POWER, cuja resolução é mais grosseira. O ajuste distribui um peso por célula CHIRPS e mês. Normalização, penalização e árvores são calculadas só com treino e hiperparâmetros registrados. As comparações usam o mesmo suporte entre variantes de cada contraste. A reavaliação de 2025 é retrospectiva e pós-exposição aos ciclos anteriores.", "",
              "A chuva usa M−2 e a soma de M−2 a M−4 em milímetros. A temperatura média a 2 m vem de M−6 em °C. Os atrasos são nominais. O experimento não mede desempenho prospectivo com prazos de disponibilização reais. O acervo não informa cultura, sucessão, manejo ou irrigação efetivamente aplicada. [Configuração](../configs/aquaclima-2-cycle04-validation-v1.json).", ""]
    for scope, title in (("development", "Desenvolvimento e generalização em 2024"), ("replay", "Reavaliação de 2025 em pivôs conhecidos")):
        exp = read_json(docs[f"validation-{scope}"])
        rows = [row for row in exp["metrics"] if row["scenario"] == "A_temporal" and row["comparison"] in ("nonlinear", "simple_references")]
        lines += [f"## {title}", "", "MAE por observação. Cada coluna de um índice usa as mesmas posições dentro do contraste correspondente.", "",
                  "| Comparação | Modelo | NDVI (N) | MAE NDVI | NDMI (N) | MAE NDMI |", "| --- | --- | ---: | ---: | ---: | ---: |"]
        for (contrast, method), rows_of_method in pd.DataFrame(rows).groupby(["comparison", "method"], sort=False):
            items = {row["target"]: row for row in rows_of_method.to_dict("records")}
            if set(items) == {"ndvi_median", "ndmi_median"}:
                a, b = items["ndvi_median"], items["ndmi_median"]
                name = "Sete modelos" if contrast == "nonlinear" else "Referências sazonais"
                lines.append(f'| {name} | {NAMES[method]} | {a["n"]} | {_number(a["mae"],4)} | {b["n"]} | {_number(b["mae"],4)} |')
        lines += ["", f'Viés, RMSE, erro absoluto mediano, quantis, MAE por pivô, MAE por célula e partições estão no [resultado versionado](evidencias/aquaclima-2/ciclo04/validation-{scope}.json). A comparação antes/depois usa chaves e observações equivalentes. [Métricas antes e depois](evidencias/aquaclima-2/ciclo04/paired-before-after.json).', ""]
    development = read_json(docs["validation-development"])
    weather = development["weather"]["development"]
    correlations = weather["rain_season_correlation_at_cell_month"]
    rain = "precip_lag2_mm"
    accumulated = "precip_lag2_4_total_mm"
    strong = max(abs(correlations[accumulated][term]) for term in ("sin1", "cos1", "sin2", "cos2"))
    lines += ["## Dependência espacial, sazonalidade e ablação", "",
              f'A amostra de temperatura ocupa {weather["power_cells"]} células NASA POWER. A correlação de Pearson entre os dois termos de chuva no desenvolvimento é {_number(correlations[accumulated][rain],3)}. A maior correlação absoluta entre o acumulado e um termo harmônico é {_number(strong,3)}. O cálculo agrega por célula CHIRPS e mês. Colinearidade, fenologia e mudança de distribuição podem afetar o erro. A ablação compara contribuição preditiva condicional à especificação.', "",
              "| Protocolo | Índice | Posições comuns | Células | MAE harmônica | MAE chuva |", "| --- | --- | ---: | ---: | ---: | ---: |"]
    linear = [row for row in development["metrics"] if row["comparison"] == "linear" and row["method"] in {"harmonic", "rain"}]
    for (protocol, target), group in pd.DataFrame(linear).groupby(["scenario", "target"], sort=True):
        indexed = group.set_index("method")
        a, b = indexed.loc["harmonic"], indexed.loc["rain"]
        lines.append(f'| {protocol[0]} | {target.split("_")[0].upper()} | {a["n"]} | {a["weather_cells"]} | {_number(a["mae"],4)} | {_number(b["mae"],4)} |')
    lines += ["", "As células são agrupamentos da grade e podem compartilhar condições meteorológicas e temporais. O bootstrap pareado por célula e trimestre é exploratório, com abstenção abaixo de oito grupos de cada tipo. Restam poucas janelas para intervalos em testes anuais. O suporte é contado por posição, célula e bloco, com resultados por pivô e mês no laboratório.", ""]
    if "regional" in summary:
        regional = summary["regional"]
        lines += ["## Teste regional em Guadalupe", "", f'A coorte com {regional["pivots"]} pivôs apresentou {regional["observed"]}/{regional["potential"]} posições observadas em {regional["observed_cells"]} células CHIRPS. {regional["scope"]}', "",
                  "| Índice | Modelo | Posições comuns | MAE |", "| --- | --- | ---: | ---: |"]
        lines += [f'| {row["target"].split("_")[0].upper()} | {NAMES[row["method"]]} | {row["n"]} | {_number(row["mae"],4)} |' for row in regional["metrics"]]
        lines += ["", "O protocolo tem um território de avaliação e não sustenta extrapolação para outros municípios. A portabilidade de aquisição e processamento foi reproduzida offline. [Resultados regionais](evidencias/aquaclima-2/ciclo04/guadalupe.json).", ""]
    a = summary["anomalies"]
    current = a["cycle04"]
    scope = summary["observatory"]
    radar = summary["radar"]
    pair = summary["orbital"]
    lines += ["## Concordância e abstenção", "",
              "No Ciclo 03 há 720 posições-índice potenciais, 704 avaliadas pelos modelos e 678 comparáveis no motor de resíduos. A diferença de 26 decorre de 14 chaves com qualidade abaixo de 80% e 12 com abstenção harmônica. Entre as comparáveis, seis sinalizaram pela Ridge harmônica e sete pela Ridge com chuva, três em comum. Os 15 registros experimentais do Ciclo 02 mantêm sua própria versão.", "",
              f'Com o histórico recuperado, {current["residual_paired_positions"]} posições-índice são comparáveis. Há {current["paired_flags"]["harmonic"]} sinalizações harmônicas, {current["paired_flags"]["rain"]} pela Ridge com chuva e {current["agreement_counts"].get("both_same_direction",0)} em comum com o mesmo sentido. Os limites de MAD local usam resíduos fora do treino em 2024, com abstensão quando o suporte ou a estabilidade são insuficientes. As contagens variam com os limiares registrados. [Identidades, casos e sensibilidade](evidencias/aquaclima-2/ciclo04/anomalies.json).', "",
              "## Evidências orbitais e multissensor", "",
              f'O pivô ANA {pair["pivot_id"]} tem {_number(pair["comparable_area_ha"],2)} ha comparáveis em 07/07 e 10/10 de 2026. Da esquerda para a direita, RGB da primeira data, RGB da segunda e diferença NDVI. A diferença usa apenas pixels elegíveis nas duas cenas e escala de −0,4 a 0,4. Os recortes RGB mantêm o mesmo realce.', "",
              "![Sentinel-2 em ANA 8087 nas duas datas e diferença NDVI](evidencias/aquaclima-2/ciclo04/ana-8087-rgb-e-delta.png)", "",
              f'O radar Sentinel-1C RTC soma {radar["eligible_pivot_scenes"]} pares pivô–cena de VV/VH, dos quais {radar["paired_optical_rows"]} têm uma cena óptica a até quatro dias e {radar["radar_only_rows"]} têm somente radar nesta janela de comparação. O piloto usa a mesma órbita relativa e direção, com estatísticas por polígono. O sinal de radar descreve retroespalhamento e a avaliação agronômica depende de evidência independente. [Radar](evidencias/aquaclima-2/ciclo04/radar.json) · [Par orbital](evidencias/aquaclima-2/ciclo04/orbital.json).', "",
              "## Observatório de 2026", "",
              f'A janela até {scope["cutoff"]} contém {scope["observed"]} posições observadas, {scope["processed"]} processadas de {scope["positions"]} possíveis e {scope["accepted_pivot_scene_pairs"]} pares aceitos. A última data observada é {scope["last_observation"]}. Julho e outubro conservam os lotes anteriores. Novembro tem corte parcial e o CHIRPS Final de novembro ainda está ausente no acervo da edição. O registro de dezembro continua reservado. [Inventário do observatório](evidencias/aquaclima-2/ciclo04/observatory.json).', "",
              "## Reprodução e limites de aplicação", "",
              "O WebGIS e o Streamlit usam o mesmo contrato verificado. O pacote offline contém evidências, exportações e instruções. Escalas meteorológicas, cobertura sazonal, dependência entre pivôs e ausência de confirmação em campo limitam a interpretação. Qualidade espectral, erro de modelo e evidência agronômica devem ser avaliados com critérios próprios.", "",
              "[Métodos, comandos, testes e decisões do Ciclo 04](aquaclima-2-ciclo-04.md) · [Recursos medidos](evidencias/aquaclima-2/ciclo04/resources.json).", ""]
    write_atomic(report_path, "\n".join(lines).encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=C04 / "recovered-history-30")
    parser.add_argument("--results", type=Path, default=C04)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    run(args.history, args.results, args.evidence, args.report)


if __name__ == "__main__":
    main()
