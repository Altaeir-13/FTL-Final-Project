"""Compare measured RTC gamma naught and verified optical observations over five pivots."""

import argparse
import math
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch

import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
from shapely import union_all
from shapely.geometry import mapping, shape

from aquaclima.cli import _data_lock
from aquaclima.expansion import _read, _save
from aquaclima.ingestion.planetary import PC_ROOT, PlanetaryHttp
from aquaclima.ingestion.sentinel import _RangeAsset, read_pivots
from aquaclima.modeling.seasonal import _write_csv
from aquaclima.reporting.cohort_series import curated, verified_file
from aquaclima.storage.http import HttpClient, checksum, read_ledger, write_atomic, write_json


DATA = Path("data/aquaclima-2")
ROOT = DATA / "cycle04/sentinel1"
OPTICAL = DATA / "sentinel/paracatu-5/2025-12-31"
PIVOTS = DATA / "territory/sao-marcos-v1/groups-30/pivots-01.geojson"
SOURCE = f"{PC_ROOT}/collections/sentinel-1-rtc"
TIME = "2025-06-15T00:00:00Z/2025-08-15T23:59:59Z"
POLARIZATIONS = ("vv", "vh")


class RadarHttp(PlanetaryHttp):
    @staticmethod
    def _location(url: str) -> tuple[str, str]:
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != "sentinel1euwestrtc.blob.core.windows.net"
                or not parsed.path.startswith("/sentinel1-grd-rtc/GRD/") or parsed.query or parsed.fragment):
            raise ValueError("Endereço de RTC fora do acervo Sentinel-1 declarado")
        return "sentinel1euwestrtc", "sentinel1-grd-rtc"


def _capture(http: RadarHttp, item: dict, band: str, polygon, path: Path) -> dict:
    asset = item["assets"][band]
    band_contract = {"data_type": "float32", "nodata": -32768, "spatial_resolution": 10}
    href = asset["href"]
    http._location(href)
    if (asset["raster:bands"] != [band_contract] or "gamma naught" not in asset["description"]
            or not href.endswith(f"/measurement/iw-{band}.rtc.tiff") or "profile=cloud-optimized" not in asset["type"]):
        raise ValueError(f"Metadados de polarização incompatíveis: {item['id']}/{band}")
    if http.is_verified(path, source=href):
        return http.files[http._path_key(path)]
    headers = {key.lower(): value for key, value in http.head(href).items()}
    size = int(headers["content-length"])
    if size != asset["file:size"] or not headers.get("etag"):
        raise ValueError("Identidade do COG não coincide com o item STAC")
    remote = _RangeAsset(http, href, size, headers["etag"])
    try:
        with rasterio.open("source.tif", driver="GTiff", opener=remote.open) as raster:
            if (raster.count != 1 or raster.dtypes != ("float32",) or raster.nodata != -32768
                    or not raster.crs or not raster.crs.is_projected or raster.crs.linear_units_factor[1] != 1
                    or not all(math.isclose(res, 10) for res in raster.res)):
                raise ValueError("Grade RTC inesperada")
            polygon_utm = transform_geom("EPSG:4326", raster.crs, mapping(polygon))
            window = geometry_window(raster, [polygon_utm])
            if window.height * window.width > 100_000:
                raise ValueError("Janela RTC maior que o recorte do piloto")
            data = raster.read(1, window=window)
            profile = {"driver": "GTiff", "count": 1, "dtype": "float32", "height": data.shape[0], "width": data.shape[1],
                       "crs": raster.crs, "transform": raster.window_transform(window), "nodata": raster.nodata, "compress": "deflate"}
            with rasterio.MemoryFile() as cropped:
                with cropped.open(**profile) as out:
                    out.write(data, 1)
                    out.update_tags(stac_item=item["id"], azure_etag=headers["etag"], units="linear gamma0 power")
                contents = cropped.read()
    except (OSError, rasterio.errors.RasterioError):
        if remote.error is not None:
            raise remote.error
        raise
    if remote.error is not None:
        raise remote.error
    http.ensure_storage(len(contents))
    write_atomic(path, contents)
    return http.record_file(path, source=href)


def summarize(vv: Path, vh: Path, pivots: list[tuple]) -> tuple[list[dict], tuple]:
    with rasterio.open(vv) as co, rasterio.open(vh) as cross:
        if (co.crs, co.transform, co.shape) != (cross.crs, cross.transform, cross.shape):
            raise ValueError("VV e VH em grades diferentes")
        channels = co.read(1, masked=True).filled(np.nan), cross.read(1, masked=True).filled(np.nan)
        positive = np.isfinite(channels[0]) & np.isfinite(channels[1]) & (channels[0] > 0) & (channels[1] > 0)
        vv_db, vh_db = (10 * np.log10(np.where(positive, band, np.nan)) for band in channels)
        records = []
        for pivot, polygon in pivots:
            geometry = transform_geom("EPSG:4326", co.crs, mapping(polygon))
            inside = geometry_mask([geometry], out_shape=co.shape, transform=co.transform, invert=True)
            shared = inside & positive
            possible, count = int(inside.sum()), int(shared.sum())
            if not possible:
                raise ValueError("Geometria fora da janela RTC")
            usable = count / possible >= .70
            row = {"pivot_id": pivot, "pixels_in_geometry": possible, "pixels_joint_valid": count,
                   "joint_valid_pct": count / possible * 100, "eligible": usable,
                   "status": "ok" if usable else "insufficient_positive_joint_pixels"}
            for name, data in (("vv", vv_db), ("vh", vh_db), ("vh_over_vv", vh_db - vv_db)):
                row[f"{name}_median_db"] = float(np.median(data[shared])) if usable else None
                row[f"{name}_iqr_db"] = float(np.subtract(*np.percentile(data[shared], [75, 25]))) if usable else None
            records.append(row)
        return records, (co.crs.to_string(), tuple(co.transform), co.shape)


def run(offline: bool) -> dict:
    pivots = read_pivots(PIVOTS)
    polygon = union_all([geometry for _, geometry in pivots])
    with _data_lock(ROOT), HttpClient(ledger=ROOT / "acquisition.jsonl", max_downloads=0 if offline else 450,
                                     max_transfer_bytes=45_000_000, max_storage_bytes=15_000_000, attempts=3) as http:
        specification = {"collection": SOURCE, "bbox": list(polygon.bounds), "datetime": TIME, "pivots_sha256": checksum(PIVOTS),
                         "geometry": ["sentinel-1c", "descending", 126, "right", "IW", "3"], "max_optical_days": 4,
                         "gamma0_joint_valid_fraction": .70}
        plan = ROOT / "policy.json"
        if plan.exists() and (not http.is_verified(plan) or _read(plan) != specification):
            raise ValueError("Configuração RTC diverge do recorte arquivado")
        _save(http, plan, specification)
        catalog = ROOT / "catalog.json"
        data = http.get_json(f"{SOURCE}/items", path=catalog,
                             params={"bbox": ",".join(map(str, polygon.bounds)), "datetime": TIME, "limit": 100})
        if any(link["rel"] == "next" for link in data["links"]):
            raise ValueError("Catálogo piloto excedeu o limite anunciado")
        receipt, _ = curated(OPTICAL)
        optical = pd.read_csv(verified_file(OPTICAL / "curated/observations.csv", receipt["files"]["observations"]), dtype={"pivot_id": str})
        if receipt["pivots_sha256"] != checksum(PIVOTS):
            raise ValueError("Geometria óptica incompatível")
        optical = optical.loc[optical["date"].between(TIME[:10], TIME[21:31])].copy()
        frames, observations, skipped = [], [], []
        signed = RadarHttp(http)
        geometry = specification["geometry"]
        keys = ("platform", "sat:orbit_state", "sat:relative_orbit", "sar:observation_direction", "sar:instrument_mode", "s1:slice_number")
        for item in sorted(data["features"], key=lambda row: row["properties"]["datetime"]):
            prop = item["properties"]
            identifier = item["id"]
            if (item["collection"] != "sentinel-1-rtc" or [prop.get(key) for key in keys] != geometry
                    or set(prop["sar:polarizations"]) != {"VV", "VH"} or not shape(item["geometry"]).covers(polygon)):
                skipped.append(identifier)
                continue
            paths = {band: ROOT / "windows" / f"{identifier}-{band}.tif" for band in POLARIZATIONS}
            assets = {band: _capture(signed, item, band, polygon, paths[band]) for band in POLARIZATIONS}
            stats, grid = summarize(paths["vv"], paths["vh"], pivots)
            observed_date = datetime.fromisoformat(prop["datetime"]).date()
            optical_columns = ["scene_id", "date", "ndvi_median", "ndmi_median", "valid_pixel_pct"]
            for row in stats:
                candidates = optical.loc[optical["pivot_id"].eq(row["pivot_id"])].assign(
                    days=lambda df: df["date"].map(lambda value: abs((date.fromisoformat(value) - observed_date).days)))
                candidate = candidates.loc[candidates["days"].le(specification["max_optical_days"])].sort_values(["days", "date", "scene_id"])
                matchup = {f"s2_{key}": candidate.iloc[0][key] for key in optical_columns} if len(candidate) else {}
                observations.append(row | matchup | {"s1_scene": identifier, "s1_date": str(observed_date),
                                    "days_between": int(candidate.iloc[0]["days"]) if len(candidate) else None})
            frames.append({"id": identifier, "properties": prop, "crs": grid[0], "transform": grid[1], "shape": grid[2],
                           "assets": assets, "source_stac": f"{SOURCE}/items/{identifier}",
                           "incidence_angle": prop.get("view:incidence_angle")})
            write_json(ROOT / "checkpoint.json", {"completed": frames, "optical_rows": len(observations), "excluded": skipped})
        if not observations:
            raise ValueError("Nenhuma cena RTC com a geometria e polarizações do piloto")
        series = pd.DataFrame(observations)
        paired = series["eligible"] & series.get("s2_scene_id", pd.Series(index=series.index, dtype=str)).notna()
        destination = _write_csv(ROOT / ("reproduced.csv" if offline else "observations.csv"), series)
        if offline and checksum(destination) != checksum(ROOT / "observations.csv"):
            raise ValueError("Resultados RTC divergentes na reprodução offline")
        requests = [row for row in read_ledger(http.ledger) if row["event"] == "http"]
        associations = []
        for radar_scene, same_pass in series.loc[paired].groupby("s1_scene"):
            if len(same_pass) < 4:
                continue
            ranked = same_pass[["vv_median_db", "vh_median_db", "s2_ndvi_median", "s2_ndmi_median"]].rank().corr()
            associations.append({"scene": radar_scene, "pivots": len(same_pass), "spearman_ranks": {
                radar: {optical: float(ranked.at[radar, optical]) if math.isfinite(ranked.at[radar, optical]) else None
                        for optical in ("s2_ndvi_median", "s2_ndmi_median")}
                for radar in ("vv_median_db", "vh_median_db")}})
        report = {"contract": "aqua4-sentinel1-rtc-pilot-v1", "policy": specification, "policy_sha256": checksum(plan),
                  "catalog_sha256": checksum(catalog), "optical_sha256": receipt["files"]["observations"]["sha256"],
                  "catalog_items": len(data["features"]), "scenes": frames, "excluded": skipped, "pivots": len(pivots),
                  "potential_pivot_scenes": len(series), "eligible_pivot_scenes": int(series["eligible"].sum()),
                  "paired_optical_rows": int(paired.sum()), "radar_only_rows": int((series["eligible"] & ~paired).sum()),
                  "within_pass_associations": associations,
                  "association_scope": "Spearman descritivo dentro de cada passagem, com até cinco pivôs. Sem teste de significância e sem tratar passagens como repetições independentes.",
                  "observations_sha256": checksum(destination), "requests": len(requests), "payload_bytes": sum(r["bytes"] for r in requests),
                  "scope": "Gamma0 RTC em dB, VV e VH com máscara conjunta na grade nativa. Comparação óptica por polígono ANA. "
                           "Este acervo não informa ângulo de incidência local; sem fusão pixel a pixel ou filtro adicional de speckle."}
        if not offline:
            write_json(ROOT / "report.json", report)
        return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    if args.offline:
        with patch("requests.Session.request", side_effect=AssertionError("HTTP proibido na reprodução offline")):
            result = run(args.offline)
    else:
        result = run(args.offline)
    print(f"RTC: {result['eligible_pivot_scenes']} pares pivô–cena; {result['paired_optical_rows']} com Sentinel-2 próximo")


if __name__ == "__main__":
    main()
