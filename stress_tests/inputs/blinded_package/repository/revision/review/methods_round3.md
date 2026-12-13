# Internal methodological review: round 3

This is an AI-assisted internal scientific and computational review, not independent human peer review. The reviewer authored the supplement; a separate analysis agent independently checked its measurement/prediction methods and table values. Numerical review does not validate undocumented human ratings or event completeness.

## Outcome

No unresolved scientific text/table discrepancy was identified in the checked main manuscript and supplement. All **584 displayed numeric values** across the six main and six supplementary tables agree with the saved result fields at their stated rounding precision. The final visual-review record covers all ten supplement pages and both author-note pages at full resolution. A minor Table S4 header wrap was corrected and the affected page reinspected; all assigned pages pass.

## Findings and disposition

### M3-01 — major — Table 2; Supplement S3.2; oracle bootstrap intervals

The retrospective prevalence oracle was initially kept fixed during bootstrap draws, so its ECE interval did not reflect the oracle definition.

**Action:** Prediction analyst changed oracle-only resampling to re-estimate prevalence in each draw; actual models and the training-prevalence constant remain fixed. Root regenerated exhibits; supplement defines the distinction.

**Outcome:** Resolved. Oracle ECE and oracle Brier skill are zero by construction. All six regenerated interval-bound displays match corrected CSVs; model contrasts are unchanged.

### M3-02 — moderate — Supplement S3.3

The phrase joint score-label exchangeability could be read as swapping labels.

**Action:** Specified joint exchangeability of the two model-score vectors conditional on fixed labels within independent repository blocks.

**Outcome:** Resolved. Labels are never swapped. Equality of mean performance alone is explicitly insufficient.

### M3-03 — moderate — Supplement S2 prior group comparison

An initial supplement draft named the group statistic as composite and the grouping as risk; source computation uses gzip ratios and historical opacity categories.

**Action:** Corrected the text to high/low-opacity group mean gzip ratios; added the explicit metric ci_gzip to the supporting summary and generator.

**Outcome:** Resolved before final rendering. Values 0.153500/0.219843 and p=0.984848 verified against saved source data.

### M3-04 — minor — Table S5; 730-day positive log-loss interval

Fixed six-decimal formatting displayed the upper bound as negative zero.

**Action:** Retained scientific notation for the small nonzero upper bound.

**Outcome:** Resolved. Upper bound displayed as -2.86e-07 rather than -0.000000; full precision remains in CSV.

### M3-05 — moderate — Supplement S5 matching protocol

The draft gave balance limitations but omitted the complete greedy control selection rule.

**Action:** Added exact repository/suffix/depth constraints, distinct-path rule, successive 90/180/365/730-day windows, pre-change log-LOC/log-touch distance, deterministic ties and nonreuse of control commit/path.

**Outcome:** Resolved against intervention_mechanism.py. No balance or randomization claim is made.

### M3-06 — minor — Internal review notes and Supplement S1

Older notes called every stored event date a publication timestamp, although the collector can fall back to the fixing-commit timestamp.

**Action:** Qualified recorded event date throughout the current supplement and methodological notes; retained actual column name published_at.

**Outcome:** Resolved. Fallback frequency is explicitly not recoverable from the exported audit alone.

### M3-07 — minor — Supplement S3.2 numerical scoring language

Draft said clipping occurred only where required, whereas score caching applies clipping before scoring; a sentence about constant queues was unnecessarily rhetorical.

**Action:** Changed to for numerical scoring and stated that constant retrieval depends entirely on tie breaking.

**Outcome:** Resolved following independent reference-review feedback. No numeric result changes.

## Verified scientific qualifications

- All 584 displayed numeric values in six main and six supplementary table definitions agree with result CSV/JSON fields within the stated display precision.
- All 30 intervention pairs, four repository counts, 33 accepted rows, 26 treated commits, 19 treated paths and 28 control paths agree with source records.
- Original 1825-day and matched 730-day label denominators, 16 changed anchor labels, 42 future windows, 20 currently negative future-window rows and 18 all-four-elapsed pairs are correctly distinguished.
- Positive-loss contributions are unconditional across all 30 pairs; treated-pre baselines and relative percentages use the same population. All-label scores include negative outcomes.
- The pair-weighted mean contrast, four-cluster bootstrap/sign symmetry assumptions, minimum p=0.125 and twelve-test Holm family are stated without causal interpretation.
- The main and supplement distinguish e24 exact reuse of e20 scores, e26 common training/new anchors, and e05 repository-opacity simulation with no file-score reuse.
- Insurance frequency/severity equations, analytic unequal means, 100000-draw mixed tail results and nonvalidation interpretation match the saved implementation and outputs.
- Source reconstruction counts, ratio discrepancies and file-level compressor correlations match the measurement outputs; prior repository-level and new file-level samples are distinguished.
- All 26 experiment scripts and 53 result directories are disclosed; no completed e18 output or preregistration is invented.

## Evidence that remains unavailable

- No independent human rater matrix, adjudication record or inter-rater agreement is supplied.
- Calendar-complete windows do not prove complete advisory ascertainment; some five-year windows have not elapsed.
- One parent/commit transition per role cannot estimate pretrends or an independent preperiod placebo; selected observational matching does not identify a causal effect.
- The revised analyses reuse an inspected holdout and cannot be relabelled confirmatory or independently replicated.
- No external claims calibration or empirical Knightian uncertainty identification has been performed.

## Reproducible checks

`crosscheck_manuscript_tables.py` checks the table definitions against numeric output fields without importing the exhibit builder or the analysis implementations. Use `--authoring-dir` to point to a relocated directory containing `tables.json` and `supplement_tables.json`. The full 584-value ledger is `manuscript_table_crosscheck.json`. Separate earlier scripts independently checked prediction calculations, paired score swaps, bootstrap quantiles and the supporting contrast arithmetic. Those earlier reviews are not presented as new human peer review.
