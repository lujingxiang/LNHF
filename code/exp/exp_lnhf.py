"""Training / evaluation harness for LNHF-Transformer.

Implements the paper's training protocol (Section IV-B): Adam (1e-4) with
cosine annealing, composite loss 0.6*MSE + 0.4*MAE, early stopping on
validation MAE (patience 10). Metrics are reported on inverse-transformed
(physical-unit) power. A model registry allows the same harness to drive the
LNHF model and (step 5) the baselines.

Usage:
    python -m exp.exp_lnhf --site alice_springs --pred_len 96 \
        --model LNHF --seed 0 --epochs 50
    python -m exp.exp_lnhf ... --smoke      # tiny/fast end-to-end check
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from data_provider.data_loader_pv import PVDualDataset  # noqa: E402
from models.LNHF_Transformer import Model, LNHFConfig    # noqa: E402
from utils.config import SEQ_LEN, PATCH_LEN, HIST_COLS, NWP_COLS, M  # noqa: E402
from utils.metrics import all_metrics                    # noqa: E402

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")


def composite_loss(pred, true, alpha: float = 0.6):
    return alpha * nn.functional.mse_loss(pred, true) + \
        (1 - alpha) * nn.functional.l1_loss(pred, true)


def build_model(name: str, cfg: LNHFConfig) -> nn.Module:
    """Model registry. Ablation variants are encoded in the name suffix."""
    name = name.upper()
    if name == "LNHF":
        return Model(cfg)
    if name == "LNHF_NO_CORR":
        cfg.use_correction = False
        return Model(cfg)
    if name == "LNHF_NO_HIST":
        cfg.use_hist_branch = False
        return Model(cfg)
    if name == "LNHF_NO_FUT":
        cfg.use_fut_branch = False
        return Model(cfg)
    if name == "LNHF_CONCAT":
        cfg.fusion = "concat"
        return Model(cfg)
    # baselines: DLinear/Autoformer/PatchTST/iTransformer via TSLib adapter
    # (step 5). TFT/LSTM added later.
    if name in ("DLINEAR", "AUTOFORMER", "PATCHTST", "ITRANSFORMER"):
        from models.baselines import build_baseline
        return build_baseline(name, cfg)
    raise NotImplementedError(f"model '{name}' not registered yet")


def run_epoch(model, loader, device, optim=None):
    train = optim is not None
    model.train(train)
    total, n = 0.0, 0
    for x_hist, x_nwp, y in loader:
        x_hist, x_nwp, y = x_hist.to(device), x_nwp.to(device), y.to(device)
        with torch.set_grad_enabled(train):
            pred = model(x_hist, x_nwp)
            loss = composite_loss(pred, y)
        if train:
            optim.zero_grad()
            loss.backward()
            optim.step()
        total += loss.item() * len(y)
        n += len(y)
    return total / max(n, 1)


@torch.no_grad()
def evaluate(model, loader, device, ds: PVDualDataset):
    model.eval()
    preds, trues = [], []
    for x_hist, x_nwp, y in loader:
        x_hist, x_nwp = x_hist.to(device), x_nwp.to(device)
        pred = model(x_hist, x_nwp).cpu()
        preds.append(ds.inverse_power(pred).numpy())
        trues.append(ds.inverse_power(y).numpy())
    pred = np.concatenate(preds)
    true = np.concatenate(trues)
    return all_metrics(pred, true), pred, true


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="alice_springs")
    ap.add_argument("--model", default="LNHF")
    ap.add_argument("--pred_len", type=int, default=96)
    ap.add_argument("--seq_len", type=int, default=SEQ_LEN)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--batch_size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--d_model", type=int, default=128)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available()
                    else "cpu")
    ap.add_argument("--smoke", action="store_true",
                    help="tiny/fast end-to-end validation run")
    ap.add_argument("--nwp_noise", type=float, default=0.0,
                    help="controlled NWP degradation level (0 = original ERA5)")
    args = ap.parse_args()

    if args.smoke:
        args.epochs, args.batch_size, args.d_model = 1, 8, 32

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    os.makedirs(RESULTS_DIR, exist_ok=True)

    dl = lambda flag, shuffle: DataLoader(  # noqa: E731
        PVDualDataset(args.site, flag, args.seq_len, args.pred_len,
                      nwp_noise=args.nwp_noise, noise_seed=args.seed),
        batch_size=args.batch_size, shuffle=shuffle, drop_last=flag == "train")
    train_loader = dl("train", True)
    val_loader = dl("val", False)
    test_ds = PVDualDataset(args.site, "test", args.seq_len, args.pred_len,
                            nwp_noise=args.nwp_noise, noise_seed=args.seed)
    test_loader = DataLoader(test_ds, batch_size=args.batch_size)

    cfg = LNHFConfig(
        seq_len=args.seq_len, pred_len=args.pred_len,
        c_hist=len(HIST_COLS), c_wx=len(HIST_COLS) - 1, m_nwp=M,
        patch_len=PATCH_LEN, d_model=args.d_model,
        d_corr=args.d_model // 2, d_ff=args.d_model * 2)
    model = build_model(args.model, cfg).to(args.device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"[exp] model={args.model} site={args.site} H={args.pred_len} "
          f"seed={args.seed} params={n_params/1e3:.1f}K device={args.device}")

    optim = torch.optim.Adam(model.parameters(), lr=args.lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optim, args.epochs)

    best_mae, best_state, wait = float("inf"), None, 0
    for ep in range(1, args.epochs + 1):
        t0 = time.time()
        tr = run_epoch(model, train_loader, args.device, optim)
        va = run_epoch(model, val_loader, args.device)
        val_metrics, _, _ = evaluate(model, val_loader, args.device, test_ds)
        sched.step()
        print(f"  ep{ep:02d} train={tr:.4f} val_loss={va:.4f} "
              f"val_MAE={val_metrics['MAE']:.4f} ({time.time()-t0:.1f}s)")
        if val_metrics["MAE"] < best_mae:
            best_mae = val_metrics["MAE"]
            best_state = {k: v.cpu().clone()
                          for k, v in model.state_dict().items()}
            wait = 0
        else:
            wait += 1
            if wait >= args.patience:
                print(f"  early stop at epoch {ep}")
                break

    if best_state:
        model.load_state_dict(best_state)
    metrics, pred, true = evaluate(model, test_loader, args.device, test_ds)
    degrade = args.nwp_noise > 0
    tag = f"{args.model}_{args.site}_H{args.pred_len}_s{args.seed}"
    if degrade:
        tag += f"_n{args.nwp_noise}"
    print(f"[exp] TEST {tag}: " +
          " ".join(f"{k}={v:.4f}" for k, v in metrics.items()))

    if not args.smoke:
        import csv
        # One self-contained file per run -> safe for parallel execution
        # (no concurrent appends to a shared csv). Aggregate later with
        # scripts/aggregate.py. Degraded runs are isolated under
        # results/runs_degrade and results/degrade so the main experiment's
        # 126 run files / preds / ckpts are never touched.
        runs_dir = os.path.join(RESULTS_DIR,
                                "runs_degrade" if degrade else "runs")
        os.makedirs(runs_dir, exist_ok=True)
        with open(os.path.join(runs_dir, f"{tag}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "site", "pred_len", "seed",
                        "nwp_noise", "MAE", "RMSE", "MAPE"])
            w.writerow([args.model, args.site, args.pred_len, args.seed,
                        args.nwp_noise,
                        metrics["MAE"], metrics["RMSE"], metrics["MAPE"]])
        pred_dir = os.path.join(RESULTS_DIR, "degrade") if degrade else RESULTS_DIR
        os.makedirs(pred_dir, exist_ok=True)
        np.savez(os.path.join(pred_dir, f"pred_{tag}.npz"),
                 pred=pred, true=true)
        if not degrade:   # ckpts only for the main experiment (save disk)
            torch.save(model.state_dict(),
                       os.path.join(RESULTS_DIR, f"ckpt_{tag}.pt"))


if __name__ == "__main__":
    main()
