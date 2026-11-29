"""Resume São Marcos groups with checkpoints and bounded provider concurrency."""

import argparse
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from aquaclima.expansion import run, shared_scene_catalog
from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.storage.http import PublicRangeCache, checksum, write_atomic, write_json


ROOT = Path("data/aquaclima-2")
TERRITORY = ROOT / "territory/sao-marcos-v1"
SENTINEL = ROOT / "sentinel"
THROUGH = date(2025, 12, 31)
ANCHORS = SENTINEL / "paracatu-5/2025-12-31"
MATCHED_SCENES = {"2025-07": "S2C_T23KKA_20250702T132518_L2A", "2025-11": "S2B_T23KKA_20251114T132456_L2A"}


def _archive_first_run(root: Path) -> None:
    source = root / "curated"
    if not (source / "summary.json").exists():
        return
    summary = json.loads((source / "summary.json").read_bytes())
    archive = root / "checkpoints" / checksum(source / "summary.json")
    for name in ("observations", "attempts", "monthly"):
        record = summary["files"][name]
        path = source / f"{name}.csv"
        if checksum(path) != record["sha256"]:
            raise ValueError(f"O checkpoint diverge da tabela {path}")
        destination = archive / path.name
        if destination.exists():
            if checksum(destination) != record["sha256"]:
                raise ValueError(f"A tabela arquivada diverge do checkpoint {destination}")
        else:
            write_atomic(destination, path.read_bytes())
    archived_summary = archive / "summary.json"
    if archived_summary.exists():
        if checksum(archived_summary) != archive.name:
            raise ValueError(f"O sumário arquivado diverge do checkpoint {archived_summary}")
    else:
        write_atomic(archived_summary, (source / "summary.json").read_bytes())


def main() -> int:
    logging.basicConfig(level=logging.WARNING)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(10, 20, 30), required=True)
    parser.add_argument("--mode", choices=("common-date", "annual"), required=True)
    parser.add_argument("--year", type=int, choices=range(2022, 2027), default=2025)
    parser.add_argument("--through", type=date.fromisoformat, help="Data de corte explícita do recorte experimental de 2026")
    parser.add_argument("--month", action="append", help="Mês YYYY-MM. No modo anual, o padrão inclui todos.")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3, 4), default=2)
    parser.add_argument("--group", action="append", help="ID inteiro do plano. Por padrão, executa todos os grupos.")
    parser.add_argument("--shared-month", choices=MATCHED_SCENES, default="2025-07")
    parser.add_argument("--offline", action="store_true", help="Recalcula os lotes e confere os CSVs existentes")
    parser.add_argument("--observatory", action="store_true", help="Atualização de 2026 em um acervo separado do Ciclo 03")
    args = parser.parse_args()
    if args.mode == "common-date" and (args.month or args.year != 2025):
        parser.error("O recorte de cena comum tem datas fixas em 2025")
    experimental = args.year == 2026
    if experimental and (args.through is None or args.through.year != 2026 or not args.month):
        parser.error("O recorte experimental exige --through em 2026 e meses explícitos")
    if experimental and not args.offline and args.through > date.today():
        parser.error("Informe uma data de corte já alcançada")
    if not experimental and args.through is not None:
        parser.error("--through se aplica ao recorte experimental de 2026")
    if args.observatory and (not experimental or args.mode != "annual" or args.through.month > 11
                             or set(args.month) & {"2026-07", "2026-10", "2026-12"}):
        parser.error("O observatório de 2026 reutiliza julho e outubro e deixa dezembro reservado")
    through = args.through or date(args.year, 12, 31)
    historical = args.year < 2025
    folder = TERRITORY / f"groups-{args.size}"
    plan = json.loads((folder / "manifest.json").read_bytes())
    if plan["size"] != args.size:
        raise ValueError("Tamanho do plano diverge da etapa executada")
    eligible = [group for group in plan["groups"] if not ((historical or experimental) and group["historic_cache_identity_retained"])]
    selected_ids = set(args.group or [item["id"] for item in eligible])
    groups = [group for group in eligible if group["id"] in selected_ids]
    if len(groups) != len(selected_ids):
        parser.error("Grupo fora do recorte. As âncoras fora de 2025 usam um acervo independente.")
    shared = args.shared_month
    catalog = ANCHORS / "batches" / shared / "catalog.json"
    common = shared_scene_catalog(catalog, MATCHED_SCENES[shared], ANCHORS / "acquisition.jsonl") if args.mode == "common-date" else None
    targets = [shared] if common else sorted(set(args.month or ()))
    calendar = [f"{args.year}-{m:02d}" for m in range(1, through.month + 1)]
    if not set(targets) <= set(calendar):
        parser.error("Há meses fora do ano selecionado")
    start = time.perf_counter()
    result = {"mode": args.mode, "cohort_size": args.size, "targets": targets or calendar,
              "scene": common[1] if common else None, "planned_groups": sorted(selected_ids), "groups": {}}
    suffix = "-" + "-".join(sorted(group.rsplit("-", 1)[-1] for group in selected_ids)) if args.group else ""
    prefix = "common-" if shared == "2025-07" else f"common-{shared}-"
    if historical:
        suffix = f"-{args.year}" + suffix
    if experimental:
        suffix = f"-{through.isoformat()}" + suffix
    if common and shared != "2025-07":
        suffix = f"-{shared}" + suffix
    if args.month:
        suffix += "-meses-" + "-".join(month[-2:] for month in targets)
    if args.offline:
        suffix += "-offline"
    work_root = ROOT / "cycle04" if args.observatory else ROOT
    note = work_root / "runs" / f"{args.mode}-{args.size}{suffix}.json"
    if not note.exists():
        write_json(note, result)
    range_cache = None if args.offline else PublicRangeCache(256 * 1024**2)

    def process(group: dict) -> tuple[str, dict]:
        group_id = group["id"]
        pivots = folder / group["path"]
        if (not pivots.resolve().is_relative_to(folder.resolve()) or checksum(pivots) != group["sha256"]
                or set(group["pivot_ids"]) != {pid for pid, _ in read_pivots(pivots)}):
            raise ValueError(f"Arquivo inválido para {group_id}")
        previous = ANCHORS if group["historic_cache_identity_retained"] else SENTINEL / group_id / through.isoformat()
        if args.observatory:
            output = work_root / "observatory" / group_id / through.isoformat()
        else:
            output = SENTINEL / f"{prefix}{group_id}" / THROUGH.isoformat() if common else previous
        if not common and group["historic_cache_identity_retained"] and not args.offline:
            report = json.loads((previous / "reproduced/summary.json").read_bytes())
            if report["pivots_sha256"] != group["sha256"] or any(m["state"] != "complete" for m in report["monthly"].values()):
                raise ValueError("Verifique os lotes de referência via --offline antes de iniciar a expansão")
            execution = {"offline": True, "errors": {}, "http_requests": 0, "http_payload_bytes": 0}
        else:
            if not common and not args.offline:
                _archive_first_run(output)
            common_assets = () if historical or experimental else (SENTINEL / f"common-{group_id}" / THROUGH.isoformat(),
                                                    SENTINEL / f"common-2025-11-{group_id}" / THROUGH.isoformat())
            report = run(output, pivots, year=args.year, through=through, targets=targets, shared_scene=common,
                         asset_reuse=(previous,) if common else common_assets, offline=args.offline, range_cache=range_cache,
                         experimental_pb513=experimental)
            execution = report["execution"]
        return group_id, {"root": output.as_posix(), "pivots": group["pivot_ids"],
                          "accepted_observations": report["accepted_observations"], "slots_observed": report["observed_pivot_months"],
                          "month_states": {m: v["state"] for m, v in report["monthly"].items()},
                          "files": report["files"], "resources": report["resources"], "execution": execution}

    with ThreadPoolExecutor(max_workers=1 if args.offline else args.workers) as pool:
        tasks = {pool.submit(process, group): group for group in groups}
        for task in as_completed(tasks):
            try:
                group_id, outcome = task.result()
            except (OSError, ValueError, KeyError, RuntimeError) as error:
                group_id, outcome = tasks[task]["id"], {"error": str(error)}
            result["groups"][group_id] = outcome
            result["elapsed_seconds"] = round(time.perf_counter() - start, 3)
            write_json(note, result)
            print(f"{group_id}: {outcome.get('accepted_observations', 'erro')} observações aceitas", flush=True)
    print(note)
    return int(any("error" in item or item["execution"]["errors"] for item in result["groups"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
