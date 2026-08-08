"""Per-step error-growth figure (revision, advanced result figure).

For each model, reads the main-experiment per-sample predictions
(results/pred_<model>_<site>_H<H>_s<seed>.npz, each holding pred/true of shape
[N, H]) and plots test MAE as a function of forecast lead-time step h = 1..H,
one line per model (mean over seeds, +/- std band across seeds).

Two panels: (a) Alice Springs, (b) Yulara. The story: LNHF-Transformer not
only has the lowest error but the slowest error growth with lead time, so its
advantage over the baselines widens at longer horizons.

Run: python plotting/plot_leadtime.py [--H 96]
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

# model -> style; order controls legend / z-order (LNHF last = on top)
MODELS = [
    ("Autoformer",   {"label": "Autoformer",   "color": "#e67e22", "ls": ":"}),
    ("PatchTST",     {"label": "PatchTST",     "color": "#8e44ad", "ls": "-."}),
    ("DLinear",      {"label": "DLinear",      "color": "#7f8c8d", "ls": "--"}),
    ("iTransformer", {"label": "iTransformer", "color": "#2980b9", "ls": "-"}),
    ("LNHF",         {"label": "LNHF (Ours)",  "color": "#c0392b", "ls": "-"}),
]
SITES = [("alice_springs", "(a) Alice Springs (arid)"),
         ("yulara",        "(b) Yulara (semi-arid)")]
SEEDS = (0, 1, 2)


def per_step_mae(model: str, site: str, H: int) -> np.ndarray | None:
    """Return [n_seeds, H] per-step MAE, or None if no files."""
    rows = []
    for s in SEEDS:
        f = os.path.join(RES, f"pred_{model}_{site}_H{H}_s{s}.npz")
        if not os.path.exists(f):
            continue
        d = np.load(f)
        rows.append(np.abs(d["pred"] - d["true"]).mean(axis=0))  # [H]
    if not rows:
        return None
    return np.vstack(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--H", type=int, default=96)
    args = ap.parse_args()
    H = args.H

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
    steps = np.arange(1, H + 1)
    for ax, (site, title) in zip(axes, SITES):
        for m, sty in MODELS:
            arr = per_step_mae(m, site, H)
            if arr is None:
                print(f"[plot_leadtime] missing {m}/{site}")
                continue
            mu, sd = arr.mean(0), arr.std(0)
            lw = 2.0 if m == "LNHF" else 1.2
            ax.plot(steps, mu, sty["ls"], color=sty["color"], lw=lw,
                    label=sty["label"], zorder=3 if m == "LNHF" else 2)
            ax.fill_between(steps, mu - sd, mu + sd, color=sty["color"],
                            alpha=0.12, lw=0)
        ax.set_xlabel("Forecast lead-time step $h$ (hours ahead)")
        ax.set_ylabel("MAE (kW)")
        ax.set_title(title)
        ax.set_xlim(1, H)
    axes[0].legend(fontsize=7, ncol=1, loc="upper left")

    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"fig_leadtime.{ext}"))
    plt.close(fig)
    print("[plot_leadtime] wrote figures/fig_leadtime.png/.pdf")


if __name__ == "__main__":
    main()
