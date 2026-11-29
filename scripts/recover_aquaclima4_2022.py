"""Recover frozen 2022 gaps using audited, native Planetary Computer crop windows."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import numpy as np
from shapely.geometry import shape

from audit_aquaclima3_pc import PRODUCTS, compare
from aquaclima.cli import _data_lock
from aquaclima.expansion import POLICY, _read, _require, _reuse_metadata, _reuse_windows, _save
from aquaclima.features.historical import build_dataset
from aquaclima.ingestion.planetary import (
    PC_COLLECTION, PlanetaryHttp, acquisition_key, acquire_pc_crops, normalize_pc_item, screen_pc, search_pc,
)
from aquaclima.ingestion.sentinel import ASSETS, _obtain_crop, read_pivots
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.processing.indices import _pivot_grid, _scene_arrays, process_indices
from aquaclima.reporting.history_cohort import SPECTRAL, _facts
from aquaclima.storage.http import (
    AcquisitionError, BudgetError, HttpClient, PublicRangeCache, checksum, read_ledger, write_atomic, write_json,
)


DATA = Path("data/aquaclima-2")
BASE = DATA / "consolidated/history-30"
INVENTORY = DATA / "pc-2022-probe/cohort-30"
PRIOR_PILOT = DATA / "pc-2022-probe/ana-12910"
GROUPS = DATA / "territory/sao-marcos-v1/groups-30"
OUTPUT = DATA / "cycle04/recovery-2022"
HISTORY = DATA / "cycle04/recovered-history-30"
BRIDGE_GROUPS = ("sao-marcos-grupo-03", "sao-marcos-grupo-22")
TILE, BASELINE = "23KKA", "05.10"
LIMIT = POLICY["min_valid_fraction"]
MAX_SCENES = POLICY["max_scenes_per_month"]


def verified(path: Path, digest: str) -> Path:
    if checksum(path) != digest:
        raise ValueError(f"SHA-256 divergente: {path}")
    return path


def candidates(items: list[dict], polygon) -> list[dict]:
    """Match the audited tile and baseline, with at most one product per sensing event."""
    unique = {}
    ranked = sorted(items, key=lambda row: (row["properties"].get("s2:generation_time", ""), row["id"]), reverse=True)
    for item in ranked:
        props = item["properties"]
        if (props.get("s2:mgrs_tile") == TILE and props.get("s2:processing_baseline") == BASELINE
                and shape(item["geometry"]).intersection(polygon).area > 0):
            unique.setdefault(acquisition_key(item), item)
    return sorted(unique.values(), key=lambda row: (row["properties"]["datetime"], row["id"]))


def normalize(http: HttpClient, signed: PlanetaryHttp, native: dict, root: Path) -> dict:
    product = native["properties"]["s2:product_uri"]
    if product in PRODUCTS.values():
        relative = Path("recovery/metadata/planetary") / f"{product[:-5]}.xml"
        _reuse_metadata(http, root, PRIOR_PILOT, relative)
    return normalize_pc_item(signed, native, root)


def audit_bridge(http: HttpClient, signed: PlanetaryHttp, catalog: Path, root: Path, *,
                 product: str = PRODUCTS["2022-03-20"], month: str = "2022-03", groups: tuple = BRIDGE_GROUPS,
                 pc_product: str | None = None) -> dict:
    native = next((item for item in _read(catalog)["candidates"] if item["properties"]["s2:product_uri"] == (pc_product or product)), None)
    if native is None:
        raise ValueError(f"O catálogo não confirmou o mesmo SAFE entre as fontes: {product}")
    item = normalize(http, signed, native, root)
    comparisons = []
    for group in groups:
        c1 = DATA / "sentinel" / group / f"{month[:4]}-12-31"
        c1_month = c1 / "batches" / month
        receipt = _read(c1_month / "batch.json")
        geometry = verified(c1 / "pivots.geojson", receipt["pivots_sha256"])
        [(pivot, polygon)] = read_pivots(geometry)
        selection = _read(verified(c1_month / "selected.json", receipt["selected_sha256"]))
        c1_item = next(row for row in selection["selected"] if row["properties"]["s2:product_uri"] == product)
        if acquisition_key(c1_item) != acquisition_key(native):
            raise ValueError("As evidências não pertencem à mesma aquisição")
        crops = _read(verified(c1_month / "crops.json", receipt["crops_sha256"]))
        c1_scene = next(row for row in crops["scenes"] if row["id"] == c1_item["id"] and row["status"] == "ok")
        bands = {}
        for band in ASSETS:
            old = c1_scene["assets"][band]
            first = verified(c1 / old["path"], old["sha256"])
            new = _obtain_crop(signed, item, band, polygon, root, checksum(geometry))
            second = verified(root / new["path"], new["sha256"])
            bands[band] = compare(first, second) | {"c1_sha256": old["sha256"], "pc_sha256": new["sha256"]}
        comparisons.append({"pivot_id": pivot, "group": group, "pivots_sha256": checksum(geometry),
                            "c1_batch_sha256": checksum(c1_month / "batch.json"), "bands": bands})
    matched = all(row["different_dn"] == 0 for pair in comparisons for row in pair["bands"].values())
    result = {"safe": product, "baseline": BASELINE, "tile": TILE, "matches": matched,
              "product_calibration": item["aquaclima:calibration"], "comparisons": comparisons}
    if pc_product is not None:
        result.update(pc_safe=pc_product, same_safe=pc_product == product,
                      comparison_scope="Mesmo evento, edição distinta. Comparação diagnóstica sem autorização de equivalência.")
    _save(http, root / "bridge.json", result)
    if pc_product is None and not matched:
        raise ValueError("Janelas coincidentes divergem. A recuperação fica suspensa para auditoria radiométrica.")
    return result


def additional_bridge(offline: bool) -> dict:
    root = OUTPUT / "bridge-additional"
    attempts = {"2023-12-15": "S2B_MSIL2A_20231215T132229_N0510_R038_T23KKA_20231215T142236.SAFE",
                "2024-01-29": "S2A_MSIL2A_20240129T132231_N0510_R038_T23KKA_20240129T165650.SAFE",
                "2024-07-02": "S2B_MSIL2A_20240702T132239_N0510_R038_T23KKA_20240702T153322.SAFE",
                "2024-07-12": "S2B_MSIL2A_20240712T132239_N0510_R038_T23KKA_20240712T152221.SAFE"}
    group = BRIDGE_GROUPS[0]
    proof = {}
    with _data_lock(root), HttpClient(ledger=root / "acquisition.jsonl", max_downloads=0 if offline else 240,
                                    max_transfer_bytes=30_000_000, attempts=2) as http:
        for label, product in attempts.items():
            day = date.fromisoformat(label)
            pivots = DATA / "sentinel" / group / f"{day.year}-12-31/pivots.geojson"
            destination = root / "catalogs" / f"{label}.json"
            previous = OUTPUT / "bridge-s2b-dec2023"
            if label == "2023-12-15" and not destination.exists() and (previous / "catalog.json").is_file():
                prior = [event for event in read_ledger(previous / "acquisition.jsonl") if event.get("path") == "catalog.json"][-1]
                write_atomic(destination, verified(previous / "catalog.json", prior["sha256"]).read_bytes())
                http.record_file(destination, source=prior["source"])
            catalog = search_pc(http, pivots, root, start=day, end=day, output_path=destination)
            contents = [item["properties"]["s2:product_uri"] for item in _read(catalog)["candidates"]]
            proof[label] = {"c1": product, "pc": contents, "catalog_sha256": checksum(catalog), "same_safe": product in contents}
            _save(http, root / "candidates.json", {"attempts": proof})
            if product in contents:
                return audit_bridge(http, PlanetaryHttp(http), catalog, root, product=product, month=label[:7], groups=(group,))
        # One separately generated product has the key of the 2023 C1 acquisition.
        fallback = next((item for item in proof["2023-12-15"]["pc"] if item.startswith("S2B_MSIL2A_20231215T132229_N0510_R038_T23KKA_")), None)
        if fallback:
            return audit_bridge(http, PlanetaryHttp(http), root / "catalogs/2023-12-15.json", root,
                                product=attempts["2023-12-15"], pc_product=fallback, month="2023-12", groups=(group,))
    raise ValueError("Nenhum SAFE comparável nas datas adicionais. Consulte o inventário de produtos por provedor.")


def corrected_edition_comparison() -> dict:
    """Quantify physical effects on the same ANA geometry after each SAFE calibration."""
    root = OUTPUT / "bridge-additional"
    audit_path = root / "bridge.json"
    proof = _read(audit_path)
    comparison, = proof["comparisons"]
    c1 = DATA / "sentinel" / comparison["group"] / "2023-12-31"
    month = c1 / "batches/2023-12"
    batch = _read(verified(month / "batch.json", comparison["c1_batch_sha256"]))
    pivots = verified(c1 / "pivots.geojson", comparison["pivots_sha256"])
    [(pivot, polygon)] = read_pivots(pivots)
    selected = _read(verified(month / "selected.json", batch["selected_sha256"]))
    original, = [item for item in selected["selected"] if item["properties"]["s2:product_uri"] == proof["safe"]]
    original_rasters, = [row for row in _read(verified(month / "crops.json", batch["crops_sha256"]))["scenes"] if row["id"] == original["id"]]
    c1_proofs = _read(verified(month / "radiometry.json", batch["radiometry_sha256"]))["products"]
    c1_radiometry, = [value for value in c1_proofs if value["scene_id"] == original["id"]]
    verified(c1 / c1_radiometry["xml_path"], c1_radiometry["xml_sha256"])
    catalog_record = _read(root / "candidates.json")["attempts"]["2023-12-15"]
    catalog = _read(verified(root / "catalogs/2023-12-15.json", catalog_record["catalog_sha256"]))
    source, = [item for item in catalog["candidates"] if item["properties"]["s2:product_uri"] == proof["pc_safe"]]
    with _data_lock(root), HttpClient(ledger=root / "acquisition.jsonl", max_downloads=0) as http:
        _require(http, audit_path)
        signed = PlanetaryHttp(http)
        item = normalize_pc_item(signed, source, root)
        pc_radiometry = item["aquaclima:calibration"]
        crops = {band: _obtain_crop(signed, item, band, polygon, root, checksum(pivots)) for band in ASSETS}
        revised_rasters = {"status": "ok", "assets": crops}
        for band in ASSETS:
            if (crops[band]["sha256"] != comparison["bands"][band]["pc_sha256"]
                    or original_rasters["assets"][band]["sha256"] != comparison["bands"][band]["c1_sha256"]):
                raise ValueError("Janelas divergentes da comparação digital registrada")
        with (_scene_arrays(original_rasters, c1, c1_radiometry["calibration"]["special_values"]["SATURATED"]) as (a_datasets, a_arrays),
              _scene_arrays(revised_rasters, root, pc_radiometry["special_values"]["SATURATED"]) as (b_datasets, b_arrays)):
            earlier = _pivot_grid(polygon, a_datasets, a_arrays)
            later = _pivot_grid(polygon, b_datasets, b_arrays)
            same_scl = np.array_equal(a_arrays["scl"], b_arrays["scl"])
        if (any(earlier[key] != later[key] for key in ("crs", "transform", "grid_shape"))
                or not np.array_equal(earlier["inside"], later["inside"])):
            raise ValueError("A comparação física exige a mesma grade e máscara geométrica")
        common = earlier["joint"] & later["joint"]
        if not common.any():
            raise ValueError("Sem pixels válidos para a comparação corrigida")
        pixels = int(earlier["inside"].sum())
        variables = {}
        for name in ("red", "nir", "swir16", "ndvi", "ndmi"):
            a, b = (grid[name][common].astype(float) for grid in (earlier, later))
            delta = b - a
            variables[name] = {"median_c1": float(np.median(a)), "median_pc": float(np.median(b)),
                               "difference_of_medians_pc_minus_c1": float(np.median(b) - np.median(a)),
                               "delta_median": float(np.median(delta)), "delta_mean_abs": float(np.mean(abs(delta))),
                               "delta_p10_p90": np.quantile(delta, [.10, .90]).tolist()}
        report = {"contract": "aqua4-same-event-edition-impact-v1", "pivot_id": pivot,
                  "utc_acquisition": original["properties"]["datetime"], "acquisition_key": acquisition_key(original),
                  "bridge_sha256": checksum(audit_path), "pivots_sha256": checksum(pivots),
                  "products": [{"provider": "Earth Search C1", "sha256_xml": c1_radiometry["xml_sha256"],
                                "generation": original["properties"]["s2:generation_time"], **c1_radiometry["calibration"]},
                               {"generation": source["properties"]["s2:generation_time"], **pc_radiometry}],
                  "comparison_grid": {"crs": earlier["crs"].to_string(), "affine": list(earlier["transform"])[:6],
                                      "shape": earlier["grid_shape"], "pixels_in_pivot": pixels, "pixel_size_m": 20},
                  "same_native_scl_raster": same_scl, "joint_valid_each_edition": [int(grid["joint"].sum()) for grid in (earlier, later)],
                  "joint_valid_both": int(common.sum()), "joint_valid_pct_both": int(common.sum()) / pixels * 100,
                  "mask_different_pixels": int((earlier["joint"] ^ later["joint"]).sum()), "physical_variables": variables,
                  "basis": "Mesma aquisição, dois SAFEs com momentos de geração distintos. Aplicada a calibração BOA de cada SAFE. "
                           "A data e o PB comuns não identificam a mesma edição. Os metadados não isolam a etapa interna que originou a diferença."}
        _save(http, root / "corrected-impact.json", report)
    return report


def process_group(http: HttpClient, signed: PlanetaryHttp, destination: Path, geometry: Path, root: Path,
                  catalog: Path, month: str, native: list[dict], *, offline: bool) -> dict:
    paths = {kind: destination / f"{kind}.{ext}" for kind, ext in (("plan", "json"), ("selected", "json"),
            ("crops", "json"), ("indices", "csv"), ("batch", "json"), ("screening_exclusions", "json"))}
    if paths["batch"].exists():
        _require(http, paths["batch"])
        saved = _read(paths["batch"])
        if saved["status"] == "complete":
            for kind, record in saved["files"].items():
                _require(http, verified(paths[kind], record))
            if saved["catalog_sha256"] != checksum(catalog) or saved["pivots_sha256"] != checksum(geometry):
                raise ValueError("O lote existente pertence a outro inventário")
            manifest = _read(paths["crops"])
            for item in _read(paths["plan"])["candidates"]:
                calibration = item["aquaclima:calibration"]
                _require(http, verified(root / calibration["xml_path"], calibration["xml_sha256"]))
            for scene in manifest["scenes"]:
                for asset in scene["assets"].values():
                    _require(http, verified(root / asset["path"], asset["sha256"]))
            if offline:
                replay = process_indices(geometry, paths["crops"], root, min_valid_fraction=LIMIT,
                                         output_path=destination / "reproduced/indices.csv", expected_collection=PC_COLLECTION,
                                         saturation_by_scene=saved["saturation_by_scene"])
                verified(replay, saved["indices_sha256"])
            return saved
    if offline:
        raise ValueError("Lote incompleto para reprodução offline")

    normalized, exclusions = [], []
    for record in native:
        try:
            normalized.append(normalize(http, signed, record, root))
        except (KeyError, TypeError, ValueError) as error:
            exclusions.append({"item": record["id"], "reason": "invalid_radiometry_or_asset_metadata", "detail": str(error)})
    _save(http, paths["screening_exclusions"], {"exclusions": exclusions, "catalog_sha256": checksum(catalog)})
    parameters = {"pivots_sha256": checksum(geometry), "tile": TILE, "baseline": BASELINE}
    _save(http, paths["plan"], {"collection": PC_COLLECTION, "parameters": parameters,
                               "request": _read(catalog)["request"], "candidate_count": len(normalized), "candidates": normalized})
    if month == "2022-07" and destination.name == "sao-marcos-grupo-02":
        _reuse_windows(http, root, PRIOR_PILOT, checksum(geometry), normalized)
    screen_pc(signed, geometry, paths["plan"], root, output_path=paths["selected"],
              max_scenes=MAX_SCENES, min_valid_fraction=LIMIT)
    acquire_pc_crops(signed, geometry, paths["selected"], root, manifest_path=paths["crops"])
    selection, crop = _read(paths["selected"]), _read(paths["crops"])
    saturation = {scene["id"]: scene["radiometric_calibration"]["special_values"]["SATURATED"] for scene in crop["scenes"]}
    process_indices(geometry, paths["crops"], root, min_valid_fraction=LIMIT, output_path=paths["indices"],
                    expected_collection=PC_COLLECTION, saturation_by_scene=saturation)
    http.record_file(paths["indices"], source="AquaClima 2.0 · recuperação 2022")
    complete = selection["screening_complete"] and crop["state"] == "complete"
    result = {"month": month, "status": "complete" if complete else "partial", "query_complete": True,
              "pivots_sha256": checksum(geometry), "catalog_candidate_count": len(native), "catalog_sha256": checksum(catalog),
              "selected_scene_ids": selection["selected_ids"], "data_root": "../..",
              "indices_path": paths["indices"].relative_to(root).as_posix(), "indices_sha256": checksum(paths["indices"]),
              "saturation_by_scene": saturation, "files": {name: checksum(path) for name, path in paths.items() if name != "batch"}}
    _save(http, paths["batch"], result)
    return result


def process_month(month: str, targets: list[str], catalog: Path, groups: dict, bridge_sha: str,
                  cache: PublicRangeCache, *, offline: bool) -> dict:
    root = OUTPUT / month
    with _data_lock(root), HttpClient(ledger=root / "acquisition.jsonl", range_cache=cache,
                                     max_downloads=0 if offline else 4000, max_transfer_bytes=250_000_000,
                                     max_storage_bytes=300_000_000, attempts=3) as http:
        signed = PlanetaryHttp(http)
        items = _read(catalog)["candidates"]
        plan = {"month": month, "catalog_sha256": checksum(catalog), "bridge_sha256": bridge_sha,
                "targets": targets, "tile": TILE, "baseline": BASELINE, "min_valid_fraction": LIMIT, "max_scenes": MAX_SCENES}
        if (root / "policy.json").exists() and _read(root / "policy.json") != plan:
            raise ValueError("Política mensal divergente do checkpoint")
        _save(http, root / "policy.json", plan)
        positions = {}
        for pivot in targets:
            group = groups[pivot]
            geometry = verified(GROUPS / group["path"], group["sha256"])
            [(pid, polygon)] = read_pivots(geometry)
            if pid != pivot:
                raise ValueError("O grupo de recuperação deve corresponder a um único pivô lacunar")
            native = candidates(items, polygon)
            destination = root / "groups" / group["id"]
            receipt = destination / "batch.json"
            try:
                batch = process_group(http, signed, destination, geometry, root, catalog, month, native, offline=offline)
                table = build_dataset(geometry, [receipt], None, [month], destination / ("reproduced" if offline else "curated"))
                if offline:
                    for name, path in table.items():
                        verified(path, checksum(destination / "curated" / f"{name}.csv"))
                monthly = pd.read_csv(table["monthly"], dtype={"pivot_id": str}).iloc[0]
                reason = ("accepted" if monthly["monthly_status"] == "ok" else
                          "no_candidate_in_scope" if not native else "no_eligible_observation")
                positions[pivot] = {"status": batch["status"], "reason": reason,
                                    "candidate_products": [item["properties"]["s2:product_uri"] for item in native],
                                    "batch_sha256": checksum(receipt), "monthly_sha256": checksum(table["monthly"]),
                                    "group": group["id"], "accepted": int(monthly["n_accepted_scenes"])}
            except AcquisitionError as error:
                positions[pivot] = {"status": "pending_retry", "reason": str(error), "group": group["id"]}
            finally:
                _save(http, root / ("offline-report.json" if offline else "report.json"), plan | {"positions": positions})
    return positions


def consolidate(frame: pd.DataFrame, baseline: dict, months: list[str], catalogs: dict, audit_sha: str) -> dict:
    frame = frame.set_index(["pivot_id", "month"])
    if not frame.index.is_unique:
        raise ValueError("Chaves pivô–mês duplicadas na base histórica")
    receipts, positions = [], []
    for month in months:
        report_path = OUTPUT / month / "report.json"
        if not report_path.exists():
            continue
        report = _read(report_path)
        if report["catalog_sha256"] != checksum(catalogs[month]) or report["bridge_sha256"] != audit_sha:
            raise ValueError("O relatório mensal não pertence à auditoria ativa")
        receipts.append({"month": month, "sha256": checksum(report_path)})
        for pivot, entry in report["positions"].items():
            positions.append({"month": month, "pivot_id": pivot} | entry)
            if entry["status"] != "complete" or entry["reason"] != "accepted":
                continue
            key = (pivot, month)
            if frame.at[key, "monthly_status"] == "ok":
                raise ValueError(f"A recuperação tentou substituir a observação {key}")
            group = OUTPUT / month / "groups" / entry["group"]
            verified(group / "batch.json", entry["batch_sha256"])
            table = pd.read_csv(verified(group / "curated/monthly.csv", entry["monthly_sha256"]), dtype={"pivot_id": str})
            if len(table) != 1 or (table.iloc[0]["pivot_id"], table.iloc[0]["month"]) != key:
                raise ValueError("Geometria ou mês divergente na agregação")
            for column in SPECTRAL[2:]:
                frame.at[key, column] = table.iloc[0][column]
            frame.at[key, "acquisition_state"] = "complete"
            frame.at[key, "spectral_protocol"] = "cycle04_pc_t23kka_pb0510_gap_recovery"
    frame = frame.reset_index()
    totals = _facts(frame)
    coverage = {key: {str(value): _facts(rows) for value, rows in frame.groupby(key)}
                for key in ("year", "month", "pivot_id", "chirps_cell_id")}
    with _data_lock(HISTORY):
        data = _write_csv(HISTORY / "monthly.csv", frame)
        result = baseline | {"edition": "cycle04-2022-gap-recovery-v1", "base_monthly_sha256": baseline["monthly"]["sha256"],
                             "totals": totals, "coverage": coverage, "bridge_sha256": audit_sha,
                             "recovery_receipts": receipts, "recovery_positions": positions,
                             "monthly": {"sha256": checksum(data), "bytes": data.stat().st_size}}
        write_json(HISTORY / "manifest.json", result)
    return totals


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--month", action="append")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--bridge-only", action="store_true")
    parser.add_argument("--additional-bridge", action="store_true", help="Valida um SAFE Sentinel-2B em outro recorte, sem alterar a ponte principal")
    parser.add_argument("--corrected-editions", action="store_true", help="Mede o impacto radiométrico no cache, sem rede")
    args = parser.parse_args()
    if args.corrected_editions:
        result = corrected_edition_comparison()
        print(json.dumps({name: result["physical_variables"][name] for name in ("ndvi", "ndmi")}))
        return 0
    if args.additional_bridge:
        result = additional_bridge(args.offline)
        differences = sum(band["different_dn"] for row in result["comparisons"] for band in row["bands"].values())
        print(f"Ponte adicional: {result['safe']}; {differences} DN distintos")
        return 0
    baseline, probe = _read(BASE / "manifest.json"), _read(INVENTORY / "report.json")
    history = verified(BASE / "monthly.csv", probe["c1"]["source_sha256"])
    verified(history, baseline["monthly"]["sha256"])
    frame = pd.read_csv(history, dtype={"pivot_id": str, "query_complete": "boolean"})
    months = [month for month, row in probe["pc"].items() if row["potential_new_pivot_months_pb0510"]]
    targets = args.month or months
    if not set(targets) <= set(months) or len(targets) != len(set(targets)):
        parser.error("Use meses únicos com lacunas potenciais e produtos auditáveis")
    catalogs = {month: verified(INVENTORY / "catalogs" / f"{month}.json", probe["pc"][month]["catalog_sha256"]) for month in months}
    groups = {pivot: group for group in _read(GROUPS / "manifest.json")["groups"] for pivot in group["pivot_ids"]}
    cache = PublicRangeCache(192 * 1024**2)
    started = datetime.now(UTC).isoformat()
    audit_root = OUTPUT / "bridge"
    errors = {}
    with _data_lock(OUTPUT), HttpClient(ledger=audit_root / "acquisition.jsonl", max_downloads=0 if args.offline else 300,
                                        max_transfer_bytes=35_000_000, range_cache=cache) as http:
        guard = patch("requests.Session.request", side_effect=AssertionError("HTTP proibido na reprodução offline"))
        if args.offline:
            guard.start()
        try:
            audit_bridge(http, PlanetaryHttp(http), catalogs["2022-03"], audit_root)
            audit_sha = checksum(audit_root / "bridge.json")
            if args.bridge_only:
                print(f"Auditoria {audit_sha}")
                return 0
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                jobs = {pool.submit(process_month, month, probe["pc"][month]["potential_new_pivot_months_pb0510"],
                                    catalogs[month], groups, audit_sha, cache, offline=args.offline): month for month in targets}
                for job in as_completed(jobs):
                    month = jobs[job]
                    try:
                        results = job.result()
                        failures = sum(row["status"] != "complete" for row in results.values())
                        if failures:
                            errors[month] = f"{failures} lotes incompletos"
                    except (AcquisitionError, BudgetError, OSError, ValueError) as error:
                        errors[month] = str(error)
                    print(f"{month}: {errors.get(month, 'lotes verificados')}", flush=True)
                    if not args.offline:
                        consolidate(frame, baseline, months, catalogs, audit_sha)
            requests = [event for path in OUTPUT.glob("*/acquisition.jsonl") for event in read_ledger(path) if event["event"] == "http"]
            summary = {"started_at": started, "ended_at": datetime.now(UTC).isoformat(), "months": targets, "errors": errors,
                       "offline": args.offline, "cumulative_requests": len(requests), "cumulative_bytes": sum(e["bytes"] for e in requests)}
            write_json(OUTPUT / ("offline-run.json" if args.offline else "run.json"), summary)
            return int(bool(errors))
        finally:
            if args.offline:
                guard.stop()


if __name__ == "__main__":
    raise SystemExit(main())
