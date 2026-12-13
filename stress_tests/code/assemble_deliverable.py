#!/usr/bin/env python3
"""Assemble readable task reports and a complete fenced code listing."""
from __future__ import annotations
import json, re, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def embed(name,level):
    text=(ROOT/'reports'/name).read_text()
    text=re.sub(r'^# .*\n','',text,count=1)
    text=text.replace('](../','](')  # Reports are one directory below the master.
    return re.sub(r'^(#{1,6}) ',lambda m:'#'*min(6,len(m.group(1))+level-1)+' ',text,flags=re.M).strip()

def main():
    audit=json.loads((ROOT/'results/task_d/audit_summary.json').read_text())
    sections=[('Task A — Exploratory stress tests',[('task_a.md',2),('task_a_figure_captions.md',2)]),
      ('Task B — New-data design and executed planning simulations',[('task_b_design.md',2),('task_b_simulation_results.md',2),('preregistration_osf_draft.md',2),('author_freeze_instructions.md',2)]),
      ('Task C — Adversarial review and meta-review',[('review_empirical_se.md',3),('review_statistician.md',3),('review_philosophy.md',3),('meta_review.md',3)]),
      ('Task D — Consistency, references and claims',[('task_d.md',2),('task_d_second_round_review.md',2),('figure_annotation_followup.md',2),('reference_followup.md',2),('citation_claim_followup.md',2),('language_and_claim_audit.md',2)])]
    lead=f'''# CKU follow-up report

Date: 12 December 2026. **Supplied manuscript and reported numbers unchanged.**

The deliverable addresses Tasks A–D with executed exploratory stress tests, a new-data design, three separate AI-assisted review perspectives and an evidence-linked consistency audit. The stress-test findings are mixed and are reported in both directions. The current evidence supports a careful exploratory assessment of the proposed proxy; it does not identify irreducible uncertainty or establish that all three stated predictions have been decisively falsified.

The numerical ledger accounts for **{audit['numeric_occurrences']:,} occurrences**: **{audit['match_counts']['yes']:,}** explicit source comparisons match, **{audit['match_counts']['no']}** do not, and **{audit['match_counts']['not applicable']:,}** are separately classified. These counts come from `code/task_d_audit.py` and `results/task_d/audit_summary.json`; they are not independent result counts. The most immediate package defect is the supplement's missing local bibliography. Proposed corrections are kept separate from the source documents.

## How to use this report

Read Task A before deciding which exploratory findings to add to a new section. Task B is a design proposal with executed metadata selection and conditional simulations, not a registered or completed confirmatory study. Task C supplies critical perspectives and revision priorities. Task D provides the exact numerical, citation and response checks. The accompanying workbook exposes all audit rows and editable author-action fields.

For every computation, use the named script and output file. The complete source is in `code/` and in [Code_Listing.md](Code_Listing.md). Installation and exact reference-run commands are in [README.md](README.md). No GitHub commit, journal submission, OSF registration, second-rater record or new empirical outcome is represented as completed.

The final analyses and all commits remain for the author to execute, inspect and approve. The author should preserve the delivered ZIP as a reference and rerun from a working copy.
'''
    chunks=[lead]
    for title,files in sections:
        chunks.append('\n## '+title+'\n')
        for name,level in files:
            if level==3:
                heading=(ROOT/'reports'/name).read_text().splitlines()[0].lstrip('# ')
                chunks.append('\n### '+heading+'\n')
            chunks.append(embed(name,level))
    chunks.append('''
## Prioritized author plan

1. **Before resubmission:** rerun the available Task A analyses and Task D audit, inspect both favorable and unfavorable results, and resolve the numerical and citation findings. The supplied-data Task A runtime is recorded in its receipts; missing-label collection is not included in that runtime.
2. **Author text decisions:** restore the supplement's bibliography, apply direct rounding, distinguish lack of support from falsification, align P2's estimand with its wording, and state that P3 did not identify the intended causal effect. Reconcile response promises and chronology, then regenerate the submission manifest.
3. **Keep missing analyses visible:** cochanged false positives, full-panel ordinary bug fixes and unsupported target-language interactions cannot be completed from the attached observations alone. Do not silently substitute unrelated negatives or move holdout files into training.
4. **Next paper:** validate the analysis-resistance measure, complete a development-only pilot, justify effect margins, repair small-cluster inference where simulations show false-positive inflation, freeze the protocol and candidate lists under the author's Git identity, register before labels, and conduct independent rating and new-data collection.

All proposed text in this report remains a proposal. None has been inserted into the supplied manuscript.
''')
    (ROOT/'Followup_Report.md').write_text('\n\n'.join(chunks)+'\n')
    code=['# Complete source listing\n\nAll files below are delivered separately in `code/`. Scientific scripts target Python 3.11. The Excel builder uses the documented bundled JavaScript authoring runtime. These are complete files, not excerpts.\n']
    file_records=[]
    for p in sorted((ROOT/'code').glob('*')):
        if p.suffix not in {'.py','.mjs'}:continue
        language='python' if p.suffix=='.py' else 'javascript'
        text=p.read_text();fence='````' if '```' in text else '```'
        code.append(f'\n## {p.relative_to(ROOT)}\n\n{fence}{language}\n{text.rstrip()}\n{fence}\n')
        file_records.append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    (ROOT/'Code_Listing.md').write_text('\n'.join(code))
    (ROOT/'checks/assembled_report_sources.json').write_text(json.dumps({'script':'code/assemble_deliverable.py','reports':[{'path':'reports/'+n,'sha256':hashlib.sha256((ROOT/'reports'/n).read_bytes()).hexdigest()} for _,fs in sections for n,_ in fs],'code_files':file_records},indent=2)+'\n')
    print(json.dumps({'report':'Followup_Report.md','complete_code_listing':'Code_Listing.md','code_files':len(file_records)}))
if __name__=='__main__':main()
