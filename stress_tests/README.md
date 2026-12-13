# Stress tests for the CKU follow-up

Exploratory stress tests reported in Section 4.7 and Supplement S7 of the manuscript. Run instructions are in the top-level README. `results/` holds the reference run, `independent_rerun/` an independent rerun on a second machine (agreement within 1e-4). Document-audit outputs that quote confidential review material are not included.

## Scientific conclusion

The new stress tests are mixed. Some discrimination gains exceed the specified placebo benchmarks, while repository-level intervals remain wide and gzip produces a similar additive result. Other tests show sensitivity to model specification, repository selection and recalibration. These findings do not establish an opacity-specific CKU measure. They also do not justify describing every prediction as decisively falsified: P1 lacks robust support, P2's directional interpretation needs clarification, and the P3 manipulation does not identify the claimed causal effect.

The document audit identifies a missing supplement bibliography, repeated rounding errors, an overbroad response promise and chronology that cannot be fully reconstructed from the archive. Proposed repairs are separate from the unchanged originals.

## Analysis labels

- **(a) Exploratory reanalysis of an already-inspected holdout:** all Task A results and the Task D document/evidence audit. Reusing the data cannot restore an untouched holdout.
- **(b) Planned new-data confirmation:** the Task B design and OSF-format draft. Metadata selection and design simulations were executed; the new analyser/outcome study is **NOT RUN** and the proposal is **NOT PREREGISTERED**.
- The three Task C reviews are separately prepared **AI-assisted review perspectives**, not external human reviews or independent label adjudication.

## What ran and what did not

| Work | Status | Main output |
|---|---|---|
| A1 placebos, gzip and matched model comparisons | RUN | `results/task_a/a1/` |
| A2 pooled spline sensitivity | RUN | `results/task_a/a2/` |
| A2 requested target-language interactions | NOT ESTIMABLE from C-family-only training | `results/task_a/a2/language_support.csv` |
| A3 historical holdouts and eligible repository subsets | RUN | `results/task_a/a3/` |
| A4 false-negative noise sensitivities | RUN | `results/task_a/a4/` |
| A4 cochanged-file false-positive sensitivity | NOT RUN: reviewed cochange candidate pool missing | `code/task_a_prepare_labels.py` |
| A5 training-only cross-validated recalibration | RUN | `results/task_a/a5/` |
| A6 full-panel ordinary-bug-fix prediction | NOT RUN: complete outcome panel missing | `code/task_a_prepare_labels.py`, `code/task_a_compare_outcomes.py` |
| B metadata-only candidate selection | RUN; author commit and registration pending | `results/task_b_selection/` |
| B conditional power and agreement planning | RUN at the documented reference settings | `results/task_b_power/` |
| B higher-precision author simulation and exact registered joint procedure | NOT RUN | `reports/task_b_simulation_results.md` |
| B new resistance measurements, new outcomes, second-rater study | NOT RUN | `reports/preregistration_osf_draft.md` |
| D numerical, citation, package and response audit | RUN | `results/task_d/` |
| D independent second-round spot review | RUN; limited to documented representative checks | `results/task_d_second_round/` |

## Reproduce the reference executions

Use Python **3.11**. Run from this extracted package's root. The input manifest is pinned in the analysis scripts; a mismatching input fails verification. Keep the delivered ZIP as the reference record and use a working copy for reruns, because the default result paths are overwritten. The author should inspect, approve and commit final analyses under the author's own Git identity.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Existing-data analyses, retaining all favorable and unfavorable outputs.
python code/task_a.py --task all --bootstrap 2000 --placebo-replicates 499 --noise-replicates 100 --seed 20261212
python code/task_a_checks.py
python code/task_a_report.py
python code/make_task_a_figures.py

# Read-only document and reference audits.
python code/task_d_audit.py
python code/task_d_integrity.py
python code/task_d_pdf_locators.py
python code/task_d_report.py
python code/check_task_d_second_round.py
python code/check_figure_annotations.py
python code/check_reference_metadata.py
python code/finalize_reference_metadata.py
python code/finalize_citation_claim_checks.py
python code/audit_language.py

# Reconstruct the frozen candidate selection from cached metadata only.
python code/task_b_selection.py

# Exact reference simulation settings. These are design simulations, not new evidence.
python code/task_b_power.py --mode all --simulations 200
python code/report_task_b_simulation.py
```

For greater simulation precision, use a **new output directory**:

```bash
python code/task_b_power.py --mode all --simulations 1000 --output results/author_power_1000
```

That larger run is **NOT RUN in this delivery**. The simulation study uses specified data-generating assumptions and fixed score distributions. It is not a full pipeline sample-size guarantee, and its approximate specificity gate is not exact power for the proposed Holm/TOST procedure. Inspect null rejection and interval-coverage results before treating simulated power as reliable.

The selection script uses cached GitHub metadata by default. `--fetch` requests new metadata and refuses to replace an existing frozen output directory. Any new selection version needs its own recorded reason and pre-outcome author freeze; do not silently replace candidates after seeing outcomes. See [author freeze instructions](reports/author_freeze_instructions.md).

## Missing labels and future work

The Task A report gives the schemas and commands for collecting cochanged candidates and ordinary bug-fix labels from local Git histories, preserving blinded review and coverage checks. Those scripts require genuine local repositories and completed review inputs. They do not infer missing labels from a selected control set or fabricate rater decisions. Run each collector's `--help` and follow `reports/task_a.md` before supplying hash-checked external panels.

Task B requires a separate development-only measurement pilot, a justified property/harness contract, cross-language comparability checks, a final frozen protocol, an author-owned dated commit, OSF registration and independent label work before it can become a confirmatory study. Candidate lists alone do not satisfy these requirements.

## Package map

- `inputs/`: immutable copy of the supplied v2 package and supplied editorial text. `source_sha256.json` identifies every original file. The supplied Reviewer 1 report is explicitly a reconstruction; it is not represented as a recovered verbatim original.
- `code/`: complete executable scripts. Scientific analyses use Python and the pinned dependencies. `Code_Listing.md` also presents their complete source in fenced blocks.
- `results/task_a/`: new exploratory stress-test results, exact settings and hashed run receipts.
- `results/task_b_selection/`: metadata caches, selection rule, exclusions, candidate lists and hash manifest.
- `results/task_b_power/`: simulation assumptions, replicate-level outputs, summaries and execution manifest.
- `results/task_d/`: complete numerical occurrence ledger, discrepancies, source fields, document/PDF locators, citation resolution and response coverage.
- `results/reference_metadata/`: fresh DOI metadata caches, primary-source reconciliations and a separate assessment of every in-text citation's claim support. Limited source access and unresolved supplement numbering remain explicit.
- `reports/`: task reports, three adversarial perspectives, meta-review, draft preregistration, language/claim audit and proposed citation repairs.
- `figures/`: new scientific plots, underlying data, captions and provenance.
- `checks/`: numerical checks, second-round review, workbook verification and final package validation.
- `CKU_Followup_Audit.xlsx`: new follow-up tracker. Edit the author status/notes fields after taking actions; recorded audit findings remain distinct from later author decisions.

The formatted workbook was authored with the bundled `@oai/artifact-tool` JavaScript runtime. Its builder and final XML link step are included for transparency; that authoring runtime is not a Python analysis dependency. Every scientific result and audit row is available independently as CSV/JSON. A native Microsoft Excel session was not executed; export, reimport, formula, layout and XML checks are documented.

**Evidence-path convention:** the original audit preserves source paths beginning with `repository/` or `submission/`, which are relative to `inputs/blinded_package/`. References to original audit files such as `reports/reference_audit_blinded.csv` use that same source root. Paths beginning with `results/` and the new scripts in `code/` are relative to this follow-up package. This distinction preserves the source's exact file names while keeping the new results separate.

## Evidence and limits

Every reported new result points to its generating script and CSV/JSON output. Input and output digests identify the actual executions. The audit counts numerical **occurrences**, not independent findings; method constants, bibliography tokens, quotations and locators are classified separately from result matches. Embedded figure bytes were matched to released plots, but every rasterized glyph was not independently transcribed. No claim is made to have authenticated undocumented decisions, observed new outcomes, completed a second-rater label study or registered a confirmatory protocol.

The language screen identifies literal editorial candidates and unsupported inference, not the identity of an author or a reliable probability that text was generated by AI.

## Priorities

Before resubmission, inspect and rerun the available Task A analyses and Task D checks, restore the supplement's local bibliography, correct direct rounding, narrow claims and response promises, document unresolved chronology, and regenerate the submission checksums after author edits. Record each action in the tracker. Leave cochange and bug-fix tests explicitly NOT RUN until the required labels exist.

The analyser-resistance measure, independent ratings, language-balanced new development/holdout panels and registered discriminating study belong in the next paper. They cannot retroactively confirm the current holdout.
