"""Replay exploratory residual thresholds without altering the Cycle 02 flags."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.modeling.experiment_v2 import CLIMATE, HARMONIC
from aquaclima.modeling.residuals import KEYS, POLICY, _verified_predictions, calibration_limits
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


VERSION = "cycle03-development-residual-sensitivity-v1"
SCENARIOS = ((2.5, .10), (3.0, .15), (3.5, .20))


def _directions(rows: pd.DataFrame, floor: float) -> np.ndarray:
    magnitude = (rows["residual"] - rows["center"]).abs().ge(floor)
    return np.select([magnitude & rows["residual"].lt(rows["lower"]), magnitude & rows["residual"].gt(rows["upper"])],
                     ["below", "above"], "")


def frozen_flags(frozen: Path) -> tuple[Path, set[tuple]]:
    baseline = read_json(frozen / "report.json")
    original = verified_file(frozen / "residual_diagnostics.csv", baseline["file"])
    reference = pd.read_csv(original, dtype={"pivot_id": str})
    flags = set(reference.loc[reference["diagnostic_status"].eq("experimental_outlier"), KEYS].itertuples(index=False, name=None))
    if len(flags) != baseline["counts"]["experimental_outlier"]:
        raise ValueError("Sinalizações congeladas divergentes")
    return original, flags


def review_priority(rows: pd.DataFrame, multiplier: float) -> set[tuple]:
    detected = rows.loc[rows["status"].eq("experimental_outlier")]
    keys = set(detected[[*KEYS, "direction"]].itertuples(index=False, name=None))
    rows["persistent"], rows["cross_index_agreement"] = False, False
    for item in detected.itertuples():
        previous = str(pd.Period(item.month) - 1)
        other = "ndvi_median" if item.target == "ndmi_median" else "ndmi_median"
        rows.loc[item.Index, "persistent"] = (item.pivot_id, previous, item.target, item.direction) in keys
        rows.loc[item.Index, "cross_index_agreement"] = (item.pivot_id, item.month, other, item.direction) in keys
    rows["priority"] = (rows["persistent"].astype(int) + rows["cross_index_agreement"].astype(int) +
                        rows["robust_z"].abs().ge(multiplier + 1).astype(int)).where(rows["status"].eq("experimental_outlier"))
    return keys


def run(calibration: Path, evaluation: Path, monthly: Path, frozen: Path, output: Path) -> dict:
    original, flags = frozen_flags(frozen)
    policy = read_json(POLICY)
    quality = pd.read_csv(monthly, dtype={"pivot_id": str, "month": str}, usecols=["pivot_id", "month", "valid_pixel_pct_min"])
    reports, records = [], []
    for model in (HARMONIC, CLIMATE):
        train_report, development = _verified_predictions(calibration, 2024, model)
        eval_report, held = _verified_predictions(evaluation, 2025, model)
        if (train_report["training_years"] != [2022, 2023] or eval_report["training_years"] != [2022, 2023, 2024]
                or train_report["development_sha256"] != eval_report["development_sha256"]
                or eval_report["evaluation_sha256"] != checksum(monthly)):
            raise ValueError("A sensibilidade requer as predições cronológicas verificadas")
        held = held.merge(quality, on=KEYS[:2], validate="many_to_one")
        for multiplier, floor in SCENARIOS:
            cutoff_rows = []
            for (pivot, target), frame in development.groupby(["pivot_id", "target"]):
                values = frame.dropna(subset=["observed", "predicted"])
                errors = (values["observed"] - values["predicted"]).to_numpy()
                cutoffs = calibration_limits(errors, policy | {"mad_multiplier": multiplier})
                p10, p90 = np.quantile(errors, [.1, .9]) if len(errors) else (None, None)
                cutoff_rows.append({"pivot_id": pivot, "target": target, "development_p10": p10, "development_p90": p90,
                                    **cutoffs})
            cuts = pd.DataFrame(cutoff_rows).rename(columns={"median": "center"})
            rows = held.merge(cuts, on=["pivot_id", "target"], validate="many_to_one")
            rows["residual"] = rows["observed"] - rows["predicted"]
            stable = rows["state"].eq("exploratory_eligible")
            scale = rows["mad"] * policy["mad_to_scale"]
            rows["robust_z"] = ((rows["residual"] - rows["center"]) / scale).where(stable)
            rows["direction"] = _directions(rows, floor)
            rows["status"] = np.select([rows["observed"].isna(), rows["predicted"].isna(), rows["valid_pixel_pct_min"].isna(),
                                        rows["valid_pixel_pct_min"].lt(policy["minimum_valid_pixel_pct"]), ~stable,
                                        rows["direction"].ne("")], ["missing_observation", "model_unavailable", "quality_unavailable",
                                        "quality_review", "abstain_calibration", "experimental_outlier"], "within_limits")
            keys = review_priority(rows, multiplier)
            detected = rows.loc[rows["status"].eq("experimental_outlier")]
            records.append(rows.assign(mad_multiplier=multiplier, absolute_floor=floor))
            overlap = len(flags & {key[:3] for key in keys})
            reports.append({"model": model, "mad_multiplier": multiplier, "absolute_floor": floor, "frozen_flags_overlap": overlap,
                            "counts": rows["status"].value_counts().to_dict(), "directions": detected["direction"].value_counts().to_dict()})
    path = _write_csv(output / "scenarios.csv", pd.concat(records, ignore_index=True))
    result = {"version": VERSION, "calibration": "2024_out_of_sample", "assessment": "2025_retrospective",
              "preserved_flags": len(flags), "frozen_flags_sha256": checksum(original), "policy_sha256": checksum(POLICY),
              "priority_components": ["same-direction previous month", "same-direction other index", "robust z beyond multiplier + 1"],
              "scenarios": reports, "file": {"sha256": checksum(path), "bytes": path.stat().st_size}}
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    root = Path("data/aquaclima-2/models")
    result = run(root / "development-2024", root / "evaluation-2025",
                 Path("data/aquaclima-2/sentinel/paracatu-5/2025-12-31/consolidated/monthly.csv"),
                 root / "residuals-2025", root / "cycle03-residual-sensitivity")
    print(f"{len(result['scenarios'])} cenários; {result['preserved_flags']} sinalizações históricas verificadas")


if __name__ == "__main__":
    main()
