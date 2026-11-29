"""Audit coverage and precipitation/temperature support before and during 2025."""

import argparse
from pathlib import Path

import pandas as pd

from aquaclima.features.antecedent_precipitation import antecedent_precipitation
from aquaclima.modeling.climate_diagnostics import _condition, _summary
from aquaclima.modeling.development_lab import FEATURES, KEYS, TEMPERATURE_PROTOCOL, _temperature_features
from aquaclima.reporting.cohort_series import read_json, verified_file
from aquaclima.storage.http import checksum, write_json


ROOT = Path("data/aquaclima-2")
TEMPERATURE = Path("data/aquaclima-2.0/temperature/power-2022-2025")
CELL = "chirps_cell_id"
POWER = "power_cell_id"
T2M = "temperature_lag6_c"


def audit(size: int) -> dict:
    root = ROOT / f"consolidated/history-{size}"
    manifest = read_json(root / "manifest.json")
    path = verified_file(root / "monthly.csv", manifest["monthly"])
    frame = pd.read_csv(path, dtype={"pivot_id": str, "month": str, "query_complete": "boolean"})
    rain = antecedent_precipitation(frame[KEYS], frame)
    thermal = _temperature_features(frame, TEMPERATURE, read_json(TEMPERATURE_PROTOCOL))
    enriched = frame.merge(rain[[*KEYS, *FEATURES]], on=KEYS, validate="one_to_one").merge(thermal, on=KEYS, validate="one_to_one")
    enriched["calendar_month"] = enriched["month"].str[-2:].astype(int)
    observed = enriched.loc[enriched["monthly_status"].eq("ok") & enriched["query_complete"].fillna(False)]
    data = {"scope": "descriptive support, nominal historical lags; no independence or forecast availability assumed", "size": size,
            "monthly_sha256": checksum(path), "temperature_sha256": checksum(TEMPERATURE / "manifest.json"), "periods": {}}
    periods = (("development_2022_2024", observed.loc[observed["year"].lt(2025)]), ("assessment_2025", observed.loc[observed["year"].eq(2025)]))
    for label, selected in periods:
        common = selected.dropna(subset=[*FEATURES, T2M])
        if common.empty:
            raise ValueError("Suporte meteorológico insuficiente para o diagnóstico")
        design = common.drop_duplicates([CELL, POWER, "month"])
        distribution = {name: _summary(common.drop_duplicates([cell, "month"])[name])
                        for cell, names in [(CELL, FEATURES), (POWER, [T2M])] for name in names}
        data["periods"][label] = {"observed_pivot_months": len(selected), "common_meteorological_pivot_months": len(common),
                                  "observed_pivots": selected["pivot_id"].nunique(), "chirps_cells": selected[CELL].nunique(),
                                  "power_cells": selected[POWER].nunique(), "distinct_joint_cell_months": len(design),
                                  "distribution": distribution, "joint_cell_month_design": _condition(design, [*FEATURES, T2M]),
                                  "chirps_cells_detail": {cell: {"pivots": sorted(group["pivot_id"].unique()),
                                      "observed_pivot_months": len(group), "months": sorted(group["month"].unique()),
                                      "power_cells": sorted(group[POWER].unique())} for cell, group in selected.groupby(CELL)}}
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(20, 30), default=20)
    args = parser.parse_args()
    result = audit(args.size)
    destination = ROOT / "models" / f"cycle03-climate-support-{args.size}.json"
    write_json(destination, result)
    print(destination)


if __name__ == "__main__":
    main()
