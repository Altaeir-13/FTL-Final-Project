"""Temporal leakage checks with explicitly synthetic spectral and climate series."""

import json
from pathlib import Path

import pandas as pd

from aquaclima.ingestion.chirps import PRODUCT
from aquaclima.modeling import experiment_v2
from aquaclima.storage.http import write_json


def test_heldout_spectra_and_future_rain_do_not_change_fitted_parameters(tmp_path):
    reference = Path(__file__).resolve().parents[1] / experiment_v2.DEFAULT_PROTOCOL
    protocol = json.loads(reference.read_bytes()) | {"cohort": ["synthetic-pivot"]}
    protocol_path = tmp_path / "synthetic-protocol.json"
    write_json(protocol_path, protocol)

    frames = pd.DataFrame([
        {"pivot_id": "synthetic-pivot", "month": str(month), "query_complete": True,
         "monthly_status": "ok", "batch_status": "complete",
         "ndvi_median": 0.2 + 0.02 * month.month + 0.01 * (month.year - 2022) * (month.month % 3),
         "ndmi_median": 0.1 + 0.01 * month.month + 0.005 * (month.year - 2022) * (month.month % 3)}
        for month in pd.period_range("2022-01", "2025-12", freq="M")
    ])
    rain = pd.DataFrame([
        {"pivot_id": "synthetic-pivot", "month": str(month), "precip_mm": 10 + (index ** 2 % 97),
         "precip_status": "ok", "chirps_product": PRODUCT, "chirps_units": "mm",
         "chirps_resolution_deg": 0.05, "chirps_cell_lon": -47.125, "chirps_cell_lat": -17.525}
        for index, month in enumerate(pd.period_range("2021-09", "2025-12", freq="M"))
    ])
    development = tmp_path / "synthetic-development.csv"
    evaluation = tmp_path / "synthetic-evaluation.csv"
    climate = tmp_path / "synthetic-rain.csv"
    held = frames["month"].str.startswith("2025-")
    frames.loc[~held].to_csv(development, index=False)
    frames.loc[held].to_csv(evaluation, index=False)
    rain.to_csv(climate, index=False)

    def execute(output):
        result = experiment_v2.run(development, climate, output, protocol_path=protocol_path, evaluation=evaluation)
        return result, pd.read_csv(output / "predictions.csv")

    base, baseline_predictions = execute(tmp_path / "baseline")
    assert base["training_years"] == [2022, 2023, 2024]
    fitted = json.loads((tmp_path / "baseline/parameters.json").read_bytes())
    for row in fitted:
        assert len(row["climate_training_months"]) == 36
        assert row["climate_coefficients"] is not None
        assert max(row["climate_training_months"]) == "2024-12"
    assert set(baseline_predictions.loc[baseline_predictions["previously_sampled_month"], "month"]) == {
        "2025-06", "2025-07", "2025-08",
    }

    spectra = frames.loc[held].copy()
    spectra[["ndvi_median", "ndmi_median"]] *= -1
    spectra.to_csv(evaluation, index=False)
    revised, revised_predictions = execute(tmp_path / "heldout-spectra-changed")
    assert revised["evaluation_sha256"] != base["evaluation_sha256"]
    assert revised["files"]["parameters"] == base["files"]["parameters"]
    assert revised["files"]["metrics"] != base["files"]["metrics"]
    pd.testing.assert_series_equal(baseline_predictions["predicted"], revised_predictions["predicted"])

    rain.loc[rain["month"].ge("2025-01"), "precip_mm"] += 200
    rain.to_csv(climate, index=False)
    shifted, shifted_predictions = execute(tmp_path / "future-rain-changed")
    assert shifted["files"]["parameters"] == base["files"]["parameters"]
    baseline_climate = baseline_predictions.loc[baseline_predictions["method"].eq(experiment_v2.CLIMATE)]
    shifted_climate = shifted_predictions.loc[shifted_predictions["method"].eq(experiment_v2.CLIMATE)]
    early = baseline_climate["month"].isin(["2025-01", "2025-02"])
    pd.testing.assert_series_equal(baseline_climate.loc[early, "predicted"], shifted_climate.loc[early, "predicted"])
    assert not baseline_climate.loc[~early, "predicted"].equals(shifted_climate.loc[~early, "predicted"])

    experimental = tmp_path / "synthetic-2026.csv"
    recent = frames.loc[held & frames["month"].lt("2025-12")].copy()
    recent["month"] = recent["month"].str.replace("2025-", "2026-")
    recent.to_csv(experimental, index=False)
    out_2026 = tmp_path / "experimental"
    report = experiment_v2.run(development, climate, out_2026, protocol_path=protocol_path,
                               evaluation=experimental, preceding_2025=evaluation)
    assert report["files"]["parameters"] == base["files"]["parameters"]
    assert report["partial_month_scored"] is False
    rows = pd.read_csv(out_2026 / "predictions.csv")
    november = rows.loc[rows["month"].eq("2026-11")]
    assert len(november) == 10 and november["observed"].isna().all()
    assert november["residual"].isna().all()
    annual = november.loc[november["method"].eq(experiment_v2.PERSISTENCE)]
    assert annual["predicted"].notna().all()
