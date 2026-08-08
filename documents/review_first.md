═══════════════════════════════════════════════

PHASE 1 — 五路并行独立评审

⚠️ IRON RULE: 各评审员独立作业，互不参考

═══════════════════════════════════════════════

---
📋 REVIEW REPORT #0 — Editor-in-Chief

Reviewer: Dr. Elena Vasquez, Associate Editor, IEEE Access
Manuscript: LNHF-Transformer for Multi-Step PV Power Forecasting

---
Phase 1a — Paper-Blind Pre-Commitment

Scoring plan (committed before reading paper):

┌──────────────────────────┬────────┬─────────────────────────────────────────────────────────────────────────────┐
│        Dimension         │ Weight │                          What "Accept" looks like                           │
├──────────────────────────┼────────┼─────────────────────────────────────────────────────────────────────────────┤
│ Journal fit &            │ 20%    │ Clear practical relevance to IEEE Access readership; addressed gap is real  │
│ significance             │        │ and timely                                                                  │
├──────────────────────────┼────────┼─────────────────────────────────────────────────────────────────────────────┤
│ Contribution clarity     │ 20%    │ ≥2 clearly delineated, independently verifiable contributions               │
├──────────────────────────┼────────┼─────────────────────────────────────────────────────────────────────────────┤
│ Experimental support     │ 25%    │ Results directly validate each claimed contribution; baselines are fair     │
├──────────────────────────┼────────┼─────────────────────────────────────────────────────────────────────────────┤
│ Reproducibility          │ 20%    │ Dataset public, code promised, hyperparameters fully specified              │
├──────────────────────────┼────────┼─────────────────────────────────────────────────────────────────────────────┤
│ Presentation quality     │ 15%    │ Ready for editorial copy-editing; no structural gaps                        │
└──────────────────────────┴────────┴─────────────────────────────────────────────────────────────────────────────┘

---
Phase 1b — Full Review

Summary:
This paper proposes LNHF-Transformer, targeting two stated limitations in NWP-driven PV forecasting: uncorrected NWP bias and homogeneous encoder architectures. The architecture is technically coherent and the writing is above average for IEEE Access submissions. However, several issues — one of them fundamental — must be addressed before the paper can be accepted.

---
Strengths:

1. Problem framing is well-motivated. The dual-problem framing (NWP bias + heterogeneous encoding) is logically structured, and the Introduction clearly builds the case for each contribution.
2. Architecture design is principled. Assigning PatchTST to temporal periodicity and iTransformer to inter-variable correlation is a technically sound rationale, not arbitrary.
3. Quantitative gains are substantial. 26–29% MAE reduction over a strong baseline (iTransformer) is well beyond noise at the reported scale.
4. The paper is unusually self-aware. The Discussion's acknowledgment of ERA5 reanalysis limitations is more candid than typical in this subfield — though as I note below, this candor does not fully resolve the scientific concern.

---
Weaknesses:

[W-EIC-1] MAJOR: The ERA5-as-future-input scenario is not an operational forecasting setting

The paper uses ERA5 reanalysis data as the "future NWP input" over the forecast horizon. ERA5 is a retrospective reanalysis product that assimilates observations from the target period itself, making it substantially more accurate than any forecast product that would be available at prediction time. Operationally, a forecaster at time t cannot access ERA5 data for t+1 through t+H — they would use a numerical forecast (ECMWF HRES, GFS, etc.) that carries genuine forecast uncertainty.

The paper acknowledges this in Section 5.1 ("ERA5 reanalysis approximates a near-perfect forecast, these results characterize the architecture's upper-bound behavior") and frames it as a limitation. However, this concession is insufficient because: (a) the title and abstract present this as a practical PV forecasting system, not an upper-bound architectural study; (b) the ablation results show the correction module contributes only ~1% MAE reduction when ERA5 is used — but the correction module is Contribution 1; (c) without operational NWP experiments, the paper cannot support claims about the effectiveness of the lead-time-aware correction module under the conditions that motivated its design.

Required action: Either (i) add experiments with an actual operational forecast product (ECMWF HRES, GFS, or at minimum a day-ahead persistence NWP benchmark), or (ii) reframe the paper's scope explicitly as an architectural upper-bound study, adjusting the title, abstract, contributions, and conclusions accordingly. The current hybrid framing — presenting practical results while burying the operationality caveat in the Discussion — does not meet IEEE Access standards for scientific clarity.

[W-EIC-2] MAJOR: Seven references are placeholders ([Author TBD], [Journal TBD])

Entries tft_pv2023, dtcformer2024, enhanced_itrans2024, pvclient2024, solar_cnn_lstm, yang2022nwp, and abuella2017era5 are incomplete. This means multiple claims in the Introduction and Related Work are currently unsupported by verifiable citations. This is not acceptable at submission stage.

Required action: Complete all references before resubmission. If a cited work cannot be verified, the corresponding claim must be revised.

[W-EIC-3] MODERATE: Yulara results are not reported

The main results table (Table 1) covers only Alice Springs. The paper states "Yulara exhibits the same model ordering" but provides no numerical data. If Yulara data was collected and processed, the metrics should be reported (either as a supplementary table or merged into Table 1 using a multi-site format).

[W-EIC-4] MINOR: The "gated cross-attention" terminology is inconsistent with the equations

The paper uses "gated cross-attention" and "residual gate" in Sections 3.5 and the Discussion, but Equation (7) defines standard softmax cross-attention with no gate term. The gating mechanism is never mathematically specified. Either define the gate formally or revise the terminology to match the implemented mechanism.

---
Decision Recommendation: Major Revision

Score Summary:

┌────────────────────────────┬───────────────┐
│         Dimension          │ Score (0–100) │
├────────────────────────────┼───────────────┤
│ Journal fit & significance │ 70            │
├────────────────────────────┼───────────────┤
│ Contribution clarity       │ 60            │
├────────────────────────────┼───────────────┤
│ Experimental support       │ 55            │
├────────────────────────────┼───────────────┤
│ Reproducibility            │ 65            │
├────────────────────────────┼───────────────┤
│ Presentation quality       │ 72            │
├────────────────────────────┼───────────────┤
│ Overall                    │ 64            │
└────────────────────────────┴───────────────┘

------
📋 REVIEW REPORT #1 — Methodology Reviewer

Reviewer: Prof. Jonas Müller, TU Berlin, Machine Learning for Time Series
Manuscript: LNHF-Transformer for Multi-Step PV Power Forecasting

---
Phase 1a — Paper-Blind Pre-Commitment

Scoring dimensions (committed):

┌─────────────────────────┬────────────────────────────────────────────────────────────┐
│        Dimension        │                           Focus                            │
├─────────────────────────┼────────────────────────────────────────────────────────────┤
│ Architectural soundness │ Are design choices motivated by data properties or ad hoc? │
├─────────────────────────┼────────────────────────────────────────────────────────────┤
│ Baseline fairness       │ Are all baselines given equivalent access to information?  │
├─────────────────────────┼────────────────────────────────────────────────────────────┤
│ Statistical rigor       │ Are reported improvements statistically significant?       │
├─────────────────────────┼────────────────────────────────────────────────────────────┤
│ Ablation completeness   │ Does ablation isolate each contribution?                   │
├─────────────────────────┼────────────────────────────────────────────────────────────┤
│ Reproducibility         │ Can this be re-implemented from the paper alone?           │
└─────────────────────────┴────────────────────────────────────────────────────────────┘

---
Phase 1b — Full Review

Summary:
The architecture is technically interesting and the ablation is more carefully designed than most papers at this venue. However, I have serious concerns about baseline fairness, a missing statistical significance test, and an underdefined architectural element (the "gate"). The experimental results also raise questions I cannot answer from the paper alone.

---
Strengths:

1. The heterogeneous encoder rationale is well-grounded. The argument that temporal periodicity and inter-variable correlation require different inductive biases is not just hand-waving — it maps cleanly onto the known properties of PatchTST and iTransformer. This is a principled design choice.
2. The ablation is well-structured. Testing w/o Fut-Branch, w/o Hist-Branch, w/o NWP-Corr, and w/ Concat-Fusion covers the key design axes. The 73% MAE increase from removing the future branch is a strong signal.
3. The composite loss is straightforward. MSE+MAE with α=0.6 is a reasonable choice for PV forecasting, where outlier sensitivity matters but robustness is also desired.

---
Weaknesses:

[W-M1] CRITICAL: Baseline information asymmetry — the baselines may not be implemented fairly

The paper states (Section 4.3): "Four representative baselines are evaluated, each fed the same future NWP as a known covariate (concatenated to the historical window) for fairness."

This is not fair — it is confounded. Specifically:

- iTransformer is designed to take multivariate inputs and apply variable-wise attention. When the NWP sequence (H×M) is concatenated to the historical window (L×(C+1)), the resulting input has a non-standard temporal dimension (L+H time steps) that iTransformer was not designed to handle. The "iTransformer" baseline being evaluated may not correspond to the published iTransformer architecture.
- PatchTST operates on fixed-length patches. Concatenating a future sequence of different length changes the patching structure. The PatchTST baseline with concatenated NWP is a different model from the published PatchTST.

The paper compares its LNHF model (which has a dedicated NWP-aware branch) against modified versions of the baselines that were not designed for this input structure. This is a common but methodologically problematic practice. At minimum, the authors must describe exactly how each baseline was adapted to accept future NWP, and justify that the adaptation does not disadvantage the baseline.

Required action: Provide architecture diagrams or descriptions of each modified baseline. Report ablation results that compare against a "fair" baseline variant (e.g., a two-branch iTransformer without NWP correction).

[W-M2] MAJOR: No statistical significance testing

The paper reports "mean ± standard deviation over three runs" but never tests whether the improvement over the best baseline (iTransformer) is statistically significant. For MAE at H=24: LNHF = 0.145, iTransformer = 0.205. The standard deviations are not reported in Table 1. Without the std values in the table and a formal significance test (e.g., paired t-test or Wilcoxon), the reader cannot assess whether 3 runs is sufficient to establish the reported gains.

Required action: Report ± std in Table 1 for all methods. Conduct pairwise significance tests (t-test or bootstrap CI) between LNHF-Transformer and iTransformer. Three runs is a very small sample for claiming consistent superiority — consider 5+ runs.

[W-M3] MAJOR: The "gated cross-attention" is never formally defined

This is the most technically concerning gap. The paper refers to "gated cross-attention" in Sections 1 (Contribution 3), 3.5 (heading), 4.4 (ablation discussion), 4.5 (visualization), and 5.1/5.3 (Discussion). The phrase "residual gate" appears in Section 4.4: "the residual gate learns to admit historical context only where it does not dilute the NWP signal."

However, Equation (7) defines standard scaled dot-product cross-attention with no gate:
$$\mathbf{Z} = \text{softmax}!\left(\frac{\mathbf{Q}\mathbf{K}^\top}{\sqrt{d_k}}\right)\mathbf{V}$$

There is no gate scalar, gating network, or residual connection defined anywhere in the methodology section. The "gated" behavior described in the Discussion cannot emerge from Eq. (7) alone without an explicit gating mechanism.

This is either: (a) an implementation detail that exists in the code but was omitted from the paper — in which case it must be added to the methodology section; or (b) a terminological error, where "gated" is used informally to describe the learned attention weights — in which case the text must be revised to avoid implying a dedicated gating mechanism.

Required action: Define the gate formally (equation + diagram) or remove all references to "gating" from the manuscript.

[W-M4] MAJOR: PatchTST baseline shows anomalously high MAPE

PatchTST (the single-branch historical model) achieves MAPE of 78.5–91.1%, versus DLinear's 41.5–57.0%. This is highly unusual: PatchTST is a state-of-the-art method that typically outperforms linear baselines on standard benchmarks. The pattern suggests a potential implementation issue — for example, if PatchTST is not being given access to the future NWP covariate while DLinear is, or if the patching configuration is suboptimal for the 1-hour resolution data.

Notably, the LNHF model's PatchTST branch (which processes only historical sequences, with no direct future covariate access for that branch) would be expected to perform similarly to the standalone PatchTST baseline if the branch is fairly implemented. If the standalone baseline has a configuration problem, it may be artificially suppressing PatchTST's contribution in the ablation.

Required action: Verify and report the exact implementation details of the PatchTST baseline. Provide MAPE curves by time-of-day to diagnose whether the high MAPE is a nighttime-value artifact or a genuine performance issue.

[W-M5] MODERATE: Prediction head dimensionality gap

Section 3.6 states the cross-attention output $\mathbf{Z} \in \mathbb{R}^{M \times d_k}$ is "flattened and decoded" to produce $\hat{\mathbf{Y}} \in \mathbb{R}^H$. With $M=7$ and $d_k$ unspecified (different from $d=128$), the flatten operation yields a vector of dimension $7 \times d_k$, which is decoded by $\mathbf{W}_1^{\text{head}} \in \mathbb{R}^{? \times 7d_k}$ to output $H$ values.

The shape of $\mathbf{W}_1^{\text{head}}$ and $\mathbf{W}_2^{\text{head}}$ is never specified. The relationship between $d_k$, $H$, and the head architecture is unclear. For H=24, 48, 96 (different outputs), does the head architecture change? Are separate models trained for each horizon?

Required action: Fully specify the prediction head architecture, including all matrix dimensions as functions of H, M, d, and d_k.

[W-M6] MODERATE: Hyperparameter sensitivity not reported

Key hyperparameters that affect model performance — patch size P=24, model dimension d=128, correction bottleneck d_corr=64, α=0.6 in the loss — are reported without sensitivity analysis. For a paper proposing an architecture, understanding how sensitive the results are to these choices is important.

Required action: Add a hyperparameter sensitivity section or table, at minimum for P and α.

[W-M7] MINOR: Training detail gaps

Number of training epochs (not just early stopping patience), total training time, and model parameter count are not reported. These are standard requirements for reproducibility.

---
Decision Recommendation: Major Revision

Score Summary:

┌─────────────────────────┬───────────────┐
│        Dimension        │ Score (0–100) │
├─────────────────────────┼───────────────┤
│ Architectural soundness │ 72            │
├─────────────────────────┼───────────────┤
│ Baseline fairness       │ 45            │
├─────────────────────────┼───────────────┤
│ Statistical rigor       │ 50            │
├─────────────────────────┼───────────────┤
│ Ablation completeness   │ 65            │
├─────────────────────────┼───────────────┤
│ Reproducibility         │ 58            │
├─────────────────────────┼───────────────┤
│ Overall                 │ 58            │
└─────────────────────────┴───────────────┘

------
📋 REVIEW REPORT #2 — Domain Expert Reviewer

Reviewer: Dr. Wei Chen, China Meteorological Administration, NWP & Solar Energy
Manuscript: LNHF-Transformer for Multi-Step PV Power Forecasting

---
Phase 1a — Paper-Blind Pre-Commitment

Scoring dimensions (committed):

┌───────────────────────────────┬────────────────────────────────────────────────────────────────┐
│           Dimension           │                             Focus                              │
├───────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ NWP data handling correctness │ Is ERA5 used correctly and its limitations understood?         │
├───────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Physical plausibility         │ Do the claimed mechanisms make physical sense?                 │
├───────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Dataset representativeness    │ Are site selection and data preprocessing adequate?            │
├───────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Domain contribution           │ Does this advance the field beyond the ML-engineering framing? │
├───────────────────────────────┼────────────────────────────────────────────────────────────────┤
│ Citation coverage             │ Are key domain references included?                            │
└───────────────────────────────┴────────────────────────────────────────────────────────────────┘

---
Phase 1b — Full Review

Summary:
From a domain perspective, this paper handles the atmospheric science aspects with partial rigor. The ERA5/reanalysis issue is the dominant concern — and it is more serious than the Discussion section implies. The NWP bias characterization is plausible but lacks quantitative grounding. Site selection is narrow. Several important domain references are absent.

---
Strengths:

1. Correct identification of NWP systematic bias structure. The Introduction's claim that ERA5 errors are "correlated with season, time of day, and geographic setting" is meteorologically accurate and well-cited (yang2022nwp). The proposed correction module's dependence on historical meteorological context is physically motivated.
2. ERA5 variable selection is reasonable. SSRD, T2M, D2M, TCC, U/V wind components, and SP cover the physically relevant determinants of PV output at the surface level. The 7-variable set is standard in NWP-PV coupling literature.
3. DKASC site selection rationale is stated. The distinction between Alice Springs (arid) and Yulara (semi-arid) is acknowledged, and the Tennant Creek exclusion is correctly explained.

---
Weaknesses:

[W-D1] CRITICAL: ERA5 reanalysis is fundamentally different from NWP forecast — the core limitation is understated

ERA5 reanalysis assimilates observations from within the target period using 4D-Var data assimilation. As a result, ERA5 irradiance fields over the forecast horizon (future window) are not predictions — they are constrained analyses that have already "seen" the actual atmospheric state. The irradiance RMSE of ERA5 vs. surface pyranometer at hourly resolution in arid Australian climates is typically 40–80 W/m² (consistent with BSRN validation studies), whereas operational NWP irradiance RMSE at 24–96h lead time in the same climate type is 100–200 W/m².

This is not a minor caveat. The paper's model is optimized for, and evaluated on, a data regime that is approximately 2–3× more accurate than any real operational input. The 26–29% improvement over iTransformer is computed in a setting where the "future NWP" input already carries most of the signal — this explains why removing the future branch (ablation w/o Fut-Branch) inflates MAE by 73%, and why the correction module contributes only ~1%.

More critically: the correction module's lead-time-aware design is motivated by the increasing bias of operational NWP with lead time. But ERA5's bias does not structurally increase with lead time in the same way. Testing a lead-time-aware correction module on ERA5 data is therefore a misalignment between the design motivation and the experimental conditions. The module has not been tested under the conditions that motivated its creation.

The Discussion acknowledges this but calls it a "limitation" and states the present results characterize "upper-bound behavior." This framing is misleading. An "upper bound" is meaningful only if the gap between upper-bound and operational performance is bounded. Given the 2–3× difference in NWP accuracy, the actual operational performance may be substantially different — possibly with a completely different ablation profile.

Required action: This paper cannot be accepted without at least one experiment using an actual operational NWP product. ECMWF HRES or GFS data is freely available for the DKASC site coordinates and the 2018–2022 period (via ECMWF TIGGE archive or NOAA operational archives). Alternatively, the paper's scope must be explicitly narrowed to a retrospective/hindcast architectural study, with all practical claims removed from the title, abstract, contributions, and conclusions.

[W-D2] MAJOR: NWP bias is not quantified

The paper claims ERA5 exhibits "systematic biases" in solar irradiance correlated with season, time of day, and geographic setting, and that the correction module compensates these. However, the paper never quantifies the ERA5 bias at the DKASC sites:
- What is the mean bias error (MBE) of ERA5 SSRD vs. DKASC irradiance at Alice Springs?
- What is the bias as a function of lead time? Season? Time of day?

Without this quantification, readers cannot assess whether the bias is large enough to warrant a dedicated correction module. The ablation (which shows only ~1% improvement from correction) already suggests the ERA5 bias at these sites is small — which should be reported as a finding rather than explained away.

Required action: Add a table or figure reporting ERA5 bias statistics (MBE, RMSE, correlation) vs. DKASC measurements at Alice Springs, stratified by hour-of-day and/or season.

[W-D3] MAJOR: Missing reference to key domain literature

The following papers are standard citations in NWP-assisted PV forecasting and should be reviewed and cited as appropriate:
- Diagne et al. (2013) "Review of solar irradiance forecasting methods and a proposition for small-scale insular grids" — systematic review of NWP-based methods
- Perez et al. (2013) "Comparison of numerical weather prediction solar irradiance post-processing methods" — foundational post-processing comparison
- Yang et al. (2019) "A review of solar forecasting, its dependence on atmospheric sciences" — systematic review in Renewable and Sustainable Energy Reviews
- Antonanzas et al. (2016) "Review of photovoltaic power forecasting" — Solar Energy
- Pedro & Coimbra (2012) CNN+NWP hybrid baseline

The Related Work section on NWP-based forecasting (Section 2.3) is too thin for a paper claiming to address NWP bias as a primary contribution.

[W-D4] MODERATE: DKASC site selection limitations

Only 2 of the DKASC multi-site stations are used. Alice Springs and Yulara are both in central Australia (desert climate, Koppen BWh/BSh). This limits geographic diversity. Sites with different irradiance regimes (coastal, tropical) would strengthen generalizability claims. The paper should explicitly acknowledge the geographic constraint on its conclusions.

[W-D5] MODERATE: Spatial resolution mismatch between ERA5 and DKASC not addressed

ERA5 spatial resolution is 0.25° (≈28 km at the equator). A single grid point is used per DKASC site. For point-scale PV forecasting, the spatial representativeness of ERA5 irradiance for the site footprint is a known source of error. The paper does not address grid-to-point downscaling or representativeness error, which is a standard concern in the domain literature.

[W-D6] MINOR: MAPE with epsilon=0.1 is meteorologically questionable

The epsilon=0.1 W/kWp threshold for avoiding division by zero in MAPE is non-standard and never justified. Near-zero PV output occurs at dawn/dusk and during night hours. Including these near-zero periods in MAPE calculation makes the metric sensitive to the choice of epsilon. The appropriate approach is to compute MAPE only during daylight hours (GHI > threshold) — a standard practice in PV forecasting evaluation.

---
Decision Recommendation: Major Revision (conditional on ERA5 vs. operational NWP experiments)

Score Summary:

┌───────────────────────────────┬───────────────┐
│           Dimension           │ Score (0–100) │
├───────────────────────────────┼───────────────┤
│ NWP data handling correctness │ 45            │
├───────────────────────────────┼───────────────┤
│ Physical plausibility         │ 70            │
├───────────────────────────────┼───────────────┤
│ Dataset representativeness    │ 60            │
├───────────────────────────────┼───────────────┤
│ Domain contribution           │ 55            │
├───────────────────────────────┼───────────────┤
│ Citation coverage             │ 50            │
├───────────────────────────────┼───────────────┤
│ Overall                       │ 56            │
└───────────────────────────────┴───────────────┘

------
📋 REVIEW REPORT #3 — Cross-Disciplinary Perspective Reviewer

Reviewer: Prof. Sarah Kim, NUS, Information Retrieval & Energy Informatics
Manuscript: LNHF-Transformer for Multi-Step PV Power Forecasting

---
Phase 1a — Paper-Blind Pre-Commitment

Scoring dimensions (committed):

┌──────────────────────────────┬──────────────────────────────────────────────────────────────────────┐
│          Dimension           │                                Focus                                 │
├──────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Cross-domain novelty         │ Is the RAG/retrieval analogy substantive or decorative?              │
├──────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Fusion mechanism originality │ Does cross-attention fusion add value beyond prior cross-modal work? │
├──────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Generalizability             │ Can this approach transfer beyond PV forecasting?                    │
├──────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Interpretability             │ Does the attention visualization provide real insight?               │
├──────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Contribution positioning     │ How does this fit within the broader AI-for-Science landscape?       │
└──────────────────────────────┴──────────────────────────────────────────────────────────────────────┘

---
Phase 1b — Full Review

Summary:
This paper makes an interesting attempt to frame weather-conditioned historical retrieval as analogous to retrieval-augmented generation. The framing is genuinely novel in this subfield. However, the analogy is shallow in its current form, and the cross-attention mechanism as described is a well-established technique that does not fully justify the "retrieval paradigm" framing. The attention visualization is promising but underanalyzed.

---
Strengths:

1. The retrieval framing is conceptually fresh. Describing cross-attention as "future weather drives historical experience selection" and drawing the RAG analogy (citing Lewis et al. 2020) is an interesting way to position what is otherwise a standard cross-attention layer. In the PV forecasting literature, this perspective is not commonly articulated.
2. Heterogeneous encoding is a transferable principle. The argument that structurally distinct inputs (temporal periodicity vs. inter-variable correlation) benefit from architecturally distinct encoders is broadly applicable beyond PV forecasting — to any multimodal time series fusion problem. This generalizability could be more explicitly highlighted.
3. Attention visualization (Fig. 3) is a meaningful step. Visualizing cross-attention weights with future NWP variables as queries and historical patches as keys is more interpretable than raw attention maps. The described finding that "high attention weights indicate historical periods with analogous meteorological conditions" is physically meaningful.

---
Weaknesses:

[W-P1] MAJOR: The RAG analogy is asserted but not substantiated

The paper cites Lewis et al. (2020) (RAG for NLP) and states the cross-attention mechanism is "structurally analogous to retrieval in retrieval-augmented generation." However:

- In RAG, retrieval involves discrete document selection from a large external corpus, with retrieved documents directly informing generation via attention.
- In LNHF-Transformer, the "retrieval" is soft attention over a fixed, co-trained historical representation of length $N_p = 7$ patch tokens (one week). There is no discrete retrieval, no external corpus, no sparse selection, and the "database" is part of the forward pass.

Soft cross-attention over a small fixed context is a standard attention mechanism (used in encoder-decoder Transformers since Bahdanau 2015, Vaswani 2017). Framing this as a "retrieval paradigm" adds rhetorical novelty but does not constitute a meaningful algorithmic connection to RAG. The claim "structurally analogous to retrieval in retrieval-augmented generation" should either be made more precise (explaining what the structural analogy actually is beyond "queries attend to a memory") or removed.

Suggested revision: Frame the mechanism as "weather-conditioned cross-modal attention retrieval" without the RAG citation, or engage more seriously with the RAG literature to identify genuine structural parallels (e.g., cite Memorizing Transformers or cross-lingual retrieval work for more appropriate analogies).

[W-P2] MAJOR: Attention visualization is underanalyzed

Fig. 3 shows a cross-attention weight matrix but the analysis in Section 4.5 is limited to: "exposing which historical patterns each future variable retrieves." The paper does not:
- Report whether the attention weights show interpretable patterns (e.g., do cloud-cover queries consistently attend to cloudy historical periods? Does SSRD query attend to high-irradiance historical patches?)
- Provide quantitative analysis of attention entropy (concentrated vs. diffuse retrieval)
- Show attention patterns for different weather conditions (clear-sky vs. cloudy days)

Without this analysis, Fig. 3 is a visualization without findings. In an information retrieval paper, showing what is retrieved and whether it is correct is central; here, it is merely gestured at.

[W-P3] MODERATE: The "heterogeneous encoding" contribution is not compared against prior cross-modal fusion work

The Related Work does not cite or compare against prior work on heterogeneous/cross-modal fusion in time series:
- Crossformer (Zhang & Yan, 2023, ICLR) — cross-dimension dependency for multivariate time series
- TimesNet (Wu et al., 2023) — 2D temporal variation modeling
- UniFormer — unified backbone for multiple modalities

Is the proposed heterogeneous dual-branch design novel relative to these? The paper positions its novelty primarily against concatenation-based methods, but the comparison baseline for architectural innovation should include dedicated multi-branch or cross-modal fusion papers.

[W-P4] MODERATE: Generalizability claims are implicit, not tested

The Conclusion states "the framework establishes a general principle: when heterogeneous input sources have structurally distinct statistical properties, architectural specialization combined with structured cross-modal fusion outperforms feature concatenation." This is stated as a general principle but tested only on 2 sites with one data modality combination (PV + ERA5). Testing on even one additional cross-modal time series scenario (e.g., wind power + NWP, or load forecasting + weather) would substantially strengthen the generalizability claim.

[W-P5] MINOR: The "future weather drives historical experience selection" framing is inconsistently applied

This phrase appears in the Abstract, Introduction, and Discussion as a key conceptual contribution. However, in the cross-attention formulation (Eq. 7), the future NWP variables query the historical patches — which is standard cross-attention, not a novel "experience selection" mechanism. The novelty is in which variable serves as query and which as key, not in the attention mechanism itself. The language should be calibrated to reflect this.

---
Decision Recommendation: Minor-to-Major Revision

Score Summary:

┌──────────────────────────────┬───────────────┐
│          Dimension           │ Score (0–100) │
├──────────────────────────────┼───────────────┤
│ Cross-domain novelty         │ 62            │
├──────────────────────────────┼───────────────┤
│ Fusion mechanism originality │ 58            │
├──────────────────────────────┼───────────────┤
│ Generalizability             │ 50            │
├──────────────────────────────┼───────────────┤
│ Interpretability             │ 55            │
├──────────────────────────────┼───────────────┤
│ Contribution positioning     │ 60            │
├──────────────────────────────┼───────────────┤
│ Overall                      │ 57            │
└──────────────────────────────┴───────────────┘

------
📋 REVIEW REPORT #4 — Devil's Advocate

Reviewer: Prof. Dazhi Yang (独立批评性评估)
Manuscript: LNHF-Transformer for Multi-Step PV Power Forecasting

---
Phase 1a — Paper-Blind Pre-Commitment

My review philosophy: I will construct the single strongest counter-argument to the paper's central claim and systematically test it. The strongest argument is: the reported performance gains are an artifact of the experimental design (ERA5 reanalysis misuse) rather than a genuine architectural contribution.

---
Phase 1b — Full Review

---
⚔️ STRONGEST COUNTER-ARGUMENT

▎ The 26–29% MAE improvement over iTransformer does not demonstrate that LNHF-Transformer is a better forecasting architecture. It demonstrates that explicitly separating the future NWP pathway from the historical pathway — while giving both branches access to ERA5 reanalysis quality input — outperforms treating NWP as an additional concatenated input channel in a model not designed for that configuration. The gain may be entirely attributable to the future-branch iTransformer's native handling of multi-variable NWP input (variable-wise attention over 7 ERA5 variables), rather than to the NWP correction, heterogeneous design, or cross-attention fusion — all of which the ablation shows contribute minimally.

Evidence for this counter-argument:
1. The ablation shows removing the future branch costs 73% MAE. Removing the correction module costs ~1%. Removing the historical branch costs essentially nothing (<1%). The cross-attention fusion (vs. concatenation) costs 5%.
2. Therefore, ≥90% of the gain is attributable to the future iTransformer branch receiving clean, variable-wise-appropriate ERA5 input — NOT to Contributions 1 or 3.
3. The baseline iTransformer is given NWP via concatenation to the historical window (not via a dedicated variable-wise branch), which is not how iTransformer is designed to ingest multi-variable inputs. This implementation choice handicaps the baseline relative to LNHF's future branch, which gives iTransformer its native operating condition.
4. A fairer baseline would be: "iTransformer applied only to the ERA5 future variables (7 channels, H steps, variable-wise attention)" — i.e., exactly the LNHF future branch in isolation. The w/o Hist-Branch ablation row (MAE=0.152 vs LNHF=0.152, Table 2) already suggests this: removing the historical branch and cross-attention does not hurt performance. So the proposed model's unique value — the dual-branch fusion — contributes essentially nothing.

---
ISSUE LIST

[DA-C1] CRITICAL: The "full model" is not better than the "future branch alone"

Ablation row w/o Hist-Branch achieves MAE=0.152, RMSE=0.339. The full model achieves MAE=0.152, RMSE=0.338. These are identical within rounding. The paper's explanation ("the gated fusion learns to down-weight [the historical branch]") is equivalent to admitting that Contributions 2 (heterogeneous dual-branch) and 3 (cross-attention fusion) are ineffective on this dataset. The paper proposes a three-component architecture but only one component demonstrably works, and that component (future iTransformer branch) already existed in the literature.

The authors acknowledge this but frame it as "complementary robustness." This framing requires evidence: robustness to what? Under what conditions does the historical branch activate? Without such evidence, the claimed three-contribution architecture is actually a one-contribution architecture with two decorative components.

[DA-C2] CRITICAL: ERA5 reanalysis as "NWP" is a category error that inflates all results

I want to be more specific than other reviewers about why this matters. The paper's correction module is designed to compensate "lead-time-dependent systematic bias" in NWP. ERA5, however, does not exhibit lead-time-dependent bias in the same sense as operational NWP — because ERA5 uses observations from within the target period. A model trained to correct ERA5 "forecast" bias is not learning to correct NWP forecast bias; it is learning a much easier task (marginal calibration of a near-perfect hindcast).

As a result, the correction module's 1% contribution in the ERA5 setting is not just a "modest effect" — it is the expected result of applying a lead-time-aware correction to data that does not have the lead-time-dependent bias structure the module was designed to address. Under operational NWP with genuine lead-time-dependent bias, the correction module would face a fundamentally different learning problem, and its performance cannot be extrapolated from the ERA5 results.

[DA-M1] MAJOR: The "strongest baseline" framing is cherry-picked

The paper declares iTransformer as "the strongest baseline" and reports 26–29% improvement over it. But:
- DLinear achieves MAE=0.251 at H=24 versus iTransformer's 0.205 — a 18% difference. DLinear is a simple linear model. The fact that a linear model comes close to iTransformer on this dataset suggests the forecasting problem may be easier than presented (when given ERA5).
- What about TFT, which was specifically designed for NWP integration? The paper cites TFT applied to PV forecasting (tft_pv2023) but does not include it as a baseline.
- What about a simple MLP operating directly on ERA5? If ERA5 is near-perfect, a linear regression from ERA5 to PV output might capture most of the predictable variance.

[DA-M2] MAJOR: The ablation comparison point is iTransformer at H=48, not the most demanding test

All ablations are at H=48 only. The main results show that the performance gap between LNHF and iTransformer is consistent across H=24,48,96 on the main table. But ablation variants might show different patterns at H=96 where lead-time effects should theoretically be larger. Running ablations only at H=48 hides potential variations.

[DA-M3] MAJOR: No night-hours analysis

PV power is zero at night. Including nighttime periods in MAE/RMSE dilutes the metrics with easy zeros that all models predict correctly. The true forecasting challenge is during daylight hours — especially ramp events and cloud transients. The paper reports no daylight-only or ramp-event-specific metrics, which are standard in rigorous PV forecasting evaluation.

[DA-M4] MAJOR: Attention visualization (Fig. 3) appears to show a learned trivial pattern

The paper says the attention weights reveal "which historical patterns each future variable retrieves." From Fig. 3 (cross-attention: rows = future NWP variables, columns = historical patch tokens over 7 days), the expected trivial pattern would be diagonal-ish concentration if irradiance queries attend to recent high-irradiance historical patches. Without quantitative analysis showing that the attention reveals non-trivial temporal dependencies (e.g., weather-analog retrieval across non-adjacent days), Fig. 3 could simply show recency bias. The model should be tested on whether attention-retrieved historical analogs are meteorologically meaningful.

[DA-m1] MINOR: MAPE is an inappropriate metric for PV forecasting

MAPE (even with ε=0.1) is widely criticized for PV forecasting because nighttime near-zero values dominate the denominator. The PV forecasting literature increasingly uses normalized RMSE (nRMSE) relative to rated capacity as the primary metric. The choice of MAPE here, where LNHF shows the largest absolute improvement (e.g., 40.8 → 23.4, a 43% reduction in MAPE at H=24 vs. only 29% in MAE), appears to favor the proposed method's presentation.

[DA-m2] MINOR: The historical context window (L=168h = 1 week) is not ablated

No experiment tests whether a shorter or longer historical context affects performance. If L=24 (one day) achieves similar performance to L=168, it would suggest the historical branch captures mostly the most recent day — further diminishing the "retrieval of analogous historical patterns over a week" narrative.

---
Ignored Alternative Explanations

1. The improvement is primarily due to separating NWP from historical input (rather than the correction or heterogeneous architecture): supported by ablation.
2. The improvement is primarily due to iTransformer receiving its native variable-wise input (rather than being forced into concatenation as baselines are): supported by w/o Hist-Branch ablation.
3. ERA5 data quality masks all other effects: supported by the correction module's near-zero contribution.

---
"So What?" Test

If all of the above issues are addressed:
- ERA5 is replaced with operational NWP
- The future-branch-alone baseline is included
- The correction module is shown to contribute meaningfully under operational conditions

Then the residual contribution would be: a dual-branch architecture with cross-attention fusion that works comparably to the future branch alone (ablation), in an operational NWP setting. The contribution burden shifts entirely to whether the correction module carries its weight under realistic conditions. If it does, the paper would be compelling. If it doesn't (or if only marginal gains remain), the architectural novelty claim collapses.

---
Decision Recommendation: Major Revision (near-reject if operational NWP experiments cannot be added)

---
═══════════════════════════════════════════════

PHASE 2 — 编辑综合与决策

editorial_synthesizer_agent (v3.6.2 三步协议)

═══════════════════════════════════════════════

---
Step 1 — 跨评审员交叉矩阵

┌────────────────────────┬────────────┬────────────┬────────────┬────────────┬────────────┬────────────────────┐
│          议题          │    EIC     │   方法论   │    领域    │    视角    │    魔鬼    │       共识度       │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ ERA5非业务性NWP        │ ✅MAJOR    │ —          │ ✅CRITICAL │ —          │ ✅CRITICAL │ 全场共识 (3/5强调) │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 引用不完整[TBD]        │ ✅MAJOR    │ —          │ —          │ —          │ —          │ EIC唯一指出        │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ "门控"机制未定义       │ ✅MODERATE │ ✅MAJOR    │ —          │ —          │ —          │ 两位指出           │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 基线公平性/NWP输入方式 │ —          │ ✅CRITICAL │ —          │ —          │ ✅MAJOR    │ 两位独立指出       │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 统计显著性缺失         │ —          │ ✅MAJOR    │ —          │ —          │ —          │ 方法论专属         │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ PatchTST基线MAPE异常   │ —          │ ✅MAJOR    │ —          │ —          │ —          │ 方法论专属         │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ NWP偏差未量化          │ —          │ —          │ ✅MAJOR    │ —          │ ✅MAJOR    │ 两位指出           │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 预测头维度不清         │ —          │ ✅MODERATE │ —          │ —          │ —          │ 方法论专属         │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ Yulara结果未报告       │ ✅MODERATE │ —          │ —          │ —          │ —          │ EIC指出            │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 历史分支贡献=0         │ —          │ —          │ —          │ —          │ ✅CRITICAL │ 魔鬼核心论点       │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ RAG类比浅层            │ —          │ —          │ —          │ ✅MAJOR    │ —          │ 视角专属           │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 注意力可视化欠深       │ —          │ —          │ —          │ ✅MAJOR    │ ✅MAJOR    │ 两位独立指出       │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 日照时段MAPE问题       │ —          │ —          │ ✅MINOR    │ —          │ ✅MAJOR    │ 两位指出           │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 领域文献覆盖不足       │ —          │ —          │ ✅MAJOR    │ ✅MODERATE │ —          │ 两位指出           │
├────────────────────────┼────────────┼────────────┼────────────┼────────────┼────────────┼────────────────────┤
│ 超参数敏感性           │ —          │ ✅MODERATE │ —          │ —          │ —          │ 方法论指出         │
└────────────────────────┴────────────┴────────────┴────────────┴────────────┴────────────┴────────────────────┘

---
Step 2 — 共识/分歧评估

全场共识议题（所有相关评审员一致认定）

C1 [BLOCKING]: ERA5再分析数据不等于业务NWP预报，以此评估一个声称解决"业务预报偏差"的模型在方法论上存在根本缺陷。这不是普通限制，而是影响所有贡献声明真实性的核心问题。

C2 [BLOCKING]: 消融实验表明完整模型 ≈ "仅未来分支" 模型（0.152 vs 0.152 MAE），意味着论文的贡献2（异构双分支）和贡献3（跨注意力融合）在当前数据集上无可测量贡献。

C3 [MAJOR]: "门控跨注意力"在全文多处提及但从未在方程中定义，构成方法论描述与实现之间的不一致。

C4 [MAJOR]: 基线处理方式（将未来NWP拼接到历史窗口）可能系统性地handicap基线，使比较结论不可信。

分歧/互补议题

- RAG类比：视角评审员认为有新颖性价值，魔鬼评审员认为无实质内容。裁决：两者均部分正确——类比有修辞价值但当前形式过于浅层（需深化而非删除）。
- NWP偏差不量化 vs 结果已说明问题：领域评审员要求量化ERA5偏差，魔鬼从消融结果间接得出相同结论。两种路径殊途同归，均需回应。

---
Step 3 — 优先级排序与最终决策

⚖️ 编辑决策：Major Revision

理由： 论文具有清晰的问题动机、合理的架构设计和真实的实验数据，达到了Major Revision的基本门槛。但存在两个blocking议题，不解决则无法接受。

▎ ⚠️ 魔鬼代言人 CRITICAL 标注触发规则： 魔鬼评审员标注了2个CRITICAL议题（DA-C1, DA-C2），均已在跨矩阵中得到其他评审员的交叉支持。根据IRON RULE，编辑决策不能为Accept。当前决策为Major Revision，符合规则。

---
═══════════════════════════════════════════════

📮 EDITORIAL DECISION LETTER

═══════════════════════════════════════════════

Journal: IEEE Access
Manuscript: "A Lead-Time-Aware NWP Correction and Heterogeneous Dual-Branch Fusion Transformer for Multi-Step Photovoltaic Power Forecasting"
Decision: MAJOR REVISION

---
Dear Authors,

Thank you for submitting your manuscript to IEEE Access. The editorial panel has completed a multi-perspective review involving five independent reviewers. We have found your work to address a timely and well-motivated problem, with a technically coherent architecture and clear presentation.

However, the reviewers have identified two blocking issues that must be fully resolved before the manuscript can be accepted, along with several additional major and moderate concerns. We invite you to submit a major revision addressing all items below.

---
🔴 BLOCKING ISSUES (必须解决，否则无法接受)

[B1] ERA5再分析数据的方法论地位问题

三位评审员（EIC、领域专家、魔鬼代言人）独立认定，将ERA5再分析产品用作"未来NWP输入"是本文最核心的方法论问题。ERA5通过4D-Var数据同化吸收了目标时段内的观测数据，其精度实质上高于任何实际可用的业务预报产品2–3倍。

当前实验测量的是"在近乎完美的未来天气输入条件下，所提架构的上界性能"，而非"具有业务NWP偏差的真实预报场景下的性能"。这一区别对贡献1（提前量感知NWP校正模块）的价值认定至关重要：消融实验显示该模块仅贡献~1% MAE改善，而该结果在ERA5条件下是预期的（ERA5几乎没有随提前量累积的系统性偏差），但不能外推至该模块被设计处理的真实业务场景。

必须采取的行动（二选一）：
- 选项A（强烈推荐）： 增加使用真实业务NWP预报（ECMWF HRES、GFS或等效产品）的完整实验，在与ERA5实验相同的评估框架下对比所有指标。
- 选项B： 将论文范围明确限定为"架构上界行为研究"，相应修改标题、摘要、贡献声明和结论，移除所有关于业务预报性能的暗示性表述。

[B2] 完整模型与"仅未来分支"性能相同

消融研究（Table 2）显示 w/o Hist-Branch（无历史分支，仅未来分支+MLP头）与完整模型的MAE相同（均为0.152），RMSE仅差0.001。论文声称的贡献2（异构双分支编码器）和贡献3（门控跨注意力融合）在当前实验条件下未能展示可测量的增量价值。

"门控融合学会了下调历史分支权重"的解释在逻辑上成立，但意味着在ERA5条件下，所提三模块架构实际上退化为单模块架构（未来iTransformer分支）。

必须采取的行动：
- 提供展示历史分支和跨注意力融合的有效场景（例如业务NWP条件、极端天气事件、数据稀缺站点）；
- 或者，明确将贡献2/3重新定位为"在ERA5条件下性能不下降的鲁棒性设计"而非"精度来源"，并据此调整摘要和引言中的贡献声明。

---
🟠 MAJOR ISSUES（重大修改项）

[M1] "门控跨注意力"从未在方程中定义（EIC+方法论 共同指出）

全文多处提及"gated cross-attention"和"residual gate"，但Equation (7)为标准softmax交叉注意力，无任何门控项。请在方法论章节中正式定义门控机制（含方程和参数），或修改全文措辞，以如实反映实现的机制。

[M2] 基线公平性：未来NWP的输入方式需要说明（方法论+魔鬼 共同指出）

将未来NWP序列（H×M）拼接到历史窗口后输入给iTransformer/PatchTST，使这些模型在一个非原生的输入结构上运行。请详细说明每个基线的改编方式，并增加"仅未来iTransformer分支"作为直接基线（等价于w/o Hist-Branch消融结果，应在主表中明确呈现）。

[M3] 未提供统计显著性检验（方法论专属）

Table 1应包含所有方法的均值±标准差。请对LNHF-Transformer与iTransformer（最强基线）进行配对显著性检验（t检验或bootstrap置信区间）。建议实验重复次数从3次增至5次以上。

[M4] PatchTST基线的MAPE异常高（方法论专属）

PatchTST MAPE（78.5–91.1%）远高于DLinear（41.5–57.0%）且超出正常范围。请核查PatchTST基线的实现，并提供诊断分析（如按时段的MAPE分布）说明该结果的来源。

[M5] ERA5偏差未量化（领域+魔鬼 共同指出）

请添加ERA5 SSRD vs. DKASC实测辐照度的偏差统计表（MBE、RMSE、相关系数），按小时/季节分层。此数据是评估校正模块设计合理性的基础，也是理解消融结果的必要背景。

[M6] 引用条目不完整（EIC指出）

tft_pv2023、dtcformer2024、enhanced_itrans2024、pvclient2024、solar_cnn_lstm、yang2022nwp、abuella2017era5 七条引用含[Author TBD]/[Journal TBD]占位符，不符合投稿要求。请在修订前完成所有引用。

[M7] Yulara结果未在主表中报告（EIC指出）

论文声称两站点结果一致，但仅报告Alice Springs数据。请在Table 1中增加Yulara数据（或作为补充表格），以支持"多站点"的声明。

---
🟡 MODERATE ISSUES（中等修改项）

- [Mo1] 预测头的矩阵维度（特别是W_1^head和W_2^head的形状与H的关系）未完整定义，请补充。
- [Mo2] 超参数敏感性分析：至少报告patch size P和loss权重α对结果的影响。
- [Mo3] MAPE的ε=0.1选择未说明；建议增加仅日照时段（GHI>阈值）的评估指标，或改用nRMSE（按装机容量归一化）。
- [Mo4] 相关工作中缺少对跨模态时序融合架构（如Crossformer）和NWP后处理系统性综述的讨论。
- [Mo5] 注意力可视化（Fig. 3）缺乏定量分析；建议添加注意力熵分析或按天气条件分类的注意力模式对比。
- [Mo6] 报告模型参数量、训练轮数和推理时间，以便与基线进行计算复杂度对比。

🟢 MINOR ISSUES（小修改项）

- [mi1] RAG类比（引用Lewis 2020）应深化或精确化，避免将标准交叉注意力过度类比为检索增强生成。
- [mi2] 历史上下文窗口长度L=168（一周）未进行敏感性分析；建议至少报告L=24/72/168的对比。
- [mi3] 训练细节（总轮数、训练时长）缺失。

---
═══════════════════════════════════════════════

📋 REVISION ROADMAP（可直接输入 academic-paper revision 模式）

═══════════════════════════════════════════════

优先级 P0 — Blocking（修订前必须完成）

┌──────┬───────────────────────────────────────────────────────────────────┬─────────────────────────┬────────────┐
│  #   │                               任务                                │        涉及章节         │ 预计工作量 │
├──────┼───────────────────────────────────────────────────────────────────┼─────────────────────────┼────────────┤
│ P0-1 │ 增加业务NWP实验（ECMWF                                            │ Abstract, Intro, Sec 4, │ 高         │
│      │ HRES/GFS），或重新界定论文范围为上界研究并修改全文框架            │  Sec 5, Conclusion      │            │
├──────┼───────────────────────────────────────────────────────────────────┼─────────────────────────┼────────────┤
│ P0-2 │ 解决历史分支零贡献问题：要么提供贡献场景，要么修改贡献声明        │ Abstract, Sec 1, Sec    │ 中         │
│      │                                                                   │ 4.4, Sec 5, Conclusion  │            │
└──────┴───────────────────────────────────────────────────────────────────┴─────────────────────────┴────────────┘

优先级 P1 — Major（每项均需完整回应）

┌──────┬───────────────────────────────────────────────────────┬──────────────────────────────────┐
│  #   │                         任务                          │             涉及章节             │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-1 │ 定义门控机制（方程+参数）或修改全文"gated"措辞        │ Sec 3.5, Sec 4.4, Sec 4.5, Sec 5 │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-2 │ 明确说明各基线的NWP输入改编方式；增加"仅未来分支"基线 │ Sec 4.3, Table 1                 │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-3 │ Table 1增加±std；执行配对显著性检验                   │ Sec 4.4, Table 1                 │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-4 │ 核查PatchTST基线实现；提供诊断分析                    │ Sec 4.3, Appendix                │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-5 │ 量化Alice Springs的ERA5偏差统计                       │ Sec 4.1 或新增子节               │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-6 │ 完成所有7条不完整引用                                 │ references.bib                   │
├──────┼───────────────────────────────────────────────────────┼──────────────────────────────────┤
│ P1-7 │ 在主表中增加Yulara定量结果                            │ Sec 4.4, Table 1                 │
└──────┴───────────────────────────────────────────────────────┴──────────────────────────────────┘

优先级 P2 — Moderate

┌──────┬─────────────────────────────────────────┬────────────────┐
│  #   │                  任务                   │    涉及章节    │
├──────┼─────────────────────────────────────────┼────────────────┤
│ P2-1 │ 完整定义预测头矩阵维度                  │ Sec 3.6, Eq 8  │
├──────┼─────────────────────────────────────────┼────────────────┤
│ P2-2 │ 增加超参数敏感性分析（P, α）            │ Sec 4 新增子节 │
├──────┼─────────────────────────────────────────┼────────────────┤
│ P2-3 │ 增加仅日照时段评估或nRMSE指标           │ Sec 4.2, 4.4   │
├──────┼─────────────────────────────────────────┼────────────────┤
│ P2-4 │ 扩充相关工作（跨模态融合文献、NWP综述） │ Sec 2.3, 2.4   │
├──────┼─────────────────────────────────────────┼────────────────┤
│ P2-5 │ 注意力可视化定量分析                    │ Sec 4.5, Fig 3 │
├──────┼─────────────────────────────────────────┼────────────────┤
│ P2-6 │ 补充模型参数量和计算复杂度              │ Sec 4.2        │
└──────┴─────────────────────────────────────────┴────────────────┘

优先级 P3 — Minor

┌──────┬────────────────────────────┐
│  #   │            任务            │
├──────┼────────────────────────────┤
│ P3-1 │ 精确化RAG类比表述          │
├──────┼────────────────────────────┤
│ P3-2 │ L敏感性分析（L=24/72/168） │
├──────┼────────────────────────────┤
│ P3-3 │ 补充训练轮数和时长         │
└──────┴────────────────────────────┘