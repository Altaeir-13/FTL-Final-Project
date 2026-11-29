"""Generate verified intrapivot distributions and calibrated true-colour evidence."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

from aquaclima.cli import _data_lock
from aquaclima.ingestion.planetary import parse_product_calibration
from aquaclima.ingestion.sentinel import _asset_band, _obtain_crop, read_pivots
from aquaclima.processing.indices import _align, _reflectance
from aquaclima.reporting.cohort_series import read_json
from aquaclima.reporting.orbital import CASES, LOCAL, ORIGINAL, _grids, _pair, _png
from aquaclima.storage.http import HttpClient, checksum, read_ledger, write_json


OUTPUT = LOCAL / "orbital/cycle03"
INDICES = ("ndvi", "ndmi")
DELTA_THRESHOLDS = (0.10, 0.15, 0.20)
EXPANDED_PIVOT = "12910"
EXPANDED_SOURCE = LOCAL / "sentinel/sao-marcos-grupo-02/2024-12-31"
EXPANDED_DAYS = ("2024-02-28", "2024-03-19")


def distribution(values: np.ndarray, low: float, high: float) -> dict:
    if not len(values) or not np.isfinite(values).all() or np.any((values < low) | (values > high)):
        raise ValueError("Distribuição intrapivô vazia ou fora do intervalo físico")
    q = np.quantile(values, [.10, .25, .50, .75, .90])
    counts, edges = np.histogram(values, bins=np.linspace(low, high, int((high - low) * 10) + 1))
    return {"pixels": len(values), "percentiles": {str(p): float(v) for p, v in zip((10, 25, 50, 75, 90), q)},
            "iqr": float(q[3] - q[1]), "mad": float(np.median(np.abs(values - q[2]))),
            "histogram": {"edges": edges.tolist(), "counts": counts.tolist()}}


def pair_statistics(a: dict, b: dict) -> dict:
    if (any(a[key] != b[key] for key in ("crs", "transform", "grid_shape"))
            or not np.array_equal(a["inside"], b["inside"])):
        raise ValueError("A comparação requer a mesma projeção, grade e geometria de pivô")
    inside = int(a["inside"].sum())
    shared = a["joint"] & b["joint"]
    paired = int(shared.sum())
    pixel_area = abs(a["transform"].determinant) / 10_000
    if not inside or not paired:
        raise ValueError("Não há pixels válidos em comum")
    result = {"pixel_area_ha": pixel_area, "comparable_area_ha": paired * pixel_area, "comparable_pixels": paired,
              "pivot_pixels": inside, "comparable_fraction": paired / inside,
              "valid_pixels_each_date": [int(grid["joint"].sum()) for grid in (a, b)], "indices": {}}
    for index in INDICES:
        delta = b[index][shared].astype(float) - a[index][shared]
        changes = []
        for threshold in DELTA_THRESHOLDS:
            decrease = int(np.count_nonzero(delta <= -threshold))
            increase = int(np.count_nonzero(delta >= threshold))
            changes.append({"threshold": threshold, "decrease_pixels": decrease, "increase_pixels": increase,
                            "changed_fraction": (decrease + increase) / paired, "changed_area_ha": (decrease + increase) * pixel_area})
        result["indices"][index] = {"dates": [distribution(grid[index][grid["joint"]], -1, 1) for grid in (a, b)],
                                    "common_dates": [distribution(grid[index][shared], -1, 1) for grid in (a, b)],
                                    "difference": distribution(delta, -2, 2), "changes": changes}
    return result


def _true_colour(http: HttpClient, output: Path, source: Path, geometry, grid: dict, identity: dict) -> tuple[np.ndarray, dict]:
    month = source / "batches" / identity["date"][:7]
    item, = [item for item in read_json(month / "catalog.json")["candidates"] if item["id"] == identity["scene_id"]]
    proof, = [record for record in read_json(month / "radiometry.json")["products"] if record["scene_id"] == item["id"]]
    xml = source / proof["xml_path"]
    saturation = read_json(month / "batch.json").get("saturation_by_scene", {}).get(item["id"], 65535)
    calibration = parse_product_calibration(xml.read_bytes(), product_uri=item["properties"]["s2:product_uri"],
                                            baseline=identity["baseline"], saturation_dn=saturation, include_rgb=True)
    channels, crops = {"red": grid["red"]}, {}
    grid_info = {key: grid[key] for key in ("crs", "transform", "grid_shape")}
    geometry_id = sha256(geometry.wkb).hexdigest()
    for name in ("green", "blue"):
        band = _asset_band(item, name)
        if any(abs(band[field] - calibration["bands"][name][field]) > 1e-12 for field in ("scale", "offset")):
            raise ValueError(f"Metadados SAFE e STAC divergem na banda {name}")
        crop = _obtain_crop(http, item, name, geometry, output, geometry_id)
        path = output / crop["path"]
        if not http.is_verified(path, source=crop["url"]) or not http.is_verified(path.with_suffix(".json"), source=crop["url"]):
            raise ValueError(f"Recorte RGB ausente do ledger: {name}")
        with rasterio.open(path) as raster:
            values = _reflectance(raster.read(1, masked=True), band, calibration["special_values"]["SATURATED"])
            channels[name] = _align(values, raster, resampling=Resampling.average, nodata=np.nan, **grid_info)
        crops[name] = {key: crop[key] for key in ("sha256", "bytes", "url", "path", "source_etag")}
    rgb = np.stack([channels[name] for name in ("red", "green", "blue")], axis=-1)
    valid = grid["joint"] & np.isfinite(rgb).all(axis=-1)
    stretched = np.clip(np.where(valid[..., None], rgb, 0) / .35, 0, 1) ** (1 / 2.2)
    rgba = np.concatenate([stretched, valid[..., None]], axis=-1)
    return (rgba * 255).round().astype(np.uint8), {"calibration_sha256": checksum(xml), "valid_pixels": int(valid.sum()), "extra_crops": crops}


def build(output: Path, *, offline: bool) -> dict:
    cases, images = [], {}
    studies = [(pivot, days, ORIGINAL) for pivot, days in CASES.items()] + [(EXPANDED_PIVOT, EXPANDED_DAYS, EXPANDED_SOURCE)]
    with _data_lock(output), HttpClient(ledger=output / "acquisition.jsonl", max_downloads=0 if offline else 350,
                                       max_transfer_bytes=85_000_000, max_storage_bytes=25_000_000) as http:
        figures = output / "images"
        for pivot, days, source in studies:
            geometry = dict(read_pivots(source / "pivots.geojson"))[pivot]
            frames = [list(_grids(source, day[:7], {pivot}, day=day)) for day in days]
            if any(len(frame) != 1 for frame in frames):
                raise ValueError(f"Par orbital sem uma observação aceita por data: {pivot}")
            grids = [frame[0][0] for frame in frames]
            scenes = [frame[0][2] for frame in frames]
            colours = []
            for grid, scene in zip(grids, scenes):
                pixels, provenance = _true_colour(http, output, source, geometry, grid, scene)
                name = _png(figures, f"{pivot}-{scene['date']}-rgb.png", pixels)
                path = figures / name
                images[name] = {"bytes": path.stat().st_size, "sha256": checksum(path)}
                colours.append({"asset": name, **provenance})
            case = {"pivot_id": pivot, "scenes": scenes, "rgb": colours, **pair_statistics(*grids)}
            if pivot == EXPANDED_PIVOT:
                if any(scene["valid_pixel_pct"] < 90 or "_T23KKA_" not in scene["scene_id"] for scene in scenes):
                    raise ValueError("O caso ampliado requer 90% de qualidade e o tile comum T23KKA")
                products = _pair(figures, pivot, days, source=source)["products"]
                case.update(products=products, selection="2024 accepted dates in successive months, at least 90% valid, same tile and 20–50 days apart")
                for product in products.values():
                    for field in ("first", "second", "difference"):
                        if field in product:
                            name = product[field]
                            path = figures / name
                            images[name] = {"bytes": path.stat().st_size, "sha256": checksum(path)}
            cases.append(case)
        requests = [e for e in read_ledger(http.ledger) if e["event"] == "http"]
        report = {"version": "sentinel-c1-intrapivot-pairs-v1", "resolution_m": 20, "difference": "later_minus_earlier_common_pixels",
                  "rgb": {"bands": ["B04", "B03", "B02"], "reflectance_max": .35, "gamma": 2.2}, "cases": cases,
                  "images": images, "acquisition": {"requests": len(requests), "bytes": sum(e["bytes"] for e in requests)}}
        write_json(output / "manifest.json", report)
        print(f"{len(cases)} pares com estatísticas e RGB; {http.downloads} requisições nesta execução")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    build(OUTPUT, offline=args.offline)


if __name__ == "__main__":
    main()
