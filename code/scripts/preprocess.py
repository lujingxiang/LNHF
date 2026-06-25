"""Align + preprocess DKASC and ERA5 into a model-ready dataset per site.

Pipeline (paper Section IV-A):
  1. Load raw DKASC CSV + per-year ERA5 NetCDF.
  2. Resample both to 1-hour resolution; align on the common UTC index.
  3. Drop sensor-fault flagged rows; linear-interpolate residual gaps.
  4. Chronological 70/10/20 split; compute z-score stats on TRAIN only.
  5. Save raw-unit hourly table + a meta json (column groups, split rows,
     normalization stats). Normalization is applied later in the data loader.

Output:
  code/data_processed/<site>.csv
  code/data_processed/<site>_meta.json

Usage:
    python preprocess.py --all
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.config import (  # noqa: E402
    SITES, NWP_COLS, HIST_COLS, POWER_COL, HIST_WX_COLS,
    TRAIN_RATIO, VAL_RATIO, FREQ,
)

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data_raw")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data_processed")

# Fuzzy header matching for DKASC columns (portal naming varies). Only the
# variables in HIST_COLS are required; "global_horizontal" is tried before
# "radiation" so GHI maps to Global_Horizontal_Radiation, not tilted/pyrano.
DKASC_ALIASES = {
    POWER_COL:      ["active_power", "ac_power", "power"],
    "ghi":          ["global_horizontal", "ghi", "irradiance", "radiation"],
    "temp":         ["weather_temperature", "ambient_temp", "air_temp",
                     "temp"],
    "wind_speed":   ["wind_speed", "windspeed", "wind"],
}


def _find_col(cols, aliases):
    low = {c.lower(): c for c in cols}
    for a in aliases:
        for lc, orig in low.items():
            if a in lc:
                return orig
    return None


def load_dkasc(site: str) -> pd.DataFrame:
    from utils.config import DKASC_TZ
    path = os.path.join(RAW_DIR, f"dkasc_{site}.csv")
    header = pd.read_csv(path, nrows=0).columns.tolist()
    tcol = _find_col(header, ["timestamp", "time", "date"])
    # map only the columns we need, then read just those (large files)
    # Only extract the channels that the active config declares (HIST_COLS);
    # this keeps output column order == HIST_COLS and skips DKASC sensors that
    # are unused (e.g. wind, dropped because Alice Springs' Wind_Speed column
    # is empty across 2018-2022).
    srcmap = {}
    for canon in HIST_COLS:
        src = _find_col(header, DKASC_ALIASES[canon])
        if src is None:
            raise ValueError(f"{site}: cannot map column for '{canon}'")
        srcmap[src] = canon
    # Chunked read keeps peak memory low on the large (>150MB) 5-min files.
    # Values are coerced to numeric afterwards so occasional malformed rows
    # (merged lines / stray quotes seen in the raw export) become NaN rather
    # than aborting the parse.
    # low_memory=False avoids a pandas 3.0 IndexError in _concatenate_chunks
    # (mixed-dtype warning column index isn't remapped through usecols).
    parts = []
    for chunk in pd.read_csv(path, usecols=[tcol] + list(srcmap),
                             chunksize=200_000, low_memory=False,
                             on_bad_lines="skip"):
        t = pd.to_datetime(chunk[tcol], format="%Y-%m-%d %H:%M:%S",
                           errors="coerce")
        c = pd.DataFrame({canon: pd.to_numeric(chunk[src], errors="coerce")
                          .astype("float32").values
                          for src, canon in srcmap.items()})
        c.index = t
        parts.append(c[c.index.notna()])
    out = pd.concat(parts).sort_index()
    # DKASC timestamps are local NT standard time -> convert to UTC
    out.index = out.index.tz_localize(DKASC_TZ, ambiguous="NaT",
                                      nonexistent="NaT").tz_convert("UTC")
    out = out[out.index.notna()]
    # clip physically-invalid negatives (night inverter draw / sensor noise)
    out[POWER_COL] = out[POWER_COL].clip(lower=0)
    out["ghi"] = out["ghi"].clip(lower=0)
    # Mask unphysical GHI spikes to NaN BEFORE resampling (same rationale as the
    # temperature masking below). Yulara's Global_Horizontal_Radiation channel
    # carries ~17.8k pyranometer-fault sentinels (~99999) plus a few thousand
    # smaller unphysical spikes (1500-6500); surface GHI cannot exceed the solar
    # constant (~1361 W/m2), so the 1500 W/m2 cut removes only faults while
    # preserving legitimate cloud-edge enhancement (<=1500). Alice (max ~1278)
    # is unaffected.
    out.loc[out["ghi"] > 1500, "ghi"] = np.nan
    # Mask sensor-fault temperatures to NaN BEFORE resampling so they neither
    # corrupt the hourly mean nor the train z-score stats; the residual gaps
    # are bridged later by the interpolate(limit=3) step. Alice Springs' export
    # carries ~3k clustered -40 deg-C fault readings (plus a few >55) that are
    # physically impossible for these arid NT sites; band kept wide so only
    # clear faults are removed, real extremes (~-2..47) survive.
    if "temp" in out:
        out.loc[(out["temp"] < -20) | (out["temp"] > 55), "temp"] = np.nan
    return out.resample(FREQ).mean()


def _read_era5_zip(path: str) -> pd.DataFrame:
    """Read one ERA5 zip (accumulated + instant netcdf inside) into a tidy
    time-indexed DataFrame with the 7 NWP columns, spatially averaged."""
    import tempfile
    import zipfile
    import xarray as xr
    frames = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith(".nc"):
                continue
            fp = z.extract(name, tmp)
            ds = xr.open_dataset(fp, engine="netcdf4")
            spatial = [d for d in ("latitude", "longitude") if d in ds.dims]
            if spatial:
                ds = ds.mean(dim=spatial)
            df = ds.to_dataframe()
            if "valid_time" in df.index.names:
                df = df.reset_index().set_index("valid_time")
            # drop non-variable bookkeeping columns
            df = df[[c for c in df.columns if c in NWP_COLS]]
            frames.append(df)
    merged = pd.concat(frames, axis=1)
    merged.index = pd.to_datetime(merged.index, utc=True)
    return merged[~merged.index.duplicated()].sort_index()


def load_era5(site: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(RAW_DIR, f"era5_{site}_*.zip")))
    if not files:
        raise FileNotFoundError(f"no ERA5 files for {site}")
    print(f"[prep] {site}: merging {len(files)} ERA5 monthly chunks")
    df = pd.concat([_read_era5_zip(f) for f in files]).sort_index()
    df = df[~df.index.duplicated()]
    # keep only the 7 NWP variables, in canonical order
    keep = [c for c in NWP_COLS if c in df.columns]
    missing = set(NWP_COLS) - set(keep)
    if missing:
        raise ValueError(f"{site}: ERA5 missing variables {missing}")
    return df[NWP_COLS].resample(FREQ).mean()


def process_site(site: str) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    hist = load_dkasc(site)
    nwp = load_era5(site)
    df = hist.join(nwp, how="inner").sort_index()
    # Short residual gaps are linearly interpolated (paper: <0.3%); long DKASC
    # outages (multi-hour/day) are NOT bridged (would fabricate generation) —
    # rows still NaN after a 3-step limit are dropped.
    n_missing = int(df.isna().sum().sum())
    df = df.interpolate(method="linear", limit=3, limit_direction="both")
    n_dropped = int(df.isna().any(axis=1).sum())
    df = df.dropna()

    n = len(df)
    n_train = int(n * TRAIN_RATIO)
    n_val = int(n * VAL_RATIO)
    train = df.iloc[:n_train]
    stats = {c: {"mean": float(train[c].mean()), "std": float(train[c].std()
                 or 1.0)} for c in df.columns}

    meta = {
        "site": site,
        "n_total": n, "n_train": n_train, "n_val": n_val,
        "n_test": n - n_train - n_val,
        "freq": FREQ,
        "cols_power": [POWER_COL],
        "cols_hist_wx": HIST_WX_COLS,
        "cols_hist": HIST_COLS,
        "cols_nwp": NWP_COLS,
        "norm_stats": stats,
        "interpolated_cells": n_missing,
        "rows_dropped_long_gaps": n_dropped,
        "time_start": str(df.index.min()),
        "time_end": str(df.index.max()),
    }
    df.to_csv(os.path.join(OUT_DIR, f"{site}.csv"))
    with open(os.path.join(OUT_DIR, f"{site}_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"[prep] {site}: {n} hourly rows "
          f"(train {n_train}/val {n_val}/test {n-n_train-n_val}); "
          f"interp {n_missing} cells, dropped {n_dropped} rows (long gaps) "
          f"-> {OUT_DIR}/{site}.csv")
    # sanity assertions (Verification step 1)
    assert not df.isna().any().any(), "NaNs remain after interpolation"
    assert list(df.columns) == HIST_COLS + NWP_COLS, "column order mismatch"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", choices=list(SITES))
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    targets = list(SITES) if args.all else [args.site]
    if not any(targets):
        ap.error("specify --site <name> or --all")
    for s in targets:
        process_site(s)


if __name__ == "__main__":
    main()
