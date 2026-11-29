"""Publish a local, checksum-bound Cycle 04 contract shared by WebGIS and Streamlit."""

import argparse
import json
import math
from pathlib import Path

import pandas as pd

from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.reporting.history_cohort import _facts
from aquaclima.storage.http import checksum, write_atomic, write_json


DATA = Path("data/aquaclima-2")
C04 = DATA / "cycle04"
OUTPUT = Path("web/lab/cycle04")
CONTRACT = "aqua4-lab-v1"


def _clean(value):
    if isinstance(value, dict):
        return {key: _clean(row) for key, row in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(row) for row in value]
    return None if isinstance(value, float) and not math.isfinite(value) else value


def _compact(path: Path, value) -> None:
    write_atomic(path, json.dumps(_clean(value), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8") + b"\n")


def _records(path: Path, columns: list[str] | None = None) -> list[dict]:
    frame = pd.read_csv(path, dtype={"pivot_id": str, "fold": str}, usecols=columns)
    return json.loads(frame.to_json(orient="records", double_precision=12))


def _copy(source: Path, destination: Path, record: dict) -> None:
    write_atomic(destination, verified_file(source, record).read_bytes())


def run(history: Path, results: Path, output: Path) -> dict:
    base = read_json(DATA / "consolidated/history-30/manifest.json")
    updated = read_json(history / "manifest.json")
    if updated["base_monthly_sha256"] != base["monthly"]["sha256"]:
        raise ValueError("A edição recuperada tem outra base histórica")
    monthly = verified_file(history / "monthly.csv", updated["monthly"])
    digest = checksum(monthly)
    names = {"development": "validation-development", "replay": "validation-replay", "anomalies": "anomalies",
             "observatory": "observatory-snapshot", "regional": "guadalupe-transfer"}

    sources = {}
    for concept, folder in names.items():
        document = results / folder / "report.json"
        if concept == "regional" and not document.is_file():
            continue
        report = read_json(document)
        if report["history_sha256"] != digest:
            raise ValueError(f"A edição de {concept} não corresponde ao histórico em uso")
        sources[concept] = (document.parent, report)
    orbital_dir, radar_dir = C04 / "orbital", C04 / "sentinel1"
    orbital, radar = read_json(orbital_dir / "manifest.json"), read_json(radar_dir / "report.json")
    frame = pd.read_csv(monthly, dtype={"pivot_id": str, "query_complete": "boolean"})
    cohorts = {}
    for size in (10, 20, 30):
        pivots = read_json(DATA / "consolidated" / f"history-{size}" / "manifest.json")["pivot_ids"]
        cohorts[str(size)] = _facts(frame.loc[frame["pivot_id"].isin(pivots)])
    portfolio = {"contract": CONTRACT, "history_sha256": digest,
                 "coverage": {"cycle03": {"totals": base["totals"], "year": base["coverage"]["year"]},
                              "cycle04": {"totals": updated["totals"], "year": updated["coverage"]["year"],
                                          "cells": updated["coverage"]["chirps_cell_id"], "cohorts": cohorts}},
                 "recovery": {"attempted_positions": len(updated["recovery_positions"]), "candidate_positions": 155,
                              "new_positions": updated["totals"]["observed"] - base["totals"]["observed"],
                              "bridge_sha256": updated["bridge_sha256"]},
                 "experiments": {}, "orbital": orbital["case"],
                 "radar": {key: radar[key] for key in ("pivots", "potential_pivot_scenes", "eligible_pivot_scenes", "paired_optical_rows",
                                                       "radar_only_rows", "policy", "scope", "observations_sha256")}}
    files = ["summary.json", "history.json", "history.csv", "radar.json", "radar.csv"]
    _copy(monthly, output / "history.csv", updated["monthly"])
    _compact(output / "history.json", _records(monthly, ["pivot_id", "month", "monthly_status", "spectral_protocol", "ndvi_median",
                               "ndmi_median", "precip_mm", "chirps_cell_id", "n_accepted_scenes", "valid_pixel_pct_min", "accepted_scene_ids"]))
    radar_path = radar_dir / "observations.csv"
    _copy(radar_path, output / "radar.csv", {"sha256": radar["observations_sha256"], "bytes": radar_path.stat().st_size})
    _compact(output / "radar.json", _records(radar_path))
    for asset, proof in orbital["images"].items():
        name = f"orbital/{asset}"
        _copy(orbital_dir / "images" / asset, output / name, proof)
        files.append(name)
    for label in ("development", "replay"):
        folder, report = sources[label]
        metrics = read_json(verified_file(folder / "metrics.json", report["files"]["metrics.json"]))
        predictions = verified_file(folder / "paired_predictions.csv", report["files"]["paired_predictions.csv"])
        rows = _records(predictions)
        folds = read_json(verified_file(folder / "folds.json", report["files"]["folds.json"]))
        scenario_names = {scenario: f"models-{label}{'' if scenario == 'A_temporal' else '-' + scenario}.json"
                          for scenario in sorted({row["scenario"] for row in metrics})}
        for scenario, name in scenario_names.items():
            _compact(output / name, {"metrics": [row for row in metrics if row["scenario"] == scenario],
                                     "predictions": [row for row in rows if row["scenario"] == scenario],
                                     "folds": [row for row in folds if row["scenario"] == scenario]})
            files.append(name)
        portfolio["experiments"][label] = {key: report[key] for key in ("protocol", "configuration_sha256", "training_years", "evaluation_scope",
                                                                       "temporal_evaluation_year", "scikit_learn")}
        portfolio["experiments"][label]["files"] = scenario_names
        portfolio["experiments"][label]["features_by_model"] = report.get("features_by_model", {})
    folder, anomaly = sources["anomalies"]
    portfolio["anomalies"] = {key: anomaly[key] for key in ("cycle03", "cycle04", "threshold_sensitivity", "cases", "cycle03_cases",
                                                            "frozen_cycle02_count", "priority", "comparison_scope")}
    artifact = "cycle04-agreement.csv"
    _copy(folder / artifact, output / "anomalies.csv", anomaly["files"][artifact])
    columns = ["pivot_id", "month", "target", "agreement", "investigation_priority", "observed", "valid_pixel_pct_min", "predicted_harmonic",
               "predicted_rain", "residual_harmonic", "residual_rain", "status_harmonic", "status_rain", "precip_mm", "weather_cell", "accepted_scene_ids"]
    columns += [f"{field}_{method}" for method in ("harmonic", "rain") for field in
                ("lower", "upper", "robust_z", "persistent", "cross_index_agreement", "state", "months")]
    _compact(output / "anomalies.json", _records(folder / artifact, columns))
    _copy(folder / "cycle03-support-audit.csv", output / "cycle03-support-audit.csv", anomaly["files"]["cycle03-support-audit.csv"])
    files.extend(("anomalies.csv", "anomalies.json", "cycle03-support-audit.csv"))
    folder, observatory = sources["observatory"]
    portfolio["observatory"] = {key: value for key, value in observatory.items() if key != "files"}
    _copy(folder / "series.csv", output / "observatory.csv", observatory["files"]["series.csv"])
    _copy(folder / "inventory.json", output / "observatory-inventory.json", observatory["files"]["inventory.json"])
    _compact(output / "observatory.json", _records(folder / "series.csv"))
    files.extend(("observatory.csv", "observatory.json", "observatory-inventory.json"))
    if "regional" in sources:
        folder, report = sources["regional"]
        portfolio["regional"] = {key: report[key] for key in ("territory", "observed", "potential", "pivots", "observed_cells", "scope", "metrics")}
        _copy(folder / "predictions.csv", output / "regional.csv", report["files"]["predictions.csv"])
        files.append("regional.csv")
    _compact(output / "summary.json", portfolio)
    manifest = {"contract": CONTRACT, "history_sha256": digest,
                "files": {name: {"bytes": (output / name).stat().st_size, "sha256": checksum(output / name)} for name in sorted(files)}}
    write_json(output / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=C04 / "recovered-history-30")
    parser.add_argument("--results", type=Path, default=C04)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    manifest = run(args.history, args.results, args.output)
    print(f"{manifest['contract']}: {len(manifest['files'])} arquivos SHA-256")


if __name__ == "__main__":
    main()
