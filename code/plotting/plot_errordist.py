"""Absolute-error distribution (PNG only; not inserted in paper).

Two panels over all test samples, horizon steps, and seeds (Alice Springs,
H=96):
  (a) CDF of absolute error per model -- LNHF stochastically dominates if its
      curve lies above/left of every baseline.
  (b) Violin of absolute-error distribution per model (subsampled for plotting).

Run: python plotting/plot_errordist.py [--site alice_springs --H 96]
"""
from __future__ import annotations

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "..", "figures")
RES = os.path.join(ROOT, "results")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 9, "axes.grid": True,
    "grid.alpha": 0.3, "figure.dpi": 300, "savefig.bbox": "tight",
})

MODELS = [
    ("DLinear",      "#7f8c8d"),
    ("PatchTST",     "#8e44ad"),
    ("Autoformer",   "#e67e22"),
    ("iTransformer", "#2980b9"),
    ("LNHF",         "#c0392b"),
]
LABELS = {"LNHF": "LNHF (Ours)"}
SEEDS = (0, 1, 2)


def abs_err(model: str, site: str, H: int) -> np.ndarray:
    E = []
    for s in SEEDS:
        f = os.path.join(RES, f"pred_{model}_{site}_H{H}_s{s}.npz")
        if not os.path.exists(f):
            continue
        d = np.load(f)
        E.append(np.abs(d["pred"] - d["true"]).ravel())
    return np.concatenate(E)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="alice_springs")
    ap.add_argument("--H", type=int, default=96)
    args = ap.parse_args()
    site, H = args.site, args.H
    rng = np.random.default_rng(0)

    errs = {m: abs_err(m, site, H) for m, _ in MODELS}
    xmax = np.percentile(errs["Autoformer"], 99)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.4))

    # (a) CDF -------------------------------------------------------------
    for m, col in MODELS:
        e = np.sort(errs[m])
        cdf = np.arange(1, len(e) + 1) / len(e)
        lw = 2.0 if m == "LNHF" else 1.1
        ax1.plot(e, cdf, color=col, lw=lw, label=LABELS.get(m, m))
    ax1.set_xlim(0, xmax)
    ax1.set_ylim(0, 1)
    ax1.set_xlabel("Absolute error (kW)")
    ax1.set_ylabel("Cumulative probability")
    ax1.set_title("(a) Absolute-error CDF")
    ax1.legend(fontsize=7, loc="lower right")

    # (b) violin ----------------------------------------------------------
    data = [rng.choice(errs[m], size=min(50000, errs[m].size), replace=False)
            for m, _ in MODELS]
    parts = ax2.violinplot(data, showmedians=True, showextrema=False)
    for pc, (m, col) in zip(parts["bodies"], MODELS):
        pc.set_facecolor(col)
        pc.set_alpha(0.6)
    parts["cmedians"].set_color("k")
    ax2.set_xticks(range(1, len(MODELS) + 1))
    ax2.set_xticklabels([LABELS.get(m, m) for m, _ in MODELS],
                        rotation=30, ha="right", fontsize=7)
    ax2.set_ylim(0, xmax)
    ax2.set_ylabel("Absolute error (kW)")
    ax2.set_title("(b) Error distribution")

    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_errordist.png"))
    plt.close(fig)
    print("[plot_errordist] wrote figures/fig_errordist.png")


if __name__ == "__main__":
    main()
