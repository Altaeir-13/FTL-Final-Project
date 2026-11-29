"""Check same-product C1/PC pixels for ANA 12910 and replay one July 2022 scene."""

import argparse
import json
from pathlib import Path

import numpy as np
import rasterio

from aquaclima.cli import _data_lock
from aquaclima.ingestion.planetary import PlanetaryHttp, normalize_pc_item
from aquaclima.ingestion.sentinel import _obtain_crop, read_pivots
from aquaclima.processing.indices import _scene_rows
from aquaclima.recovery import verify_compatibility
from aquaclima.storage.http import HttpClient, checksum, read_ledger, write_atomic, write_json


DATA = Path("data")
ROOT = DATA / "aquaclima-2/pc-2022-probe/ana-12910"
DIAGNOSTICS = DATA / "recovery/diagnostic"
C1 = DATA / "aquaclima-2/sentinel/sao-marcos-grupo-02/2022-12-31"
AUDIT = "recovery/diagnostic/radiometry/compatibility.json"
PRODUCTS = {
    "2022-03-20": "S2A_MSIL2A_20220320T132241_N0510_R038_T23KKA_20240601T152534.SAFE",
    "2022-07": "S2A_MSIL2A_20220728T132241_N0510_R038_T23KKA_20240709T005945.SAFE",
}


def compare(first: Path, second: Path) -> dict:
    with rasterio.open(first) as a, rasterio.open(second) as b:
        if (a.crs, a.transform, a.shape) != (b.crs, b.transform, b.shape):
            raise ValueError("A grade do produto coincidente diverge entre as fontes")
        x, y = a.read(1), b.read(1)
        return {"pixels": int(x.size), "different_dn": int(np.count_nonzero(x != y))}


def run(http: HttpClient) -> dict:
    audit_sha = verify_compatibility(DATA, {"compatibility_audit": AUDIT})
    audit = json.loads((DATA / AUDIT).read_bytes())
    if "05.10" not in audit["validated_baselines"]:
        raise ValueError("Baseline reprocessado fora da auditoria de origem")
    pivots = C1 / "pivots.geojson"
    area = read_pivots(pivots)
    if len(area) != 1 or area[0][0] != "12910":
        raise ValueError("O recorte da auditoria deve conter apenas ANA 12910")
    march = C1 / "batches/2022-03"
    batch = json.loads((march / "batch.json").read_bytes())
    for filename in ("selected", "crops"):
        if checksum(march / f"{filename}.json") != batch[f"{filename}_sha256"]:
            raise ValueError("Lote C1 difere do manifesto de origem")
    selected = json.loads((march / "selected.json").read_bytes())["selected"]
    receipt = next(scene for scene in selected if scene["properties"]["s2:product_uri"] == PRODUCTS["2022-03-20"])
    c1 = next(scene for scene in json.loads((march / "crops.json").read_bytes())["scenes"] if scene["id"] == receipt["id"])
    report = {"scope": "one_pivot_same_SAFE_transfer_and_separate_July_pilot", "pivot_id": "12910", "basis": audit_sha,
              "pivots_sha256": checksum(pivots), "scenes": []}
    signed = PlanetaryHttp(http)
    old_ledger = read_ledger(DIAGNOSTICS / "http.jsonl")
    for label, product in PRODUCTS.items():
        catalog = DIAGNOSTICS / f"catalogs/planetary/{label}.json"
        if not any(row["event"] == "file" and row["sha256"] == checksum(catalog) for row in old_ledger):
            raise ValueError("O catálogo de diagnóstico diverge do registro de aquisição")
        native = next(row for row in json.loads(catalog.read_bytes())["candidates"] if row["properties"]["s2:product_uri"] == product)
        metadata = native["assets"]["product-metadata"]["href"]
        xml = Path("recovery/metadata/planetary") / (product[:-5] + ".xml")
        original = DATA / xml
        if not any(proof["path"] == xml.as_posix() and proof["sha256"] == checksum(original) for proof in audit["checks"]):
            raise ValueError("O XML SAFE não consta na auditoria original")
        if not http.is_verified(ROOT / xml, source=metadata):
            write_atomic(ROOT / xml, original.read_bytes())
            http.record_file(ROOT / xml, source=metadata)
        item = normalize_pc_item(signed, native, ROOT)
        props = item["properties"]
        assets = {name: _obtain_crop(signed, item, name, area[0][1], ROOT, checksum(pivots)) for name in ("red", "nir", "swir16", "scl")}
        scene = {"id": item["id"], "date": props["datetime"][:10], "cloud_cover": props["eo:cloud_cover"],
                 "footprint": item["geometry"], "processing_baseline": props["s2:processing_baseline"], "status": "ok",
                 "source_item_url": item["aquaclima:source_item_url"], "assets": assets}
        observation = next(_scene_rows(scene, area, ROOT, .70, saturation_dn=65535))
        row = {"product": product, "catalog_sha256": checksum(catalog), "calibration": item["aquaclima:calibration"],
               "asset_sha256": {name: record["sha256"] for name, record in assets.items()},
               "observation": {key: value.item() if isinstance(value, np.generic) else value for key, value in observation.items()}}
        if label == "2022-03-20":
            comparison = {}
            for name, record in assets.items():
                source = C1 / c1["assets"][name]["path"]
                if checksum(source) != c1["assets"][name]["sha256"]:
                    raise ValueError("Recorte C1 difere da evidência de origem")
                comparison[name] = compare(source, ROOT / record["path"])
            row["different_provider_same_SAFE"] = comparison
            report["same_product_verified"] = all(value["different_dn"] == 0 for value in comparison.values())
        report["scenes"].append(row)
        write_json(ROOT / "report.json", report)
        if not report["same_product_verified"]:
            break
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    with _data_lock(ROOT), HttpClient(ledger=ROOT / "acquisition.jsonl", max_downloads=0 if args.offline else 160,
                                     max_transfer_bytes=20_000_000, max_storage_bytes=20_000_000) as http:
        report = run(http)
        print(json.dumps({"same_product_verified": report["same_product_verified"], "scenes": len(report["scenes"]),
                          "http_requests": http.downloads, "http_bytes": http.transferred}))


if __name__ == "__main__":
    main()
