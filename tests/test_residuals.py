"""Synthetic diagnostics exercise conservative calibration guard rails."""

import json

import numpy as np

from aquaclima.modeling.residuals import POLICY, calibration_limits
from aquaclima.processing.indices import _reflectance


def test_calibration_requires_months_and_a_stable_nonzero_mad():
    policy = json.loads(POLICY.read_bytes())
    assert calibration_limits(np.arange(8), policy)["state"] == "insufficient_calendar_months"
    assert calibration_limits(np.zeros(12), policy)["state"] == "zero_or_unstable_mad"
    stable = calibration_limits(np.linspace(-0.2, 0.2, 9), policy)
    assert stable["state"] == "exploratory_eligible"
    assert stable["lower"] < -0.2 < 0.2 < stable["upper"]
    result = calibration_limits(np.linspace(-0.2, 0.2, 9), policy | {"maximum_jackknife_width_ratio": 1})
    assert result["state"] == "unstable_under_month_omission"
    assert result["upper"] is None


def test_safe_saturation_mask_keeps_baseline_behavior_and_neighbor_dn():
    raw = np.ma.array([0, 2000, 32766, 32767], dtype="uint16")
    band = {"nodata": 0, "scale": .0001, "offset": -.1}
    legacy = _reflectance(raw, band)
    experimental = _reflectance(raw, band, saturation_dn=32767)
    assert np.isfinite(legacy[-1])
    assert np.isnan(experimental[[0, -1]]).all()
    np.testing.assert_array_equal(legacy[1:3], experimental[1:3])
