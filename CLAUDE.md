# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a LaTeX IEEE journal paper project for **LNHF-Transformer** — a Lead-time-aware NWP Correction and Heterogeneous Dual-Branch Fusion Transformer for multi-step photovoltaic (PV) power forecasting. The paper targets IEEE Access or a similar IEEE journal (IEEEtran format).

## Build Commands

Compile the PDF (run from project root):
```bash
pdflatex LNHF_Transformer.tex
bibtex LNHF_Transformer
pdflatex LNHF_Transformer.tex
pdflatex LNHF_Transformer.tex
```

Or with latexmk:
```bash
latexmk -pdf LNHF_Transformer.tex
latexmk -pdf -pvc LNHF_Transformer.tex  # watch mode
```

Clean build artifacts:
```bash
latexmk -C
```

## Paper Structure

`LNHF_Transformer.tex` is the single-source paper file with these sections:
1. **Introduction** — Two gap arguments: NWP bias propagation + homogeneous encoder limitation
2. **Related Work** — DL for PV forecasting, Transformer variants, NWP correction
3. **Methodology** — Four subsections: Problem formulation → NWP Correction Module → PatchTST historical branch → iTransformer future branch → Cross-Attention Fusion → Prediction head + loss
4. **Experiments** — DKASC dataset (Alice Springs / Yulara / Tennant Creek), ERA5 NWP, six baselines, ablation study, visualizations
5. **Discussion** — Why it works, limitations, future work
6. **Conclusion**

`references.bib` — All citations. Entries marked `[To be verified]` need DOI/volume/page completion.

## Model Architecture

Three-module pipeline (see `documents/model-structure-1.0.md` for ASCII diagram):

1. **NWP Correction Module** — Lightweight MLP that learns ERA5 lead-time-dependent bias as a function of raw NWP + historical meteorological context (projected to horizon length H via a Linear layer, then concatenated and passed through 2-layer MLP with GELU). Trains end-to-end; no separate NWP error supervision.

2. **Heterogeneous Dual-Branch Encoder**
   - *Historical branch (PatchTST)*: Processes `X_hist ∈ R^{L×(C+1)}` with L=168 steps (1 week), patch length P=24 (1 day), yielding N_p=7 patch tokens. Captures intra-day PV periodicity.
   - *Future branch (iTransformer)*: Processes corrected NWP `X_NWP ∈ R^{H×M}` with M=7 ERA5 variables. Transposes input so each variable is a token, then applies self-attention across variables to capture inter-variable meteorological correlations.

3. **Cross-Attention Fusion** — Future weather representations (Q) retrieve analogous patterns from historical generation record (K, V). Implements explicit "future weather drives historical experience selection" pathway. Followed by a 2-layer MLP prediction head.

**Training**: Adam (lr=1e-4, cosine annealing), batch=32, early stopping patience=10, loss = 0.6·MSE + 0.4·MAE. Model dimension d=128, correction bottleneck d_corr=64.

**Data**: DKASC multi-site PV at 1-hour resolution (resampled from 5-min); ERA5 7-variable NWP at 0.25° resolution. Split: 70/10/20 train/val/test chronologically. Horizons H ∈ {24, 48, 96}.

## Current Status & Pending TODOs

The paper is a work-in-progress. See `schedule.md` for the full 8-step experimental roadmap. Critical items pending after experiments:

1. **Table 1 & 2** (`tab:main`, `tab:ablation`): All cells currently show `--`; fill with real MAE/RMSE/MAPE values after running experiments
2. **Figures 1–6**: Placeholders — generate with Python and insert via `\includegraphics` after experiments run
3. **`references.bib`**: Several entries marked `[To be verified]` need complete bibliographic details (DOI, volume, pages)
4. **Author info**: `\author` block and `\section*{Author Contributions}` contain `[Author Name]` / `[Affiliation]` placeholders — fill from `documents/author-info.md`
5. **Funding**: `\section*{Funding}` currently states no grant received — update if applicable from `documents/author-info.md`
6. **GitHub URL**: `[GitHub URL upon acceptance]` in Data Availability Statement

## Key Files

| File | Purpose |
|------|---------|
| `LNHF_Transformer.tex` | Main paper (single source) |
| `references.bib` | BibTeX citations |
| `schedule.md` | Experimental roadmap (Chinese) |
| `documents/model-structure-1.0.md` | ASCII architecture diagram |
| `documents/author-info.md` | Author names, affiliations, grant numbers |
