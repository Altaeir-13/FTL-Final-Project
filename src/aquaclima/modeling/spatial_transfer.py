"""Test chronological transfer from historical anchors to unseen São Marcos cells."""

import argparse
from pathlib import Path

import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.features.antecedent_precipitation import KEYS, antecedent_precipitation
from aquaclima.modeling.experiment_v2 import ABLATION, CLIMATE, DEFAULT_PROTOCOL, FEATURES, SEASONAL, _compare, _monthly, _predict
from aquaclima.modeling.seasonal import TARGETS, _write_csv
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


PROTOCOL = Path("configs/aquaclima-2-spatial-transfer-v1.json")
METHODS = (SEASONAL, ABLATION, CLIMATE)


def cell_training(train: pd.DataFrame, target: str, minimum_pivots: int) -> pd.DataFrame:
    accepted = train.dropna(subset=[target, *FEATURES])
    if accepted["chirps_cell_id"].nunique() != 1:
        raise ValueError("O protocolo requer uma célula de treinamento CHIRPS")
    grouped = accepted.groupby(["month", "calendar_month", "chirps_cell_id"])
    training = grouped[[target, *FEATURES]].median()
    training["pivots_in_training_slot"] = grouped["pivot_id"].nunique()
    return training.loc[training["pivots_in_training_slot"].ge(minimum_pivots)].reset_index()


def run(development: Path, cohort: Path, rain: Path, output: Path, *, protocol_path: Path = PROTOCOL,
        reference_path: Path = DEFAULT_PROTOCOL) -> dict:
    protocol, reference = read_json(protocol_path), read_json(reference_path)
    years = protocol["development_years"]
    year = protocol["evaluation_year"]
    if (protocol["version"] != "sao-marcos-spatial-transfer-v1" or protocol["reference_protocol"] != reference["version"]
            or years != [2022, 2023, 2024] or year != 2025 or protocol["minimum_training_pivots_per_cell_month"] != 3):
        raise ValueError("Protocolo de transferência incompatível")
    manifest_path = cohort / "manifest.json"
    manifest = read_json(manifest_path)
    anchors = reference["cohort"]
    registered = manifest["pivot_ids"]
    if (manifest["contract"] != "sao-marcos-annual-2025-v1" or len(set(registered)) != len(registered)
            or set(registered[:len(anchors)]) != set(anchors)
            or len(registered) <= len(anchors)):
        raise ValueError("A coorte deve preservar os pivôs históricos e incluir pivôs inéditos")
    evaluation_path = verified_file(cohort / "monthly.csv", manifest["monthly"])
    frame = _monthly(development, years, reference)
    holdout = _monthly(evaluation_path, [year], reference | {"cohort": registered})
    holdout = holdout.loc[~holdout["pivot_id"].isin(anchors)]
    combined = pd.concat([frame, holdout], ignore_index=True)
    rainfall = antecedent_precipitation(combined, pd.read_csv(rain, dtype={"pivot_id": str, "month": str}))
    combined = combined.merge(rainfall, on=KEYS, validate="one_to_one")
    train = combined.loc[combined["year"].lt(year)]
    evaluation = combined.loc[combined["year"].eq(year)]
    training_cells = set(train["chirps_cell_id"].dropna())
    evaluation_cells = set(evaluation["chirps_cell_id"].dropna())
    if len(training_cells) != 1 or not evaluation_cells or training_cells & evaluation_cells:
        raise ValueError("As células de avaliação e treinamento devem ser distintas")

    parameters, predictions = [], []
    for target in TARGETS:
        training = cell_training(train, target, protocol["minimum_training_pivots_per_cell_month"])
        estimates, fitted = _predict(training, evaluation, target, reference)
        extent = {name: [float(training[name].min()), float(training[name].max())] for name in FEATURES} if not training.empty else {}
        support = evaluation[FEATURES].notna().all(axis=1)
        for name, (lower, upper) in extent.items():
            support &= evaluation[name].between(lower, upper)
        parameters.append({"target": target, "training_cells": sorted(training_cells), "observed_climate_range_mm": extent,
                           "training_pivots_by_month": dict(zip(training["month"], training["pivots_in_training_slot"])),
                           **fitted})
        table = evaluation[[*KEYS, "chirps_cell_id", *FEATURES, target]].rename(columns={target: "observed"})
        table = table.assign(target=target, within_train_climate_range=support & bool(extent),
                             previously_sampled_month=evaluation["month"].isin(reference["previously_sampled_months"]))
        for method in METHODS:
            predicted = estimates[method]
            predictions.append(table.assign(method=method, predicted=predicted, residual=table["observed"] - predicted))

    pred = pd.concat(predictions, ignore_index=True)
    details, macro = _compare(pred, reference["minimum_scored_months_per_pivot"], comparisons={"spatial_transfer": METHODS})
    artifacts = {"predictions": _write_csv(output / "predictions.csv", pred),
                 "metrics": _write_csv(output / "common_month_metrics.csv", details), "parameters": output / "parameters.json"}
    write_json(artifacts["parameters"], parameters)
    in_range = pred.loc[pred["method"].eq(CLIMATE) & pred["observed"].notna() & pred["predicted"].notna()]
    report = {"protocol": protocol["version"], "protocol_sha256": checksum(protocol_path), "reference_sha256": checksum(reference_path),
              "training_years": years, "training_pivots": anchors, "training_chirps_cells": sorted(training_cells),
              "evaluation_year": year, "evaluation_pivots": registered[len(anchors):],
              "evaluation_chirps_cells": sorted(evaluation_cells), "is_blind_evaluation": False,
              "development_sha256": checksum(development), "evaluation_manifest_sha256": checksum(manifest_path),
              "precipitation_sha256": checksum(rain), "macro_metrics": macro,
              "climate_support": {target: {"eligible_pivot_months": len(rows), "within_training_range": int(rows["within_train_climate_range"].sum())}
                                  for target, rows in in_range.groupby("target")},
              "files": {name: {"sha256": checksum(path), "bytes": path.stat().st_size} for name, path in artifacts.items()}}
    write_json(output / "report.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--rain", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to(Path.cwd() / "data/aquaclima-2/models"):
        parser.error("Use uma saída separada dentro de data/aquaclima-2/models/")
    with _data_lock(args.output):
        existing = args.output / "report.json"
        if existing.exists() and read_json(existing)["protocol"] != read_json(PROTOCOL)["version"]:
            parser.error("Diretório de saída contém outro protocolo")
        report = run(args.development, args.cohort, args.rain, args.output)
    print(f"Transferência avaliada em {len(report['evaluation_pivots'])} pivôs inéditos e {len(report['evaluation_chirps_cells'])} células CHIRPS")


if __name__ == "__main__":
    main()
