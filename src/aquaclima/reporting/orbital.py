"""Export native-grid spectral evidence and per-pivot spatial summaries."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import colormaps
from PIL import Image

from aquaclima.expansion import _verify_month
from aquaclima.features.historical import _csv
from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.processing.indices import _pivot_grid, _scene_arrays
from aquaclima.storage.http import HttpClient, checksum, write_json


LOCAL = Path("data/aquaclima-2")
ORIGINAL = LOCAL / "sentinel/paracatu-5/2025-12-31"
CASES = {"8087": ("2025-07-02", "2025-07-22"), "17373": ("2025-03-04", "2025-04-03")}
SAVI_L = 0.5
INDEX_RANGES = {"ndvi": (-1, 1, "PiYG"), "ndmi": (-1, 1, "BrBG"), "difference": (-0.4, 0.4, "PuOr")}


def _read(path: Path) -> dict:
    return json.loads(path.read_bytes())


def spectral_summary(grid: dict) -> dict:
    joint = grid["joint"]
    pixels, valid = int(np.count_nonzero(grid["inside"])), int(np.count_nonzero(joint))
    result = {"pivot_pixels": pixels, "joint_valid_pixels": valid, "valid_pixel_pct": 100 * valid / pixels if pixels else None}
    if not valid or result["valid_pixel_pct"] < 70:
        return result
    nir, red = grid["nir"][joint], grid["red"][joint]
    savi = (1 + SAVI_L) * (nir - red) / (nir + red + SAVI_L)
    for name, values in (("ndvi", grid["ndvi"][joint]), ("ndmi", grid["ndmi"][joint]), ("savi", savi)):
        p10, median, p90 = np.quantile(values, [0.1, 0.5, 0.9])
        result.update({f"{name}_p10": float(p10), f"{name}_median": float(median), f"{name}_p90": float(p90),
                       f"{name}_mad": float(np.median(np.abs(values - median)))})
    return result


def _grids(root: Path, month: str, pivot_ids: set[str], *, day: str | None = None):
    root = root.resolve()
    pivots = root / "pivots.geojson"
    manifest = root / "batches" / month / "batch.json"
    with HttpClient(ledger=root / "acquisition.jsonl", max_downloads=0) as http:
        _verify_month(http, root, pivots, manifest)
    batch = _read(manifest)
    if batch["status"] != "complete":
        raise ValueError("Evidência orbital exige um lote completo e verificado")
    geometries = [(pivot_id, geom) for pivot_id, geom in read_pivots(pivots) if pivot_id in pivot_ids]
    indices = pd.read_csv(root / batch["indices_path"], dtype={"pivot_id": str})
    accepted = indices.loc[indices["status"].eq("ok")].set_index(["pivot_id", "scene_id"])
    for scene in _read(root / batch["crops_path"])["scenes"]:
        if day is not None and scene["date"] != day:
            continue
        saturation = batch.get("saturation_by_scene", {}).get(scene["id"])
        with _scene_arrays(scene, root, saturation) as (datasets, arrays):
            for pivot_id, geometry in geometries:
                key = (pivot_id, scene["id"])
                if key not in accepted.index:
                    continue
                grid = _pivot_grid(geometry, datasets, arrays)
                summary = spectral_summary(grid)
                for name in ("ndvi_median", "ndmi_median", "valid_pixel_pct"):
                    if not np.isclose(summary[name], accepted.loc[key, name], rtol=0, atol=1e-7):
                        raise ValueError("Medida espacial diverge do lote de origem")
                provenance = {"pivot_id": pivot_id, "scene_id": scene["id"], "date": scene["date"], "datetime": scene["datetime"],
                              "sensor": "Sentinel-2 MSI L2A", "baseline": scene["processing_baseline"],
                              "resolution_m": 20, "grid_crs": grid["crs"].to_string(),
                              "affine": list(grid["transform"])[:6], "shape": list(grid["grid_shape"]),
                              "valid_pixel_pct": summary["valid_pixel_pct"], "batch_sha256": checksum(manifest),
                              "crop_sha256": {key: item["sha256"] for key, item in scene["assets"].items()}}
                yield grid, summary, provenance


def _color(values: np.ndarray, mask: np.ndarray, palette: str) -> np.ndarray:
    low, high, name = INDEX_RANGES[palette]
    colours = colormaps[name](np.clip(np.where(mask, values, low) - low, 0, high - low) / (high - low), bytes=True)
    colours[..., 3] = np.where(mask, 255, 0)
    return colours


def _false_colour(grid: dict) -> np.ndarray:
    # Fixed reflectance stretch maintains inter-date comparability.
    rgb = np.stack([grid[name] for name in ("swir16", "nir", "red")], axis=-1)
    rgb = np.clip(np.where(grid["joint"][..., None], rgb, 0) / 0.55, 0, 1)
    alpha = grid["joint"][..., None]
    return (np.concatenate([rgb, alpha], axis=-1) * 255).round().astype(np.uint8)


def _png(output: Path, name: str, pixels: np.ndarray) -> str:
    output.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels).save(output / name, optimize=True)
    return name


def _pair(output: Path, pivot_id: str, days: tuple[str, str], *, source: Path = ORIGINAL) -> dict:
    frames = [list(_grids(source, day[:7], {pivot_id}, day=day)) for day in days]
    if any(len(frame) != 1 for frame in frames):
        raise ValueError("O comparador exige uma observação aceita e única por data")
    (a, stat_a, p_a), (b, stat_b, p_b) = (frame[0] for frame in frames)
    if any(p_a[key] != p_b[key] for key in ("grid_crs", "affine", "shape")):
        raise ValueError("Não há grade comum exata para a comparação orbital")
    shared = a["joint"] & b["joint"]
    products = {}
    for name in ("ndvi", "ndmi", "false_colour"):
        pictures = [_color(grid[name], grid["joint"], name) if name != "false_colour" else _false_colour(grid) for grid in (a, b)]
        files = [_png(output, f"{pivot_id}-{day}-{name}.png", pixels) for day, pixels in zip(days, pictures)]
        products[name] = {"first": files[0], "second": files[1]}
        if name != "false_colour" and shared.any():
            diff = b[name] - a[name]
            products[name]["difference"] = _png(output, f"{pivot_id}-delta-{name}.png", _color(diff, shared, "difference"))
            products[name]["median_pixel_difference"] = float(np.median(diff[shared]))
    return {"pivot_id": pivot_id, "scenes": [p_a, p_b], "products": products, "common_valid_pixels": int(shared.sum()),
            "summaries": [stat_a, stat_b]}


def _spatial(cohort: dict) -> pd.DataFrame:
    records = []
    seen = set()
    for group in cohort["groups"].values():
        day = cohort["scene"]["date"]
        for _, summary, identity in _grids(Path(group["root"]), day[:7], set(group["pivots"]), day=day):
            if identity["scene_id"] != cohort["scene"]["scene_id"] or identity["pivot_id"] in seen:
                raise ValueError("O recorte transversal deve conter uma única cena e uma linha por pivô")
            seen.add(identity["pivot_id"])
            fields = {key: identity[key] for key in ("pivot_id", "scene_id", "date", "baseline", "resolution_m", "batch_sha256")}
            records.append(fields | summary)
    if not records or len(cohort["groups"]) != 26:
        raise ValueError("Execute o plano completo de grupos antes de derivar as características espaciais")
    return pd.DataFrame(records)


def _feature_record(path: Path, table: pd.DataFrame) -> dict:
    return {"sha256": checksum(path), "bytes": path.stat().st_size, "rows": len(table),
            "ndvi_savi_median_pearson": float(table["ndvi_median"].corr(table["savi_median"])), "savi_l": SAVI_L}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=LOCAL / "orbital")
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to(Path.cwd() / LOCAL / "orbital"):
        parser.error("Use uma saída dentro de data/aquaclima-2/orbital/")
    cohort = _read(LOCAL / "runs/common-date-30.json")
    wet = _read(LOCAL / "runs/common-date-30-2025-11.json")
    table, other = _spatial(cohort), _spatial(wet)
    stats_path = _csv(args.output / "spatial_features.csv", table)
    wet_path = _csv(args.output / "spatial_features_november.csv", other)
    axes = ["ndvi_median", "ndmi_median"]
    before, after = table.set_index("pivot_id")[axes], other.set_index("pivot_id")[axes]
    differences = (after - before).dropna()
    pairs = [_pair(args.output / "images", pivot, days) for pivot, days in CASES.items()]
    filenames = sorted({path for case in pairs for product in case["products"].values()
                        for key, path in product.items() if key in {"first", "second", "difference"}})
    images = {name: {"bytes": (args.output / "images" / name).stat().st_size,
                     "sha256": checksum(args.output / "images" / name)} for name in filenames}
    write_json(args.output / "manifest.json", {"version": "sentinel-c1-native-20m-v1", "scene": cohort["scene"],
        "features": _feature_record(stats_path, table),
        "second_scene": {"scene": wet["scene"], "features": _feature_record(wet_path, other), "comparable_pivots": len(differences),
                         "median_pivot_differences_november_minus_july": differences.median().to_dict()},
        "images": images, "pairs": pairs})
    print(f"{len(table)} observações em julho, {len(other)} em novembro e {len(images)} recortes gráficos verificados.")


if __name__ == "__main__":
    main()
