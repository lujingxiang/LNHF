"""Generate physically-plausible SYNTHETIC processed data for pipeline
validation (CPU smoke test) while real ERA5/DKASC downloads run separately.

Produces the SAME output format as preprocess.py
(code/data_processed/<site>.csv + <site>_meta.json) so the data loader,
model, and training loop can be validated end-to-end before switching to GPU.

A diurnal+seasonal solar cycle drives power and on-site GHI; ERA5 SSRD is the
same signal plus a structured positive afternoon bias (so the NWP correction
module has a learnable systematic error). NOT for reporting results.

Usage:
    python make_synthetic.py --all [--hours 26280]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.config import (  # noqa: E402
    SITES, NWP_COLS, HIST_COLS, POWER_COL, HIST_WX_COLS, FREQ,
    TRAIN_RATIO, VAL_RATIO, YEAR_START,
)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data_processed")


def _gen(site: str, n_hours: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range(f"{YEAR_START}-01-01", periods=n_hours, freq="h",
                        tz="UTC")
    hod = idx.hour.to_numpy()
    doy = idx.dayofyear.to_numpy()

    # clear-sky solar elevation proxy (0 at night), seasonally modulated
    day = np.clip(np.sin((hod - 6) / 12 * np.pi), 0, None)
    season = 0.75 + 0.25 * np.cos((doy - 15) / 365 * 2 * np.pi)  # summer peak
    clouds = np.clip(rng.beta(2, 5, n_hours) +
                     0.2 * np.sin(doy / 30), 0, 1)
    ghi = 1000 * day * season * (1 - 0.7 * clouds)               # W/m^2
    ghi = np.clip(ghi + rng.normal(0, 15, n_hours), 0, None)

    temp = 22 + 12 * season * day + rng.normal(0, 1.5, n_hours)   # deg C
    humidity = np.clip(60 - 30 * day + 20 * clouds +
                       rng.normal(0, 5, n_hours), 5, 100)
    wind = np.clip(3 + 2 * rng.standard_normal(n_hours).cumsum() /
                   np.sqrt(np.arange(1, n_hours + 1)), 0.2, 15)

    # PV power: roughly linear in GHI with temperature derating + noise
    power = np.clip(ghi / 1000 * (1 - 0.004 * (temp - 25)) *
                    5.0 + rng.normal(0, 0.05, n_hours), 0, None)

    # ── ERA5 NWP channels = truth + structured bias/noise ──
    # SSRD (J/m^2 over the hour ~ W/m^2 * 3600) with a positive afternoon bias
    afternoon = ((hod >= 12) & (hod <= 17)).astype(float)
    ssrd = (ghi * (1 + 0.18 * afternoon) + rng.normal(0, 40, n_hours)) * 3600
    ssrd = np.clip(ssrd, 0, None)
    t2m = temp + 273.15 + rng.normal(0, 0.8, n_hours)            # K
    d2m = t2m - (100 - humidity) / 5 + rng.normal(0, 0.5, n_hours)
    tcc = np.clip(clouds + rng.normal(0, 0.05, n_hours), 0, 1)
    u10 = wind * np.cos(rng.uniform(0, 2 * np.pi, n_hours))
    v10 = wind * np.sin(rng.uniform(0, 2 * np.pi, n_hours))
    sp = 101325 + rng.normal(0, 300, n_hours)                    # Pa

    data = {
        POWER_COL: power, "ghi": ghi, "temp": temp,
        "humidity": humidity, "wind_speed": wind,
        "ssrd": ssrd, "t2m": t2m, "d2m": d2m, "tcc": tcc,
        "u10": u10, "v10": v10, "sp": sp,
    }
    return pd.DataFrame(data, index=idx)[HIST_COLS + NWP_COLS]


def make_site(site: str, n_hours: int, seed: int) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    df = _gen(site, n_hours, seed)
    n = len(df)
    n_train = int(n * TRAIN_RATIO)
    n_val = int(n * VAL_RATIO)
    train = df.iloc[:n_train]
    stats = {c: {"mean": float(train[c].mean()),
                 "std": float(train[c].std() or 1.0)} for c in df.columns}
    meta = {
        "site": site, "synthetic": True,
        "n_total": n, "n_train": n_train, "n_val": n_val,
        "n_test": n - n_train - n_val, "freq": FREQ,
        "cols_power": [POWER_COL], "cols_hist_wx": HIST_WX_COLS,
        "cols_hist": HIST_COLS, "cols_nwp": NWP_COLS,
        "norm_stats": stats,
    }
    df.to_csv(os.path.join(OUT_DIR, f"{site}.csv"))
    with open(os.path.join(OUT_DIR, f"{site}_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"[synth] {site}: {n} hourly rows -> {OUT_DIR}/{site}.csv "
          f"(train {n_train}/val {n_val}/test {n-n_train-n_val})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", choices=list(SITES))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--hours", type=int, default=3 * 365 * 24,
                    help="number of hourly steps to generate (default ~3y)")
    args = ap.parse_args()
    targets = list(SITES) if args.all else [args.site]
    if not any(targets):
        ap.error("specify --site <name> or --all")
    for i, s in enumerate(targets):
        make_site(s, args.hours, seed=42 + i)


if __name__ == "__main__":
    main()
