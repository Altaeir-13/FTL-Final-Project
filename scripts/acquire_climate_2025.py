"""Acquire CHIRPS Final for 2025 outside the pilot, or for January–October 2026."""

import argparse
import json
from pathlib import Path

from aquaclima.cli import _data_lock
from aquaclima.ingestion.chirps import download_precip
from aquaclima.storage.http import HttpClient, write_json


PILOT_MONTHS = {6, 7, 8}
MONTHS = [f"2025-{month:02d}" for month in range(1, 13) if month not in PILOT_MONTHS]
ROOT = Path("data/aquaclima-2.0/chirps")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--year", type=int, choices=(2025, 2026), default=2025)
    args = parser.parse_args()
    root = args.root or ROOT / str(args.year)
    selected = MONTHS if args.year == 2025 else [f"2026-{number:02d}" for number in range(1, 11)]
    limit = 45_000_000 if args.year == 2025 else 46_000_000
    with _data_lock(root), HttpClient(ledger=root / "acquisition.jsonl", max_transfer_bytes=limit,
                    max_storage_bytes=limit, max_downloads=3 * len(selected), attempts=2,
                    timeout=(8, 20)) as http:
        manifest = download_precip(http, root, selected, root / "manifest.json")
        months = json.loads(manifest.read_bytes())["months"]
        summary = {"transfer_bytes": http.transferred, "stored_bytes": http.stored,
                   "requests": http.downloads, "failures": http.failures,
                   "unavailable_months": [month for month in selected if months[month]["status"] != "available"]}
        write_json(root / "last-run.json", summary)
    print(manifest)
    print(summary)
    return int(bool(summary["unavailable_months"]))


if __name__ == "__main__":
    raise SystemExit(main())
