"""Calibrate experimental spectral residuals on the expanded development sample."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.modeling.development_lab import PROTOCOL, REPLAY
from aquaclima.modeling.residual_sensitivity import _directions, frozen_flags, review_priority
from aquaclima.modeling.residuals import KEYS, calibration_limits
from aquaclima.modeling.seasonal import TARGETS, _write_csv
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


ROOT = Path("data/aquaclima-2")
POLICY = Path("configs/aquaclima-2-expanded-residual-v1.json")


def predictions(directory: Path, expected_hash: str, monthly_hash: str, year: int, policy: dict) -> tuple[pd.DataFrame, str]:
    report = read_json(directory / "report.json")
    if report["protocol_sha256"] != expected_hash or report["monthly_sha256"] != monthly_hash:
        raise ValueError("As predições não correspondem à configuração e ao histórico declarados")
    record = report["files"]["paired_predictions.csv"]
    path = verified_file(directory / "paired_predictions.csv", record)
    rows = pd.read_csv(path, dtype={"pivot_id": str, "month": str, "fold": str})
    rows = rows.loc[rows["scenario"].eq("A_temporal") & rows["comparison"].eq(policy["comparison"])]
    if (rows.empty or rows.duplicated(KEYS).any() or not rows["month"].str.startswith(f"{year}-").all()
            or not rows["fold"].eq(str(year)).all() or not np.isfinite(rows[["observed", *policy["models"]]]).all().all()):
        raise ValueError("Recorte temporal ou valores das predições incompatíveis")
    return rows[[*KEYS, "observed", *policy["models"]]], record["sha256"]


def calibrate(rows: pd.DataFrame, quality: pd.DataFrame, policy: dict) -> list[dict]:
    eligible = rows.merge(quality[[*KEYS[:2], "valid_pixel_pct_min"]], on=KEYS[:2], validate="many_to_one")
    eligible = eligible.loc[eligible["valid_pixel_pct_min"].ge(policy["minimum_valid_pixel_pct"])]
    groups = dict(tuple(eligible.groupby(["pivot_id", "target"])))
    identities = list(rows[["pivot_id", "target"]].drop_duplicates().itertuples(index=False, name=None))
    records = []
    for model in policy["models"]:
        for pivot, target in identities:
            frame = groups.get((pivot, target), eligible.iloc[:0])
            errors = (frame["observed"] - frame[model]).to_numpy()
            quantiles = np.quantile(errors, [.10, .90]).tolist() if len(errors) else [None, None]
            records.append({"pivot_id": pivot, "target": target, "model": model, "sample_months": sorted(frame["month"].tolist()),
                            "development_p10": quantiles[0], "development_p90": quantiles[1], **calibration_limits(errors, policy)})
    return records


def classify(positions: pd.DataFrame, cuts: list[dict], model: str, policy: dict) -> pd.DataFrame:
    limits = pd.DataFrame(cuts).loc[lambda df: df["model"].eq(model)].drop(columns="sample_months")
    rows = positions.rename(columns={model: "predicted"})[[*KEYS, "observed", "predicted", "valid_pixel_pct_min"]]
    rows = rows.merge(limits, on=["pivot_id", "target"], how="left", validate="many_to_one").rename(columns={"median": "center"})
    rows["model"] = model
    rows["residual"] = rows["observed"] - rows["predicted"]
    rows["absolute_residual"] = rows["residual"].abs()
    base = rows["predicted"].abs()
    rows["relative_absolute_residual"] = rows["absolute_residual"] / base.where(base.ge(policy["minimum_prediction_for_relative_residual"]))
    stable = rows["state"].eq("exploratory_eligible")
    scale = (rows["mad"] * policy["mad_to_scale"]).where(stable)
    rows["robust_z"] = (rows["residual"] - rows["center"]) / scale
    rows["direction"] = _directions(rows, policy["minimum_centered_residual"])
    rows["status"] = np.select([rows["observed"].isna(), rows["predicted"].isna(), rows["valid_pixel_pct_min"].isna(),
                                rows["valid_pixel_pct_min"].lt(policy["minimum_valid_pixel_pct"]), ~stable, rows["direction"].ne("")],
                               ["missing_observation", "model_unavailable", "quality_unavailable", "quality_review",
                                "abstain_calibration", "experimental_outlier"], "within_limits")
    rows.loc[~rows["status"].eq("experimental_outlier"), "direction"] = ""
    review_priority(rows, policy["mad_multiplier"])
    return rows


def run(history: Path, development: Path, replay: Path, frozen: Path, output: Path, policy_path: Path = POLICY) -> dict:
    policy = read_json(policy_path)
    if (policy["calibration_year"], policy["assessment_year"], policy["models"]) != (2024, 2025, ["harmonic", "rain"]):
        raise ValueError("Política de calibração temporal incompatível")
    manifest = read_json(history / "manifest.json")
    monthly = verified_file(history / "monthly.csv", manifest["monthly"])
    source_hash = manifest["monthly"]["sha256"]
    table = pd.read_csv(monthly, dtype={"pivot_id": str, "month": str})
    calibration, calibration_hash = predictions(development, checksum(PROTOCOL), source_hash, 2024, policy)
    thresholds = calibrate(calibration, table, policy)
    write_json(output / "thresholds.json", thresholds)
    assessment, assessment_hash = predictions(replay, checksum(REPLAY), source_hash, 2025, policy)
    held = table.loc[table["year"].eq(2025)].melt(id_vars=[*KEYS[:2], "valid_pixel_pct_min"], value_vars=TARGETS,
                                                 var_name="target", value_name="observed")
    held = held.merge(assessment, on=KEYS, how="left", suffixes=("", "_scored"), validate="one_to_one")
    paired = held["observed_scored"].notna()
    if len(held) != manifest["size"] * 24 or not np.allclose(held.loc[paired, "observed"], held.loc[paired, "observed_scored"], rtol=0, atol=1e-12):
        raise ValueError("Observações pontuadas divergem da base verificada")
    original, flags = frozen_flags(frozen)
    rows, summaries, scored, detected = [], [], {}, {}
    for model in policy["models"]:
        frame = classify(held, thresholds, model, policy)
        scored[model] = set(frame.loc[frame["status"].isin(["experimental_outlier", "within_limits"]), KEYS].itertuples(index=False, name=None))
        outliers = frame.loc[frame["status"].eq("experimental_outlier")]
        detected[model] = set(outliers[KEYS].itertuples(index=False, name=None))
        summaries.append({"model": model, "states": frame["status"].value_counts().to_dict(),
                          "directions": outliers["direction"].value_counts().to_dict(), "persistent": int(outliers["persistent"].sum()),
                          "cross_index_agreement": int(outliers["cross_index_agreement"].sum()),
                          "frozen_eligible": len(flags & scored[model]), "frozen_overlap": len(flags & detected[model])})
        rows.append(frame)
    intersection = set.intersection(*scored.values())
    output_file = _write_csv(output / "residuals.csv", pd.concat(rows, ignore_index=True))
    thresholds_path = output / "thresholds.json"
    result = {"protocol": policy["version"], "scope": policy["scope"], "policy_sha256": checksum(policy_path),
              "size": manifest["size"], "calibration_year": 2024, "assessment_year": 2025, "monthly_sha256": source_hash,
              "calibration_sha256": calibration_hash, "assessment_sha256": assessment_hash,
              "frozen_count": len(flags), "frozen_sha256": checksum(original), "methods": summaries,
              "paired_support": len(intersection), "paired_flags": {model: len(keys & intersection) for model, keys in detected.items()},
              "paired_flags_in_common": len(set.intersection(*detected.values()) & intersection),
              "agronomic_confirmations": 0,
              "files": {path.name: {"sha256": checksum(path), "bytes": path.stat().st_size} for path in (output_file, thresholds_path)}}
    write_json(output / "report.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(20, 30), required=True)
    args = parser.parse_args()
    models = ROOT / "models"
    output = models / f"cycle03-expanded-residuals-{args.size}"
    with _data_lock(output):
        result = run(ROOT / "consolidated" / f"history-{args.size}", models / f"cycle03-development-{args.size}",
                     models / f"cycle03-replay-2025-{args.size}", models / "residuals-2025", output)
    print(f"{result['protocol']}: {result['paired_support']} posicoes-indice comparaveis; {result['paired_flags']}")


if __name__ == "__main__":
    main()
