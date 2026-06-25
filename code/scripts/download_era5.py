"""Download ERA5 reanalysis (7 NWP variables) for each DKASC site.

Uses the Copernicus CDS ARCO time-series dataset
(reanalysis-era5-single-levels-timeseries), which is purpose-built for
single-point retrieval over long periods and is dramatically faster than the
gridded dataset (a full year for all 7 variables returns in ~30s vs minutes
per month). Requires a ~/.cdsapirc credentials file. One request per
site-year; existing files are skipped (resumable).

Output: code/data_raw/era5_<site>_<year>.zip  (zip of hourly netcdf, 1 point)

Usage:
    python download_era5.py --all
    python download_era5.py --site alice_springs --year 2020
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.config import SITES, ERA5_VARS, YEAR_START, YEAR_END  # noqa: E402

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data_raw")

DATASET = "reanalysis-era5-single-levels-timeseries"
CDS_VARS = [cds for cds, _ in ERA5_VARS]


def download(site: str, year: int, retries: int = 3) -> bool:
    """Download one (site, year) ERA5 time series. Returns True on
    success/skip."""
    import time as _time
    import cdsapi  # imported lazily so the file is importable without creds

    os.makedirs(RAW_DIR, exist_ok=True)
    # Returned payload is a ZIP of hourly netcdf (ssrd packed separately).
    out = os.path.join(RAW_DIR, f"era5_{site}_{year}.zip")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        print(f"[era5] {site} {year}: exists, skip", flush=True)
        return True
    meta = SITES[site]
    req = {
        "variable": CDS_VARS,
        "location": {"latitude": meta["lat"], "longitude": meta["lon"]},
        "date": [f"{year}-01-01/{year}-12-31"],
        "data_format": "netcdf",
    }
    for attempt in range(1, retries + 1):
        try:
            print(f"[era5] {site} {year}: requesting (attempt {attempt}) ...",
                  flush=True)
            cdsapi.Client().retrieve(DATASET, req, out)
            print(f"[era5] {site} {year}: saved -> {out} "
                  f"({os.path.getsize(out)/1e3:.0f} KB)", flush=True)
            return True
        except Exception as e:  # noqa: BLE001
            msg = str(e)[:160]
            print(f"[era5] {site} {year}: attempt {attempt} FAILED: {msg}",
                  flush=True)
            if "cost limits" in msg or "too large" in msg:
                return False  # structural error, retrying won't help
            _time.sleep(20 * attempt)  # transient: back off and retry
    print(f"[era5] {site} {year}: GAVE UP after {retries} attempts",
          flush=True)
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", choices=list(SITES))
    ap.add_argument("--year", type=int)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    sites = list(SITES) if (args.all or not args.site) else [args.site]
    years = range(YEAR_START, YEAR_END + 1) if (args.all or not args.year) \
        else [args.year]
    ok = fail = 0
    for s in sites:
        for y in years:
            if download(s, y):
                ok += 1
            else:
                fail += 1
    print(f"[era5] DONE: {ok} site-years ok, {fail} failed", flush=True)


if __name__ == "__main__":
    main()
