"""Inventory the three frozen studies without opening rasters or reapplying quality rules."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from aquaclima.storage.http import write_json

OBSERVATION_FIELDS = ("pivot_id", "date", "scene_id", "month", "status", "processing_baseline")
MONTHLY_FIELDS = ("pivot_id", "month", "monthly_status", "batch_status", "query_complete", "n_accepted_scenes")
PILOT_EXPOSURE = Path("docs/evidencias/aquaclima-2/piloto-2025-exposicao.json")
FROZEN_MANIFESTS = {
    Path("web/data/manifest.json"): "69fb2f8083daaf2cc8bcb4b062bb922d36b40ea849468b778d3397aae1ae49b8",
    Path("docs/evidencias/guadalupe-pi/manifest.json"): "a1b1a28075a3aa148fcb6f392865d3291d44e5e23bc090a69f544c4c1d563e82",
    PILOT_EXPOSURE: "25ad0f8c4308a7ec5855de3dcd8fd1b7c318bb726af3ecf293a8bb0dc40c9264",
}


def _read_file(root: Path, path: Path, expected: dict | None = None) -> tuple[bytes, dict]:
    content = path.read_bytes()
    identity = {"path": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}
    if expected and any(identity[key] != expected[key] for key in ("sha256", "bytes")):
        raise ValueError(f"SHA-256 ou tamanho divergente do manifesto para {identity['path']}")
    return content, identity


def _manifest_file(root: Path, base: Path, entry: dict) -> tuple[bytes, dict]:
    path = (base / entry["path"]).resolve()
    if not path.is_relative_to(base):
        raise ValueError(f"Caminho fora do diretório do manifesto: {entry['path']}")
    return _read_file(root, path, entry)


def _frozen_manifest(root: Path, path: Path) -> tuple[dict, dict]:
    content, identity = _read_file(root, root / path)
    if identity["sha256"] != FROZEN_MANIFESTS[path]:
        raise ValueError(f"SHA-256 divergente do manifesto congelado: {path}")
    return json.loads(content), identity


def _csv_rows(content: bytes, fields: tuple[str, ...]) -> list[dict]:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8"), newline=""), strict=True)
    headers = reader.fieldnames or []
    if not set(fields).issubset(headers) or len(headers) != len(set(headers)):
        raise ValueError(f"Campos exigidos no CSV: {', '.join(fields)}")
    rows = []
    for row in reader:
        if None in row or any(row[field] is None for field in fields):
            raise ValueError(f"Linha CSV malformada: {reader.line_num}")
        rows.append({field: row[field] for field in fields})
    return rows


def _pivot_ids(content: bytes) -> set[str]:
    features = json.loads(content)["features"]
    ids = [str(feature["properties"]["pivot_id"]) for feature in features]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError("Identificadores de pivô ausentes ou duplicados")
    return set(ids)


def _study_coverage(region: str, study: str, pivot_ids: set[str], months: list[str], observations: list[dict], monthly: list[dict]) -> dict:
    expected_slots = {(pivot, month) for pivot in pivot_ids for month in months}
    by_slot = defaultdict(list)
    observation_keys = set()
    for row in observations:
        key = row["pivot_id"], row["date"], row["scene_id"]
        slot = row["pivot_id"], row["month"]
        day = date.fromisoformat(row["date"]).isoformat()
        if (row["status"] != "ok" or slot not in expected_slots or not row["scene_id"].strip()
                or day != row["date"] or day[:7] != row["month"] or key in observation_keys):
            raise ValueError(f"Observação aceita inválida ou duplicada em {study}: {key}")
        observation_keys.add(key)
        by_slot[slot].append(row)

    result_slots = []
    seen_slots = set()
    for row in sorted(monthly, key=lambda row: (row["month"], row["pivot_id"])):
        slot = row["pivot_id"], row["month"]
        accepted = by_slot.get(slot, [])
        count = int(row["n_accepted_scenes"])
        if (slot in seen_slots or slot not in expected_slots or count != len(accepted)
                or (row["monthly_status"] == "ok") != bool(count)):
            raise ValueError(f"Cobertura mensal inconsistente em {study}: {slot}")
        if row["query_complete"] not in {None, True, False}:
            raise ValueError(f"Estado da consulta inválido em {study}: {slot}")
        if row["monthly_status"] == "not_queried" and row["query_complete"] is not False:
            raise ValueError(f"Consulta contraditória em {study}: {slot}")
        seen_slots.add(slot)
        result_slots.append(row | {"n_accepted_scenes": count, "accepted_dates": sorted({x["date"] for x in accepted})})
    if seen_slots != expected_slots:
        raise ValueError(f"Grade incompleta em {study}: {sorted(expected_slots - seen_slots)}")

    covered = Counter(row["pivot_id"] for row in result_slots if row["n_accepted_scenes"])
    statuses = Counter(row["monthly_status"] for row in result_slots)
    covered_months = sorted({row["month"] for row in result_slots if row["n_accepted_scenes"]})
    return {
        "study_id": study,
        "region_id": region,
        "period": [months[0], months[-1]],
        "pivot_count": len(pivot_ids),
        "accepted_observations": len(observation_keys),
        "distinct_dates": len({row["date"] for row in observations}),
        "distinct_scene_ids": len({row["scene_id"] for row in observations}),
        "calendar_pivot_months": len(expected_slots),
        "observed_pivot_months": sum(covered.values()),
        "observed_pivot_month_fraction": sum(covered.values()) / len(expected_slots),
        "observed_calendar_months": covered_months,
        "calendar_months_without_observations": sorted(set(months) - set(covered_months)),
        "monthly_status_counts": dict(sorted(statuses.items())),
        "covered_months_per_pivot": {pivot: covered[pivot] for pivot in sorted(pivot_ids)},
        "pivot_months": result_slots,
        "observations": sorted(observations, key=lambda row: (row["date"], row["scene_id"], row["pivot_id"])),
    }


def _monthly_rows(content: bytes) -> list[dict]:
    rows = _csv_rows(content, MONTHLY_FIELDS)
    for row in rows:
        complete = row["query_complete"].lower()
        if complete not in {"true", "false"}:
            raise ValueError("query_complete deve ser um booleano explícito no CSV mensal")
        row["query_complete"] = complete == "true"
    return rows


def _historical_study(root: Path, region: str, study: str, months: list[str], manifest_path: Path) -> dict:
    manifest, manifest_source = _frozen_manifest(root, manifest_path)
    files = manifest["files"]
    if region == "guadalupe-pi":
        paths = {"observations": "curated/v1/observations.csv", "monthly": "curated/v1/monthly.csv", "pivots": "pivots.geojson"}
        files = {name: files[path] | {"path": path} for name, path in paths.items()}
    sources = {"manifest": manifest_source}
    payloads = {}
    for name in ("observations", "monthly", "pivots"):
        payloads[name], sources[name] = _manifest_file(root, root / manifest_path.parent, files[name])
    report = _study_coverage(region, study, _pivot_ids(payloads["pivots"]), months,
                             _csv_rows(payloads["observations"], OBSERVATION_FIELDS), _monthly_rows(payloads["monthly"]))
    return report | {"sources": sources}


def _pilot_study(root: Path, pivot_ids: set[str], original: Path | None) -> dict:
    exposure, source = _frozen_manifest(root, PILOT_EXPOSURE)
    requested = exposure["requested_months"]
    observations = exposure["observations"]
    original_identity = exposure["source_csv"]
    if original is not None:
        content = original.read_bytes()
        if (len(content) != original_identity["bytes"]
                or hashlib.sha256(content).hexdigest() != original_identity["sha256"]):
            raise ValueError("CSV original do piloto diverge do hash ou tamanho congelado")
        if _csv_rows(content, OBSERVATION_FIELDS) != observations:
            raise ValueError("O registro de exposição diverge do CSV original do piloto")

    months = [f"2025-{month:02d}" for month in range(1, 13)]
    observed_slots = Counter((row["pivot_id"], row["month"]) for row in observations)
    if not observed_slots or not set(requested) <= set(months) or any(month not in requested for _, month in observed_slots):
        raise ValueError("O registro de exposição tem meses fora da janela do piloto")
    monthly = []
    for month in months:
        in_scope = month in requested
        for pivot in sorted(pivot_ids):
            count = observed_slots[pivot, month]
            monthly_status = "no_accepted_observation" if in_scope else "not_queried"
            monthly.append({
                "pivot_id": pivot, "month": month, "n_accepted_scenes": count,
                "monthly_status": "ok" if count else monthly_status,
                "batch_status": "pilot_scope" if in_scope else "not_queried",
                "query_complete": None if in_scope else False,
            })
    report = _study_coverage("paracatu-mg", exposure["study_id"], pivot_ids, months, observations, monthly)
    return report | {
        "sources": {"exposure_manifest": source, "original_pilot_csv": original_identity},
        "prior_exposure": {
            "dates": sorted({row["date"] for row in observations}),
            "affected_months_for_monthly_evaluation": sorted({row["month"] for row in observations}),
            "rule": "A exposição conhecida inclui as chaves deste piloto. Agregações dos meses listados podem incorporar cenas examinadas. A ausência de uma chave no inventário documentado não certifica avaliação cega.",
        },
        "requested_months": requested,
    }


def generate_coverage_report(root: Path, pilot_csv: Path | None = None) -> dict:
    """Read the published manifests and inventory coverage on their original calendars."""
    root = root.resolve()
    main = _historical_study(root, "paracatu-mg", "2022_2024_recovery_v1",
        [f"{year}-{month:02d}" for year in range(2022, 2025) for month in range(1, 13)], Path("web/data/manifest.json"))
    guadalupe = _historical_study(root, "guadalupe-pi", "2023_2024_exploratory_v1",
        [f"{year}-{month:02d}" for year in (2023, 2024) for month in range(1, 13) if (year, month) != (2024, 12)],
        Path("docs/evidencias/guadalupe-pi/manifest.json"))
    pilot = _pilot_study(root, set(main["covered_months_per_pivot"]), pilot_csv)
    studies = [main, guadalupe, pilot]
    return {
        "contract_version": "1.0.0",
        "observation_unit": "Um par pivô–cena aceito no respectivo estudo original.",
        "coverage_unit": "Um pivô-mês é observado quando ao menos uma cena foi aceita. O denominador inclui lacunas do calendário declarado de cada recorte.",
        "accepted_observations_across_studies": sum(study["accepted_observations"] for study in studies),
        "studies": studies,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=Path("build/aquaclima-2/cobertura-v1.json"))
    parser.add_argument("--verify-pilot-csv", type=Path)
    args = parser.parse_args()
    report = generate_coverage_report(args.repo_root, args.verify_pilot_csv)
    output = args.repo_root / args.output
    if output.exists():
        if json.loads(output.read_bytes()) != report:
            parser.error(f"O destino já contém outro resultado: {output}")
    else:
        write_json(output, report)
    print(output)


if __name__ == "__main__":
    main()
