"""Run the expansion with synthetic source responses and real local processing."""

import csv
import json
from datetime import date
from types import SimpleNamespace

import pytest
import requests

from aquaclima import expansion
from aquaclima.storage.http import AcquisitionError, HttpClient, checksum, read_ledger, write_atomic, write_json
from test_planetary import PRODUCT, metadata
from test_sentinel import _wgs84, stac_case


@pytest.fixture
def synthetic_expansion(tmp_path, monkeypatch, stac_case):
    local, pivots = stac_case
    root = tmp_path / "synthetic-expansion"
    through = date(2025, 9, 15)
    queries, failures = [], set()
    product = PRODUCT.replace("20220129", "20250701").replace("20220214", "20250701")
    local.item["properties"].update({"s2:product_uri": product, "s2:processing_baseline": "04.00"})
    local.item["assets"]["product_metadata"] = {"href": "https://example.invalid/synthetic.xml"}
    features = json.loads(pivots.read_bytes())
    features["features"][0]["geometry"] = _wgs84(790500, 8109560, 790540, 8109600)
    write_json(pivots, features)

    def forbid_network(*args, **kwargs):
        pytest.fail("A real network request escaped the synthetic sources")

    monkeypatch.setattr(requests.Session, "request", forbid_network)

    class SyntheticSource(HttpClient):
        def get_json(self, url, *, method, payload, path):
            assert method == "POST"
            if self.is_verified(path, source=url):
                return json.loads(path.read_bytes())
            month = payload["datetime"][:7]
            queries.append(payload["datetime"])
            if month in failures:
                raise AcquisitionError("Synthetic unavailable catalog", status_code=503)
            document = {"type": "FeatureCollection", "features": [local.item] if month == "2025-07" else [], "links": []}
            write_json(path, document)
            self.record_file(path, source=url)
            return document

        def get_bytes(self, url, *, path):
            assert url == local.item["assets"]["product_metadata"]["href"]
            local.calls.append(("XML", url))
            if not self.is_verified(path, source=url):
                write_atomic(path, metadata(product=product))
                self.record_file(path, source=url)
            return path.read_bytes()

        def head(self, url):
            return local.head(url)

        def range_bytes(self, url, start, stop, *, etag=None):
            return local.range_bytes(url, start, stop, etag=etag)

    monkeypatch.setattr(expansion, "HttpClient", SyntheticSource)

    def run(**options):
        return expansion.run(root, options.pop("pivots", pivots),
                             year=2025, through=options.pop("through", through), **options)

    return SimpleNamespace(root=root, pivots=pivots, run=run, queries=queries, source_calls=local.calls, failures=failures)


def test_expansion_preserves_calendar_and_resume_replays_identical_tables(synthetic_expansion):
    case = synthetic_expansion
    catalog = case.run(targets=["2025-09"], catalog_only=True)
    assert catalog["monthly"]["2025-09"]["state"] == "catalog_only"
    assert case.queries == ["2025-09-01T00:00:00Z/2025-09-15T23:59:59.999999Z"]
    assert case.source_calls == []

    result = case.run(targets=["2025-07", "2025-08"])
    assert result["pivot_count"] == 2
    assert result["accepted_observations"] == result["accepted_scenes"] == result["observed_pivot_months"] == 1
    assert result["attempts"] == 2
    assert result["attempt_statuses"] == {"ok": 1, "no_intersection": 1}
    assert result["pivot_months"] == 18
    assert result["monthly"]["2025-01"]["state"] == "not_queried"
    assert result["monthly"]["2025-08"]["state"] == "complete"
    assert result["monthly"]["2025-08"]["observed_pivots"] == 0
    assert result["monthly"]["2025-07"]["processing_baselines"] == {"S2A_TEST_L2A": "04.00"}

    with (case.root / "curated/monthly.csv").open(encoding="utf-8", newline="") as stream:
        coverage = {(row["pivot_id"], row["month"]): (row["monthly_status"], row["acquisition_stage"])
                    for row in csv.DictReader(stream)}
    assert coverage["A", "2025-01"] == ("not_queried", "not_queried")
    assert coverage["A", "2025-07"] == ("ok", "complete")
    assert coverage["B", "2025-07"] == coverage["A", "2025-08"] == ("no_accepted_observation", "complete")
    assert coverage["A", "2025-09"] == ("not_queried", "catalog_only")

    source_calls = list(case.source_calls)
    queries = list(case.queries)
    batch = case.root / "batches/2025-07/batch.json"
    batch_identity = checksum(batch), batch.stat().st_mtime_ns
    assert case.run(targets=["2025-07", "2025-08"])["files"] == result["files"]
    assert (checksum(batch), batch.stat().st_mtime_ns) == batch_identity

    reference = case.root / "curated/summary.json"
    reference_bytes = reference.read_bytes()
    offline = case.run(offline=True)
    assert offline["files"] == result["files"]
    assert offline["execution"] == {"offline": True, "catalog_only": False, "errors": {}, "http_requests": 0, "http_payload_bytes": 0}
    assert reference.read_bytes() == reference_bytes
    for name, record in result["files"].items():
        assert checksum(case.root / f"reproduced/{name}.csv") == record["sha256"]
    assert case.source_calls == source_calls
    assert case.queries == queries


def test_expansion_refuses_cohort_and_calendar_drift(synthetic_expansion, tmp_path):
    case = synthetic_expansion
    case.run(targets=["2025-07"], catalog_only=True)
    reference = case.root / "policy.json"
    archived = case.root / "pivots.geojson"
    existing = reference.read_bytes(), archived.read_bytes()
    changed = tmp_path / "synthetic-other-pivots.geojson"
    document = json.loads(case.pivots.read_bytes())
    document["features"][0]["properties"]["pivot_id"] = "SYNTHETIC_OTHER"
    write_json(changed, document)

    with pytest.raises(ValueError, match="outro experimento"):
        case.run(pivots=changed, targets=["2025-07"])
    with pytest.raises(ValueError, match="outro experimento"):
        case.run(through=date(2025, 9, 16), targets=["2025-07"])
    with pytest.raises(ValueError, match="fora do calendário"):
        case.run(targets=["2026-01"])
    assert (reference.read_bytes(), archived.read_bytes()) == existing
    assert len(case.queries) == 1
    assert not case.source_calls


def test_expansion_recovers_after_a_monthly_source_failure(synthetic_expansion):
    case = synthetic_expansion
    case.failures.add("2025-06")
    first = case.run(targets=["2025-06", "2025-07"])
    assert first["execution"]["errors"] == {"2025-06": "Synthetic unavailable catalog"}
    assert first["monthly"]["2025-06"]["state"] == "not_queried"
    assert first["monthly"]["2025-07"]["state"] == "complete"
    preserved = list(case.source_calls)
    case.failures.clear()
    second = case.run(targets=["2025-06", "2025-07"])
    assert second["execution"]["errors"] == {}
    assert second["monthly"]["2025-06"]["state"] == "complete"
    assert second["accepted_observations"] == first["accepted_observations"]
    assert case.source_calls == preserved


def test_legacy_consolidation_recomputes_unledgered_tables(synthetic_expansion):
    case = synthetic_expansion
    case.run(targets=["2025-07"])
    summary_path = case.root / "curated/summary.json"
    monthly = case.root / "curated/monthly.csv"
    legacy = "\n".join(row.rsplit(",", 1)[0] for row in monthly.read_text(encoding="utf-8").splitlines()) + "\n"
    write_atomic(monthly, legacy.encode("utf-8"))
    summary = json.loads(summary_path.read_bytes())
    summary["files"]["monthly"] = {"sha256": checksum(monthly), "bytes": monthly.stat().st_size}
    write_json(summary_path, summary)
    original_summary = summary_path.read_bytes()
    ledger = case.root / "acquisition.jsonl"
    retained = [e for e in read_ledger(ledger) if not e.get("path", "").startswith("curated/")]
    write_atomic(ledger, "".join(json.dumps(e) + "\n" for e in retained).encode("utf-8"))

    replay = case.run(offline=True)
    assert replay["legacy_tables_verified_by_recomputation"] is True
    assert replay["files"] == summary["files"]
    staged = case.run(consolidate_only=True)
    assert staged["files"]["monthly"]["sha256"] != checksum(monthly)
    assert staged["execution"]["http_requests"] == 0
    assert summary_path.read_bytes() == original_summary


def test_shared_scene_reuses_verified_windows_across_namespaces(synthetic_expansion):
    case = synthetic_expansion
    document = json.loads(case.pivots.read_bytes())
    document["features"] = document["features"][:1]
    write_json(case.pivots, document)
    case.run(targets=["2025-07"])
    catalog = case.root / "batches/2025-07/catalog.json"
    ledger = case.root / "acquisition.jsonl"
    scene = expansion.shared_scene_catalog(catalog, "S2A_TEST_L2A", ledger)
    queries = list(case.queries)
    calls = list(case.source_calls)
    result = expansion.run(case.root.parent / "shared", case.pivots, year=2025, through=date(2025, 9, 15),
                           targets=["2025-07"], shared_scene=scene, extra_reuse=(case.root,))
    assert result["resources"]["reused_window_count"] == 4
    assert result["accepted_observations"] == 1
    assert case.queries == queries
    assert all(call[0] == "XML" for call in case.source_calls[len(calls):])
    catalog.write_bytes(catalog.read_bytes() + b" ")
    with pytest.raises(ValueError, match="diverge do inventário"):
        expansion.shared_scene_catalog(catalog, "S2A_TEST_L2A", ledger)


def test_annual_run_reuses_shared_assets_but_queries_its_own_catalog(synthetic_expansion):
    case = synthetic_expansion
    document = json.loads(case.pivots.read_bytes())
    document["features"] = document["features"][:1]
    write_json(case.pivots, document)
    case.run(targets=["2025-07"], catalog_only=True)
    catalog = case.root / "batches/2025-07/catalog.json"
    scene = expansion.shared_scene_catalog(catalog, "S2A_TEST_L2A", case.root / "acquisition.jsonl")
    shared = case.root.parent / "shared"
    calendar_end = date(2025, 9, 15)
    expansion.run(shared, case.pivots, year=2025, through=calendar_end, targets=["2025-07"], shared_scene=scene)
    calls_before = len(case.source_calls)
    annual = case.root.parent / "annual"
    result = expansion.run(annual, case.pivots, year=2025, through=calendar_end,
                           targets=["2025-07"], asset_reuse=(shared,))
    assert result["resources"]["reused_window_count"] == 4
    assert result["accepted_observations"] == 1
    assert case.queries == ["2025-07-01T00:00:00Z/2025-07-31T23:59:59.999999Z"] * 2
    assert all(call[0] == "XML" for call in case.source_calls[calls_before:])
    assert "shared_scene" not in json.loads((annual / "batches/2025-07/catalog.json").read_bytes())


@pytest.mark.parametrize("relative", [
    "batches/2025-07/catalog.json", "batches/2025-07/indices.csv", "radiometry/S2A_TEST_L2A.xml", "selected_crop",
    "curated/observations.csv", "curated/summary.json",
])
def test_expansion_offline_detects_corruption(synthetic_expansion, relative):
    case = synthetic_expansion
    case.run(targets=["2025-07"])
    if relative == "selected_crop":
        manifest = json.loads((case.root / "batches/2025-07/crops.json").read_bytes())
        relative = manifest["scenes"][0]["assets"]["red"]["path"]
    source = case.root / relative
    source.write_bytes(source.read_bytes() + b"synthetic corruption")

    calls = list(case.source_calls)
    with pytest.raises(ValueError, match="incompatível|checksum divergente|adulterado"):
        case.run(offline=True)
    assert case.source_calls == calls
    assert not (case.root / "reproduced/summary.json").exists()
