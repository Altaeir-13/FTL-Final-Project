"""Build the WebGIS experimental package from local, verified science outputs."""

import argparse
import json
from pathlib import Path

import pandas as pd
from shapely.geometry import mapping, shape

from aquaclima.reporting.cohort_series import curated, read_json, verified_file as validate
from aquaclima.storage.http import checksum, write_atomic, write_json


ROOT = Path("data/aquaclima-2")
TERRITORY = Path("docs/evidencias/aquaclima-2/territorio/sao-marcos-v1")
OUT = Path("web/lab")
EVAL = ROOT / "models/evaluation-2025"
RESIDUAL = ROOT / "models/residuals-2025"
ORBITAL = ROOT / "orbital"
ANCHORS = ROOT / "sentinel/paracatu-5/2025-12-31"
EXPERIMENT_2026 = ROOT / "sentinel/paracatu-pb513/2026-11-26"
CLIMATE = Path("data/aquaclima-2.0/chirps/sao-marcos-10")
TEMPERATURE = Path("data/aquaclima-2.0/temperature/power-2022-2025")
BASIN = Path("data/raw/ana/sao-marcos.geojson")
MONTHLY = ["pivot_id", "month", "monthly_status", "batch_status", "n_accepted_scenes", "n_attempted_scenes",
           "ndvi_median", "ndmi_median", "valid_pixel_pct_min", "first_observation_date", "last_observation_date", "accepted_scene_ids"]


def table(path: Path, columns: list[str] | None = None) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"pivot_id": str, "month": str, "scene_id": str}, usecols=columns)


def records(frame: pd.DataFrame) -> list[dict]:
    return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")


def annual() -> tuple[list, list, dict]:
    groups = read_json(TERRITORY / "groups-10/manifest.json")["groups"]
    sources, rows, seen = [], [], set()
    for group in groups:
        root = ANCHORS if group["historic_cache_identity_retained"] else ROOT / "sentinel" / group["id"] / "2025-12-31"
        summary, report = curated(root)
        if summary["pivots_sha256"] != group["sha256"]:
            raise ValueError("A série mensal diverge da coorte catalogada")
        monthly = table(validate(root / "curated/monthly.csv", summary["files"]["monthly"]), MONTHLY)
        monthly["acquisition_stage"] = monthly["month"].map({key: value["state"] for key, value in summary["monthly"].items()})
        if set(monthly["pivot_id"]) != set(group["pivot_ids"]) or seen & set(monthly["pivot_id"]):
            raise ValueError("Identidade de pivô duplicada ou divergente entre grupos")
        seen.update(monthly["pivot_id"])
        sources.append({"group": group["id"], "summary_sha256": checksum(report), "monthly_sha256": summary["files"]["monthly"]["sha256"]})
        rows.append(monthly)
    rain_manifest = read_json(CLIMATE / "climate-manifest.json")
    rain_columns = ["pivot_id", "month", "precip_mm", "precip_status", "chirps_cell_lat", "chirps_cell_lon"]
    rain = table(validate(CLIMATE / "precipitation-2025.csv", rain_manifest["outputs"]["precipitation_2025"]), rain_columns)
    historical_rain = table(validate(CLIMATE / "precipitation.csv", rain_manifest["outputs"]["precipitation"]), rain_columns)
    calendar = pd.concat(rows, ignore_index=True).merge(rain, on=["pivot_id", "month"], validate="one_to_one", how="left")
    if len(calendar) != 120 or calendar["precip_status"].ne("ok").any():
        raise ValueError("Calendário da coorte 10 ou cobertura CHIRPS divergente")
    return records(calendar), records(historical_rain), {"groups": sources, "rain_manifest_sha256": checksum(CLIMATE / "climate-manifest.json")}


def expanded_annual(size: int, coorts: dict) -> dict:
    folder = ROOT / "consolidated" / f"annual-{size}"
    series = folder / "manifest.json"
    report = read_json(series)
    if report["pivot_ids"] != coorts[str(size)] or report["contract"] != "sao-marcos-annual-2025-v1":
        raise ValueError("A série ampliada diverge da coorte territorial")
    new_ids = set(coorts[str(size)]) - set(coorts["10"])
    frame = table(validate(folder / "monthly.csv", report["monthly"]), MONTHLY + ["acquisition_stage"])
    frame = frame.loc[frame["pivot_id"].isin(new_ids)]
    climate = CLIMATE.parent / f"sao-marcos-{size}"
    climate_manifest = climate / "climate-manifest.json"
    rain_record = read_json(climate_manifest)
    columns = ["pivot_id", "month", "precip_mm", "precip_status", "chirps_cell_lat", "chirps_cell_lon"]
    rain = table(validate(climate / "precipitation.csv", rain_record["outputs"]["precipitation"]), columns)
    rain = rain.loc[rain["pivot_id"].isin(new_ids)]
    joined = frame.merge(rain.loc[rain["month"].str.startswith("2025-")], on=["pivot_id", "month"], how="left", validate="one_to_one")
    if (len(joined) != len(new_ids) * 12 or len(rain) != len(new_ids) * 48 or not joined["acquisition_stage"].eq("complete").all()
            or not joined["precip_status"].eq("ok").all() or set(joined["pivot_id"]) != new_ids):
        raise ValueError("Série ampliada com lacunas no calendário ou nas fontes de contexto")
    return {"size": size, "rows": records(joined), "rain_history": records(rain), "series_manifest_sha256": checksum(series),
            "rain_manifest_sha256": checksum(climate_manifest)}


def experimental_2026() -> dict | None:
    if not (EXPERIMENT_2026 / "curated/summary.json").is_file():
        return None
    summary, report = curated(EXPERIMENT_2026)
    folder = EXPERIMENT_2026 / "consolidated"
    con = read_json(folder / "summary.json")
    if con["pivots_sha256"] != summary["pivots_sha256"] or con["monthly"] != summary["monthly"]:
        raise ValueError("O consolidado climático de 2026 diverge dos lotes espectrais")
    rows = table(validate(folder / "monthly.csv", con["files"]["monthly"]), MONTHLY + ["acquisition_stage", "precip_mm", "precip_status"])
    data = {"rows": records(rows), "status": summary["monthly"], "observations": summary["accepted_observations"],
            "source_sha256": checksum(report), "through": "2026-11-26"}
    directory = ROOT / "models/evaluation-2026"
    if (directory / "report.json").is_file():
        data["models"] = model_outputs(directory)
    return data


def model_outputs(directory: Path) -> dict:
    report = read_json(directory / "report.json")
    data = {"macro": report["macro_metrics"], "input_sha256": report["evaluation_sha256"],
            "predictions": records(table(validate(directory / "predictions.csv", report["files"]["predictions"]))),
            "individual": records(table(validate(directory / "common_month_metrics.csv", report["files"]["metrics"]))),
            "protocol_sha256": report["protocol_sha256"], "climate_cells": report["climate_cell_count"]}
    return data


def temperature() -> dict:
    report = read_json(TEMPERATURE / "manifest.json")
    if report["pivots_sha256"] != checksum(TERRITORY / "cohort-30.geojson"):
        raise ValueError("A amostra térmica deve corresponder à coorte São Marcos de 30")
    rows = table(validate(TEMPERATURE / "temperature.csv", report["outputs"]["temperature.csv"]))
    cells = table(validate(TEMPERATURE / "pivot_cells.csv", report["outputs"]["pivot_cells.csv"]))
    return {"rows": records(rows), "membership": dict(zip(cells["pivot_id"], cells["power_cell_id"])),
            "native_grid": report["native_grid"], "units": report["units"], "manifest_sha256": checksum(TEMPERATURE / "manifest.json")}


def sensitivity(annual_size: int) -> dict:
    folders = {"temperature": ROOT / "models/temperature-2025", "transfer": ROOT / "models" / f"spatial-transfer-{annual_size}"}
    output = {}
    for name, folder in folders.items():
        source = folder / "report.json"
        report = read_json(source)
        validate(folder / "common_month_metrics.csv", report["files"]["metrics"])
        parameters = validate(folder / "parameters.json", report["files"]["parameters"])
        pivot_count = len(report["evaluation_pivots"]) if name == "transfer" else len({row["pivot_id"] for row in read_json(parameters)})
        cell_count = len(report["evaluation_chirps_cells"]) if name == "transfer" else report["temperature_cell_count"]
        output[name] = {"macro": report["macro_metrics"], "protocol_sha256": report["protocol_sha256"],
                        "report_sha256": checksum(source), "evaluation_year": report["evaluation_year"],
                        "pivot_count": pivot_count, "cell_count": cell_count}
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-sensitivity", action="store_true", help="Inclui as comparações térmica e territorial verificadas")
    parser.add_argument("--annual-size", type=int, choices=(10, 20, 30), default=10, help="Inclui apenas coortes anuais consolidadas")
    args = parser.parse_args()
    territory = read_json(TERRITORY / "manifest.json")
    for number in (10, 20, 30):
        geo = TERRITORY / f"cohort-{number}.geojson"
        if checksum(geo) != territory["cohorts"][str(number)]["sha256"]:
            raise ValueError(f"Geometria territorial divergente: {geo}")
    geodata = read_json(TERRITORY / "cohort-30.geojson")
    for feature in geodata["features"]:
        point = shape(feature["geometry"]).representative_point()
        feature["properties"]["map_point"] = [point.x, point.y]
    basin_record = territory["inputs"]["data/"]["raw/ana/sao-marcos.geojson"]
    basin = read_json(validate(BASIN, basin_record))["features"][0]
    boundary = shape(basin["geometry"]).simplify(.0005, preserve_topology=True)
    if basin["properties"]["sgautomoni"] != "SMA" or not boundary.is_valid:
        raise ValueError("Limite cartográfico da bacia não corresponde ao inventário ANA")
    context = {"type": "Feature", "geometry": mapping(boundary), "properties": {"source_sha256": basin_record["sha256"],
                "label": "Bacia do rio São Marcos · ANA/SNIRH", "display_tolerance_degrees": .0005}}
    pivots = [feature["properties"]["pivot_id"] for feature in geodata["features"]]
    coorts = {str(n): territory["cohorts"][str(n)]["pivot_ids"] for n in (10, 20, 30)}
    orbital = read_json(ORBITAL / "manifest.json")
    cross = table(validate(ORBITAL / "spatial_features.csv", orbital["features"]))
    second = orbital["second_scene"]
    cross_november = table(validate(ORBITAL / "spatial_features_november.csv", second["features"]))
    for spatial in (cross, cross_november):
        if len(spatial) != len(set(spatial["pivot_id"])) or not set(spatial["pivot_id"]) <= set(pivots):
            raise ValueError("Proveniência espacial não corresponde à amostra ANA")
    monthly, historical_rain, sources = annual()
    diagnostics = read_json(RESIDUAL / "report.json")
    diagnostics["rows"] = records(table(validate(RESIDUAL / "residual_diagnostics.csv", diagnostics["file"])))
    document = {"contract": "aquaclima-lab-1", "geometries": geodata, "basin_context": context, "cohorts": coorts,
                "common": {"scene": orbital["scene"], "rows": records(cross), "summary": orbital["features"]},
                "common_november": {"scene": second["scene"], "rows": records(cross_november), "summary": second["features"]},
                "monthly_2025": monthly, "rain_history": historical_rain, "temperature": temperature(),
                "experimental_2026": experimental_2026(),
                "models": model_outputs(EVAL), "residuals": diagnostics, "orbital_pairs": orbital["pairs"],
                "source_hashes": sources | {"cohort_sha256": checksum(TERRITORY / "cohort-30.geojson"),
                                             "orbital_manifest_sha256": checksum(ORBITAL / "manifest.json")}}
    if args.with_sensitivity:
        document["sensitivity"] = sensitivity(args.annual_size)
    if args.annual_size > 10:
        document["expanded_2025"] = expanded_annual(args.annual_size, coorts)
    contents = (json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    metadata = {}
    for name, image in orbital["images"].items():
        asset = validate(ORBITAL / "images" / name, image)
        write_atomic(OUT / name, asset.read_bytes())
        metadata[name] = image
    path = OUT / "data.json"
    write_atomic(path, contents)
    metadata[path.name] = {"bytes": path.stat().st_size, "sha256": checksum(path)}
    write_json(OUT / "manifest.json", {"contract": document["contract"], "files": metadata})
    print(f"Laboratório exportado com {len(pivots)} geometrias, {args.annual_size * 12} pivô-mês de 2025 e {len(metadata) - 1} imagens verificadas.")


if __name__ == "__main__":
    main()
