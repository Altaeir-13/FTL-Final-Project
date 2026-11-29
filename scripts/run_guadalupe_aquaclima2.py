"""Process an independent Guadalupe-10 cross-section from a frozen C1 item."""

import argparse
import json
from datetime import date
from pathlib import Path

from aquaclima.expansion import run, shared_scene_catalog
from aquaclima.storage.http import checksum


GEOMETRY = Path("docs/evidencias/aquaclima-2/territorio/guadalupe-v1")
BASELINE = Path("data/regions/guadalupe-pi")
OUTPUT = Path("data/aquaclima-2/sentinel/guadalupe-10/2024-12-31")
MONTH = "2024-07"
SCENE = "S2B_T23MPN_20240722T132235_L2A"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    inventory = json.loads((GEOMETRY / "manifest.json").read_bytes())
    pivots = GEOMETRY / "cohort-10.geojson"
    if checksum(pivots) != inventory["cohorts"]["10"]["sha256"]:
        raise ValueError("A geometria não corresponde à coorte independente de Guadalupe")
    shared = shared_scene_catalog(BASELINE / "batches" / MONTH / "catalog.json", SCENE, BASELINE / "acquisition.jsonl")
    summary = run(OUTPUT, pivots, year=2024, through=date(2024, 12, 31), targets=[MONTH], shared_scene=shared,
                  extra_reuse=(BASELINE,), offline=args.offline)
    print(json.dumps({key: summary[key] for key in ("pivot_count", "accepted_observations", "execution")}, ensure_ascii=False))
    return int(bool(summary["execution"]["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
