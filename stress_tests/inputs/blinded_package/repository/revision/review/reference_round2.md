# Internal reference and conceptual review — round 2

**Date:** 12 December 2026. **Status:** AI-assisted internal scientific check; not independent human peer review.

No remaining major conceptual or citation mismatch detected in the reviewed snapshot. Six actionable round-2 findings were corrected during the review. Two optional prose clarifications remain. This is not a claim of independent human peer review.

## Scope and reproducible identification

Full manuscript template, all genuine bracketed citation keys, every round-1 reference/claim finding, selected primary-source rechecks, and code definitions relevant to AP/ECE/Holm. Tables, figure images, final equation rendering and final numeric citation numbering are staging items and require round 3.

Reviewed snapshot SHA-256: `7d0fe7befbb07b33894b290759da89b1d4ee2a32c2aa9bc3f9cff8710c09c358`.
The reviewed template has 6,837 whitespace-delimited words, including declarations and staging placeholders; 6,600 occur through the conclusion. These are not final journal word counts because equations, tables, figures and references have not yet been inserted.

All 28 genuine bracketed citation markers resolve to 28 distinct checked works. Plain strings such as recall@100 are not citation markers. The registry contains 46 distinct works, including all 26 original references and the additions; the older szz2005 key is only an alias of sliwerski2005.

## Findings and closure during this round

### REF-R2-01 — Moderate

**Location:** Introduction, first paragraph. **Status:** Closed during round 2.

The initial revision attributed cross-project transfer difficulties to Morrison et al. (2015). The original study examines Windows releases and granularity/actionability.

**Action:** Replace the transfer attribution with limitations in actionable file-level predictions.

**Check:** The reviewed snapshot now uses the recommended actionability wording. Original paper abstract and introduction were reread.

### REF-R2-02 — Minor

**Location:** Sections 2.2 and 3.2; citation registry. **Status:** Closed during round 2.

The draft used sliwerski2005 and osv2026, which were absent from the initial key lookup.

**Action:** Bind sliwerski2005 to the already verified SZZ publication and add an official OSV documentation record with an access date.

**Check:** Canonical sliwerski2005 and new osv2026 are present. Legacy szz2005 is an alias of the same SZZ work, not an additional publication. All 28 manuscript markers resolve.

### REF-R2-03 — Minor

**Location:** Section 2.2, first paragraph. **Status:** Closed during round 2.

The domain of the Zimmermann et al. (2009) transfer study should remain explicit: its outcome is defects, not specifically vulnerabilities.

**Action:** Use cross-project defect-prediction research in the attribution.

**Check:** The reviewed snapshot now names defect prediction. The author-hosted paper abstract and introduction were reread.

### REF-R2-04 — Minor

**Location:** Section 3.5, first paragraph. **Status:** Closed during round 2.

Average precision should be distinguished from trapezoidal area under a precision-recall curve.

**Action:** Define AP as precision weighted by increments in recall, and document score ties.

**Check:** The snapshot now gives the recall-increment definition. ScoreCache.evaluate aggregates exact score ties before summing precision contributions.

### REF-R2-05 — Minor

**Location:** Section 3.7, final paragraph. **Status:** Closed during round 2.

The results referred to a twelve-test Holm intervention family without defining that family in the methods.

**Action:** Specify the composite model, all matched pairs, six scoring endpoints and two horizons as a separate post-review family.

**Check:** The snapshot now lists the six endpoints and two horizons. This matches the explicit family selection in reanalyze_supporting.py.

### REF-R2-06 — Minor editorial

**Location:** Section 4.2. **Status:** Closed during round 2.

Two sentences explained how the revision avoids saying recall doubles and how a reviewer should interpret 0.051. These read as response-letter commentary within the scientific results.

**Action:** Keep the actual retrieval counts and AP contrast; move any explanation of the earlier wording to the response tracker.

**Check:** Both editorial explanations have been removed. The numerical count changes and AP advantage of 0.0251 remain.

### REF-R2-07 — Optional editorial

**Location:** Section 3.6, first paragraph. **Status:** Optional clarification remains.

The phrase introducing either analysis during revision can sound as if the historical low/middle/high cutpoints were newly introduced.

**Action:** Suggested replacement: The all-observation analyses and training-defined quartiles were added retrospectively; retaining historical cutpoints does not make the reanalysis confirmatory.

**Check:** The current paragraph otherwise clearly identifies historical deciles and post hoc revision analyses. This is a precision improvement, not a substantive validity defect.

### REF-R2-08 — Optional editorial

**Location:** Section 5.2, statistical-validity paragraph. **Status:** Optional clarification remains.

The phrase do not manufacture a large independent sample is more rhetorical than the surrounding scientific prose.

**Action:** Suggested replacement: cannot compensate for the small number of independent repositories.

**Check:** The underlying caution about seven repositories is appropriate. This recommendation concerns register, not suspected authorship.

## Closure of the ten first-round findings

| Finding | Status | Evidence of closure |
|---|---|---|
| REF-R1-01 | Closed in reference registry | The original reference 21 DOI is corrected to 10.1007/s10664-016-9447-3 with the five-author journal record retained. That work is not cited in the current main text. Location: reference_audit/references_verified.json. |
| REF-R1-02 | Closed in revised text | The abstract and Section 2.1 explicitly separate computability theorems from the empirical prediction problem and reject identification of a positive statistical error floor or CKU from observed residuals. Location: Abstract; Section 2.1. |
| REF-R1-03 | Closed in revised text; final equation rendering pending | Classical metric antecedents are separated from implemented token heuristics. Compression ratio, normalized entropy, decision-token density and lexical-volume proxy are identified as operational measurements. The separate source-recovery check is a computational check, not construct validation. Location: Sections 2.2, 3.3, 3.8, 4.6. |
| REF-R1-04 | Closed by removal | The prior LLM/deep-learning citation bundle and its unsupported collective performance-loss assertion are absent. Section 2.2 explicitly makes no comparative detector claim. Location: Section 2.2. |
| REF-R1-05 | Closed by removal | The universal claim about small gains from metric families is absent. Results are interpreted through this sample, specific comparisons, intervals and sensitivity analyses. Location: Sections 4.2–4.3; 5.1. |
| REF-R1-06 | Closed with disclosed provenance limitation | Official documentation access dates are separated from historical extraction dates. Unknown extraction information is disclosed. The version-sensitive LLM4Vuln preprint is not used in the current main text. OSV is now independently documented. Location: Sections 3.1–3.2; Data and code declaration. |
| REF-R1-07 | Text closed; package metadata check reserved for final review | The current manuscript omits the identifying self-citation and public repository link. Earlier-work attribution is assigned to separate editorial materials. This does not certify every packaged file or document metadata field. Location: Sections 3.1; Data and code; Relation to earlier work. |
| REF-R1-08 | Closed in revised text | Rule-curated labels are not described as independently adjudicated. Reused predictions, retrospective comparisons, unchanged later-event labels and the actual scope of AI assistance are stated explicitly. Location: Sections 3.1–3.2, 3.7; Use of AI declaration. |
| REF-R1-09 | Closed in bibliographic registry; final numbering pending | Date conventions and preprint versions are recorded without treating valid online-versus-issue-year differences as fabricated sources. Final numbered bibliography requires a last correspondence check after rendering. Location: reference_audit/reference_audit.csv. |
| REF-R1-10 | Closed after round-2 clarification | DeLong is restricted to correlated ROC comparisons; clustering assumptions remain explicit; Guo supports calibration background, while this paper defines its rank bins; SZZ is distinguished from event-to-file mapping; Brier references and specified Holm families, including the twelve intervention tests, are explicit. Location: Sections 2.2, 3.5, 3.7. |

## Every revised in-text citation

The CSV and JSON companion files preserve the full paragraph, bibliographic record, URL and checking scope for each marker. The concise claim-by-claim decisions are below. No unsupported attribution remains in this reviewed snapshot.

| Citation | Location | Claim-support assessment |
|---|---|---|
| [@shin2011] | 1. Introduction | The source directly studies complexity, churn and developer activity in vulnerability prediction; the manuscript makes no universal effect-size claim. |
| [@morrison2015] | 1. Introduction | Corrected attribution concerns actionable file-level prediction and granularity, consistent with the Windows study; no cross-project inference remains. |
| [@knight1921] | 2.1 Risk, uncertainty and limits of program analysis | Used for the conceptual risk/uncertainty distinction, not as a statistical estimator of model residuals. |
| [@ellsberg1961] | 2.1 Risk, uncertainty and limits of program analysis | Used for ambiguity in probability specification; the manuscript does not identify this with its observed residuals. |
| [@walley1991] | 2.1 Risk, uncertainty and limits of program analysis | Used for imprecise-probability representations. No imprecise-probability model is claimed to have been fitted. |
| [@turing1937] | 2.1 Risk, uncertainty and limits of program analysis | General computation limits are separated from the finite empirical target. |
| [@rice1953] | 2.1 Risk, uncertainty and limits of program analysis | The claim is restricted to nontrivial extensional properties in the general partial-computability setting. The absence of a distributional prediction-error lower bound is correctly explained as a logical limitation. |
| [@li2008] | 2.1 Risk, uncertainty and limits of program analysis | Shortest universal description is distinguished from a particular compressed length. The operational ratio is not called exact Kolmogorov complexity. |
| [@cilibrasi2005] | 2.1 Risk, uncertainty and limits of program analysis | Used to motivate empirical compression summaries; normalized compression distance is not equated with the package ratio. |
| [@hindle2012] | 2.1 Risk, uncertainty and limits of program analysis | Used for measured statistical regularities in source-code language models, not for vulnerability or CKU validity. |
| [@mccabe1976] | 2.2 Structural predictors and security labels | Historical control-flow antecedent; present heuristic is explicitly an adaptation. |
| [@halstead1977] | 2.2 Structural predictors and security labels | Historical lexical-measure antecedent; the current normalization is not said to be validated by the book. |
| [@harrison1992] | 2.2 Structural predictors and security labels | Historical entropy/information-content antecedent only; no equivalence to the implemented positive weighted entropy feature is asserted. |
| [@elemam2001] | 2.2 Structural predictors and security labels | Size confounding is explicitly tied to object-oriented metrics and defect outcomes. |
| [@zimmermann2009] | 2.2 Structural predictors and security labels | Corrected wording explicitly identifies cross-project defect prediction. |
| [@jimenez2019] | 2.2 Structural predictors and security labels | Realistic historical vulnerability labels are relevant to the stated label-availability concern; no borrowed numerical error rate is asserted. |
| [@garg2022] | 2.2 Structural predictors and security labels | Noisy historical labels are the attributed subject; this does not certify current mappings. |
| [@sliwerski2005] | 2.2 Structural predictors and security labels | Event-to-file mapping is explicitly distinguished from tracing fix-inducing changes. |
| [@diversevul2023] | 2.2 Structural predictors and security labels | Dataset unit is stated as functions and kept distinct from file-snapshot outcomes; no unperformed benchmark is claimed. |
| [@croft2023] | 2.2 Structural predictors and security labels | Dataset quality is the attributed concern; this study does not import the source paper’s numerical error rates. |
| [@nvd2026] | 3.2 Observations and label construction | Official data-source documentation; access date is explicitly not treated as original data vintage. |
| [@osv2026] | 3.2 Observations and label construction | Official source-ecosystem documentation; no claim that live OSV is the frozen historical extract. |
| [@saito2015] | 3.5 Performance, calibration and uncertainty | Supports the relevance of precision-recall evaluation under imbalance. The manuscript separately defines its actual AP estimator. |
| [@brier1950] | 3.5 Performance, calibration and uncertainty | Supports squared probabilistic forecast error. Binary convention and constant-reference skill benchmarks are specified separately. |
| [@guo2017] | 3.5 Performance, calibration and uncertainty | Supports calibration background and the distinction from discrimination. The manuscript’s equal-frequency event-probability ECE is explicitly defined; it is not misattributed as the paper’s exact confidence-bin implementation. |
| [@delong1988] | 3.5 Performance, calibration and uncertainty | Correctly limited to correlated ROC curves; no AP or cluster-robust property is attributed. |
| [@cameron2008] | 3.5 Performance, calibration and uncertainty | Used for the few-cluster warning, not to certify the percentile intervals or claim implementation of the cited bootstrap-t method. |
| [@holm1979] | 3.5 Performance, calibration and uncertainty | Used for explicitly defined families subject to valid component tests; not described as correcting all historical analytic flexibility. |

## Primary-source rechecks in this round

- **morrison2015** — Original paper abstract/introduction. Source: https://www.microsoft.com/en-us/research/wp-content/uploads/2015/04/ChallengesVulnerabilityModelsMicrosoft_HotSOS.pdf
- **sliwerski2005** — Authors’ original-method page and abstract. Source: https://www.st.cs.uni-saarland.de/papers/msr2005/?lang=en
- **guo2017** — Original paper abstract and Section 2 definitions. Source: https://proceedings.mlr.press/v70/guo17a/guo17a.pdf
- **rice1953** — Publisher-hosted original paper indexed excerpts, first page and theorem/corollary passage; direct open failed. Source: https://www.ams.org/journals/tran/1953-074-02/S0002-9947-1953-0053041-6/S0002-9947-1953-0053041-6.pdf
- **cameron2008** — Authors’ working-paper abstract and published-version metadata. Source: https://www.nber.org/papers/t0344
- **zimmermann2009** — Author-hosted original paper abstract/introduction. Source: https://thomas-zimmermann.com/publications/files/zimmermann-esecfse-2009.pdf
- **osv2026** — Official documentation and database home page. Source: https://google.github.io/osv.dev/

## Scientific prose and remaining limits

The revised text now states the empirical target and the limits of identification directly. It removes the unsupported inference from undecidability to an observable positive prediction-error floor, preserves null and unfavorable results, and distinguishes computational reproduction from validation of label collection. The disclosure accurately describes AI-assisted internal checks and does not invent an independent human audit.

Several recurring scope qualifications are scientifically necessary in this revision. Their presence is not evidence of machine authorship. The suggested changes concern two local wording issues; no detector-based authorship or hallucination score is assigned.

- This is a scoped bibliographic and claim audit, not a claim to have read every paywalled article or book in full. Source-specific verification scope remains in each record.
- No automated AI-authorship detector was used, and no authorship inference is made from surface style. Prose checks concern precision, redundancy, register and unsupported rhetoric.
- Numerical estimates are chiefly assessed by separate computational reviews. This round checked selected method definitions and logical interpretations, not a second complete rerun of every experiment.
- Final equations, figure/table references, numbered citation correspondence, word count after typesetting and package metadata require the planned final review.
