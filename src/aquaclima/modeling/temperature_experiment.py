"""Paired Ridge ablation with lagged NASA POWER T2M and unchanged original results."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.features.antecedent_precipitation import KEYS, antecedent_precipitation
from aquaclima.modeling.experiment_v2 import ABLATION, CLIMATE, DEFAULT_PROTOCOL, FEATURES, _compare, _fit, _monthly
from aquaclima.modeling.seasonal import TARGETS, _design, _write_csv
from aquaclima.storage.http import checksum, write_json


PROTOCOL = Path("configs/aquaclima-2-temperature-v1.json")
TEMPERATURE = "harmonic_ridge_with_precipitation_and_temperature"
METHODS = (CLIMATE, ABLATION, TEMPERATURE)


def _temperature_features(frames: pd.DataFrame, source: Path, protocol: dict) -> pd.DataFrame:
    manifest = json.loads((source / "manifest.json").read_bytes())
    if (manifest["protocol"] != protocol["source_protocol"] or manifest["parameter"] != "T2M"
            or manifest["units"] != "degree Celsius" or manifest["native_grid"] != {"lat_deg": .5, "lon_deg": .625}):
        raise ValueError("Contrato NASA POWER incompatível")
    for filename in ("pivot_cells.csv", "temperature.csv"):
        path = source / filename
        registered = manifest["outputs"][filename]
        if path.stat().st_size != registered["bytes"] or checksum(path) != registered["sha256"]:
            raise ValueError(f"Tabela NASA POWER diverge do manifesto: {filename}")
    membership = pd.read_csv(source / "pivot_cells.csv", dtype=str)
    climate = pd.read_csv(source / "temperature.csv", dtype={"month": str, "power_cell_id": str})
    valid = climate["status"].eq("ok")
    temperature = pd.to_numeric(climate["temperature_c"], errors="raise")
    if (membership[["pivot_id", "power_cell_id"]].isna().any().any()
            or membership["pivot_id"].duplicated().any()
            or not membership["power_cell_id"].isin(manifest["cells"]).all()
            or not climate["power_cell_id"].isin(manifest["cells"]).all()
            or not climate["month"].str.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])").fillna(False).all()
            or climate.duplicated(["power_cell_id", "month"]).any()
            or not climate["status"].isin(["ok", "missing"]).all()
            or not temperature[valid].between(-100, 70).all()):
        raise ValueError("Chaves, estados ou temperaturas inválidas na amostra NASA POWER")

    feature = protocol["feature"]
    climate = climate[["power_cell_id", "month"]].rename(columns={"month": "temperature_source_month"})
    climate[feature] = temperature.where(valid)
    targets = frames[KEYS].merge(membership, on="pivot_id", how="left", validate="many_to_one")
    if targets["power_cell_id"].isna().any():
        raise ValueError("Pivô da avaliação sem célula NASA POWER")
    source_month = pd.PeriodIndex(targets["month"], freq="M") - protocol["lag_months"]
    targets["temperature_source_month"] = source_month.astype(str)
    return targets.merge(climate, on=["power_cell_id", "temperature_source_month"], how="left", validate="many_to_one")


def _predict(training: pd.DataFrame, evaluation: pd.DataFrame, target: str, features: list[str],
             reference: dict) -> tuple[dict, dict]:
    training = training.dropna(subset=[target, *features])
    rows = len(evaluation)
    values = training[features].to_numpy(dtype=float)
    estimates = {method: np.full(rows, np.nan) for method in METHODS}
    parameters = {"training_months": training["month"].tolist(), "feature_order": features, "standardization_mean": None,
                  "standardization_std": None, "method_coefficients": {}}
    if (len(training) < reference["minimum_climate_observations"]
            or training["calendar_month"].nunique() < reference["minimum_climate_calendar_months"]):
        return estimates, parameters
    mean, scale = values.mean(axis=0), values.std(axis=0)
    if not np.all(scale > 0):
        return estimates, parameters

    seasonal_train = _design(training["calendar_month"].to_numpy())
    seasonal_eval = _design(evaluation["calendar_month"].to_numpy())
    climate_train = (values - mean) / scale
    climate_eval = (evaluation[features].to_numpy(dtype=float) - mean) / scale
    parameters.update(standardization_mean=mean.tolist(), standardization_std=scale.tolist())
    for method, n_features in ((ABLATION, 0), (CLIMATE, len(FEATURES)), (TEMPERATURE, len(features))):
        design = np.column_stack((seasonal_train, climate_train[:, :n_features]))
        fitted = _fit(design, training[target].to_numpy(), reference["alpha"])
        predicted = np.column_stack((seasonal_eval, climate_eval[:, :n_features])) @ fitted
        estimates[method] = np.where(np.isfinite(climate_eval).all(axis=1), predicted, np.nan)
        parameters["method_coefficients"][method] = fitted.tolist()
    return estimates, parameters


def run(development: Path, rain: Path, temperature: Path, output: Path, *, evaluation: Path | None = None,
        protocol_path: Path = PROTOCOL, reference_path: Path = DEFAULT_PROTOCOL) -> dict:
    protocol = json.loads(protocol_path.read_bytes())
    reference = json.loads(reference_path.read_bytes())
    years = reference["refit_years"]
    if (protocol["version"] != "sao-marcos-antecedent-temperature-v1" or protocol["lag_months"] != 6
            or protocol["feature"] != "temperature_lag6_c" or reference["version"] != protocol["reference_protocol"]
            or years != [2022, 2023, 2024] or reference["development_validation_year"] != 2024
            or reference["evaluation_year"] != 2025):
        raise ValueError("Protocolo de temperatura ou referência incompatível")
    frame = _monthly(development, years, reference)
    validation_year = reference["development_validation_year"]
    if evaluation is not None:
        validation_year = reference["evaluation_year"]
        frame = pd.concat([frame, _monthly(evaluation, [validation_year], reference)], ignore_index=True)
    rainfall = antecedent_precipitation(frame, pd.read_csv(rain, dtype={"pivot_id": str, "month": str}))
    thermal = _temperature_features(frame, temperature, protocol)
    frame = frame.merge(rainfall, on=KEYS, validate="one_to_one").merge(thermal, on=KEYS, validate="one_to_one")

    predictions, parameters = [], []
    features = [*FEATURES, protocol["feature"]]
    for pivot, group in frame.groupby("pivot_id"):
        training = group.loc[group["year"].lt(validation_year)]
        held = group.loc[group["year"].eq(validation_year)]
        for target in TARGETS:
            estimates, fitted = _predict(training, held, target, features, reference)
            parameters.append({"pivot_id": pivot, "target": target} | fitted)
            observed = held[[*KEYS, "chirps_cell_id", "power_cell_id", "temperature_source_month", *features, target]]
            observed = observed.rename(columns={target: "observed"}).assign(target=target,
                previously_sampled_month=held["month"].isin(reference["previously_sampled_months"]))
            for method, predicted in estimates.items():
                predictions.append(observed.assign(method=method, predicted=predicted, residual=observed["observed"] - predicted))
    predictions = pd.concat(predictions, ignore_index=True)
    details, macro = _compare(predictions, reference["minimum_scored_months_per_pivot"],
                              comparisons={"temperature_ablation": METHODS})
    artifacts = {"predictions": _write_csv(output / "predictions.csv", predictions),
                 "metrics": _write_csv(output / "common_month_metrics.csv", details), "parameters": output / "parameters.json"}
    write_json(artifacts["parameters"], parameters)
    result = {"protocol": protocol["version"], "protocol_sha256": checksum(protocol_path), "reference_sha256": checksum(reference_path),
              "evaluation_year": validation_year, "evaluation_previously_examined": True,
              "evaluation_role": "2025_retrospective_sensitivity" if evaluation is not None else "2024_development_check",
              "training_years": [year for year in years if year < validation_year], "development_sha256": checksum(development),
              "evaluation_sha256": checksum(evaluation) if evaluation else None, "precipitation_sha256": checksum(rain),
              "temperature_manifest_sha256": checksum(temperature / "manifest.json"),
              "temperature_cell_count": int(thermal["power_cell_id"].nunique()), "macro_metrics": macro,
              "files": {name: {"sha256": checksum(path), "bytes": path.stat().st_size} for name, path in artifacts.items()}}
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--rain", type=Path, required=True)
    parser.add_argument("--temperature", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd() / "data/aquaclima-2/models"
    if not args.output.resolve().is_relative_to(root):
        parser.error("Use uma saída separada dentro de data/aquaclima-2/models/")
    with _data_lock(args.output):
        existing = args.output / "report.json"
        if existing.exists() and json.loads(existing.read_bytes())["protocol"] != json.loads(PROTOCOL.read_bytes())["version"]:
            parser.error("Diretório de saída contém outro protocolo")
        result = run(args.development, args.rain, args.temperature, args.output, evaluation=args.evaluation)
    print(f"Ablação T2M {result['evaluation_year']}: {len(result['macro_metrics'])} métricas agregadas em {args.output}")


if __name__ == "__main__":
    main()
