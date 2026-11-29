"""Independent, checkpointed Sentinel-2 C1 cohorts for AquaClima 2.0."""

from __future__ import annotations

import argparse
import calendar
import json
import logging
import re
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from shapely.geometry import shape

from aquaclima.cli import _data_lock
from aquaclima.features.historical import _csv, build_dataset
from aquaclima.features.integration import month_range
from aquaclima.ingestion.sentinel import (
    ASSETS, COLLECTION, STAC_ROOT, _asset_band, _cache_json, _cached_crop, _crop_path,
    acquire_crops, read_pivots, screen_scenes, search_scenes,
)
from aquaclima.processing.indices import process_indices
from aquaclima.regions.pilot import product_radiometry
from aquaclima.storage.http import AcquisitionError, BudgetError, HttpClient, PublicRangeCache, checksum, read_ledger, write_atomic, write_json


LOGGER = logging.getLogger(__name__)
SOURCE = "AquaClima 2.0 Sentinel-2 C1"
POLICY = {
    "version": 1,
    "collection": COLLECTION,
    "max_catalog_scenes_per_month": 6,
    "max_scenes_per_month": 2,
    "max_cloud_pct": 100,
    "min_valid_fraction": 0.70,
    "ranking": "distinct dates; footprint coverage then scene cloud; local SCL ranking of calibrated shortlist",
    "parameters": "original joint valid-pixel and NDVI/NDMI processing; per-product XML/STAC calibration check",
}


def _read(path: Path) -> dict:
    return json.loads(path.read_bytes())


def _save(http: HttpClient, path: Path, document: dict) -> None:
    if not (http.is_verified(path, source=SOURCE) and _read(path) == document):
        _cache_json(http, path, document, SOURCE)


def _require(http: HttpClient, path: Path) -> None:
    if not http.is_verified(path):
        raise ValueError(f"Arquivo de lote fora do inventário ou com checksum divergente: {path}")


def _reuse_metadata(http: HttpClient, root: Path, previous: Path, relative: Path) -> None:
    destination = root / relative
    source = (previous / relative).resolve()
    if destination.exists() or not source.is_relative_to(previous.resolve()) or not source.is_file():
        return
    records = [e for e in read_ledger(previous / "acquisition.jsonl") if e.get("path") == relative.as_posix()]
    if records and records[-1]["sha256"] == checksum(source):
        content = source.read_bytes()
        http.ensure_storage(len(content))
        write_atomic(destination, content)
        http.record_file(destination, source=records[-1]["source"])


def _reuse_windows(http: HttpClient, root: Path, previous: Path, pivots_hash: str, items: list[dict]) -> None:
    inventory = {record["path"]: record for record in read_ledger(previous / "acquisition.jsonl") if record["event"] == "file"}
    for item in items:
        for band in ASSETS:
            source = _crop_path(previous, pivots_hash, item["id"], band)
            target = _crop_path(root, pivots_hash, item["id"], band)
            if target.exists() or not source.resolve().is_relative_to(previous.resolve()):
                continue
            metadata = _cached_crop(source, item, band)
            if metadata is None:
                continue
            if inventory:
                # The file ledger and sidecar must agree before the crop is reused.
                old = inventory.get(source.relative_to(previous).as_posix(), {})
                if old.get("sha256") != metadata["sha256"] or old.get("bytes") != metadata["bytes"]:
                    continue
            data = source.read_bytes()
            http.ensure_storage(len(data))
            write_atomic(target, data)
            http.record_file(target, source=metadata["url"])
            _cache_json(http, target.with_suffix(".json"), metadata | {"cache_reuse": "identical pivot inventory and asset metadata"}, metadata["url"])


def shared_scene_catalog(path: Path, scene_id: str, ledger: Path) -> tuple[dict, dict]:
    """Read one pinned item from an already acquired, ledger-verified C1 catalog."""
    relative = path.resolve().relative_to(ledger.parent.resolve()).as_posix()
    records = [record for record in read_ledger(ledger) if record["event"] == "file" and record["path"] == relative]
    if not records or records[-1]["source"] != f"{STAC_ROOT}/search" or checksum(path) != records[-1]["sha256"]:
        raise ValueError("O catálogo de cenas compartilhadas diverge do inventário de aquisição")
    catalog = _read(path)
    items = [item for item in catalog["candidates"] if item["id"] == scene_id]
    if (catalog["collection"] != COLLECTION or catalog["query_complete"] is not True or len(items) != 1
            or items[0]["collection"] != COLLECTION):
        raise ValueError("Cena compartilhada não é única em um catálogo C1 completo")
    return items[0], {"catalog_sha256": checksum(path), "scene_id": scene_id,
                      "date": items[0]["properties"]["datetime"][:10]}


def _shared_catalog(http: HttpClient, pivots: Path, root: Path, item: dict, identity: dict) -> Path:
    path = root / "batches" / identity["date"][:7] / "catalog.json"
    if path.exists():
        _require(http, path)
        if _read(path).get("shared_scene") != identity:
            raise ValueError("Catálogo local pertence a outra cena compartilhada")
        return path
    footprint = shape(item["geometry"])
    if not footprint.is_valid or any(not footprint.covers(geometry) for _, geometry in read_pivots(pivots)):
        raise ValueError("Cena compartilhada não cobre todas as geometrias do grupo")
    _save(http, path, {"source": f"{STAC_ROOT}/search", "collection": COLLECTION, "request": {"ids": [item["id"]]},
                      "parameters": {"pivots_sha256": checksum(pivots)}, "candidate_count": 1, "candidates": [item],
                      "selected": [item], "selected_ids": [item["id"]], "query_complete": True,
                      "shared_scene": identity})
    return path


def _catalog(http: HttpClient, pivots: Path, root: Path, month: str, through: date) -> Path:
    year, number = map(int, month.split("-"))
    first = date(year, number, 1)
    last = min(through, date(year, number, calendar.monthrange(year, number)[1]))
    return search_scenes(http, pivots, root, start=first, end=last,
                         max_cloud=POLICY["max_cloud_pct"], max_scenes=POLICY["max_catalog_scenes_per_month"],
                         plan_path=root / "batches" / month / "catalog.json", allow_empty=True)


def _process_month(http: HttpClient, pivots: Path, root: Path, catalog: Path, reuse: tuple[Path, ...], *,
                   experimental_pb513: bool = False) -> None:
    directory = catalog.parent
    month = directory.name
    batch_path = directory / "batch.json"
    if batch_path.exists():
        _require(http, batch_path)
        if _read(batch_path)["status"] == "complete":
            _verify_month(http, root, pivots, batch_path)
            return

    document = _read(catalog)
    calibrations, exclusions, items = [], [], []
    for item in document["selected"]:
        try:
            for band in ASSETS:
                _asset_band(item, band)
            if re.fullmatch(r"[A-Za-z0-9_-]+", item["id"]):
                for previous in reuse:
                    _reuse_metadata(http, root, previous, Path("radiometry") / f"{item['id']}.xml")
            calibrations.append(product_radiometry(http, item, root, experimental_pb513=experimental_pb513))
            items.append(item)
        except (KeyError, TypeError, ValueError) as error:
            exclusions.append({"id": item["id"], "reason": "invalid_radiometry_or_asset_metadata", "detail": str(error)})
    radiometry = directory / "radiometry.json"
    _save(http, radiometry, {"catalog_sha256": checksum(catalog), "products": calibrations, "exclusions": exclusions})
    shortlist = directory / "shortlist.json"
    _save(http, shortlist, {"collection": COLLECTION, "source": document["source"], "request": document["request"],
        "parameters": document["parameters"], "candidate_count": len(items), "candidates": items,
        "catalog_candidates": document["candidate_count"], "catalog_sha256": checksum(catalog),
        "radiometry_sha256": checksum(radiometry)})
    pivot_hash = checksum(pivots)
    for source in reuse:
        _reuse_windows(http, root, source, pivot_hash, items)
    minimum = POLICY["min_valid_fraction"]
    selected = screen_scenes(http, pivots, shortlist, root, output_path=directory / "selected.json",
                             max_scenes=POLICY["max_scenes_per_month"], min_valid_fraction=minimum)
    crops = acquire_crops(http, pivots, selected, root, manifest_path=directory / "crops.json")
    saturation = {p["scene_id"]: p["calibration"]["special_values"]["SATURATED"] for p in calibrations} if experimental_pb513 else None
    indices = process_indices(pivots, crops, root, min_valid_fraction=minimum, output_path=directory / "indices.csv",
                              saturation_by_scene=saturation)
    selection = _read(selected)
    complete = selection["screening_complete"] and _read(crops)["state"] == "complete"
    batch = {"schema_version": 1, "month": month, "status": "complete" if complete else "partial",
             "query_complete": True, "screening_complete": selection["screening_complete"],
             "data_root": "../..", "pivots_sha256": pivot_hash,
             "catalog_candidate_count": document["candidate_count"], "selected_scene_ids": selection["selected_ids"],
             "min_valid_fraction": minimum}
    if experimental_pb513:
        batch["saturation_by_scene"] = saturation
    http.record_file(indices, source=SOURCE)
    for path in (catalog, shortlist, radiometry, selected, crops, indices):
        _require(http, path)
        batch[f"{path.stem}_path"] = path.relative_to(root).as_posix()
        batch[f"{path.stem}_sha256"] = checksum(path)
    _save(http, batch_path, batch)


def _verify_month(http: HttpClient, root: Path, pivots: Path, batch_path: Path, *, output: Path | None = None) -> None:
    _require(http, batch_path)
    batch = _read(batch_path)
    for name in ("catalog", "shortlist", "radiometry", "selected", "crops", "indices"):
        path = (root / batch[f"{name}_path"]).resolve()
        if not path.is_relative_to(root) or not path.is_file() or checksum(path) != batch[f"{name}_sha256"]:
            raise ValueError(f"Artefato incompatível no lote: {name} de {batch_path.parent.name}")
        _require(http, path)
    if batch["pivots_sha256"] != checksum(pivots):
        raise ValueError(f"Inventário incompatível no lote {batch_path.parent.name}")
    for product in _read(root / batch["radiometry_path"])["products"]:
        path = (root / product["xml_path"]).resolve()
        if not path.is_relative_to(root / "radiometry") or not path.is_file() or checksum(path) != product["xml_sha256"]:
            raise ValueError(f"XML radiométrico incompatível: {product['scene_id']}")
        _require(http, path)
    crops = root / batch["crops_path"]
    for scene in _read(crops)["scenes"]:
        for asset in scene["assets"].values():
            if asset["status"] == "ok":
                path = (root / asset["path"]).resolve()
                if not path.is_relative_to(root) or not path.is_file() or checksum(path) != asset["sha256"]:
                    raise ValueError("Recorte ausente, adulterado ou fora da raiz do experimento")
                _require(http, path)
    if output is not None:
        computed = process_indices(pivots, crops, root, min_valid_fraction=batch["min_valid_fraction"], output_path=output,
                                   saturation_by_scene=batch.get("saturation_by_scene"))
        if checksum(computed) != batch["indices_sha256"]:
            raise ValueError(f"Índices recomputados divergem no lote {batch_path.parent.name}")


def _summary(root: Path, pivots: Path, months: list[str], output: Path, precipitation: Path | None,
             http: HttpClient, *, legacy_monthly: bool = False) -> dict:
    batches = []
    coverage = {}
    for month in months:
        directory = root / "batches" / month
        catalog, batch = directory / "catalog.json", directory / "batch.json"
        entry = {"state": "not_queried"}
        if catalog.exists():
            _require(http, catalog)
            doc = _read(catalog)
            entry = {"state": "catalog_only", "catalog_candidates": doc["candidate_count"],
                     "shortlisted_scenes": doc["selected_ids"], "catalog_sha256": checksum(catalog)}
        if batch.exists():
            _verify_month(http, root, pivots, batch)
            info = _read(batch)
            calibration = _read(directory / "radiometry.json")
            entry.update(state=info["status"], selected_scenes=info["selected_scene_ids"],
                         processing_baselines={p["scene_id"]: p["processing_baseline"] for p in calibration["products"]},
                         radiometry_exclusions=calibration["exclusions"], batch_sha256=checksum(batch))
            batches.append(batch)
        coverage[month] = entry
    paths = build_dataset(pivots, batches, precipitation, months, output)
    observations = pd.read_csv(paths["observations"], dtype={"pivot_id": str})
    attempts = pd.read_csv(paths["attempts"])
    monthly = pd.read_csv(paths["monthly"], dtype=str, keep_default_na=False)
    for month, rows in monthly.groupby("month"):
        coverage[month]["observed_pivots"] = int(rows["monthly_status"].eq("ok").sum())
    # Keep the legacy scientific status vocabulary and add the catalog state.
    if not legacy_monthly:
        monthly["acquisition_stage"] = monthly["month"].map({month: entry["state"] for month, entry in coverage.items()})
        _csv(paths["monthly"], monthly)
    requests = [entry for entry in read_ledger(http.ledger) if entry["event"] == "http"]
    climates = {"sha256": checksum(precipitation)} if precipitation is not None else None
    return {"pivots_sha256": checksum(pivots), "policy_sha256": checksum(root / "policy.json"),
            "pivot_count": len(read_pivots(pivots)), "accepted_observations": len(observations),
            "accepted_scenes": int(observations["scene_id"].nunique()), "attempts": len(attempts),
            "pivot_months": len(monthly), "observed_pivot_months": int(monthly["monthly_status"].eq("ok").sum()),
            "monthly": coverage, "precipitation_input": climates,
            "precipitation_pivot_months": int(monthly["precip_status"].eq("ok").sum()),
            "attempt_statuses": attempts["status"].value_counts().to_dict(),
            "resources": {"http_requests": len(requests), "http_payload_bytes": sum(e["bytes"] for e in requests),
                          "http_errors": sum(bool(e.get("error")) for e in requests),
                          "reused_window_count": sum(key.startswith("raw/sentinel/windows/") and key.endswith(".json")
                              and http.is_verified(root / key) and _read(root / key).get("cache_reuse") is not None
                              for key in http.files)},
            "files": {name: {"sha256": checksum(path), "bytes": path.stat().st_size} for name, path in paths.items()}}


def run(root: Path, pivots: Path, *, year: int, through: date, targets: list[str] | None = None,
        catalog_only: bool = False, offline: bool = False, reuse: Path | None = None,
        precipitation: Path | None = None, consolidate_only: bool = False,
        shared_scene: tuple[dict, dict] | None = None, extra_reuse: tuple[Path, ...] = (),
        asset_reuse: tuple[Path, ...] = (), experimental_pb513: bool = False,
        range_cache: PublicRangeCache | None = None) -> dict:
    """Reuse assets independently of a catalog's scene-selection protocol."""
    if year not in range(2022, 2027) or through.year != year or sum((offline, catalog_only, consolidate_only)) > 1:
        raise ValueError("Ano de estudo, data-limite ou modo incompatível")
    months = month_range(date(year, 1, 1), through)
    targets = sorted(set(targets)) if targets else months
    if not set(targets) <= set(months):
        raise ValueError("Mês solicitado fora do calendário declarado")
    read_pivots(pivots)
    root = root.resolve()
    policy = POLICY | {"year": year, "through": through.isoformat(), "pivots_sha256": checksum(pivots)}
    if experimental_pb513:
        if year != 2026:
            raise ValueError("O protocolo experimental PB 05.13 está isolado no experimento 2026")
        policy |= {"saturation_mask": "SAFE/XML; 32767 for PB05.13, 65535 for legacy baselines"}
    if shared_scene is not None:
        _, identity = shared_scene
        if not date(year, 1, 1) <= date.fromisoformat(identity["date"]) <= through or targets != [identity["date"][:7]]:
            raise ValueError("O mês do processamento deve corresponder ao mês da cena compartilhada")
        policy |= {"shared_scene": identity}
    reuse_roots = asset_reuse + extra_reuse + ((reuse,) if reuse is not None else ())
    reference, snapshot = root / "policy.json", root / "pivots.geojson"
    errors = {}
    with _data_lock(root), HttpClient(ledger=root / "acquisition.jsonl", max_transfer_bytes=350_000_000,
                                       max_storage_bytes=450_000_000, max_downloads=3000, attempts=3, range_cache=range_cache) as http:
        if reference.exists() and _read(reference) != policy:
            raise ValueError("A política existente pertence a outro experimento")
        if snapshot.exists() and checksum(snapshot) != policy["pivots_sha256"]:
            raise ValueError("A geometria arquivada diverge do inventário do experimento")
        if offline or consolidate_only:
            _require(http, reference)
            _require(http, snapshot)
            curated = root / "curated" / "summary.json"
            legacy = False
            if offline:
                paths = [curated, *(curated.parent / f"{name}.csv" for name in ("observations", "attempts", "monthly"))]
                # Early v1 runs completed before the curated files were ledgered.
                legacy = not any(path.relative_to(root).as_posix() in http.files for path in paths)
                if legacy and "acquisition_stage" in pd.read_csv(paths[-1], nrows=0).columns:
                    raise ValueError("Tabelas recentes sem inventário de integridade")
                if not legacy:
                    for path in paths:
                        _require(http, path)
                original = _read(curated)
                for path in paths[1:]:
                    if checksum(path) != original["files"][path.stem]["sha256"]:
                        raise ValueError(f"Tabela consolidada divergente: {path.stem}")
            output = root / ("reproduced" if offline else "consolidated")
            with patch("requests.Session.request", side_effect=AssertionError("HTTP proibido na reprodução offline")):
                for month in months:
                    batch = root / "batches" / month / "batch.json"
                    if batch.exists():
                        _verify_month(http, root, snapshot, batch, output=output / "indices" / f"{month}.csv")
                summary = _summary(root, snapshot, months, output, precipitation, http, legacy_monthly=legacy)
                if offline and summary["files"] != original["files"]:
                    raise ValueError("As tabelas reproduzidas divergem do último inventário consolidado")
                if legacy:
                    summary["legacy_tables_verified_by_recomputation"] = True
        else:
            if not snapshot.exists():
                write_atomic(snapshot, pivots.read_bytes())
            http.record_file(snapshot, source=SOURCE)
            _save(http, reference, policy)
            for month in targets:
                print(f"Sentinel-2 C1 {month}", flush=True)
                try:
                    if shared_scene is None:
                        for previous in extra_reuse:
                            _reuse_metadata(http, root, previous, Path("batches") / month / "catalog.json")
                    catalog = (_shared_catalog(http, snapshot, root, *shared_scene) if shared_scene else
                               _catalog(http, snapshot, root, month, through))
                    if not catalog_only:
                        _process_month(http, snapshot, root, catalog, reuse_roots, experimental_pb513=experimental_pb513)
                        if _read(catalog.parent / "batch.json")["status"] != "complete":
                            errors[month] = "Lote parcial, consulte os checkpoints de triagem e recortes"
                except BudgetError as error:
                    errors[month] = str(error)
                    break
                except AcquisitionError as error:
                    errors[month] = str(error)
                    LOGGER.warning("Lote %s recuperável: %s", month, error)
            summary = _summary(root, snapshot, months, root / "curated", precipitation, http)
        summary["execution"] = {"offline": offline, "catalog_only": catalog_only, "errors": errors,
                                "http_requests": http.downloads, "http_payload_bytes": http.transferred}
        if range_cache is not None:
            summary["execution"].update(cog_cache_hits=http.range_cache_hits, cog_cache_bytes=http.range_cache_bytes)
        if consolidate_only:
            summary["execution"]["consolidate_only"] = True
        if offline or consolidate_only:
            write_json(output / "summary.json", summary)
        else:
            for name in summary["files"]:
                http.record_file(root / "curated" / f"{name}.csv", source=SOURCE)
            _save(http, root / "curated" / "summary.json", summary)
        return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", required=True, help="Identidade de diretório da coorte")
    parser.add_argument("--pivots", type=Path, required=True)
    parser.add_argument("--through", type=date.fromisoformat, required=True)
    parser.add_argument("--month", action="append", dest="months", help="YYYY-MM; repetível; padrão: todos até --through")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--catalog-only", action="store_true")
    modes.add_argument("--offline", action="store_true")
    modes.add_argument("--consolidate-only", action="store_true", help="Recomputa lotes locais em consolidated/, sem rede")
    parser.add_argument("--no-reuse", action="store_true")
    parser.add_argument("--reuse-experiment", type=Path, help="Raiz de outro experimento com a mesma geometria e calendário")
    parser.add_argument("--experimental-pb513", action="store_true", help="Valida PB 05.13 e mascara o DN SAFE declarado em 2026")
    parser.add_argument("--precipitation", type=Path, help="Tabela precipitação do mesmo calendário e coorte")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.cohort):
        parser.error("--cohort deve conter apenas letras minúsculas, dígitos e hífens internos")
    root = Path("data/aquaclima-2/sentinel") / args.cohort / args.through.isoformat()
    if not root.resolve().is_relative_to(Path.cwd() / "data/aquaclima-2/sentinel"):
        parser.error("Raiz de saída fora do namespace AquaClima 2.0")
    previous = args.reuse_experiment
    if previous and (not previous.resolve().is_relative_to(Path.cwd() / "data/aquaclima-2/sentinel") or not previous.is_dir()):
        parser.error("A raiz do cache deve pertencer a um experimento existente do AquaClima 2.0")
    result = run(root, args.pivots, year=args.through.year, through=args.through, targets=args.months,
                 catalog_only=args.catalog_only, offline=args.offline, consolidate_only=args.consolidate_only,
                 reuse=None if args.no_reuse else Path("data"),
                 precipitation=args.precipitation, extra_reuse=(previous,) if previous else (),
                 experimental_pb513=args.experimental_pb513)
    print(json.dumps({key: result[key] for key in ("pivot_count", "accepted_observations", "observed_pivot_months", "execution")},
                     ensure_ascii=False, indent=2))
    return int(bool(result["execution"]["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
