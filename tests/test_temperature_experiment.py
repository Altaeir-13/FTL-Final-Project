"""Synthetic tests for a delayed thermal feature and a matched train/evaluation contract."""

import json

import pandas as pd
import pytest

from aquaclima.ingestion.chirps import PRODUCT
from aquaclima.modeling import temperature_experiment as experiment
from aquaclima.storage.http import checksum, write_json


def test_temperature_ablation_excludes_future_values_and_matches_training_rows(tmp_path):
    pivot, cell = "synthetic-pivot", "-47.500,-17.500"
    protocol = json.loads(experiment.DEFAULT_PROTOCOL.read_bytes()) | {"cohort": [pivot]}
    reference = tmp_path / "synthetic-protocol.json"
    write_json(reference, protocol)
    calendar = pd.period_range("2022-01", "2025-12", freq="M")
    frame = pd.DataFrame({"pivot_id": pivot, "month": calendar.astype(str), "query_complete": True,
                          "monthly_status": "ok", "batch_status": "complete", "ndvi_median": calendar.month / 20,
                          "ndmi_median": calendar.month / 30})
    development, evaluation, rain = (tmp_path / (name + ".csv") for name in ("development", "evaluation", "rain"))
    frame.loc[calendar.year < 2025].to_csv(development, index=False)
    frame.loc[calendar.year == 2025].to_csv(evaluation, index=False)
    pd.DataFrame({"pivot_id": pivot, "month": calendar.astype(str), "precip_mm": [index ** 2 % 97 for index in range(len(calendar))],
                  "precip_status": "ok", "chirps_product": PRODUCT, "chirps_units": "mm", "chirps_resolution_deg": .05,
                  "chirps_cell_lon": -47.125, "chirps_cell_lat": -17.525}).to_csv(rain, index=False)

    thermal = pd.DataFrame({"power_cell_id": cell, "month": calendar.astype(str), "status": "ok",
                            "temperature_c": calendar.month / 5 + calendar.year % 5})
    pd.DataFrame({"pivot_id": [pivot], "power_cell_id": [cell]}).to_csv(tmp_path / "pivot_cells.csv", index=False)

    def save_temperature() -> None:
        thermal.to_csv(tmp_path / "temperature.csv", index=False)
        paths = [tmp_path / "temperature.csv", tmp_path / "pivot_cells.csv"]
        write_json(tmp_path / "manifest.json", {"protocol": "power-merra2-t2m-native-cells-v1", "parameter": "T2M",
            "units": "degree Celsius", "native_grid": {"lat_deg": .5, "lon_deg": .625}, "cells": {cell: {}},
            "outputs": {path.name: {"sha256": checksum(path), "bytes": path.stat().st_size} for path in paths}})

    def run(name: str) -> tuple[dict, pd.DataFrame]:
        root = tmp_path / name
        report = experiment.run(development, rain, tmp_path, root, evaluation=evaluation, reference_path=reference)
        return report, pd.read_csv(root / "predictions.csv")

    save_temperature()
    baseline, original = run("original")
    fitted = json.loads((tmp_path / "original/parameters.json").read_bytes())
    for row in fitted:
        assert row["training_months"] == pd.period_range("2022-07", "2024-12", freq="M").astype(str).tolist()
        assert set(row["method_coefficients"]) == set(experiment.METHODS)
        assert row["standardization_mean"][-1] == pytest.approx(thermal.loc[calendar < pd.Period("2024-07"), "temperature_c"].mean())
    assert set(original.loc[original["month"].eq("2025-06"), "temperature_source_month"]) == {"2024-12"}

    thermal.loc[calendar.year == 2025, "temperature_c"] += 20
    thermal.loc[thermal["month"].eq("2025-05"), "status"] = "missing"
    save_temperature()
    shifted, revised = run("changed-inputs-after-cutoff")
    assert shifted["files"]["parameters"] == baseline["files"]["parameters"]
    early = original["month"].lt("2025-07")
    pd.testing.assert_series_equal(original.loc[early, "predicted"], revised.loc[early, "predicted"])
    assert revised.loc[revised["month"].eq("2025-11"), "predicted"].isna().all()
    affected = original["month"].eq("2025-07") & original["method"].eq(experiment.TEMPERATURE)
    assert not original.loc[affected, "predicted"].equals(revised.loc[affected, "predicted"])

    thermal.to_csv(tmp_path / "temperature.csv", index=False, float_format="%.2f")
    with pytest.raises(ValueError, match="diverge do manifesto"):
        run("checksum-mismatch")
