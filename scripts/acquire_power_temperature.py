"""Sample public NASA POWER monthly T2M once per MERRA-2 native cell."""

import argparse
import json
import math
from pathlib import Path

import pandas as pd

from aquaclima.cli import _data_lock
from aquaclima.features.historical import _csv
from aquaclima.ingestion.sentinel import read_pivots
from aquaclima.storage.http import HttpClient, checksum, write_json


ENDPOINT = "https://power.larc.nasa.gov/api/temporal/monthly/point"
ROOT = Path("data/aquaclima-2.0/temperature/power-2022-2025")
MONTHS = [f"{year}{month:02d}" for year in range(2022, 2026) for month in range(1, 13)]


def native_cell(lon: float, lat: float) -> tuple[float, float]:
    longitude = ((math.floor((lon + 180) / .625 + .5) * .625) % 360) - 180
    latitude = math.floor((lat + 90) / .5 + .5) * .5 - 90
    return longitude, latitude


def monthly_rows(document: dict, lon: float, lat: float, *, extremes: bool = False) -> list[dict]:
    header = document["header"]
    requested = document["geometry"]["coordinates"][:2]
    fields = {"T2M": "temperature_c"}
    if extremes:
        fields.update(T2M_MIN="temperature_min_c", T2M_MAX="temperature_max_c")
    sources = {"MERRA2", "POWER"} if extremes else {"MERRA2"}
    if (requested != [lon, lat] or set(header["sources"]) != sources
            or any(document["parameters"][name]["units"] != "C" for name in fields)
            or header["start"] != "20220101" or header["end"] != "20251231"
            or (extremes and header["time_standard"] != "LST")):
        raise ValueError("Resposta NASA POWER não corresponde à célula, período ou unidade declarados")
    measurements = document["properties"]["parameter"]
    cell_id = f"{lon:.3f},{lat:.3f}"
    rows = []
    for month in MONTHS:
        values = {}
        for parameter, name in fields.items():
            value = measurements[parameter].get(month)
            if value == header["fill_value"]:
                value = None
            if value is not None and (type(value) not in (float, int) or not -100 <= value <= 70):
                raise ValueError(f"Temperatura fora da unidade ou intervalo de controle em {month}")
            values[name] = value
        accepted = all(value is not None for value in values.values())
        if extremes:
            low, high = values["temperature_min_c"], values["temperature_max_c"]
            if accepted and not low <= values["temperature_c"] <= high:
                raise ValueError(f"Temperaturas fora de ordem em {month}")
            values["temperature_range_c"] = high - low if low is not None and high is not None else None
        rows.append({"power_cell_id": cell_id, "cell_lon": lon, "cell_lat": lat, "month": month[:4] + "-" + month[4:],
                     **values, "status": "ok" if accepted else "missing"})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pivots", type=Path, default=Path("docs/evidencias/aquaclima-2/territorio/sao-marcos-v1/cohort-30.geojson"))
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--extremes", action="store_true", help="Registra média e extremos mensais em acervo separado")
    args = parser.parse_args()
    root = ROOT.with_name("power-2022-2025-extremes") if args.extremes else ROOT
    cells: dict[tuple[float, float], list[str]] = {}
    for pivot_id, geometry in read_pivots(args.pivots):
        point = geometry.representative_point()
        cells.setdefault(native_cell(point.x, point.y), []).append(pivot_id)
    results, membership, inventory, metadata = [], [], {}, {}
    with _data_lock(root), HttpClient(ledger=root / "acquisition.jsonl", max_downloads=0 if args.offline else 24,
                                      max_transfer_bytes=1_000_000, max_storage_bytes=1_000_000, attempts=2) as http:
        for ordinal, (lon, lat) in enumerate(sorted(cells), start=1):
            path = root / f"source/cell-{ordinal:02d}.json"
            parameters = "T2M,T2M_MIN,T2M_MAX" if args.extremes else "T2M"
            params = {"parameters": parameters, "community": "AG", "longitude": lon, "latitude": lat, "format": "JSON",
                      "start": 2022, "end": 2025}
            identity = http._identity(ENDPOINT, params, None)
            if args.offline and not http.is_verified(path, source=identity):
                raise ValueError(f"Célula NASA POWER sem cache íntegro: {lon}, {lat}")
            reply = http.get_json(ENDPOINT, params=params, path=path)
            rows = monthly_rows(reply, lon, lat, extremes=args.extremes)
            if metadata and metadata != reply["parameters"]:
                raise ValueError("Metadados NASA POWER variam entre células")
            metadata = reply["parameters"]
            results.extend(rows)
            cell = rows[0]["power_cell_id"]
            membership.extend({"pivot_id": pivot, "power_cell_id": cell} for pivot in cells[(lon, lat)])
            inventory[cell] = {"sha256": checksum(path), "bytes": path.stat().st_size, "url": identity,
                               "source_version": reply["header"]["api"]["version"], "pivots": cells[(lon, lat)]}
        climate = pd.DataFrame(results)
        files = [_csv(root / "temperature.csv", climate), _csv(root / "pivot_cells.csv", pd.DataFrame(membership))]
        evidence = {"protocol": "power-merra2-t2m-native-cells-v1", "parameter": "T2M", "units": "degree Celsius",
                    "native_grid": {"lat_deg": .5, "lon_deg": .625}, "first_month": "2022-01", "last_month": "2025-12",
                    "pivots_sha256": checksum(args.pivots), "cell_count": len(cells), "cell_month_count": len(climate),
                    "valid_cell_months": int(climate["status"].eq("ok").sum()), "cells": inventory,
                    "outputs": {p.name: {"sha256": checksum(p), "bytes": p.stat().st_size} for p in files}}
        if args.extremes:
            evidence.update(protocol="power-merra2-monthly-extremes-v1", parameter=list(metadata), parameter_descriptions=metadata,
                            sources=["MERRA2", "POWER"], time_standard="LST")
        write_json(root / "manifest.json", evidence)
        print(json.dumps({"cells": len(cells), "cell_months": len(climate), "requests": http.downloads,
                          "bytes": http.transferred, "failures": http.failures}, ensure_ascii=False))


if __name__ == "__main__":
    main()
