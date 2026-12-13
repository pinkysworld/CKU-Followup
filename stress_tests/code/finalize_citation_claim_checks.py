#!/usr/bin/env python3
"""Reproduce the complete, scoped citation-claim ledger from explicit evidence.

Python 3.11, standard library only. This is an integrity/coverage generator for
manual scholarly judgments. It does not automate semantic entailment, fetch
paywalled text, modify the manuscript, or resolve missing references silently.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/reference_metadata"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def key(row):
    return "|".join(row[x] for x in ("document", "location", "citation_number"))


def main():
    register = OUT / "citation_claim_evidence.json"
    evidence = json.loads(register.read_text())
    for rel, expected in evidence["input_sha256"].items():
        if sha(ROOT / rel) != expected:
            raise ValueError(f"Changed input: {rel}")
    for rel, digest in json.loads((ROOT / "inputs/source_sha256.json").read_text()).items():
        if sha(ROOT / "inputs/blinded_package" / rel) != digest:
            raise ValueError(f"Changed immutable source: {rel}")
    originals = read_csv(ROOT / "results/task_d/intext_citation_resolution.csv")
    original_keys = [key(r) for r in originals]
    if len(set(original_keys)) != len(original_keys):
        raise ValueError("Citation merge keys are not unique")
    judgments = evidence["citation_assessments"]
    if set(original_keys) != set(judgments):
        raise ValueError("Manual review does not cover exactly every citation occurrence")
    sources = evidence["source_observations"]
    outputs = []
    for r in originals:
        j = judgments[key(r)]
        if hashlib.sha256(r["context"].encode()).hexdigest() != j["expected_context_sha256"]:
            raise ValueError(f"Changed paragraph context: {key(r)}")
        if r["resolves"] == "no" and not j["claim_support_status"].startswith("MISSING_BIBLIOGRAPHY"):
            raise ValueError("An unresolved citation cannot be silently marked resolved")
        source_records = [sources[k] for k in j["source_keys"]]
        urls = list(dict.fromkeys(x for s in source_records for x in [s["primary_source_url"], *s.get("additional_source_urls", [])] if x))
        row = dict(r)
        row.update({"claim_type": j["claim_type"], "claim_support_status": j["claim_support_status"],
                    "claim_assessment": j["claim_assessment"], "primary_source_url": "; ".join(urls),
                    "content_support_status": j["content_support_status"], "claim_under_review": j["claim_under_review"],
                    "recommended_action": j["recommended_action"], "review_priority": j["review_priority"],
                    "intended_work_key": j["intended_work_key"], "supplement_mapping_status": j["supplement_mapping_status"],
                    "evidence_scope": "; ".join(s["evidence_scope"] for s in source_records),
                    "primary_content_consulted_this_session": "yes" if any(s["evidence_scope"].startswith("DIRECT_") for s in source_records) else "no",
                    "consulted_location": "; ".join(s["consulted_location"] for s in source_records),
                    "source_observation": " | ".join(s["observation_paraphrase"] for s in source_records),
                    "source_verification_limit": " | ".join(s["verification_limit"] for s in source_records),
                    "adjacent_inference_issue": j["adjacent_inference_issue"],
                    "all_claims_in_full_paragraph_verified": "no: assessment is limited to the specified local citation claim",
                    "whole_source_read_in_full": "NOT_CLAIMED",
                    "checked_date": evidence["checked_date"],
                    "context_sha256": j["expected_context_sha256"],
                    "manual_judgment_source": "results/reference_metadata/citation_claim_evidence.json#/citation_assessments/" + key(r)})
        outputs.append(row)
    leading = ["document", "location", "citation_number", "claim_support_status", "claim_assessment", "primary_source_url"]
    fields = leading + [k for k in outputs[0] if k not in leading]
    target = OUT / "citation_claim_checks.csv"
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader(); writer.writerows(outputs)
    blocks = read_csv(ROOT / "results/task_d/document_blocks.csv")
    bridge = next(r["text"] for r in blocks if r["document"] == "Manuscript_Revised_Anonymous" and r["location"] == "P0021")
    summary = {
        "citation_rows_in_input": len(originals), "citation_rows_reviewed": len(outputs),
        "coverage_complete_exact_keys_and_context_hashes": set(original_keys) == {key(r) for r in outputs},
        "rows_by_document": dict(Counter(r["document"] for r in outputs)),
        "rows_by_claim_type": dict(Counter(r["claim_type"] for r in outputs)),
        "rows_by_content_support_status": dict(Counter(r["content_support_status"] for r in outputs)),
        "missing_bibliography_rows_retained": sum(r["resolves"] == "no" for r in outputs),
        "rows_with_direct_primary_content_for_at_least_one_relevant_source": sum(r["primary_content_consulted_this_session"] == "yes" for r in outputs),
        "rows_with_no_fresh_primary_source_content": sum(r["primary_content_consulted_this_session"] == "no" for r in outputs),
        "scope_limit": "Coverage is exhaustive over the supplied in-text occurrence ledger. Entailment verification is scoped and incomplete where text was unavailable, a book was not read, or a proposed local bibliography remains absent. Direct-source counts include corroborating method documentation and antecedent manuscripts; they do not mean every cited original was read.",
        "manuscript_changes": "none",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "script": str(Path(__file__).relative_to(ROOT)), "script_sha256": sha(__file__),
        "input_sha256": {**evidence["input_sha256"], str(register.relative_to(ROOT)): sha(register)},
        "output_sha256": {str(target.relative_to(ROOT)): sha(target)}
    }
    counts = "\n".join(f"| {name} | {count} |" for name, count in summary["rows_by_content_support_status"].items())
    report = ROOT / "reports/citation_claim_followup.md"
    report.write_text(f'''# Citation-to-claim follow-up

## Coverage and interpretation

Every row of the Task D citation-occurrence ledger has now received a contextual claim-support assessment: **{summary['citation_rows_reviewed']} of {summary['citation_rows_in_input']} occurrences**, with exact document, paragraph and citation-number merge keys. Context hashes prevent a judgment being silently applied to different text. The main manuscript and supplement remain unchanged.

The detailed result is `results/reference_metadata/citation_claim_checks.csv`. Its `claim_support_status` separates missing bibliography from substantive support. The independent `content_support_status` describes the intended work even where the reference is missing. **All {summary['missing_bibliography_rows_retained']} unresolved supplement citations remain marked MISSING_BIBLIOGRAPHY.** Recovering the intended publication from the earlier local reference audit is a proposed repair, not a completed correction.

| Scoped content assessment | Citation occurrences |
|---|---:|
{counts}

Primary content from at least one relevant source was consulted for **{summary['rows_with_direct_primary_content_for_at_least_one_relevant_source']} occurrences**; **{summary['rows_with_no_fresh_primary_source_content']}** remain without fresh substantive primary-text access. The former count includes corroborating official method documentation and author antecedent manuscripts, and therefore must not be described as a count of fully read cited originals. A locally supported sentence does not imply that every assertion in its paragraph or every inference elsewhere in the paper is supported.

## Substantive findings

### The computability-to-risk bridge is still an argument to supply

Main P0019 is appropriately cautious. The original [Turing argument](https://www.cs.virginia.edu/~robins/Turing_Paper_1936.pdf) and [Rice paper](https://www.ams.org/journals/tran/1953-074-02/S0002-9947-1953-0053041-6/S0002-9947-1953-0053041-6.pdf) concern general effective decision procedures and nontrivial extensional properties. Those results do not specify a probability distribution over the practical files, the probability mass of difficult cases, or a positive lower bound on calibration error for the study's observed target. This is a scope inference from the statements of the results, not a new empirical finding.

Main P0012 attributes a stronger CKU proposition to anonymized reference [3]. The blinded entry does not permit verification of that source's identity, full content or editor receipt. Its identity is not inferred from the separately supplied public CKU article. That public article's abstract independently describes structural-proxy and economic-materiality claims as additional empirical hypotheses; the evidence register records it only as external context, without mapping it to [3] or exporting an author name.

Adjacent main P0021 is not itself a new citation occurrence, but it affects the interpretation of the theory citations. It says that P1–P3 would follow if opacity tracked CKU-related uncertainty. The cited theorems do not supply that implication. The needed extra assumptions concern the measured event outcome, target distribution, identifiability of the alleged residual, and how an opacity intervention changes the relevant mechanism. Treating the predictions as explicit empirical commitments is defensible; calling them necessary consequences of undecidability requires a derivation.

The existing claim ledger and adversarial reviews also explain why imprecise comparisons and an intervention that failed to change the proposed mediator do not establish that the operationalization was conclusively refuted. Citation correctness does not fix that inferential limitation.

### The exact AP formula needs a more direct method source

Supplement P0045 cites local [7], recoverable as Saito–Rehmsmeier, at the exact step-weighted average-precision formula and the statement that it is not trapezoidal area. The [original article](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) supports precision–recall evaluation under imbalance and discusses nonlinear PR interpolation; it is not the direct source located for this implementation convention. The exact definition is documented by [scikit-learn 1.8 average_precision_score](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.average_precision_score.html).

Add the versioned implementation source beside the formula when the author repairs the supplement references. Keep Saito–Rehmsmeier for the imbalance motivation. This is a citation-placement issue; the numerical AP results were not changed.

### Metric antecedents should stay distinct from the implemented proxies

The cited McCabe source is graph based. The Harrison paper uses an operator-frequency entropy construction. Cilibrasi–Vitányi concerns normalized compression distance and approximation to ideal algorithmic quantities. These sources support historical motivation and explicit distinctions, not validation of the package keyword density, token vocabulary, compressed/raw ratio or weighted opacity score. The revised paragraphs largely state those qualifications correctly, and the ledger preserves that distinction.

Halstead's book and Li–Vitányi's book were identified through primary catalog/publisher records, but the relevant book passages were not read in full. Li–Vitányi's basic complexity definition is independently corroborated by the directly consulted Cilibrasi–Vitányi discussion. The exact Halstead-volume attribution at supplement P0023 still needs an original-book passage or page. No book-level entailment is marked verified from metadata alone.

### Label and statistical citations support limited background or method claims

The consulted Shin, Morrison, Hindle, Zimmermann, Jimenez, Garg, Śliwerski, DiverseVul and Croft abstracts or original-paper openings support their narrow contextual uses. They do not establish the accuracy of this package's labels or permit importing another dataset's noise rate. SZZ identifies a tracing strategy; citing it cannot turn co-changed fixing-commit files into verified vulnerable files.

DeLong supports covariance-aware comparison of ROC areas on shared individuals. It does not validate repeated-file or event-cluster inference. Cameron and colleagues support the warning about limited clusters; their bootstrap-t or multiway-sandwich methods are not automatically the resampling algorithm in this package. The original Holm procedure supports error control for specified families with valid component tests; it does not retrospectively repair outcome-dependent study choices. These boundaries are explicit in each ledger row.

Guo and colleagues support calibration definitions and the possibility of good predictive accuracy with poor calibration. Their inspected formulation uses equal-width intervals. The present equal-frequency bins are a disclosed adaptation, whose properties are the paper's responsibility. The original Brier article's text was not available in the consulted record; the squared-loss convention is corroborated by [official versioned documentation](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.brier_score_loss.html), and the original-source limitation remains visible.

NVD's endpoint had no readable parsed body. OSV's official documentation establishes the resource identity, but neither a current web page nor its access date verifies the historical experimental extraction, retention policy or event-date fallback logic. Such claims require archived data and collector evidence.

## Remaining source-access limitations

Ellsberg was checked through its publisher record and section headings, not a full reading of the paywalled article. Walley's book was identified, but the relevant primary-book representation argument was not read. Halstead is catalog-only at the formula level. Li–Vitányi has a primary-paper corroboration for the narrow definition but no full-book reading. The ledger records author antecedent/prepublication versions distinctly for the El Emam and Cameron works. None of these qualifications means the cited claim has been shown false; they mean this audit cannot honestly mark its original-text support as fully verified.

## Reproducibility

```bash
python code/finalize_citation_claim_checks.py
```

This Python 3.11 standard-library script reads `results/reference_metadata/citation_claim_evidence.json`, verifies every registered input SHA-256 and immutable source-file SHA-256, checks exact coverage and context hashes, and emits the CSV, this report and `citation_claim_summary.json`. The JSON makes every manual scholarly judgment, source URL, consulted section, primary-content scope and limitation explicit. Offline reproduction validates that evidence register and coverage; it does not freshly retrieve remote pages or automate semantic truth. Existing bibliography-audit files are not changed.

### Adjacent claim retained for inspection

The exact user-supplied text at main P0021 is preserved here as context for the identified inference issue, without a proposed manuscript rewrite:

> {bridge}
''', encoding="utf-8")
    summary["output_sha256"][str(report.relative_to(ROOT))] = sha(report)
    (OUT / "citation_claim_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("sha256")}, indent=2))


if __name__ == "__main__":
    main()
