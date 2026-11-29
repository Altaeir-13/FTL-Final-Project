"""Attribute historical gaps and inventory alternate PC footprints without admitting them."""

import argparse
import calendar
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
from shapely.geometry import shape

from aquaclima.cli import _data_lock
from aquaclima.ingestion.planetary import search_pc
from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import HttpClient, checksum, read_ledger, write_json


ROOT = Path("data/aquaclima-2")
DEST = ROOT / "pc-2022-probe/cohort-30"
PIVOTS = Path("docs/evidencias/aquaclima-2/territorio/sao-marcos-v1/cohort-30.geojson")


def gap_reasons() -> dict:
    base = ROOT / "consolidated/history-30"
    report = read_json(base / "manifest.json")
    path = verified_file(base / "monthly.csv", report["monthly"])
    rows = pd.read_csv(path, dtype={"pivot_id": str, "month": str})
    observed = rows.loc[rows["year"].eq(2022)]
    receipts = {x["group"]: x for x in report["receipts"] if x["year"] == 2022}
    summary = {}
    for group, record in receipts.items():
        file = Path(record["root"]) / "curated/summary.json"
        if checksum(file) != record["summary_sha256"]:
            raise ValueError("Recibo histórico alterado")
        summary[group] = (Path(record["root"]), read_json(file)["monthly"])
    facts = []
    for row in observed.itertuples():
        record = {"pivot_id": row.pivot_id, "month": row.month, "source": row.spectral_protocol}
        if row.monthly_status == "ok":
            facts.append(record | {"reason": "observed"})
            continue
        if row.acquisition_state == "frozen":
            facts.append(record | {"reason": "frozen_acquisition_gap"})
            continue
        root, months = summary[row.group_id]
        month = months[row.month]
        if month["state"] != "complete":
            raise ValueError("Diagnóstico de 2022 exige lotes verificados e completos")
        candidate_count = month["catalog_candidates"]
        record |= {"candidate_count": candidate_count, "selected_count": len(month["selected_scenes"]),
                   "radiometry_rejections": len(month["radiometry_exclusions"]), "batch_sha256": month["batch_sha256"]}
        if not candidate_count:
            reason = "empty_c1_catalog"
        elif not month["shortlisted_scenes"]:
            reason = "catalog_products_excluded_before_screening"
        else:
            selected = read_json(root / "batches" / row.month / "selected.json")
            record["screening"] = Counter(x["reason"] for x in selected["screening"])
            reasons = set(record["screening"])
            if not month["selected_scenes"] and month["radiometry_exclusions"]:
                reason = "radiometry_and_screening_exclusions"
            elif not month["selected_scenes"] and reasons:
                reason = "local_screening_no_eligible_scene"
            else:
                reason = "candidate_without_accepted_spectral_result"
        facts.append(record | {"reason": reason})
    return {"counts": Counter(x["reason"] for x in facts), "positions": facts, "source_sha256": report["monthly"]["sha256"]}


def inventory(*, offline: bool) -> dict:
    shapes = dict(read_pivots(PIVOTS))
    c1 = gap_reasons()
    absent = {(row["pivot_id"], row["month"]) for row in c1["positions"] if row["reason"] not in {"observed", "frozen_acquisition_gap"}}
    months, potentially_covered = {}, set()
    with _data_lock(DEST), HttpClient(ledger=DEST / "acquisition.jsonl", max_downloads=0 if offline else 50,
                                      max_transfer_bytes=45_000_000, max_storage_bytes=75_000_000, attempts=2) as http:
        for month in range(1, 13):
            label = f"2022-{month:02d}"
            path = search_pc(http, PIVOTS, DEST, start=date(2022, month, 1), end=date(2022, month, calendar.monthrange(2022, month)[1]),
                             output_path=DEST / f"catalogs/{label}.json")
            catalog = read_json(path)
            baselines = Counter(item["properties"]["s2:processing_baseline"] for item in catalog["candidates"])
            possible = set()
            for item in catalog["candidates"]:
                if item["properties"]["s2:processing_baseline"] == "05.10":
                    footprint = shape(item["geometry"])
                    possible.update(pivot for pivot, geom in shapes.items() if (pivot, label) in absent and footprint.intersection(geom).area > 0)
            potentially_covered.update((pivot, label) for pivot in possible)
            months[label] = {"catalog_sha256": checksum(path), "products_by_baseline": baselines, "potential_new_pivot_months_pb0510": sorted(possible)}
            write_json(DEST / "checkpoint.json", {"months": months, "c1_gaps": c1["counts"]})
        requests = [row for row in read_ledger(http.ledger) if row["event"] == "http"]
        result = {"scope": "catalog footprint and baseline only", "c1": c1, "pc": months, "new_potential_pivot_months": len(potentially_covered),
                  "new_accepted_pivot_months": 0, "requests": len(requests), "bytes": sum(row["bytes"] for row in requests)}
        write_json(DEST / "report.json", result)
        print(f"C1: {dict(c1['counts'])}. PC 05.10: {len(potentially_covered)} posições candidatas, {http.downloads} requisições nesta execução")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    inventory(offline=args.offline)


if __name__ == "__main__":
    main()
