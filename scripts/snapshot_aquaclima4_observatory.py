"""Assemble an offline experimental 2026 snapshot with data-availability receipts."""

import argparse
import json
from calendar import monthrange
from datetime import date
from pathlib import Path

import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.ingestion.chirps import extract_precip
from aquaclima.modeling.seasonal import TARGETS, _write_csv
from aquaclima.reporting.cohort_series import curated, read_json, verified_file
from aquaclima.storage.http import checksum, read_ledger, write_json


ROOT = Path("data/aquaclima-2")
C04 = ROOT / "cycle04"
PLAN = ROOT / "territory/sao-marcos-v1/groups-30/manifest.json"
FROZEN = ROOT / "models/cycle03-prospective-2026-12"
FROZEN_REPORT = "55e1622c67efdbc3ad0e383a175055e8eef87b67b8128c13bef60d27f1c99b6d"
FROZEN_ESTIMATES = "3a9832c4c6016b14563f8292383b6e05d8620aed6e66e291ce335da67b08854f"
CUTOFF = date(2026, 11, 26)
FROZEN_MONTHS = {"2026-07", "2026-10"}
COLUMNS = ["pivot_id", "month", "monthly_status", "acquisition_stage", "n_accepted_scenes", "valid_pixel_pct_min", *TARGETS,
           "accepted_scene_ids", "first_observation_date", "last_observation_date"]


def _source(root: Path, group: dict) -> tuple[pd.DataFrame, dict]:
    summary, path = curated(root)
    if summary["pivots_sha256"] != group["sha256"] or summary["pivot_count"] != len(group["pivot_ids"]):
        raise ValueError("Geometria de origem incompatível com o observatório")
    monthly = verified_file(root / "curated/monthly.csv", summary["files"]["monthly"])
    rows = pd.read_csv(monthly, dtype={"pivot_id": str}, usecols=COLUMNS)
    if set(rows["pivot_id"]) != set(group["pivot_ids"]) or rows.duplicated(["pivot_id", "month"]).any():
        raise ValueError("Série duplicada ou com pivôs divergentes")
    records = {row["path"]: row for row in read_ledger(root / "acquisition.jsonl") if row["event"] == "file"}
    provenance, products = [], []
    for month, status in summary["monthly"].items():
        metadata = {"month": month, "catalog_candidate_count": status.get("catalog_candidates"),
                    "catalog_searched_at": None, "batch_processed_at": None,
                    "catalog_sha256": status.get("catalog_sha256"), "batch_sha256": status.get("batch_sha256")}
        if metadata["catalog_sha256"]:
            name = f"batches/{month}/catalog.json"
            catalog = read_json(verified_file(root / name, records[name]))
            if records[name]["sha256"] != metadata["catalog_sha256"]:
                raise ValueError("Catálogo divergente na atualização experimental")
            metadata["catalog_searched_at"] = catalog["searched_at"]
            allowed = set(status.get("selected_scenes", ()))
            for item in catalog["selected"]:
                if item["id"] not in allowed:
                    continue
                prop = item["properties"]
                products.append({"scene_id": item["id"], "group_id": group["id"], "month": month,
                                 "observation_datetime": prop["datetime"], "catalog_item_created": prop.get("created"),
                                 "catalog_item_updated": prop.get("updated"), "catalog_available_by": catalog["searched_at"],
                                 "product_generation_time": prop.get("s2:generation_time"),
                                 "processing_baseline": prop.get("s2:processing_baseline"), "safe": prop.get("s2:product_uri"),
                                 "product_stage": "Sentinel-2 L2A Collection 1", "source": f"{catalog['source'].removesuffix('/search')}/collections/{catalog['collection']}/items/{item['id']}"})
        if metadata["batch_sha256"]:
            name = f"batches/{month}/batch.json"
            verified_file(root / name, records[name])
            if records[name]["sha256"] != metadata["batch_sha256"]:
                raise ValueError("Lote divergente na atualização experimental")
            metadata["batch_processed_at"] = records[name]["at_utc"]
        provenance.append(metadata)
    return rows.merge(pd.DataFrame(provenance), on="month", validate="many_to_one"), {
        "summary_sha256": checksum(path), "monthly_sha256": checksum(monthly), "products": products, "root": root.as_posix()}


def run(history: Path, output: Path) -> dict:
    hashes = {"report.json": FROZEN_REPORT, "predictions.csv": FROZEN_ESTIMATES}
    if any(checksum(FROZEN / name) != digest for name, digest in hashes.items()):
        raise ValueError("A referência de dezembro diverge da emissão original")
    plan = read_json(PLAN)
    frames, receipts, products = [], [], []
    cutoff = CUTOFF.isoformat()
    for group in plan["groups"]:
        base = "paracatu-pb513" if group["historic_cache_identity_retained"] else group["id"]
        sources = [ROOT / "sentinel" / base / cutoff]
        ongoing = C04 / "observatory" / group["id"] / cutoff
        if (ongoing / "curated/summary.json").is_file():
            sources.append(ongoing)
        selected = None
        for folder in sources:
            frame, proof = _source(folder, group)
            if selected is not None:
                frame = frame.loc[~frame["month"].isin(FROZEN_MONTHS) & frame["acquisition_stage"].ne("not_queried")]
                selected = pd.concat([selected.loc[~selected["month"].isin(frame["month"])], frame], ignore_index=True)
            else:
                selected = frame
            products.extend(proof.pop("products"))
            receipts.append(proof | {"group": group["id"]})
        frames.append(selected.assign(group_id=group["id"]))
    series = pd.concat(frames, ignore_index=True).sort_values(["month", "pivot_id"]).reset_index(drop=True)
    expected = plan["size"] * CUTOFF.month
    if len(series) != expected or series.duplicated(["pivot_id", "month"]).any():
        raise ValueError("Calendário de 2026 incompleto ou com duplicatas")
    months = sorted(series["month"].unique())
    series["calendar_month_complete"] = [date(2026, int(value[-2:]), monthrange(2026, int(value[-2:]))[1]) <= CUTOFF
                                         for value in series["month"]]
    series["observation_status"] = series["monthly_status"].where(series["acquisition_stage"].eq("complete"), "pending_validation")
    validated = series["observation_status"].eq("ok")
    if series.loc[validated, "last_observation_date"].gt(cutoff).any():
        raise ValueError("Observação posterior à data de corte")

    climate_root = Path("data/aquaclima-2.0/chirps/2026")
    climate_manifest = climate_root / "manifest.json"
    climate_path = extract_precip(PLAN.parent.parent / "cohort-30.geojson", climate_manifest, climate_root,
                                  months, output / "precipitation.csv")
    climate = pd.read_csv(climate_path, dtype={"pivot_id": str})
    climate_info = read_json(climate_manifest)["months"]
    climate["chirps_provider_last_modified"] = climate["month"].map({m: info.get("source_http", {}).get("last-modified")
                                             for m, info in climate_info.items()})
    climate["chirps_stage"] = climate["month"].map({m: info.get("product_stage") for m, info in climate_info.items()})
    series = series.merge(climate, on=["pivot_id", "month"], how="left", validate="one_to_one")

    historical_manifest = read_json(history / "manifest.json")
    historical_months = verified_file(history / "monthly.csv", historical_manifest["monthly"])
    prior = pd.read_csv(historical_months, dtype={"pivot_id": str})
    prior = prior.loc[prior["monthly_status"].eq("ok")].assign(calendar_month=lambda df: df["month"].str[-2:])
    groups = prior.groupby(["pivot_id", "calendar_month"])
    reference = groups[list(TARGETS)].median().add_prefix("historical_")
    reference["historical_sample_months"] = groups.size()
    reference.loc[reference["historical_sample_months"].lt(2), [f"historical_{name}" for name in TARGETS]] = None
    series["calendar_month"] = series["month"].str[-2:]
    series = series.merge(reference.reset_index(), how="left", on=["pivot_id", "calendar_month"], validate="many_to_one")
    validated = series["observation_status"].eq("ok")
    for name in TARGETS:
        series[f"delta_{name}"] = (series[name] - series[f"historical_{name}"]).where(validated)
    coverage = []
    for month, rows in series.groupby("month"):
        eligible = rows["observation_status"].eq("ok")
        coverage.append({"month": month, "calendar_month_complete": bool(rows["calendar_month_complete"].all()), "potential": len(rows),
                         "processed": int(rows["acquisition_stage"].eq("complete").sum()), "observed": int(eligible.sum()),
                         "accepted_pivot_scene_pairs": int(rows.loc[eligible, "n_accepted_scenes"].sum()),
                         "chirps_final": int(rows["precip_status"].eq("ok").sum())})
    product_file = output / "inventory.json"
    write_json(product_file, {"contract": "aqua4-observatory-inventory-v1", "products": products, "source_receipts": receipts})
    table = _write_csv(output / "series.csv", series)
    report = {"contract": "aqua4-observatory-v1", "cutoff": cutoff, "pivots": plan["size"], "positions": len(series),
              "processed": sum(row["processed"] for row in coverage), "observed": int(validated.sum()),
              "accepted_pivot_scene_pairs": sum(row["accepted_pivot_scene_pairs"] for row in coverage), "coverage": coverage,
              "last_observation": series.loc[validated, "last_observation_date"].max(),
              "last_catalog_check": series["catalog_searched_at"].dropna().max(), "last_processing_receipt": series["batch_processed_at"].dropna().max(),
              "history_sha256": checksum(historical_months), "chirps_manifest_sha256": checksum(climate_manifest),
              "december_reference_sha256": hashes, "preserved_months": sorted(FROZEN_MONTHS),
              "reference": "Mediana descritiva do mês em 2022–2025 para o mesmo pivô, com pelo menos dois anos observados.",
              "availability": "Horário informado pelo STAC e horário da consulta são registrados separadamente. O relógio de consulta documenta disponibilidade constatada.",
              "files": {path.name: {"bytes": path.stat().st_size, "sha256": checksum(path)} for path in (table, climate_path, product_file)}}
    write_json(output / "report.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=C04 / "recovered-history-30")
    parser.add_argument("--output", type=Path, default=C04 / "observatory-snapshot")
    args = parser.parse_args()
    with _data_lock(args.output):
        report = run(args.history, args.output)
    print(json.dumps({key: report[key] for key in ("positions", "processed", "observed", "last_observation")}))


if __name__ == "__main__":
    main()
