"""Antecedent CHIRPS v3 Final features for retrospective pivot-month experiments."""

import numpy as np
import pandas as pd

from aquaclima.ingestion.chirps import GRID_DEGREES, PRODUCT


PRECIP_FEATURE_PROTOCOL = "chirps-v3-final-month-start-lags-2-4-v1"
MONTHLY_CHIRPS_FEATURES = ("precip_lag2_mm", "precip_lag2_4_total_mm")
LAGS = (2, 3, 4)
KEYS = ["pivot_id", "month"]
REQUIRED = {"precip_status", "precip_mm", "chirps_product", "chirps_units",
            "chirps_resolution_deg", "chirps_cell_lon", "chirps_cell_lat"}


def _keys(frame: pd.DataFrame) -> pd.DataFrame:
    if set(KEYS) - set(frame.columns):
        raise ValueError("A tabela CHIRPS requer pivot_id e month")
    keys = frame[KEYS].astype("string")
    identifiers = keys["pivot_id"]
    if (keys.isna().any().any() or identifiers.str.strip().ne(identifiers).any()
            or identifiers.eq("").any() or keys.duplicated().any()
            or not keys["month"].str.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])").all()):
        raise ValueError("Chaves CHIRPS inválidas ou duplicadas; use mês YYYY-MM")
    return keys


def antecedent_precipitation(pivot_months: pd.DataFrame, precipitation: pd.DataFrame) -> pd.DataFrame:
    """Use observed months M−2 and M−2 to M−4 at the first day of M.

    CHIRPS Final usually becomes available in the third week of the next month.
    The lag represents a nominal release rule for this retrospective archive.
    Missing values remain missing and a total requires all three consecutive months.
    """
    targets = _keys(pivot_months)
    if REQUIRED - set(precipitation.columns):
        raise ValueError("Proveniência incompleta da precipitação mensal CHIRPS")
    source = precipitation.reset_index(drop=True)
    source = source.assign(**_keys(source))
    if source["precip_status"].isna().any() or source["precip_status"].eq("").any():
        raise ValueError("Precipitação CHIRPS sem estado de qualidade")
    accepted = source.loc[source["precip_status"].eq("ok")].copy()
    rain = pd.to_numeric(accepted["precip_mm"], errors="raise")
    lon = pd.to_numeric(accepted["chirps_cell_lon"], errors="raise")
    lat = pd.to_numeric(accepted["chirps_cell_lat"], errors="raise")
    resolution = pd.to_numeric(accepted["chirps_resolution_deg"], errors="raise")
    if (not accepted["chirps_product"].isin([PRODUCT]).all()
            or not accepted["chirps_units"].isin(["mm"]).all()
            or not resolution.eq(GRID_DEGREES).fillna(False).all()
            or not np.isfinite(rain.to_numpy(dtype=float, na_value=np.nan)).all()
            or rain.lt(0).any() or not lon.between(-180, 180).fillna(False).all()
            or not lat.between(-90, 90).fillna(False).all()):
        raise ValueError("Valor ou proveniência inválida em precipitação CHIRPS aceita")

    # Tile offsets differ across the LATAM and global rasters. Cell centers can
    # differ by a few millionths of a degree due to their affine precision.
    cell = lon.map(lambda value: f"{value:.4f}") + "," + lat.map(lambda value: f"{value:.4f}")
    accepted = accepted.assign(precip_mm=rain, chirps_cell_id=cell)
    if accepted.groupby("pivot_id")["chirps_cell_id"].nunique().gt(1).any():
        raise ValueError("A célula CHIRPS de um pivô variou entre rasters")
    if accepted.groupby(["month", "chirps_cell_id"])["precip_mm"].nunique().gt(1).any():
        raise ValueError("Valores CHIRPS divergentes na mesma célula e mês")
    index = accepted.set_index(KEYS)
    months = pd.PeriodIndex(targets["month"], freq="M")
    values, cells = {}, {}
    for lag in LAGS:
        keys = pd.MultiIndex.from_arrays([targets["pivot_id"], (months - lag).astype(str)], names=KEYS)
        matched = index.reindex(keys)
        values[lag] = matched["precip_mm"].to_numpy(dtype=float, na_value=np.nan)
        cells[lag] = matched["chirps_cell_id"].to_numpy()

    lagged = pd.DataFrame(values, index=targets.index)
    observed = lagged.notna().sum(axis=1)
    return targets.assign(
        decision_date=targets["month"] + "-01",
        chirps_first_month=(months - max(LAGS)).astype(str),
        chirps_last_month=(months - min(LAGS)).astype(str),
        chirps_cell_id=pd.DataFrame(cells, index=targets.index).bfill(axis=1)[min(LAGS)],
        precip_lag2_mm=lagged[2],
        precip_lag2_4_total_mm=lagged.sum(axis=1, min_count=len(LAGS)),
        precip_months_available=observed,
        precip_feature_status=observed.map({0: "missing", 1: "partial", 2: "partial", 3: "complete"}),
    )
