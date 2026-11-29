"""Synthetic regressions for acquisition grouping and experimental support."""

import numpy as np
import pandas as pd
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from aquaclima.modeling.cycle04_anomalies import FIELDS, compare
from aquaclima.modeling.cycle04_validation import disjoint_training, sensing_days
from aquaclima.modeling.development_lab import partitions
from scripts.pilot_aquaclima4_sentinel1 import RadarHttp, summarize


def test_sensing_day_purge_matches_tile_and_provider_variants():
    shared = sensing_days(["S2A_T23KKA_20220320T132659_L2A"])
    same_pass = sensing_days(["pc_S2A_MSIL2A_20220320T132241_R038_T22KHF_20240601T152534"])
    other_day = sensing_days(["S2A_T23KKA_20220322T132241_L2A"])
    other_platform = sensing_days(["S2B_T23KKA_20220320T132241_L2A"])
    assert shared == same_pass
    assert shared.isdisjoint(other_day | other_platform)
    rows = pd.DataFrame({"sensing_days": [shared, other_day, other_platform, same_pass], "pivot_id": list("ABCD"),
                         "month": ["2022-03"] * 4, "weather_cell": ["A", "B", "C", "D"], "power_cell_id": ["x"] * 4})
    actual, audit = disjoint_training(rows.iloc[:3], rows.iloc[3:])
    assert list(actual["pivot_id"]) == ["B", "C"]
    assert audit == {"rows_purged_for_shared_acquisition": 1, "shared_sensing_days": 0, "shared_calendar_months": 1,
                     "shared_pivots": 0, "shared_weather_cells": 0, "shared_temperature_cells": 1}


def test_each_spatial_protocol_keeps_its_declared_group_out_of_training():
    rows = pd.DataFrame([{"year": year, "pivot_id": pivot, "weather_cell": cell}
                         for year in (2022, 2023, 2024) for pivot, cell in (("A", "x"), ("B", "x"), ("C", "y"))])
    for scenario, identity, training, held in partitions(rows, 2024):
        assert len(held) > 0
        if scenario.startswith(("A_", "D_")):
            assert training["year"].max() < held["year"].min()
        if scenario.startswith("B_"):
            assert set(held["pivot_id"]) == {identity}
            assert identity not in training["pivot_id"].tolist()
        if scenario.startswith(("C_", "D_")):
            assert set(held["weather_cell"]) == {identity}
            assert identity not in training["weather_cell"].tolist()


def test_anomaly_support_uses_identity_and_keeps_abstention_out_of_priority():
    rows = []
    for model in ("harmonic", "rain"):
        status = ["experimental_outlier", "experimental_outlier", "quality_review", "missing_observation"]
        if model == "rain":
            status[1] = "within_limits"
        for i, value in enumerate(status):
            flag = value == "experimental_outlier"
            row = dict.fromkeys(FIELDS)
            row.update(pivot_id=str(i + 1), month="2025-01", target="ndvi_median", model=model, status=value,
                       direction="below" if flag else "", observed=.2 if i < 3 else np.nan, valid_pixel_pct_min=90 if i < 2 else 75,
                       priority=2 if flag else np.nan)
            rows.append(row)
    frame = pd.DataFrame(rows)
    scored = frame.loc[frame["model"].eq("rain") & frame["observed"].notna()]
    result, report = compare(frame, scored, {("1", "2025-01", "ndvi_median")})
    assert report["model_evaluation_positions"] == 3
    assert report["residual_paired_positions"] == 2
    assert report["paired_flags"] == {"harmonic": 2, "rain": 1}
    assert result["agreement"].tolist() == ["both_same_direction", "harmonic_only", "abstained", "not_in_model_evaluation"]
    assert result.loc[0, "investigation_priority"] == 3
    assert result["investigation_priority"].isna().sum() == 2
    assert result["frozen_cycle02_flag"].sum() == 1


@pytest.mark.parametrize("address", [
    "https://sentinel1euwestrtc.blob.core.windows.net/sentinel1-grd-rtc/GRD/a?sig=example",
    "https://sentinel1euwestrtc.blob.core.windows.net.example/sentinel1-grd-rtc/GRD/a",
    "https://sentinel1euwestrtc.blob.core.windows.net/other/GRD/a",
])
def test_radar_signer_restricts_public_asset_scope(address):
    with pytest.raises(ValueError, match="fora do acervo"):
        RadarHttp._location(address)


def test_rtc_native_joint_mask_and_grid_validation(tmp_path):
    profile = {"driver": "GTiff", "width": 2, "height": 2, "count": 1, "dtype": "float32", "nodata": -32768,
               "crs": "EPSG:3857", "transform": from_origin(0, 20, 10, 10)}
    vv, vh = tmp_path / "vv.tif", tmp_path / "vh.tif"
    for file, values in ((vv, [[1, 1], [1, 1]]), (vh, [[.1, .1], [.1, 0]])):
        with rasterio.open(file, "w", **profile) as out:
            out.write(np.asarray(values, dtype=np.float32), 1)
    pivot = [("1", box(0, 0, .00018, .00018))]
    rows, _ = summarize(vv, vh, pivot)
    assert rows[0]["joint_valid_pct"] == 75
    assert rows[0]["vv_median_db"] == pytest.approx(0)
    assert rows[0]["vh_over_vv_median_db"] == pytest.approx(-10)
    with rasterio.open(vh, "r+") as raster:
        raster.transform = from_origin(5, 20, 10, 10)
    with pytest.raises(ValueError, match="grades diferentes"):
        summarize(vv, vh, pivot)
