"""Consolidate completed São Marcos 2025 monthly groups into a verified table."""

import argparse
from pathlib import Path

from aquaclima.cli import _data_lock
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.reporting.cohort_series import annual_series
from aquaclima.storage.http import checksum, write_json


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(10, 20, 30), required=True)
    args = parser.parse_args()
    root = Path("data/aquaclima-2")
    plan = root / f"territory/sao-marcos-v1/groups-{args.size}/manifest.json"
    output = root / f"consolidated/annual-{args.size}"
    with _data_lock(output):
        frame, report = annual_series(plan, root / "sentinel")
        path = _write_csv(output / "monthly.csv", frame)
        report["monthly"] = {"sha256": checksum(path), "bytes": path.stat().st_size}
        write_json(output / "manifest.json", report)
    print(f"{report['observed_pivot_months']}/{report['pivot_months']} pivo-mes; {report['accepted_observations']} observacoes aceitas em {output}")


if __name__ == "__main__":
    main()
