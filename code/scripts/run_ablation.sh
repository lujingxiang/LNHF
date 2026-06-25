#!/usr/bin/env bash
# Ablation sweep (paper Table II): 4 LNHF variants @ H=48 x 3 seeds.
#   LNHF_NO_CORR  : raw ERA5, no correction module
#   LNHF_NO_HIST  : drop PatchTST historical branch
#   LNHF_NO_FUT   : drop iTransformer future branch
#   LNHF_CONCAT   : replace cross-attention with concatenation fusion
# (Full LNHF @ H=48 comes from the main sweep; reuse it as the reference row.)
#
# Usage: bash scripts/run_ablation.sh   [SITE=alice_springs]
set -euo pipefail
cd "$(dirname "$0")/.."

SITE="${SITE:-alice_springs}"
VARIANTS="${VARIANTS:-LNHF_NO_CORR LNHF_NO_HIST LNHF_NO_FUT LNHF_CONCAT}"
H="${H:-48}"
SEEDS="${SEEDS:-0 1 2}"
LOG="results/run_ablation_${SITE}.log"

echo "[run_ablation] site=$SITE variants=($VARIANTS) H=$H seeds=($SEEDS)" | tee -a "$LOG"
for model in $VARIANTS; do
  for s in $SEEDS; do
    echo "=== $model $SITE H=$H seed=$s @ $(date +%H:%M:%S) ===" | tee -a "$LOG"
    python -m exp.exp_lnhf --site "$SITE" --model "$model" \
      --pred_len "$H" --seed "$s" 2>&1 | tee -a "$LOG"
  done
done
echo "[run_ablation] done -> results/metrics.csv" | tee -a "$LOG"
