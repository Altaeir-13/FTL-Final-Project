"""Synthetic controls for temporal and CHIRPS-cell separation in transfer."""

from pathlib import Path

import pandas as pd
import pytest

from aquaclima.ingestion.chirps import PRODUCT
from aquaclima.modeling import spatial_transfer as transfer
from aquaclima.storage.http import checksum, write_json


def test_transfer_holds_out_all_new_pivots_and_collapses_the_training_cell(tmp_path):
    anchors = ["synthetic-1", "synthetic-2", "synthetic-3"]
    holdout = "synthetic-new"
    reference = tmp_path / "protocol.json"
    write_json(reference, transfer.read_json(transfer.DEFAULT_PROTOCOL) | {"cohort": anchors})
    months = pd.period_range("2022-01", "2025-12", freq="M")
    pivots = [*anchors, holdout]

    def monthly(ids: list[str], calendar: pd.PeriodIndex) -> pd.DataFrame:
        return pd.DataFrame([{"month": str(month), "pivot_id": pivot, "query_complete": True,
              "monthly_status": "ok", "batch_status": "complete", "ndvi_median": .1 + month.month / 20,
              "ndmi_median": .1 + month.month / 40} for pivot in ids for month in calendar])

    develop = tmp_path / "synthetic-development.csv"
    monthly(anchors, months[months.year < 2025]).to_csv(develop, index=False)
    evaluation = monthly(pivots, months[months.year == 2025])
    rain = pd.DataFrame([{"pivot_id": pivot, "month": str(month), "precip_status": "ok", "precip_mm": (index ** 2) % 101,
                          "chirps_product": PRODUCT, "chirps_units": "mm", "chirps_resolution_deg": .05,
                          "chirps_cell_lon": -47.075 if pivot == holdout else -47.125, "chirps_cell_lat": -17.525}
                         for pivot in pivots for index, month in enumerate(months)])
    rain_path = tmp_path / "synthetic-rain.csv"
    rain.to_csv(rain_path, index=False)

    def run(output: Path) -> dict:
        calendar = tmp_path / "monthly.csv"
        evaluation.to_csv(calendar, index=False)
        receipt = {"bytes": calendar.stat().st_size, "sha256": checksum(calendar)}
        write_json(tmp_path / "manifest.json", {"contract": "sao-marcos-annual-2025-v1", "pivot_ids": pivots, "monthly": receipt})
        return transfer.run(develop, tmp_path, rain_path, output, reference_path=reference)

    output = tmp_path / "original"
    initial = run(output)
    assert initial["training_pivots"] == anchors and initial["evaluation_pivots"] == [holdout]
    assert set(initial["training_chirps_cells"]).isdisjoint(initial["evaluation_chirps_cells"])
    params = transfer.read_json(output / "parameters.json")
    for row in params:
        counts = row["training_pivots_by_month"]
        assert len(counts) == 32 and set(counts.values()) == {3}
        assert max(row["training_months"]) == "2024-12"

    evaluation.loc[evaluation["pivot_id"].eq(holdout), ["ndvi_median", "ndmi_median"]] *= -1
    changed = run(tmp_path / "changed-2025")
    assert changed["files"]["parameters"] == initial["files"]["parameters"]
    assert changed["files"]["metrics"] != initial["files"]["metrics"]

    rain["chirps_cell_lon"] = -47.125
    rain.to_csv(rain_path, index=False)
    with pytest.raises(ValueError, match="células de avaliação e treinamento devem ser distintas"):
        run(tmp_path / "shared-cell")
