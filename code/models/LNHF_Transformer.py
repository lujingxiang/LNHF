"""LNHF-Transformer (paper Section III).

Lead-time-aware NWP correction + heterogeneous dual-branch encoder
(PatchTST historical / iTransformer future) + cross-attention fusion.

Config switches (for the ablation study, paper Table II) let one class cover
every variant:
    use_correction   : Eq. 2-4 NWP correction module      (w/o NWP-Corr)
    use_hist_branch  : PatchTST historical branch          (w/o Hist-Branch)
    use_fut_branch   : iTransformer future branch          (w/o Fut-Branch)
    fusion           : "cross" | "concat"                  (w/ Concat-Fusion)
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn as nn


@dataclass
class LNHFConfig:
    seq_len: int = 168          # L
    pred_len: int = 96          # H
    c_hist: int = 5             # C+1 historical channels (power + wx)
    c_wx: int = 4               # historical meteorological subset (for corr)
    m_nwp: int = 7              # M ERA5 variables
    patch_len: int = 24         # P
    d_model: int = 128          # d
    d_corr: int = 64            # correction bottleneck
    n_heads: int = 8
    d_ff: int = 256
    e_layers: int = 2
    dropout: float = 0.1
    # ablation switches
    use_correction: bool = True
    use_hist_branch: bool = True
    use_fut_branch: bool = True
    fusion: str = "cross"       # "cross" | "concat"


# ── NWP correction module (Eq. 2-4) ──────────────────────────────
class NWPCorrection(nn.Module):
    """Predicts a lead-time-indexed additive bias correction for raw NWP,
    conditioned on raw NWP and historical meteorological context."""

    def __init__(self, cfg: LNHFConfig):
        super().__init__()
        self.proj_hist = nn.Linear(cfg.seq_len, cfg.pred_len)  # Linear_{L->H}
        # NOTE: historical wx has c_wx channels; we project the M-channel NWP
        # context from the c_wx history via a channel map so concat is on M.
        self.wx_to_m = nn.Linear(cfg.c_wx, cfg.m_nwp)
        self.mlp = nn.Sequential(
            nn.Linear(2 * cfg.m_nwp, cfg.d_corr),
            nn.GELU(),
            nn.Linear(cfg.d_corr, cfg.m_nwp),
        )

    def forward(self, x_nwp: torch.Tensor, x_hist_wx: torch.Tensor):
        # x_nwp: [B, H, M]; x_hist_wx: [B, L, c_wx]
        z = self.proj_hist(x_hist_wx.transpose(1, 2)).transpose(1, 2)  # [B,H,c_wx]
        z = self.wx_to_m(z)                                            # [B,H,M]
        delta = self.mlp(torch.cat([x_nwp, z], dim=-1))               # [B,H,M]
        return x_nwp + delta


# ── Historical branch: PatchTST encoder ──────────────────────────
class PatchTSTBranch(nn.Module):
    def __init__(self, cfg: LNHFConfig):
        super().__init__()
        self.P = cfg.patch_len
        self.n_patch = cfg.seq_len // cfg.patch_len  # N_p
        self.value_embed = nn.Linear(cfg.patch_len, cfg.d_model)
        self.pos = nn.Parameter(
            torch.randn(1, cfg.c_hist * self.n_patch, cfg.d_model) * 0.02)
        layer = nn.TransformerEncoderLayer(
            cfg.d_model, cfg.n_heads, cfg.d_ff, cfg.dropout,
            activation="gelu", batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, cfg.e_layers)

    def forward(self, x_hist: torch.Tensor) -> torch.Tensor:
        # x_hist: [B, L, c_hist] -> patch tokens [B, c_hist*N_p, d]
        B, L, C = x_hist.shape
        x = x_hist.transpose(1, 2)                       # [B, C, L]
        x = x.unfold(-1, self.P, self.P)                 # [B, C, N_p, P]
        x = x.reshape(B, C * self.n_patch, self.P)       # [B, C*N_p, P]
        x = self.value_embed(x) + self.pos               # [B, C*N_p, d]
        return self.encoder(x)


# ── Future branch: iTransformer encoder ──────────────────────────
class ITransformerBranch(nn.Module):
    def __init__(self, cfg: LNHFConfig):
        super().__init__()
        self.var_embed = nn.Linear(cfg.pred_len, cfg.d_model)  # W_var: H -> d
        layer = nn.TransformerEncoderLayer(
            cfg.d_model, cfg.n_heads, cfg.d_ff, cfg.dropout,
            activation="gelu", batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, cfg.e_layers)

    def forward(self, x_nwp: torch.Tensor) -> torch.Tensor:
        # x_nwp: [B, H, M] -> variable tokens [B, M, d]
        v = x_nwp.transpose(1, 2)            # [B, M, H]
        u = self.var_embed(v)                # [B, M, d]
        return self.encoder(u)


# ── Full model ───────────────────────────────────────────────────
class Model(nn.Module):
    def __init__(self, cfg: LNHFConfig):
        super().__init__()
        self.cfg = cfg
        if cfg.use_correction:
            self.correction = NWPCorrection(cfg)
        if cfg.use_hist_branch:
            self.hist_branch = PatchTSTBranch(cfg)
        if cfg.use_fut_branch:
            self.fut_branch = ITransformerBranch(cfg)

        d = cfg.d_model
        if cfg.use_hist_branch and cfg.use_fut_branch and cfg.fusion == "cross":
            self.cross = nn.MultiheadAttention(
                d, cfg.n_heads, dropout=cfg.dropout, batch_first=True)
            # Gated residual fusion: keep the (dominant) future-NWP representation
            # and ADD the cross-attention readout of history, instead of replacing
            # it. Gate starts at 0 so training begins from the future-only solution
            # (the strong floor) and learns to admit history only where it helps.
            self.fuse_gate = nn.Parameter(torch.zeros(1))
            head_in = cfg.m_nwp * d           # flatten M future tokens
        elif cfg.use_hist_branch and cfg.use_fut_branch:  # concat fusion
            self.fuse = nn.Linear(d, d)
            head_in = d                        # mean-pooled concat
        elif cfg.use_hist_branch:              # hist only
            head_in = cfg.c_hist * (cfg.seq_len // cfg.patch_len) * d
        else:                                  # fut only
            head_in = cfg.m_nwp * d

        self.head = nn.Sequential(
            nn.Linear(head_in, cfg.d_ff),
            nn.GELU(),
            nn.Linear(cfg.d_ff, cfg.pred_len),
        )

    def forward(self, x_hist: torch.Tensor, x_nwp: torch.Tensor,
                return_attn: bool = False):
        cfg = self.cfg
        attn = None

        # NWP correction (Eq. 2)
        if cfg.use_fut_branch:
            nwp = x_nwp
            if cfg.use_correction:
                x_hist_wx = x_hist[..., 1:1 + cfg.c_wx]   # drop power channel
                nwp = self.correction(x_nwp, x_hist_wx)
            h_fut = self.fut_branch(nwp)                  # [B, M, d]
        if cfg.use_hist_branch:
            h_hist = self.hist_branch(x_hist)             # [B, C*N_p, d]

        # Fusion
        if cfg.use_hist_branch and cfg.use_fut_branch:
            if cfg.fusion == "cross":
                z, attn_w = self.cross(h_fut, h_hist, h_hist,
                                       need_weights=return_attn)
                h = h_fut + self.fuse_gate * z            # gated residual
                feat = h.flatten(1)                       # [B, M*d]
                attn = attn_w
            else:  # concat fusion
                pooled = torch.cat([h_hist.mean(1), h_fut.mean(1)], dim=-1)
                feat = self.fuse(pooled.view(pooled.size(0), 2, -1).mean(1))
        elif cfg.use_hist_branch:
            feat = h_hist.flatten(1)
        else:
            feat = h_fut.flatten(1)

        y = self.head(feat)                               # [B, H]
        if return_attn:
            return y, attn
        return y
