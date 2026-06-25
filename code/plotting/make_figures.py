"""Generate the four paper figures from experiment outputs.

Outputs 300-dpi PNGs to ../../figures/ (referenced by LNHF_Transformer.tex):
  fig_results_bar.png   - MAE by model x horizon (Alice)        [from metrics.csv]
  fig_prediction.png    - LNHF vs best baseline vs truth, 4-day  [from pred_*.npz]
  fig_correction.png    - raw vs corrected ERA5 vs measured       [LNHF checkpoint]
  fig_attention.png     - cross-attention heatmap                 [LNHF checkpoint]

IEEE-friendly style (serif, no non-ASCII fonts, column-width sizing).
Run: python plotting/make_figures.py
"""
from __future__ import annotations

import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIG = os.path.join(ROOT, "..", "figures")
RES = os.path.join(ROOT, "results")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 9, "axes.grid": True,
    "grid.alpha": 0.3, "figure.dpi": 300, "savefig.bbox": "tight",
})
SITE = "alice_springs"
MODEL_ORDER = ["LNHF", "iTransformer", "DLinear", "PatchTST", "Autoformer"]
COLORS = {"LNHF": "#c0392b", "iTransformer": "#2980b9", "DLinear": "#27ae60",
          "PatchTST": "#8e44ad", "Autoformer": "#e67e22"}


# ── Fig 1: MAE bar chart ─────────────────────────────────────────
def fig_results_bar():
    df = pd.read_csv(os.path.join(RES, "metrics.csv"))
    df = df[df.site == SITE]
    horizons = [24, 48, 96]
    x = np.arange(len(horizons))
    w = 0.16
    fig, ax = plt.subplots(figsize=(5.0, 2.6))
    for k, m in enumerate(MODEL_ORDER):
        vals = [df[(df.model == m) & (df.pred_len == H)].MAE.mean()
                for H in horizons]
        ax.bar(x + (k - 2) * w, vals, w, label=m, color=COLORS[m])
    ax.set_xticks(x)
    ax.set_xticklabels([f"H={H}" for H in horizons])
    ax.set_ylabel("MAE (kW)")
    ax.set_title("Forecasting error by horizon (Alice Springs)")
    ax.legend(ncol=3, fontsize=7, loc="upper left")
    fig.savefig(os.path.join(FIG, "fig_results_bar.png"))
    plt.close(fig)
    print("[fig] results_bar")


# ── Fig 2: prediction vs truth ───────────────────────────────────
def fig_prediction():
    H = 96
    lnhf = np.load(os.path.join(RES, f"pred_LNHF_{SITE}_H{H}_s0.npz"))
    base = np.load(os.path.join(RES, f"pred_iTransformer_{SITE}_H{H}_s0.npz"))
    true = lnhf["true"]
    # pick a window with a strong ramp (high day-to-day variability)
    i = int(np.argmax(true.std(axis=1)))
    t = np.arange(H)
    fig, ax = plt.subplots(figsize=(5.0, 2.4))
    ax.plot(t, true[i], "k-", lw=1.6, label="Ground truth")
    ax.plot(t, lnhf["pred"][i], color=COLORS["LNHF"], lw=1.3, label="LNHF (ours)")
    ax.plot(t, base["pred"][i], color=COLORS["iTransformer"], lw=1.0,
            ls="--", label="iTransformer")
    ax.set_xlabel("Lead time (hours)")
    ax.set_ylabel("PV power (kW)")
    ax.set_title("4-day forecast vs ground truth")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "fig_prediction.png"))
    plt.close(fig)
    print("[fig] prediction")


# ── load a trained LNHF model + one test sample ──────────────────
def _load_lnhf(H=96):
    from models.LNHF_Transformer import Model, LNHFConfig
    from data_provider.data_loader_pv import PVDualDataset
    from utils.config import SEQ_LEN, PATCH_LEN, HIST_COLS, M
    cfg = LNHFConfig(seq_len=SEQ_LEN, pred_len=H, c_hist=len(HIST_COLS),
                     c_wx=len(HIST_COLS) - 1, m_nwp=M, patch_len=PATCH_LEN,
                     d_model=128, d_corr=64, d_ff=256)
    model = Model(cfg)
    sd = torch.load(os.path.join(RES, f"ckpt_LNHF_{SITE}_H{H}_s0.pt"),
                    map_location="cpu")
    model.load_state_dict(sd)
    model.eval()
    ds = PVDualDataset(SITE, "test", SEQ_LEN, H)
    return model, cfg, ds


# ── Fig 3: NWP correction effect ─────────────────────────────────
def fig_correction():
    H = 96
    model, cfg, ds = _load_lnhf(H)
    # choose a sample; SSRD is NWP channel 0, measured GHI is hist channel 1
    i = len(ds) // 2
    x_hist, x_nwp, _ = ds[i]
    with torch.no_grad():
        corrected = model.correction(x_nwp.unsqueeze(0),
                                     x_hist[:, 1:1 + cfg.c_wx].unsqueeze(0))[0]
    raw_ssrd = x_nwp[:, 0].numpy()          # normalized ERA5 irradiance
    cor_ssrd = corrected[:, 0].numpy()
    # measured future irradiance over the same window (normalized ghi)
    s = ds.starts[i]
    meas = ds.hist[s + cfg.seq_len: s + cfg.seq_len + H, 1]  # ghi col, normalized
    t = np.arange(H)
    fig, ax = plt.subplots(figsize=(5.0, 2.4))
    ax.plot(t, meas, "k-", lw=1.6, label="Measured (DKASC)")
    ax.plot(t, raw_ssrd, color="#e67e22", lw=1.0, ls="--", label="Raw ERA5")
    ax.plot(t, cor_ssrd, color=COLORS["LNHF"], lw=1.3, label="Corrected ERA5")
    ax.set_xlabel("Lead time (hours)")
    ax.set_ylabel("Irradiance (normalized)")
    ax.set_title("NWP correction vs measured irradiance")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "fig_correction.png"))
    plt.close(fig)
    print("[fig] correction")


# ── Fig 4: cross-attention heatmap ───────────────────────────────
def fig_attention():
    H = 96
    model, cfg, ds = _load_lnhf(H)
    i = len(ds) // 2
    x_hist, x_nwp, _ = ds[i]
    with torch.no_grad():
        _, attn = model(x_hist.unsqueeze(0), x_nwp.unsqueeze(0), return_attn=True)
    A = attn[0].numpy()              # [M future tokens, C*N_p hist tokens]
    nwp_lab = ["SSRD", "T2M", "D2M", "TCC", "U10", "V10", "SP"]
    fig, ax = plt.subplots(figsize=(5.0, 2.6))
    im = ax.imshow(A, aspect="auto", cmap="viridis")
    ax.set_yticks(range(len(nwp_lab)))
    ax.set_yticklabels(nwp_lab)
    ax.set_xlabel("Historical patch tokens (power/ghi/temp x 7 days)")
    ax.set_ylabel("Future NWP variable (query)")
    ax.set_title("Cross-attention weights")
    fig.colorbar(im, ax=ax, fraction=0.025)
    fig.savefig(os.path.join(FIG, "fig_attention.png"))
    plt.close(fig)
    print("[fig] attention")


# ── Fig 0: architecture schematic ────────────────────────────────
def fig_framework():
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    ax.set_xlim(0, 12); ax.set_ylim(0, 6); ax.axis("off")

    def box(x, y, w, h, text, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04",
                    linewidth=1.0, edgecolor="#333", facecolor=fc))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=8)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                    mutation_scale=11, linewidth=1.0, color="#333"))

    box(0.2, 3.7, 1.9, 1.0, r"$X_{NWP}$" + "\n[H x M]", "#fdebd0")
    box(0.2, 1.2, 1.9, 1.0, r"$X_{hist}$" + "\n[L x (C+1)]", "#d6eaf8")
    box(2.6, 3.6, 2.1, 1.2, "NWP\nCorrection", "#f5cba7")
    box(5.1, 3.6, 2.3, 1.2, "Future Branch\n(iTransformer)", "#f8c471")
    box(5.1, 1.0, 2.3, 1.2, "Historical Branch\n(PatchTST)", "#85c1e9")
    box(7.9, 2.3, 2.1, 1.6, "Gated\nCross-Attn\n(Q=fut, KV=hist)", "#d2b4de")
    box(10.3, 2.6, 1.5, 1.0, "MLP\nHead", "#a9dfbf")
    ax.text(11.05, 1.9, r"$\hat{y}$ [H]", ha="center", fontsize=9)

    arrow(2.1, 4.2, 2.6, 4.2)
    arrow(2.1, 1.7, 3.0, 1.7); arrow(3.0, 1.7, 5.1, 1.6)
    arrow(2.0, 1.9, 3.55, 3.6)            # hist context -> correction
    arrow(4.7, 4.2, 5.1, 4.2)
    arrow(7.4, 4.2, 8.95, 3.9)            # future -> cross (Q)
    arrow(7.4, 1.6, 8.95, 2.3)            # hist -> cross (KV)
    arrow(10.0, 3.1, 10.3, 3.1)
    arrow(11.05, 2.6, 11.05, 2.1)
    fig.savefig(os.path.join(FIG, "fig_framework.png"))
    plt.close(fig)
    print("[fig] framework")


if __name__ == "__main__":
    fig_framework()
    fig_results_bar()
    fig_prediction()
    fig_correction()
    fig_attention()
    print("done ->", os.path.normpath(FIG))
