# Internal methodological review: round 1 and cross-review corrections

This is an internal AI-assisted methodological/code review of the supplied manuscript and reproducibility materials. It is not independent human peer review, an independent event-label audit, or a preregistration. The original reviewer comments remain the external review record.

## Decision

Major scientific reinterpretation is required. The supplied numerical intervention contrasts can be reproduced, but they do not establish that reducing opacity improves prediction, that opacity measures Knightian uncertainty, or that the label mappings were independently audited. Several problems are design or source-coverage limits that cannot be repaired by editorial rewriting. The revision should report them as unresolved limits while withdrawing the associated claims.

## Findings and disposition

| ID | Finding | Evidence | Required disposition |
|---|---|---|---|
| M1 | The legacy count of 386 accepted security mappings includes five literal `file_path=nan` records. | `data/processed/security_event_file_audit_curated.csv`; source `_normalise_file_path` stringified missing values. | Preserve source data, quarantine the five rows, report 386 legacy-accepted records and 381 path-complete records. Do not call the latter independently verified labels. Fixed loader/seeder path validation. |
| M2 | The audit record does not establish independent human review. | All 391 source rows have `reviewer=initial_curation`; accepted notes say “seeded for researcher review.” `explode_event_catalog_to_audit_rows` sets acceptance from source-family support. No second-rater matrix or adjudication log is supplied. | Replace unsupported audit-quality claims with a transparent description of curation and automated checks. Inter-rater agreement is unavailable; do not manufacture a statistic. |
| M3 | File labels indicate later fixing-commit involvement, not proof that each file contained a vulnerability. | Event catalogs are exploded over changed source files at the selected fixing commit. | Define the endpoint narrowly, distinguish it from SZZ bug introduction, and treat unmatched files as unlabeled negatives rather than verified secure files. |
| M4 | “Accepted structural simplification” did not require a reduction in opacity. | e26 parameter `min_structure_drops=0`; 10/33 accepted rows have no decrease in any screened structure metric; only 15/30 matched treated rows lower the composite. | Refer to selected refactoring-related changes. Withdraw the mediation/mechanism conclusion. |
| M5 | The 30 intervention pairs are fewer independent units than the manuscript implies. | 26 treated commits, 19 distinct treated files, 28 distinct control files, four repositories. | Report all counts and use repository dependence sensitivity; retain small-cluster limits. |
| M6 | The before/after comparison is a fixed-score perturbation around a commit. | Median parent-to-commit spacing is 1.65 h for treatment and 1.38 h for controls; each role has one pre and one post observation. Labels are unchanged across the two observations. | Describe a matched before/after score analysis with a mathematical difference-in-differences contrast. Do not imply a longitudinal change in observed security outcomes. Parallel trends and placebo-time tests cannot be estimated from these rows. |
| M7 | Treatment selection conditions on later security-event linkage. | Enrichment searches refactoring keywords on files with later accepted events. At 1,825 days, 18/30 treated and 2/30 control roles are positive. | Report selection and outcome imbalance. The negative roles must be included in full Brier/log loss; outcome-conditioned losses are descriptive components. |
| M8 | The 1,825-day outcome does not match the 730-day model target. | e20 models fit to 730-day labels; e26 uses 1,825-day labels. | Recompute labels at 730 days with the same predictions/matching and disclose this dependence. Do not compare a two-year probability with a five-year label as if it were horizon-calibrated. |
| M9 | Some five-year windows cannot yet be complete. | Cross-review by the prediction analyst identified 42/120 anchor windows ending after 2026-12-12, up to 2028-11-29. Twenty of these rows are currently negative. | Treat the original five-year results as incomplete observed-record summaries. Add an elapsed-calendar-window sensitivity; elapsed time does not establish complete advisory ascertainment. |
| M10 | Error changes need not result from opacity changes. | Refit reproduces saved anchor scores within 3.5e-11. Exact logit decomposition for the composite model is structure +0.001897, size −0.008208, history/other −0.037102, total −0.043413. | Explain the history/size alternative. This is a decomposition of a fixed model, not an intervention on the data-generating process. |
| M11 | Four-cluster bootstrap intervals overstate the apparent resolution if read alone. | There are only 16 possible repository sign patterns; minimum two-sided exact sign-flip p is .125. | Pair descriptive bootstrap intervals with explicit small-cluster limits and sign-symmetry sensitivity. These are not randomized-assignment p-values. |
| M12 | The negative control was interpreted in the wrong direction. | 135 pairs: mean security-minus-bug-fix opacity +0.000887; repository bootstrap 95% interval [−0.007057, 0.006280]; two-sided repository sign-flip p=.875. | State that separation was not demonstrated. Generic complexity/maintenance and limited power remain explanations; neither specificity nor equivalence is established. |
| M13 | The original compressor agreement was only established at repository level. | e02 has 15 repositories; the original per-file exports omit individual LZMA/zstd values. | Resolved during revision by retrieving all 9,263 holdout file–snapshot byte strings from 16 exact commits (8,443 distinct blobs) and independently recomputing the compressors. Preserve the distinction between algorithm agreement and construct validation. |
| M14 | The insurance scenario is an assumption-driven simulation. | Incident rate is explicitly increasing in opacity and Pareto shape decreasing in opacity. It uses repository composites, not e20 file predictions. | Move to a clearly labeled supplement or remove from empirical claims. Quartile loss separation is imposed by the model. |
| M15 | Historical analytic choices and negative findings were incompletely disclosed. | Full upstream checkout restored 26 scripts and 53 historical result directories; e18 has no matching result directory. e22 consistency gates are false; earlier intervention versions differ in horizons, sample selection, and structure-drop gates. | Provide a complete experiment/variant/result ledger. Code defaults are not evidence of prospective registration. Report historical gates as code flags, not scientific confirmation. |

## Label-audit reconciliation

The immutable source contains 391 records: 386 accepted and five ambiguous. The 386 legacy-accepted records span 17 repositories, 57 repository–snapshot pairs, and 194 distinct identifiers. Five accepted records contain the literal missing-path sentinel `nan`: two curl records, two Gitea snapshot records for the same advisory, and one Traefik record. Excluding these path sentinels leaves **381 path-complete records, 191 distinct identifiers, 205 repository–file combinations, and 332 repository–identifier–file combinations**. This filter establishes only path completeness.

All five quarantined records are released unchanged in `supporting_security_audit_quarantined.csv`, with an explicit reason code. The path-complete derivative is `supporting_security_audit_path_complete.csv`. Neither the train/holdout panels nor the scored intervention anchors contain a missing or literal-`nan` path. Consequently, the existing frozen predictions and labels are preserved. Incomplete event-to-file coverage cannot be repaired by filtering the sentinels; it requires source review.

The 386 accepted records are generated from supported source families: explicit+range 155, explicit-only 88, reference+range 77, explicit+reference+range 48, reference-only 17, and explicit+reference one. This describes the information used by the source-selection rule. It does not measure audit accuracy. The audit methods must state what an identifier/reference supports, which fixing commit was selected, and that all changed source files were mapped. No independent rater, blinding, adjudication, sensitivity, specificity, or agreement coefficient can be reconstructed from the available curation columns.

The bug-fix and intervention tables likewise carry process labels (`initial_curation`, `security_file_enrichment`), not identifiable independent-rater records. Author-identifying repository URLs, self-citation, author tables, ORCID, contact details, acknowledgments, and document metadata should be removed from anonymous reviewer files. The generic CSV process labels do not themselves identify the author.

## Intervention estimand and scoring definitions

For matched pair j, treatment T, comparison C, period s in {pre,post}, and endpoint g, the contrast is

`D_j(g) = [g_T,post − g_T,pre] − [g_C,post − g_C,pre]`.

The displayed point estimate is the mean of the 30 pair contrasts. Repositories contribute in proportion to their numbers of pairs (Django 12, Traefik 9, Prometheus six, Gitea three). A separately labeled sensitivity averages the four repository means equally; its t interval therefore addresses a different estimand.

For probability p and binary observed-record label y:

- absolute error: `|y−p|`;
- Brier loss: `(y−p)^2`;
- binary log loss: `−y log(p) − (1−y) log(1−p)`, in natural-log units;
- underprediction component: `y(1−p)`;
- positive log-loss component: `−y log(p)`.

The last two quantities are zero for negatives and are averaged over all pairs/roles in the original e26 table. They are **not** conditional means among positive files. For y=1, underprediction is exactly 1−p; it supplies no independent information beyond the score. Scores were clipped to [1e-12,1−1e-12] for new log-loss calculations; this did not affect any saved anchor score. The opacity contrast `D_j(omega)` uses the same formula with the structural composite as endpoint.

Future labels are calculated from the released accepted file/event rows using `anchor time < recorded event time <= anchor time + H days`. The stored `published_at` field uses an advisory publication timestamp where available, with a fixing-commit timestamp fallback; the export omits the date-source field, so fallback frequency cannot be quantified from that audit. Three missing-path e26 audit records are excluded explicitly from the lookup. The saved 1,825-day labels are recovered exactly. Applying H=730 changes 16/120 anchor labels: treated positives decrease from 18 to 11 per period and control positives from two to one. All role-specific labels remain constant between parent and commit. At 1,825 days there are 12 both-negative pairs, 16 treated-only-positive pairs, and two both-positive pairs; at 730 days the corresponding counts are 19, ten, and one. There are no control-only-positive pairs.

## Recomputed intervention effects

All original five DiDs are reproduced to numerical precision (maximum absolute discrepancy below 9e-16). The following quantities describe the original five-year observed-record labels; they are not valid five-year clinical/actuarial-style probability validation because some windows remain incomplete and the model target is 730 days.

| Endpoint | Mean DiD | Treated pre mean | Effect relative to treated pre | Repository-bootstrap 95% interval | Four-repository two-sided sign-flip p |
|---|---:|---:|---:|---|---:|
| Composite opacity | +0.00075645 | 0.309060 | +0.2448% | [0.00010694, 0.00159180] | .250 |
| Absolute error | −0.00228459 | 0.569492 | −0.4012% | [−0.00329717, −0.00142811] | .125 |
| Brier loss, all labels | −0.00149677 | 0.513691 | −0.2914% | [−0.00209051, −0.00125393] | .125 |
| Binary log loss, all labels | −0.0184191 | 1.966273 | −0.9368% | [−0.042087, −0.003106] | .125 |
| Underprediction component | −0.00074849 | 0.553440 | −0.1352% | [−0.00089283, −0.00060415] | .125 |
| Positive log-loss component | −0.01678457 | 1.949653 | −0.8609% | [−0.03970569, −0.00237895] | .125 |

Use the CSV for full precision, all four model specifications, negative-role and positive-role subsets, and both horizons. The primary post-review 12-test family consists of six composite-model score/loss endpoints at two horizons; Holm-adjusted sign-flip p-values are all 1.000. Other outputs are descriptive sensitivities and are not independent confirmations.

At 730 days the composite-model absolute-error contrast is −0.00163219 (−0.4373% of treated-pre mean 0.373222); full binary log loss is −0.00996445. Sign-flip p-values are .125 and .250, respectively. Comparable changes occur without the composite: the history-only model has absolute-error/log-loss contrasts of −0.00156655/−0.00906588 at 730 days. Thus the changes are not specific to the opacity feature.

The review-date calendar check is deliberately separate from data ascertainment. Forty-two five-year anchor windows extend after 2026-12-12 and end as late as 2028-11-29; 20 of these rows have an observed-record negative label. Eighteen pairs have all four five-year windows elapsed by that date. On these 18 pairs, the composite absolute-error contrast is approximately −0.001693 and log-loss contrast −0.017473, each with a four-repository sign-flip p=.125. This restriction does not establish that all relevant advisories were captured. All two-year calendar windows have elapsed by 2025-11-30.

## Confounding and fixed-model decomposition

Before the selected changes, treated files average 643.5 LOC versus 479.9 for controls (pooled-standard-deviation SMD 0.296). Among 26 pairs with both ages available, mean ages are 2,292.9 versus 1,595.7 days (SMD 0.394). Four treated ages are missing. Full size/churn/age balance data are in `supporting_intervention_balance.csv`.

The descriptive regression projects pair-level error changes on opacity change, pre-period log-LOC and log-age differences, and changes in log-LOC and log-total-churn. It uses 26 complete pairs and has no claimed causal interpretation or valid small-cluster p-value. Post-change size/churn may themselves be effects of code changes, so statistical adjustment cannot identify an opacity-mediated effect. The complete-case selection is disclosed.

Exact logistic decomposition provides a more direct check of the proposed mechanism. Refit pipelines reproduce all saved intervention probabilities within 3.5e-11. Because the logit is additive in transformed covariates, each before/after and matched difference decomposes exactly. For the composite model, average contributions are **+0.00189692 from structure, −0.00820770 from size, and −0.03710233 from history/other variables**, summing to −0.04341311 in log-odds. This does not isolate a causal pathway; it demonstrates that opacity reduction is not the algebraic source of the aggregate score shift. The rank correlation between opacity DiD and absolute-error DiD is −0.096 at 1,825 days and +0.080 at 730 days, descriptive only.

Regression to the mean, selection of files already associated with future events, matched-pair imbalance, correlated source changes, and model history features remain plausible explanations. A valid pretrend or placebo-time test requires additional independently chosen pre-change observations. The supplied parent/commit rows cannot supply them; duplicating or relabeling these rows would not create the missing information.

## Negative control, measurement, and insurance

The security-versus-ordinary-bug-fix comparison has 135 pairs from 96 security events in six repositories. The original one-sided Wilcoxon p=.438908 is reproduced; its two-sided version is .877816 and ignores cluster dependence. A repository-level sign-flip sensitivity gives p=.875. These results do not establish security specificity and do not establish equivalence.

Cross-compressor Spearman correlations of .942857, .942857, and 1.0 are based on 15 repository composites. Perfect LZMA/zstd rank agreement does not imply equal compressed sizes. Prior high-opacity labels have a lower mean gzip ratio than prior low-opacity labels (.153500 versus .219843; n=5 versus 7, with three other repositories); the one-sided greater-than test p=.984848 goes against the expected ordering. Neither the prior-label test nor the synthetic regularity check establishes the construct of Knightian uncertainty. The primary reanalysis recovers mean compression algebraically from the composite; that operation alone cannot recover two separate compressor rank vectors. A subsequent source-reconstruction analysis resolves the missing file-level measurements: all 9,263 holdout file–snapshot byte strings were retrieved at the 16 exact commits, representing 8,443 unique source blobs. Recomputed gzip and mean compression match the saved values within 4.5e-16. File–snapshot Spearman correlations are .995061 for gzip/LZMA, .999171 for gzip/zstd, and .995231 for LZMA/zstd. Unique-blob and size-stratified results, source provenance, licenses and offline bytes accompany `measurement_summary.json`. This verifies computational measurement consistency, not a CKU construct or security association.

The insurance calculation is separate from the e20 predictions. One hundred firm opacities are bootstrapped from the 15 e02 repository scores, perturbed by Gaussian noise with standard deviation .01, and clipped to [.01,.99]. With seed 42, its stipulated model has Poisson incident rate `lambda_i=.15(1+2 omega_i)` and Pareto-I severity scale USD 10,000 with shape `alpha_i=3−1.5 omega_i`. The “blind” scenario sets all rates and shapes to their arithmetic means. Firms and incident draws are independent. Since expected Pareto severity is `10000 alpha/(alpha−1)`, the analytic expected portfolio losses are USD 421,845.86 and USD 421,519.89, a stipulated-model difference of .0773%. The blind construction does not preserve the aware scenario's total expected loss exactly.

The released 100,000-run tail differences are small/mixed (VaR99 +.5249%, CVaR99 −4.3400%). A higher-opacity quartile has higher modeled loss by construction. The two simulation lengths use different seeds; they do not by themselves establish Monte Carlo convergence or estimate tail Monte Carlo uncertainty. The main empirical paper should not count this illustration as independent support for the file-level prediction hypothesis.

## Historical experiments and provenance

The uploaded reduced archive initially lacked most experiment scripts. The root agent retrieved the public repository at commit `[identifying provenance withheld for review]`; common source files were checked against the upload. The expanded package contains all 26 experiment scripts and 53 historical result directories. There is no matching e18 result directory, so no completed e18 result is asserted. The experiment ledger records every experiment and variant; 10,918 saved scalar/string JSON values are also exported with source path and JSON pointer. These are historical outputs, not all independently rerun/validated analyses.

Selected counterevidence that must remain visible: both e22 “CKU-consistent primary and secondary signal” gates are false. The broad e23 run has 74 pairs but only one positive pair at 730 days and a mean absolute-error contrast slightly above zero. Restricting to three-of-four structural decreases leaves 19 pairs and no positive pair. Extending to 1,825 days in e25 increases positives to six; the strict-structure subset has one positive and does not pass its mechanism gates. The focused e26 sample subsequently contains more positive files because it selects security-linked files. This sequence requires transparent retrospective reporting; the package does not establish that the final weights, cut points, horizons, outcomes, or gates were fixed before any holdout inspection.

## Code and validation record

Changed original source: `cku_sim/analysis/audited_panel.py`. Added helper: `cku_sim/analysis/audit_paths.py`. The loader now rejects missing and exact textual missing sentinels with an explicit warning; the seed path normalizer prevents their creation. Valid paths such as `nan.py`, `null.c`, and `src/nan.go` remain unchanged. No source audit or frozen prediction CSV was overwritten.

New offline analysis: `revision/reanalyze_supporting.py`. It pins the exact e20/e21/e26 directories and records input hashes, package versions, seed, horizon, case counts, and inference definitions. Seven targeted tests in `revision/test_supporting.py` pass: missing scalar handling, valid filename preservation, nonmutating quarantine, phantom-path absence from primary panels, four-cluster sign-flip resolution, forward-label open/closed boundaries, and binary scoring identities. Source files compile. Exact replication of archived numeric results is not evidence that the underlying scientific assumptions are true.

## Remaining requirements that these materials cannot complete

An independent human event/file audit, a genuinely new external holdout, complete future five-year follow-up, and multiple pre-change observations are not supplied by this internal revision. The requested holdout file-level compressor reconstruction was completed separately and is no longer an outstanding limitation. The response tracker should identify the remaining evidential limits explicitly and explain which claims were withdrawn or restricted. Do not mark the missing evidence as completed.
