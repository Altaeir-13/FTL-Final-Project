"""Fixed development comparisons within time, pivot and weather-cell splits."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.features.antecedent_precipitation import antecedent_precipitation
from aquaclima.modeling.experiment_v2 import FEATURES, _fit, _scores
from aquaclima.modeling.seasonal import TARGETS, _design, _write_csv
from aquaclima.modeling.temperature_experiment import PROTOCOL as TEMPERATURE_PROTOCOL, _temperature_features
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.reporting.history_cohort import KEYS
from aquaclima.storage.http import checksum, write_json


PROTOCOL = Path("configs/aquaclima-2-development-lab-v1.json")
REPLAY = Path("configs/aquaclima-2-temporal-replay-2025-v1.json")
ELASTIC = Path("configs/aquaclima-2-elastic-net-development-v1.json")
VARIANTS = {"harmonic": (), "rain": tuple(FEATURES), "temperature": ("temperature_lag6_c",),
            "agroclimatic": (*FEATURES, "temperature_lag6_c")}


def _temporal(frame: pd.DataFrame, check_year: int):
    earlier = frame.loc[frame["year"].lt(check_year)]
    recent = frame.loc[frame["year"].eq(check_year)]
    known = recent.loc[recent["pivot_id"].isin(earlier["pivot_id"])]
    return "A_temporal", str(check_year), earlier, known


def partitions(frame: pd.DataFrame, check_year: int):
    temporal = _temporal(frame, check_year)
    yield temporal
    earlier = temporal[2]
    recent = frame.loc[frame["year"].eq(check_year)]
    for pivot in sorted(frame["pivot_id"].unique()):
        same = frame["pivot_id"].eq(pivot)
        yield "B_unseen_pivot", pivot, frame.loc[~same], frame.loc[same]
    for cell in sorted(frame["weather_cell"].unique()):
        same = frame["weather_cell"].eq(cell)
        yield "C_unseen_cell", cell, frame.loc[~same], frame.loc[same]
        yield "D_unseen_cell_and_year", cell, earlier.loc[earlier["weather_cell"].ne(cell)], recent.loc[recent["weather_cell"].eq(cell)]


def _elastic_net(design: np.ndarray, target: np.ndarray, policy: dict) -> np.ndarray:
    """Coordinate descent on weighted squared loss with an unpenalized intercept."""
    l1, l2 = policy["l1_penalty"], policy["l2_penalty"]
    beta = _fit(design, target, l2)
    residual = target - design @ beta
    norms = (design ** 2).sum(axis=0)
    for _ in range(policy["solver_max_iterations"]):
        maximum_change = 0.
        for j, column in enumerate(design.T):
            projected = float(column @ residual + norms[j] * beta[j])
            updated = projected / norms[j] if j == 0 else np.sign(projected) * max(0., abs(projected) - l1) / (norms[j] + l2)
            change = updated - beta[j]
            residual -= column * change
            beta[j] = updated
            maximum_change = max(maximum_change, abs(change))
        if maximum_change <= policy["solver_tolerance"]:
            return beta
    raise ValueError("O ajuste Elastic Net excedeu o limite de convergência")


def _ridge(train: pd.DataFrame, check: pd.DataFrame, target: str, variants: dict, policy: dict,
           elastic: dict | None = None) -> tuple[dict, dict]:
    features = list(dict.fromkeys(feature for names in variants.values() for feature in names))
    training = train.dropna(subset=[target, *features])
    evaluation = check.dropna(subset=features)
    cell_month = training.groupby(["weather_cell", "month"], sort=False)[target]
    counts = {"training_pivots": training["pivot_id"].nunique(), "training_cells": training["weather_cell"].nunique(),
              "training_cell_months": cell_month.ngroups, "training_rows": len(training)}
    minimum = (policy["minimum_training_cells"], policy["minimum_training_cell_months"], policy["minimum_training_calendar_months"])
    if any(actual < limit for actual, limit in zip((counts["training_cells"], counts["training_cell_months"], training["calendar_month"].nunique()), minimum)):
        return {}, counts | {"state": "insufficient_training"}
    weights = 1 / cell_month.transform("size").to_numpy()
    observed = training[target].to_numpy()
    train_design = _design(training["calendar_month"].to_numpy())
    check_design = _design(evaluation["calendar_month"].to_numpy())
    x = training[features].to_numpy()
    means = np.average(x, axis=0, weights=weights)
    scale = np.sqrt(np.average((x - means) ** 2, axis=0, weights=weights))
    if np.any(scale <= 1e-12):
        return {}, counts | {"state": "degenerate_training_feature"}
    normalized_train = (x - means) / scale
    normalized_check = (evaluation[features].to_numpy() - means) / scale
    estimates, coefficients = {}, {}
    for method, names in variants.items():
        columns = [features.index(name) for name in names]
        fit = np.column_stack((train_design, normalized_train[:, columns]))
        predict = np.column_stack((check_design, normalized_check[:, columns]))
        weighted_fit, weighted_observed = fit * np.sqrt(weights[:, None]), observed * np.sqrt(weights)
        coefficients[method] = (_elastic_net(weighted_fit, weighted_observed, elastic) if method == "elastic_net"
                                else _fit(weighted_fit, weighted_observed, policy["ridge_alpha"]))
        estimates[method] = pd.Series(predict @ coefficients[method], index=evaluation.index)
    return estimates, counts | {"state": "fitted", "feature_names": features, "means": means.tolist(), "scales": scale.tolist(),
                                "coefficients": {name: values.tolist() for name, values in coefficients.items()}}


def _interval(common: pd.DataFrame, delta: np.ndarray, policy: dict) -> dict:
    cells, cell = np.unique(common["weather_cell"].to_numpy(dtype=str), return_inverse=True)
    quarters, quarter = np.unique(pd.PeriodIndex(common["month"], freq="M").asfreq("Q").astype(str), return_inverse=True)
    evidence = {"cells": len(cells), "calendar_quarters": len(quarters)}
    if len(cells) < policy["minimum_cells"] or len(quarters) < policy["minimum_quarters"]:
        return evidence | {"state": "insufficient_blocks", "interval": None}
    rng = np.random.default_rng(policy["seed"])
    results = []
    for _ in range(policy["resamples"]):
        cw = np.bincount(rng.integers(len(cells), size=len(cells)), minlength=len(cells))
        qw = np.bincount(rng.integers(len(quarters), size=len(quarters)), minlength=len(quarters))
        weights = cw[cell] * qw[quarter]
        if weights.sum():
            results.append(float(np.average(delta, weights=weights)))
    return evidence | {"state": "exploratory_two_way_block_bootstrap", "interval": np.quantile(results, [.025, .975]).tolist(),
                       "iterations": len(results)}


def _measure(common: pd.DataFrame, methods: list[str], key: dict, uncertainty: dict) -> list[dict]:
    rows = []
    for method in methods:
        errors = common["observed"] - common[method]
        reference = (common["observed"] - common["harmonic"]).abs()
        baseline_mae = float(reference.mean())
        stats = _scores(common["observed"].to_numpy(), common[method].to_numpy())
        rows.append(key | {"method": method, "level": "pooled", "group": "all", "n": len(common), **stats,
            "error_p10": float(errors.quantile(.10)), "error_p90": float(errors.quantile(.90)),
            "gain_vs_harmonic": 1 - stats["mae"] / baseline_mae if baseline_mae > 0 else None,
            "pivots": common["pivot_id"].nunique(), "weather_cells": common["weather_cell"].nunique(),
            "pivot_macro_mae": float(common.assign(error=errors.abs()).groupby("pivot_id")["error"].mean().mean()),
            "cell_macro_mae": float(common.assign(error=errors.abs()).groupby("weather_cell")["error"].mean().mean()),
            "paired_interval": _interval(common, (errors.abs() - reference).to_numpy(), uncertainty) if method != "harmonic" else None})
        for level in ("pivot_id", "weather_cell", "month"):
            for label, part in common.groupby(level):
                rows.append(key | {"method": method, "level": level, "group": label, "n": len(part),
                                    **_scores(part["observed"].to_numpy(), part[method].to_numpy())})
    return rows


def prepare_history(history: Path, temperature: Path, calendar: list[int], *, require_complete: bool = False) -> tuple[pd.DataFrame, dict, Path]:
    source = read_json(history / "manifest.json")
    if source["contract"] != "aqua3-cohort-history-v1":
        raise ValueError("Contrato histórico incompatível")
    monthly = verified_file(history / "monthly.csv", source["monthly"])
    frame = pd.read_csv(monthly, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
    frame = frame.loc[frame["year"].isin(calendar)].copy()
    if len(frame) != 12 * len(calendar) * source["size"] or frame.duplicated(KEYS).any():
        raise ValueError("Calendário de desenvolvimento sem chaves únicas")
    if require_complete and not frame["acquisition_state"].isin(["complete", "frozen"]).all():
        raise ValueError("Conclua a aquisição do calendário de 48 meses antes da reavaliação de 2025")
    eligible = frame["monthly_status"].eq("ok") & frame["batch_status"].eq("complete") & frame["query_complete"].fillna(False)
    frame.loc[~eligible, list(TARGETS)] = np.nan
    frame["calendar_month"] = frame["month"].str[-2:].astype(int)
    frame["scene_ids"] = frame["accepted_scene_ids"].map(json.loads)
    frame = frame.rename(columns={"chirps_cell_id": "weather_cell"})
    weather = antecedent_precipitation(frame[KEYS], frame)
    thermal = _temperature_features(frame, temperature, read_json(TEMPERATURE_PROTOCOL))
    result = frame.merge(weather[[*KEYS, *FEATURES]], on=KEYS, validate="one_to_one").merge(thermal, on=KEYS, validate="one_to_one")
    return result, source, monthly


def run(history: Path, temperature: Path, output: Path, protocol: Path = PROTOCOL, replay_path: Path | None = None,
        elastic_path: Path | None = None) -> dict:
    policy = read_json(protocol)
    replay = read_json(replay_path) if replay_path else None
    elastic = read_json(elastic_path) if elastic_path else None
    if policy["development_years"] != [2022, 2023, 2024]:
        raise ValueError("Contrato ou calendário de desenvolvimento incompatível")
    years = policy["development_years"]
    check_year = policy["temporal_evaluation_year"]
    if elastic and (replay or elastic["development_protocol_sha256"] != checksum(protocol)
                    or elastic["l1_penalty"] <= 0 or elastic["l2_penalty"] <= 0):
        raise ValueError("A comparação Elastic Net exige protocolo de desenvolvimento compatível")
    if replay:
        if (replay["development_protocol_sha256"] != checksum(protocol) or replay["training_years"] != years
                or replay["evaluation_year"] != 2025 or not replay.get("exposure")):
            raise ValueError("A reavaliação cronológica exige o protocolo congelado e a exposição registrada")
        check_year = replay["evaluation_year"]
    calendar = [*years, check_year] if replay else years
    frame, source, month_path = prepare_history(history, temperature, calendar, require_complete=replay is not None)
    processed = frame["acquisition_state"].isin(["complete", "frozen"])
    development = frame["year"].isin(years)
    eligible = frame["monthly_status"].eq("ok") & frame["batch_status"].eq("complete") & frame["query_complete"].fillna(False)
    eligible_cells = int(frame.loc[eligible & development, "weather_cell"].nunique())
    comparisons = {"rain_ablation": {name: VARIANTS[name] for name in ("harmonic", "rain")},
                   "combined_ablation": VARIANTS, "references": {"harmonic": ()}}
    if elastic:
        comparisons = {"regularization": {name: VARIANTS[name] for name in ("harmonic", "agroclimatic")} |
                                         {"elastic_net": VARIANTS["agroclimatic"]}}
    rows, metrics, folds = [], [], []
    for target in TARGETS:
        eligible_train = frame.loc[frame[target].notna()]
        splits = (_temporal(eligible_train, check_year),) if replay else partitions(eligible_train, check_year)
        for scenario, fold, training, held in splits:
            train_scenes = {scene for scenes in training["scene_ids"] for scene in scenes}
            held_scenes = {scene for scenes in held["scene_ids"] for scene in scenes}
            shared_scenes = len(train_scenes & held_scenes)
            if scenario.startswith(("A_", "D_")) and shared_scenes:
                raise ValueError("Uma cena aparece em anos distintos no contraste cronológico")
            for name, variants in comparisons.items():
                if name == "references" and scenario != "A_temporal":
                    continue
                key = {"scenario": scenario, "comparison": name, "target": target}
                predictions, audit = _ridge(training, held, target, variants, policy, elastic)
                folds.append(key | {"fold": fold, "evaluation_rows": len(held), "shared_training_evaluation_scenes": shared_scenes, **audit})
                if not predictions:
                    continue
                if name == "references":
                    group = training.groupby(["pivot_id", "calendar_month"])[target]
                    median = group.median().where(group.size().ge(2))
                    seasonal_keys = pd.MultiIndex.from_frame(held[["pivot_id", "calendar_month"]])
                    prior = held.assign(month=(pd.PeriodIndex(held["month"], freq="M") - 12).astype(str))
                    persistence_keys = pd.MultiIndex.from_frame(prior[KEYS])
                    predictions["seasonal_median"] = median.reindex(seasonal_keys).to_numpy()
                    predictions["annual_persistence"] = training.set_index(KEYS)[target].reindex(persistence_keys).to_numpy()
                rows.append(held[[*KEYS, "weather_cell", target]].rename(columns={target: "observed"})
                            .assign(**key, fold=fold, **predictions).dropna(subset=list(predictions)))
    if not rows:
        raise ValueError("Nenhum contraste com suporte no histórico")
    scored = pd.concat(rows, ignore_index=True)
    for (scenario, comparison, target), group in scored.groupby(["scenario", "comparison", "target"]):
        methods = list(comparisons[comparison]) + (["seasonal_median", "annual_persistence"] if comparison == "references" else [])
        metrics.extend(_measure(group, methods, {"scenario": scenario, "comparison": comparison, "target": target}, policy["paired_uncertainty"]))
    predictions = _write_csv(output / "paired_predictions.csv", scored)
    write_json(output / "folds.json", folds)
    write_json(output / "metrics.json", metrics)
    report = {"protocol": policy["version"], "protocol_sha256": checksum(protocol), "monthly_sha256": checksum(month_path),
              "temperature_manifest_sha256": checksum(temperature / "manifest.json"), "cohort_size": source["size"],
              "development_years": policy["development_years"], "evaluation_scope": policy["evaluation"],
              "potential_development_pivot_months": int(development.sum()), "observed_development_pivot_months": int((eligible & development).sum()),
              "processed_development_pivot_months": int((processed & development).sum()),
              "eligible_weather_cells": eligible_cells,
              "metrics": [row for row in metrics if row["level"] == "pooled"],
              "files": {p.name: {"sha256": checksum(p), "bytes": p.stat().st_size} for p in
                        (predictions, output / "folds.json", output / "metrics.json")}}
    if replay:
        report.update(protocol=replay["version"], protocol_sha256=checksum(replay_path), evaluation_scope=replay["assessment_scope"],
                      development_protocol_sha256=checksum(protocol), evaluation_year=check_year, exposure=replay["exposure"],
                      potential_evaluation_pivot_months=int((~development).sum()), observed_evaluation_pivot_months=int((eligible & ~development).sum()))
    if elastic:
        report.update(protocol=elastic["version"], protocol_sha256=checksum(elastic_path), evaluation_scope=elastic["scope"],
                      development_protocol_sha256=checksum(protocol), l1_penalty=elastic["l1_penalty"], l2_penalty=elastic["l2_penalty"])
    write_json(output / "report.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(10, 20, 30), required=True)
    experiment_flags = parser.add_mutually_exclusive_group()
    experiment_flags.add_argument("--replay-2025", action="store_true", help="Reavaliação retrospectiva em uma raiz independente")
    experiment_flags.add_argument("--elastic-net", action="store_true", help="Contraste de regularização apenas no desenvolvimento")
    args = parser.parse_args()
    root = Path("data/aquaclima-2")
    experiment = "replay-2025" if args.replay_2025 else "elastic-net" if args.elastic_net else "development"
    output = root / "models" / f"cycle03-{experiment}-{args.size}"
    with _data_lock(output):
        result = run(root / "consolidated" / f"history-{args.size}", Path("data/aquaclima-2.0/temperature/power-2022-2025"), output,
                     replay_path=REPLAY if args.replay_2025 else None, elastic_path=ELASTIC if args.elastic_net else None)
    print(f"{result['protocol']}: {len(result['metrics'])} contrastes; {result['eligible_weather_cells']} células CHIRPS no desenvolvimento")


if __name__ == "__main__":
    main()
