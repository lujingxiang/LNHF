"""Dual-input PV dataset for LNHF-Transformer.

Each sample provides the two structurally distinct inputs the model needs
(paper Eq. 1):
    x_hist : [L, C+1]  historical power + co-located meteorology
    x_nwp  : [H, M]    future ERA5 NWP aligned to the prediction window
    y      : [H]       future power (target)

Normalization uses TRAIN-set z-score statistics (stored in <site>_meta.json),
applied to every split to prevent leakage. Power target is returned both
normalized (for the loss) and with its stats (for inverse-transform at eval).

A sliding window anchored at history-start `s` yields:
    hist  = rows[s : s+L]
    nwp/y = rows[s+L : s+L+H]
Samples are assigned to a split when their *target* window lies entirely
within that split's row range (history may reach into earlier rows, which is
realistic at inference time).
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from utils.config import HIST_COLS, NWP_COLS, POWER_COL

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data_processed")


class PVDualDataset(Dataset):
    def __init__(self, site: str, flag: str, seq_len: int, pred_len: int,
                 baseline_concat: bool = False):
        assert flag in ("train", "val", "test")
        self.L, self.H = seq_len, pred_len
        self.flag = flag
        # NWP appended to history as known-future covariate for concat-style
        # baselines (paper: "predominant strategy is feature concatenation").
        self.baseline_concat = baseline_concat

        df = pd.read_csv(os.path.join(DATA_DIR, f"{site}.csv"), index_col=0)
        with open(os.path.join(DATA_DIR, f"{site}_meta.json")) as f:
            self.meta = json.load(f)
        stats = self.meta["norm_stats"]

        def z(cols):
            m = np.array([stats[c]["mean"] for c in cols], dtype=np.float32)
            s = np.array([stats[c]["std"] for c in cols], dtype=np.float32)
            return m, s

        self.hist = df[HIST_COLS].to_numpy(np.float32)
        self.nwp = df[NWP_COLS].to_numpy(np.float32)
        self.power = df[POWER_COL].to_numpy(np.float32)
        hm, hs = z(HIST_COLS)
        nm, ns = z(NWP_COLS)
        self.hist = (self.hist - hm) / hs
        self.nwp = (self.nwp - nm) / ns
        self.p_mean = stats[POWER_COL]["mean"]
        self.p_std = stats[POWER_COL]["std"]
        self.power_n = (self.power - self.p_mean) / self.p_std

        n = len(df)
        n_tr, n_va = self.meta["n_train"], self.meta["n_val"]
        # target-window row range [lo, hi) for this split
        if flag == "train":
            lo, hi = 0, n_tr
        elif flag == "val":
            lo, hi = n_tr, n_tr + n_va
        else:
            lo, hi = n_tr + n_va, n
        # valid history-start indices s such that target [s+L, s+L+H) in [lo,hi)
        s_min = max(0, lo - self.L)
        s_max = hi - self.L - self.H
        self.starts = list(range(s_min, s_max + 1))

    def __len__(self) -> int:
        return len(self.starts)

    def inverse_power(self, y_n: torch.Tensor) -> torch.Tensor:
        return y_n * self.p_std + self.p_mean

    def __getitem__(self, i: int):
        s = self.starts[i]
        h0, h1 = s, s + self.L
        f0, f1 = s + self.L, s + self.L + self.H
        x_hist = self.hist[h0:h1]            # [L, C+1]
        x_nwp = self.nwp[f0:f1]              # [H, M]
        y = self.power_n[f0:f1]             # [H]
        if self.baseline_concat:
            # pad NWP to align channel-wise with a single shared encoder:
            # historical (power+wx) over L, plus future NWP over H -> caller
            # concatenates along time. We return both; baseline wrapper builds
            # the concatenated tensor it expects.
            return (torch.from_numpy(x_hist), torch.from_numpy(x_nwp),
                    torch.from_numpy(y))
        return (torch.from_numpy(x_hist), torch.from_numpy(x_nwp),
                torch.from_numpy(y))
