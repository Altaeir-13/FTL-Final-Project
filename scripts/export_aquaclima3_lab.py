"""Publish a separate, content-addressed Cycle 03 research snapshot to the local lab."""

import argparse
import json
from pathlib import Path

import pandas as pd

from aquaclima.modeling.development_lab import VARIANTS
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_atomic, write_json


ROOT = Path("data/aquaclima-2")
DEST = Path("web/lab")
HISTORY_FIELDS = ["pivot_id", "month", "acquisition_state", "monthly_status", "n_accepted_scenes", "ndvi_median", "ndmi_median",
                  "valid_pixel_pct_min", "precip_mm", "chirps_cell_id", "accepted_scene_ids", "batch_manifest_sha256"]


def coefficient_summary(folds: list[dict]) -> list[dict]:
    values = []
    keys = ["scenario", "comparison", "target", "method", "variable"]
    for fold in folds:
        for method, beta in fold.get("coefficients", {}).items():
            names = VARIANTS[method]
            values.extend({key: fold[key] for key in keys[:3]} | {"method": method, "variable": name, "coefficient": number}
                          for name, number in zip(names, beta[len(beta) - len(names):]))
    if not values:
        return []
    result = []
    for label, frame in pd.DataFrame(values).groupby(keys):
        series = frame["coefficient"]
        result.append(dict(zip(keys, label)) | {"fits": len(series), "median": float(series.median()),
                       "p25": float(series.quantile(.25)), "p75": float(series.quantile(.75)),
                       "positive": int(series.gt(0).sum())})
    return result


def verified_report(folder: Path, expected_monthly: str) -> dict | None:
    if not (folder / "report.json").is_file():
        return None
    report = read_json(folder / "report.json")
    if report["monthly_sha256"] != expected_monthly:
        raise ValueError(f"O experimento pertence a outro instantâneo histórico: {folder.name}")
    for name, record in report["files"].items():
        verified_file(folder / name, record)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-size", type=int, choices=(10, 20, 30), required=True)
    args = parser.parse_args()
    spectra = ROOT / "orbital/cycle03"
    spatial = read_json(spectra / "manifest.json")
    coverage = {}
    history = None
    for size in (10, 20, 30):
        directory = ROOT / "consolidated" / f"history-{size}"
        report = read_json(directory / "manifest.json")
        monthly = verified_file(directory / "monthly.csv", report["monthly"])
        coverage[str(size)] = {key: report[key] for key in ("totals", "coverage", "size")} | {"monthly_sha256": report["monthly"]["sha256"]}
        if size == 30:
            rows = pd.read_csv(monthly, usecols=HISTORY_FIELDS, dtype={"pivot_id": str, "month": str})
            rows["accepted_scene_ids"] = rows["accepted_scene_ids"].map(json.loads)
            history = {"monthly_sha256": report["monthly"]["sha256"], "positions": json.loads(rows.to_json(orient="records"))}

    model_folder = ROOT / "models" / f"cycle03-development-{args.model_size}"
    model = verified_report(model_folder, coverage[str(args.model_size)]["monthly_sha256"])
    if not model or model["cohort_size"] != args.model_size:
        raise ValueError("O relatório de modelos não corresponde à coorte declarada")
    predictions = pd.read_csv(model_folder / "paired_predictions.csv", dtype={"pivot_id": str})
    model["predictions"] = json.loads(predictions.to_json(orient="records"))
    model["metrics"] = read_json(model_folder / "metrics.json")
    model["standardized_coefficients"] = coefficient_summary(read_json(model_folder / "folds.json"))
    diagnostic = read_json(ROOT / "models/cycle03-climate-diagnostics/report.json")
    residuals = read_json(ROOT / "models/cycle03-residual-sensitivity/report.json")
    models = ROOT / "models"
    replay = verified_report(models / f"cycle03-replay-2025-{args.model_size}", model["monthly_sha256"])
    elastic = verified_report(models / f"cycle03-elastic-net-{args.model_size}", model["monthly_sha256"])
    extra_run = verified_report(models / "cycle03-development-30", history["monthly_sha256"])
    diagnostic_folder = models / "cycle03-expanded-residuals-30"
    expanded = verified_report(diagnostic_folder, history["monthly_sha256"])
    if expanded:
        residual_fields = ["pivot_id", "month", "target", "model", "observed", "predicted", "residual", "valid_pixel_pct_min",
                           "center", "lower", "upper", "robust_z", "months", "status", "direction", "persistent", "cross_index_agreement", "priority"]
        rows = pd.read_csv(diagnostic_folder / "residuals.csv", dtype={"pivot_id": str, "month": str}, usecols=residual_fields)
        expanded["rows"] = json.loads(rows.to_json(orient="records"))
    for case in spatial["cases"]:
        for image in case["rgb"]:
            for crop in image["extra_crops"].values():
                crop.pop("path")
    files = {}
    for name, record in spatial["images"].items():
        image = verified_file(spectra / "images" / name, record)
        write_atomic(DEST / name, image.read_bytes())
        files[name] = record
    data_path = DEST / "cycle03.json"
    data = {"contract": "aquaclima-cycle03-v1", "coverage": coverage, "history": history, "development": model,
            "spatial": spatial, "diagnostics": diagnostic, "residual_sensitivity": residuals, "replay_2025": replay,
            "elastic_net": elastic, "development_30": extra_run, "expanded_residuals": expanded}
    write_atomic(data_path, (json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8"))
    files[data_path.name] = {"bytes": data_path.stat().st_size, "sha256": checksum(data_path)}
    write_json(DEST / "cycle03-manifest.json", {"contract": "aquaclima-cycle03-v1", "files": files})
    print(f"Instantâneo do Ciclo 03 com {data_path.stat().st_size} bytes e {len(spatial['images'])} imagens")


if __name__ == "__main__":
    main()
