#!/usr/bin/env python3
"""Build the Task A report from this session's computed CSV/JSON outputs."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import task_a as a

ROOT = a.PACKAGE
R = ROOT / "results/task_a"


def md_table(frame):
    columns = list(frame.columns)
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"]*len(columns)) + " |"]
    for row in frame.itertuples(index=False, name=None):
        cells = []
        for value in row:
            if isinstance(value, float): cells.append(f"{value:.6g}")
            else: cells.append(str(value).replace("|", "/"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    status_rows = []
    for task in ("a1", "a2", "a3", "a4", "a5", "a6"):
        status = json.loads((R/task/"status.json").read_text())
        receipt = json.loads((R/task/"run_receipt.json").read_text())
        status_rows.append({"Task": task.upper(), "Status": status["status"],
                            "Python": receipt["python"], "Elapsed seconds": receipt["elapsed_seconds"]})
    placebo = pd.read_csv(R/"a1/placebo_comparison.csv")
    metrics1 = pd.read_csv(R/"a1/observed_metrics.csv")
    ci2 = pd.read_csv(R/"a2/paired_repository_intervals.csv")
    language = pd.read_csv(R/"a2/language_support.csv")
    versions = pd.read_csv(R/"a3/holdout_versions.csv")
    subset = pd.read_csv(R/"a3/selection_sensitivity_summary.csv")
    noise = pd.read_csv(R/"a4/noise_summary.csv")
    noise_subset = noise.loc[noise.unit.eq("file_block") & noise.regime.eq("refit_noisy_training_and_evaluation"),
                             ["target_rate", "metric", "q025", "median", "q975", "fraction_above_zero"]]
    calibration = pd.read_csv(R/"a5/metrics.csv")
    cbands = pd.read_csv(R/"a5/all_observation_calibration_bands.csv")
    cbands = cbands.loc[cbands.definition.eq("legacy_holdout_deciles") & cbands.model.str.startswith("composite"),
                       ["band", "model", "n", "positives", "observed_prevalence", "mean_score", "observed_minus_predicted", "score_prevalence_ratio"]]
    text = """# Task A — exploratory stress tests of the existing holdout

**Analysis class for every result in this report:** (a) reanalysis of the existing holdout; exploratory; the holdout is not untouched. The executed runs are reference executions supplied for inspection and reproduction. The author should run and approve the final analyses under the author's own Git identity. No manuscript file or reported manuscript number has been changed.

All result numbers below are read from CSV/JSON outputs generated in this session by `code/task_a.py`. The table-building script is `code/task_a_report.py`. Each task's `run_receipt.json` records its actual arguments, runtime versions, seed, script digest and output digests. Source files are verified against `inputs/source_sha256.json`, whose SHA-256 is embedded in the code. No external outcome file is accepted without an explicit matching digest.

## Execution and reproducibility

""" + md_table(pd.DataFrame(status_rows)) + """

Run the complete supplied-data analyses from the package root:

```bash
python3.11 code/task_a.py --task all --bootstrap 2000 --placebo-replicates 499 --noise-replicates 100 --seed 20261212
python3.11 code/task_a_checks.py
python3.11 code/task_a_report.py
```

The paired repository bootstrap draws whole repositories with replacement, gives all models the same multiplicities, and retains every observation of each sampled repository. This matches the paper's fixed-model percentile scheme. It is conditional on the fitted models, supplied labels and selected repository pool. More draws reduce Monte Carlo error; they do not increase the number of independent repositories. Recalibration and spline coefficients are trained without holdout labels. All new logistic fits use the same tighter optimization settings; they are not mixed with the paper's frozen, more loosely optimized scores.

The archived weighted metric implementation is imported only after its input digest is checked. `code/task_a_checks.py` compares it against independent scikit-learn calculations, including tied scores and replicated cluster weights; it also checks restricted-cubic linear tails, training-only knot placement, conditional placebo preservation, file-block noise, and the complete holdout-subset calculation. Results are in `checks/task_a_checks.json`.

## A1. Placebo features and gzip replacement

**Hypothesis.** If the composite adds information that is not reproduced by its distribution and its relationship with repository and file length, its AUC/AP increment should exceed most increments obtained with corresponding placebo features. This is a stress-test benchmark, not a fully specified conditional-independence test: the row permutation also breaks repeated-file correlations and some relationships with history predictors.

**Exact implementation.** `task_a1()` in `code/task_a.py` fits both the original replacement parameterization (history plus one feature versus history plus conventional structure) and a nested addition (conventional baseline plus one feature). The first placebo permutes omega within repository × empirical LOC-decile cells, separately in training and holdout. The second randomly permutes omega over each whole split, preserving that split's marginal distribution exactly. The code also substitutes gzip in each parameterization and fits an unadjusted gzip-only diagnostic. Neither test labels nor training labels determine the permutations.

**Observed fitted-model metrics:**

""" + md_table(metrics1[["model", "roc_auc", "average_precision", "brier_score", "log_loss"]]) + """

**Placebo comparison:**

""" + md_table(placebo[["placebo", "parameterization", "metric", "observed_delta", "placebo_q025", "placebo_median", "placebo_q975", "inside_central_95pct_placebo_envelope", "upper_tail_fraction_plus_one"]]) + """

The envelope is the central interval of the simulated placebo increments, not a confidence interval for the actual increment. The plus-one upper-tail fraction and its Monte Carlo standard error are retained in the output; they must not be called an exact randomization p-value. Every favorable and unfavorable comparison is retained.

**Outputs.** `results/task_a/a1/observed_metrics.csv`, `placebo_distribution.csv`, `placebo_comparison.csv`, `observed_paired_repository_intervals.csv`, `observed_bootstrap_draws.npz`, `status.json`, `run_receipt.json`.

**Implication.** An actual increment inside the placebo envelope weakens the claim that the increment identifies opacity-specific information. An increment beyond that envelope warrants further investigation but does not establish a CKU construct, because the permutation schemes do not exhaust all reducible explanations.

**Conditional paragraph, usable only for comparisons whose condition holds:** “In exploratory placebo analyses of the previously inspected holdout, the composite's discrimination increment fell within the central placebo envelope under the specified feature-randomization scheme. The observed increment therefore did not distinguish the composite from that benchmark. This result weakens an opacity-specific interpretation without establishing that all useful incremental effects are absent.”

## A2. Flexible size and age control

**Hypothesis.** The added value of omega should persist after flexible control of file length, byte size and age if it captures information beyond these features. A language-specific adjustment additionally requires labelled training support for each target language.

**Exact implementation.** `task_a2()` uses restricted cubic splines of log(1 + LOC), log(1 + bytes), and log(1 + nonnegative file age). Knot quantiles are fixed at 0.05, 0.275, 0.50, 0.725, and 0.95 of the training distribution. Median imputation, spline knots and scaling use training observations only. The comparison retains the remaining history variables, conventional structural variables and categorical suffix/language terms, and adds omega as a nested term. A companion interaction model includes spline-by-language interactions for languages represented in training.

**Critical support check:**

""" + md_table(language) + """

The present source has no labelled training support for the holdout languages. The requested target-language interactions are therefore **NOT ESTIMABLE**. Predictions for unseen languages use the common curve, so their apparently completed design matrix must not be described as having adjusted for those languages' size effects. The following pooled-spline result is executable and informative as a restricted sensitivity analysis; the full requested language-adjusted test remains unperformed in an identifiable form.

**Pooled-spline increment and paired repository intervals:**

""" + md_table(ci2.loc[ci2.comparator.eq("pooled_splines_omega"), ["metric", "estimate", "ci_low", "ci_high", "n_draws", "n_valid"]]) + """

**Outputs.** `results/task_a/a2/language_support.csv`, `model_details.json`, `metrics.csv`, `paired_repository_intervals.csv`, `bootstrap_draws.npz`, `status.json`, `run_receipt.json`.

**Implication.** Disappearance of the increment under pooled flexible curves supports size/age confounding as an adequate explanation within that specification. Persistence does not remove the unsupported language-transport assumption. Testing the requested interactions requires new, outcome-independent training repositories with C-family, Python and Go support; test observations must not be moved into training to manufacture that support.

**Conditional paragraph:** “The incremental association was assessed after replacing linear size and age terms with restricted cubic splines fitted to the training panel. The requested language-specific adjustment could not be estimated for the target languages because those languages were absent from the labelled training panel. The spline analysis is therefore a pooled sensitivity analysis and cannot establish independence from language-specific size relationships.”

## A3. Holdout-selection sensitivity

**Hypothesis.** If the headline discrimination increment is stable to repository composition, its sign and magnitude should be similar across retained holdout versions and across eligible subsets of the final repository pool. The calculation does not assume that those subsets are independent samples.

**Exact implementation.** `task_a3()` joins the archived score files to each historical panel by repository, snapshot key and path, asserts one-to-one score and label alignment, and recomputes the original composite-minus-conventional contrast. It then enumerates every nonempty subset of the final repositories and retains every subset meeting the requested threshold of at least 20 positive observations. Models remain frozen; no subset is used to refit or select a preferred result.

**Retained historical versions:**

""" + md_table(versions[["version", "n", "positives", "n_repositories", "delta_roc_auc", "delta_average_precision"]]) + """

**Complete-subset distribution:**

""" + md_table(subset[["metric", "eligible_subsets", "minimum", "median", "maximum", "negative_subsets", "positive_subsets"]]) + """

**Outputs.** `results/task_a/a3/holdout_versions.csv`, `all_repository_subsets_min20positives.csv`, `selection_sensitivity_summary.csv`, `status.json`, `run_receipt.json`.

**Implication.** Sign changes demonstrate sensitivity of the displayed contrast to the evaluation population. This is not a selection-corrected confidence interval, evidence of intentional misconduct, or a probability distribution over all possible repositories. AP is prevalence-sensitive; every subset row includes its prevalence. Historical versions can differ in observations and fitted models as well as repository membership.

**Conditional paragraph:** “The composite-minus-conventional discrimination difference varied across the retained holdout versions and across eligible subsets of the final repository pool. Some eligible subsets reversed the sign of the increment. These overlapping-subset calculations document evaluation-population sensitivity; they do not provide independent replications or correct the original selection process.”

## A4. Label-noise scenarios

**Hypothesis.** P1 and P2 interpretations that change under plausible mapping perturbations are sensitive to label construction. Stability to a stipulated perturbation does not establish label validity or estimate an actual error rate.

**Exact implementation.** `task_a4()` deletes positive labels at the requested nominal rates of 5%, 10%, and 20%. The row mechanism deletes the integer ceiling of the requested number; the file-block mechanism jointly deletes positive snapshots of selected repository/path identities until at least that number is reached. The file-block version approximates a missed path mapping; it is not an advisory-specific deletion model. Both requested and realized fractions are saved. Each draw is evaluated with fixed clean fitted scores and with both models refitted to perturbed training labels. The code retains the AUC/AP difference and high-versus-low opacity calibration gaps using all evaluated observations.

For the requested addition of false positives, the code accepts only supplied, hash-checked candidate rows whose paths are verified as cochanged with a fixing commit inside the relevant window. It adds up to the number of deleted positives among these eligible observed negatives. The attached package does not supply that pool. Accordingly, the cochanged false-positive scenario is **NOT RUN**; arbitrary negatives are not substituted for missing cochange evidence.

**Selected file-block/refit summaries from the executed false-negative scenario:**

""" + md_table(noise_subset) + """

The quantiles above describe the stipulated perturbation distribution, conditional on the attached data. They are not confidence intervals for a population effect. A positive signed calibration gap means observed events exceed mean predictions; a positive absolute-gap difference means that the high-opacity band's mean calibration error is larger in absolute magnitude than the low-opacity band's. These are group-mean diagnostics and can miss within-band miscalibration.

**Outputs.** `results/task_a/a4/noise_replicates.csv`, `noise_summary.csv`, `clean_metrics.csv`, `clean_calibration_bands.csv`, `cochanged_candidates_REQUIRED_SCHEMA.csv`, `status.json`, `run_receipt.json`.

**Complete cochange preparation and execution:**

```bash
python3.11 code/task_a_prepare_labels.py cochanged-collect \
  --clones local_clone_paths.json --clones-sha256 ACTUAL_SHA256 \
  --out author_generated/cochanged
python3.11 code/task_a.py --task a4 --cochanged-candidates author_generated/cochanged/cochanged_candidates.csv \
  --cochanged-sha256 ACTUAL_SHA256 --noise-replicates 100
```

`local_clone_paths.json` maps the exact panel repository identifiers to complete local Git clones. The collector reads Git; it neither downloads repositories nor commits changes. Cochange establishes a changed-file association, not proof that the file's latent vulnerability state is negative. The simulated false-positive label is therefore explicitly relative to the observed endpoint.

**Conditional paragraph:** “The P1 and P2 summaries were sensitive to the specified mapping-error perturbation, particularly when repeated observations of a file were perturbed together. This sensitivity limits the interpretation of the current rule-curated labels. The simulation describes consequences of the stipulated error mechanisms; it does not estimate their frequency in the original dataset.” Use this only if the relevant recorded scenario changes the stated conclusion; otherwise say that the conclusion was stable *under that particular scenario*, and retain all adverse scenarios.

## A5. Training-only recalibration

**Hypothesis.** If an opacity-band calibration pattern mainly reflects a reducible score-calibration problem, an externally evaluated calibrator trained without holdout labels may attenuate it. Persistence after these particular calibrators is not evidence that no other reducible explanation exists.

**Exact implementation.** `task_a5()` generates out-of-fold predictions by leaving out one entire training repository at a time. A Platt model with intercept and logit-score slope and an isotonic calibrator are fitted to the pooled training OOF scores and training labels only. The base models are then refitted on all training data and each fixed calibrator is applied to holdout predictions. Both methods are retained. The analysis repeats legacy low/middle/high opacity bands and training-derived quartiles using all observations; paired repository intervals are computed for proper-score changes and signed band gaps.

**Overall externally evaluated metrics:**

""" + md_table(calibration[["model", "roc_auc", "average_precision", "brier_score", "log_loss"]]) + """

**Composite-model legacy bands, including negatives:**

""" + md_table(cbands) + """

**Outputs.** `results/task_a/a5/training_repository_oof_scores.csv`, `training_cv_folds.csv`, `calibrator_parameters.json`, `holdout_scores.csv`, `metrics.csv`, `all_observation_calibration_bands.csv`, `band_signed_gap_repository_intervals.csv`, `paired_recalibration_intervals.csv`, `bootstrap_draws.npz`, `status.json`, `run_receipt.json`.

**Implication.** Disappearance of a pattern supplies a reducible calibration explanation. Persistence can reflect prevalence shift, covariate shift, deficient feature support, calibrator misspecification, or label error. Isotonic transformations can introduce ties and alter discrimination; the Platt transform is rank-preserving only when its fitted slope is positive. The heldout outcome is never used to choose a calibrator or fit a prevalence intercept.

**Conditional paragraph:** “Recalibration was fitted exclusively to out-of-repository predictions from the training panel and then evaluated on the existing holdout. Under the specified recalibrator, the opacity-band pattern was attenuated, providing a reducible calibration explanation for that pattern. The evaluation remains exploratory and does not establish transportability to new repositories.” If attenuation does not occur, replace the middle sentence with a factual statement of persistence and do not infer irreducibility.

## A6. Ordinary-bugfix outcome

**Status: NOT RUN.** The supplied ordinary-bugfix table consists of selected controls and does not establish complete forward-window ordinary-bugfix outcomes for every training and holdout observation. Treating every file absent from that table as negative would fabricate an outcome panel.

**Hypothesis.** Comparable positive increments for ordinary bug fixes and security events would weaken a security-specific interpretation of omega, under the negative-control assumptions. A nonsignificant difference cannot establish equality, and a null bug-fix association cannot establish security specificity.

**Complete executable preparation.** `code/task_a_prepare_labels.py ordinary-collect` reads complete local Git histories and applies an explicit nonmerge commit-subject candidate screen, excluding known security commits and security-related subjects. It outputs every candidate for score-blinded review and a coverage table requiring author attestation. `ordinary-map` refuses pending or unclear decisions, unblinded coding, incomplete history coverage or unmatched observation windows. Accepted file events are mapped to the same forward window and panel keys. The target is this declared ascertainment rule, not all latent ordinary defects; renames and unrecognised security fixes remain limitations.

```bash
python3.11 code/task_a_prepare_labels.py ordinary-collect \
  --clones local_clone_paths.json --clones-sha256 ACTUAL_SHA256 \
  --out author_generated/ordinary
# Review all candidates blind to model scores and attest the declared coverage.
python3.11 code/task_a_prepare_labels.py ordinary-map \
  --events reviewed_ordinary_events.csv --events-sha256 ACTUAL_SHA256 \
  --coverage attested_ordinary_coverage.csv --coverage-sha256 ACTUAL_SHA256 \
  --out author_generated/ordinary_panel
python3.11 code/task_a.py --task a6 \
  --bugfix-panel author_generated/ordinary_panel/ordinary_bugfix_panel.csv --bugfix-sha256 ACTUAL_SHA256
python3.11 code/task_a_compare_outcomes.py \
  --bugfix-panel author_generated/ordinary_panel/ordinary_bugfix_panel.csv --bugfix-sha256 ACTUAL_SHA256
```

The SHA-256 placeholders must be replaced with actual digests of the author-approved files; the code verifies them. `task_a6()` fits the same conventional, composite-replacement and nested-additive feature pipelines to the bug-fix outcome. `task_a_compare_outcomes.py` fits both outcomes and uses the same repository bootstrap draws to compare their within-outcome increments. It also standardizes AP to the original training security prevalence, because raw AP is not directly comparable between outcomes with different prevalence.

**Expected outputs after author collection, currently NOT RUN.** `results/task_a/a6/bugfix_metrics.csv`, `bugfix_calibration_bands.csv`, `bugfix_paired_repository_intervals.csv`, and `comparative/comparative_increment_contrasts.csv`, `paired_outcome_scores.csv`, `paired_outcome_bootstrap_draws.npz`. The present `a6/status.json` records the blocker rather than a fabricated result.

**Conditional paragraph:** “Under the same feature and evaluation pipeline, opacity also added predictive information for the ordinary-bugfix endpoint. The finding weakens a security-specific interpretation and is compatible with a generic maintenance-related signal. It does not by itself identify which process generates that association or demonstrate equivalence between the two predictive effects.”

## What these stress tests can and cannot change

The completed analyses can identify sensitivity to evaluation composition, parameterization, flexible nuisance adjustment, feature randomization, label perturbation and training-only recalibration. None supplies new untouched security outcomes or identifies an irreducible error component. Favorable results must be reported with the same exploratory status as unfavorable results. All outputs are separate from the manuscript; inserting any new result or revising its interpretation remains an author decision.
"""
    (ROOT/"reports/task_a.md").write_text(text)
    a.write_json(ROOT/"results/task_a/report_provenance.json", {
        "report_script": "code/task_a_report.py", "script_sha256": a.sha256(__file__),
        "report_sha256": a.sha256(ROOT/"reports/task_a.md"),
        "source_files": {str(p.relative_to(ROOT)): a.sha256(p) for p in sorted(R.rglob("*.csv"))},
        "analysis_class": a.ANALYSIS_CLASS})


if __name__ == "__main__": main()
