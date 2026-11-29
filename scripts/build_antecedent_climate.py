"""Reproduce monthly rainfall and antecedent features from verified local CHIRPS rasters."""

import argparse
import json
from pathlib import Path

import pandas as pd

from aquaclima.features.antecedent_precipitation import (
    KEYS,
    MONTHLY_CHIRPS_FEATURES,
    PRECIP_FEATURE_PROTOCOL,
    antecedent_precipitation,
)
from aquaclima.features.integration import month_range, read_pivots
from aquaclima.ingestion.chirps import PRODUCT, extract_precip
from aquaclima.storage.http import checksum, write_atomic, write_json


DEFAULT_MANIFESTS = (
    (Path("data"), Path("data/history/chirps.json")),
    (Path("data"), Path("data/raw/chirps/manifest.json")),
    (Path("data/aquaclima-2.0/chirps/2025"), Path("data/aquaclima-2.0/chirps/2025/manifest.json")),
)


def evidence(path: Path) -> dict:
    return {"path": path.as_posix(), "bytes": path.stat().st_size, "sha256": checksum(path)}


def coverage(table: pd.DataFrame) -> dict:
    return {"pivot_months": len(table), "pivots": table["pivot_id"].nunique(),
            "native_cells": table["chirps_cell_id"].nunique(),
            "lag2_available": int(table[MONTHLY_CHIRPS_FEATURES[0]].notna().sum()),
            "three_month_total_available": int(table[MONTHLY_CHIRPS_FEATURES[1]].notna().sum())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pivots", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start", default="2022-01")
    parser.add_argument("--end", default="2025-12")
    parser.add_argument("--manifest", nargs=2, action="append", type=Path, metavar=("ROOT", "MANIFEST"))
    parser.add_argument("--spectral-monthly", type=Path)
    parser.add_argument("--precipitation-year", action="append", default=[])
    args = parser.parse_args()
    sources = args.manifest or DEFAULT_MANIFESTS
    months = month_range(args.start, args.end)
    if not months or (months[0], months[-1]) != (args.start, args.end):
        parser.error("Use --start e --end no formato YYYY-MM, em ordem cronológica")

    pivot_ids = read_pivots(args.pivots)[["pivot_id"]]
    slots = pivot_ids.merge(pd.DataFrame({"month": months}), how="cross")
    read_types = {"pivot_id": str, "month": str}
    samples, inputs, rasters = [], [], {}
    for _, manifest in sources:
        entries = json.loads(manifest.read_bytes())["months"]
        if rasters.keys() & entries.keys():
            raise ValueError("Um mês CHIRPS aparece em mais de um manifesto de entrada")
        rasters.update(entries)
        inputs.append(evidence(manifest))
    for number, (root, manifest) in enumerate(sources, start=1):
        extracted = extract_precip(args.pivots, manifest, root,
                                   output_path=args.output / f"chirps-source-{number:02d}.csv")
        samples.append(pd.read_csv(extracted, dtype=read_types))
    precipitation = pd.concat(samples, ignore_index=True).sort_values(KEYS)
    features = antecedent_precipitation(slots, precipitation)

    rainfall_year = precipitation["month"].str[:4]
    outputs = {"precipitation": ("precipitation.csv", precipitation),
               "features": ("antecedent-features.csv", features)}
    for year in args.precipitation_year:
        selected = precipitation.loc[rainfall_year.eq(year)]
        if selected.empty:
            parser.error(f"Não há precipitação nos manifestos para {year}")
        outputs[f"precipitation_{year}"] = (f"precipitation-{year}.csv", selected)
    exported = {}
    for name, (filename, table) in outputs.items():
        path = args.output / filename
        write_atomic(path, table.to_csv(index=False, lineterminator="\n").encode("utf-8"))
        exported[name] = evidence(path)

    years = features["month"].str[:4]
    by_year = {year: coverage(frame) for year, frame in features.groupby(years)}
    for year, frame in precipitation.groupby(rainfall_year):
        if year in by_year:
            by_year[year]["valid_rainfall_samples"] = int(frame["precip_status"].eq("ok").sum())
            by_year[year]["sampled_rainfall_months"] = frame.loc[frame["precip_status"].eq("ok"), "month"].nunique()

    report = {"protocol": PRECIP_FEATURE_PROTOCOL, "product": PRODUCT,
              "availability": "retrospective archive with nominal release lag",
              "coverage_by_year": by_year, "pivots": evidence(args.pivots), "source_manifests": inputs,
              "outputs": exported,
              "rasters": {month: {key: entry[key] for key in ("source", "status", "size_bytes", "sha256",
                                                             "source_http") if key in entry}
                          for month, entry in sorted(rasters.items())}}
    if args.spectral_monthly:
        monthly = pd.read_csv(args.spectral_monthly, dtype=read_types | {"query_complete": "boolean"})
        valid = (monthly["monthly_status"].eq("ok") & monthly["batch_status"].eq("complete")
                 & monthly["query_complete"].fillna(False))
        paired = features.merge(monthly.loc[valid, KEYS], on=KEYS, validate="one_to_one")
        report["spectral_monthly"] = evidence(args.spectral_monthly)
        report["paired_with_accepted_spectral_months_by_year"] = {
            year: coverage(frame) for year, frame in paired.groupby(paired["month"].str[:4])}

    write_json(args.output / "climate-manifest.json", report)
    print(json.dumps(by_year, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
