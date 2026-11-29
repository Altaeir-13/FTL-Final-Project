"""Use only synthetic monthly checkpoints to check the assembly contract."""

import json

import pandas as pd
import pytest

from aquaclima.reporting.cohort_series import annual_series
from aquaclima.storage.http import checksum, write_json


def test_annual_series_rejects_missing_keys_and_incomplete_batches(tmp_path):
    group = "sao-marcos-grupo-02"
    root = tmp_path / group / "2025-12-31"
    (root / "curated").mkdir(parents=True)
    months = pd.period_range("2025-01", "2025-12", freq="M").astype(str)
    monthly = pd.DataFrame({"pivot_id": "synthetic-2", "month": months, "batch_status": "complete", "query_complete": True,
                            "monthly_status": ["ok"] * 11 + ["no_accepted_observation"], "n_accepted_scenes": [2] * 11 + [0]})
    plan = tmp_path / "plan.json"
    write_json(plan, {"size": 1, "groups": [{"id": group, "pivot_ids": ["synthetic-2"], "sha256": "synthetic",
                                           "historic_cache_identity_retained": False}]})

    def save(frame: pd.DataFrame, pending: bool = False) -> None:
        csv = root / "curated/monthly.csv"
        frame.to_csv(csv, index=False)
        receipt = root / "curated/summary.json"
        write_json(receipt, {"pivots_sha256": "synthetic", "monthly": {m: {"state": "partial" if pending and m == "2025-12" else "complete"}
            for m in months}, "files": {"monthly": {"sha256": checksum(csv), "bytes": csv.stat().st_size}}})
        ledger = [{"event": "file", "path": "curated/summary.json", "source": "synthetic", "sha256": checksum(receipt),
                   "bytes": receipt.stat().st_size}]
        (root / "acquisition.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ledger), encoding="utf-8")

    save(monthly)
    table, report = annual_series(plan, tmp_path)
    assert len(table) == 12 and report["observed_pivot_months"] == 11 and report["accepted_observations"] == 22
    assert report["observed_pivots_by_month"]["2025-12"] == 0
    assert table["group_id"].eq(group).all()

    save(monthly.iloc[:-1])
    with pytest.raises(ValueError, match="Pivôs, meses ou estado"):
        annual_series(plan, tmp_path)
    save(monthly, pending=True)
    with pytest.raises(ValueError, match="lotes mensais pendentes"):
        annual_series(plan, tmp_path)
