"""Measure fixed São Marcos models on the observed monthly Guadalupe cohort."""

import argparse
from pathlib import Path

import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.features.antecedent_precipitation import antecedent_precipitation
from aquaclima.modeling.cycle04_validation import POLICY, TEMPERATURE
from aquaclima.modeling.development_lab import PROTOCOL, VARIANTS, _measure, _ridge, prepare_history
from aquaclima.modeling.seasonal import TARGETS, _write_csv
from aquaclima.reporting.cohort_series import curated, read_json, verified_file
from aquaclima.reporting.history_cohort import KEYS
from aquaclima.storage.http import checksum, write_json


ROOT = Path("data/aquaclima-2")
GUADALUPE = ROOT / "sentinel/cycle04-guadalupe-10/2025-12-31"
RAIN = Path("data/aquaclima-2.0/chirps/guadalupe-10")
VARIANTS = {name: VARIANTS[name] for name in ("harmonic", "rain")}


def run(history: Path, target: Path, rain_root: Path, output: Path) -> dict:
    reference, frozen = read_json(PROTOCOL), read_json(POLICY)
    if frozen["development_protocol_sha256"] != checksum(PROTOCOL):
        raise ValueError("Protocolo de desenvolvimento divergente")
    training, _, history_csv = prepare_history(history, TEMPERATURE, frozen["development_years"])
    summary, summary_path = curated(target)
    region = verified_file(target / "curated/monthly.csv", summary["files"]["monthly"])
    spectral = pd.read_csv(region, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
    rain_manifest = rain_root / "climate-manifest.json"
    climate = verified_file(rain_root / "precipitation.csv", read_json(rain_manifest)["outputs"]["precipitation"])
    rain = pd.read_csv(climate, dtype={"pivot_id": str, "month": str})
    if (len(spectral) != summary["pivot_count"] * 12 or spectral.duplicated(KEYS).any()
            or not spectral["month"].str.startswith("2025-").all() or set(spectral["pivot_id"]) & set(training["pivot_id"])):
        raise ValueError("A avaliação regional exige calendário 2025 e identidades territoriais disjuntas")
    membership = rain.loc[rain["month"].str.startswith("2025-"), [*KEYS, "chirps_cell_lat", "chirps_cell_lon"]].copy()
    membership["weather_cell"] = [f"{x:.4f},{y:.4f}" for x, y in membership[["chirps_cell_lon", "chirps_cell_lat"]].itertuples(index=False)]
    lags = antecedent_precipitation(spectral[KEYS], rain)
    evaluation = spectral.merge(membership[[*KEYS, "weather_cell"]], on=KEYS, validate="one_to_one").merge(lags, on=KEYS, validate="one_to_one")
    if len(evaluation) != len(spectral) or set(training["weather_cell"]) & set(evaluation["weather_cell"]):
        raise ValueError("As células de origem e destino devem ser disjuntas e conhecidas")
    eligible = evaluation["monthly_status"].eq("ok") & evaluation["batch_status"].eq("complete") & evaluation["query_complete"].fillna(False)
    held = evaluation.loc[eligible].assign(calendar_month=lambda frame: frame["month"].str[-2:].astype(int))
    data, metrics, parameters = [], [], {}
    for target_index in TARGETS:
        estimates, audit = _ridge(training, held, target_index, VARIANTS, reference)
        parameters[target_index] = audit
        if not estimates:
            continue
        subset = held[[*KEYS, "weather_cell", target_index]].rename(columns={target_index: "observed"}).assign(**estimates)
        common = subset.dropna(subset=["observed", *VARIANTS])
        if common.empty:
            continue
        context = {"scenario": "E_guadalupe_2025", "comparison": "rain", "target": target_index}
        metrics.extend(_measure(common, list(VARIANTS), context, reference["paired_uncertainty"]))
        data.append(common.assign(**context))
    if not data:
        raise ValueError("Ausência de suporte regional comum")
    predictions = pd.concat(data, ignore_index=True)
    observed = evaluation.assign(eligible=eligible)
    grouped = observed.groupby(["weather_cell", "month"]).agg(potential=("pivot_id", "size"), observed=("eligible", "sum"))
    files = [_write_csv(output / "predictions.csv", predictions), _write_csv(output / "coverage.csv", grouped.reset_index()), output / "metrics.json"]
    write_json(files[-1], metrics)
    rain_by_cell = lambda frame: frame.drop_duplicates(["weather_cell", "month"])["precip_mm"].quantile([.10, .50, .90]).to_dict()
    result = {"contract": "aqua4-regional-transfer-guadalupe-v1", "history_sha256": checksum(history_csv),
              "target_monthly_sha256": checksum(region), "target_receipt_sha256": checksum(summary_path),
              "chirps_sha256": checksum(climate), "policy_sha256": checksum(POLICY),
              "scope": "Transferência geográfica exploratória. Ajuste em São Marcos 2022–2024 e avaliação em Guadalupe 2025, sem recalibração local. "
                       "A região já foi estudada no piloto de 2024. A avaliação se restringe às datas e à coorte observadas.",
              "territory": "Guadalupe, Piauí", "pivots": summary["pivot_count"], "potential": len(evaluation),
              "processed": int(evaluation["batch_status"].eq("complete").sum()), "observed": int(eligible.sum()),
              "chirps_cells": int(evaluation["weather_cell"].nunique()), "observed_cells": int(held["weather_cell"].nunique()),
              "coverage": grouped.reset_index().to_dict("records"), "training": parameters,
              "antecedent_rain_features": list(VARIANTS["rain"]), "training_precip_mm_p10_p50_p90": rain_by_cell(training),
              "regional_precip_mm_p10_p50_p90": rain_by_cell(evaluation),
              "metrics": [row for row in metrics if row["level"] == "pooled"], "acquisition": summary["resources"],
              "files": {file.name: {"sha256": checksum(file), "bytes": file.stat().st_size} for file in files}}
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=ROOT / "cycle04/recovered-history-30")
    parser.add_argument("--output", type=Path, default=ROOT / "cycle04/guadalupe-transfer")
    args = parser.parse_args()
    with _data_lock(args.output):
        report = run(args.history, GUADALUPE, RAIN, args.output)
    print(f"Guadalupe: {report['observed']}/{report['potential']} posições observadas em {report['observed_cells']} células CHIRPS")


if __name__ == "__main__":
    main()
