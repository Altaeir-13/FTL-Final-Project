"""Screen experimental spectral residuals against development-only robust limits."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.modeling.experiment_v2 import CLIMATE, DEFAULT_PROTOCOL, TARGETS
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.storage.http import checksum, write_json


POLICY = Path("configs/aquaclima-2-residual-v1.json")
KEYS = ["pivot_id", "month", "target"]


def _verified_predictions(directory: Path, year: int, model: str) -> tuple[dict, pd.DataFrame]:
    report = json.loads((directory / "report.json").read_bytes())
    source = directory / "predictions.csv"
    if (year != report["evaluation_year"] or checksum(source) != report["files"]["predictions"]["sha256"]
            or report["protocol_sha256"] != checksum(DEFAULT_PROTOCOL)):
        raise ValueError(f"Predições ou protocolo divergentes: {directory}")
    predictions = pd.read_csv(source, dtype={"pivot_id": str, "month": str})
    rows = predictions.loc[predictions["method"].eq(model)].copy()
    if (rows.empty or rows.duplicated(KEYS).any() or not rows["month"].str.fullmatch(fr"{year}-(0[1-9]|1[0-2])").all()
            or not rows["target"].isin(TARGETS).all() or not rows["observed"].dropna().between(-1, 1).all()
            or np.isinf(rows["predicted"]).any()):
        raise ValueError("Série de resíduos fora da coorte, ano ou contrato esperados")
    return report, rows


def calibration_limits(errors: np.ndarray, policy: dict) -> dict:
    size = len(errors)
    result = {"months": size, "median": None, "mad": None, "lower": None, "upper": None,
              "width_ratio": None, "state": "insufficient_calendar_months"}
    if size < policy["minimum_calibration_months"]:
        return result

    def stats(values):
        center = float(np.median(values))
        mad = float(np.median(np.abs(values - center)))
        return center, mad

    center, mad = stats(errors)
    limit = policy["mad_to_scale"] * policy["mad_multiplier"]
    folds = [(center, mad), *(stats(np.delete(errors, i)) for i in range(size))]
    result.update(median=center, mad=mad)
    if any(spread <= 1e-12 for _, spread in folds):
        return result | {"state": "zero_or_unstable_mad"}
    lower = min(location - limit * spread for location, spread in folds)
    upper = max(location + limit * spread for location, spread in folds)
    ratio = (upper - lower) / (2 * limit * mad)
    result["width_ratio"] = ratio
    if ratio > policy["maximum_jackknife_width_ratio"]:
        return result | {"state": "unstable_under_month_omission"}
    return result | {"lower": lower, "upper": upper, "state": "exploratory_eligible"}


def run(calibration: Path, evaluation: Path, monthly: Path, output: Path, *, policy_path: Path = POLICY) -> dict:
    policy = json.loads(policy_path.read_bytes())
    year = policy["calibration_year"]
    if year != 2024 or policy["model"] != CLIMATE:
        raise ValueError("A calibração v1 requer a Ridge climática fora da amostra de 2024")
    original, dev = _verified_predictions(calibration, year, CLIMATE)
    eval_report, held = _verified_predictions(evaluation, 2025, CLIMATE)
    if (original["training_years"] != [2022, 2023] or eval_report["training_years"] != [2022, 2023, 2024]
            or original["development_sha256"] != eval_report["development_sha256"]
            or checksum(monthly) != eval_report["evaluation_sha256"]):
        raise ValueError("A calibração e a avaliação exigem janelas cronológicas e dados verificados")

    quality = pd.read_csv(monthly, dtype={"pivot_id": str, "month": str})
    quality = quality[["pivot_id", "month", "valid_pixel_pct_min"]]
    rows = held.merge(quality, on=["pivot_id", "month"], validate="many_to_one", how="left")
    if rows.loc[rows["observed"].notna(), "valid_pixel_pct_min"].isna().any():
        raise ValueError("Observação sem referência à qualidade de pixels")
    keys = ["pivot_id", "target"]
    limits = {}
    for identity, pivot in dev.groupby(keys):
        observed = pivot.dropna(subset=["observed", "predicted"])
        errors = observed["observed"].to_numpy() - observed["predicted"].to_numpy()
        limits[identity] = calibration_limits(errors, policy) | {"sample_months": observed["month"].tolist()}
    cutoffs = pd.DataFrame([dict(zip(keys, key)) | {k: cutoff[k] for k in ("median", "lower", "upper", "state")}
                            for key, cutoff in limits.items()])
    rows = rows.merge(cutoffs, on=keys, validate="many_to_one", how="left")
    rows["residual"] = rows["observed"] - rows["predicted"]
    rows["absolute_residual"] = rows["residual"].abs()
    base = rows["predicted"].abs()
    rows["relative_absolute_residual"] = rows["absolute_residual"] / base.where(base.ge(policy["minimum_prediction_for_relative_residual"]))
    rows["direction"] = np.select([rows["residual"].lt(rows["lower"]), rows["residual"].gt(rows["upper"])], ["below", "above"], "")
    rows["diagnostic_status"] = np.select(
        [rows["observed"].isna(), rows["predicted"].isna(), rows["valid_pixel_pct_min"].lt(policy["minimum_valid_pixel_pct"]),
         rows["state"].ne("exploratory_eligible"), rows["direction"].ne("")],
        ["missing_observation", "model_unavailable", "quality_review", "insufficient_calibration", "experimental_outlier"],
        "within_experimental_limits",
    )
    rows["persistent"] = False
    rows["concordant"] = False
    flags = rows.loc[rows["diagnostic_status"].eq("experimental_outlier")].copy()
    flag_set = set(flags[["pivot_id", "month", "target", "direction"]].itertuples(index=False, name=None))
    for item in flags.itertuples():
        previous = str(pd.Period(item.month, freq="M") - 1)
        rows.loc[item.Index, "persistent"] = (item.pivot_id, previous, item.target, item.direction) in flag_set
        other = next(target for target in TARGETS if target != item.target)
        rows.loc[item.Index, "concordant"] = (item.pivot_id, item.month, other, item.direction) in flag_set
    rows["review_priority"] = np.select([rows["persistent"] | rows["concordant"], rows["diagnostic_status"].eq("experimental_outlier"),
                                          rows["diagnostic_status"].eq("quality_review")],
                                         ["priority_review", "spectral_review", "quality_review"], "")
    output_file = _write_csv(output / "residual_diagnostics.csv", rows)
    result = {
        "protocol": policy["version"], "policy_sha256": checksum(policy_path), "model": CLIMATE,
        "calibration_year": year, "evaluation_year": 2025, "climate_cell_count": eval_report["climate_cell_count"],
        "calibration_prediction_sha256": original["files"]["predictions"]["sha256"],
        "evaluation_prediction_sha256": eval_report["files"]["predictions"]["sha256"],
        "thresholds": [{"pivot_id": pivot, "target": target} | entry for (pivot, target), entry in limits.items()],
        "counts": rows["diagnostic_status"].value_counts().to_dict(), "agronomic_confirmations": 0,
        "eligible_flags_outside_pilot_months": int((rows["diagnostic_status"].eq("experimental_outlier") & ~rows["previously_sampled_month"]).sum()),
        "file": {"bytes": output_file.stat().st_size, "sha256": checksum(output_file)},
    }
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--monthly", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to(Path.cwd() / "data/aquaclima-2/models"):
        parser.error("Use uma saída dentro de data/aquaclima-2/models/")
    report = run(args.calibration, args.evaluation, args.monthly, args.output)
    print(json.dumps(report["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
