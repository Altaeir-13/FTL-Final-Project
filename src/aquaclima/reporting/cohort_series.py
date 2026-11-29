"""Read verified monthly checkpoints for cumulative São Marcos cohorts."""

import json
import re
from pathlib import Path

import pandas as pd

from aquaclima.storage.http import checksum, read_ledger


def read_json(path: Path) -> dict:
    return json.loads(path.read_bytes())


def verified_file(path: Path, record: dict) -> Path:
    if path.stat().st_size != record["bytes"] or checksum(path) != record["sha256"]:
        raise ValueError(f"Saída de pesquisa diverge do manifesto: {path}")
    return path


def curated(root: Path) -> tuple[dict, Path]:
    path = root / "curated/summary.json"
    receipts = {item["path"]: item for item in read_ledger(root / "acquisition.jsonl") if item["event"] == "file"}
    summary = read_json(path)
    if "curated/summary.json" in receipts:
        verified_file(path, receipts["curated/summary.json"])
    else:
        reproduced = read_json(root / "reproduced/summary.json")
        if (reproduced["files"] != summary["files"] or reproduced["pivots_sha256"] != summary["pivots_sha256"]
                or not reproduced["execution"]["offline"] or reproduced["execution"]["http_requests"] != 0):
            raise ValueError(f"Consolidado anterior sem reprodução exata: {root}")
    return summary, path


def annual_series(plan_path: Path, sentinel: Path) -> tuple[pd.DataFrame, dict]:
    plan = read_json(plan_path)
    groups = plan["groups"]
    pivot_ids = [pivot for group in groups for pivot in group["pivot_ids"]]
    group_ids = [group["id"] for group in groups]
    if (len(pivot_ids) != plan["size"] or len(set(pivot_ids)) != len(pivot_ids)
            or len(set(group_ids)) != len(group_ids) or not all(re.fullmatch(r"sao-marcos-grupo-[0-9]{2}", name) for name in group_ids)):
        raise ValueError("Plano anual com conjunto de pivôs ou grupos inválido")

    months = [f"2025-{number:02d}" for number in range(1, 13)]
    tables, sources = [], []
    for group in groups:
        base = "paracatu-5" if group["historic_cache_identity_retained"] else group["id"]
        root = sentinel / base / "2025-12-31"
        summary, receipt = curated(root)
        if summary["pivots_sha256"] != group["sha256"] or set(summary["monthly"]) != set(months):
            raise ValueError(f"Identidade ou calendário diverge do grupo {group['id']}")
        if any(summary["monthly"][month]["state"] != "complete" for month in months):
            raise ValueError(f"Há lotes mensais pendentes no grupo {group['id']}")
        path = verified_file(root / "curated/monthly.csv", summary["files"]["monthly"])
        frame = pd.read_csv(path, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
        expected = {(pivot, month) for pivot in group["pivot_ids"] for month in months}
        keys = set(frame[["pivot_id", "month"]].itertuples(index=False, name=None))
        if (keys != expected or len(frame) != len(expected) or not frame["batch_status"].eq("complete").all()
                or not frame["query_complete"].fillna(False).all()):
            raise ValueError(f"Pivôs, meses ou estado incompatível no grupo {group['id']}")
        tables.append(frame.assign(group_id=group["id"], acquisition_stage="complete"))
        sources.append({"group": group["id"], "summary_sha256": checksum(receipt), "monthly_sha256": checksum(path)})

    table = pd.concat(tables, ignore_index=True).sort_values(["pivot_id", "month"], kind="stable").reset_index(drop=True)
    observed = table["monthly_status"].eq("ok")
    coverage = table.assign(observed=observed).groupby("month")["observed"].sum().astype(int).to_dict()
    return table, {"contract": "sao-marcos-annual-2025-v1", "pivot_ids": pivot_ids, "pivot_months": len(table),
                   "observed_pivot_months": int(observed.sum()), "accepted_observations": int(table["n_accepted_scenes"].sum()),
                   "observed_pivots_by_month": coverage, "group_plan_sha256": checksum(plan_path), "groups": sources}
