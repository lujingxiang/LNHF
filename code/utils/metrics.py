"""Evaluation metrics (paper Section IV-B). Computed on physical-unit power."""
from __future__ import annotations

import numpy as np


def mae(pred, true):
    return float(np.mean(np.abs(pred - true)))


def rmse(pred, true):
    return float(np.sqrt(np.mean((pred - true) ** 2)))


def mape(pred, true, eps: float = 0.1):
    return float(100.0 * np.mean(np.abs((pred - true) / (true + eps))))


def all_metrics(pred, true):
    return {"MAE": mae(pred, true), "RMSE": rmse(pred, true),
            "MAPE": mape(pred, true)}
