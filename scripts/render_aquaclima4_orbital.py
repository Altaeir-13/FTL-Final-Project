"""Create a separately versioned orbital pair from the 2026 experimental corpus."""

import argparse
from pathlib import Path
from unittest.mock import patch

from aquaclima.cli import _data_lock
from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.reporting.orbital import _grids, _pair, _png
from aquaclima.reporting.orbital_details import _true_colour, pair_statistics
from aquaclima.storage.http import HttpClient, checksum, read_ledger, write_json


BASE = Path("data/aquaclima-2")
SOURCE = BASE / "sentinel/paracatu-pb513/2026-11-26"
ROOT = BASE / "cycle04/orbital"
PIVOT, DAYS = "8087", ("2026-07-07", "2026-10-10")


def run(offline: bool) -> dict:
    output = ROOT / "reproduced" if offline else ROOT
    with _data_lock(ROOT), HttpClient(ledger=ROOT / "acquisition.jsonl", max_downloads=0 if offline else 140,
                                     max_transfer_bytes=25_000_000, max_storage_bytes=10_000_000) as http:
        geometry = dict(read_pivots(SOURCE / "pivots.geojson"))[PIVOT]
        case = _pair(output / "images", PIVOT, DAYS, source=SOURCE)
        grids = [next(_grids(SOURCE, day[:7], {PIVOT}, day=day))[0] for day in DAYS]
        if any(scene["valid_pixel_pct"] < 90 or "_T23KKA_" not in scene["scene_id"] for scene in case["scenes"]):
            raise ValueError("Datas devem pertencer ao mesmo tile e superar 90% de qualidade")
        statistics = pair_statistics(*grids)
        if statistics["comparable_fraction"] < .70:
            raise ValueError("Área válida comum insuficiente para o caso demonstrativo")
        files = {value for layer in case["products"].values() for key, value in layer.items() if key in {"first", "second", "difference"}}
        rgb = []
        for grid, scene in zip(grids, case["scenes"], strict=True):
            values, proof = _true_colour(http, ROOT, SOURCE, geometry, grid, scene)
            asset = _png(output / "images", f"{PIVOT}-{scene['date']}-rgb.png", values)
            files.add(asset)
            rgb.append({"asset": asset} | proof)
        images = {name: {"sha256": checksum(output / "images" / name), "bytes": (output / "images" / name).stat().st_size}
                  for name in sorted(files)}
        if offline and any(checksum(ROOT / "images" / name) != record["sha256"] for name, record in images.items()):
            raise ValueError("As imagens orbitais não reproduzem o manifesto")
        traffic = [event for event in read_ledger(http.ledger) if event["event"] == "http"]
        report = {"contract": "aqua4-orbital-2026-v1", "images": images,
                  "case": case | statistics | {"rgb": rgb, "selection": "Primeira data aceita em julho e outubro de 2026 no pivô de referência ANA 8087. Mesmo tile e grade. Qualidade mínima de 90% nas duas cenas."},
                  "requests": len(traffic), "payload_bytes": sum(event["bytes"] for event in traffic)}
        write_json(output / "manifest.json", report)
        if offline and checksum(output / "manifest.json") != checksum(ROOT / "manifest.json"):
            raise ValueError("O caso orbital recalculado diverge do manifesto")
        return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    if args.offline:
        with patch("requests.Session.request", side_effect=AssertionError("HTTP proibido na reprodução offline")):
            result = run(offline=True)
    else:
        result = run(offline=False)
    print(f"ANA {PIVOT}: {result['case']['comparable_area_ha']:.2f} ha comparáveis, {len(result['images'])} imagens")


if __name__ == "__main__":
    main()
