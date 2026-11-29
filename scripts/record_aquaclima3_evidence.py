"""Freeze compact, checksummed acquisition and modeling evidence for Cycle 03."""

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd
from shapely.geometry import shape

from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.reporting.cohort_series import curated, read_json, verified_file
from aquaclima.storage.http import checksum, read_ledger, write_atomic, write_json


ROOT = Path("data/aquaclima-2")
EVIDENCE = Path("docs/evidencias/aquaclima-2/ciclo03")
CATALOG_CUTOFF = "2026-11-26"


def state(receipt: dict) -> dict:
    root = Path(receipt["root"])
    summary = root / "curated/summary.json"
    if checksum(summary) != receipt["summary_sha256"]:
        raise ValueError(f"Lote mudou desde a consolidação: {root}")
    record = read_json(summary)
    for name in ("observations", "attempts", "monthly"):
        verified_file(summary.parent / f"{name}.csv", record["files"][name])
    by_month = {month: {key: value[key] for key in ("state", "catalog_candidates", "selected_scenes", "processing_baselines",
                "radiometry_exclusions", "observed_pivots", "batch_sha256") if key in value}
                for month, value in record["monthly"].items()}
    return {"group": receipt["group"], "year": receipt["year"], "summary_sha256": receipt["summary_sha256"],
            "monthly_sha256": receipt["monthly_sha256"], "states": Counter(receipt["states"].values()),
            "attempt_statuses": record["attempt_statuses"], "months": by_month, "resources": record["resources"]}


def availability(cohorts: dict) -> dict | None:
    root = ROOT / "sentinel/sao-marcos-ciclo03-2026-catalogo" / CATALOG_CUTOFF
    if not (root / "curated/summary.json").is_file():
        return None
    report = read_json(root / "curated/summary.json")
    if not report["execution"]["catalog_only"] or report["accepted_observations"]:
        raise ValueError("A disponibilidade de 2026 deve vir de uma consulta exclusiva ao catálogo")
    pivots = read_pivots(root / "pivots.geojson")
    months = {}
    for month, batch in report["monthly"].items():
        if batch["state"] != "catalog_only":
            months[month] = {"state": batch["state"]}
            continue
        path = root / "batches" / month / "catalog.json"
        if checksum(path) != batch["catalog_sha256"]:
            raise ValueError(f"Catálogo divergente em {month}")
        catalog = read_json(path)
        if not catalog["query_complete"] or any(x["properties"]["datetime"][:10] > CATALOG_CUTOFF for x in catalog["candidates"]):
            raise ValueError(f"Consulta de 2026 incompleta ou fora do corte em {month}")
        counts = Counter()
        for item in catalog["candidates"]:
            footprint = shape(item["geometry"])
            counts.update(pivot for pivot, geometry in pivots if footprint.intersection(geometry).area > 0)
        months[month] = {"state": "catalogued", "month_complete": month != CATALOG_CUTOFF[:7], "candidates": catalog["candidate_count"],
                         "catalog_sha256": checksum(path), "potential_overlap_by_cohort": {
                             size: sum(counts[pivot] > 0 for pivot in cohort["coverage"]["pivot_id"]) for size, cohort in cohorts.items()},
                         "processing_baselines": Counter(x["properties"].get("s2:processing_baseline", "undeclared") for x in catalog["candidates"])}
    return {"through": CATALOG_CUTOFF, "scope": "footprint overlap only", "new_observations": 0, "months": months, "resources": report["resources"]}


def experimental_windows() -> dict | None:
    stage_20 = ROOT / f"runs/annual-20-{CATALOG_CUTOFF}-meses-07-10.json"
    stage_30 = ROOT / f"runs/annual-30-{CATALOG_CUTOFF}-17-18-19-20-21-22-23-24-25-26-meses-07-10.json"
    if not stage_20.is_file():
        return None
    months = ("2026-07", "2026-10")
    pivots, resources, receipts = [], Counter(), []
    original = ROOT / "sentinel/paracatu-pb513" / CATALOG_CUTOFF
    sources = [(original, "preserved_cycle02")]
    for receipt in (stage_20, stage_30):
        if not receipt.is_file():
            continue
        results = read_json(receipt)
        if results["targets"] != list(months):
            raise ValueError("O recibo experimental pertence a outro recorte")
        sources.extend((Path(group["root"]), "cycle03_expansion") for group in results["groups"].values()
                       if "error" not in group and all(group["month_states"][month] == "complete" for month in months))
    for root, origin in sources:
        summary, proof = curated(root)
        columns = ["pivot_id", "month", "monthly_status", "n_accepted_scenes", "ndvi_median", "ndmi_median", "valid_pixel_pct_min", "batch_manifest_sha256"]
        path = verified_file(root / "curated/monthly.csv", summary["files"]["monthly"])
        rows = pd.read_csv(path, dtype={"pivot_id": str, "month": str}, usecols=columns)
        selected = rows.loc[rows["month"].isin(months)].assign(origin=origin)
        pivots.append(selected)
        receipts.append({"root": root.as_posix(), "sha256": checksum(proof), "origin": origin,
                         "baselines": {month: summary["monthly"][month]["processing_baselines"] for month in months}})
        if origin == "cycle03_expansion":
            resources.update(summary["resources"])
    joined = pd.concat(pivots, ignore_index=True).sort_values(["month", "pivot_id"])
    if joined.duplicated(["pivot_id", "month"]).any():
        raise ValueError("Recibos experimentais com posições duplicadas")
    path = EVIDENCE / "posicoes-experimentais-2026.csv"
    write_atomic(path, joined.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    stats = {month: {} for month in months}
    for (month, origin), frame in joined.groupby(["month", "origin"]):
        stats[month][origin] = {"processed": len(frame), "observed": int(frame["monthly_status"].eq("ok").sum()),
                                "pairs": int(frame["n_accepted_scenes"].sum())}
    return {"through": CATALOG_CUTOFF, "targets": list(months), "pivot_count": int(joined["pivot_id"].nunique()),
            "scope": "two closed months with spectral observations, distinct from 2026 full calendar catalogue", "counts": stats,
            "source_receipts": receipts, "resources": resources, "file": {"bytes": path.stat().st_size, "sha256": checksum(path)}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-size", type=int, choices=(10, 20, 30), required=True)
    args = parser.parse_args()
    inventories = {}
    files = {
        "diagnostico-climatico.json": ROOT / "models/cycle03-climate-diagnostics/report.json",
        "sensibilidade-chuva.csv": ROOT / "models/cycle03-climate-diagnostics/development_stress_test.csv",
        "sensibilidade-residuos.json": ROOT / "models/cycle03-residual-sensitivity/report.json",
        "orbital.json": ROOT / "orbital/cycle03/manifest.json",
        "temperatura.json": Path("data/aquaclima-2.0/temperature/power-2022-2025-extremes/manifest.json"),
        "modelos.json": ROOT / f"models/cycle03-development-{args.model_size}/report.json",
        "catalogo-pc-2022.json": ROOT / "pc-2022-probe/proof.json",
    }
    pc = ROOT / "pc-2022-probe/ana-12910/report.json"
    if pc.is_file():
        files["radiometria-pc-12910.json"] = pc
    replay = ROOT / "models" / f"cycle03-replay-2025-{args.model_size}" / "report.json"
    if replay.is_file():
        files["reavaliacao-2025.json"] = replay
    wider_probe = ROOT / "pc-2022-probe/cohort-30/report.json"
    if wider_probe.is_file():
        files["lacunas-2022.json"] = wider_probe
    for size in (20, 30):
        models = ROOT / "models"
        files.update({f"suporte-climatico-{size}.json": models / f"cycle03-climate-support-{size}.json",
                      f"elastic-net-{size}.json": models / f"cycle03-elastic-net-{size}/report.json",
                      f"residuos-{size}.json": models / f"cycle03-expanded-residuals-{size}/report.json"})
        folder = models / f"cycle03-expanded-residuals-{size}"
        if (folder / "report.json").is_file():
            report = read_json(folder / "report.json")
            for name, record in report["files"].items():
                files[f"{Path(name).stem}-{size}{Path(name).suffix}"] = verified_file(folder / name, record)
    for prefix, directory in (("modelos", "development"), ("reavaliacao-2025", "replay-2025")):
        files[f"{prefix}-30.json"] = ROOT / "models" / f"cycle03-{directory}-30/report.json"
    issued = ROOT / "models/cycle03-prospective-2026-12"
    if (issued / "report.json").is_file():
        report = read_json(issued / "report.json")
        files["referencia-prospectiva-2026-12.json"] = issued / "report.json"
        files["estimativas-prospectivas-2026-12.csv"] = verified_file(issued / "predictions.csv", report["predictions"])
    for name, source in files.items():
        if source.is_file():
            write_atomic(EVIDENCE / name, source.read_bytes())
    reports = {}
    for size in (10, 20, 30):
        location = ROOT / f"consolidated/history-{size}"
        report = read_json(location / "manifest.json")
        verified_file(location / "monthly.csv", report["monthly"])
        reports[str(size)] = {key: report[key] for key in ("plan_sha256", "rainfall_sha256", "baseline_monthly_sha256", "totals", "coverage", "monthly")}
        for receipt in report["receipts"]:
            key = (receipt["group"], receipt["year"])
            if key not in inventories:
                inventories[key] = state(receipt)
            elif inventories[key]["summary_sha256"] != receipt["summary_sha256"]:
                raise ValueError(f"O mesmo lote diverge entre coortes: {key}")
    model = read_json(files["modelos.json"])
    if model["monthly_sha256"] != reports[str(args.model_size)]["monthly"]["sha256"]:
        raise ValueError("Relatório dos modelos diverge da consolidação")
    write_json(EVIDENCE / "cobertura.json", reports)
    write_json(EVIDENCE / "aquisicao.json", sorted(inventories.values(), key=lambda row: (row["year"], row["group"])))
    readiness = availability(reports)
    if readiness is not None:
        write_json(EVIDENCE / "disponibilidade-2026.json", readiness)
    processed = experimental_windows()
    if processed is not None:
        write_json(EVIDENCE / "recortes-processados-2026.json", processed)
    write_json(EVIDENCE / "manifest.json", {p.name: {"sha256": checksum(p), "bytes": p.stat().st_size} for p in sorted(EVIDENCE.iterdir())
                                           if p.is_file() and p.name != "manifest.json"})
    http = Counter()
    for record in inventories.values():
        if record["year"] < 2025:
            http.update({key: record["resources"][key] for key in ("http_requests", "http_payload_bytes")})
    print(f"{len(inventories)} lotes grupo-ano com resumo verificado. HTTP histórico acumulado: {dict(http)}")
    if pc.is_file():
        events = [row for row in read_ledger(pc.parent / "acquisition.jsonl") if row["event"] == "http"]
        print(f"Piloto Planetary Computer: {len(events)} requisições, {sum(row['bytes'] for row in events)} B")


if __name__ == "__main__":
    main()
