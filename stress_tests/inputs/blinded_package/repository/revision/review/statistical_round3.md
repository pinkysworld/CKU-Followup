# Statistical and measurement consistency review — round 3

**Date:** 12 December 2026  
**Status:** Pass for the reviewed scientific text and numerical exhibits. The Equation (3) rendering defect was corrected and visually rechecked; the assigned rendered pages now pass.

This is an AI-assisted internal consistency review, not independent human peer review or independent validation of the event labels. The prediction analyst reviewed the prediction work; the supporting analyst separately checked arithmetic and the complete table displays.

## Material correction made during this round

The retrospective holdout-prevalence oracle originally kept the full-sample prevalence in each bootstrap sample. That convention produced a nonzero ECE interval for a benchmark described as fitted to the evaluated sample. The implementation now re-estimates oracle prevalence within every repository resample. Its Brier loss is π(1 − π), its log loss is binary entropy, and its ECE and oracle-relative Brier skill are zero by construction. Actual model predictions and the training-prevalence constant remain fixed.

The corrected oracle intervals are Brier **0.005369 [0.002828, 0.009099]**, log loss **0.03357 [0.01947, 0.05221]** and ECE **0 [0, 0]**. The updated CSV, saved oracle bootstrap column, summary and Table 2 agree. All actual-model metrics, intervals, paired contrasts and tests are unchanged. Supplement S3 and the table note disclose the resampling convention. A focused test checks this behavior.

## Numerical checks

The independent 544-value transcription/rounding check found no failures. Supplementary footnotes subsequently changed without altering the numerical cells. The complete 584-value checker was rerun against the current six main and six supplementary tables and also found no errors. It covers observation counts, metric points and intervals, paired tests, ablations, bands, intervention effects, historical inventory, compressor agreement and all eight selected size/dependence sensitivities. The machine-readable report records source-document digests and evidence paths.

The eight selected sensitivity rows agree with `prediction_sensitivity.csv` and the full-data metrics. The S2 feature formulas agree with the released tokenization, LOC, decision-density and lexical proxy implementations. The source reconstruction reproduces all 9,263 held-out observations at 16 exact commits, representing 8,443 distinct blobs and 579 license/notice records. Compressor correlations and maximum numerical discrepancies match the retained measurement outputs.

## Definitions and interpretation

The revised text separates the frozen scores from the sixteen newly fitted specifications and gives the common tighter logistic tolerance. It reports original/tighter optimizer iterations without treating absence of a warning as proof of convergence. Numeric imputation, scaling and suffix encoding fit training data. The boosted-tree cap and actual early-stopping counts are disclosed.

AP, ECE, tied scores and pooled top-k retrieval are defined consistently. Repository score swaps exchange complete score vectors conditional on fixed labels; equality of mean performance alone does not establish that null. Repository and linked-component intervals use distinct dependence approximations and condition on the fitted models and recorded labels. Holm families are disclosed without implying correction for the entire historical analysis process.

The all-observation diagnostics retain low, middle and high groups and distinguish prediction-model coefficients scaled by the training SD from residual projections scaled by the holdout SD. The positive-only tail has 43 observations from 37 files, distinct from 43 positive files in the full holdout. The actual positive composite coefficient is reported. The newer quartile rules are explicitly retrospective, while the historical decile rule is described as predating the revision without claiming it was fixed before holdout inspection.

The manuscript correctly presents the five-year intervention loss means as all-pair quantities when negative roles contribute zero. It retains the four-cluster inference limitation, the 730/1,825-day mismatch, incomplete five-year calendar follow-up and lack of an identifiable opacity-reduction mechanism. Source-level compressor agreement is presented as computational consistency rather than construct validation.

## Resolved editorial precision items

- The ≥100-LOC matched-refit composite AUC is rounded to **0.7115**.
- Recorded event dates can fall back to fixing-commit timestamps; no undocumented collection cutoff is inferred.
- The oracle bootstrap exception is explicit.
- The score-swap null states fixed labels and joint score-vector exchangeability.
- Figure S2 now supplies a shared logarithmic count colorbar.

No outstanding scientific or numeric contradiction was found within this review scope. The small number of repository blocks, mapping uncertainty, retrospective analytic choices and absent independent human ratings remain limitations in the manuscript. They are not resolved by internal review or numerical reproducibility.

Exact commands and dependencies are in `revision/docs/prediction_and_measurement_reproduction.md`. Rendered page findings are in the separate visual review.
