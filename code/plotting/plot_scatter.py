"""Predicted-vs-observed density scatter (PNG only; not inserted in paper).

Hexbin density of (observed, predicted) pooled over all test samples, horizon
steps, and seeds, for LNHF-Transformer vs the strongest baseline iTransformer.
Identity line, R^2 and mean bias (MBE) annotated.

Run: python plotting/plot_scatter.py [--site alice_springs --H 96]
"""
from __future__ import annotations

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "..", "figures")
RES = os.path.join(ROOT, "results")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 9, "figure.dpi": 300,
    "savefig.bbox": "tight",
})

PANELS = [("iTransformer", "iTransformer (best baseline)"),
          ("LNHF", "LNHF-Transformer (Ours)")]
SEEDS = (0, 1, 2)


def pooled(model: str, site: str, H: int):
    P, T = [], []
    for s in SEEDS:
        f = os.path.join(RES, f"pred_{model}_{site}_H{H}_s{s}.npz")
        if not os.path.exists(f):
            continue
        d = np.load(f)
        P.append(d["pred"].ravel())
        T.append(d["true"].ravel())
    return np.concatenate(P), np.concatenate(T)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="alice_springs")
    ap.add_argument("--H", type=int, default=96)
    args = ap.parse_args()
    site, H = args.site, args.H

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), sharex=True, sharey=True)
    # shared range from observations
    _, t0 = pooled("LNHF", site, H)
    lo, hi = np.percentile(t0, 0.1), np.percentile(t0, 99.9)

    hb = None
    for ax, (m, title) in zip(axes, PANELS):
        p, t = pooled(m, site, H)
        ss_res = np.sum((p - t) ** 2)
        ss_tot = np.sum((t - t.mean()) ** 2)
        r2 = 1 - ss_res / ss_tot
        mbe = np.mean(p - t)
        hb = ax.hexbin(t, p, gridsize=60, bins="log", cmap="viridis",
                       extent=(lo, hi, lo, hi), mincnt=1)
        ax.plot([lo, hi], [lo, hi], "r--", lw=1, label="ideal")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_aspect("equal")
        ax.set_xlabel("Observed power (kW)")
        ax.set_title(title)
        ax.text(0.05, 0.95, f"$R^2$ = {r2:.3f}\nMBE = {mbe:+.3f}",
                transform=ax.transAxes, va="top", ha="left", fontsize=8,
                bbox=dict(boxstyle="round", fc="white", ec="0.7", alpha=0.8))
    axes[0].set_ylabel("Predicted power (kW)")
    fig.colorbar(hb, ax=axes, shrink=0.85, label="count (log)")

    fig.savefig(os.path.join(FIG, "fig_scatter.png"))
    plt.close(fig)
    print("[plot_scatter] wrote figures/fig_scatter.png")


if __name__ == "__main__":
    main()
