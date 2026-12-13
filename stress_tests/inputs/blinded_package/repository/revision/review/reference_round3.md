# Internal reference, language and comment-coverage review — round 3

**Checked:** 12 December 2026. **Nature:** AI-assisted internal review, not independent human peer review.

No new major bibliographic or conceptual defect detected. All 39 citation occurrences resolve to 30 checked works. All 73 supplied response records preserve the supplied comment text and contain a substantive response, locator and evidence pointer. Three minor tracker issues and two wording items were corrected. Final assembly and visual checks remain as recorded.

## Scope and counts

Current manuscript and supplement templates; all 73 supplied response records; every citation marker; selected source and implementation rechecks. Final rendered pages and assembled-package checks are a subsequent step.

The source has 6,884 main-template words (6,647 through the conclusion) and 3,230 supplementary-template words. These counts precede exhibit and reference insertion.

Citation coverage is 28 main-text occurrences and 11 supplementary occurrences, representing 30 distinct works. Shannon (1948) and Cameron et al. (2011) occur only in the supplement. Combined citation groups are expanded into separate ledger rows; recall@100 is not misclassified as a citation.

All 73 supplied records are represented: seven editorial items, twenty-four Reviewer 1 records including the reconstruction-provenance note, and forty-two Reviewer 2 items. Supplied comment strings match the source register exactly. General salutation, section headings and repeated editorial summary sentences are not counted as separate review demands.

The response-status distribution is 60 Implemented, 11 Implemented with limitation, one Author action required and one Information. This distinguishes addressing a request from supplying evidence that does not exist.

## Findings and closure

### REF-R3-01 — Minor

**Location:** Response R2-2.7-01. **Status:** Closed during round 3.

The negative-control response pointed to Supplement S2, while its supplementary analysis is in S5.

**Action:** Change the supplementary locator to S5.

**Verification:** The reviewed response snapshot now points to Supplement S5.

### REF-R3-02 — Minor

**Location:** Response R2-4-05. **Status:** Closed during round 3.

The response cited reference_round2_claim_audit.csv, which was not an existing artifact.

**Action:** Use the existing reference_round2_citation_ledger.csv filename.

**Verification:** The reviewed response snapshot now uses the existing ledger filename.

### REF-R3-03 — Minor

**Location:** Response R2-2.5-02. **Status:** Closed during round 3.

The multi-part intervention response did not explicitly explain why parallel-trend and preperiod-placebo analyses were unavailable, although this was explained elsewhere.

**Action:** Add the one-pre-change-observation limitation to this response.

**Verification:** The response now explicitly states that a single pre-change observation cannot identify parallel trends or support a pre-period placebo.

### REF-R3-04 — Minor precision

**Location:** Supplement S3.2, probability clipping. **Status:** Closed during round 3.

The phrase only where required for numeric scoring can imply that clipping is confined to selected metrics. ScoreCache stores clipped probabilities before all its metric calculations.

**Action:** Use For numerical scoring, probabilities are clipped to [10^-15, 1-10^-15].

**Verification:** The snapshot now says for numerical scoring. ScoreCache.__init__ was inspected; this is a description correction, not a new numerical discrepancy.

### REF-R3-05 — Optional editorial

**Location:** Main Section 3.7; Supplement S3.2. **Status:** Closed during round 3.

Two local phrases can be made more direct: Stored recorded event dates and manufacture an arbitrary queue.

**Action:** Use Retained event dates and depend entirely on the tie-breaking rule, respectively.

**Verification:** Both replacements appear in the reviewed snapshots. Neither change alters the substantive conclusion or supports an authorship inference.

### REF-R3-06 — Final assembly check

**Location:** Response evidence paths and rendering claims. **Status:** Pending final assembly and rendered-document check.

Some response evidence filenames are planned final-package artifacts, and the final visual checks have not yet been assessed in this pre-render review.

**Action:** Before delivery, verify every named artifact exists and then validate the final numbered references, document renders, anonymization report and package manifest.

**Verification:** Missing-at-this-stage filenames are recorded separately. No current staging placeholder is treated as a final manuscript defect.

## Conceptual and language assessment

The manuscript consistently treats opacity as an operational feature construction. It does not infer a distribution-specific positive prediction-error floor from undecidability, treat compression as exact Kolmogorov complexity, or identify CKU from classifier residuals. The supplement gives the implemented entropy, keyword-density and lexical-proxy formulas and distinguishes them from their classical antecedents.

The results retain unfavorable comparisons, describe the inspected holdout as retrospective, state the units and prevalence denominators, and separate positive-conditioned loss from subgroup calibration. The matched-change discussion does not claim that algebraic score decompositions are causal mediation or that unchanged later-event labels are measured longitudinal outcome improvement. The insurance section states the imposed frequency/severity mechanism and disclaims empirical loss validation.

The two optional round-2 prose issues are closed: historical cutpoints are distinguished from post-review choices, and the small-independent-sample caution uses direct scientific language. Local wording recommendations above concern precision, not an inference that a human or model wrote the text.

## Citation-by-citation decisions

Full paragraphs, bibliographic metadata, primary URLs, retrieval identifiers and checking scopes appear in the JSON/CSV citation ledger. Every retained citation has an explicitly limited role.

| Occurrence | Document and section | Source | Decision |
|---|---|---|---|
| R3-C01 | manuscript_template.md: 1. Introduction | shin2011 | The source directly studies complexity, churn and developer activity in vulnerability prediction; the manuscript makes no universal effect-size claim. |
| R3-C02 | manuscript_template.md: 1. Introduction | morrison2015 | Corrected attribution concerns actionable file-level prediction and granularity, consistent with the Windows study; no cross-project inference remains. |
| R3-C03 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | knight1921 | Used for the conceptual risk/uncertainty distinction, not as a statistical estimator of model residuals. |
| R3-C04 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | ellsberg1961 | Used for ambiguity in probability specification; the manuscript does not identify this with its observed residuals. |
| R3-C05 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | walley1991 | Used for imprecise-probability representations. No imprecise-probability model is claimed to have been fitted. |
| R3-C06 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | turing1937 | General computation limits are separated from the finite empirical target. |
| R3-C07 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | rice1953 | The claim is restricted to nontrivial extensional properties in the general partial-computability setting. The absence of a distributional prediction-error lower bound is correctly explained as a logical limitation. |
| R3-C08 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | li2008 | Shortest universal description is distinguished from a particular compressed length. The operational ratio is not called exact Kolmogorov complexity. |
| R3-C09 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | cilibrasi2005 | Used to motivate empirical compression summaries; normalized compression distance is not equated with the package ratio. |
| R3-C10 | manuscript_template.md: 2.1 Risk, uncertainty and limits of program analysis | hindle2012 | Used for measured statistical regularities in source-code language models, not for vulnerability or CKU validity. |
| R3-C11 | manuscript_template.md: 2.2 Structural predictors and security labels | mccabe1976 | Historical control-flow antecedent; present heuristic is explicitly an adaptation. |
| R3-C12 | manuscript_template.md: 2.2 Structural predictors and security labels | halstead1977 | Historical lexical-measure antecedent; the current normalization is not said to be validated by the book. |
| R3-C13 | manuscript_template.md: 2.2 Structural predictors and security labels | harrison1992 | Historical entropy/information-content antecedent only; no equivalence to the implemented positive weighted entropy feature is asserted. |
| R3-C14 | manuscript_template.md: 2.2 Structural predictors and security labels | elemam2001 | Size confounding is explicitly tied to object-oriented metrics and defect outcomes. |
| R3-C15 | manuscript_template.md: 2.2 Structural predictors and security labels | zimmermann2009 | Corrected wording explicitly identifies cross-project defect prediction. |
| R3-C16 | manuscript_template.md: 2.2 Structural predictors and security labels | jimenez2019 | Realistic historical vulnerability labels are relevant to the stated label-availability concern; no borrowed numerical error rate is asserted. |
| R3-C17 | manuscript_template.md: 2.2 Structural predictors and security labels | garg2022 | Noisy historical labels are the attributed subject; this does not certify current mappings. |
| R3-C18 | manuscript_template.md: 2.2 Structural predictors and security labels | sliwerski2005 | Event-to-file mapping is explicitly distinguished from tracing fix-inducing changes. |
| R3-C19 | manuscript_template.md: 2.2 Structural predictors and security labels | diversevul2023 | Dataset unit is stated as functions and kept distinct from file-snapshot outcomes; no unperformed benchmark is claimed. |
| R3-C20 | manuscript_template.md: 2.2 Structural predictors and security labels | croft2023 | Dataset quality is the attributed concern; this study does not import the source paper’s numerical error rates. |
| R3-C21 | manuscript_template.md: 3.2 Observations and label construction | nvd2026 | Official data-source documentation; access date is explicitly not treated as original data vintage. |
| R3-C22 | manuscript_template.md: 3.2 Observations and label construction | osv2026 | Official source-ecosystem documentation; no claim that live OSV is the frozen historical extract. |
| R3-C23 | manuscript_template.md: 3.5 Performance, calibration and uncertainty | saito2015 | Supports the relevance of precision-recall evaluation under imbalance. The manuscript separately defines its actual AP estimator. |
| R3-C24 | manuscript_template.md: 3.5 Performance, calibration and uncertainty | brier1950 | Supports squared probabilistic forecast error. Binary convention and constant-reference skill benchmarks are specified separately. |
| R3-C25 | manuscript_template.md: 3.5 Performance, calibration and uncertainty | guo2017 | Supports calibration background and the distinction from discrimination. The manuscript’s equal-frequency event-probability ECE is explicitly defined; it is not misattributed as the paper’s exact confidence-bin implementation. |
| R3-C26 | manuscript_template.md: 3.5 Performance, calibration and uncertainty | delong1988 | Correctly limited to correlated ROC curves; no AP or cluster-robust property is attributed. |
| R3-C27 | manuscript_template.md: 3.5 Performance, calibration and uncertainty | cameron2008 | Used for the few-cluster warning, not to certify the percentile intervals or claim implementation of the cited bootstrap-t method. |
| R3-C28 | manuscript_template.md: 3.5 Performance, calibration and uncertainty | holm1979 | Used for explicitly defined families subject to valid component tests; not described as correcting all historical analytic flexibility. |
| R3-C29 | supplement_template.md: S1. Evidence provenance, observation units and historical experiments | sliwerski2005 | Fix-inducing-change tracing is explicitly distinguished from later fixing-commit involvement of a file. The source does not certify the study’s mapping labels. |
| R3-C30 | supplement_template.md: S2. Implemented structural measurements and reconstruction | li2008 | An operational compressed/raw ratio is distinguished from exact Kolmogorov complexity. |
| R3-C31 | supplement_template.md: S2. Implemented structural measurements and reconstruction | cilibrasi2005 | Compression motivates an empirical regularity summary; the study does not call its ratio normalized compression distance. |
| R3-C32 | supplement_template.md: S2. Implemented structural measurements and reconstruction | shannon1948 | The discrete entropy definition is supported. Normalization by log2 vocabulary size and the source tokenizer are explicitly study-specific. |
| R3-C33 | supplement_template.md: S2. Implemented structural measurements and reconstruction | mccabe1976 | The keyword/operator count is explicitly not a control-flow-graph cyclomatic number. Its formula was crosschecked against the package implementation. |
| R3-C34 | supplement_template.md: S2. Implemented structural measurements and reconstruction | halstead1977 | The classical N log2(vocabulary size) formulation is distinguished from the clipped proxy. The code confirms cancellation of token count followed by fixed clipping. |
| R3-C35 | supplement_template.md: S3.2 Score definitions and aggregation | saito2015 | The precision-recall motivation is supported. The actual noninterpolated AP estimator is defined separately and matches the implementation. |
| R3-C36 | supplement_template.md: S3.2 Score definitions and aggregation | brier1950 | The binary squared-error convention and constant-reference skill calculations are explicit. Re-estimation of the oracle prevalence in each bootstrap draw is now stated. |
| R3-C37 | supplement_template.md: S3.3 Dependence, multiple comparisons and sensitivity | holm1979 | Specified multiplicity families are distinguished from the wider historical selection process. |
| R3-C38 | supplement_template.md: S3.3 Dependence, multiple comparisons and sensitivity | cameron2008 | The few-cluster warning is supported and is not presented as certification of the percentile bootstrap or proof of distribution-free inference. |
| R3-C39 | supplement_template.md: S3.3 Dependence, multiple comparisons and sensitivity | cameron2011 | The inspected author manuscript discusses small-sample limitations and the increasing-cluster asymptotic requirement. The supplement uses this as a caution; it does not claim that connected-component resampling implements the multiway sandwich estimator. |

## Source and journal checks

The limited caution about few-cluster inference is supported. It is not evidence that the present study implements the multiway variance estimator.
Author manuscript: https://faculty.econ.ucdavis.edu/faculty/cameron/research/JBESpaper2009version.pdf. Scope: Author-hosted 2009 manuscript, introduction, small-sample discussion and simulations; final 2011 issue metadata separately verified.

Current guidance supports a single-column Word submission, A4 with 20-mm margins and a 6,000–8,000-word research article excluding references/figures. It requests no page numbers and contains inconsistent IEEE/endnote examples. The editor’s explicit IEEE instruction should govern citation styling. The research-article AI rule requires disclosure and author-owned scientific content; accurate disclosure is preserved, but author/editor policy compliance cannot be certified by this review.
Sources: https://ijrcom.org/index.php/ijrc/about/submissions and https://ijrcom.org/

## Final assembly items

The following evidence basenames were not yet present when this pre-render check was made. They are expected final-package artifacts, not evidence that the calculations are absent. Their existence and content must be checked before the responses state that delivery/rendering checks are complete.

- `review_register.json` — E-01
- `revised_intext_citation_audit.csv` — E-03, R1-6-01, R2-2.8-01, R2-4-03, R2-4-05, R2-6-07
- `figure_lineage.csv` — E-05, R1-M-03, R2-3-07
- `final_quality_report.json` — E-05
- `anonymization_report.json` — E-06
- `package_index.json` — E-06
- `source_provenance.json` — R2-4-04
- `SHA256SUMS.txt` — R2-4-04

## Remaining limitations

- A response to an unavailable-data request is not equivalent to obtaining the missing data. Independent human labels, a fresh untouched evaluation cohort, complete five-year negative follow-up and repeated pre-change outcomes remain unavailable and are disclosed.
- Exact historical NVD/OSV extraction vintage and original analytic decision chronology are not recoverable from the supplied release. Access dates and hashes are not substituted for those facts.
- This review does not certify causal identification, a CKU measurement, deployable insurance validity or author/editor acceptance of the revised paper.
- Scientific prose was reviewed qualitatively for precise attribution, redundancy and unsupported rhetoric. No AI-authorship detector, authorship score or fabricated independent-human review was used.
- Final citation numbering, native-equation rendering, exhibit correspondence, output manifests, anonymization and actual word count after formatting remain to be checked on the final files.

## Reviewed snapshot hashes

- `manuscript_template.md`: `8dfe4b03fd9076789005921d5836e07af2307169cd5bb47ed1d8f80da516916c`
- `supplement_template.md`: `dac87c121b2dde35293439aa0b0b1909e83ebea98544fe0fd9b0c77d69efed03`
- `responses.json`: `1743ed63f5fe8f53108cb353d0f00d4b4d95964dcc1883292d2105b0072b97a7`
- `comments_raw.json`: `ed19f4de5510851ca2882f8ccbe7ca97c716e10410439df55270d3ed0d88ef11`
