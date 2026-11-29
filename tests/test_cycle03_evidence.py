"""Synthetic checks for cohort reporting and common-pixel comparisons."""

import numpy as np
import pandas as pd
import pytest
from affine import Affine

from aquaclima.modeling.development_lab import ELASTIC, REPLAY, _elastic_net, _ridge, partitions, run as run_development
from aquaclima.modeling.expanded_residuals import POLICY as EXPANDED_POLICY, calibrate, classify
from aquaclima.modeling.residual_sensitivity import _directions
from aquaclima.modeling.residuals import POLICY, calibration_limits
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.reporting.cohort_series import read_json
from aquaclima.reporting.history_cohort import KEYS, assemble
from aquaclima.reporting.orbital_details import pair_statistics
from aquaclima.storage.http import checksum, write_json
from scripts.acquire_power_temperature import monthly_rows


def test_history_distinguishes_unprocessed_slots_from_an_accepted_frozen_row(tmp_path):
    public = tmp_path / "public"
    climate = tmp_path / "climate"
    plan = tmp_path / "plan.json"
    write_json(plan, {"size": 2, "groups": [
        {"id": "p1", "historic_cache_identity_retained": True, "pivot_ids": ["1"]},
        {"id": "p2", "historic_cache_identity_retained": False, "pivot_ids": ["2"]},
    ]})
    months = pd.period_range("2022-01", "2025-12", freq="M").astype(str)
    baseline = pd.DataFrame({"pivot_id": "1", "month": months[:36], "monthly_status": "ok", "batch_status": "complete",
                             "query_complete": True, "n_attempted_scenes": 1, "n_accepted_scenes": 1,
                             "accepted_scene_ids": '["fixture-scene"]', "ndvi_median": .5, "ndmi_median": .2,
                             "valid_pixel_pct_min": 100, "batch_manifest_sha256": "fixture"})
    path = _write_csv(public / "monthly.csv", baseline)
    write_json(public / "manifest.json", {"files": {"monthly": {"path": "monthly.csv", "bytes": path.stat().st_size, "sha256": checksum(path)}}})
    rain = pd.MultiIndex.from_product([["1", "2"], months], names=KEYS).to_frame(index=False)
    path = _write_csv(climate / "precipitation.csv", rain.assign(precip_status="ok", chirps_cell_lon=-45, chirps_cell_lat=-16))
    write_json(climate / "climate-manifest.json", {"outputs": {"precipitation": {"bytes": path.stat().st_size, "sha256": checksum(path)}}})
    table, report = assemble(plan, tmp_path / "sentinel", public, climate)
    assert report["totals"] == {"potential": 96, "processed": 36, "gaps": 0, "observed": 36, "eligible": 36,
                                 "accepted_pivot_scene_pairs": 36, "accepted_scene_ids": 1, "states": {"frozen": 36, "pending": 60}}
    assert table.loc[table["pivot_id"].eq("2"), "ndvi_median"].isna().all()
    assert report["coverage"]["year"]["2025"]["processed"] == 0


def test_raster_statistics_exclude_nonoverlapping_pixels_and_reject_misaligned_grids():
    common = {"grid_shape": (2, 2), "crs": "synthetic", "inside": np.ones((2, 2), dtype=bool),
              "transform": Affine(20, 0, 400, 0, -20, 800)}
    earlier = common | {"joint": np.array([[True, True], [True, False]]),
                        "ndvi": np.array([[.2, .2], [.2, -1]]), "ndmi": np.array([[.2, .2], [.2, -1]])}
    later = common | {"joint": np.array([[True, True], [False, True]]),
                      "ndvi": np.array([[0, .6], [-1, 1]]), "ndmi": np.array([[.2, .2], [-1, 1]])}
    result = pair_statistics(earlier, later)
    assert result["comparable_pixels"] == 2
    assert result["comparable_area_ha"] == pytest.approx(.08)
    assert result["comparable_fraction"] == .5
    ndvi = result["indices"]["ndvi"]
    assert ndvi["common_dates"][0]["percentiles"]["25"] == .2
    assert sum(ndvi["difference"]["histogram"]["counts"]) == 2
    assert ndvi["changes"][1]["decrease_pixels"] == ndvi["changes"][1]["increase_pixels"] == 1
    with pytest.raises(ValueError, match="mesma projeção"):
        pair_statistics(earlier, later | {"transform": Affine.identity()})


def test_cell_split_and_ridge_scaling_respect_the_training_boundary():
    months = pd.period_range("2022-01", "2024-12", freq="M")
    frame = pd.MultiIndex.from_product([["1", "2", "3", "4"], months], names=["pivot_id", "period"]).to_frame(index=False)
    frame["weather_cell"] = frame["pivot_id"].map({"1": "a", "2": "b", "3": "c", "4": "d"})
    frame = frame.assign(month=frame["period"].astype(str), year=frame["period"].dt.year, calendar_month=frame["period"].dt.month)
    frame["rain"] = frame["calendar_month"] * 10 + frame["pivot_id"].astype(int)
    frame["ndvi"] = frame["rain"] / 200
    folds = list(partitions(frame, 2024))
    for scenario, group, train, held in folds:
        if scenario.startswith("B_"):
            assert group not in set(train["pivot_id"]) and set(held["pivot_id"]) == {group}
        if scenario.startswith(("C_", "D_")):
            assert group not in set(train["weather_cell"]) and set(held["weather_cell"]) == {group}
        if scenario.startswith(("A_", "D_")):
            assert train["year"].max() == 2023 and held["year"].min() == 2024
    policy = {"minimum_training_cells": 3, "minimum_training_cell_months": 18, "minimum_training_calendar_months": 8, "ridge_alpha": 1}
    _, _, train, held = folds[0]
    variants = {"harmonic": (), "rain": ("rain",)}
    _, original = _ridge(train, held, "ndvi", variants, policy)
    _, changed = _ridge(train, held.assign(rain=9999, ndvi=-1), "ndvi", variants, policy)
    assert changed == original
    # Replicating an identical observation in one cell and month leaves that unit's weight unchanged.
    duplicated = pd.concat([train, train.loc[train["pivot_id"].eq("1")].assign(pivot_id="5")], ignore_index=True)
    _, duplicate_fit = _ridge(duplicated, held, "ndvi", variants, policy)
    assert duplicate_fit["means"] == pytest.approx(original["means"])
    assert duplicate_fit["coefficients"]["rain"] == pytest.approx(original["coefficients"]["rain"])


def test_residual_sensitivity_respects_absolute_floor_and_abstains_on_degenerate_calibration():
    rows = pd.DataFrame({"center": 0, "lower": -.04, "upper": .04, "residual": [-.16, -.05, .15, np.nan]})
    assert _directions(rows, .15).tolist() == ["below", "", "above", ""]
    policy = read_json(POLICY)
    assert calibration_limits(np.full(40, .1), policy)["state"] != "exploratory_eligible"


def test_power_monthly_extremes_preserve_missing_months_and_validate_order():
    month = "202201"
    fields = {"T2M": {month: 20}, "T2M_MIN": {month: 12}, "T2M_MAX": {month: 32}}
    response = {"geometry": {"coordinates": [-47.5, -17.5, 0]},
                "header": {"sources": ["MERRA2", "POWER"], "start": "20220101", "end": "20251231",
                           "time_standard": "LST", "fill_value": -999},
                "parameters": {name: {"units": "C"} for name in fields}, "properties": {"parameter": fields}}
    values = monthly_rows(response, -47.5, -17.5, extremes=True)
    assert len(values) == 48 and values[0]["temperature_range_c"] == 20
    assert values[1]["status"] == "missing" and values[1]["temperature_range_c"] is None
    fields["T2M_MAX"][month] = 19
    with pytest.raises(ValueError, match="fora de ordem"):
        monthly_rows(response, -47.5, -17.5, extremes=True)


def test_2025_replay_rejects_a_calendar_with_pending_acquisition(tmp_path):
    months = pd.period_range("2022-01", "2025-12", freq="M")
    table = pd.DataFrame({"pivot_id": "1", "month": months.astype(str), "year": months.year,
                          "query_complete": True, "acquisition_state": "complete"})
    table.loc[47, "acquisition_state"] = "pending"
    monthly = _write_csv(tmp_path / "monthly.csv", table)
    write_json(tmp_path / "manifest.json", {"contract": "aqua3-cohort-history-v1", "size": 1,
                                            "monthly": {"bytes": monthly.stat().st_size, "sha256": checksum(monthly)}})
    with pytest.raises(ValueError, match="aquisição do calendário de 48 meses"):
        run_development(tmp_path, tmp_path, tmp_path / "output", replay_path=REPLAY)


def test_expanded_residuals_mask_quality_and_require_consecutive_months():
    policy = read_json(EXPANDED_POLICY)
    months = pd.period_range("2024-01", "2024-10", freq="M").astype(str)
    quality = pd.DataFrame({"pivot_id": "1", "month": months, "valid_pixel_pct_min": [95] * 9 + [75]})
    scores = quality[["pivot_id", "month"]].assign(target="ndvi_median", observed=.5, harmonic=np.linspace(.455, .545, 10), rain=np.linspace(.46, .55, 10))
    cuts = calibrate(scores, quality, policy)
    assert cuts[0]["months"] == 9 and "2024-10" not in cuts[0]["sample_months"]
    held = pd.DataFrame({"pivot_id": "1", "target": "ndvi_median", "month": ["2025-01", "2025-02", "2025-04", "2025-05"],
                         "observed": [.9, .9, .9, .9], "harmonic": [.5] * 4, "valid_pixel_pct_min": [93, 93, 93, 75]})
    rows = classify(held, cuts, "harmonic", policy)
    assert rows["status"].tolist() == ["experimental_outlier"] * 3 + ["quality_review"]
    assert rows["persistent"].tolist() == [False, True, False, False]


def test_elastic_net_matches_orthogonal_soft_threshold_with_free_intercept():
    design = np.column_stack((np.ones(4), [-1., -1., 1., 1.]))
    policy = read_json(ELASTIC)
    result = _elastic_net(design, .1 + .4 * design[:, 1], policy)
    assert result == pytest.approx([.1, (1.6 - .25) / 4.75])
