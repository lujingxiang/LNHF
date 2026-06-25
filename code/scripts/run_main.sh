#!/usr/bin/env bash
# Main comparison sweep (paper Table I): LNHF + 4 TSLib baselines,
# 3 horizons x 3 seeds. Alice Springs full; Yulara to confirm the trend.
# (Tennant Creek dropped: no DKASC PV data -> 2 sites; TFT/LSTM added later.)
#
# Usage:
#   bash scripts/run_main.sh                 # Alice, all models
#   SITE=yulara bash scripts/run_main.sh     # Yulara
#   MODELS="LNHF DLinear" bash scripts/run_main.sh   # subset
set -euo pipefail
cd "$(dirname "$0")/.."

SITE="${SITE:-alice_springs}"
MODELS="${MODELS:-LNHF DLinear PatchTST iTransformer Autoformer}"
HORIZONS="${HORIZONS:-24 48 96}"
SEEDS="${SEEDS:-0 1 2}"
LOG="results/run_main_${SITE}.log"

echo "[run_main] site=$SITE models=($MODELS) H=($HORIZONS) seeds=($SEEDS)" | tee -a "$LOG"
for model in $MODELS; do
  for H in $HORIZONS; do
    for s in $SEEDS; do
      echo "=== $model $SITE H=$H seed=$s @ $(date +%H:%M:%S) ===" | tee -a "$LOG"
      python -m exp.exp_lnhf --site "$SITE" --model "$model" \
        --pred_len "$H" --seed "$s" 2>&1 | tee -a "$LOG"
    done
  done
done
echo "[run_main] done -> results/metrics.csv" | tee -a "$LOG"
