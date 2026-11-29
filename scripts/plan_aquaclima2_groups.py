"""Pack São Marcos cohorts into stable, bounded native raster windows."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from pyproj import Transformer
from shapely import transform

from aquaclima.ingestion.sentinel import MAX_CROP_PIXELS, read_pivots
from aquaclima.storage.http import AcquisitionError, checksum, write_atomic


STAGES = (10, 20, 30)
RASTER_CRS = "EPSG:32723"
MAX_SIDE_M = 10_000


def merge_bounds(left, right):
    return (min(left[0], right[0]), min(left[1], right[1]), max(left[2], right[2]), max(left[3], right[3]))


def dimensions(bounds):
    return bounds[2] - bounds[0], bounds[3] - bounds[1]


def group_stages(pivot_ids, projected_bounds, anchor_ids):
    """Use first fit within each stage and keep earlier group membership fixed."""
    anchors = set(anchor_ids)
    if len(anchors) != 5 or set(pivot_ids[:5]) != anchors or len(set(pivot_ids)) != len(pivot_ids):
        raise AcquisitionError("Coorte sem os cinco pivôs históricos ou com pivôs duplicados")
    anchor_bounds = projected_bounds[anchor_ids[0]]
    for pivot_id in anchor_ids[1:]:
        anchor_bounds = merge_bounds(anchor_bounds, projected_bounds[pivot_id])
    if max(dimensions(anchor_bounds)) > MAX_SIDE_M:
        raise AcquisitionError("Geometria histórica supera o limite operacional do grupo")
    groups = [(list(anchor_ids), anchor_bounds, 5)]
    start = 5
    for stage in STAGES:
        packed = []
        for pivot_id in pivot_ids[start:stage]:
            bounds = projected_bounds[pivot_id]
            if max(dimensions(bounds)) > MAX_SIDE_M:
                raise AcquisitionError(f"Pivô {pivot_id} supera o limite operacional do grupo")
            for index, (ids, current_bounds, _) in enumerate(packed):
                merged = merge_bounds(current_bounds, bounds)
                if max(dimensions(merged)) <= MAX_SIDE_M:
                    packed[index] = ([*ids, pivot_id], merged, stage)
                    break
            else:
                packed.append(([pivot_id], bounds, stage))
        groups.extend(packed)
        start = stage
    return groups


def upper_bound(bounds):
    width, height = dimensions(bounds)
    # Conservative grid alignment and the pipeline's two pixels of padding per side.
    pixels_10m = (math.ceil(width / 10) + 6) * (math.ceil(height / 10) + 6)
    pixels_20m = (math.ceil(width / 20) + 6) * (math.ceil(height / 20) + 6)
    if pixels_10m > MAX_CROP_PIXELS:
        raise AcquisitionError("Janela calculada supera o limite raster do pipeline")
    return {"width_m": round(width, 3), "height_m": round(height, 3),
            "max_pixels_per_10m_band": pixels_10m, "max_pixels_per_20m_band": pixels_20m,
            "uncompressed_band_bytes_per_scene_upper_bound": 4 * pixels_10m + 3 * pixels_20m}


def immutable(path, content):
    if path.exists():
        if path.read_bytes() != content:
            raise AcquisitionError(f"Grupo ou manifesto congelado divergente: {path}")
        return
    write_atomic(path, content)


def plan(territory: Path, baseline: Path, size: int):
    if size not in STAGES:
        raise ValueError(f"Tamanho de coorte incompatível: {size}")
    cohort_path = territory / f"cohort-{size}.geojson"
    selection = json.loads((territory / "manifest.json").read_bytes())
    parent = selection["cohorts"][str(size)]
    if parent["status"] != "selected_for_acquisition" or checksum(cohort_path) != parent["sha256"]:
        raise AcquisitionError("Geometria da coorte diverge do manifesto territorial")
    baseline_sha256 = checksum(baseline)
    if baseline_sha256 != selection["inputs"]["data/"]["processed/pivots.geojson"]["sha256"]:
        raise AcquisitionError("Os bytes do GeoJSON histórico divergem do manifesto territorial")
    geojson = json.loads(cohort_path.read_bytes())
    all_pivots = dict(read_pivots(cohort_path))
    anchors = read_pivots(baseline)
    if (len(all_pivots) != size or list(all_pivots) != parent["pivot_ids"]
            or any(pivot_id not in all_pivots or not all_pivots[pivot_id].equals(geometry)
                   for pivot_id, geometry in anchors)):
        raise AcquisitionError("Geometrias históricas ou pivôs da coorte divergentes")
    transformer = Transformer.from_crs("EPSG:4326", RASTER_CRS, always_xy=True)
    bounds = {pivot_id: transform(geometry, transformer.transform, interleaved=False).bounds
              for pivot_id, geometry in all_pivots.items()}
    features = {feature["properties"]["pivot_id"]: feature for feature in geojson["features"]}
    groups = group_stages(list(all_pivots), bounds, [pivot_id for pivot_id, _ in anchors])
    output = territory / f"groups-{size}"
    manifest = {"version": "sao-marcos-raster-groups-v1", "size": size,
                "source_sha256": parent["sha256"], "baseline_geojson_sha256": baseline_sha256,
                "bounds_crs": RASTER_CRS, "max_side_m": MAX_SIDE_M,
                "budget_scope": "decoded band payload estimate; the acquisition client applies separate HTTP limits",
                "groups": []}
    for number, (pivot_ids, group_bounds, stage) in enumerate(groups, 1):
        name = f"pivots-{number:02}.geojson"
        path = output / name
        if number == 1:
            content = baseline.read_bytes()
        else:
            document = {"type": "FeatureCollection", "features": [features[pivot_id] for pivot_id in pivot_ids]}
            content = (json.dumps(document, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
        immutable(path, content)
        manifest["groups"].append({"id": f"sao-marcos-grupo-{number:02}", "path": name,
                                   "historic_cache_identity_retained": number == 1, "added_at_size": stage,
                                   "pivot_ids": pivot_ids, "bounds": [round(v, 3) for v in group_bounds],
                                   "sha256": checksum(path), **upper_bound(group_bounds)})
    content = (json.dumps(manifest, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
    immutable(output / "manifest.json", content)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--territory", type=Path, default=Path("data/aquaclima-2/territory/sao-marcos-v1"))
    parser.add_argument("--baseline", type=Path, default=Path("data/processed/pivots.geojson"))
    parser.add_argument("--size", type=int, choices=STAGES, default=10)
    args = parser.parse_args()
    manifest = plan(args.territory, args.baseline, args.size)
    print(json.dumps(manifest["groups"], ensure_ascii=False))


if __name__ == "__main__":
    main()
