"""Derive portable product views from the verified Cycle 04 inputs, without HTTP."""

import csv
import json
import math
from pathlib import Path
from unittest.mock import patch

import numpy as np
from matplotlib import colormaps

from aquaclima.reporting.orbital import INDEX_RANGES, _grids, _png
from aquaclima.storage.http import checksum, write_json
from render_aquaclima4_orbital import DAYS, PIVOT, SOURCE

EVIDENCE = Path("docs/evidencias/aquaclima-2")
LAB = Path("web/lab")
OUTPUT = LAB / "cycle05"
GUADALUPE = Path("data/aquaclima-2/sentinel/cycle04-guadalupe-10/2025-12-31/curated/monthly.csv")


def read(path):
    return json.loads(path.read_bytes())


def require_hash(path, expected):
    if checksum(path) != expected:
        raise ValueError(f"SHA-256 divergente no insumo {path.name}")


def compact(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def monthly_regional(report, summary):
    require_hash(GUADALUPE, report["target_monthly_sha256"])
    with GUADALUPE.open(encoding="utf-8", newline="") as source:
        original = list(csv.DictReader(source))
    text_fields = ("pivot_id", "month", "monthly_status", "acquisition_stage", "precip_status", "first_observation_date",
                   "last_observation_date", "batch_manifest_sha256", "indices_sha256", "chirps_source")
    numeric_fields = ("ndvi_median", "ndmi_median", "precip_mm", "n_accepted_scenes", "n_attempted_scenes", "valid_pixel_pct_min",
                      "chirps_cell_lat", "chirps_cell_lon")
    rows = [{name: item[name] or None for name in text_fields} |
            {name: float(item[name]) if item[name] else None for name in numeric_fields} |
            {"accepted_scene_ids": json.loads(item["accepted_scene_ids"]),
             "chirps_cell_id": f'{float(item["chirps_cell_lon"]):.4f},{float(item["chirps_cell_lat"]):.4f}'} for item in original]
    if (len(rows) != summary["potential"] or sum(row["monthly_status"] == "ok" for row in rows) != summary["observed"]
            or len({row["pivot_id"] for row in rows}) != summary["pivots"]):
        raise ValueError("Calendário regional diverge da edição de referência")
    return rows


def orbital(pair):
    with patch("requests.Session.request", side_effect=AssertionError("HTTP proibido nesta derivação")):
        frames = [list(_grids(SOURCE, day[:7], {PIVOT}, day=day)) for day in DAYS]
    if any(len(frame) != 1 for frame in frames):
        raise ValueError("O par deve conter uma única grade por data")
    (before, _, first), (after, _, second) = (frame[0] for frame in frames)
    if [first, second] != pair["scenes"]:
        raise ValueError("Proveniência do par divergente do Ciclo 04")
    common = before["joint"] & after["joint"]
    if int(common.sum()) != pair["common_valid_pixels"]:
        raise ValueError("Máscara comparável divergente do Ciclo 04")
    low, high, palette = INDEX_RANGES["difference"]
    result = {}
    for index in ("ndvi", "ndmi"):
        delta = after[index] - before[index]
        values = delta[common]
        if not np.isclose(np.median(values), pair["products"][index]["median_pixel_difference"], atol=1e-7, rtol=0):
            raise ValueError("A diferença mediana diverge da edição científica")
        minimum, maximum = float(values.min()), float(values.max())
        outside = {"below": int((values < low).sum()), "above": int((values > high).sum())}
        result[index] = outside | {"min": minimum, "max": maximum, "common_pixels": int(values.size), "asset": None}
        if sum(outside.values()):
            limit = math.ceil(max(abs(minimum), abs(maximum)) * 10) / 10
            rgba = colormaps[palette]((np.where(common, delta, -limit) + limit) / (2 * limit), bytes=True)
            rgba[..., 3] = np.where(common, 255, 0)
            result[index].update(limit=limit, asset=_png(OUTPUT, f"8087-delta-{index}-extended.png", rgba))
    return result


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    scientific = LAB / "cycle04/manifest.json"
    manifest = read(scientific)
    summary_path = LAB / "cycle04/summary.json"
    require_hash(summary_path, manifest["files"]["summary.json"]["sha256"])
    summary = read(summary_path)
    for region, size in (("sao-marcos", 30), ("guadalupe", 10)):
        source = EVIDENCE / "territorio" / f"{region}-v1"
        record = read(source / "manifest.json")["cohorts"][str(size)]
        path = source / record["path"]
        require_hash(path, record["sha256"])
        source_geometry = read(path)
        fields = ("pivot_id", "area_ha", "region_id", "MUNIC_NOME", "UF", "chirps_cell_lon", "chirps_cell_lat")
        features = [feature | {"properties": {key: feature["properties"][key] for key in fields}} for feature in source_geometry["features"]]
        compact(OUTPUT / f"{region}.geojson", {"type": "FeatureCollection", "source_sha256": record["sha256"], "features": features})

    region_report = read(EVIDENCE / "ciclo04/guadalupe.json")
    lab_path = LAB / "data.json"
    require_hash(lab_path, read(LAB / "manifest.json")["files"]["data.json"]["sha256"])
    lab = read(lab_path)
    regional = monthly_regional(region_report, summary["regional"])
    compact(OUTPUT / "guadalupe-2025.json", {"source_sha256": checksum(GUADALUPE), "rows": regional})
    compact(OUTPUT / "climate.json", {"temperature": lab["temperature"], "basin": lab["basin_context"]})
    write_json(OUTPUT / "orbital-display.json", orbital(summary["orbital"]))
    files = {path.name: {"sha256": checksum(path), "bytes": path.stat().st_size} for path in sorted(OUTPUT.iterdir())
             if path.is_file() and path.name != "manifest.json"}
    write_json(OUTPUT / "manifest.json", {"contract": "aqua5-product-v1", "science_inventory_sha256": checksum(scientific),
                                          "files": files})
    print(f"{len(files)} vistas derivadas da edição de referência. Guadalupe: {len(regional)} posições, "
          f"{int(sum(row['n_accepted_scenes'] for row in regional))} pares aceitos.")


if __name__ == "__main__":
    main()
