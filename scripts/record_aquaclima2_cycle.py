"""Write compact, portable receipts from the completed AquaClima 2.0 runs."""

import argparse
import json
from pathlib import Path

from aquaclima.storage.http import checksum, read_ledger, write_json


ROOT = Path("data/aquaclima-2")
CLIMATE = Path("data/aquaclima-2.0")
OUT = Path("docs/evidencias/aquaclima-2")


def read(path: Path) -> dict:
    return json.loads(path.read_bytes())


def acquisition(root: Path) -> dict:
    ledger = read_ledger(root / "acquisition.jsonl")
    requests = [event for event in ledger if event["event"] == "http"]
    files = {event["path"]: event for event in ledger if event["event"] == "file"}
    for name, value in files.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or path.stat().st_size != value["bytes"] or checksum(path) != value["sha256"]:
            raise ValueError(f"Cache divergente: {name}")
    return {"requests": len(requests), "bytes": sum(event["bytes"] for event in requests),
            "errors": sum(bool(event.get("error")) for event in requests), "verified_files": len(files)}


def orbital_group(root: Path) -> dict:
    current = read(root / "curated/summary.json")
    reproduced = read(root / "reproduced/summary.json")
    if reproduced["execution"]["http_requests"] != 0 or current["files"] != reproduced["files"]:
        raise ValueError("As tabelas de origem e as da reprodução offline divergem")
    return {key: current[key] for key in ("pivots_sha256", "policy_sha256", "pivot_count", "accepted_observations", "attempts", "pivot_months",
        "observed_pivot_months", "files", "attempt_statuses")} | {"cache": acquisition(root), "offline_match": True,
        "monthly": {m: {k: entry[k] for k in ("state", "observed_pivots", "selected_scenes", "batch_sha256") if k in entry}
                    for m, entry in current["monthly"].items()}}


def verified_model(directory: Path) -> dict:
    result = read(directory / "report.json")
    for name, filename in (("parameters", "parameters.json"), ("metrics", "common_month_metrics.csv"),
                           ("predictions", "predictions.csv")):
        path = directory / filename
        record = result["files"][name]
        if path.stat().st_size != record["bytes"] or checksum(path) != record["sha256"]:
            raise ValueError(f"Saída do modelo diverge do inventário: {path}")
    return result | {"parameters": read(directory / "parameters.json")}


def cycle_one() -> None:
    stages = {}
    for name in ("annual-10", "common-date-30", "common-date-30-2025-11"):
        run = read(ROOT / "runs" / f"{name}.json")
        stages[name] = {"scene": run["scene"], "groups": {key: orbital_group(Path(entry["root"]))
                                                          for key, entry in run["groups"].items()}}
    stages["guadalupe-10"] = orbital_group(ROOT / "sentinel/guadalupe-10/2024-12-31")
    stages["experimental-2026"] = orbital_group(ROOT / "sentinel/paracatu-pb513/2026-11-26")
    climate = {name: acquisition(CLIMATE / subpath) for name, subpath in
               [("CHIRPS-2025-complement", "chirps/2025"), ("CHIRPS-2026-final", "chirps/2026"),
                ("POWER-T2M", "temperature/power-2022-2025")]}
    write_json(OUT / "ciclo01-aquisicao.json", {"status": "offline_replayed", "orbit": stages, "climate": climate})
    models = {name: verified_model(ROOT / "models" / name) for name in ("development-2024", "evaluation-2025", "evaluation-2026")}
    write_json(OUT / "ciclo01-modelos.json", models)
    write_json(OUT / "ciclo01-orbital.json", read(ROOT / "orbital/manifest.json"))
    write_json(OUT / "ciclo01-temperatura.json", read(CLIMATE / "temperature/power-2022-2025/manifest.json"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle", type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    if args.cycle == 1:
        cycle_one()
    else:
        models = {str(year): verified_model(ROOT / "models" / f"temperature-{year}") for year in (2024, 2025)}
        write_json(OUT / "ciclo02-temperatura.json", models)
        transfers = {str(size): verified_model(ROOT / "models" / f"spatial-transfer-{size}") for size in (10, 20, 30)
                     if (ROOT / "models" / f"spatial-transfer-{size}/report.json").is_file()}
        if transfers:
            write_json(OUT / "ciclo02-transferencia.json", transfers)
        acquisitions = {}
        for case in ("annual-20", "annual-30-meses-07"):
            receipt = ROOT / "runs" / f"{case}-offline.json"
            if not receipt.is_file():
                continue
            report = read(receipt)
            if set(report["groups"]) != set(report["planned_groups"]):
                raise ValueError(f"Reprodução parcial da coorte {case}")
            groups = {key: orbital_group(Path(entry["root"])) for key, entry in report["groups"].items()}
            acquisitions[case] = {"groups": groups, "targets": report["targets"], "offline_seconds": report["elapsed_seconds"],
                                  "receipt_sha256": checksum(receipt)}
        if acquisitions:
            write_json(OUT / "ciclo02-aquisicao.json", acquisitions)
    print(f"Comprovantes científicos do ciclo {args.cycle} gravados.")


if __name__ == "__main__":
    main()
