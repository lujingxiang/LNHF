"""Merge per-run result files into results/metrics.csv and print a summary.

Each run writes results/runs/<tag>.csv (model,site,pred_len,seed,MAE,RMSE,MAPE).
This concatenates them and reports per-(model,site,horizon) mean +/- std over
seeds -- the form needed for paper Table I / II.
"""
from __future__ import annotations

import glob
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS_DIR = os.path.join(ROOT, "results", "runs")
OUT = os.path.join(ROOT, "results", "metrics.csv")


def main() -> None:
    files = sorted(glob.glob(os.path.join(RUNS_DIR, "*.csv")))
    if not files:
        print("[aggregate] no per-run files yet")
        return
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df = df.sort_values(["site", "model", "pred_len", "seed"])
    df.to_csv(OUT, index=False)
    print(f"[aggregate] {len(df)} runs -> {OUT}")

    g = (df.groupby(["site", "model", "pred_len"])[["MAE", "RMSE", "MAPE"]]
         .agg(["mean", "std", "count"]))
    pd.set_option("display.width", 140, "display.max_rows", None)
    print(g.round(4))


if __name__ == "__main__":
    main()
