"""Build staged ANA cohorts using verified local Sentinel-2 catalog footprints."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Geod, Transformer
from shapely import STRtree, transform
from shapely.errors import GEOSException
from shapely.geometry import mapping, shape
from shapely.prepared import prep

from aquaclima.ingestion.ana import (
    BASIN_LAYER, DISTANCE_CRS, GEOJSON_CRS, PIVOT_CRS, PIVOT_LAYER,
    _arcgis, _basin, _envelope_ids, _fetch_batch, _source_crs, _valid_polygon,
)
from aquaclima.ingestion.chirps import _metadata as chirps_metadata
from aquaclima.ingestion.planetary import PC_COLLECTION, PC_ROOT
from aquaclima.ingestion.sentinel import COLLECTION, STAC_ROOT, _stac_items, read_pivots
from aquaclima.storage.http import AcquisitionError, HttpClient, checksum, read_ledger, write_atomic


STAGES = (10, 20, 30)
DEVELOPMENT_YEARS = ("2022", "2023", "2024")
MIN_MONTHS_PER_YEAR = 6
MAX_SCENE_CLOUD_PERCENT = 40
MIN_AREA_HA = 25
CHIRPS_REFERENCE = "raw/chirps/latam/chirps-v3.0.2025.06.tif"


class VerifiedCache:
    """Read only entries present in the existing inventory with matching hashes."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.entries = {
            entry["path"]: entry for entry in read_ledger(self.root / "acquisition.jsonl")
            if entry["event"] == "file"
        }
        self.used = {}

    def verified(self, relative: str, *, source: str | None = None) -> Path:
        path = (self.root / relative).resolve()
        entry = self.entries.get(relative)
        if not (path.is_relative_to(self.root) and entry and path.is_file()
                and (source is None or source == entry["source"])
                and path.stat().st_size == entry["bytes"] and checksum(path) == entry["sha256"]):
            raise AcquisitionError(f"Cache ausente, corrompido ou divergente: {self.root.name}/{relative}")
        self.used[relative] = {key: entry[key] for key in ("source", "bytes", "sha256")}
        return path

    def get_json(self, url, *, path, params=None, method="GET", payload=None, validate=None):
        relative = path.relative_to(self.root).as_posix()
        source = HttpClient._identity(url, params, payload)
        document = json.loads(self.verified(relative, source=source).read_bytes())
        if validate is not None:
            validate(document)
        return document


def ana_candidates(cache: VerifiedCache):
    raw = cache.root / "raw/ana"
    metadata = _arcgis(cache, PIVOT_LAYER, {"f": "json"}, raw / "pivot-layer.json")
    _source_crs(metadata, PIVOT_CRS)
    oid_fields = [field["name"] for field in metadata["fields"] if field["type"] == "esriFieldTypeOID"]
    if oid_fields != ["FID"] or type(metadata["maxRecordCount"]) is not int or metadata["maxRecordCount"] < 1:
        raise AcquisitionError("Metadados ANA sem FID ou limite válido de feições")
    basin_properties, basin, issue = _basin(cache, raw)
    if issue:
        raise AcquisitionError(f"Limite SMA exigiria reparo: {issue}")
    to_native = Transformer.from_crs(GEOJSON_CRS, PIVOT_CRS, always_xy=True)
    to_wgs = Transformer.from_crs(PIVOT_CRS, GEOJSON_CRS, always_xy=True)
    prepared_basin = prep(transform(basin, to_native.transform, interleaved=False))
    identifiers, duplicate_ids = _envelope_ids(cache, raw, basin.bounds, "FID")
    batch_size = min(250, metadata["maxRecordCount"])
    ellipsoid = Geod(ellps="GRS80")
    counts = Counter(envelope=len(identifiers))
    candidates = []
    if duplicate_ids:
        raise AcquisitionError("IDs duplicados no inventário ANA")
    for start in range(0, len(identifiers), batch_size):
        features, duplicates = _fetch_batch(cache, raw, identifiers[start:start + batch_size], "FID")
        if duplicates:
            raise AcquisitionError("Feições duplicadas nos lotes ANA")
        for fid, feature in sorted(features.items()):
            try:
                geometry, issue = _valid_polygon(feature)
            except (ValueError, TypeError, GEOSException):
                counts["invalid_geometry"] += 1
                continue
            if issue:
                counts["repaired_geometry"] += 1
                continue
            if not prepared_basin.covers(geometry):
                continue
            counts["fully_inside_basin"] += 1
            area = abs(ellipsoid.geometry_area_perimeter(geometry)[0]) / 10_000
            if math.isfinite(area) and area >= MIN_AREA_HA:
                candidates.append((fid, transform(geometry, to_wgs.transform, interleaved=False), feature["properties"], area))
    counts["eligible_geometry"] = len(candidates)
    return candidates, basin_properties, list(basin.bounds), dict(counts)


def verified_catalogs(primary: VerifiedCache, recovery: VerifiedCache):
    catalogs = []
    for cache, prefix, collection, source in (
        (primary, "history/batches/", COLLECTION, f"{STAC_ROOT}/search"),
        (recovery, "batches/", PC_COLLECTION, f"{PC_ROOT}/search"),
    ):
        paths = sorted(path for path in cache.entries if path.startswith(prefix) and path.endswith("/catalog.json"))
        if not paths:
            raise AcquisitionError(f"Catálogo inventariado ausente: {cache.root.name}/{prefix}")
        for path in paths:
            document = json.loads(cache.verified(path, source=source).read_bytes())
            if (document["collection"] != collection or document["query_complete"] is not True
                    or document["candidate_count"] != len(document["candidates"])):
                raise AcquisitionError(f"Catálogo incompatível ou incompleto: {path}")
            catalogs.append(document)
    pilot = json.loads(primary.verified("raw/sentinel/scenes.json", source=f"{STAC_ROOT}/search").read_bytes())
    if pilot["collection"] != COLLECTION or pilot["candidate_count"] != len(pilot["candidates"]):
        raise AcquisitionError("Catálogo incompatível do piloto 2025")
    return [*catalogs, pilot]


def footprints(catalogs: list[dict]):
    """Index each usable product once by collection and catalog item ID."""
    indexed = {}
    for catalog in catalogs:
        for item in catalog["candidates"]:
            props = item["properties"]
            cloud = props.get("eo:cloud_cover")
            if type(cloud) not in (int, float) or not 0 <= cloud <= MAX_SCENE_CLOUD_PERCENT:
                continue
            tile = (props.get("s2:mgrs_tile") or props.get("grid:code", "").removeprefix("MGRS-"))
            if not tile or item["collection"] != catalog["collection"]:
                raise AcquisitionError(f"Item STAC sem tile ou coleção coerente: {item['id']}")
            observed = props["datetime"][:10]
            key = (item["collection"], item["id"])
            entry = (observed, tile, item["geometry"])
            if indexed.setdefault(key, entry) != entry:
                raise AcquisitionError(f"Geometrias ou datas STAC divergentes: {item['id']}")
    items = sorted(indexed.items())
    geometries = [shape(geometry) for _, (_, _, geometry) in items]
    if any(geometry.is_empty or not geometry.is_valid for geometry in geometries):
        raise AcquisitionError("Footprint STAC vazio ou inválido")
    return items, STRtree(geometries)


def choose_order(features: list[dict], anchor_ids: list[int], max_size: int) -> list[dict]:
    by_fid = {f["properties"]["FID"]: f for f in features}
    if not set(anchor_ids) <= by_fid.keys():
        raise AcquisitionError("O inventário deixou de conter um pivô histórico elegível")
    selected = [by_fid.pop(fid) for fid in anchor_ids]
    if not by_fid or len(selected) >= max_size:
        return selected[:max_size]
    to_meters = Transformer.from_crs(GEOJSON_CRS, DISTANCE_CRS, always_xy=True)
    centroids = [shape(f["geometry"]).centroid for f in features]
    x, y = to_meters.transform([p.x for p in centroids], [p.y for p in centroids])
    positions = dict(zip((f["properties"]["FID"] for f in features), zip(x, y), strict=True))
    pool = list(by_fid.values())
    xy = np.array([positions[f["properties"]["FID"]] for f in pool])
    cells = {(f["properties"]["chirps_row"], f["properties"]["chirps_col"]) for f in selected}
    nearest = np.full(len(pool), np.inf)
    available = set(range(len(pool)))

    def update(feature):
        delta = xy - positions[feature["properties"]["FID"]]
        np.minimum(nearest, np.einsum("ij,ij->i", delta, delta), out=nearest)

    for feature in selected:
        update(feature)
    while len(selected) < max_size and available:
        def rank(index):
            props = pool[index]["properties"]
            cell = (props["chirps_row"], props["chirps_col"])
            return (cell in cells, -float(nearest[index]), -sum(props["development_month_counts"].values()),
                    props["FID"])

        winner = min(available, key=rank)
        available.remove(winner)
        feature = pool[winner]
        selected.append(feature)
        cells.add((feature["properties"]["chirps_row"], feature["properties"]["chirps_col"]))
        update(feature)
    return selected


def screen_candidates(candidates, items, footprint_tree, reference_path, *,
                      years=DEVELOPMENT_YEARS, region_id="sao-marcos", id_prefix=""):
    eligible = []
    counts = Counter()
    with rasterio.open(reference_path) as grid:
        grid_metadata = chirps_metadata(grid)
        for fid, geometry, ana_props, area in candidates:
            matching = [items[index] for index in footprint_tree.query(geometry, predicate="covered_by")]
            months = {value[0][:7] for _, value in matching}
            counts["at_least_one_development_month"] += bool(any(m[:4] in years for m in months))
            development_counts = {year: sum(m.startswith(year) for m in months) for year in years}
            if min(development_counts.values()) < MIN_MONTHS_PER_YEAR:
                continue
            point = geometry.representative_point()
            row, col = grid.index(point.x, point.y)
            if not (0 <= row < grid.height and 0 <= col < grid.width):
                counts["outside_chirps_grid"] += 1
                continue
            lon, lat = grid.xy(row, col)
            eligible.append({
                "type": "Feature", "id": fid,
                "properties": {
                    "FID": fid, "pivot_id": f"{id_prefix}{fid}", "region_id": region_id,
                    "MUNIC_CD": ana_props["MUNIC_CD"], "MUNIC_NOME": ana_props["MUNIC_NOME"], "UF": ana_props["UF"],
                    "area_ha": area, "chirps_row": int(row), "chirps_col": int(col),
                    "chirps_cell_lon": round(float(lon), 7), "chirps_cell_lat": round(float(lat), 7),
                    "development_month_counts": development_counts,
                    "development_months_in_cached_footprints": sorted(m for m in months if m[:4] in years),
                    "pilot_2025_months_in_cached_footprints": sorted(m for m in months if m.startswith("2025")),
                    "sentinel_tiles": sorted({value[1] for _, value in matching if value[0][:4] in years}),
                },
                "geometry": mapping(geometry),
            })
    counts["eligible_for_cohort"] = len(eligible)
    return eligible, dict(counts), grid_metadata


def immutable_json(path: Path, document: dict, *, compact: bool = False):
    content = (json.dumps(document, ensure_ascii=False, allow_nan=False,
                          indent=None if compact else 2, separators=(",", ":") if compact else None) + "\n").encode("utf-8")
    if path.exists():
        if path.read_bytes() != content:
            raise AcquisitionError(f"Artefato versionado divergente: {path}. Use outro diretório de saída.")
        return
    write_atomic(path, content)


def select(root: Path, output: Path):
    primary, recovery = VerifiedCache(root), VerifiedCache(root / "recovery")
    candidates, basin_properties, bounds, ana_counts = ana_candidates(primary)
    items, tree = footprints(verified_catalogs(primary, recovery))
    reference = primary.verified(CHIRPS_REFERENCE)
    baseline = primary.verified("processed/pivots.geojson")
    baseline_pivots = read_pivots(baseline)
    anchor_ids = [int(pivot_id) for pivot_id, _ in baseline_pivots]
    if len(anchor_ids) != 5:
        raise AcquisitionError("O baseline São Marcos exige cinco pivôs históricos")
    eligible, coverage_counts, grid = screen_candidates(candidates, items, tree, reference)
    order = choose_order(eligible, anchor_ids, max(STAGES))
    original_polygon = dict(baseline_pivots)
    for rank, feature in enumerate(order, 1):
        props = feature["properties"]
        props["selection_rank"] = rank
        props["historic_anchor"] = props["FID"] in anchor_ids
        if props["historic_anchor"] and not shape(feature["geometry"]).equals(original_polygon[props["pivot_id"]]):
            raise AcquisitionError(f"Geometria ANA do pivô histórico mudou: {feature['id']}")
    protocol = {
        "version": "sao-marcos-territory-v1", "minimum_area_ha": MIN_AREA_HA,
        "development_years": list(DEVELOPMENT_YEARS), "min_cached_footprint_months_per_year": MIN_MONTHS_PER_YEAR,
        "max_scene_cloud_percent": MAX_SCENE_CLOUD_PERCENT, "distance_crs": f"EPSG:{DISTANCE_CRS}",
        "ranking": ["preserve historic anchors", "first cover previously unrepresented CHIRPS cells",
                    "maximize minimum centroid distance to selected pivots",
                    "prefer more cached development months", "ascending ANA FID"],
        "chirps_reference": CHIRPS_REFERENCE, "chirps_location": "WGS84 representative point of the polygon",
        "coverage_status": "cached catalog spatial and temporal screen only; pixel observations require processing",
    }
    manifest = {
        "protocol": protocol,
        "sources": {"pivots": PIVOT_LAYER, "basin": BASIN_LAYER, "basin_properties": basin_properties,
                    "basin_bbox_wgs84": bounds, "chirps_grid": grid},
        "counts": ana_counts | coverage_counts | {"usable_catalog_products": len(items)},
        "inputs": {"data/": primary.used, "data/recovery/": recovery.used},
        "cohorts": {},
        "network_requests": 0,
    }
    for count in STAGES:
        if len(order) < count:
            manifest["cohorts"][str(count)] = {"status": "insufficient_eligible_pivots", "available": len(order)}
            continue
        features = order[:count]
        path = output / f"cohort-{count}.geojson"
        immutable_json(path, {"type": "FeatureCollection", "features": features, "aquaclima": protocol}, compact=True)
        values = [f["properties"] for f in features]
        manifest["cohorts"][str(count)] = {
            "status": "selected_for_acquisition", "path": path.name, "sha256": checksum(path),
            "pivot_ids": [f["pivot_id"] for f in values],
            "chirps_cells": len({(f["chirps_row"], f["chirps_col"]) for f in values}),
            "municipalities": dict(sorted(Counter(f["MUNIC_NOME"] for f in values).items())),
            "sentinel_tiles": sorted({tile for f in values for tile in f["sentinel_tiles"]}),
        }
    immutable_json(output / "manifest.json", manifest)
    return manifest


def select_guadalupe(root: Path, output: Path):
    """Evaluate the ten geometries in the independent Guadalupe ANA inventory."""
    primary = VerifiedCache(root)
    cache = VerifiedCache(root / "regions/selection")
    integrity = json.loads((cache.root / "public-integrity.json").read_bytes())
    published = {entry["path"]: entry for entry in integrity["files"]}
    verified_inputs = {}

    def read_published(name):
        entry = published[name]
        path = cache.root / name
        if path.stat().st_size != entry["bytes"] or checksum(path) != entry["sha256"]:
            raise AcquisitionError(f"Integridade do inventário regional falhou: {name}")
        verified_inputs[name] = entry["sha256"]
        return json.loads(path.read_bytes())

    profile = {item["code"]: item for item in read_published("comparison.json")}
    inventory = read_published("inventory.geojson")
    baseline = read_published("sample-2204501.geojson")
    summary = read_published("stac-summary-2204501.json")
    candidates = []
    for feature in inventory["features"]:
        props = feature["properties"]
        if (props["MUNIC_CD"] == "2204501" and props["eligible_geometry"]
                and props["municipal_full_coverage"] and props["area_ha"] >= MIN_AREA_HA):
            candidates.append((props["FID"], shape(feature["geometry"]), props, props["area_ha"]))
    years = ("2023", "2024")
    raw_items = _stac_items(cache, summary["request"], cache_dir=cache.root / "raw/stac-2204501", subdivide=True)
    if len(raw_items) != summary["candidate_count"]:
        raise AcquisitionError("Contagem STAC do cache regional diverge do resumo verificado")
    items, tree = footprints([{"collection": COLLECTION, "candidates": raw_items}])
    eligible, counts, grid = screen_candidates(candidates, items, tree, primary.verified(CHIRPS_REFERENCE),
                                               years=years, region_id="guadalupe-pi", id_prefix="PI:")
    anchor_ids = [f["properties"]["FID"] for f in baseline["features"]]
    order = choose_order(eligible, anchor_ids, 10)
    catalog = {
        "version": "guadalupe-territory-v1", "development_years": list(years),
        "minimum_area_ha": MIN_AREA_HA, "min_cached_footprint_months_per_year": MIN_MONTHS_PER_YEAR,
        "max_scene_cloud_percent": MAX_SCENE_CLOUD_PERCENT,
        "coverage_status": "cached catalog spatial and temporal screen only; pixel observations require processing",
        "source": PIVOT_LAYER, "chirps_grid": grid,
    }
    for rank, feature in enumerate(order, 1):
        props = feature["properties"]
        props["selection_rank"] = rank
        props["historic_anchor"] = props["FID"] in anchor_ids
    cohort = {"status": "insufficient_eligible_pivots", "available": len(order)}
    if len(order) == 10:
        path = output / "cohort-10.geojson"
        immutable_json(path, {"type": "FeatureCollection", "features": order, "aquaclima": catalog}, compact=True)
        cohort = {"status": "selected_for_acquisition", "path": path.name, "sha256": checksum(path),
                  "pivot_ids": [f["properties"]["pivot_id"] for f in order],
                  "chirps_cells": len({(f["properties"]["chirps_row"], f["properties"]["chirps_col"]) for f in order}),
                  "sentinel_tiles": sorted({tile for f in order for tile in f["properties"]["sentinel_tiles"]})}
    preliminary_regions = [
        {"name": row["name"], "UF": row["UF"], "IBGE_code": code, "ANA_polygon_count": row["ana_count"],
         "eligible_geometry_count": row["eligible_count"],
         "geometric_intersection_count": len(row["spatial_intersection_FIDs"]),
         "preliminary_stac_months_original_sample": row.get("usable_months"),
         "center_distance_to_caxias_km": row["caxias_km"]}
        for code, row in profile.items() if code != "2204501"
    ]
    manifest = {
        "protocol": catalog, "counts": counts | {"ana_geometry_candidates": len(candidates),
                                                 "usable_catalog_products": len(items)},
        "inputs": {"public_integrity_files": verified_inputs, "regional_stac_pages": cache.used,
                   "chirps": primary.used},
        "cohorts": {"10": cohort, "20": {"status": "insufficient_eligible_pivots", "available": len(eligible)}},
        "nearby_municipalities_prior_screen": preliminary_regions,
        "network_requests": 0,
    }
    immutable_json(output / "manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--region", choices=("sao-marcos", "guadalupe"), default="sao-marcos")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.data / "aquaclima-2/territory" / f"{args.region}-v1"
    run = select if args.region == "sao-marcos" else select_guadalupe
    manifest = run(args.data, output)
    print(json.dumps({key: manifest[key] for key in ("counts", "cohorts", "network_requests")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
