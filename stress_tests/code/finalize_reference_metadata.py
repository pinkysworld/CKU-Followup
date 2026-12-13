#!/usr/bin/env python3
"""Finalize the frozen CKU v2 reference audit, without editing source documents.

Python 3.11; standard library only. Replays SHA-checked Crossref records and an
explicit, separately stored manual primary-source reconciliation register.
It does NOT perform a new network fetch or claim to automate full-text entailment.
Run after code/check_reference_metadata.py has prepared its cached records.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/reference_metadata"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def norm(value):
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", value)


def initials(value):
    return "".join(t[0] for t in re.findall(r"[A-Za-z]+", str(value))).upper()


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def author_checks(entry, metadata):
    """Use actual cited author text; preserve surname order and given initials."""
    cited = entry.split("“", 1)[0].strip().rstrip(",")
    if "“" not in entry:
        # Only the two DOI-bearing books require a title boundary.
        marker = "Statistical Reasoning" if "Statistical Reasoning" in entry else "An Introduction"
        cited = entry.split(marker, 1)[0].strip().rstrip(",")
    people = [x.strip() for x in re.split(r",\s*(?:and\s+)?|\s+and\s+", cited) if x.strip()]
    records = metadata.get("author", [])
    if len(people) != len(records):
        return "MISMATCH_AUTHOR_COUNT", "NOT_CHECKED", json.dumps(people, ensure_ascii=False)
    uncertain = []
    for text, author in zip(people, records):
        family = author.get("family", "")
        if not norm(text).endswith(norm(family)):
            return "MISMATCH_AUTHOR_ORDER_OR_NAME", "NOT_CHECKED", json.dumps(people, ensure_ascii=False)
        # The surname boundary is located by word count, including El Emam / Le Traon.
        n_family = len(family.split())
        cited_given = " ".join(text.split()[:-n_family])
        a, b = initials(cited_given), initials(author.get("given", ""))
        if a != b:
            if a.startswith(b) or b.startswith(a):
                uncertain.append(f"{family}: cited {a}; deposited {b}")
            else:
                return "MATCH_ORDERED_NAMES", "MISMATCH_INITIALS", json.dumps(people, ensure_ascii=False)
    return "MATCH_ORDERED_NAMES", ("PARTIAL_INITIALS: " + "; ".join(uncertain)) if uncertain else "MATCH_INITIALS", json.dumps(people, ensure_ascii=False)


def title_check(entry, metadata, override):
    cited = re.search(r"“(.+?)”", entry)
    title = cited.group(1) if cited else override.get("book_title", "")
    deposited = " ".join(metadata.get("title", []))
    sub = " ".join(metadata.get("subtitle", []))
    return "MATCH" if norm(title) in {norm(deposited), norm(deposited + sub)} else "MISMATCH"


def container_check(entry, metadata, spec):
    # Each alias explicitly records the abbreviated venue printed in the entry
    # and identifying words required in the publisher-deposited venue.
    if spec.get("book_title"):
        return "NOT_APPLICABLE_BOOK"
    for cited in spec["cited_venue_tokens"]:
        if norm(cited) not in norm(entry):
            raise ValueError(f"Cited venue alias absent: {cited}")
    observed = " ".join(metadata.get("container-title", []))
    return "MATCH_VENUE_OR_DECLARED_ABBREVIATION" if all(norm(token) in norm(observed) for token in spec["metadata_venue_tokens"]) else "MISMATCH"


def volume_issue_check(entry, metadata):
    volume = re.search(r"vol\.\s*([^,]+)", entry)
    issue = re.search(r"(?<!Art\. )no\.\s*(\d+)", entry)
    notes = []
    if volume:
        expected = volume.group(1).strip()
        if "ser. 2" in entry:
            expected = "s2-" + expected
        notes.append("VOLUME_MATCH" if norm(expected) == norm(metadata.get("volume", "")) else "VOLUME_MISMATCH")
    if issue:
        notes.append("ISSUE_MATCH" if issue.group(1) == str(metadata.get("issue", "")) else "ISSUE_MISMATCH")
    return "; ".join(notes) or "NOT_CITED"


def pagination_check(entry, metadata, reconciliation):
    cited = re.search(r"pp\.\s*(\d+)[–-](\d+)", entry)
    checks = []
    if cited:
        pages = "-".join(cited.groups())
        deposited = str(metadata.get("page", "")).replace("–", "-")
        if pages == deposited:
            checks.append("PAGE_RANGE_MATCH")
        elif pages == reconciliation.get("confirmed_pages"):
            checks.append("PAGE_RANGE_CONFIRMED_BY_PRIMARY_RECORD")
        else:
            checks.append("PAGE_RANGE_MISMATCH_OR_UNRESOLVED")
    article = re.search(r"Art\. no\.\s*([A-Za-z0-9]+)", entry)
    if article:
        candidates = [str(metadata.get("article-number", "")), str(metadata.get("page", ""))]
        checks.append("ARTICLE_IDENTIFIER_MATCH" if article.group(1) in candidates else "ARTICLE_IDENTIFIER_NOT_DEPOSITED")
    return "; ".join(checks) or "NOT_CITED"


def main():
    inputs = OUT / "doi_metadata_checks.csv"
    previous = json.loads((OUT / "run_manifest.json").read_text())
    if sha(inputs) != previous["outputs"]["doi_metadata_checks.csv"]:
        raise ValueError("DOI audit changed since its run manifest")
    refs = ROOT / "results/task_d/reference_entry_audit.csv"
    if sha(refs) != previous["references_input_sha256"]:
        raise ValueError("Reference extraction changed since DOI audit")
    sources = json.loads((OUT / "source_reconciliations.json").read_text())
    source_manifest = ROOT / "inputs/source_sha256.json"
    if sha(source_manifest) != previous["source_manifest_sha256"]:
        raise ValueError("Immutable source manifest changed")
    for rel, digest in json.loads(source_manifest.read_text()).items():
        if sha(ROOT / "inputs/blinded_package" / rel) != digest:
            raise ValueError(f"Immutable source changed: {rel}")
    rows = read_csv(inputs)
    results = []
    input_hashes = {str(inputs.relative_to(ROOT)): sha(inputs), str(refs.relative_to(ROOT)): sha(refs),
                    "results/reference_metadata/source_reconciliations.json": sha(OUT / "source_reconciliations.json"),
                    "inputs/source_sha256.json": sha(source_manifest)}
    for row in rows:
        n = str(int(row["reference_number"]))
        spec = sources["references"][n]
        rec = dict(row)
        rec["prior_automatic_status"] = rec.pop("status")
        rec.update({"final_status": spec["final_status"], "primary_source_url": spec.get("primary_source_url") or ("https://doi.org/" + row["doi"] if row["doi"] else ""),
                    "secondary_source_urls": "; ".join(spec.get("secondary_source_urls", [])),
                    "reconciliation": spec["reconciliation"],
                    "remaining_unverified_fields": spec.get("remaining_unverified_fields", ""),
                    "manual_evidence_basis": spec.get("evidence_basis", "Publisher-deposited Crossref metadata fetched in this session; checks computed below."),
                    "secondary_content_check": spec.get("secondary_content_check", ""),
                    "evidence_checked_date": sources["checked_date"],
                    "full_text_entailment_check": "NOT_PERFORMED",
                    "anonymity_preserved": "yes"})
        if row["doi"]:
            path = ROOT / row["metadata_file"]
            if sha(path) != row["metadata_sha256"]:
                raise ValueError(f"Changed DOI metadata: {path}")
            input_hashes[row["metadata_file"]] = sha(path)
            payload = json.loads(path.read_text())
            metadata = payload["metadata"]
            names, given, cited = author_checks(row["entry"], metadata)
            rec.update({"author_order_name_check": names, "author_initial_check": given, "cited_author_text": cited,
                        "final_title_check": title_check(row["entry"], metadata, spec),
                        "container_check": container_check(row["entry"], metadata, spec),
                        "volume_issue_check": volume_issue_check(row["entry"], metadata),
                        "pagination_check": pagination_check(row["entry"], metadata, spec),
                        "metadata_publisher": metadata.get("publisher", ""),
                        "metadata_retrieved_at_utc": payload["retrieved_at_utc"],
                        "publisher_edition_check": spec.get("publisher_edition_check", "Publisher not separately asserted for this journal/proceedings entry."),
                        "core_identity_checked": "yes"})
            for key in ["doi_match", "year_match"]:
                if row[key].lower() != "true":
                    raise ValueError(f"Unexpected unresolved core check {n}: {key}={row[key]}")
            for key in ["author_order_name_check", "author_initial_check", "final_title_check", "container_check", "volume_issue_check", "pagination_check"]:
                if "MISMATCH" in rec[key]:
                    raise ValueError(f"Unexpected mismatch {n}: {key}={rec[key]}")
        else:
            for key in ["author_order_name_check", "author_initial_check", "final_title_check", "container_check", "volume_issue_check", "pagination_check", "publisher_edition_check"]:
                rec[key] = spec.get(key, "MANUAL_PRIMARY_RECORD_CHECK; see reconciliation")
            rec["core_identity_checked"] = spec.get("core_identity_checked", "yes")
        results.append(rec)
    # Stable, editor-friendly lead fields, followed by the full inherited record.
    leading = ["reference_number", "final_status", "primary_source_url", "reconciliation", "remaining_unverified_fields", "entry", "source_location"]
    fields = leading + [k for k in dict.fromkeys(k for row in results for k in row) if k not in leading]
    target = OUT / "final_reference_checks.csv"
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader(); writer.writerows(results)
    summary = {
        "reference_entries": len(results), "doi_records_checked": sum(bool(r["doi"]) for r in results),
        "non_doi_entries": sum(not bool(r["doi"]) for r in results),
        "final_status_counts": dict(Counter(r["final_status"] for r in results)),
        "fresh_crossref_page_flags_reconciled_without_error": sum("PAGE_RANGE_CONFIRMED_BY_PRIMARY_RECORD" in r["pagination_check"] for r in results),
        "ordered_doi_author_name_checks_matched": sum(r["author_order_name_check"] == "MATCH_ORDERED_NAMES" for r in results),
        "doi_entries_with_partial_author_initial_support": sum(r["author_initial_check"].startswith("PARTIAL_INITIALS") for r in results),
        "confirmed_bibliographic_mismatches_in_checked_fields": sum(any("MISMATCH" in r[k] for k in ["author_order_name_check", "author_initial_check", "final_title_check", "container_check", "volume_issue_check", "pagination_check"]) for r in results),
        "no_mismatch_does_not_establish_every_field_or_claim": True,
        "scope": "Bibliographic metadata and explicit source reconciliation only. No full-text entailment test; unresolved fields retained.",
        "reproduced_at_utc": datetime.now(timezone.utc).isoformat(),
        "script": str(Path(__file__).relative_to(ROOT)), "script_sha256": sha(__file__),
        "input_sha256": input_hashes, "output_sha256": {str(target.relative_to(ROOT)): sha(target)},
        "manual_evidence_replay_limitation": "Manual primary-source observations are recorded explicitly in source_reconciliations.json. Offline execution validates that register and cached metadata, not the current live contents of those external URLs."
    }
    report = ROOT / "reports/reference_followup.md"
    report.write_text(f'''# Fresh reference metadata follow-up

## Findings and scope

This follow-up checks the **{summary['reference_entries']} references in the revised main manuscript** against freshly retrieved publisher-deposited DOI metadata and explicitly recorded primary-source bibliographic observations. It preserves every source document. The results are in `results/reference_metadata/final_reference_checks.csv`; each row includes the submitted entry, document locator, primary URL, field checks, reconciliation, remaining limitations, and the original automated-check fields.

The audit processed **{summary['doi_records_checked']} DOI records** and **{summary['non_doi_entries']} entries without a DOI**. Ordered author names match in all **{summary['ordered_doi_author_name_checks_matched']} DOI records**. The checked fields contain **{summary['confirmed_bibliographic_mismatches_in_checked_fields']} confirmed bibliographic mismatches**. This is a bounded finding: some minor fields and an anonymized entry remain unverifiable, and metadata matching does not establish that the cited publication supports a particular argument.

The **{summary['fresh_crossref_page_flags_reconciled_without_error']} automated page-range flags are resolved without finding an error**. Crossref deposited only the first page for Ellsberg and DeLong; the fuller primary records support the manuscript's complete page ranges. These entries should not be corrected to first-page-only citations.

## Reconciliations that matter

| Main reference | Finding | Source and implication |
|---|---|---|
| [5] Ellsberg | Crossref records only page 643; the manuscript has 643–669. | The [OUP publisher record](https://academic.oup.com/qje/article-abstract/75/4/643/1913802) supports the full range. The manuscript range is retained. |
| [27] DeLong et al. | Crossref records only page 837; the manuscript has 837–845. | The [PubMed record](https://pubmed.ncbi.nlm.nih.gov/3203132/) gives 837–45, the abbreviated form of 837–845. The manuscript range is retained. |
| [7] Turing | The series/volume notation and online date differ in form. | Deposited volume `s2-42` corresponds to series 2, volume 42. The print year is 1937; the 2016 online date is a later digital publication date. [DOI record](https://doi.org/10.1112/plms/s2-42.1.230). |
| [9] Li and Vitányi | The cited edition year and digital release year differ. | The [publisher book record](https://link.springer.com/book/10.1007/978-0-387-49820-1) identifies the third edition with copyright 2008 and an eBook release in 2009. The cited edition and year are supported. |
| [17] Jimenez et al. | The initial cached Crossref record omitted the conference city; a later primary-text check resolves it. | The [author-hosted original PDF](https://solar.cs.ucl.ac.uk/pdf/jimenez2019importance.pdf), first-page ACM Reference Format and conference footer, explicitly confirms Tallinn, Estonia. The ledger distinguishes the metadata-only phase from this subsequent content verification. |
| [18] Garg et al.; [24] Saito and Rehmsmeier | Article identifiers are deposited in different fields. | `169` is an article-number field; `e0118432` is deposited in the page field. Both agree with their manuscript identifiers and should be treated as article identifiers. |
| [4] Knight; [13] Halstead; [26] Guo et al.; [29] Holm | Non-DOI bibliographic identities are supported by catalog/publisher/original-article records. | Sources are the [Library of Congress](https://www.loc.gov/item/21012860/), [KIT catalog](https://katalog.bibliothek.kit.edu/bib/1007714) with [Google Books](https://books.google.com/books/about/Elements_of_Software_Science.html?id=rRIpAQAAMAAJ), [PMLR](https://proceedings.mlr.press/v70/guo17a.html), and the [original Holm scan](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf#page=2). |

## Fields that remain open

| Main reference | Remaining limitation | Appropriate treatment |
|---|---|---|
| [2] Morrison et al. | Crossref deposits Laurie Williams without the manuscript's additional middle initial A. It does not deposit the article number or conference city. | This is incomplete metadata, not a confirmed incorrect author name. Check the publisher first page for the middle initial, article number and location; preserve the current entry until the author resolves them, or normalize the author to the deposited form if appropriate. |
| [3] Anonymized CKU self-reference | The full reference and the assertion that it reached the editor cannot be established from the blinded files. | Preserve blinding. The author/editor must verify the separate reference and its receipt. A citation placeholder cannot itself establish the antecedent publication's bibliographic identity or claim support. |
| [6] Walley | Crossref identifies Springer US as publisher; the manuscript cites the historical London: Chapman and Hall imprint. | Title, author, DOI and year agree. The cached DOI publisher field does not independently verify the original imprint; inspect the original title/copyright page if a full imprint audit is required. Do not equate current DOI ownership with a correction to the original publisher. |
| [19] Śliwerski et al. | The cached conference record omits the cited workshop ordinal. | Core author/title/venue/year/page/DOI identities agree. The workshop ordinal remains unverified in this fresh metadata pass. |
| [22] NVD | The official URL was opened, but its parsed body was empty. | Record limited page-content verification. No assertion about body contents or historical data coverage follows from this visit. |
| [23] OSV | The official Introduction to OSV documentation and URL are confirmed. | This verifies a web reference, not the experimental data snapshot or extraction cutoff. |

The web-reference access dates describe consultation. They do not reconstruct the vulnerability-feed version, extraction time or event-coverage cutoff used in the experiments. Those are research-provenance questions requiring retained snapshots or extraction logs.

## Citation mapping is a separate unresolved submission issue

The fresh main-bibliography audit does not repair the supplement's local citation system. `reports/task_d.md`, `results/task_d/intext_citation_resolution.csv`, and `results/task_d/supplement_citation_repair_map.csv` document that the supplement retains a local citation sequence without its own reference list. Main-manuscript numbering cannot simply be substituted because the same numbers refer to different works. The separately supplied `results/task_d/proposed_missing_supplement_references.md` is a proposed repair for the author to inspect; no source DOCX has been edited.

The earlier bundled reference audit establishes continuity with a previous version. It is not presented as a fresh independent retrieval. This follow-up adds fresh metadata verification, while retaining the distinction between reference identity, citation-resolution correctness, and claim entailment.

## Reproduction and evidence boundaries

Run from the extracted package root with Python 3.11:

```bash
python code/finalize_reference_metadata.py
```

The standard-library script checks the earlier DOI-audit manifest, the extracted reference-table hash, every supplied source-file hash, each cached metadata-file hash, and explicit author/title/venue/volume/issue/pagination correspondences. The output summary is `results/reference_metadata/final_reference_summary.json`. The manually inspected external observations and unresolved fields are recorded in `results/reference_metadata/source_reconciliations.json` and identified as manual rather than automated checks.

The external-page observations were made during this session. Offline execution validates and replays the stored observations and cached DOI metadata; it does not re-open the live websites. A digest of the reconciliation register authenticates that local register, not the contents of a remote page. DOI metadata can be freshly retrieved again with the separate `code/check_reference_metadata.py --fetch` workflow before rerunning this finalizer.

**This is a bibliographic metadata audit, not a complete full-text entailment review.** It does not establish that computability results entail the empirical CKU predictions, that a method was implemented correctly, or that a citation supports a stronger causal or philosophical interpretation. Those questions are addressed separately in the Task D claim ledger and the adversarial reviews.
''', encoding="utf-8")
    summary["output_sha256"][str(report.relative_to(ROOT))] = sha(report)
    (OUT / "final_reference_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("sha256")}, indent=2))


if __name__ == "__main__":
    main()
