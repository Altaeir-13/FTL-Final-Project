"""Predeclared 2024 development and 2025 retrospective AquaClima 2.0 evaluation."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.features.antecedent_precipitation import MONTHLY_CHIRPS_FEATURES, antecedent_precipitation
from aquaclima.modeling.seasonal import TARGETS, _design, _write_csv
from aquaclima.storage.http import checksum, write_json


SEASONAL = "calendar_month_median"
PERSISTENCE = "previous_year_same_month"
HARMONIC = "harmonic_ridge"
ABLATION = "harmonic_ridge_climate_training_rows"
CLIMATE = "harmonic_ridge_with_antecedent_precipitation"
COMPARISONS = {"all_references": (SEASONAL, PERSISTENCE, HARMONIC, CLIMATE),
               "precipitation_ablation": (ABLATION, CLIMATE)}
FEATURES = list(MONTHLY_CHIRPS_FEATURES)
DEFAULT_PROTOCOL = Path("configs/aquaclima-2-experiment-v1.json")


def _monthly(path: Path, years: list[int], protocol: dict, *, final_month: int = 12) -> pd.DataFrame:
    frame = pd.read_csv(path, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
    required = {"pivot_id", "month", "query_complete", "monthly_status", "batch_status", *TARGETS}
    if required - set(frame.columns) or frame["month"].isna().any() or frame.duplicated(["pivot_id", "month"]).any():
        raise ValueError("Contrato mensal inválido ou chaves duplicadas")
    months = pd.PeriodIndex(frame["month"], freq="M")
    periods = [f"{year}-{month:02d}" for year in years for month in range(1, (final_month if year == years[-1] else 12) + 1)]
    expected = pd.MultiIndex.from_product([protocol["cohort"], periods])
    actual = pd.MultiIndex.from_frame(frame[["pivot_id", "month"]])
    if not frame["month"].eq(months.astype(str)).all() or set(expected) != set(actual):
        raise ValueError("Arquivo mensal deve conter exatamente a coorte e o calendário declarados")
    eligible = (frame["monthly_status"].eq("ok") & frame["batch_status"].eq("complete") & frame["query_complete"].fillna(False))
    for target in TARGETS:
        values = pd.to_numeric(frame[target], errors="raise")
        if (values.notna() & ~values.between(-1, 1)).any() or values[eligible].isna().any():
            raise ValueError(f"Valor mensal inválido em {target}")
        frame[target] = values.where(eligible)
    return frame.assign(year=months.year, calendar_month=months.month).sort_values(["pivot_id", "month"])


def _fit(design: np.ndarray, target: np.ndarray, alpha: float) -> np.ndarray:
    penalty = np.eye(design.shape[1]) * alpha
    penalty[0, 0] = 0
    return np.linalg.solve(design.T @ design + penalty, design.T @ target)


def _predict(training: pd.DataFrame, evaluation: pd.DataFrame, target: str, protocol: dict,
             annual_reference: pd.DataFrame | None = None) -> tuple[dict, dict]:
    grouping = training.groupby("calendar_month")[target].agg(["count", "median"])
    seasonal = grouping["median"].where(grouping["count"].ge(protocol["minimum_seasonal_years"]))
    annual = (training if annual_reference is None else annual_reference).set_index("month")[target]
    preceding = (pd.PeriodIndex(evaluation["month"], freq="M") - 12).astype(str)
    estimates = {SEASONAL: evaluation["calendar_month"].map(seasonal).to_numpy(),
                 PERSISTENCE: annual.reindex(preceding).to_numpy(),
                 HARMONIC: np.full(len(evaluation), np.nan), ABLATION: np.full(len(evaluation), np.nan),
                 CLIMATE: np.full(len(evaluation), np.nan)}
    evaluation_design = _design(evaluation["calendar_month"].to_numpy())
    parameters = {"training_months": training["month"].tolist(), "training_calendar_months": int(len(grouping)),
                  "seasonal_medians": seasonal.dropna().to_dict(), "harmonic_coefficients": None,
                  "climate_training_months": [], "climate_coefficients": None, "climate_mean_mm": None,
                  "climate_std_mm": None, "ablation_coefficients": None}
    if (len(training) >= protocol["minimum_harmonic_observations"]
            and len(grouping) >= protocol["minimum_harmonic_calendar_months"]):
        harmonic = _fit(_design(training["calendar_month"].to_numpy()), training[target].to_numpy(), protocol["alpha"])
        estimates[HARMONIC] = evaluation_design @ harmonic
        parameters["harmonic_coefficients"] = harmonic.tolist()

    climate_train = training.dropna(subset=FEATURES)
    parameters["climate_training_months"] = climate_train["month"].tolist()
    if (len(climate_train) >= protocol["minimum_climate_observations"]
            and climate_train["calendar_month"].nunique() >= protocol["minimum_climate_calendar_months"]):
        rain = climate_train[FEATURES].to_numpy(dtype=float)
        mean, scale = rain.mean(axis=0), rain.std(axis=0)
        if np.all(scale > 0):
            harmonic = _design(climate_train["calendar_month"].to_numpy())
            values = climate_train[target].to_numpy()
            ablation = _fit(harmonic, values, protocol["alpha"])
            climate = _fit(np.column_stack((harmonic, (rain - mean) / scale)), values, protocol["alpha"])
            eval_rain = evaluation[FEATURES].to_numpy(dtype=float)
            estimates[ABLATION] = evaluation_design @ ablation
            estimates[CLIMATE] = np.column_stack((evaluation_design, (eval_rain - mean) / scale)) @ climate
            parameters.update(climate_coefficients=climate.tolist(), climate_mean_mm=mean.tolist(),
                              climate_std_mm=scale.tolist(), ablation_coefficients=ablation.tolist())
    return estimates, parameters


def _scores(observed: np.ndarray, estimates: np.ndarray) -> dict:
    errors = observed - estimates
    variation = np.square(observed - observed.mean()).sum()
    return {"mae": float(np.abs(errors).mean()), "rmse": float(np.sqrt(np.square(errors).mean())),
            "bias_observed_minus_estimate": float(errors.mean()), "median_absolute_error": float(np.median(np.abs(errors))),
            "r2": float(1 - np.square(errors).sum() / variation) if variation > 0 else None}


def _compare(predictions: pd.DataFrame, minimum: int, *, experimental: bool = False,
             comparisons: dict[str, tuple[str, ...]] = COMPARISONS) -> tuple[pd.DataFrame, list[dict]]:
    rows = []
    scopes = {"all_calendar_months": predictions}
    if experimental:
        scopes["before_pb0513_transition"] = predictions.loc[predictions["month"].lt("2026-09")]
    else:
        scopes["outside_previously_sampled_months"] = predictions.loc[~predictions["previously_sampled_month"]]
    for scope, frame in scopes.items():
        for (pivot, target), group in frame.groupby(["pivot_id", "target"]):
            observed = group.drop_duplicates("month").set_index("month")["observed"]
            estimates = group.pivot(index="month", columns="method", values="predicted")
            for name, methods in comparisons.items():
                joined = estimates[list(methods)].join(observed).dropna()
                scores = {method: _scores(joined["observed"].to_numpy(), joined[method].to_numpy())
                          for method in methods} if len(joined) >= minimum else {}
                reference = scores[methods[0]]["mae"] if scores else None
                for method in methods:
                    metrics = scores.get(method, {})
                    rows.append({"scope": scope, "comparison": name, "pivot_id": pivot, "target": target, "method": method,
                                 "calendar_months": len(observed), "observed_months": int(observed.notna().sum()),
                                 "scored_months": len(joined), "coverage_fraction": len(joined) / len(observed),
                                 "months": ";".join(joined.index), "metric_eligible": bool(scores),
                                 "relative_mae_gain": 1 - metrics["mae"] / reference if reference else None} | metrics)
    details = pd.DataFrame(rows, columns=["scope", "comparison", "pivot_id", "target", "method", "calendar_months",
        "observed_months", "scored_months", "coverage_fraction", "months", "metric_eligible", "relative_mae_gain",
        "mae", "rmse", "bias_observed_minus_estimate", "median_absolute_error", "r2"])
    macro = []
    eligible = details.loc[details["metric_eligible"]]
    for (scope, comparison, target, method), group in eligible.groupby(["scope", "comparison", "target", "method"]):
        metrics = {f"macro_{column}": float(group[column].mean()) if group[column].notna().any() else None
                   for column in ("mae", "rmse", "bias_observed_minus_estimate", "median_absolute_error", "r2", "relative_mae_gain")}
        macro.append({"scope": scope, "comparison": comparison, "target": target, "method": method,
                      "eligible_pivots": len(group), "scored_pivot_months": int(group["scored_months"].sum()),
                      "min_pivot_mae": float(group["mae"].min()), "max_pivot_mae": float(group["mae"].max())} | metrics)
    return details, macro


def run(development: Path, rain: Path, output: Path, *, protocol_path: Path = DEFAULT_PROTOCOL,
        evaluation: Path | None = None, preceding_2025: Path | None = None) -> dict:
    protocol = json.loads(protocol_path.read_bytes())
    years = protocol["refit_years"]
    if (years != [2022, 2023, 2024] or protocol["development_fit_years"] != years[:-1]
            or protocol["development_validation_year"] != years[-1] or protocol["evaluation_year"] != 2025
            or protocol["harmonics"] != 2 or protocol["climate_features"] != FEATURES):
        raise ValueError("Protocolo incompatível com o experimento retrospectivo v1")
    develop = _monthly(development, years, protocol)
    if preceding_2025 is not None and evaluation is None:
        raise ValueError("A análise de 2026 exige o recorte espectral experimental")
    experimental = preceding_2025 is not None
    validation_year = 2026 if experimental else (protocol["development_validation_year"] if evaluation is None else protocol["evaluation_year"])
    validation = (develop.loc[develop["year"].eq(validation_year)] if evaluation is None else
                  _monthly(evaluation, [validation_year], protocol, final_month=11 if experimental else 12))
    if experimental:
        # The source window closes on 26 November. Preserve prediction slots,
        # while only complete calendar months supply evaluation targets.
        validation.loc[validation["month"].eq("2026-11"), list(TARGETS)] = np.nan
    annual = _monthly(preceding_2025, [2025], protocol) if experimental else None
    train = develop.loc[develop["year"].lt(validation_year)]
    frames = pd.concat([train, validation], ignore_index=True)
    climate = pd.read_csv(rain, dtype={"pivot_id": str, "month": str})
    climate = antecedent_precipitation(frames, climate)
    frames = frames.merge(climate, on=["pivot_id", "month"], validate="one_to_one")
    parameters, predictions = [], []
    for pivot, group in frames.groupby("pivot_id"):
        held = group.loc[group["year"].eq(validation_year)]
        for target in TARGETS:
            training = group.loc[group["year"].lt(validation_year) & group[target].notna()]
            past = annual.loc[annual["pivot_id"].eq(pivot)] if annual is not None else None
            estimates, fitted = _predict(training, held, target, protocol, annual_reference=past)
            parameters.append({"pivot_id": pivot, "target": target} | fitted)
            for method, predicted in estimates.items():
                table = held[["pivot_id", "month", "chirps_cell_id", "precip_feature_status", target]].rename(columns={target: "observed"})
                table = table.assign(method=method, target=target, predicted=predicted,
                    previously_sampled_month=held["month"].isin(protocol["previously_sampled_months"]))
                predictions.append(table.assign(residual=table["observed"] - table["predicted"]))
    frame = pd.concat(predictions, ignore_index=True)
    details, macro = _compare(frame, protocol["minimum_scored_months_per_pivot"], experimental=experimental)
    artifacts = {"predictions": _write_csv(output / "predictions.csv", frame),
                 "metrics": _write_csv(output / "common_month_metrics.csv", details)}
    parameters_path = output / "parameters.json"
    write_json(parameters_path, parameters)
    artifacts["parameters"] = parameters_path
    result = {"protocol": protocol["version"], "protocol_sha256": checksum(protocol_path), "evaluation_year": validation_year,
              "training_years": sorted(train["year"].unique().tolist()), "development_sha256": checksum(development),
              "evaluation_sha256": checksum(evaluation) if evaluation else None, "precipitation_sha256": checksum(rain),
              "climate_cell_count": int(climate["chirps_cell_id"].nunique()), "macro_metrics": macro,
              "files": {name: {"sha256": checksum(path), "bytes": path.stat().st_size} for name, path in artifacts.items()}}
    if experimental:
        result.update(mode="experimental_2026", previous_year_reference_sha256=checksum(preceding_2025),
                      scope_end="2026-11-26", reference_end="2026-10", partial_month_scored=False,
                      refit_2025_or_2026=False)
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--rain", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path)
    parser.add_argument("--preceding-2025", type=Path, help="Referência exclusiva da persistência para a avaliação experimental 2026")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd() / "data/aquaclima-2/models"
    if not args.output.resolve().is_relative_to(root):
        parser.error("Use uma saída dentro de data/aquaclima-2/models/")
    report = run(args.development, args.rain, args.output, evaluation=args.evaluation, preceding_2025=args.preceding_2025)
    print(f"Avaliação {report['evaluation_year']}: {len(report['macro_metrics'])} comparações agregadas em {args.output}")


if __name__ == "__main__":
    main()
