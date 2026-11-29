"""Audit the frozen Cycle 02 comparison and stress-test Ridge inside development."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.features.antecedent_precipitation import antecedent_precipitation
from aquaclima.modeling.experiment_v2 import ABLATION, CLIMATE, DEFAULT_PROTOCOL, FEATURES, SEASONAL, _fit, _monthly, _scores
from aquaclima.modeling.seasonal import TARGETS, _design, _write_csv
from aquaclima.modeling.spatial_transfer import cell_training
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


ALPHAS = (.1, 1.0, 10.0, 100.0)
LAGS = (2, 3, 4)


def _climate(frame: pd.DataFrame, rain: pd.DataFrame, lag: int) -> pd.DataFrame:
    shifted = (pd.PeriodIndex(frame["month"], freq="M") - (lag - 2)).astype(str)
    features = antecedent_precipitation(frame[["pivot_id"]].assign(month=shifted), rain)
    return frame.assign(**{key: features[key].to_numpy() for key in ["chirps_cell_id", *FEATURES]})


def _summary(series: pd.Series) -> dict:
    quantiles = series.quantile([.05, .25, .50, .75, .95])
    return {"n": len(series), "mean": float(series.mean()), "sd": float(series.std(ddof=0)),
            "quantiles": {str(p): float(v) for p, v in quantiles.items()}}


def _condition(training: pd.DataFrame, features=FEATURES) -> dict:
    names = ["sin1", "cos1", "sin2", "cos2", *features]
    design = np.column_stack((_design(training["calendar_month"].to_numpy())[:, 1:], training[list(features)]))
    standard = (design - design.mean(axis=0)) / design.std(axis=0)
    corr = np.corrcoef(standard, rowvar=False)
    vifs = {}
    for i, name in enumerate(names):
        predictors = np.delete(standard, i, axis=1)
        y = standard[:, i]
        residual = y - predictors @ np.linalg.lstsq(predictors, y, rcond=None)[0]
        unexplained = float(residual @ residual / (y @ y))
        vifs[name] = 1 / unexplained if unexplained > 1e-12 else None
    return {"columns": names, "correlation": corr.tolist(), "condition_number": float(np.linalg.cond(standard)), "vif": vifs}


def _development(frame: pd.DataFrame, rain: pd.DataFrame, target: str) -> list[dict]:
    lagged = [_climate(frame, rain, lag) for lag in LAGS]
    common_inputs = np.logical_and.reduce([item[FEATURES].notna().all(axis=1).to_numpy() for item in lagged])
    rows = []
    for lag, enriched in zip(LAGS, lagged):
        base = enriched.loc[common_inputs & enriched[target].notna()]
        training = cell_training(base.loc[base["year"].lt(2024)], target, 3)
        validation = base.loc[base["year"].eq(2024)]
        means, scales = training[FEATURES].mean(), training[FEATURES].std(ddof=0)
        if len(training) < 12 or validation.empty or (scales <= 0).any():
            rows.append({"target": target, "lag": lag, "training_cell_months": len(training), "state": "insufficient_support"})
            continue
        season_train = _design(training["calendar_month"].to_numpy())
        season_check = _design(validation["calendar_month"].to_numpy())
        x = np.column_stack((season_train, (training[FEATURES] - means) / scales))
        x_check = np.column_stack((season_check, (validation[FEATURES] - means) / scales))
        y = training[target].to_numpy()
        for alpha in ALPHAS:
            for method, fit, check in (("harmonic", season_train, season_check), ("rain", x, x_check)):
                prediction = check @ _fit(fit, y, alpha)
                metric = (validation.assign(error=np.abs(prediction - validation[target]))
                          .groupby("pivot_id")["error"].mean().mean())
                rows.append({"target": target, "lag": lag, "alpha": alpha, "method": method, "state": "scored",
                             "training_cell_months": len(training), "validation_pivot_months": len(validation), "macro_mae": float(metric)})
    return rows


def audit(development: Path, rain_path: Path, previous: Path, output: Path) -> dict:
    source = read_json(previous / "report.json")
    if source["development_sha256"] != checksum(development) or source["precipitation_sha256"] != checksum(rain_path):
        raise ValueError("Os insumos divergem da comparação congelada")
    prediction_path = verified_file(previous / "predictions.csv", source["files"]["predictions"])
    predictions = pd.read_csv(prediction_path, dtype={"pivot_id": str})
    reference = read_json(DEFAULT_PROTOCOL)
    frame = _monthly(development, [2022, 2023, 2024], reference)
    rain = pd.read_csv(rain_path, dtype={"pivot_id": str, "month": str})
    enriched = _climate(frame, rain, 2)
    summary, comparisons, stress = {}, [], []
    for target in TARGETS:
        block = predictions.loc[predictions["target"].eq(target)]
        methods = block.pivot(index=["pivot_id", "month"], columns="method", values="predicted")
        common = block.loc[block["method"].eq(CLIMATE), ["pivot_id", "month", "observed", "chirps_cell_id", *FEATURES]].set_index(["pivot_id", "month"])
        common = common.join(methods).dropna(subset=["observed", SEASONAL, ABLATION, CLIMATE]).reset_index()
        training = cell_training(enriched, target, 3)
        deltas = (common["observed"] - common[CLIMATE]).abs() - (common["observed"] - common[ABLATION]).abs()
        summary[target] = {"training_cell_months": len(training), "training_cells": int(training["chirps_cell_id"].nunique()),
            "evaluation_pivot_months": len(common), "evaluation_cells": int(common["chirps_cell_id"].nunique()),
            "possible_pivot_months": len(block.loc[block["method"].eq(CLIMATE)]),
            "design": _condition(training), "absolute_error_difference_rain_minus_harmonic": _summary(deltas),
            "feature_distribution": {key: {"development": _summary(training[key]), "evaluation": _summary(common[key])} for key in FEATURES}}
        for level in ("pivot_id", "chirps_cell_id", "month"):
            for value, group in common.groupby(level):
                for method in (SEASONAL, ABLATION, CLIMATE):
                    errors = group["observed"] - group[method]
                    comparisons.append({"target": target, "level": level, "key": value, "method": method, "n": len(group),
                                        **_scores(group["observed"].to_numpy(), group[method].to_numpy()),
                                        "error_p10": float(errors.quantile(.10)), "error_p90": float(errors.quantile(.90))})
        stress.extend(_development(frame, rain, target))
    files = {name: _write_csv(output / f"{name}.csv", pd.DataFrame(rows))
             for name, rows in (("paired_errors", comparisons), ("development_stress_test", stress))}
    report = {"version": "cycle03-c02-climate-diagnostics-v1", "evaluation_analysis": "post_hoc_frozen_2025_predictions",
              "development_stress_test": "2022-23_fit_2024_check_no_2025_selection", "alphas": list(ALPHAS), "lags": list(LAGS),
              "frozen_report_sha256": checksum(previous / "report.json"), "frozen_predictions_sha256": checksum(prediction_path),
              "targets": summary, "files": {name: {"sha256": checksum(path), "bytes": path.stat().st_size} for name, path in files.items()}}
    write_json(output / "report.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--rain", type=Path, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() == args.previous.resolve() or not args.output.resolve().is_relative_to(Path.cwd() / "data/aquaclima-2/models"):
        parser.error("Use uma saída própria no diretório de modelos da pesquisa")
    audit(args.development, args.rain, args.previous, args.output)
    print(f"Diagnóstico pós-hoc verificado em {args.output}")


if __name__ == "__main__":
    main()
