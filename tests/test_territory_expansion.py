"""Synthetic fixtures for AquaClima 2.0 territory selection and raster grouping."""

import json
from pathlib import Path

import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box, mapping

from aquaclima.ingestion.sentinel import COLLECTION
from aquaclima.storage.http import AcquisitionError, checksum
from scripts.plan_aquaclima2_groups import MAX_SIDE_M, group_stages, plan, upper_bound
from scripts.select_aquaclima2_cohorts import VerifiedCache, choose_order, footprints, screen_candidates


def feature(fid, lon, lat=-17.5, *, cell=1):
    return {"type": "Feature", "id": fid,
            "properties": {"FID": fid, "pivot_id": str(fid), "chirps_row": 1, "chirps_col": cell,
                           "development_month_counts": {"2023": 6, "2024": 6}},
            "geometry": mapping(box(lon, lat, lon + .002, lat + .002))}


def test_prefers_unrepresented_chirps_cells_then_spatial_distance():
    candidates = [feature(1, -47.9), feature(2, -46.7), feature(3, -47.5, cell=2), feature(4, -47.8, cell=2)]
    ids = [f["id"] for f in choose_order(candidates, [1], 4)]
    assert ids == [1, 3, 2, 4]


def test_screen_requires_full_coverage_and_six_distinct_months_each_year(tmp_path):
    reference = tmp_path / "synthetic-chirps-grid.tif"
    with rasterio.open(reference, "w", driver="GTiff", width=50, height=50, count=1,
                       dtype="float32", crs="EPSG:4326", transform=from_origin(-49, -16, .05, .05)):
        pass
    items = []
    for year in (2023, 2024):
        for month in range(1, 7):
            coverage = box(-47.9, -18, -47.0 if month < 6 else -47.499, -17)
            items.append({"id": f"{year}-{month}", "collection": COLLECTION, "geometry": mapping(coverage),
                          "properties": {"grid:code": "MGRS-23KKA", "eo:cloud_cover": 40,
                                         "datetime": f"{year}-{month:02}-15T00:00:00Z"}})
    items.append(items[-1])
    metadata = {"MUNIC_CD": "0000000", "MUNIC_NOME": "Synthetic", "UF": "MG"}
    candidates = [(1, box(-47.81, -17.6, -47.80, -17.59), metadata, 30),
                  (2, box(-47.50, -17.6, -47.49, -17.59), metadata, 30)]
    catalog, tree = footprints([{"collection": COLLECTION, "candidates": items}])
    eligible, counts, metadata = screen_candidates(candidates, catalog, tree, reference, years=("2023", "2024"))
    assert len(catalog) == 12
    assert [f["id"] for f in eligible] == [1]
    assert eligible[0]["properties"]["development_month_counts"] == {"2023": 6, "2024": 6}
    assert counts == {"at_least_one_development_month": 2, "eligible_for_cohort": 1}
    assert metadata["grid_degrees"] == .05


def test_read_only_inventory_rejects_corrupted_file(tmp_path):
    path = tmp_path / "input.json"
    path.write_bytes(b"{}")
    inventory = {"event": "file", "path": path.name, "source": "https://example.org/input",
                 "bytes": path.stat().st_size, "sha256": checksum(path)}
    (tmp_path / "acquisition.jsonl").write_text(json.dumps(inventory) + "\n", encoding="utf-8")
    path.write_bytes(b"[]")
    with pytest.raises(AcquisitionError, match="corrompido"):
        VerifiedCache(tmp_path).verified(path.name)
    assert path.read_bytes() == b"[]"


def test_group_stages_isolate_large_envelopes_and_keep_earlier_groups():
    ids = [str(n) for n in range(20)]
    bounds = {str(n): (n * 3_000, 0, n * 3_000 + 100, 100) for n in range(20)}
    for index in range(5):
        bounds[str(index)] = (index * 100, 0, index * 100 + 100, 100)
    first = group_stages(ids[:10], bounds, ids[:5])
    all_groups = group_stages(ids, bounds, ids[:5])
    assert all_groups[:len(first)] == first
    assert [pivot_id for group, _, _ in all_groups for pivot_id in group] == ids
    assert [len(group) for group, _, _ in first] == [5, 4, 1]
    assert all(upper_bound(bounds)["width_m"] <= MAX_SIDE_M for _, bounds, _ in all_groups)
    assert upper_bound((0, 0, 10_000, 10_000))["max_pixels_per_10m_band"] == 1_012_036


def test_plan_preserves_historical_bytes_and_refuses_rewriting_group(tmp_path):
    features = [feature(fid, -47.9 + .004 * fid) for fid in range(10)]
    baseline = tmp_path / "historical.geojson"
    baseline.write_bytes(json.dumps({"type": "FeatureCollection", "features": features[:5]}, indent=4).encode())
    cohort = tmp_path / "cohort-10.geojson"
    cohort.write_bytes(json.dumps({"type": "FeatureCollection", "features": features}).encode())
    selection = {"cohorts": {"10": {
        "status": "selected_for_acquisition", "sha256": checksum(cohort), "pivot_ids": [str(n) for n in range(10)],
    }}, "inputs": {"data/": {"processed/pivots.geojson": {"sha256": checksum(baseline)}}}}
    (tmp_path / "manifest.json").write_text(json.dumps(selection), encoding="utf-8")
    result = plan(tmp_path, baseline, 10)
    group = tmp_path / "groups-10" / result["groups"][0]["path"]
    assert group.read_bytes() == baseline.read_bytes()
    assert len(result["groups"]) == 2
    assert plan(tmp_path, baseline, 10) == result
    group.write_bytes(b"invalid")
    with pytest.raises(AcquisitionError, match="congelado divergente"):
        plan(tmp_path, baseline, 10)


def test_portable_real_artifacts_preserve_cohort_and_group_identity(tmp_path):
    evidence = Path(__file__).resolve().parents[1] / "docs/evidencias/aquaclima-2/territorio"
    marcos = evidence / "sao-marcos-v1"
    guadalupe = evidence / "guadalupe-v1"
    sizes = (10, 20, 30)
    previous = []
    for region, stages in ((marcos, sizes), (guadalupe, (10,))):
        manifest = json.loads((region / "manifest.json").read_bytes())
        for size in stages:
            stage = manifest["cohorts"][str(size)]
            path = region / stage["path"]
            assert checksum(path) == stage["sha256"]
            ids = [feature["properties"]["pivot_id"] for feature in json.loads(path.read_bytes())["features"]]
            assert ids == stage["pivot_ids"]
            assert len(set(ids)) == size
            if region == marcos:
                assert ids[:len(previous)] == previous
                previous = ids
                (tmp_path / path.name).write_bytes(path.read_bytes())
    (tmp_path / "manifest.json").write_bytes((marcos / "manifest.json").read_bytes())
    baseline = marcos / "groups-10/pivots-01.geojson"
    expected = json.loads((baseline.parent / "manifest.json").read_bytes())
    generated = plan(tmp_path, baseline, 10)
    assert generated == expected
    assert plan(tmp_path, baseline, 30)["groups"][:len(expected["groups"])] == generated["groups"]
