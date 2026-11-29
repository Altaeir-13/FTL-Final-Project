"""Consolidate the frozen anchors and verified expansion batches on a 48-month calendar."""

import argparse
import json
from pathlib import Path

import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.reporting.cohort_series import curated, read_json, verified_file
from aquaclima.storage.http import checksum, write_json


ROOT = Path("data/aquaclima-2")
PUBLIC = Path("web/data")
YEARS = (2022, 2023, 2024, 2025)
KEYS = ["pivot_id", "month"]
SPECTRAL = [*KEYS, "monthly_status", "batch_status", "query_complete", "n_attempted_scenes", "n_accepted_scenes",
            "accepted_scene_ids", "ndvi_median", "ndmi_median", "valid_pixel_pct_min", "batch_manifest_sha256"]


def _monthly(path: Path, pivots: list[str], months: list[str]) -> pd.DataFrame:
    table = pd.read_csv(path, usecols=SPECTRAL, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
    expected = {(pivot, month) for pivot in pivots for month in months}
    if len(table) != len(expected) or set(table[KEYS].itertuples(index=False, name=None)) != expected:
        raise ValueError(f"Calendário ou identidade de pivô incompatível em {path}")
    return table


def _facts(frame: pd.DataFrame) -> dict:
    eligible = frame["monthly_status"].eq("ok") & frame["batch_status"].eq("complete") & frame["query_complete"].fillna(False)
    accepted_ids = {scene for arr in frame["accepted_scene_ids"] for scene in json.loads(arr)}
    counts = frame["acquisition_state"].value_counts().to_dict()
    processed = frame["acquisition_state"].isin(["complete", "frozen"])
    return {"potential": len(frame), "processed": int(processed.sum()), "gaps": int((processed & ~eligible).sum()),
            "observed": int(frame["monthly_status"].eq("ok").sum()), "eligible": int(eligible.sum()),
            "accepted_pivot_scene_pairs": int(frame["n_accepted_scenes"].sum()), "accepted_scene_ids": len(accepted_ids),
            "states": counts}


def assemble(plan_path: Path, sentinel: Path, public: Path, climate: Path) -> tuple[pd.DataFrame, dict]:
    plan = read_json(plan_path)
    anchors = [group for group in plan["groups"] if group["historic_cache_identity_retained"]]
    all_ids = [pivot for group in plan["groups"] for pivot in group["pivot_ids"]]
    group_ids = [group["id"] for group in plan["groups"]]
    if len(anchors) != 1 or len(set(all_ids)) != plan["size"] or len(all_ids) != plan["size"] or len(set(group_ids)) != len(group_ids):
        raise ValueError("Plano histórico sem grupos e geometrias únicos")
    months_by_year = {year: [f"{year}-{m:02d}" for m in range(1, 13)] for year in YEARS}
    baseline_months = [month for year in YEARS[:-1] for month in months_by_year[year]]
    baseline = read_json(public / "manifest.json")["files"]["monthly"]
    frozen = _monthly(verified_file(public / baseline["path"], baseline), anchors[0]["pivot_ids"], baseline_months)
    tables = [frozen.assign(group_id=anchors[0]["id"], acquisition_state="frozen", spectral_protocol="frozen_2022_2024_recovery_v1")]
    receipts = []
    for group in plan["groups"]:
        is_anchor = group["historic_cache_identity_retained"]
        for year in (YEARS[-1:] if is_anchor else YEARS):
            base = "paracatu-5" if is_anchor else group["id"]
            root = sentinel / base / f"{year}-12-31"
            if not root.resolve().is_relative_to(sentinel.resolve()):
                raise ValueError("Raiz orbital fora do diretório de aquisição")
            months = months_by_year[year]
            if (root / "curated/summary.json").is_file():
                summary, receipt = curated(root)
                if summary["pivots_sha256"] != group["sha256"] or set(summary["monthly"]) != set(months):
                    raise ValueError(f"Resumo histórico incompatível em {root}")
                record = summary["files"]["monthly"]
                frame = _monthly(verified_file(root / "curated/monthly.csv", record), group["pivot_ids"], months)
                states = {month: entry["state"] for month, entry in summary["monthly"].items()}
                frame["acquisition_state"] = frame["month"].map(states)
                receipts.append({"root": root.as_posix(), "group": group["id"], "year": year, "summary_sha256": checksum(receipt),
                                 "monthly_sha256": record["sha256"], "states": states})
            else:
                frame = pd.MultiIndex.from_product([group["pivot_ids"], months], names=KEYS).to_frame(index=False)
                frame = frame.assign(acquisition_state="pending", monthly_status="not_processed", batch_status="pending",
                                     query_complete=False, n_attempted_scenes=0, n_accepted_scenes=0, accepted_scene_ids="[]")
            tables.append(frame.assign(group_id=group["id"], spectral_protocol="sentinel_c1_monthly_v1"))
    table = pd.concat(tables, ignore_index=True).sort_values(KEYS).reset_index(drop=True)
    table["query_complete"] = table["query_complete"].astype("boolean")
    table["year"] = table["month"].str[:4]
    rainfall_manifest = read_json(climate / "climate-manifest.json")
    record = rainfall_manifest["outputs"]["precipitation"]
    rain = pd.read_csv(verified_file(climate / "precipitation.csv", record), dtype={"pivot_id": str, "month": str})
    table = table.merge(rain, how="left", on=KEYS, validate="one_to_one")
    if not table["precip_status"].eq("ok").all() or not table[["chirps_cell_lon", "chirps_cell_lat"]].notna().all().all():
        raise ValueError("A grade CHIRPS não cobre todas as chaves do calendário histórico")
    table["chirps_cell_id"] = [f"{lon:.4f},{lat:.4f}" for lon, lat in table[["chirps_cell_lon", "chirps_cell_lat"]].itertuples(index=False)]
    coverage = {key: {str(value): _facts(frame) for value, frame in table.groupby(key)}
                for key in ("year", "month", "pivot_id", "chirps_cell_id")}
    return table, {"contract": "aqua3-cohort-history-v1", "size": plan["size"], "years": list(YEARS), "pivot_ids": all_ids,
                   "baseline_monthly_sha256": baseline["sha256"], "rainfall_sha256": record["sha256"],
                   "plan_sha256": checksum(plan_path), "totals": _facts(table), "coverage": coverage, "receipts": receipts}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(10, 20, 30), required=True)
    args = parser.parse_args()
    plan = ROOT / f"territory/sao-marcos-v1/groups-{args.size}/manifest.json"
    climate = Path(f"data/aquaclima-2.0/chirps/sao-marcos-{args.size}")
    output = ROOT / f"consolidated/history-{args.size}"
    with _data_lock(output):
        frame, report = assemble(plan, ROOT / "sentinel", PUBLIC, climate)
        path = _write_csv(output / "monthly.csv", frame)
        report["monthly"] = {"sha256": checksum(path), "bytes": path.stat().st_size}
        write_json(output / "manifest.json", report)
    facts = report["totals"]
    print(f"{facts['observed']}/{facts['potential']} posições observadas; {facts['processed']} processadas; {facts['accepted_pivot_scene_pairs']} pares pivô-cena")


if __name__ == "__main__":
    main()
