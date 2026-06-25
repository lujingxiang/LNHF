"""TSLib baseline adapter for the LNHF-Transformer comparison (paper Table I).

Wraps unmodified Time-Series-Library models behind the dual-input signature the
LNHF harness uses, ``forward(x_hist, x_nwp) -> [B, H]``, so every baseline is
trained and evaluated through the exact same loop, loss and metrics.

Fair NWP feeding (paper: NWP enters baselines "via feature concatenation as a
known covariate"): the future NWP window ``x_nwp [B, H, M]`` is aligned onto the
history grid by fixed linear interpolation and concatenated channel-wise with
the historical ``[power, ghi, temp]``. The shared encoder therefore sees one
``[B, L, C+1+M]`` series; the power channel (index 0) of the ``H``-step forecast
is the prediction. This keeps each TSLib model untouched while giving baselines
the same information LNHF receives.

Native TSLib coverage: DLinear / Autoformer / PatchTST / iTransformer are wired
now (step 5). TemporalFusionTransformer also ships in TSLib and LSTM is a small
custom module -- both added later as the remaining two baselines.
"""
from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import torch
import torch.nn as nn
import torch.nn.functional as F

from models.LNHF_Transformer import LNHFConfig

# import unmodified TSLib model definitions
_TSLIB = os.path.join(os.path.dirname(__file__), "..", "TSLib")
if _TSLIB not in sys.path:
    sys.path.insert(0, _TSLIB)

_TSLIB_MODELS = {
    "DLINEAR": "DLinear",
    "AUTOFORMER": "Autoformer",
    "PATCHTST": "PatchTST",
    "ITRANSFORMER": "iTransformer",
}


def _ensure_tslib_utils() -> None:
    """Register the TSLib ``utils`` submodules its layers import.

    This project ships its own implicit ``utils`` namespace package (config,
    metrics), so TSLib's ``utils.masking`` / ``utils.timefeatures`` are not on
    its search path. We load them by file path under their full dotted names;
    Python's ``sys.modules`` cache then satisfies ``from utils.X import ...``
    without disturbing this project's ``utils.config`` / ``utils.metrics``.
    """
    import importlib.util

    for stem in ("masking", "timefeatures"):
        full = f"utils.{stem}"
        if full in sys.modules:
            continue
        path = os.path.join(_TSLIB, "utils", f"{stem}.py")
        spec = importlib.util.spec_from_file_location(full, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[full] = mod
        spec.loader.exec_module(mod)


def _load_tslib_model(stem: str):
    """Import ``TSLib/models/<stem>.py`` by file path.

    TSLib root is on ``sys.path`` so the model's internal ``from layers...``
    imports resolve; we load by path (not module name) to avoid clashing with
    this project's own ``models`` package.
    """
    import importlib.util

    _ensure_tslib_utils()
    path = os.path.join(_TSLIB, "models", f"{stem}.py")
    spec = importlib.util.spec_from_file_location(f"tslib_{stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tslib_configs(cfg: LNHFConfig, enc_in: int) -> SimpleNamespace:
    """Superset of config fields the four TSLib models read."""
    return SimpleNamespace(
        task_name="long_term_forecast",
        seq_len=cfg.seq_len,
        label_len=cfg.pred_len // 2,
        pred_len=cfg.pred_len,
        enc_in=enc_in,
        dec_in=enc_in,
        c_out=enc_in,
        d_model=cfg.d_model,
        n_heads=cfg.n_heads,
        e_layers=cfg.e_layers,
        d_layers=1,
        d_ff=cfg.d_ff,
        factor=3,
        dropout=cfg.dropout,
        embed="timeF",
        freq="h",
        activation="gelu",
        output_attention=False,
        moving_avg=25,
        distil=True,
        # PatchTST-specific
        patch_len=cfg.patch_len,
        stride=cfg.patch_len,
    )


class TSLibBaseline(nn.Module):
    """Adapt a TSLib forecasting model to ``forward(x_hist, x_nwp) -> [B, H]``."""

    def __init__(self, name: str, cfg: LNHFConfig):
        super().__init__()
        key = name.upper()
        if key not in _TSLIB_MODELS:
            raise KeyError(f"unknown TSLib baseline '{name}'")
        mod = _load_tslib_model(_TSLIB_MODELS[key])
        self.enc_in = cfg.c_hist + cfg.m_nwp           # power+wx + NWP = 10
        self.seq_len = cfg.seq_len
        self.pred_len = cfg.pred_len
        self.net = mod.Model(_tslib_configs(cfg, self.enc_in))

    def forward(self, x_hist: torch.Tensor, x_nwp: torch.Tensor) -> torch.Tensor:
        # x_hist: [B, L, C+1]   x_nwp: [B, H, M]
        # Align future NWP onto the history grid as a fixed known covariate
        # (non-learnable interpolation -> x_enc carries no grad, so TSLib's
        # in-place non-stationary normalization stays autograd-safe).
        nwp_l = F.interpolate(x_nwp.transpose(1, 2), size=self.seq_len,
                              mode="linear", align_corners=False).transpose(1, 2)
        x_enc = torch.cat([x_hist, nwp_l], dim=-1)                     # [B, L, enc_in]
        # x_dec = [label_len + pred_len, enc_in]; ignored by DLinear/PatchTST,
        # consumed (as zeros) by Autoformer's series-decomposition decoder init.
        x_dec = torch.zeros(x_enc.size(0), self.pred_len + self.pred_len // 2,
                            self.enc_in, device=x_enc.device)
        out = self.net(x_enc, None, x_dec, None)        # [B, H, c_out]
        return out[..., 0]                              # power channel -> [B, H]


def build_baseline(name: str, cfg: LNHFConfig) -> nn.Module:
    return TSLibBaseline(name, cfg)
