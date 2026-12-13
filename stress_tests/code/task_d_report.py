#!/usr/bin/env python3
"""Build the read-only v2 consistency report from this session's audit outputs."""
from pathlib import Path
import argparse,json
import pandas as pd
from task_d_audit import DEFAULT_ROOT

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=DEFAULT_ROOT);a=p.parse_args();root=a.root;out=root/'results/task_d';reports=root/'reports';reports.mkdir(exist_ok=True)
 audit=json.loads((out/'audit_summary.json').read_text());integrity=json.loads((out/'integrity_summary.json').read_text());d=pd.read_csv(out/'numeric_occurrences.csv').fillna('');bad=d[d['match']=='no'].copy();bad['recommended_display']=bad['value_in_file'].map(lambda x:f'{float(x):.3f}');bad.to_csv(out/'numeric_discrepancies.csv',index=False,encoding='utf-8-sig')
 bydoc=audit['by_document'];unverified=audit['status_counts'].get('UNVERIFIED_CHRONOLOGY',0)
 error_table='| Document / location | Value in text | Unrounded value in source | Correct direct rounding | Evidence field |\n|---|---:|---:|---:|---|\n'
 for _,r in bad.iterrows():
  loc=r['location'];name={'Manuscript_Revised_Anonymous':'Manuscript 3.1','Supplementary_Methods_and_Results':'Supplement S1b','Response_to_Reviewers':'Response'}[r['document']]
  if r['document']=='Manuscript_Revised_Anonymous':loc+='; PDF line 150'
  error_table+=f"| {name}, {loc} | {r['value_in_text']} | {float(r['value_in_file']):.16g} | {r['recommended_display']} | `{r['source_locator']}` |\n"
 text=f'''# Task D — Consistency and provenance audit of the supplied v2 package

**Status: (a) exploratory audit of an already inspected holdout and its documents.** This is a read-only audit. The supplied manuscript, supplement, response, figures, result files and workbook remain unchanged. Proposed corrections are new files only.

## Principal findings

The most consequential new document defect is the missing supplement bibliography. The supplement retains local citations but ends at S6 without its reference list. The arithmetic audit identifies repeated rounding discrepancies in the newly added holdout history. The main numerical table values agree with their selected machine-readable source fields at displayed precision; that agreement does not validate label accuracy, independence or the CKU interpretation.

The audit records **{audit['numeric_occurrences']:,} numeric occurrences**: {bydoc['Manuscript_Revised_Anonymous']:,} in the manuscript, {bydoc['Supplementary_Methods_and_Results']:,} in the supplement and {bydoc['Response_to_Reviewers']:,} in the response. **{audit['match_counts']['yes']:,} explicitly bound numerical occurrences match their result field; {audit['match_counts']['no']} do not.** Other occurrences are separately classified as citations, reference metadata, locators, mathematical definitions, design settings, ordinary prose quantifiers or reviewer quotations. They are not added to the numerical pass count. **{unverified} timeline dates remain unverified from the supplied archive.**

Those counts are computed by `code/task_d_audit.py` and its explicit binding module, with output `results/task_d/audit_summary.json`. Source digests are checked before reading; no substantive value passes merely because an identical number appears somewhere in a result file. Declared method constants are not counted as verified source fields.

## Numerical discrepancies

{error_table}

The conventional AUC fields require direct rounding from full precision. Rounding an already rounded display could explain the discrepancies, but the audit does not infer how they arose. They do not change the sign of the historical contrast or justify changing an underlying estimate. Full file paths and precise JSON/CSV locators are in `numeric_discrepancies.csv`. The proposed display values are separate; the original documents have not been edited.

## Citations and references

`code/task_d_integrity.py` finds **{integrity['intext_citation_occurrences']} in-text citation occurrences**, of which **{integrity['unresolved_intext_citations']} cannot resolve to a bibliography in their own document**. All unresolved occurrences are in the supplement. Its old local numbering cannot simply be interpreted against the main reference list: the supplement's Shannon citation would point to Knight in the main list. The entries needed to restore the local list are in `supplement_citation_repair_map.csv` and `proposed_missing_supplement_references.md`. These are proposals recovered from the included earlier audit, not modifications to the supplement.

The main manuscript contains **{integrity['references']} references**. **{integrity['reference_entries_unchanged_from_prior_registry']} named entries** are unchanged after punctuation normalization from the bundled earlier bibliographic audit. The additional reference is the anonymized CKU self-citation. Current citation-to-entry resolution is checked, but continuity with an earlier audit is not a new independent full-text or publisher verification. The supplied previous occurrence ledger describes the earlier manuscript and should not be presented as the current occurrence-level claim audit.

See `intext_citation_resolution.csv`, `reference_entry_audit.csv`, and `claims_and_promises.csv` (D-P00 and D-P02). The exact provenance for the anonymized self-citation remains an author/editor record; it does not supply independent validation of CKU.

## Package integrity, locators and response coverage

The supplied `SHA256SUMS.txt` has **{integrity['supplied_manifest_mismatches']} mismatches** among **{integrity['supplied_manifest_entries']} listed files**. They are the changed submission documents and workbook, as recorded in `supplied_manifest_checks.csv`. This is a stale-manifest problem, not evidence that the present analysis has altered an input. A new complete delivery manifest should accompany the follow-up package while retaining the original archive intact.

The supplied workbook has been updated for v2; it should **not** be described as wholly stale. The reports directory explicitly describes the previous documents. The new response contains **{integrity['response_comment_ids']} comment identifiers** against **{integrity['previous_register_comment_ids']} in the earlier register; the difference is E-07, an administrative submission-deadline item, not an omitted scientific reviewer point. `response_comment_coverage.csv` records the comparison.

All **{integrity['figure_parts']} embedded figure images** are byte-identical to their named released plot files (`embedded_figure_provenance.csv`). This proves provenance of the embedded images, not that every raster glyph was independently transcribed. Numeric figure data and the corresponding scientific tables remain the authoritative values. Raster axis ticks and dynamically generated line numbers are not counted as empirical findings.

The ledger uses stable DOCX paragraph/table/cell identifiers and section names. `document_pdf_locators.csv` adds PDF page and printed line ranges only where an exact unique normalized-text match exists. For the manuscript history discrepancy, the actual value occurs on printed PDF line 150. Duplicated response text or repeated numeric table cells may have no unique full-text match; use the DOCX block locator instead of an invented line number.

## Claims requiring substantive correction or qualification

The complete issue table is `claims_and_promises.csv`. Its highest-priority interpretations are:

- **Joint falsification is not established.** Non-significant P1 contrasts do not exclude practically relevant effects. P3 did not implement a reliable opacity reduction and did not identify a causal effect. “Not supported by this operationalization and design” is defensible; “all three fail, therefore refuted” requires stronger conditions.
- **P2 changes from miscalibration to underprediction.** Overprediction is also miscalibration. A mean ratio and its interval do not establish or exclude every form of differential calibration failure.
- **All target language categories are absent from training.** `language_support.csv` and `language_support.json` show C-family training suffixes and Python/Go holdout suffixes. Unknown-category encoding is pooled extrapolation. It cannot estimate language-specific spline interactions for unseen target languages; Task A2 must expose this limitation.
- **The paired-interval promise is too broad.** The original primary contrast has both dependence schemes, while the ablation-contrast output supplies repository intervals. Per-model linked intervals do not equal paired linked intervals for every comparison.
- **Commit timing is not decision timing.** Historical outcome files support the holdout evolution, but the archive does not supply commit evidence for every S1b date. Even a commit export cannot prove which undocumented results had been seen.
- **Author-review and label-history statements need factual confirmation.** Absence of manual-rating records in this archive does not establish that no human review ever occurred. Conversely, it cannot support an independent-audit claim. The author should attest only to work actually performed and inspected.

No numerical transcription repair resolves these design issues. Additional stress tests remain exploratory, including any result unfavorable to CKU.

## Exact execution and output contract

```bash
python code/task_d_audit.py
python code/task_d_integrity.py
python code/task_d_pdf_locators.py
python code/task_d_report.py
```

Run under Python 3.11 with the supplied environment requirements. Paths resolve from each script, so another working directory is supported. The audit was executed in this session under the Python runtime recorded in `audit_summary.json` and `integrity_summary.json`.

| Output | Purpose |
|---|---|
| `numeric_occurrences.csv` | Every numeric-token occurrence in the defined Word-body scope, including native equations and table cells; section, block, context, category, source locator and status. |
| `numeric_findings.csv` | Explicit field-to-text comparisons with yes/no outcomes. |
| `numeric_discrepancies.csv` | Actual mismatches with proposed direct rounding. |
| `numeric_unresolved.csv` | Any uncategorized numeric occurrence; empty is not a claim that method definitions or chronology have been independently validated. |
| `intext_citation_resolution.csv` | Every expanded in-text citation and its target, or missing target. |
| `reference_entry_audit.csv` | Main entries and continuity with the supplied earlier bibliographic audit. |
| `supplement_citation_repair_map.csv` | Proposed missing local supplement bibliography, kept separate from source documents. |
| `claims_and_promises.csv` | Evidence-strength, scope and response-delivery issues. |
| `supplied_manifest_checks.csv` | Exact stale-checksum diagnosis. |
| `language_support.csv` | Source-based demonstration of target-language extrapolation. |
| `document_pdf_locators.csv` | Exact normalized-text mappings to supplied PDF pages/printed lines when identifiable. |

## Audit limits and internal review

This audit checks transcription, rounding, internal linkage and the scope of selected claims. It does not certify every historical source-data collection workflow, reconstruct undocumented ratings, prove absence of unrecorded analytic choices, or reread every paywalled reference. The prior registry provides bibliographic continuity, not newly independent literature verification. Mathematical formulas, declared analysis settings and layout identifiers are accounted for separately from estimates; they are not made to pass by comparing them with arbitrary occurrences in output files. The explicit `UNVERIFIED_CHRONOLOGY` rows and stronger-than-evidence flags must remain visible.

A separate internal spot review identified an overbroad classification of repeated interval values and a reported Holm-adjusted value, as well as declared constants being counted as source checks. Those classification errors were corrected in the audit code; the original numerical findings were not changed. The source-field pass count above reflects the corrected scope. This internal review is AI-assisted quality control, not independent human peer review or label adjudication.
'''
 (reports/'task_d.md').write_text(text)
 print(json.dumps({'report':'reports/task_d.md','numeric_discrepancies':len(bad),'source':'results/task_d/audit_summary.json + integrity_summary.json'},indent=2))
if __name__=='__main__':main()
