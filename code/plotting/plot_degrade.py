"""Controlled NWP-degradation figure (revision experiment).

Reads the degradation sweep (results/runs_degrade/*.csv) plus the noise=0 anchor
from the main experiment (results/runs/*.csv) and plots, for site x horizon:

  Left  : test MAE vs NWP noise level, one line per LNHF variant (mean +/- std).
  Right : module contribution vs NWP noise level, where contribution is the
          ablation gap   NO_HIST - full  (historical branch)
                         NO_CORR - full  (correction module).

The story: as the NWP input degrades toward operational quality, the historical
branch recovers an increasingly large gain -- i.e. the ~0% it shows on
(near-perfect) ERA5 is an upper-bound endpoint, not a dead module. The
correction-module curve is intentionally omitted: under additive bias+Gaussian
degradation its ablation gap is not a clean function of noise (the systematic
part is learnable by any branch, the random part is irreducible by all), so it
does not support a 'contribution vs noise' reading -- see results_degrade.md.

Run: python plotting/plot_degrade.py [--site alice_springs --H 96]
"""
from __future__ import annotations

import argparse
import glob
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "..", "figures")
RES = os.path.join(ROOT, "results")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 9, "axes.grid": True,
    "grid.alpha": 0.3, "figure.dpi": 300, "savefig.bbox": "tight",
})

CONFIGS = {
    "LNHF":         {"label": "Full LNHF",          "color": "#c0392b"},
    "LNHF_NO_HIST": {"label": "w/o Hist-Branch",    "color": "#2980b9"},
}


def load(site: str, H: int) -> pd.DataFrame:
    """Concatenate main (noise=0) and degraded run files for this site/H."""
    frames = []
    for f in glob.glob(os.path.join(RES, "runs", "*.csv")):
        frames.append(pd.read_csv(f))
    for f in glob.glob(os.path.join(RES, "runs_degrade", "*.csv")):
        frames.append(pd.read_csv(f))
    df = pd.concat(frames, ignore_index=True)
    if "nwp_noise" not in df:
        df["nwp_noise"] = 0.0
    df["nwp_noise"] = df["nwp_noise"].fillna(0.0)
    df = df[(df.site == site) & (df.pred_len == H) &
            df.model.isin(CONFIGS)]
    return df


def agg(df: pd.DataFrame) -> pd.DataFrame:
    g = (df.groupby(["model", "nwp_noise"])["MAE"]
         .agg(["mean", "std", "count"]).reset_index())
    return g


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="alice_springs")
    ap.add_argument("--H", type=int, default=96)
    args = ap.parse_args()

    df = load(args.site, args.H)
    if df.empty:
        raise SystemExit("[plot_degrade] no matching runs found")
    g = agg(df)
    levels = sorted(g.nwp_noise.unique())
    print(f"[plot_degrade] site={args.site} H={args.H} "
          f"noise levels={levels}")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.8))

    # left: MAE vs noise
    means = {}
    for m, sty in CONFIGS.items():
        sub = g[g.model == m].sort_values("nwp_noise")
        means[m] = dict(zip(sub.nwp_noise, sub["mean"]))
        ax1.plot(sub.nwp_noise, sub["mean"], "-o", ms=3,
                 color=sty["color"], label=sty["label"])
        ax1.fill_between(sub.nwp_noise, sub["mean"] - sub["std"].fillna(0),
                         sub["mean"] + sub["std"].fillna(0),
                         color=sty["color"], alpha=0.15)
    ax1.set_xlabel("NWP degradation level  $\\lambda$")
    ax1.set_ylabel("Test MAE (kW)")
    ax1.set_title(f"(a) Accuracy vs NWP error (H={args.H})")
    ax1.legend(fontsize=7)

    # right: historical-branch contribution vs noise
    full = means["LNHF"]
    m = "LNHF_NO_HIST"
    xs = sorted(set(full) & set(means[m]))
    gap = [means[m][x] - full[x] for x in xs]
    pct = [(means[m][x] - full[x]) / full[x] * 100 for x in xs]
    ax2.plot(xs, gap, "-o", ms=3, color="#2980b9", label="Hist-branch gain")
    for x, g_, p_ in zip(xs, gap, pct):
        ax2.annotate(f"{p_:+.1f}%", (x, g_), textcoords="offset points",
                     xytext=(0, 5), ha="center", fontsize=6, color="#2980b9")
    ax2.axhline(0, color="k", lw=0.6)
    ax2.set_xlabel("NWP degradation level  $\\lambda$")
    ax2.set_ylabel("MAE reduction vs ablation (kW)")
    ax2.set_title("(b) Hist-branch contribution vs NWP error")
    ax2.legend(fontsize=7)

    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"fig_degrade.{ext}"))
    plt.close(fig)
    print(f"[plot_degrade] wrote figures/fig_degrade.png/.pdf")

    # also dump a tidy table for the paper / inspection
    piv = g.pivot(index="nwp_noise", columns="model", values="mean").round(4)
    print(piv)


if __name__ == "__main__":
    main()
