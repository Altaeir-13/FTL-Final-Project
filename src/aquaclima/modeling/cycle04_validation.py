"""Fixed Cycle 04 contrasts with explicit spatiotemporal overlap audits."""

import argparse
import json
import re
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.modeling.development_lab import (
    ELASTIC, PROTOCOL, VARIANTS, _measure, _ridge, _temporal, partitions, prepare_history,
)
from aquaclima.modeling.seasonal import TARGETS, _design, _write_csv
from aquaclima.reporting.history_cohort import KEYS
from aquaclima.reporting.cohort_series import read_json
from aquaclima.storage.http import checksum, write_json


POLICY = Path("configs/aquaclima-2-cycle04-validation-v1.json")
TEMPERATURE = Path("data/aquaclima-2.0/temperature/power-2022-2025")
TREE_MODELS = ("random_forest", "hist_gradient_boosting")
SENSING = re.compile(r"(S2[ABCD])_[^ ]*?(\d{8})T\d{6}")


def sensing_days(scene_ids: list[str]) -> frozenset:
    keys = set()
    for scene in scene_ids:
        match = SENSING.search(scene)
        if match is None:
            raise ValueError(f"Identidade de aquisição Sentinel-2 desconhecida: {scene}")
        keys.add(match.groups())
    return frozenset(keys)


def disjoint_training(training: pd.DataFrame, held: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    held_days = set().union(*held["sensing_days"])
    overlap = training["sensing_days"].map(lambda keys: bool(keys & held_days))
    clean = training.loc[~overlap]
    return clean, {"rows_purged_for_shared_acquisition": int(overlap.sum()),
                   "shared_sensing_days": len(set().union(*clean["sensing_days"]) & held_days),
                   "shared_calendar_months": len(set(clean["month"]) & set(held["month"])),
                   "shared_weather_cells": len(set(clean["weather_cell"]) & set(held["weather_cell"])),
                   "shared_temperature_cells": len(set(clean["power_cell_id"]) & set(held["power_cell_id"])),
                   "shared_pivots": len(set(clean["pivot_id"]) & set(held["pivot_id"]))}


def _predict_references(training, held, target):
    group = training.groupby(["pivot_id", "calendar_month"])[target]
    median = group.median().where(group.size().ge(2))
    seasonal_keys = pd.MultiIndex.from_frame(held[["pivot_id", "calendar_month"]])
    prior = held.assign(month=(pd.PeriodIndex(held["month"], freq="M") - 12).astype(str))
    persistence_keys = pd.MultiIndex.from_frame(prior[KEYS])
    return {"seasonal_median": median.reindex(seasonal_keys).to_numpy(),
            "annual_persistence": training.set_index(KEYS)[target].reindex(persistence_keys).to_numpy()}


def _tree_predictions(training, held, target, audit, policy):
    from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

    features = audit["feature_names"]
    fit = training.dropna(subset=[target, *features])
    check = held.dropna(subset=features)
    means, scales = np.asarray(audit["means"]), np.asarray(audit["scales"])
    design = np.column_stack((_design(fit["calendar_month"].to_numpy())[:, 1:], (fit[features].to_numpy() - means) / scales))
    evaluation = np.column_stack((_design(check["calendar_month"].to_numpy())[:, 1:], (check[features].to_numpy() - means) / scales))
    weights = 1 / fit.groupby(["weather_cell", "month"])[target].transform("size").to_numpy()
    models = (RandomForestRegressor(**policy["random_forest"]), HistGradientBoostingRegressor(**policy["hist_gradient_boosting"]))
    predictions, timing = {}, {}
    for name, model in zip(TREE_MODELS, models, strict=True):
        start = perf_counter()
        model.fit(design, fit[target].to_numpy(), sample_weight=weights)
        timing[name] = perf_counter() - start
        if len(check):
            predictions[name] = pd.Series(model.predict(evaluation), index=check.index)
    return predictions, timing


def _weather(frame):
    rain = frame.drop_duplicates(["weather_cell", "month"])
    temp = frame.drop_duplicates(["power_cell_id", "temperature_source_month"])
    season = _design(rain["calendar_month"].to_numpy())[:, 1:]
    pairs = rain[["calendar_month", *VARIANTS["rain"]]].assign(sin1=season[:, 0], cos1=season[:, 1],
                                                              sin2=season[:, 2], cos2=season[:, 3])
    return {"per_year_cell": frame.groupby(["year", "weather_cell"]).agg(
                potential=("pivot_id", "size"), observed=("ndvi_median", "count")).reset_index().to_dict("records"),
            "pivots_per_cell": frame.groupby("weather_cell")["pivot_id"].agg(lambda ids: sorted(set(ids))).to_dict(),
            "precip_mm_quantiles_at_cell_month": rain["precip_mm"].quantile([.1, .5, .9]).to_dict(),
            "lag6_c_quantiles_at_power_cell_month": temp["temperature_lag6_c"].quantile([.1, .5, .9]).to_dict(),
            "power_cells": int(temp["power_cell_id"].nunique()),
            "rain_season_correlation_at_cell_month": json.loads(pairs.drop(columns="calendar_month").corr().to_json())}


def run(history: Path, temperature: Path, output: Path, *, replay: bool, trees: bool) -> dict:
    started = perf_counter()
    policy, reference, elastic = map(read_json, (POLICY, PROTOCOL, ELASTIC))
    if (policy["development_protocol_sha256"] != checksum(PROTOCOL) or elastic["development_protocol_sha256"] != checksum(PROTOCOL)
            or policy["development_years"] != reference["development_years"]):
        raise ValueError("A referência de desenvolvimento diverge da configuração congelada")
    sklearn_version = None
    if trees:
        import sklearn

        sklearn_version = sklearn.__version__
        if sklearn_version != policy["scikit_learn_version"]:
            raise ValueError("Versão scikit-learn diferente do protocolo")
    check_year = policy["replay_year"] if replay else policy["check_year"]
    years = policy["development_years"] + ([check_year] if replay else [])
    frame, source, monthly = prepare_history(history, temperature, years, require_complete=replay)
    frame["sensing_days"] = frame["scene_ids"].map(sensing_days)
    variants = VARIANTS | {"elastic_net": VARIANTS["agroclimatic"]}
    method_sets = {"linear": list(variants), "nonlinear": [*variants, *TREE_MODELS],
                   "simple_references": ["harmonic", "seasonal_median", "annual_persistence"]}
    rows, folds, metrics = [], [], []
    durations = dict.fromkeys(TREE_MODELS, 0.)
    for target in TARGETS:
        values = frame.dropna(subset=[target])
        splits = (_temporal(values, check_year),) if replay else partitions(values, check_year)
        for scenario, fold, pool, held in splits:
            training, overlap = disjoint_training(pool, held)
            if (overlap["shared_sensing_days"] or (scenario.startswith(("A_", "D_")) and overlap["shared_calendar_months"])
                    or (scenario.startswith(("C_", "D_")) and overlap["shared_weather_cells"])
                    or (scenario.startswith("B_") and overlap["shared_pivots"])):
                raise ValueError(f"Sobreposição proibida no protocolo {scenario}/{fold}")
            fitted, audit = _ridge(training, held, target, variants, reference, elastic)
            nonlinear_support = (audit["training_rows"] >= policy["minimum_training_rows_trees"]
                                 and audit["training_cells"] >= policy["minimum_training_cells_trees"]
                                 and audit["training_cell_months"] >= policy["minimum_training_cell_months_trees"])
            key = {"scenario": scenario, "fold": fold, "target": target}
            coverage = {"evaluation_observed": len(held), "linear_common": 0, "nonlinear_common": 0, "reference_common": 0}
            if fitted:
                data = held[[*KEYS, "weather_cell", target]].rename(columns={target: "observed"}).assign(**key)
                paired = data.assign(**fitted).dropna(subset=list(variants))
                rows.append(paired.assign(comparison="linear"))
                coverage["linear_common"] = len(paired)
                if trees and nonlinear_support and len(paired):
                    tree, fit_seconds = _tree_predictions(training, held, target, audit, policy)
                    for name, seconds in fit_seconds.items():
                        durations[name] += seconds
                    paired_trees = paired.assign(**tree).dropna(subset=list(TREE_MODELS))
                    rows.append(paired_trees.assign(comparison="nonlinear"))
                    coverage["nonlinear_common"] = len(paired_trees)
                if scenario == "A_temporal":
                    refs = _predict_references(training, held, target)
                    paired_references = data.assign(harmonic=fitted["harmonic"], **refs).dropna(subset=method_sets["simple_references"])
                    rows.append(paired_references.assign(comparison="simple_references"))
                    coverage["reference_common"] = len(paired_references)
            folds.append(key | overlap | audit | coverage | {"tree_training_support_met": nonlinear_support})
    if not rows:
        raise ValueError("Sem predições pareadas com os critérios registrados")
    predictions = pd.concat(rows, ignore_index=True)
    for (scenario, comparison, target), group in predictions.groupby(["scenario", "comparison", "target"]):
        key = {"scenario": scenario, "comparison": comparison, "target": target}
        metrics.extend(_measure(group, method_sets[comparison], key, reference["paired_uncertainty"]))
    files = [_write_csv(output / "paired_predictions.csv", predictions), output / "folds.json", output / "metrics.json"]
    write_json(files[1], folds)
    write_json(files[2], metrics)
    report = {"protocol": policy["version"], "configuration_sha256": checksum(POLICY), "history_sha256": checksum(monthly),
              "history_edition": source.get("edition", "cycle03"), "scikit_learn": sklearn_version, "size": source["size"],
              "temperature_manifest_sha256": checksum(temperature / "manifest.json"), "training_years": policy["development_years"],
              "evaluation_scope": policy["replay_scope"] if replay else "Exploratório dentro do desenvolvimento 2022–2024",
              "temporal_evaluation_year": check_year, "features_by_model": variants,
              "metrics": [row for row in metrics if row["level"] == "pooled"],
              "weather": {"development": _weather(frame.loc[frame["year"].isin(policy["development_years"])])},
              "files": {path.name: {"sha256": checksum(path), "bytes": path.stat().st_size} for path in files}}
    if replay:
        report["weather"]["replay"] = _weather(frame.loc[frame["year"].eq(check_year)])
    write_json(output / "report.json", report)
    write_json(output / "resources.json", {"wall_seconds": perf_counter() - started, "tree_fit_seconds": durations})
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replay-2025", action="store_true")
    parser.add_argument("--trees", action="store_true")
    args = parser.parse_args()
    with _data_lock(args.output):
        result = run(args.history, TEMPERATURE, args.output, replay=args.replay_2025, trees=args.trees)
    print(f"{result['protocol']}: {len(result['metrics'])} métricas agregadas")


if __name__ == "__main__":
    main()
