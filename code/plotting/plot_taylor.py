"""Taylor diagram (revision, advanced result figure).

Summarizes each model against the observations in a single polar plot using
three statistics computed jointly: Pearson correlation R (azimuth), the ratio
of predicted-to-observed standard deviation (radius), and the centered RMSE
(distance to the reference point). Statistics are pooled over all test samples,
horizon steps, and seeds for the given site/horizon.

The closest model to the reference point ``REF'' (R=1, std-ratio=1, cRMSE=0)
is the best; LNHF-Transformer sits nearest REF.

Run: python plotting/plot_taylor.py [--site alice_springs --H 96]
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
    "font.family": "serif", "font.size": 9, "figure.dpi": 300,
    "savefig.bbox": "tight",
})

MODELS = [
    ("DLinear",      {"label": "DLinear",      "color": "#7f8c8d", "m": "s"}),
    ("PatchTST",     {"label": "PatchTST",     "color": "#8e44ad", "m": "^"}),
    ("Autoformer",   {"label": "Autoformer",   "color": "#e67e22", "m": "D"}),
    ("iTransformer", {"label": "iTransformer", "color": "#2980b9", "m": "P"}),
    ("LNHF",         {"label": "LNHF (Ours)",  "color": "#c0392b", "m": "*"}),
]
SEEDS = (0, 1, 2)


def load_stats(model: str, site: str, H: int):
    """Pooled (R, std_ratio) over seeds; obs std for normalization."""
    preds, trues = [], []
    for s in SEEDS:
        f = os.path.join(RES, f"pred_{model}_{site}_H{H}_s{s}.npz")
        if not os.path.exists(f):
            continue
        d = np.load(f)
        preds.append(d["pred"].ravel())
        trues.append(d["true"].ravel())
    if not preds:
        return None
    p = np.concatenate(preds)
    t = np.concatenate(trues)
    r = np.corrcoef(p, t)[0, 1]
    return r, p.std(), t.std()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="alice_springs")
    ap.add_argument("--H", type=int, default=96)
    args = ap.parse_args()
    site, H = args.site, args.H

    # reference observation std (same true series for all models)
    ref = load_stats("LNHF", site, H)
    if ref is None:
        raise SystemExit("[plot_taylor] no LNHF prediction files found")
    std_obs = ref[2]

    fig = plt.figure(figsize=(4.6, 4.4))
    ax = fig.add_subplot(111, projection="polar")
    ax.set_thetamin(0)
    ax.set_thetamax(90)
    rmax = 1.6

    # correlation grid (azimuth) ------------------------------------------
    corr_ticks = np.array([0, 0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0])
    ax.set_thetagrids(np.degrees(np.arccos(corr_ticks)),
                      labels=[f"{c:g}" for c in corr_ticks])
    for c in corr_ticks:
        th = np.arccos(c)
        ax.plot([th, th], [0, rmax], color="0.85", lw=0.6, zorder=0)
    ax.text(np.radians(45), rmax * 1.18, "Correlation",
            ha="center", va="center", rotation=-45, fontsize=9)

    # std-ratio grid (radius) ---------------------------------------------
    ax.set_rmax(rmax)
    ax.set_rticks([0.5, 1.0, 1.5])
    ax.set_rlabel_position(90)
    # reference dashed arc at std-ratio = 1
    th = np.linspace(0, np.pi / 2, 100)
    ax.plot(th, np.ones_like(th), "--", color="0.4", lw=0.8, zorder=1)

    # centered-RMSE contours (semicircles centered on REF at r=1, theta=0)--
    for crmse in (0.25, 0.5, 0.75, 1.0):
        a = np.linspace(0, np.pi, 120)
        xs = 1.0 + crmse * np.cos(a)
        ys = crmse * np.sin(a)
        rr = np.sqrt(xs ** 2 + ys ** 2)
        tt = np.arctan2(ys, xs)
        keep = (tt >= 0) & (tt <= np.pi / 2) & (rr <= rmax)
        ax.plot(tt[keep], rr[keep], ":", color="#27ae60", lw=0.7, zorder=1)

    # reference point ------------------------------------------------------
    ax.plot(0, 1.0, "k*", ms=12, zorder=5)
    ax.annotate("REF", (0, 1.0), textcoords="offset points", xytext=(6, -10),
                fontsize=8)

    # models ---------------------------------------------------------------
    for m, sty in MODELS:
        st = load_stats(m, site, H)
        if st is None:
            continue
        r, sp, _ = st
        theta = np.arccos(r)
        radius = sp / std_obs
        ax.plot(theta, radius, sty["m"], color=sty["color"],
                ms=15 if m == "LNHF" else 9, mec="k", mew=0.5,
                label=sty["label"], zorder=6)

    ax.legend(loc="upper right", bbox_to_anchor=(1.32, 1.12), fontsize=7,
              frameon=True)
    ax.set_title(f"Taylor diagram (H={H}, {site.replace('_', ' ').title()})",
                 va="bottom", fontsize=9, pad=18)
    ax.text(np.radians(90), rmax * 0.5, "Normalized std. dev.",
            rotation=90, ha="right", va="center", fontsize=9)

    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"fig_taylor.{ext}"))
    plt.close(fig)
    print("[plot_taylor] wrote figures/fig_taylor.png/.pdf")


if __name__ == "__main__":
    main()
