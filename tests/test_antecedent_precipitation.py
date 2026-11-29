"""Synthetic fixtures exercising CHIRPS timing, gaps and climate-cell integrity."""

import pandas as pd
import pytest

from aquaclima.features.antecedent_precipitation import antecedent_precipitation
from aquaclima.ingestion.chirps import PRODUCT


def precipitation(*records):
    return pd.DataFrame([
        {"pivot_id": pivot, "month": month, "precip_mm": rain, "precip_status": status,
         "chirps_product": PRODUCT, "chirps_units": "mm", "chirps_resolution_deg": 0.05,
         "chirps_cell_lon": -47.1249989, "chirps_cell_lat": -17.5250008}
        for pivot, month, rain, status in records
    ])


def targets(*records):
    return pd.DataFrame(records, columns=["pivot_id", "month"])


def test_antecedent_window_crosses_year_without_using_previous_or_target_month():
    rain = precipitation(("P1", "2024-09", 10, "ok"), ("P1", "2024-10", 20, "ok"),
                         ("P1", "2024-11", 30, "ok"), ("P1", "2024-12", 400, "ok"),
                         ("P1", "2025-01", 500, "ok"), ("P1", "2025-02", 600, "ok"))
    row = antecedent_precipitation(targets(("P1", "2025-01")), rain).iloc[0]
    assert (row.decision_date, row.chirps_first_month, row.chirps_last_month) == (
        "2025-01-01", "2024-09", "2024-11")
    assert (row.precip_lag2_mm, row.precip_lag2_4_total_mm, row.precip_months_available) == (30, 60, 3)
    assert row.precip_feature_status == "complete"


def test_gaps_remain_missing_and_zero_is_valid():
    rain = precipitation(("P1", "2024-09", 0, "ok"), ("P1", "2024-10", None, "nodata"),
                         ("P1", "2024-12", 12, "ok"))
    result = antecedent_precipitation(targets(("P1", "2024-11"), ("P1", "2025-01"),
                                               ("P2", "2025-01")), rain)
    assert result.precip_lag2_mm.iloc[0] == 0
    assert result.precip_lag2_mm.iloc[1:].isna().all()
    assert result.precip_lag2_4_total_mm.isna().all()
    assert result.precip_feature_status.to_list() == ["partial", "partial", "missing"]
    assert pd.isna(result.chirps_cell_id.iloc[2])


def test_cell_identity_survives_global_to_regional_affine_rounding():
    rain = precipitation(("P1", "2024-09", 10, "ok"), ("P1", "2024-10", 20, "ok"))
    rain.loc[1, "chirps_cell_lon"] = -47.124998
    rain.loc[1, "chirps_cell_lat"] = -17.5250012
    result = antecedent_precipitation(targets(("P1", "2024-12")), rain)
    assert result.chirps_cell_id.iloc[0] == "-47.1250,-17.5250"
    rain.loc[1, "chirps_cell_lon"] = -47.075
    with pytest.raises(ValueError, match="variou"):
        antecedent_precipitation(targets(("P1", "2024-12")), rain)


def test_conflicting_values_in_shared_cell_are_rejected():
    rain = precipitation(("P1", "2024-09", 10, "ok"), ("P2", "2024-09", 20, "ok"))
    with pytest.raises(ValueError, match="mesma célula"):
        antecedent_precipitation(targets(("P1", "2024-11")), rain)


@pytest.mark.parametrize(("column", "value"), [("precip_mm", -1), ("precip_mm", float("inf")),
                                                  ("precip_mm", None), ("chirps_units", "cm"),
                                                  ("chirps_product", "CHIRPS Preliminary"),
                                                  ("chirps_resolution_deg", 0.25),
                                                  ("chirps_cell_lon", None)])
def test_bad_accepted_data_is_rejected(column, value):
    rain = precipitation(("P1", "2024-09", 10.0, "ok"))
    rain.loc[0, column] = value
    with pytest.raises(ValueError, match="proveniência"):
        antecedent_precipitation(targets(("P1", "2024-11")), rain)


def test_duplicates_and_invalid_target_calendar_are_rejected():
    rain = precipitation(("P1", "2024-09", 10, "ok"))
    with pytest.raises(ValueError, match="inválidas ou duplicadas"):
        antecedent_precipitation(targets(("P1", "2024-11")), pd.concat([rain, rain]))
    with pytest.raises(ValueError, match="inválidas ou duplicadas"):
        antecedent_precipitation(targets(("P1", "2024-13")), rain)
