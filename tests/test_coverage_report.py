"""Frozen coverage checks and explicit synthetic corruption cases."""

import json
from pathlib import Path
from shutil import copyfile

import pytest

from aquaclima.reporting.coverage import generate_coverage_report, main

ROOT = Path(__file__).resolve().parents[1]


def test_report_reconciles_three_real_studies():
    result = generate_coverage_report(ROOT)
    paracatu, guadalupe, pilot = result["studies"]

    assert result["accepted_observations_across_studies"] == 300
    assert [(r["accepted_observations"], r["distinct_scene_ids"], r["observed_pivot_months"], r["calendar_pivot_months"])
            for r in result["studies"]] == [(256, 57, 141, 180), (29, 6, 29, 115), (15, 3, 15, 60)]
    assert paracatu["monthly_status_counts"] == {"no_accepted_observation": 39, "ok": 141}
    assert guadalupe["monthly_status_counts"] == {"no_accepted_observation": 1, "not_queried": 85, "ok": 29}
    assert pilot["monthly_status_counts"] == {"not_queried": 45, "ok": 15}
    assert pilot["prior_exposure"]["dates"] == ["2025-06-27", "2025-07-02", "2025-08-26"]
    assert pilot["prior_exposure"]["affected_months_for_monthly_evaluation"] == ["2025-06", "2025-07", "2025-08"]
    assert all("ndvi_median" not in row and "ndmi_median" not in row for row in pilot["observations"])
    assert {row["query_complete"] for row in pilot["pivot_months"]} == {None, False}


def test_report_rejects_corrupted_source(tmp_path):
    manifest_path = Path("web/data/manifest.json")
    manifest = json.loads((ROOT / manifest_path).read_bytes())
    observations = manifest_path.parent / manifest["files"]["observations"]["path"]
    (tmp_path / observations).parent.mkdir(parents=True)
    copyfile(ROOT / manifest_path, tmp_path / manifest_path)
    (tmp_path / observations).write_bytes((ROOT / observations).read_bytes().replace(b"status", b"broken", 1))

    with pytest.raises(ValueError, match="tamanho divergente do manifesto"):
        generate_coverage_report(tmp_path)


def test_report_rejects_modified_original_pilot_csv(tmp_path):
    invalid = tmp_path / "synthetic-invalid-pilot.csv"
    invalid.write_bytes(b"pivot_id,date\n1,2025-01-01\n")

    with pytest.raises(ValueError, match="CSV original do piloto diverge"):
        generate_coverage_report(ROOT, invalid)


def test_cli_preserves_existing_output(tmp_path, monkeypatch):
    output = tmp_path / "coverage.json"
    monkeypatch.setattr("sys.argv", ["coverage", "--repo-root", str(ROOT), "--output", str(output)])
    main()
    timestamp = output.stat().st_mtime_ns
    main()
    assert output.stat().st_mtime_ns == timestamp

    existing = b'{"contract_version": "synthetic-other-result"}\n'
    output.write_bytes(existing)
    with pytest.raises(SystemExit, match="2"):
        main()
    assert output.read_bytes() == existing
