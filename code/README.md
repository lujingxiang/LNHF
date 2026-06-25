# LNHF-Transformer — Experiment Code

Implementation of the LNHF-Transformer paper pipeline. See `../plan.md` for
the full 8-step roadmap.

## Status
- [x] Step 1: data download (`scripts/download_dkasc.py`, `download_era5.py`) + preprocessing (`scripts/preprocess.py`)
- [x] Step 2: dual-input loader (`data_provider/data_loader_pv.py`) + TSLib clone (`TSLib/`)
- [x] Step 3: NWP correction module + iTransformer future branch (`models/LNHF_Transformer.py`)
- [x] Step 4: cross-attention fusion + head + training harness (`exp/exp_lnhf.py`) + **smoke test passed**
- [x] **CHECKPOINT cleared — running on NVIDIA 3090 (24GB), torch 2.5.1+cu124**
- [~] Step 5: baselines — DLinear/Autoformer/PatchTST/iTransformer wired via TSLib
      adapter (`models/baselines.py`). **Alice main sweep DONE: 45 runs (5 models x
      3H x 3 seeds), 0 fail** -> `results/metrics.csv`. Parallel via
      `scripts/run_parallel.py` (5 concurrent, 99% GPU). TFT/LSTM still to build;
      Yulara confirmation still to run.
- [x] Step 6: ablation study (12 runs @H=48 + H=24/96 extension; gated-fusion
      consistency re-runs). Finding: future-NWP branch dominant (+73%), hist
      branch neutral, cross-attn>concat (+5%), correction marginal (+1-2%,
      reanalysis near-truth).
- [x] Step 7: figures — `plotting/make_figures.py` -> `../figures/*.png`
      (framework, correction, prediction, attention, results_bar).
- [~] Step 8: paper backfilled — Table 1/2 filled, figures inserted, sites 2,
      GPU 3090, author/funding/contrib, narrative rewritten to match data,
      ERA5-reanalysis caveat strengthened. REMAINING: 7 references.bib entries
      marked "[To be verified]" (need real DOI/vol/pages); no LaTeX toolchain
      installed here to compile-test.

## Quick start
```bash
pip install -r requirements.txt

# Validate pipeline on synthetic data (CPU, no real data needed):
python scripts/make_synthetic.py --all
python -m exp.exp_lnhf --site alice_springs --model LNHF --pred_len 96 --smoke

# Real data (run early — ERA5 CDS is queued/slow):
python scripts/download_dkasc.py --all
python scripts/download_era5.py --all      # needs ~/.cdsapirc
python scripts/preprocess.py --all

# Full training (GPU):
python -m exp.exp_lnhf --site alice_springs --model LNHF --pred_len 96 --seed 0
```

## Ablation variants (step 6)
`--model` accepts: `LNHF`, `LNHF_NO_CORR`, `LNHF_NO_HIST`, `LNHF_NO_FUT`, `LNHF_CONCAT`.

## Notes
- Data layer uses **train-set z-score stats only** (in `<site>_meta.json`); metrics reported on physical-unit power.
- Synthetic data (`make_synthetic.py`) is for pipeline validation only — **not** for paper results.
