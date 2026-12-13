# Complete source listing

All files below are delivered separately in `code/`. Scientific scripts target Python 3.11. The Excel builder uses the documented bundled JavaScript authoring runtime. These are complete files, not excerpts.


## code/assemble_deliverable.py

````python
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
````


## code/audit_language.py

```python
#!/usr/bin/env python3
"""Literal editorial screen with locations, not an AI-authorship detector."""
from __future__ import annotations
import csv, hashlib, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULES={
 'falsification_language':r'\b(?:refut\w*|falsif\w*)\b|all three predictions fail',
 'universal_or_logical_claim':r'\bevery predictive comparison\b|\beach analytic decision\b|\bwould follow\b|\ball reducible explanations\b',
 'absolute_probability_claim':r'\bcannot (?:be|ever)\b|\birreducib\w*\b',
 'generic_emphasis':r'\b(?:it is important to note|it is worth noting|groundbreaking|comprehensive|novel|robust)\b',
}
def main():
    source=ROOT/'results/task_d/document_blocks.csv'
    rows=[]
    with source.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            for category,pattern in RULES.items():
                for match in re.finditer(pattern,row['text'],re.I):
                    rows.append({'document':row['document'],'location':row['location'],'section':row['section'],'screen_category':category,'matched_text':match.group(),'context':row['text'],'interpretation':'Editorial review candidate only; not a verified error or evidence of AI authorship.'})
    out=ROOT/'results/language_audit';out.mkdir(exist_ok=True)
    with (out/'literal_screen.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['document','location','section','screen_category','matched_text','context','interpretation']);w.writeheader();w.writerows(rows)
    result={'script':'code/audit_language.py','script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'input_file':str(source.relative_to(ROOT)),'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'literal_occurrences':len(rows),'categories':{k:sum(r['screen_category']==k for r in rows) for k in RULES},'scope':'Literal editorial screen. No attribution of human or AI authorship. No source changes.'}
    (out/'run_manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    report='''# Language and unsupported-claim audit

This is an editorial assessment, not an AI-authorship detector. Repetition, generic emphasis and formulaic transitions cannot by themselves establish whether a person or a model wrote a passage. The source documents have not been rewritten. The literal screen in `results/language_audit/literal_screen.csv` was generated by `code/audit_language.py`; each row retains its exact document location and context.

## Changes that matter scientifically

The most consequential language issues concern the strength of the inference. The manuscript's falsification vocabulary should distinguish failure to obtain support for P1, the mismatch between broad miscalibration and directional underprediction in P2, and the lack of an identifying manipulation for P3. These are substantive changes to claims, not cosmetic removal of words associated with AI writing. Proposed wording is supplied in `reports/meta_review.md`.

The statement that version history dates each analytical decision exceeds what retained commit dates establish. The response's statement about every predictive comparison receiving a particular inference procedure exceeds the released comparison coverage. Both are recorded with locations and evidence in `results/task_d/claims_and_promises.csv`. They should be narrowed to the records and comparisons that actually exist.

The phrase 'would follow' should not turn a computability theorem into an empirical prediction without a valid connecting argument. Similarly, persistent residual error after a finite list of controls cannot exclude all reducible explanations. The next-study design explicitly restricts the null being tested and reports its resource budget.

## Style review

Keep concrete subjects, explicit comparisons, named outcomes and qualified uncertainty. Avoid describing the exercise as definitive, exhaustive or confirmatory where the evidence is exploratory. A paragraph should state the result, its uncertainty and its design limitation without repeating the same conclusion in several emphatic forms. Retain technical terms when they have defined meanings; remove generic praise only when it adds no information.

Literal matches are not automatic errors. For example, 'irreducible' is necessary when explaining the theoretical claim, and a quotation of a reviewer may properly retain stronger language. Review each flagged passage in context. The screen does not modify quoted reviewer comments, mathematical definitions or the author's intended terminology.

## Hallucination scope

The numerical and bibliographic audits identify observable discrepancies and missing support. They do not certify every historical event or infer an independent label audit that is absent from the archive. Rater identities, exact dates of undocumented analytic decisions, the anonymized reference's full editor record and unperformed experiments remain explicitly unverified or NOT RUN. No favorable result or missing reviewer report has been invented to close those gaps.
'''
    (ROOT/'reports/language_and_claim_audit.md').write_text(report)
    print(json.dumps(result))
if __name__=='__main__':main()
```


## code/build_audit_workbook.mjs

```javascript
/* Create the NEW follow-up workbook. This never edits supplied workbooks.
   Authoring requires the ChatGPT bundled @oai/artifact-tool runtime.
   Scientific analyses themselves use only the Python requirements file. */
import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';

const root = path.resolve(process.argv[2] || '.');
const payload = JSON.parse(await fs.readFile(path.join(root, 'checks/workbook_data.json'), 'utf8'));
const outPath = path.join(root, 'CKU_Followup_Audit.xlsx');
const previewDir = path.join(root, 'checks/workbook_previews');
await fs.mkdir(previewDir, {recursive:true});
const wb = Workbook.create();
const overview = wb.worksheets.add('Overview');
for (const spec of payload.sheets) wb.worksheets.add(spec.name);
const font = 'Helvetica Neue';
const links = [];
const col = (n) => {let s='';for(;n>0;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;};
const safe = x => typeof x === 'string' && x.startsWith('=') ? "'"+x : x;

function base(sheet, title, lastCol, lastRow) {
  sheet.showGridLines = false;
  const area=sheet.getRange(`A1:${lastCol}${lastRow}`);
  area.format.font={name:font,size:10,color:'#20252A'};
  area.format.verticalAlignment='center';
  area.format.rowHeight=14;
  sheet.getRange(`A1:A${lastRow}`).format.columnWidth=2.83203125;
  sheet.getRange('B2').values=[[title]];
  sheet.getRange(`B2:${lastCol}2`).format.font={name:font,size:14,color:'#233B50'};
  sheet.getRange(`B2:${lastCol}2`).format.borders={bottom:{style:'thin',color:'#A9BDC8'}};
  sheet.getRange(`B2:${lastCol}2`).format.rowHeight=23;
  sheet.getRange('B3').values=[[sheet.name]];
  sheet.getRange('B3').format.font.color='#5B6570';
}
function header(sheet,address){
  const r=sheet.getRange(address);r.format.fill='#F2F2F2';r.format.font.bold=true;
  r.format.horizontalAlignment='center';r.format.wrapText=true;
  r.format.rowHeight=14;
}
function rowHeight(values,widths){
  let maxLines=1;
  values.forEach((v,j)=>{
    const text=String(v??''); const cap=Math.max(9,Math.floor(widths[j]*1.12));
    const lines=text.split('\n').reduce((n,line)=>n+Math.max(1,Math.ceil(line.length/cap)),0);
    maxLines=Math.max(maxLines,lines);
  });
  return maxLines===1 ? 14 : Math.min(409,14*maxLines+2);
}
for (let s=0;s<payload.sheets.length;s++) {
  const spec=payload.sheets[s],sheet=wb.worksheets.getItem(spec.name);
  const lastCol=col(spec.headers.length+1), lastRow=spec.rows.length+6;
  base(sheet,spec.title,lastCol,lastRow);
  spec.widths.forEach((w,i)=>sheet.getRange(`${col(i+2)}1:${col(i+2)}${lastRow}`).format.columnWidth=w);
  sheet.getRange('B5').values=[[spec.note]];
  sheet.getRange('B5').format.font={name:font,size:10,italic:true,color:'#525C66'};
  sheet.getRange(`B6:${lastCol}6`).values=[spec.headers];
  sheet.getRange(`B7:${lastCol}${lastRow}`).values=spec.rows.map(row=>row.map(safe));
  sheet.getRange(`B7:${lastCol}${lastRow}`).format.wrapText=true;
  sheet.getRange(`B7:${lastCol}${lastRow}`).format.horizontalAlignment='left';
  const table=sheet.tables.add(`B6:${lastCol}${lastRow}`,true,`FollowupTable${s+1}`);
  table.style='TableStyleLight1'; table.showFilterButton=true;
  header(sheet,`B6:${lastCol}6`);
  spec.rows.forEach((row,i)=>sheet.getRange(`B${i+7}:${lastCol}${i+7}`).format.rowHeight=rowHeight(row,spec.widths));
  for (const index of spec.editable || []) {
    const c=col(index+1);
    sheet.getRange(`${c}7:${c}${lastRow}`).format.fill='#FFF2CC';
  }
  if(spec.name==='Issues'){
    sheet.getRange(`I7:I${lastRow}`).dataValidation={rule:{type:'list',values:['Open','In progress','Resolved by author','Deferred with reason']}};
    sheet.getRange(`I7:I${lastRow}`).conditionalFormats.addCustom('=$I7="Open"',{fill:'#FFF2CC'});
    sheet.getRange(`C7:C${lastRow}`).conditionalFormats.addCustom('=OR($C7="high",$C7="critical")',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
  }
  if(spec.name==='Reviewer coverage'){
    sheet.getRange(`K7:K${lastRow}`).dataValidation={rule:{type:'list',values:['Review follow-up findings','Administrative action open','Resolved by author','Deferred with reason']}};
    sheet.getRange(`H7:H${lastRow}`).conditionalFormats.addCustom('=$H7=FALSE',{fill:'#FBE2D5',font:{color:'#9C2222'}});
  }
  if(spec.name==='Numeric records'){
    sheet.getRange(`H7:H${lastRow}`).conditionalFormats.addCustom('=$H7="no"',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
    sheet.getRange(`I7:I${lastRow}`).conditionalFormats.addCustom('=$I7="UNVERIFIED_CHRONOLOGY"',{fill:'#FFF2CC'});
  }
  if(spec.name==='Citation use')sheet.getRange(`E7:E${lastRow}`).conditionalFormats.addCustom('=$E7="no"',{fill:'#FBE2D5',font:{color:'#9C2222'}});
  if(spec.name==='Run inventory')sheet.getRange(`G7:G${lastRow}`).setNumberFormat('0.00');
  if(spec.name==='References')sheet.getRange(`B7:B${lastRow}`).setNumberFormat('0');
  if(spec.name==='New data candidates'){
    sheet.getRange(`E7:F${lastRow}`).setNumberFormat('#,##0');
    const dates=spec.rows.map(r=>[new Date(r[5])]);
    sheet.getRange(`G7:G${lastRow}`).values=dates;
    sheet.getRange(`G7:G${lastRow}`).setNumberFormat('yyyy-mm-dd hh:mm');
  }
  sheet.freezePanes.freezeRows(6); sheet.freezePanes.freezeColumns(2);
  spec.rows.forEach((row,i)=>row.forEach((value,j)=>{
    if(typeof value==='string' && /^https:\/\//.test(value)) {
      const cell=`${col(j+2)}${i+7}`;links.push({sheet:spec.name,cell,target:value});
      sheet.getRange(cell).format.font={name:font,size:10,color:'#23658A',underline:'single'};
    }
  }));
}

base(overview,'CKU follow-up audit and author actions','D',34);
overview.getRange('B1:B34').format.columnWidth=59;
overview.getRange('C1:C34').format.columnWidth=16;
overview.getRange('D1:D34').format.columnWidth=91;
overview.getRange('B5').values=[['Exploratory follow-up. Supplied documents and reported numbers are unchanged.']];
overview.getRange('B5').format.font.italic=true;
overview.getRange('B6:D6').values=[['Audit measure','Count','Interpretation']];header(overview,'B6:D6');
const numerical=payload.sheets.find(s=>s.name==='Numeric records').rows.length+6;
const issueEnd=payload.sheets.find(s=>s.name==='Issues').rows.length+6;
const coverageEnd=payload.sheets.find(s=>s.name==='Reviewer coverage').rows.length+6;
const citationEnd=payload.sheets.find(s=>s.name==='Citation use').rows.length+6;
const overviewRows=[
 ['Numeric occurrences inventoried',`=COUNTA('Numeric records'!B7:B${numerical})`,'Body text, native equations and table cells. Occurrences are not independent results.'],
 ['Explicit source comparisons matching',`=COUNTIFS('Numeric records'!H7:H${numerical},"yes")`,'A documented source field and comparison support each counted occurrence.'],
 ['Numerical mismatches',`=COUNTIFS('Numeric records'!H7:H${numerical},"no")`,'Two underlying rounding errors appear repeatedly. Proposed changes are unapplied.'],
 ['Separately classified occurrences',`=COUNTIFS('Numeric records'!H7:H${numerical},"not applicable")`,'Definitions, settings, citations, quotations and locators are not counted as passes.'],
 ['Timeline dates not independently verified',`=COUNTIFS('Numeric records'!I7:I${numerical},"UNVERIFIED_CHRONOLOGY")`,'Included in the preceding classification total.'],
 ['Unresolved in-text citation occurrences',`=COUNTIFS('Citation use'!E7:E${citationEnd},"no")`,'All occur in the supplement, which lacks its locally numbered bibliography.'],
 ['Supplied comments missing a response identifier',`=COUNTIFS('Reviewer coverage'!H7:H${coverageEnd},FALSE)`,'The administrative deadline item. No scientific reviewer identifier is missing.'],
 ['Follow-up issues still open',`=COUNTIFS(Issues!B7:B${issueEnd},"<>",Issues!I7:I${issueEnd},"Open")`,'Update Author status and Author notes after taking each action.']
];
overviewRows.forEach((r,i)=>{
  overview.getRange(`B${i+7}`).values=[[r[0]]];overview.getRange(`C${i+7}`).formulas=[[r[1]]];overview.getRange(`D${i+7}`).values=[[r[2]]];
});
overview.getRange('B7:D14').format.wrapText=true;
overview.getRange('B7:D14').format.rowHeight=14;
overview.getRange('C7:C14').setNumberFormat('#,##0');overview.getRange('C7:C14').format.horizontalAlignment='right';
overview.getRange('C9').conditionalFormats.addCustom('=C9>0',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
overview.getRange('C12').conditionalFormats.addCustom('=C12>0',{fill:'#FBE2D5',font:{color:'#9C2222',bold:true}});
overview.getRange('B17:D17').values=[['Priority before resubmission','Order','Reason']];header(overview,'B17:D17');
overview.getRange('B18:D23').values=[
 ['Restore the supplement bibliography',1,'Use the proposed local-numbering repair map. Review each citation in context.'],
 ['Correct the five rounded values',2,'Apply direct rounding from the exact stored values. Preserve the underlying results.'],
 ['Narrow the causal and theoretical claims',3,'Unsupported P1 evidence and an uninformative P3 manipulation do not establish three falsifications.'],
 ['Run and inspect the released stress tests',4,'Placebo, spline, subset and recalibration results are mixed. Report both directions.'],
 ['Reconcile response promises and timeline',5,'Record what is supported, what is pending and which dates cannot be reconstructed.'],
 ['Refresh the submission manifest',6,'The supplied manifest predates the updated documents. Preserve the new provenance record.']
];
overview.getRange('B18:D23').format.wrapText=true;overview.getRange('B18:D23').format.rowHeight=14;
overview.getRange('C18:C23').format.horizontalAlignment='right';
overview.getRange('B26:D26').values=[['Work requiring further data','Status','Implication']];header(overview,'B26:D26');
overview.getRange('B27:D30').values=[
 ['Cochanged-file false-positive simulation','NOT RUN','A reviewed candidate pool is required. False-negative sensitivities have run.'],
 ['Full-panel ordinary bug-fix outcome','NOT RUN','Selected matched controls cannot define all forward-window outcomes.'],
 ['Python / Go training-language interactions','Not estimable','The supplied development panel contains only C-family source files.'],
 ['New-data confirmatory study','Not registered','Metadata candidates and simulation planning are available. Author freeze and new outcomes remain pending.']
];
overview.getRange('B27:D30').format.wrapText=true;overview.getRange('B27:D30').format.rowHeight=14;
overview.getRange('B33').values=[['Detailed scripts, exact values and evidence paths are in the accompanying ZIP.']];
overview.getRange('B33').format.font.italic=true;

wb.recalculate();
const originalOpen=overview.getRange('C14').values[0][0];
const issueSheet=wb.worksheets.getItem('Issues');
const oldStatus=issueSheet.getRange('I7').values[0][0];
issueSheet.getRange('I7').values=[['Resolved by author']];wb.recalculate();
const changedOpen=overview.getRange('C14').values[0][0];
issueSheet.getRange('I7').values=[[oldStatus]];wb.recalculate();
if(changedOpen!==originalOpen-1 || overview.getRange('C14').values[0][0]!==originalOpen)throw new Error('Editable status did not update and restore the overview');
const expected=[payload.audit_summary.numeric_occurrences,payload.audit_summary.match_counts.yes,payload.audit_summary.match_counts.no,payload.audit_summary.match_counts['not applicable'],payload.audit_summary.status_counts.UNVERIFIED_CHRONOLOGY];
const actual=overview.getRange('C7:C11').values.flat();
if(JSON.stringify(actual)!==JSON.stringify(expected))throw new Error(`Count mismatch ${actual} vs ${expected}`);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:50},maxChars:3000});
await fs.writeFile(path.join(root,'checks/workbook_formula_scan.txt'),scan.ndjson);
await fs.writeFile(path.join(root,'checks/workbook_hyperlinks.json'),JSON.stringify(links,null,2));
await fs.writeFile(path.join(root,'checks/workbook_counts.json'),JSON.stringify({expected,actual,author_status_change_test:{before:originalOpen,changed:changedOpen,restored:overview.getRange('C14').values[0][0]},sheets:payload.sheets.map(s=>({name:s.name,records:s.rows.length}))},null,2));

const renders=[['Overview','A1:D33']];
for(const spec of payload.sheets){
  renders.push([spec.name,`A1:${col(Math.min(spec.headers.length+1,6))}${Math.min(spec.rows.length+6,10)}`]);
  if(spec.headers.length>6)renders.push([spec.name,`G6:${col(spec.headers.length+1)}${Math.min(spec.rows.length+6,9)}`]);
}
for(let i=0;i<renders.length;i++){
  const [sheetName,range]=renders[i];
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(previewDir,`${String(i+1).padStart(2,'0')}_${sheetName.replaceAll(' ','_')}.png`),new Uint8Array(await blob.arrayBuffer()));
}
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(outPath);
const reopened=await SpreadsheetFile.importXlsx(await FileBlob.load(outPath));
const readback=reopened.worksheets.getItem('Overview').getRange('C7:C14').values.flat();
await fs.writeFile(path.join(root,'checks/workbook_readback.json'),JSON.stringify({overview_counts:readback,expected:overview.getRange('C7:C14').values.flat(),status:'Exported and reimported with artifact-tool. Native Excel application not executed.'},null,2));
console.log(JSON.stringify({output:outPath,counts:readback,previews:renders.length}));
```


## code/build_release.py

```python
#!/usr/bin/env python3
"""Package the complete follow-up and verify its ZIP without changing inputs.

Run only after scientific outputs, workbook and reports are final. No Git or
external publishing action is performed. The archive is written next to the
package directory. SHA256SUMS covers every included file except itself.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, subprocess, sys, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT.parent/'CKU_Followup_Stress_Tests_2026-12-12.zip');args=ap.parse_args()
    originals=json.loads((ROOT/'inputs/source_sha256.json').read_text())
    # Remove only runtime-created caches. Original uploaded files are protected.
    for p in list(ROOT.rglob('*.pyc')):
        if '__pycache__' not in p.parts:continue
        try:rel=str(p.relative_to(ROOT/'inputs/blinded_package'))
        except ValueError:rel=None
        if rel not in originals:p.unlink()
    for directory in sorted(ROOT.rglob('__pycache__'),key=lambda p:len(p.parts),reverse=True):
        if not any(directory.iterdir()):directory.rmdir()
    inspect=ROOT/'CKU_Followup_Audit.xlsx.inspect.ndjson'
    if inspect.exists():inspect.unlink()
    # Refresh the report and complete source listing after all code is final.
    subprocess.run([sys.executable,str(ROOT/'code/assemble_deliverable.py')],check=True)
    manifest=ROOT/'SHA256SUMS.txt'
    if manifest.exists():manifest.unlink() # This is the NEW package manifest only.
    subprocess.run([sys.executable,str(ROOT/'code/verify_package.py'),'--write-report'],check=True)
    entries=[]
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and p not in {manifest,ROOT/'package_index.csv'}:
            entries.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p),'role':'unchanged supplied input' if str(p.relative_to(ROOT)).startswith('inputs/blinded_package/') else 'new follow-up material'})
    with (ROOT/'package_index.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','bytes','sha256','role']);w.writeheader();w.writerows(entries)
    files=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and p!=manifest]
    manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(ROOT)}\n' for p in files))
    subprocess.run([sys.executable,str(ROOT/'code/verify_package.py')],check=True)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    files.append(manifest)
    with zipfile.ZipFile(args.output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(files):z.write(p,arcname=str(Path(ROOT.name)/p.relative_to(ROOT)))
    with zipfile.ZipFile(args.output) as z:
        bad=z.testzip()
        if bad:raise RuntimeError('ZIP CRC failure: '+bad)
        check_files=len(z.namelist())
        if check_files!=len(files):raise RuntimeError('ZIP inventory mismatch')
    receipt={'archive':args.output.name,'archive_bytes':args.output.stat().st_size,'sha256':sha(args.output),'included_files':check_files,'zip_crc_test':'PASS','unchanged_source_files':len(originals),'source_manifest_sha256':sha(ROOT/'inputs/source_sha256.json'),'scope':'Complete new follow-up plus immutable supplied inputs. No manuscript edit, Git commit or external submission.'}
    receipt_path=args.output.with_suffix('.receipt.json');receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
    args.output.with_suffix('.sha256').write_text(f"{receipt['sha256']}  {args.output.name}\n")
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
```


## code/check_figure_annotations.py

````python
#!/usr/bin/env python3
"""Bounded figure annotation/source-data audit, Python 3.11, pandas/numpy.

Replays an explicit visual observation register and validates plotted-data
exports. It does not OCR PNGs, read coordinates from pixels, regenerate plots,
or modify any original source file.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "inputs/blinded_package"
OUT = ROOT / "results/task_d_figures"
NUMBER = re.compile(r"[−-]?\d[\d,]*(?:\.\d+)?")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def comments(path):
    return [html.unescape(t.strip()) for t in re.findall(r"<!--(.*?)-->", path.read_text(), re.S)]


def json_pointer(value, pointer):
    for k in pointer.strip("/").split("/"):
        value = value[int(k)] if isinstance(value, list) else value[k]
    return value


def main():
    OUT.mkdir(exist_ok=True)
    register = OUT / "figure_visual_observations.json"
    obs = json.loads(register.read_text())
    manifest_path = ROOT / "inputs/source_sha256.json"
    if sha(manifest_path) != obs["source_manifest_sha256"]:
        raise ValueError("Source manifest changed")
    for rel, expected in json.loads(manifest_path.read_text()).items():
        if sha(SRC / rel) != expected:
            raise ValueError(f"Changed source {rel}")
    if sha(ROOT / "results/task_d/embedded_figure_provenance.csv") != obs["embedded_provenance_sha256"]:
        raise ValueError("Embedded figure provenance changed")
    texts = {}
    fig_by_stem = {f["stem"]: f for f in obs["figures"]}
    for f in obs["figures"]:
        for kind in ("png", "svg"):
            if sha(SRC / f[kind]) != f[kind + "_sha256"]:
                raise ValueError(f"Changed {kind} for {f['stem']}")
        texts[f["stem"]] = comments(SRC / f["svg"])
    cache = {}

    def frame(rel):
        if rel not in cache:
            cache[rel] = pd.read_csv(SRC / rel, float_precision="round_trip")
        return cache[rel]

    annotation_rows = []
    indexed = {}
    for b in obs["scientific_annotation_bindings"]:
        stem, ci, ni = b["figure_stem"], b["svg_comment_index"], b["numeric_token_index"]
        text = texts[stem][ci]
        tokens = NUMBER.findall(text)
        token = tokens[ni]
        numeric = token.replace(",", "").replace("−", "-")
        source = b["source_path"]
        if b["source_kind"] == "json_pointer":
            expected = json_pointer(json.loads((SRC / source).read_text()), b["source_pointer"])
            selector = b["source_pointer"]
        else:
            data = frame(source)
            if b.get("filters"):
                mask = pd.Series(True, index=data.index)
                for k, v in b["filters"].items():
                    mask &= data[k].astype(str).eq(str(v))
                data = data.loc[mask]
            selector = json.dumps(b.get("filters") or {}, sort_keys=True)
            kind = b["source_kind"]
            if kind == "csv_field":
                if len(data) != 1:
                    raise ValueError("Nonunique annotation binding")
                expected = float(data.iloc[0][b["column"]])
            elif kind == "csv_count":
                expected = len(data)
            elif kind == "csv_unique":
                expected = data[b["column"]].nunique()
            elif kind == "spearman":
                a, c = b["column"].split("|")
                expected = data[a].rank(method="average").corr(data[c].rank(method="average"))
            else:
                raise ValueError(kind)
        decimals = len(numeric.split(".")[-1]) if "." in numeric else 0
        formatted = f"{float(expected):.{decimals}f}"
        match = numeric == formatted
        annotation_rows.append({"document": fig_by_stem[stem]["document"], "figure": stem,
                                "svg_comment_index": ci, "numeric_token_index": ni,
                                "visible_annotation_text": text, "quantity": b["quantity"],
                                "value_in_figure": token, "value_in_source_or_recomputed": float(expected),
                                "source_rendered_at_same_precision": formatted,
                                "source_path": source, "source_selector": selector,
                                "source_column": b.get("column") or "", "transformation": b["source_kind"],
                                "match": "yes" if match else "no",
                                "verification_scope": "Visually consulted PNG annotation; exact text recovered from matching SVG export; source field or declared recomputation checked."})
        indexed.setdefault((stem, ci), set()).add(ni)
    annotation_path = OUT / "figure_scientific_annotations.csv"
    pd.DataFrame(annotation_rows).to_csv(annotation_path, index=False)
    inventory = []
    for stem, textlist in texts.items():
        for i, t in enumerate(textlist):
            if not re.search(r"[0-9⁰¹²³⁴⁵⁶⁷⁸⁹]", t):
                continue
            if (stem, i) in indexed:
                category = "SCIENTIFIC_ANNOTATION"
                if set(range(len(NUMBER.findall(t)))) != indexed[(stem, i)]:
                    raise ValueError("An annotated number was not bound")
            elif t == "libxml2":
                category = "REPOSITORY_NAME_IDENTIFIER"
            elif "×10" in t:
                category = "UNIT_SCALE_MULTIPLIER"
            else:
                category = "AXIS_OR_COLORBAR_SCALE"
            inventory.append({"figure": stem, "svg_comment_index": i, "numeric_text": t,
                              "category": category,
                              "scope": "SVG text-comment inventory cross-read visually; not OCR or pixel completeness."})
    inventory_path = OUT / "figure_numeric_text_inventory.csv"
    pd.DataFrame(inventory).to_csv(inventory_path, index=False)
    checks = []

    def compare(stem, export_rel, source_rel, keycols, cols, scales=None):
        export = frame(export_rel)
        source = frame(source_rel)
        if source.duplicated(keycols).any() or export.duplicated(keycols).any():
            raise ValueError("Nonunique plot/source keys")
        joined = export.merge(source, on=keycols, how="left", suffixes=("_plot", "_source"), validate="one_to_one", indicator=True)
        if not joined["_merge"].eq("both").all():
            raise ValueError("Plot rows missing from source")
        for _, r in joined.iterrows():
            selector = json.dumps({k: str(r[k]) for k in keycols}, sort_keys=True)
            for col in cols:
                a, b = float(r[col + "_plot"]), float(r[col + "_source"])
                scale = (scales or {}).get(col, 1.0)
                if "plot_scale" in r:
                    scale = float(r["plot_scale"])
                close = bool(np.isclose(a, b, rtol=1e-12, atol=5e-14))
                checks.append({"figure": stem, "plot_export_path": export_rel, "source_path": source_rel,
                               "selector": selector, "field": col, "plot_export_value": a,
                               "source_value": b, "absolute_difference": abs(a-b), "plot_scale_factor": scale,
                               "plot_coordinate_value_from_export": a*scale, "match": "yes" if close else "no",
                               "scope": "Released plot-data export versus source results; no coordinate read from pixels."})
    base = "repository/revision/"
    compare("figure_2_paired_contrasts", base+"figures/figure_2_data.csv", base+"results/prediction_primary_paired_intervals.csv",
            ["metric", "scheme"], ["estimate", "ci_low", "ci_high"])
    compare("figure_3_all_observation_calibration", base+"figures/figure_3_data.csv", base+"results/prediction_opacity_bands.csv",
            ["analysis", "subset", "model"], ["n", "positives", "mean_score", "prevalence", "score_prevalence_ratio"],
            {"mean_score": 100.0, "prevalence": 100.0})
    pair_source = "repository/data/results/e26_external_intervention_securityfile_enriched__focused4_h1825_v1/pair_did.csv"
    compare("figure_4_matched_change_distribution", base+"figures/figure_4_data.csv", pair_source,
            ["repo", "intervention_id"], ["did_composite_score", "did_absolute_error"],
            {"did_composite_score": 1000.0, "did_absolute_error": 1000.0})
    corpus_source = "repository/data/results/e02_corpus/corpus_opacity.csv"
    compare("figure_s1_repository_measurements", base+"figures/figure_s1_data.csv", corpus_source,
            ["name"], ["composite_score", "ci_lzma", "ci_zstd"])
    check_path = OUT / "figure_plot_data_checks.csv"
    pd.DataFrame(checks).to_csv(check_path, index=False)
    # Preserve the confidence-interval inputs and recomputed mean overlays as
    # source data, without pretending they were measured from the PNG pixels.
    bands = frame(base+"figures/figure_3_data.csv")
    intervals = frame(base+"results/prediction_opacity_band_intervals.csv")
    ci = intervals[(intervals.analysis == "holdout_original_decile_bands") &
                   (intervals.model.isin(bands.model.unique())) &
                   (intervals.metric == "score_prevalence_ratio")].copy()
    if ci.duplicated(["analysis", "band", "model"]).any():
        raise ValueError("Figure 3 takes first matching CI; multiple candidates exist")
    if not ci.scheme.eq("file_advisory_components").all():
        raise ValueError("Figure 3 caption disagrees with interval scheme")
    ci["scope"] = "Exact source interval inputs from the published plot recipe; no pixel-coordinate verification."
    ci.to_csv(OUT / "figure_3_interval_inputs.csv", index=False)
    pair = frame(pair_source)
    means = pair.groupby("repo", sort=False)[["did_composite_score", "did_absolute_error"]].mean().reset_index()
    means["n_pairs"] = means.repo.map(pair.repo.value_counts())
    means["plot_scale_factor"] = 1000
    means["scope"] = "Repository mean overlays recomputed from pair data as specified by plot code; not pixel measurements."
    means.to_csv(OUT / "figure_4_mean_overlay_inputs.csv", index=False)
    measurement = frame(base+"results/measurement_file_compressor_metrics.csv")
    selected = ["ci_gzip_recomputed", "ci_lzma_recomputed", "ci_zstd_recomputed"]
    measurement_rows = []
    for col in selected:
        values = measurement[col].to_numpy(dtype=float)
        measurement_rows.append({"figure": "figure_s2_file_compressors", "column": col,
                                 "source_rows": len(values), "finite_values": int(np.isfinite(values).sum()),
                                 "nonnegative_values": int((values >= 0).sum()),
                                 "minimum": float(np.min(values)), "maximum": float(np.max(values)),
                                 "scope": "Full input-column coverage and range; hexagon counts/colors were not independently reconstructed."})
    pd.DataFrame(measurement_rows).to_csv(OUT / "figure_s2_input_coverage.csv", index=False)
    ratios = bands.score_prevalence_ratio.to_numpy(float)
    summary = {
        "figures_visually_inspected": sum(f["visually_inspected_this_session"] for f in obs["figures"]),
        "scientific_annotation_occurrences": len(annotation_rows),
        "scientific_annotations_matching_source": sum(r["match"] == "yes" for r in annotation_rows),
        "scientific_annotation_mismatches": sum(r["match"] == "no" for r in annotation_rows),
        "numeric_svg_text_label_categories": dict(Counter(r["category"] for r in inventory)),
        "plot_data_numeric_values_compared": len(checks),
        "plot_data_numeric_values_matching": sum(r["match"] == "yes" for r in checks),
        "plot_data_numeric_mismatches": sum(r["match"] == "no" for r in checks),
        "maximum_plot_export_source_absolute_difference": max(r["absolute_difference"] for r in checks),
        "figure_3_interval_input_rows": len(ci),
        "figure_3_caption_all_groups_overpredicted_agrees": bool((ratios > 1).all()),
        "figure_4_mean_overlay_repositories": len(means),
        "figure_4_repositories_are_in_measurement_holdout": bool(set(pair.repo).issubset(set(measurement.repo))),
        "figure_s1_repository_names_unique": int(frame(corpus_source).name.nunique()),
        "figure_s2_input_rows": len(measurement),
        "scope_limit": "Bounded visual reading of six PNGs plus precise text/comment and source-data reconciliation. Axis/colorbar ticks are scales. No complete OCR, glyph census, coordinate/pixel measurement, proof of PNG/SVG rendering identity, or independently regenerated hexbin count/color audit is claimed.",
        "script": str(Path(__file__).relative_to(ROOT)), "script_sha256": sha(__file__),
        "observation_register_sha256": sha(register), "source_manifest_sha256": sha(manifest_path),
        "generated_at_utc": datetime.now(timezone.utc).isoformat()
    }
    report = ROOT / "reports/figure_annotation_followup.md"
    report.write_text(f'''# Bounded figure annotation and source-data follow-up

All **{summary['figures_visually_inspected']} embedded/source figures** were visually inspected in this session using the source PNGs. Task D already establishes that their bytes match the images embedded in the supplied DOCX files. This adds a bounded inspection of scientific numeric annotations and the available plot-data exports; it does not replace the DOCX-body occurrence ledger or claim a full image/OCR audit.

## Checked annotations

`results/task_d_figures/figure_scientific_annotations.csv` records **{summary['scientific_annotation_occurrences']} visible scientific annotation occurrences**. All **{summary['scientific_annotations_matching_source']} match** their semantically appropriate source fields or recomputations; **{summary['scientific_annotation_mismatches']} mismatches** were found in this bounded set. Repeated labels across panels are retained as separate occurrences.

| Figure | Numeric scientific annotations checked |
|---|---|
| Main Figure 1 | Training/holdout repository, observation and positive counts; matched pair/repository counts; reconstructed commit and observation counts. The commit count is recomputed from distinct source commit identifiers, not merely equated to a snapshot count. |
| Main Figure 2 | No printed point-estimate annotations. Tick marks and the loss-unit multipliers are scales. The point/interval source exports are checked separately. |
| Main Figure 3 | Positive counts in every opacity-band label in both panels. |
| Main Figure 4 | Matched-pair counts for every repository, repeated across both panels. |
| Supplement Figure S1 | Repository count and the printed Spearman coefficient, recomputed as correlation of average ranks from the released compressor columns. |
| Supplement Figure S2 | No printed point-estimate annotations. Numeric axis and colorbar labels describe scales. |

The SVG text-comment inventory is in `figure_numeric_text_inventory.csv`. It distinguishes scientific annotations, axis/colorbar ticks, unit multipliers and the digit in the repository identifier `libxml2`. Those categories are not conflated with study estimates. Exact annotation text was cross-read visually in the PNG and recovered from the corresponding SVG export for reproducible parsing.

## Checked source data

`figure_plot_data_checks.csv` compares **{summary['plot_data_numeric_values_compared']} numeric values** in the released Figure 2, Figure 3, Figure 4 and Figure S1 plot-data exports with their source CSVs using semantic row keys. All **{summary['plot_data_numeric_values_matching']} agree** within a small serialization tolerance. The largest absolute export/source difference is **{summary['maximum_plot_export_source_absolute_difference']:.3g}**, consistent with decimal CSV serialization. Axis scaling is recorded explicitly; plotted data are not reconstructed from visual estimates.

The ratio intervals for Figure 3 are separately preserved in `figure_3_interval_inputs.csv`; their source scheme agrees with the caption. The reported all-group mean-overprediction statement agrees with the retained band ratios. `figure_4_mean_overlay_inputs.csv` recomputes the repository mean overlays from the pair data and retains their sizes. These files are exact source inputs, not claims to have measured marker coordinates in the raster image.

For Figure S2, `figure_s2_input_coverage.csv` records the row counts, finite-value counts and ranges of the three compressor columns used in the recipe. It covers **{summary['figure_s2_input_rows']:,} input observations**. The hexagonal bin counts, density colors and every plotted pixel were not independently reconstructed. The inspected display was readable and consistent with the named source variables at the level checked.

## Remaining scope

This is not a full glyph census or pixel/OCR audit. It does not prove pixel-for-pixel agreement between PNG and SVG exports, independently recover every interval endpoint from the displayed coordinates, or reproduce Figure S2's hexbin color assignments. Textual captions, numeric table/body occurrences and the source-result claims have their separate Task D checks. Counts in this report should not be added indiscriminately to that ledger as though they were distinct scientific findings.

## Reproduction

```bash
python code/check_figure_annotations.py
```

Python 3.11 with pandas and numpy is sufficient. The script verifies the immutable input manifest, the figure-byte provenance ledger and the PNG/SVG hashes in `figure_visual_observations.json`, then checks annotation bindings and plot-data exports. That register makes the visual observations explicit; rerunning the script replays and validates them but is not a new visual inspection. No source figure, source data, manuscript or original reported number is modified.
''', encoding="utf-8")
    summary["output_sha256"] = {str(p.relative_to(ROOT)): sha(p) for p in [annotation_path, inventory_path, check_path, report]}
    (OUT / "figure_check_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("sha256")}, indent=2))


if __name__ == "__main__":
    main()
````


## code/check_reference_metadata.py

```python
#!/usr/bin/env python3
"""Fresh DOI metadata/transcription check; not a full-text claim-validation test.

Run with --fetch to retrieve Crossref metadata; omit for SHA-checked offline
reproduction. Source references are extracted by task_d_audit.py. No manuscript
or reference list is modified. Python 3.11, pandas, standard library.
"""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, json, re, unicodedata
from datetime import datetime, timezone
from pathlib import Path
import urllib.request, urllib.parse
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
FIELDS=["DOI","title","subtitle","author","container-title","issued","published-print","published-online","volume","issue","page","article-number","ISBN","URL","publisher","type"]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def norm(text):
    text=unicodedata.normalize("NFKD",str(text)).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]","",text)


def one(row,out,fetch):
    entry=row["entry"];number=int(row["reference_number"])
    match=re.search(r"doi:\s*(\S+)",entry,re.I)
    base={"reference_number":number,"entry":entry,"source_location":row["location"],"verification_scope":"bibliographic metadata/transcription; not a full-text entailment check"}
    if not match:
        return {**base,"doi":"","status":"NON_DOI_REFERENCE: separate primary-source check required"}
    doi=match.group(1).rstrip(".");path=out/"metadata"/f"reference_{number:02d}.json"
    url="https://api.crossref.org/works/"+urllib.parse.quote(doi,safe="")
    try:
        if fetch:
            req=urllib.request.Request(url,headers={"User-Agent":"CKU-reference-metadata-audit/1.0"})
            with urllib.request.urlopen(req,timeout=40) as resp:raw=resp.read()
            record=json.loads(raw)["message"];metadata={k:record[k] for k in FIELDS if k in record}
            payload={"url":url,"retrieved_at_utc":datetime.now(timezone.utc).isoformat(),"response_sha256":hashlib.sha256(raw).hexdigest(),"metadata":metadata}
            path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
            path.with_suffix(".sha256").write_text(sha(path)+"\n")
        if sha(path)!=path.with_suffix(".sha256").read_text().strip():raise ValueError("Cached metadata SHA mismatch")
        payload=json.loads(path.read_text());m=payload["metadata"]
        if payload["url"]!=url:raise ValueError("Cached DOI URL mismatch")
        cited=re.search(r"[“\"](.+?)[”\"]",entry)
        title=" ".join(m.get("title",[]));subtitle=" ".join(m.get("subtitle",[]))
        names="; ".join(" ".join([a.get("given",""),a.get("family","")]).strip() for a in m.get("author",[]))
        candidateyears=sorted({d[0] for k in ["issued","published-print","published-online"] for d in m.get(k,{}).get("date-parts",[]) if d})
        entryyears=[int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b",entry.split("doi:")[0])]
        expectedyear=entryyears[-1] if entryyears else None
        title_match=norm(cited.group(1)) in {norm(title),norm(title+subtitle)} if cited else None
        citedpage=re.search(r"pp\.\s*([0-9]+)[–-]([0-9]+)",entry)
        filepage=str(m.get("page",""));normalizedpage=filepage.replace("–","-")
        page_match=("-".join(citedpage.groups())==normalizedpage) if citedpage and filepage else None
        checks={"doi_match":doi.lower()==m.get("DOI","").lower(),"title_match":title_match,"year_match":expectedyear in candidateyears if expectedyear else None,"page_match":page_match}
        return {**base,"doi":doi,**checks,"cited_year":expectedyear,"metadata_years":";".join(map(str,candidateyears)),"metadata_title":title+(": "+subtitle if subtitle else ""),"metadata_authors":names,"metadata_container":"; ".join(m.get("container-title",[])),"metadata_volume":m.get("volume",""),"metadata_issue":m.get("issue",""),"metadata_pages":filepage,"metadata_article_number":m.get("article-number",""),"source_url":url,"metadata_file":str(path.relative_to(ROOT)),"metadata_sha256":sha(path),"status":"FIELDS_MATCH_OR_NOT_APPLICABLE" if all(x is not False for x in checks.values()) else "REQUIRES_MANUAL_RECONCILIATION"}
    except Exception as exc:
        return {**base,"doi":doi,"source_url":url,"status":"NOT VERIFIED: "+type(exc).__name__+": "+str(exc)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("--fetch-missing",action="store_true",help="Fetch only DOI records absent from the local cache")
    parser.add_argument("--references",type=Path,default=ROOT/"results/task_d/reference_entry_audit.csv")
    parser.add_argument("--out",type=Path,default=ROOT/"results/reference_metadata")
    args=parser.parse_args();(args.out/"metadata").mkdir(parents=True,exist_ok=True)
    # Verify source package first; reading the derived table is logged separately.
    manifest=ROOT/"inputs/source_sha256.json"
    if sha(manifest)!="608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74":raise ValueError("Source manifest hash mismatch")
    for rel,digest in json.loads(manifest.read_text()).items():
        if sha(ROOT/"inputs/blinded_package"/rel)!=digest:raise ValueError(f"Changed source {rel}")
    rows=pd.read_csv(args.references).to_dict("records")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        outputs=list(pool.map(lambda row:one(row,args.out,args.fetch or (args.fetch_missing and not (args.out/"metadata"/f"reference_{int(row['reference_number']):02d}.json").exists())),rows))
    frame=pd.DataFrame(outputs).sort_values("reference_number");frame.to_csv(args.out/"doi_metadata_checks.csv",index=False)
    receipt={"status":"Bibliographic metadata audit; no study results changed","script":"code/check_reference_metadata.py","script_sha256":sha(__file__),"references_input_sha256":sha(args.references),"source_manifest_sha256":sha(manifest),"references":len(frame),"statuses":frame.status.value_counts().to_dict(),"fresh_network_fetch_requested":args.fetch or args.fetch_missing,"outputs":{"doi_metadata_checks.csv":sha(args.out/"doi_metadata_checks.csv")}}
    (args.out/"run_manifest.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(frame[["reference_number","doi","status"]].to_string(index=False))


if __name__=="__main__":main()
```


## code/check_task_d_second_round.py

```python
#!/usr/bin/env python3
"""Independent, read-only spot-check of Task D; not a full replication of its ledger."""
from pathlib import Path
import ast, hashlib, json, re, zipfile, platform
from xml.etree import ElementTree as ET
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'inputs/blinded_package'
OUT=ROOT/'results/task_d_second_round'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def doc_blocks(name):
 with zipfile.ZipFile(SRC/'submission'/f'{name}.docx') as z:xml=ET.fromstring(z.read('word/document.xml'))
 out={};pi=ti=0
 def txt(el):return ''.join(x.text or '' for x in el.iter() if x.tag in {f'{{{NS["w"]}}}t',f'{{{NS["m"]}}}t'})
 for el in xml.find('w:body',NS):
  if el.tag.endswith('}p'):
   pi+=1;out[f'P{pi:04}']=txt(el)
  elif el.tag.endswith('}tbl'):
   ti+=1
   for ri,row in enumerate(el.findall('w:tr',NS),1):
    for ci,cell in enumerate(row.findall('w:tc',NS),1):out[f'T{ti:02}.R{ri:03}.C{ci:02}']=txt(cell)
 return out

def value(row):
 path=SRC/row.file_path
 if path.suffix=='.json':
  obj=json.loads(path.read_text())
  for key in row.source_locator.split('/'):
   if key:obj=obj[int(key)] if isinstance(obj,list) else obj[key]
  val=float(obj)
 else:
  sel,col=row.source_locator.split('; column=')
  data=pd.read_csv(path)
  for term in sel.split(','):
   key,target=term.split('=',1)
   if pd.api.types.is_numeric_dtype(data[key]):data=data[data[key].eq(float(target))]
   else:data=data[data[key].eq(target)]
  if len(data)!=1:raise ValueError((row.occurrence_id,len(data)))
  val=float(data.iloc[0][col])
 if row.transformation.startswith('multiply by '):val*=float(row.transformation.split()[-1])
 return val

def round_agrees(token,numeric,val):
 token=token.replace(',','').replace('−','-').strip()
 if re.fullmatch(r'[+-]?\d+(?:\.\d+)?',token):
  places=len(token.split('.')[1]) if '.' in token else 0
  return abs(numeric-val)<=.5*10**(-places)+1e-12
 return np.isclose(numeric,val,rtol=0,atol=1e-11)

def citations(blocks):
 paragraphs=[(k,v) for k,v in blocks.items() if k.startswith('P')]
 refs=[]
 for key,text in paragraphs:
  hit=re.match(r'^\[(\d+)\]\s+',text)
  if hit:refs.append({'id':int(hit.group(1)),'location':key,'entry':text})
 first_ref=next((i for i,(k,v) in enumerate(paragraphs) if re.match(r'^\[\d+\]\s+',v)),len(paragraphs))
 occurrences=[]
 for key,text in paragraphs[:first_ref]:
  for match in re.finditer(r'\[(\d+(?:\s*[,–-]\s*\d+)*)\]',text):
   contents=match.group(1)
   if re.fullmatch(r'\d+\s*[–-]\s*\d+',contents):
    lo,hi=map(int,re.split(r'[–-]',contents));nums=list(range(lo,hi+1))
   else:nums=[int(s.strip()) for s in contents.split(',')]
   for n in nums:occurrences.append({'id':n,'location':key,'citation':match.group()})
 first=list(dict.fromkeys(x['id'] for x in occurrences))
 return {'reference_entries':refs,'body_citations':occurrences,'first_appearance_order':first,'missing_reference_ids':sorted(set(first)-{r['id'] for r in refs}),'unused_reference_ids':sorted({r['id'] for r in refs}-set(first))}

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 d=pd.read_csv(ROOT/'results/task_d/numeric_occurrences.csv').fillna('')
 docs={name:doc_blocks(name) for name in d.document.unique()}
 direct=d[d.status.eq('VERIFIED') & d.file_path.str.endswith(('.csv','.json')) & (d.transformation.eq('') | d.transformation.str.startswith('multiply by '))]
 picked=[]
 for _,g in direct.assign(kind=direct.location.str[0]).groupby(['document','kind'],sort=True):
  picked.append(g.sample(n=min(6,len(g)),random_state=20261212))
 priority=['Manuscript_Revised_Anonymous:P0005:N001','Manuscript_Revised_Anonymous:P0006:N001','Manuscript_Revised_Anonymous:P0006:N005','Manuscript_Revised_Anonymous:T02.R004.C02:N001','Manuscript_Revised_Anonymous:T03.R005.C04:N001','Manuscript_Revised_Anonymous:T04.R003.C05:N001','Manuscript_Revised_Anonymous:T05.R006.C03:N001','Manuscript_Revised_Anonymous:T06.R004.C04:N001','Manuscript_Revised_Anonymous:T07.R003.C03:N001','Supplementary_Methods_and_Results:T01.R011.C03:N001','Supplementary_Methods_and_Results:P0042:N003','Supplementary_Methods_and_Results:P0051:N001','Supplementary_Methods_and_Results:P0082:N001','Response_to_Reviewers:P0044:N001','Response_to_Reviewers:P0076:N003','Response_to_Reviewers:P0164:N001','Response_to_Reviewers:P0185:N001']
 picked.append(direct[direct.occurrence_id.isin(priority)])
 sampled=pd.concat(picked).drop_duplicates('occurrence_id')
 checks=[]
 for row in sampled.itertuples():
  actual=value(row);text=docs[row.document][row.location]
  token=text[int(row.char_start):int(row.char_end)]
  checks.append({'occurrence_id':row.occurrence_id,'value_in_text':row.value_in_text,'independent_source_value':actual,'ledger_value_in_file':row.value_in_file,'source_file':row.file_path,'source_locator':row.source_locator,'word_token_matches_ledger':token==row.value_in_text,'source_matches_ledger':bool(np.isclose(actual,float(row.value_in_file),atol=1e-12,rtol=0)),'display_rounding_agrees':bool(round_agrees(token,float(row.numeric_value),actual))})
 pd.DataFrame(checks).to_csv(OUT/'verified_spot_checks.csv',index=False)
 wrong=[]
 for row in d[d.status.eq('MISMATCH')].itertuples():
  actual=value(row);wrong.append({'occurrence_id':row.occurrence_id,'text':row.value_in_text,'raw_source_value':actual,'correct_three_decimal_display':f'{actual:.3f}','mismatch_confirmed':f'{actual:.3f}'!=row.value_in_text,'source_file':row.file_path,'source_locator':row.source_locator})
 pd.DataFrame(wrong).to_csv(OUT/'mismatch_checks.csv',index=False)
 refs={name:citations(bs) for name,bs in docs.items()}
 # Independent method spot checks against actual source snippets.
 settings=[]
 paths=[('repository/revision/reanalyze_prediction.py','1e-15','prediction probability clipping'),('repository/revision/reanalyze_supporting.py','1e-12','intervention probability clipping'),('repository/revision/reanalyze_supporting.py','np.clip(rng.choice(scores, size=100, replace=True) + rng.normal(0, .01, size=100), .01, .99)','insurance noise/clipping'),('repository/revision/recompute_compressors.py','gzip.compress(normalized,compresslevel=9,mtime=0)','gzip settings'),('repository/revision/recompute_compressors.py','lzma.compress(normalized,preset=9)','LZMA settings'),('repository/revision/recompute_compressors.py','ZstdCompressor(level=22)','zstd settings')]
 for file,needle,description in paths:
  lines=(SRC/file).read_text().splitlines();hits=[{'line':i+1,'text':line.strip()} for i,line in enumerate(lines) if needle in line]
  settings.append({'description':description,'source_file':file,'literal_checked':needle,'matching_source_lines':hits,'present':bool(hits)})
 target=['Response_to_Reviewers:P0223:N001','Response_to_Reviewers:P0223:N002','Supplementary_Methods_and_Results:P0081:N009','Supplementary_Methods_and_Results:P0045:N001','Supplementary_Methods_and_Results:P0060:N006','Supplementary_Methods_and_Results:P0073:N005']
 corrected=d[d.occurrence_id.isin(target)][['occurrence_id','status','match','source_locator']].to_dict('records')
 hard=d[d.status.eq('VERIFIED') & d.transformation.str.contains('declared setting or mathematical identity')]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'results/task_d/numeric_occurrences.csv',ROOT/'code/task_d_audit.py',ROOT/'code/task_d_bindings.py']}
 source_manifest=json.loads((ROOT/'inputs/source_sha256.json').read_text());source_files={r['source_file'] for r in checks+wrong+settings}|{f'submission/{name}.docx' for name in docs}
 hashes={f:sha(SRC/f) for f in sorted(source_files)}
 bad=[f for f,h in hashes.items() if source_manifest[f]!=h]
 if bad:raise ValueError(('source_changed',bad))
 summary={'python':platform.python_version(),'script_sha256':sha(__file__),'analysis_class':'a: read-only independent spot-audit of supplied existing-holdout materials','script':'code/check_task_d_second_round.py','scope':'Representative source-field/Word-token checks, all recorded mismatches, bibliography structure and selected method constants; not a repeat of every occurrence.','verified_rows_spot_checked':len(checks),'spot_checks_all_pass':all(x['word_token_matches_ledger'] and x['source_matches_ledger'] and x['display_rounding_agrees'] for x in checks),'recorded_mismatches_checked':len(wrong),'recorded_mismatches_all_confirmed':all(x['mismatch_confirmed'] for x in wrong),'reference_audits':refs,'method_settings':settings,'flagged_classification_current_status':corrected,'remaining_hardcoded_declared_setting_rows_marked_VERIFIED':len(hard),'input_sha256':inputs,'source_sha256':hashes}
 (OUT/'checks.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps({k:summary[k] for k in ['verified_rows_spot_checked','spot_checks_all_pass','recorded_mismatches_checked','recorded_mismatches_all_confirmed','remaining_hardcoded_declared_setting_rows_marked_VERIFIED']},indent=2))
 if not summary['spot_checks_all_pass']:raise SystemExit('A numeric spot check failed; inspect CSV')
if __name__=='__main__':main()
```


## code/finalize_citation_claim_checks.py

````python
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
````


## code/finalize_reference_metadata.py

````python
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
````


## code/finalize_workbook.py

```python
#!/usr/bin/env python3
"""Add fixed native hyperlinks and verify XLSX features using standard XML.

Workbook data and formatting are authored by build_audit_workbook.mjs.
This script only supplies native link relationships and export-level metadata.
It does not use a second spreadsheet authoring library.
"""
from __future__ import annotations
import json, zipfile, hashlib
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
RNS='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PNS='http://schemas.openxmlformats.org/package/2006/relationships'
ET.register_namespace('',NS);ET.register_namespace('r',RNS)

def main():
    p=ROOT/'CKU_Followup_Audit.xlsx'
    with zipfile.ZipFile(p) as z: content={n:z.read(n) for n in z.namelist()}
    workbook=ET.fromstring(content['xl/workbook.xml'])
    sheets=workbook.find('{'+NS+'}sheets')
    by_name={s.attrib['name']:i+1 for i,s in enumerate(sheets)}
    links=json.loads((ROOT/'checks/workbook_hyperlinks.json').read_text())
    touched=[]
    for name,i in by_name.items():
        part=f'xl/worksheets/sheet{i}.xml';sheet=ET.fromstring(content[part])
        selected=[x for x in links if x['sheet']==name]
        if selected:
            old=sheet.find('{'+NS+'}hyperlinks')
            if old is not None:sheet.remove(old)
            node=ET.Element('{'+NS+'}hyperlinks')
            relpart=f'xl/worksheets/_rels/sheet{i}.xml.rels'
            rels=ET.fromstring(content[relpart]) if relpart in content else ET.Element('{'+PNS+'}Relationships')
            used={r.attrib['Id'] for r in rels}
            for j,link in enumerate(selected):
                rid=f'rIdFollowupLink{j+1}'
                assert rid not in used
                ET.SubElement(node,'{'+NS+'}hyperlink',{'ref':link['cell'],'{'+RNS+'}id':rid})
                ET.SubElement(rels,'{'+PNS+'}Relationship',{'Id':rid,'Type':RNS+'/hyperlink','Target':link['target'],'TargetMode':'External'})
            # ECMA worksheet schema order: hyperlinks precede printOptions/margins.
            following={'printOptions','pageMargins','pageSetup','headerFooter','rowBreaks','colBreaks','customProperties','cellWatches','ignoredErrors','smartTags','drawing','legacyDrawing','legacyDrawingHF','picture','oleObjects','controls','webPublishItems','tableParts','extLst'}
            idx=next((k for k,e in enumerate(sheet) if e.tag.rsplit('}',1)[-1] in following),len(sheet))
            sheet.insert(idx,node)
            content[relpart]=ET.tostring(rels,encoding='utf-8',xml_declaration=True)
        # Freeze identifiers and field headers together, preserving both axes.
        if name!='Overview':
            view=sheet.find('{'+NS+'}sheetViews/{'+NS+'}sheetView')
            pane=view.find('{'+NS+'}pane')
            if pane is None:pane=ET.SubElement(view,'{'+NS+'}pane')
            pane.attrib.update({'xSplit':'2','ySplit':'6','topLeftCell':'C7','activePane':'bottomRight','state':'frozen'})
            for selection in view.findall('{'+NS+'}selection'):
                selection.set('pane','bottomRight');selection.set('activeCell','C7');selection.set('sqref','C7')
        content[part]=ET.tostring(sheet,encoding='utf-8',xml_declaration=True)
        touched.append({'sheet':name,'native_hyperlinks':len(selected)})
    views=workbook.find('{'+NS+'}bookViews')
    if views is not None:
        for view in views:view.set('activeTab','0')
    content['xl/workbook.xml']=ET.tostring(workbook,encoding='utf-8',xml_declaration=True)
    if 'docProps/core.xml' in content:
        core=ET.fromstring(content['docProps/core.xml'])
        for node in core:
            if node.tag.rsplit('}',1)[-1] in {'creator','lastModifiedBy'}:node.text=''
        content['docProps/core.xml']=ET.tostring(core,encoding='utf-8',xml_declaration=True)
    tmp=p.with_suffix('.tmp.xlsx')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in content.items():z.writestr(n,b)
    tmp.replace(p)
    result={'workbook':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'sheets':touched,'scope':'New follow-up workbook only. Supplied workbook unchanged.','native_excel_executed':False}
    (ROOT/'checks/workbook_native_features.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
```


## code/make_task_a_figures.py

```python
#!/usr/bin/env python3
"""Publication-ready exploratory figures; reads completed Task A outputs only.

No source manuscript or result CSV is modified. Python >=3.11; matplotlib.
"""
from __future__ import annotations
import json
import platform
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, FuncFormatter
import task_a as a

ROOT = a.PACKAGE
R = ROOT / "results/task_a"
OUT = ROOT / "figures"
SEED = 20261212
BLUE = "#2166AC"
ORANGE = "#D95F02"
GREEN = "#20854E"
GREY = "#666666"


def read_csv(relative):
    path = ROOT / relative
    receipt = json.loads((path.parent / "run_receipt.json").read_text())
    if a.sha256(path) != receipt["output_sha256"][path.name]:
        raise ValueError(f"Figure source no longer matches its analysis-run receipt: {relative}")
    return pd.read_csv(path)


def style(ax, zero=False):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#E5E5E5", linewidth=.6, zorder=0)
    ax.set_axisbelow(True)
    if zero: ax.axvline(0, color="#444444", linewidth=.8, linestyle="--", zorder=1)


def save(fig, name):
    paths = []
    for extension in ("svg", "pdf", "png"):
        path = OUT / f"{name}.{extension}"
        fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
        paths.append(path)
    plt.close(fig)
    return paths


def main():
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9,
                         "ytick.labelsize": 9, "legend.fontsize": 9,
                         "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})
    lineage, outputs = [], []
    def source(figure, relative, columns, operation):
        lineage.append({"figure": figure, "script": "code/make_task_a_figures.py", "source_file": relative,
                        "sha256": a.sha256(ROOT / relative), "fields": columns, "operation": operation,
                        "analysis_class": a.ANALYSIS_CLASS})

    versions_path = "results/task_a/a3/holdout_versions.csv"
    subsets_path = "results/task_a/a3/all_repository_subsets_min20positives.csv"
    versions, subsets = read_csv(versions_path), read_csv(subsets_path)
    if subsets.repositories.duplicated().any() or (subsets.positives < 20).any():
        raise ValueError("Invalid complete-subset figure input")
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 8.3), constrained_layout=True)
    fig.suptitle("Evaluation-population sensitivity of the archived frozen-score contrast", fontsize=14)
    x = np.arange(len(versions))
    labels = [f"Version {i+1}\n{int(row.n_repositories)} repos; {int(row.positives)} positives"
              for i, row in enumerate(versions.itertuples())]
    metrics = [("roc_auc", "ROC AUC"), ("average_precision", "Average precision")]
    plot_rows = []
    for j, (metric, display) in enumerate(metrics):
        ax = axes[0, j]
        delta = versions[f"delta_{metric}"].to_numpy()
        ax.axhline(0, color="#444444", linewidth=.8, linestyle="--")
        ax.plot(x, delta, color=BLUE, linewidth=1.1, alpha=.7, zorder=2)
        ax.scatter(x, delta, c=BLUE, s=48, zorder=3)
        width = max(delta.max()-delta.min(), .004)
        ax.set_ylim(min(delta.min(), 0)-.16*width, max(delta.max(), 0)+.32*width)
        for i, value in enumerate(delta):
            ax.annotate(f"{value:+.4f}", (i, value), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)
            plot_rows.append({"panel": "historical_versions", "metric": metric, "version": versions.iloc[i].version,
                              "delta": value, "n": int(versions.iloc[i].n), "positives": int(versions.iloc[i].positives)})
        ax.set_xticks(x, labels)
        ax.set_ylabel(f"Composite − conventional {display}")
        ax.set_title(f"{'AB'[j]}. Retained holdout versions", loc="left", fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#E5E5E5", linewidth=.6)
        ax.set_xlim(-.35, len(versions)-.65)
        ax = axes[1, j]
        rng = np.random.default_rng(SEED)
        jitter = rng.uniform(-.13, .13, len(subsets))
        y = subsets.n_repositories.to_numpy()+jitter
        ax.scatter(subsets[f"delta_{metric}"], y, color=BLUE, alpha=.58, s=25, edgecolors="none", zorder=3)
        full = subsets.n_repositories.eq(subsets.n_repositories.max())
        ax.scatter(subsets.loc[full, f"delta_{metric}"], subsets.loc[full, "n_repositories"],
                   marker="D", s=55, color=ORANGE, zorder=4, label="Complete reported pool")
        style(ax, zero=True)
        ax.set_title(f"{'CD'[j]}. All eligible overlapping subsets (n = {len(subsets)})", loc="left", fontweight="bold")
        ax.set_xlabel(f"Composite − conventional {display}")
        ax.set_ylabel("Repositories in subset")
        ax.set_yticks(range(1, int(subsets.n_repositories.max())+1))
        ax.set_ylim(.6, subsets.n_repositories.max()+1.15)
        ax.legend(loc="lower right", frameon=False)
        ax.text(.01, .98, "At least 20 positive observations per subset\nPoints describe sensitivity, not confidence intervals",
                transform=ax.transAxes, ha="left", va="top", fontsize=8.5, color=GREY)
        for i, row in enumerate(subsets.itertuples()):
            plot_rows.append({"panel": "eligible_subsets", "metric": metric, "repositories": row.repositories,
                              "delta": getattr(row, f"delta_{metric}"), "n_repositories": row.n_repositories,
                              "positives": row.positives, "display_jitter": jitter[i]})
    outputs += save(fig, "task_a1_holdout_selection")
    pd.DataFrame(plot_rows).to_csv(OUT / "task_a1_plot_data.csv", index=False)
    source("task_a1_holdout_selection", versions_path, "version,n,positives,n_repositories,delta_roc_auc,delta_average_precision",
           "Show every retained version in file order; connecting lines indicate order only")
    source("task_a1_holdout_selection", subsets_path, "repositories,n_repositories,positives,delta_roc_auc,delta_average_precision",
           "Show every eligible subset once; vertical display-only jitter with recorded fixed seed")

    placebo_path = "results/task_a/a1/placebo_comparison.csv"
    band_path = "results/task_a/a5/all_observation_calibration_bands.csv"
    interval_path = "results/task_a/a5/paired_recalibration_intervals.csv"
    placebo, band, intervals = read_csv(placebo_path), read_csv(band_path), read_csv(interval_path)
    fig, axes = plt.subplots(2, 2, figsize=(12, 9.3), constrained_layout=True)
    fig.suptitle("Exploratory placebos and recalibration of newly fitted models", fontsize=14)
    ordered = [("within_repository_loc_decile", "replacement", "Within repo × LOC; replacement"),
               ("marginal_permutation", "replacement", "Marginal; replacement"),
               ("within_repository_loc_decile", "additive", "Within repo × LOC; additive"),
               ("marginal_permutation", "additive", "Marginal; additive")]
    plot_rows = []
    for j, (metric, display) in enumerate(metrics):
        ax = axes[0, j]
        for i, (kind, parameterization, label) in enumerate(ordered):
            row = placebo.loc[placebo.placebo.eq(kind) & placebo.parameterization.eq(parameterization) & placebo.metric.eq(metric)].iloc[0]
            y = len(ordered)-1-i
            ax.hlines(y, row.placebo_q025, row.placebo_q975, color=BLUE, linewidth=3, alpha=.6)
            ax.scatter(row.placebo_median, y, color=BLUE, s=30, zorder=3)
            ax.scatter(row.observed_delta, y, color=ORANGE, marker="D", s=42, zorder=4)
            plot_rows.append({"panel": "placebo", "metric": metric, "scheme": kind, "parameterization": parameterization,
                              "actual_delta": row.observed_delta, "placebo_q025": row.placebo_q025,
                              "placebo_median": row.placebo_median, "placebo_q975": row.placebo_q975})
        ax.set_yticks(range(4), [r[2] for r in ordered[::-1]], fontsize=8.4)
        ax.set_ylim(-.9, 3.65)
        ax.set_xlabel(f"Increment in {display}")
        ax.set_title(f"{'AB'[j]}. Placebo envelopes ({int(placebo.n_replicates.iloc[0])} draws per scheme)", loc="left", fontweight="bold")
        style(ax, zero=True)
        handles = [Line2D([0], [0], color=BLUE, marker="o", linewidth=3, markersize=4, label="Central 95% placebo envelope / median"),
                   Line2D([0], [0], color=ORANGE, marker="D", linestyle="none", markersize=5, label="Observed omega increment")]
        ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=7.6)
    ax = axes[1, 0]
    ordered_bands = [("low_Q1_Q4", "Low"), ("middle_Q5_Q6", "Middle"), ("high_Q7_Q10", "High")]
    models = [("composite_raw", "Raw fitted score", BLUE), ("composite_platt", "Training-only Platt", ORANGE),
              ("composite_isotonic", "Training-only isotonic", GREEN)]
    for offset, (model, label, colour) in zip([-.07, 0, .07], models):
        yy = []
        for key, _ in ordered_bands:
            row = band.loc[band.definition.eq("legacy_holdout_deciles") & band.band.eq(key) & band.model.eq(model)].iloc[0]
            yy.append(row.score_prevalence_ratio)
            plot_rows.append({"panel": "band_calibration", "model": model, "band": key, "n": row.n,
                              "positives": row.positives, "mean_score": row.mean_score, "prevalence": row.observed_prevalence,
                              "score_prevalence_ratio": row.score_prevalence_ratio})
        ax.plot(np.arange(3)+offset, yy, marker="o", linewidth=1.3, label=label, color=colour)
    ax.axhline(1, color="#444444", linestyle="--", linewidth=.8)
    ax.text(2.28, 1.04, "Mean prediction = prevalence", ha="right", va="bottom", color=GREY, fontsize=8.3)
    ax.set_xticks(range(3), [x[1] for x in ordered_bands])
    ax.set_xlim(-.35, 2.35)
    ax.set_ylim(.85, max(band.loc[band.model.str.startswith("composite") & band.definition.eq("legacy_holdout_deciles"), "score_prevalence_ratio"])*1.13)
    ax.set_ylabel("Mean score / observed prevalence")
    ax.set_xlabel("Legacy opacity band; all observations included")
    ax.set_title("C. Composite-model calibration in the large", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E5E5E5", linewidth=.6)
    ax.legend(loc="upper left", frameon=False, fontsize=8.2)
    ax = axes[1, 1]
    for i, (metric, display) in enumerate([("brier_score", "Brier score"), ("log_loss", "Log loss")]):
        for offset, (model, label, colour) in zip([-.12, .12], models[1:]):
            row = intervals.loc[intervals.comparator.eq(model) & intervals.metric.eq(metric)].iloc[0]
            y = 1-i+offset
            ax.hlines(y, row.ci_low, row.ci_high, color=colour, linewidth=2)
            ax.scatter(row.estimate, y, color=colour, s=42, zorder=3)
            plot_rows.append({"panel": "recalibration_scoring_difference", "model": model, "metric": metric,
                              "estimate": row.estimate, "ci_low": row.ci_low, "ci_high": row.ci_high,
                              "bootstrap_draws": row.n_draws})
    style(ax, zero=True)
    ax.set_yticks([1, 0], ["Brier score", "Log loss"])
    ax.set_ylim(-.7, 1.65)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x*1000:.1f}"))
    ax.set_xlabel("Recalibrated − raw score difference (×10⁻³)\nNegative values favor recalibration")
    ax.set_title("D. Composite proper-score differences", loc="left", fontweight="bold")
    ax.text(.01, .98, f"95% paired repository-bootstrap intervals\n{int(intervals.n_draws.iloc[0])} draws; fitted models held fixed",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.3, color=GREY)
    ax.legend(handles=[Line2D([0], [0], color=ORANGE, marker="o", label="Platt"),
                       Line2D([0], [0], color=GREEN, marker="o", label="Isotonic")],
              loc="lower left", frameon=False)
    outputs += save(fig, "task_a2_placebo_recalibration")
    pd.DataFrame(plot_rows).to_csv(OUT / "task_a2_plot_data.csv", index=False)
    source("task_a2_placebo_recalibration", placebo_path,
           "placebo,parameterization,metric,observed_delta,placebo_q025,placebo_median,placebo_q975,n_replicates",
           "Every placebo comparison displayed; envelopes are feature-randomization quantiles, not confidence intervals")
    source("task_a2_placebo_recalibration", band_path,
           "definition,band,model,n,positives,mean_score,observed_prevalence,score_prevalence_ratio",
           "Select legacy bands and all composite calibration methods; show all-observation mean calibration")
    source("task_a2_placebo_recalibration", interval_path,
           "comparator,baseline,metric,estimate,ci_low,ci_high,n_draws",
           "Select composite Platt/isotonic Brier and log-loss changes; draw fixed-model paired repository intervals")
    pd.DataFrame(lineage).to_csv(OUT / "task_a_figure_lineage.csv", index=False)
    timings = {p.parent.name: json.loads(p.read_text())["elapsed_seconds"] for p in R.glob("a*/run_receipt.json")}
    a.write_json(OUT / "task_a_figure_lineage.json", {"script": "code/make_task_a_figures.py", "script_sha256": a.sha256(__file__),
        "python": platform.python_version(), "matplotlib": matplotlib.__version__, "seed": SEED,
        "sources": lineage, "outputs": {str(p.relative_to(ROOT)): a.sha256(p) for p in outputs},
        "task_a_runtime_seconds_by_task": timings, "task_a_reference_runtime_seconds_total": sum(timings.values()),
        "task_a_reference_runtime_minutes_total": sum(timings.values())/60,
        "runtime_scope": "Sum of the supplied Task A task receipts, including a brief status-only A6 routine; excludes input validation/startup, report generation and figures"})
    caption = f"""# Additional exploratory figures

These are new follow-up figures. They are not inserted into or substituted for any figure in the supplied manuscript. Source values, fields, transformations and SHA-256 digests are recorded in `figures/task_a_figure_lineage.csv` and `.json`; plotted values are retained in the two `task_a*_plot_data.csv` files. The generating script is `code/make_task_a_figures.py`.

## Figure A1 — evaluation-population sensitivity

`task_a1_holdout_selection.svg` / `.pdf` / `.png`. Upper panels show the composite-minus-conventional AUC and AP differences recomputed from every retained historical e20 holdout score file. Connecting lines show the order of the retained versions, not an estimated time trend. Lower panels show all {len(subsets)} overlapping subsets of the final repository pool meeting the stipulated minimum-positive criterion; vertical jitter only separates displayed points. The complete reported pool is marked by a diamond. These points are a finite sensitivity enumeration, not independent samples or confidence intervals. Historical versions can differ in fitted models and observations as well as repository composition; AP additionally depends on prevalence. All values use **archived frozen scores** and are exploratory.

## Figure A2 — feature placebos and recalibration

`task_a2_placebo_recalibration.svg` / `.pdf` / `.png`. Upper panels compare tightly optimized, freshly fitted omega increments with central placebo envelopes from {int(placebo.n_replicates.iloc[0])} repetitions of each randomization scheme. The intervals in these upper panels are **placebo distribution quantiles, not confidence intervals**; row-level feature shuffling does not preserve all repeated-file dependence. The lower-left panel includes negative observations and displays score/prevalence ratios for the same fitted composite model before and after training-only calibration. All legacy bands overpredict on average in these runs. The lower-right panel displays proper-score changes with **95% paired repository-bootstrap intervals**, using {int(intervals.n_draws.iloc[0])} draws and fixed fitted models and calibrators. A smaller Brier score can coexist with a larger log loss or a worse band mean-calibration ratio. These are exploratory **fresh-fit** analyses; they are not substituted for the frozen numerical results in the manuscript.

## Runtime provenance

The reference Task A task routines took a summed {sum(timings.values()):.6f} seconds on this execution environment. This sum is computed from `results/task_a/a*/run_receipt.json`; it excludes startup, initial digest validation, figure generation and reporting. It includes the status-only A6 routine, whose requested ordinary-bugfix experiment is NOT RUN. Runtime on the author's machine may differ, and missing-data collection/review is not part of this timing.
"""
    (ROOT / "reports/task_a_figure_captions.md").write_text(caption)


if __name__ == "__main__": main()
```


## code/prepare_workbook.py

```python
#!/usr/bin/env python3
"""Prepare tidy JSON for the delivered audit workbook; original docs unchanged."""
from __future__ import annotations
import json, math, re, hashlib
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def load(name):return pd.read_csv(ROOT/name).fillna("")
def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,float) and not math.isfinite(value):return None
    if hasattr(value,"item"):return value.item()
    return value


def make_sheet(name,title,frame,cols,widths,source,note="",status_col=None,editable=None):
    rows=[]
    for record in frame.to_dict("records"):
        rows.append([record.get(key,"") for key,label in cols])
    return {"name":name,"title":title,"headers":[label for key,label in cols],"rows":rows,"widths":widths,"source":source,"note":note,"status_col":status_col,"editable":editable}


def main():
    d=load("results/task_d/numeric_occurrences.csv")
    d["document"]=d.document.str.replace("Manuscript_Revised_Anonymous","Manuscript",regex=False).str.replace("Supplementary_Methods_and_Results","Supplement",regex=False).str.replace("Response_to_Reviewers","Response",regex=False)
    d["context_excerpt"]=d.context.str.slice(0,240)
    d["source_reference"]=d.file_path.astype(str)+d.source_locator.astype(str).apply(lambda s:" | "+s if s else "")
    issues=load("results/task_d/claims_and_promises.csv")
    issues["author_status"]="Open";issues["author_notes"]=""
    checks=load("results/task_d/numeric_discrepancies.csv")
    # Keep errors visible in the main issue register as individual occurrences.
    for row in checks.to_dict("records"):
        fields={"issue_id":row.get("occurrence_id","Numeric discrepancy"),"severity":"medium","location":row.get("document","")+" "+row.get("location",""),"claim":"Printed value "+str(row.get("value_in_text","")),"evidence_path":row.get("file_path",""),"status":"NUMERIC_MISMATCH","assessment":"Proposed display: "+str(row.get("recommended_display",""))+". Exact source: "+str(row.get("value_in_file",""))+". Apply direct rounding; source manuscript remains unchanged.","author_status":"Open","author_notes":""}
        issues=pd.concat([issues,pd.DataFrame([fields])],ignore_index=True)
    cov=load("results/task_d/response_comment_coverage.csv")
    originals=pd.DataFrame(json.loads((ROOT/"inputs/blinded_package/reports/comments_raw.json").read_text()))
    cov=cov.merge(originals[["id","reviewer","original_comment","source_report_status"]],left_on="comment_id",right_on="id",how="left",validate="one_to_one")
    blocks=load("results/task_d/document_blocks.csv")
    response_records={};active=None
    heading_locations={str(row["v2_location"]):row["comment_id"] for row in cov.to_dict("records") if str(row["v2_location"])}
    for row in blocks[blocks.document.eq("Response_to_Reviewers")].to_dict("records"):
        if row["location"] in heading_locations:
            active=heading_locations[row["location"]];response_records[active]={"existing_response":"","claimed_manuscript_location":""}
        elif active and row["text"].startswith("Response:"):
            response_records[active]["existing_response"]+=row["text"][len("Response:"):].strip()
        elif active and row["text"].startswith("Location in revised manuscript:"):
            response_records[active]["claimed_manuscript_location"]+=row["text"].split(":",1)[1].strip()
    for field in ["existing_response","claimed_manuscript_location"]:
        cov[field]=cov.comment_id.map(lambda key:response_records.get(key,{}).get(field,"No corresponding response located"))
    found=cov.found_in_v2_response.astype(str).str.lower().eq("true")
    assert cov.loc[found,"existing_response"].str.len().gt(0).all(), "A located response was not extracted"
    (ROOT/"results/workbook_sources").mkdir(exist_ok=True)
    cov.to_csv(ROOT/"results/workbook_sources/reviewer_responses.csv",index=False)
    cov["author_status"]="Review follow-up findings";cov["author_notes"]=""
    cov.loc[~cov.found_in_v2_response.astype(str).str.lower().eq("true"),"author_status"]="Administrative action open"
    refs=load("results/task_d/reference_entry_audit.csv")
    if (ROOT/"results/reference_metadata/final_reference_checks.csv").exists():
        fresh=load("results/reference_metadata/final_reference_checks.csv")
        refs=refs.merge(fresh[["reference_number","final_status","primary_source_url","reconciliation"]],on="reference_number",how="left")
    else:
        refs["final_status"]="See fresh metadata audit";refs["primary_source_url"]="";refs["reconciliation"]=""
    citations=load("results/task_d/intext_citation_resolution.csv")
    citations["context_excerpt"]=citations.context.str.slice(0,260)
    if (ROOT/"results/reference_metadata/citation_claim_checks.csv").exists():
        claims=load("results/reference_metadata/citation_claim_checks.csv")
        citations=citations.merge(claims[["document","location","citation_number","claim_support_status","claim_assessment","primary_source_url"]],on=["document","location","citation_number"],how="left",validate="one_to_one")
        ap_claim=claims[claims.document.eq("Supplementary_Methods_and_Results") & claims.location.eq("P0045") & claims.citation_number.eq(7)]
        if len(ap_claim)==1:
            record=ap_claim.iloc[0]
            issues=pd.concat([issues,pd.DataFrame([{"issue_id":"F-CITE-AP","severity":"medium","location":"Supplement P0045, local [7]","claim":"Attribution of the exact non-interpolated average-precision formula","assessment":record["claim_assessment"],"evidence_path":"results/reference_metadata/citation_claim_checks.csv","status":record["claim_support_status"],"author_status":"Open","author_notes":""}])],ignore_index=True)
    else:
        citations["claim_support_status"]="See claim review";citations["claim_assessment"]="";citations["primary_source_url"]=""
    citations["first_primary_source"]=citations.primary_source_url.astype(str).str.split(r";\s+(?=https?://)",regex=True).str[0]
    issues.to_csv(ROOT/"results/workbook_sources/followup_issues.csv",index=False)
    annotations=load("results/task_d_figures/figure_scientific_annotations.csv")
    plotted=load("results/task_d_figures/figure_plot_data_checks.csv")
    figure_rows=[]
    for row in annotations.to_dict("records"):
        figure_rows.append({"figure":row["figure"],"check_type":"Scientific annotation","quantity":row["quantity"],"value_in_figure":row["value_in_figure"],"value_in_source":row["value_in_source_or_recomputed"],"match":row["match"],"source":row["source_path"],"locator":str(row["source_selector"])+" "+str(row["source_column"]),"transformation":row["transformation"],"scope":row["verification_scope"]+" Visible text: "+row["visible_annotation_text"]})
    for row in plotted.to_dict("records"):
        figure_rows.append({"figure":row["figure"],"check_type":"Plot-data export","quantity":row["field"],"value_in_figure":row["plot_export_value"],"value_in_source":row["source_value"],"match":row["match"],"source":row["source_path"],"locator":row["selector"],"transformation":"Plot-axis scale factor: "+str(row["plot_scale_factor"]),"scope":row["scope"]+" Export: "+row["plot_export_path"]})
    selection=pd.concat([load("results/task_b_selection/selected_holdout.csv"),load("results/task_b_selection/selected_development.csv"),load("results/task_b_selection/reserves.csv")],ignore_index=True)
    runs=[]
    for folder in sorted((ROOT/"results/task_a").glob("a?")):
        status=json.loads((folder/"status.json").read_text());receipt=json.loads((folder/"run_receipt.json").read_text())
        runs.append({"task":folder.name.upper(),"status":status["status"],"classification":"a: exploratory existing holdout","script":"code/task_a.py","output":str(folder.relative_to(ROOT)),"seconds":receipt["elapsed_seconds"],"author_status":"Author rerun pending"})
    for task,status,script,output in [("B selection","Metadata selection RUN; author commit and registration pending","code/task_b_selection.py","results/task_b_selection"),("B power","Simulation planning RUN; author higher-precision rerun pending","code/task_b_power.py","results/task_b_power"),("B analyser study","NOT RUN; new observations required","reports/preregistration_osf_draft.md",""),("D audit","RUN; identified corrections remain unapplied","code/task_d_audit.py","results/task_d")]:
        runs.append({"task":task,"status":status,"classification":"b: design only, not registered confirmation" if task.startswith("B") else "a: audit of existing evidence","script":script,"output":output,"seconds":"","author_status":"Open"})
    sheets=[]
    sheets.append(make_sheet("Issues","Follow-up issues requiring author action",issues,[("issue_id","Issue ID"),("severity","Severity"),("location","Document location"),("claim","Claim / item"),("assessment","Assessment and required action"),("evidence_path","Evidence"),("status","Audit status"),("author_status","Author status"),("author_notes","Author notes")],[20,12,32,55,80,55,38,26,50],"results/task_d/claims_and_promises.csv; numeric_discrepancies.csv","The supplied manuscript is unchanged. Status cells record later author decisions.",status_col=7,editable=[8,9]))
    sheets.append(make_sheet("Reviewer coverage","Coverage of supplied editor and reviewer comments",cov,[("comment_id","Comment ID"),("reviewer","Reviewer"),("topic","Topic"),("original_comment","Supplied comment"),("existing_response","Existing response and reported work"),("claimed_manuscript_location","Claimed manuscript locations"),("found_in_v2_response","Response identifier present"),("v2_location","Response location"),("source_report_status","Report provenance"),("author_status","Follow-up status"),("author_notes","Author notes")],[15,15,32,85,105,65,28,20,42,30,50],"results/workbook_sources/reviewer_responses.csv; inputs/blinded_package/reports/comments_raw.json","Existing responses are transcribed claims. Identifier presence does not certify resolution; follow-up findings remain separate.",status_col=7,editable=[10,11]))
    sheets.append(make_sheet("Numeric records","Numerical occurrences in Word text, equations and tables",d,[("occurrence_id","Occurrence ID"),("document","Document"),("section","Section"),("location","Paragraph / cell"),("value_in_text","Value in text"),("value_in_file","Value in evidence"),("match","Match"),("status","Audit status"),("source_reference","File and source field"),("transformation","Calculation / comparison"),("note","Scope / qualification"),("context_excerpt","Context excerpt")],[35,17,45,24,18,24,16,30,95,60,75,85],"results/task_d/numeric_occurrences.csv","Full context and all provenance fields are retained in the CSV. 'Not applicable' is not a numerical pass.",status_col=7))
    sheets.append(make_sheet("References","Reference entries and fresh metadata checks",refs,[("reference_number","Reference"),("entry","Entry in manuscript"),("intext_occurrences","In-text occurrences"),("prior_registry_exact_entry_match","Prior entry unchanged"),("final_status","Fresh check status"),("primary_source_url","Primary source / registry"),("reconciliation","Qualification / reconciliation")],[12,105,18,20,45,65,90],"results/task_d/reference_entry_audit.csv; results/reference_metadata/final_reference_checks.csv","Metadata checks do not certify every inferential use of a paper. Missing supplement bibliography is an open issue.",status_col=5))
    sheets.append(make_sheet("Figure values","Scientific annotations and released plot-data values",pd.DataFrame(figure_rows),[("figure","Figure"),("check_type","Check type"),("quantity","Quantity"),("value_in_figure","Annotation / plot export"),("value_in_source","Source or recomputed value"),("match","Match"),("source","Source file"),("locator","Source field / selector"),("transformation","Calculation / scale"),("scope","Scope and exact annotation")],[40,28,40,28,28,12,100,75,65,105],"results/task_d_figures/figure_scientific_annotations.csv; figure_plot_data_checks.csv","Annotations and source-data exports are checked separately. Axis labels are scales. No complete OCR or pixel-coordinate audit is claimed.",status_col=6))
    sheets.append(make_sheet("Citation use","Resolution and claim support for each in-text citation",citations,[("document","Document"),("location","Location"),("citation_token","Citation"),("resolves","Resolves locally"),("reference","Reference entry"),("context_excerpt","Claim context"),("claim_support_status","Claim-support status"),("claim_assessment","Claim assessment"),("first_primary_source","First primary source URL")],[38,20,14,20,105,95,45,95,85],"results/task_d/intext_citation_resolution.csv; results/reference_metadata/citation_claim_checks.csv","Supplement citations retain their local numbering and currently lack a local bibliography. Content checks record their source scope. Full source lists are retained in the CSV.",status_col=4))
    sheets.append(make_sheet("Run inventory","Executed analyses and explicitly unfinished work",pd.DataFrame(runs),[("task","Task"),("status","Execution status"),("classification","Analysis class"),("script","Script / protocol"),("output","Output directory"),("seconds","Observed runtime (s)"),("author_status","Author follow-up")],[18,85,50,45,45,24,35],"results/task_a/*/run_receipt.json; results/task_b_power/run_manifest_all.json","Runtime excludes package setup and reporting. NOT RUN tasks have no inferred results.",status_col=2))
    sheets.append(make_sheet("New data candidates","Metadata-only candidates for a future study",selection,[("repository","Repository"),("language","Language"),("role","Proposed role"),("size_kib","GitHub size (KiB)"),("stars","Stars"),("pushed_at","Last pushed (UTC)"),("selection_hash","Deterministic selection hash"),("metadata_url","Metadata source"),("advisory_source","Advisory source eligibility")],[42,15,30,22,18,32,78,70,78],"results/task_b_selection/selected_holdout.csv; selected_development.csv; reserves.csv","Candidate hashes are not an OSF registration or an author commit. Advisory completeness has not been measured."))
    source_files=["results/task_d/audit_summary.json","results/task_d/integrity_summary.json","results/task_d/numeric_occurrences.csv","results/task_d/claims_and_promises.csv","results/reference_metadata/final_reference_checks.csv","results/task_d/document_blocks.csv","results/workbook_sources/reviewer_responses.csv","results/workbook_sources/followup_issues.csv"]
    if (ROOT/"results/reference_metadata/citation_claim_checks.csv").exists():source_files.append("results/reference_metadata/citation_claim_checks.csv")
    source_files.extend(["results/task_d_figures/figure_scientific_annotations.csv","results/task_d_figures/figure_plot_data_checks.csv"])
    payload={"sheets":sheets,"audit_summary":json.loads((ROOT/source_files[0]).read_text()),"integrity_summary":json.loads((ROOT/source_files[1]).read_text()),"input_sha256":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in source_files},"scope":"New follow-up workbook only. Supplied manuscripts, workbook, and reported numbers remain unchanged."}
    out=ROOT/"checks/workbook_data.json";out.write_text(json.dumps(clean(payload),ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print(out)


if __name__=="__main__":main()
```


## code/report_task_b_simulation.py

```python
#!/usr/bin/env python3
"""Summarize frozen Task B design simulations; never changes the analysis script/data."""
from pathlib import Path
import hashlib, json, math, platform
import numpy as np
import pandas as pd
from scipy.stats import norm
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'results/task_b_power'
OUT=ROOT/'results/task_b_power_reporting'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def records(df):return json.loads(df.to_json(orient='records'))
def pct(x):return f'{100*x:.1f}%'
def ci(row,prefix='positive_detection'):
 return f'{pct(row[prefix+"_probability"])} [{pct(row[prefix+"_mc_ci_low"])}, {pct(row[prefix+"_mc_ci_high"])}]'
def wilson(success,n):
 if n==0:return math.nan,math.nan
 z=norm.ppf(.975);p=success/n;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
 return c-h,c+h

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((SRC/'run_manifest_all.json').read_text())
 if sha(ROOT/'code/task_b_power.py')!=manifest['script_sha256']:raise RuntimeError('Frozen analysis script changed')
 a=pd.read_csv(SRC/'ranking_power_summary.csv');c=pd.read_csv(SRC/'calibration_power_summary.csv');k=pd.read_csv(SRC/'kappa_summary.csv');kr=pd.read_csv(SRC/'kappa_replicates.csv')
 empirical=json.loads((SRC/'empirical_design_inputs.json').read_text())
 ar=pd.read_csv(SRC/'ranking_power_replicates.csv');cr=pd.read_csv(SRC/'calibration_power_replicates.csv')
 selected=[]
 for G,P in [(7,50),(20,200)]:
  for _,row in a[(a.repositories==G)&(a.planned_positives==P)&(a.repository_score_sd==.4)&(a.target_auc_gain>0)].iterrows():
   selected.append({'family':'ranking','repositories':G,'planned_positives':P,'effect_parameter':'target_auc_gain','effect_parameter_value':row.target_auc_gain,'repository_sd':.4,'endpoint':row.endpoint,'mean_effect':row.mean_effect,'mean_true_calibration_slope':None,'decision':'lower two-sided 95% CI > 0','detection_probability':row.positive_detection_probability,'mc_ci_low':row.positive_detection_mc_ci_low,'mc_ci_high':row.positive_detection_mc_ci_high,'simulations':int(row.simulations),'source_file':'results/task_b_power/ranking_power_summary.csv','source_selector':f'repositories={G}; planned_positives={P}; target_auc_gain={row.target_auc_gain}; repository_score_sd=0.4; endpoint={row.endpoint}'})
  for _,row in c[(c.repositories==G)&(c.planned_positives==P)&(c.repository_logit_sd==.4)&(c.resistance_logit_beta>0)].iterrows():
   decision={'calibration':'lower two-sided 95% CI > 0','primary_gate':'lower two-sided 95% CI > 0.002','specificity_gate':'approximate unadjusted joint gate; NOT registered Holm/TOST'}[row.endpoint]
   selected.append({'family':'calibration','repositories':G,'planned_positives':P,'effect_parameter':'resistance_logit_beta','effect_parameter_value':row.resistance_logit_beta,'repository_sd':.4,'endpoint':row.endpoint,'mean_effect':row.mean_effect,'mean_true_calibration_slope':row.mean_true_calibration_slope,'decision':decision,'detection_probability':row.positive_detection_probability,'mc_ci_low':row.positive_detection_mc_ci_low,'mc_ci_high':row.positive_detection_mc_ci_high,'simulations':int(row.simulations),'source_file':'results/task_b_power/calibration_power_summary.csv','source_selector':f'repositories={G}; planned_positives={P}; resistance_logit_beta={row.resistance_logit_beta}; repository_logit_sd=0.4; endpoint={row.endpoint}; calibration_mode=unmodelled_repository_intercept'})
 compact=pd.DataFrame(selected);compact.to_csv(OUT/'compact_power_summary.csv',index=False)
 # Keep all null diagnostics, not only the flagged cells.
 nulls=[]
 for family,frame in [('ranking',a),('calibration',c[c.endpoint.eq('calibration')])]:
  for _,row in frame[frame.is_null_scenario].iterrows():
   nulls.append({'family':family,'repositories':int(row.repositories),'planned_positives':int(row.planned_positives),'repository_sd':row.get('repository_score_sd',row.get('repository_logit_sd')),'endpoint':row.endpoint,'simulations':int(row.simulations),'two_sided_rejection_probability':row.rejection_probability,'two_sided_mc_low':row.rejection_mc_ci_low,'two_sided_mc_high':row.rejection_mc_ci_high,'pointwise_nominal_005_warning':bool(row.nominal_size_warning),'positive_direction_probability':row.positive_detection_probability,'positive_direction_mc_low':row.positive_detection_mc_ci_low,'positive_direction_mc_high':row.positive_detection_mc_ci_high})
 null=pd.DataFrame(nulls);null.to_csv(OUT/'all_null_diagnostics.csv',index=False)
 kvals=[]
 for _,row in k.iterrows():
  raw=kr[(kr.sample_size==row.sample_size)&(kr.latent_acceptance_prevalence==row.latent_acceptance_prevalence)]
  valid=raw[raw.ci_valid];cl,ch=wilson(int(raw.percentile_covers.sum()),len(raw))
  kvals.append({**row.to_dict(),'coverage_conditional_on_valid':float(valid.covers_population_kappa.mean()) if len(valid) else None,'percentile_coverage_mc_low':cl,'percentile_coverage_mc_high':ch,'percentile_pointwise_undercoverage_warning':bool(ch<.95)})
 kval=pd.DataFrame(kvals);kval.to_csv(OUT/'kappa_coverage_and_precision.csv',index=False)
 recs=[]
 for prevalence,g in kval.groupby('latent_acceptance_prevalence'):
  # Prospective planning recommendation; these thresholds are explicit decisions.
  qualifies=g[(g.precision_probability_mc_low>=.90)&(g.coverage_mc_high>=.95)&(g.ci_failure_fraction==0)].sort_values('sample_size')
  chosen=None if qualifies.empty else qualifies.iloc[0]
  last=g.sort_values('sample_size').iloc[-1]
  recs.append({'latent_acceptance_prevalence_assumption':prevalence,'repository_clusters_assumed':20,'recommended_sample_within_tested_grid':None if chosen is None else int(chosen.sample_size),'decision_rule':'smallest tested n with lower 95% MC bound >=0.90 for CI halfwidth<=0.10, no invalid intervals, and no pointwise studentized-coverage warning','selected_probability_precision_goal':None if chosen is None else chosen.probability_halfwidth_at_most_010,'selected_median_halfwidth':None if chosen is None else chosen.median_ci_halfwidth,'selected_coverage':None if chosen is None else chosen.coverage,'largest_tested_sample':int(last.sample_size),'largest_sample_probability_precision_goal':last.probability_halfwidth_at_most_010,'largest_sample_median_halfwidth':last.median_ci_halfwidth,'interpretation':'No tested n adequate; increase independent clusters and rerun design simulation' if chosen is None else 'Conditional planning recommendation, not guaranteed audit precision'})
 rec=pd.DataFrame(recs);rec.to_csv(OUT/'kappa_sample_recommendations.csv',index=False)
 report_inputs=[SRC/'run_manifest_all.json',SRC/'empirical_design_inputs.json',*[SRC/x for x in ['ranking_power_summary.csv','calibration_power_summary.csv','kappa_summary.csv','ranking_power_replicates.csv','calibration_power_replicates.csv','kappa_replicates.csv']]]
 summary={'analysis_class':'b: design simulation reporting only; not confirmatory outcome evidence','generating_analysis_script':'code/task_b_power.py','reporting_script':'code/report_task_b_simulation.py','python':platform.python_version(),'analysis_run_manifest':'results/task_b_power/run_manifest_all.json','simulation_replicates_per_cell':manifest['arguments']['simulations'],'default_1000_per_cell_run_status':'NOT RUN','registered_joint_Holm_TOST_power':'NOT RUN','counts':{'ranking_replicates':len(ar),'calibration_replicates':len(cr),'kappa_replicates':len(kr),'ranking_scenarios':int(ar.groupby(['repositories','planned_positives','target_auc_gain','repository_score_sd']).ngroups),'calibration_scenarios':int(cr.groupby(['repositories','planned_positives','resistance_logit_beta','repository_logit_sd','calibration_mode']).ngroups),'kappa_scenarios':len(k),'all_null_scenario_endpoint_rows':len(null),'pointwise_null_warning_rows':int(null.pointwise_nominal_005_warning.sum())},'empirical_design_inputs':empirical,'compact_examples':records(compact),'null_warnings':records(null[null.pointwise_nominal_005_warning]),'kappa_recommendations':records(rec),'kappa_sample_unit':'mapping units, each independently coded by both raters; not individual rating actions','kappa_studentized_coverage_range':[float(k.coverage.min()),float(k.coverage.max())],'kappa_percentile_coverage_range':[float(k.percentile_coverage.min()),float(k.percentile_coverage.max())],'input_sha256':{str(p.relative_to(ROOT)):sha(p) for p in report_inputs},'report_script_sha256':sha(__file__),'limits':['Frozen-score scenario calculations, not a fully refitted pipeline.','Ranking and calibration are separate data-generating models.','Power percentages are conditional on scenario assumptions and unadjusted marginal inference.','Primary practical-effect boundary theta=0.002 was not separately calibrated exactly.','Pointwise null flags are not multiplicity adjusted across simulation scenarios.','No number estimates CKU irreducibility.']}
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
 # Generate the complete report directly from frozen output rows.
 lines=['# Task B — executed simulation results and design implications','', '**Analysis class (b): simulation-based preparation for a proposed new-data study. These are design simulations, not confirmatory empirical evidence.** The new analyser measurements, independent ratings and new security outcomes have not been collected. The source manuscript and its numerical results remain unchanged.','', '## What was run','',f'`code/task_b_power.py --mode all --simulations {manifest["arguments"]["simulations"]}` ran in Python {manifest["python"]}. There were {len(ar):,} ranking simulations across {summary["counts"]["ranking_scenarios"]} scenario cells, {len(cr):,} calibration simulations across {summary["counts"]["calibration_scenarios"]} cells, and {len(kr):,} rating-agreement simulations across {len(k)} cells. Each cell has {manifest["arguments"]["simulations"]} Monte Carlo repetitions. The code default of 1,000 repetitions per cell was **NOT RUN**; the author should execute the final planning runs.','', 'The exact registered joint Holm/TOST specificity procedure was **NOT RUN**. The output labelled `specificity_gate` is a provisional unadjusted gate with individual intervals, not its power estimate. The fully refitted development/training-calibration pipeline was also **NOT RUN** in this planning simulation.','', 'All computed numerical results in this report are generated from the current CSV/JSON outputs; explicitly labelled scenario assumptions are documented in the frozen analysis code and are summarised by `code/report_task_b_simulation.py`. The concise machine-readable outputs are `results/task_b_power_reporting/compact_power_summary.csv`, `all_null_diagnostics.csv`, `kappa_coverage_and_precision.csv`, `kappa_sample_recommendations.csv` and `summary.json`. The original per-replicate files and `results/task_b_power/run_manifest_all.json` remain authoritative.','', '### Empirical inputs and scenario assumptions','',f'The existing attached holdout supplies {empirical["observations"]:,} observations and {empirical["positives"]} positives, an event prevalence of {100*empirical["prevalence"]:.4f}% (probability scale {empirical["prevalence"]:.12f}), with repository-size coefficient of variation {empirical["repository_size_cv"]:.6f}. These were computed in this session from the attached holdout file; the source digest is in `empirical_design_inputs.json`. They anchor scenario size and imbalance, not an assurance of future event yield.','', 'The requested positive counts and repository counts are design inputs. Ranking simulations fix the positive count exactly, assume a nominal baseline AUC of **0.83** and model-score noise correlation of **0.95**, and vary the target AUC gain. These are explicit assumptions in the frozen `rank_rep` function, not measurements of future prediction models. Calibration simulations target that count in expectation and generate outcomes under a separate logistic model. They include an unmodelled repository intercept and clustered resistance; the baseline does not know the omitted intercept. The rater simulations model heterogeneous acceptance prevalence across repositories with fixed assumed sensitivity and specificity. No scenario estimates actual rater accuracy or an actual CKU effect.','', '## Ranking: small-cohort AP remains weak','', 'The following examples use the repository heterogeneity parameter **0.4**. Intervals are **95% Monte Carlo intervals for the estimated detection probability**, not confidence intervals for an effect in a new dataset. Detection requires a positive lower two-sided confidence bound.','', '| Repositories / positives | Target AUC gain | Endpoint | Mean simulated effect | Positive detection [MC interval] |','| --- | ---: | --- | ---: | --- |']
 for _,row in compact[compact.family.eq('ranking')].iterrows():
  lines.append(f'| {row.repositories} / {row.planned_positives} | {row.effect_parameter_value:.2f} | {row.endpoint.upper()} | {row.mean_effect:.5f} | {pct(row.detection_probability)} [{pct(row.mc_ci_low)}, {pct(row.mc_ci_high)}] |')
 lines += ['', 'An AP effect was **not independently fixed** in these scenarios. The displayed AP difference is induced by the simulated score distributions and prevalence under the corresponding target-AUC scenario. These results therefore do not establish a general minimum detectable AP difference. No positive target AUC gain smaller than **0.02** was simulated; detection of smaller gains requires additional targeted scenarios.','', 'The smaller cohort has weak power for modest AUC gains and especially for AP. The larger cohort can detect the specified AUC gain under these fixed-score assumptions, but its AP detection remains materially lower for the smaller effect scenario. The percentages omit development-fit uncertainty, alternative score-error correlations, label noise, analyser missingness and the final multiple-testing procedure. They are conditional planning results, not a reason to declare that the actual proposed study is adequately powered.','', '## Calibration: detecting a positive slope differs from proving a practical effect','', 'The draft distinguishes (i) a positive residual slope, with a lower confidence bound above zero, from (ii) an effect exceeding the proposed practical threshold, with the lower bound above **0.002 probability units per development residual SD**. The simulation also reports a provisional specificity gate. These must not be conflated. The examples below use the omitted-repository-intercept scenario and heterogeneity parameter **0.4**.','', '| Repositories / expected positives | Outcome-model beta | Mean true finite-panel slope | Positive-slope detection | Lower bound >0.002 | Approximate specificity gate |','| --- | ---: | ---: | --- | --- | --- |']
 for G,P in [(7,50),(20,200)]:
  for beta in [.4,1.]:
   group=c[(c.repositories==G)&(c.planned_positives==P)&(c.repository_logit_sd==.4)&(c.resistance_logit_beta==beta)].set_index('endpoint')
   lines.append(f'| {G} / {P} | {beta:.1f} | {group.loc["calibration","mean_true_calibration_slope"]:.6f} | {ci(group.loc["calibration"])} | {ci(group.loc["primary_gate"])} | {ci(group.loc["specificity_gate"])} |')
 lines += ['', 'Near the proposed practical threshold, even a high probability of detecting a positive slope does not imply a high probability of demonstrating that its lower bound exceeds that threshold. A true effect only slightly above the threshold leaves little separation from the practical null. Conversely, the larger simulated slope is easier to distinguish from the threshold. This is a distinction between hypotheses, not a post hoc change in success criteria.','', 'The approximate specificity gate remains demanding even in the larger cohort. Its percentages are **not exact power for the OSF compound claim**: the registered contrast/equivalence procedure and its multiplicity adjustment have not been simulated. Zero gate successes under a zero-effect scenario also do not establish Type-I control at the practical-null boundary of **theta = 0.002**; that boundary requires its own calibrated simulation.','', '## Nominal false-positive rates: the warning must remain visible','', 'Under the simulated null, nominal two-sided tests did not always reject at the intended rate. The following cells have pointwise Monte Carlo lower bounds above the nominal **5%** rate. All null cells, including those without a flag, are in `all_null_diagnostics.csv`.','', '| Family / endpoint | Repositories / positives | Repository SD | Null rejection [MC interval] |','| --- | --- | ---: | --- |']
 for _,row in null[null.pointwise_nominal_005_warning].iterrows():
  lines.append(f'| {row.family} / {row.endpoint} | {row.repositories} / {row.planned_positives} | {row.repository_sd:.1f} | {pct(row.two_sided_rejection_probability)} [{pct(row.two_sided_mc_low)}, {pct(row.two_sided_mc_high)}] |')
 ranges=null.groupby(['family','endpoint']).two_sided_rejection_probability.agg(['min','max'])
 lines += ['', 'Across the tested null cells, observed rejection ranges were:','']
 for key,row in ranges.iterrows():lines.append(f'- {key[0]} / {key[1]}: {pct(row["min"])} to {pct(row["max"])}.')
 lines += ['', 'These are evidence of a calibration concern in the proposed small-cluster inference. Do not turn high rejection rates under an alternative into an unqualified claim of power when null rejection is inflated. The flags are pointwise, were examined across multiple scenario cells, and have not received a multiple-scenario adjustment; they are diagnostics rather than a proof that every use of the method is invalid. The finite Monte Carlo run also leaves substantial uncertainty.','', 'The directional rule “lower two-sided 95% bound above zero” has a nominal one-direction tail probability of **2.5%**, whereas the displayed null warnings assess the two-sided **5%** rejection rate. The compact diagnostic CSV retains both. Neither the jackknife approximation nor CR1 with a small number of repositories should be described as established confirmatory inference on the strength of this exercise. Before registration, the author needs a larger simulation with the exact chosen procedure, practical-null boundary and realistic fitted-pipeline/label mechanisms; otherwise the next study should be presented as a feasibility or estimation study.','', '## Independent-rater planning: acceptance prevalence matters','', 'These simulations concern whether a candidate mapping satisfies the evidential acceptance criterion. **Acceptance prevalence is not the security-event prevalence among all files.** The model assumes **20 repository clusters**, rater sensitivity **0.90**, specificity **0.98**, conditionally independent rater errors given the latent state, and heterogeneous repository acceptance rates. The chosen values are assumptions, not estimated performance of real raters.','', 'Sample size counts mapping units, each independently coded by both raters; it does not count individual rating actions. The planning goal is a kappa interval half-width no greater than **0.10**. The primary simulated interval is a studentized repository bootstrap; ordinary percentile intervals remain as a sensitivity.','', '| Assumed acceptance prevalence | Double-rated mappings | Median half-width | Probability half-width <=0.10 | Studentized coverage | Percentile coverage |','| ---: | ---: | ---: | ---: | ---: | ---: |']
 for _,row in kval.iterrows():lines.append(f'| {pct(row.latent_acceptance_prevalence)} | {int(row.sample_size)} | {row.median_ci_halfwidth:.3f} | {pct(row.probability_halfwidth_at_most_010)} | {pct(row.coverage)} | {pct(row.percentile_coverage)} |')
 lines += ['', '### Conditional sample recommendation','', 'Use the smallest tested sample whose **lower 95% Monte Carlo bound** for meeting the precision goal is at least **90%**, with no undefined studentized intervals and no pointwise studentized-coverage warning. This is an explicit planning rule for the supplied scenarios, not a universal sample-size formula.']
 lines.append('')
 for _,row in rec.iterrows():
  if pd.isna(row.recommended_sample_within_tested_grid):
   lines.append(f'- At {pct(row.latent_acceptance_prevalence_assumption)} acceptance, **no tested sample is adequate**. Even {int(row.largest_tested_sample)} double-rated mappings have median half-width {row.largest_sample_median_halfwidth:.3f} and meet the goal in only {pct(row.largest_sample_probability_precision_goal)} of runs. Add independent repository/advisory units and simulate the redesigned audit; merely declaring a larger rating count does not establish precision.')
  else:
   lines.append(f'- At approximately {pct(row.latent_acceptance_prevalence_assumption)} acceptance, plan **{int(row.recommended_sample_within_tested_grid)} independently double-rated mappings across the assumed repository frame**. In the simulated scenario, the precision goal was met in {pct(row.selected_probability_precision_goal)} of runs, with median half-width {row.selected_median_halfwidth:.3f}.')
 lines += ['', 'The recommendation presumes the stated cluster frame and rater-error model. It does not apply automatically to the smaller historical cohort. If the true audit population is highly imbalanced, oversampling accepted/uncertain cases may improve within-stratum assessment, but naive kappa from an enriched sample is not population kappa. Retain inclusion probabilities, report weighted population agreement and stratum-specific results, and simulate the actual weighted design. More independent clusters are especially important when repository acceptance rates vary substantially.','',f'Studentized unconditional coverage ranged from {pct(k.coverage.min())} to {pct(k.coverage.max())}; percentile coverage ranged from {pct(k.percentile_coverage.min())} to {pct(k.percentile_coverage.max())}. The rare-acceptance, smallest-sample cell had {int(kr[(kr.sample_size==200)&(kr.latent_acceptance_prevalence==.05)].ci_valid.eq(False).sum())} undefined studentized intervals among {manifest["arguments"]["simulations"]} runs. Those failures count as noncoverage in the unconditional coverage column; conditional coverage and failure fractions are separately retained in `kappa_coverage_and_precision.csv`.','', 'The percentile method undercovers substantially in some scenarios and should not be preferred merely because its intervals are narrower. No studentized pointwise coverage flag is triggered by this run, but this does not prove correct coverage: the run is finite, some point estimates are below the nominal level, and the rater-error/cluster model is only one possible design.','', '## Consequences for the preregistration and CKU programme','', 'The OSF draft correctly distinguishes a directional association from a practically important one and labels the current work as preparation. These simulations show that the small-cluster inference and joint-specificity design are not yet ready to be represented as validated confirmatory procedures. Resolve the null-calibration and exact joint-power gaps before the author registers the final plan; do not silently relabel the provisional gate as the registered analysis.','', 'A pooled multi-ecosystem design can add independent repositories and events, provided that the analysis-resistance measure has a defensible, prevalidated meaning in each language. Pooled sample size cannot rescue incompatible measures or undocumented labels. If the feasible cohort remains sparse, report the study as underpowered or a feasibility study and retain adverse results.','', 'None of these calculations identifies an irreducible CKU residual. They describe the behaviour of specified statistical decisions under specified reducible data-generating models. New-data success would support a resource-relative forecasting diagnostic under the registered conditions, not prove that no algorithm or additional information could remove the error.','']
 (ROOT/'reports/task_b_simulation_results.md').write_text('\n'.join(lines))
 # Optional scientific plot; exact plotted rows are also saved.
 try:
  import matplotlib;matplotlib.use('Agg')
  import matplotlib.pyplot as plt
  plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
  fig,axs=plt.subplots(2,2,figsize=(10,8.2));colors={50:'#1f77b4',100:'#d95f02',200:'#2ca02c'}
  plot_rows=[]
  for ax,ep,title in [(axs[0,0],'auc','AUC: target gain 0.02'),(axs[0,1],'ap','AP: induced effect in the same score scenario')]:
   for P,col in colors.items():
    g=a[(a.endpoint==ep)&(a.target_auc_gain==.02)&(a.repository_score_sd==.4)&(a.planned_positives==P)].sort_values('repositories')
    ax.plot(g.repositories,100*g.positive_detection_probability,marker='o',label=f'{P} positives',color=col)
    ax.fill_between(g.repositories,100*g.positive_detection_mc_ci_low,100*g.positive_detection_mc_ci_high,color=col,alpha=.12)
    plot_rows+=records(g.assign(panel=title))
   ax.set(title=title,xlabel='Repositories',ylabel='Positive detection (%)',ylim=(0,102),xticks=[7,10,15,20]);ax.axhline(80,color='.6',ls=':',lw=1);ax.grid(axis='y',alpha=.15)
  for P,col in colors.items():
   g=c[(c.endpoint=='calibration')&(c.resistance_logit_beta==.4)&(c.repository_logit_sd==.4)&(c.planned_positives==P)].sort_values('repositories')
   axs[1,0].plot(g.repositories,100*g.positive_detection_probability,marker='o',label=f'{P} expected positives',color=col)
   axs[1,0].fill_between(g.repositories,100*g.positive_detection_mc_ci_low,100*g.positive_detection_mc_ci_high,color=col,alpha=.12)
   plot_rows+=records(g.assign(panel='Calibration positive slope'))
  axs[1,0].set(title='Calibration: positive slope, DGP beta 0.4',xlabel='Repositories',ylabel='Positive detection (%)',ylim=(0,102),xticks=[7,10,15,20]);axs[1,0].axhline(80,color='.6',ls=':',lw=1);axs[1,0].grid(axis='y',alpha=.15)
  for prev,col in [(.05,'#b2182b'),(.2,'#2166ac'),(.5,'#4d9221')]:
   g=k[k.latent_acceptance_prevalence.eq(prev)].sort_values('sample_size')
   axs[1,1].plot(g.sample_size,g.median_ci_halfwidth,marker='o',label=f'{100*prev:.0f}% accepted',color=col)
   plot_rows+=records(g.assign(panel='Kappa median half-width'))
  axs[1,1].axhline(.1,color='.4',ls=':',lw=1,label='Precision target');axs[1,1].set(title='Kappa: median interval half-width',xlabel='Double-rated mappings (20 repositories)',ylabel='Median half-width',xticks=[200,400,800,1200],ylim=(0,.35));axs[1,1].grid(axis='y',alpha=.15)
  axs[0,0].legend(frameon=False,loc='lower right');axs[1,1].legend(frameon=False,fontsize=8)
  fig.suptitle('Conditional design simulations; no new confirmatory outcomes',fontsize=12)
  fig.text(.02,.012,'Power panels: repository heterogeneity SD 0.4; shading = 95% Monte Carlo intervals. 200 simulations/cell.\nFixed-score approximations; null-size concerns remain. AP effects are induced, not fixed. Kappa precision is scenario-dependent.',fontsize=8)
  fig.tight_layout(rect=(0,.065,1,.965))
  for ext in ['png','pdf','svg']:fig.savefig(OUT/f'design_simulation_summary.{ext}',bbox_inches='tight')
  plt.close(fig);pd.DataFrame(plot_rows).to_csv(OUT/'figure_data.csv',index=False)
  summary['figure_status']='RUN: PNG/PDF/SVG with figure_data.csv'
  with (ROOT/'reports/task_b_simulation_results.md').open('a') as report:
   report.write('\n## Scientific figure\n\n![Conditional design simulation summary](../results/task_b_power_reporting/design_simulation_summary.png)\n\nStandalone PDF and SVG versions are in `results/task_b_power_reporting/`. Exact plotted rows are in `figure_data.csv`. The power-panel shading gives Monte Carlo uncertainty; the dotted 80% line is a planning reference, not a significance threshold. The kappa panel plots median interval width and does not by itself determine the recommended sample, which also considers the probability of meeting the precision goal.\n')
 except ImportError as ex:summary['figure_status']='NOT RUN: '+str(ex)
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
 print(json.dumps({'report':'reports/task_b_simulation_results.md','summary':'results/task_b_power_reporting/summary.json','figure':summary['figure_status']},indent=2))
if __name__=='__main__':main()
```


## code/task_a.py

```python
#!/usr/bin/env python3
"""Exploratory stress tests of the inspected CKU holdout; Python >=3.11.

No manuscript is modified. All estimators are fitted on training repositories.
Run ``python code/task_a.py --task all`` from the follow-up package directory.
The immutable supplied ScoreCache implements the paper's frequency-weighted
metrics; its source is checked against the input SHA-256 manifest before import.
"""
from __future__ import annotations

import os
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")
import argparse
import hashlib
import importlib.util
import itertools
import json
import platform
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.exceptions import ConvergenceWarning

PACKAGE = Path(__file__).resolve().parents[1]
EXPECTED_MANIFEST_SHA256 = "608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74"
ANALYSIS_CLASS = "(a) reanalysis of existing holdout; exploratory; holdout not untouched"
SEED = 20261212
MAIN = "e20_external_replication__expanded7_with_gitea__audited_v1"
VERSIONS = ["e20_external_replication__larger_in_corpus_to_external__audited",
            "e20_external_replication__expanded7_no_gitea__audited_v1", MAIN]
KEY = ["repo", "snapshot_key", "file_path"]
HISTORY = ["log_loc", "log_size_bytes", "directory_depth",
           "log_prior_touches_total", "log_prior_touches_365d", "log_total_churn",
           "log_churn_365d", "author_count_total", "author_count_365d", "file_age_days"]
STRUCTURE = ["cyclomatic_density", "halstead_volume"]
METRICS = ["roc_auc", "average_precision", "brier_score", "log_loss"]
FROZEN_BASE = "baseline_history_plus_structure"
FROZEN_PLUS = "baseline_plus_composite"


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, (float, np.floating)): return float(o) if np.isfinite(o) else None
    if isinstance(o, Path): return str(o)
    return o


def write_json(path, value):
    Path(path).write_text(json.dumps(clean(value), indent=2, allow_nan=False) + "\n")


def verify_inputs(source, manifest):
    if sha256(manifest) != EXPECTED_MANIFEST_SHA256:
        raise ValueError("Source manifest hash differs from the frozen supplied-package manifest")
    expected = json.loads(Path(manifest).read_text())
    checked = []
    for rel, digest in expected.items():
        path = source / rel
        actual = sha256(path)
        if actual != digest: raise ValueError(f"Input SHA-256 mismatch: {rel}")
        checked.append({"path": rel, "sha256": actual})
    return checked


def import_archived_metrics(source):
    path = source / "repository/revision/reanalyze_prediction.py"
    spec = importlib.util.spec_from_file_location("archived_prediction", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ScoreCache


def prepare(df):
    df = df.copy().reset_index(drop=True)
    if df.duplicated(KEY).any(): raise ValueError("Duplicate panel key")
    if not set(df.label.unique()).issubset({0, 1}): raise ValueError("Nonbinary label")
    df["log_age"] = np.log1p(df.file_age_days.clip(lower=0))
    df["language"] = df.suffix.map({".c": "C_family", ".h": "C_family", ".cc": "C_family",
                                     ".cpp": "C_family", ".py": "Python", ".go": "Go"}).fillna("Other")
    return df


def load_panel(source, version=MAIN):
    path = source / "repository/data/results" / version
    return (prepare(pd.read_csv(path / "train_file_level_dataset.csv")),
            prepare(pd.read_csv(path / "holdout_file_level_dataset.csv")))


def load_frozen(source, test, version=MAIN):
    f = pd.read_csv(source / "repository/data/results" / version / "heldout_predictions.csv")
    scores = {}
    for name in (FROZEN_BASE, FROZEN_PLUS):
        part = f.loc[f.model.eq(name), KEY + ["label", "score"]]
        aligned = test[KEY + ["label"]].merge(part, on=KEY, how="left", validate="one_to_one",
                                             suffixes=("_panel", "_score"))
        if aligned.score.isna().any() or not aligned.label_panel.equals(aligned.label_score):
            raise ValueError("Saved-score join mismatch")
        scores[name] = aligned.score.to_numpy()
    return scores


def fit_predict(train, test, numeric, categorical=("suffix",), y=None):
    steps = [("numeric", Pipeline([("impute", SimpleImputer(strategy="median")),
                                    ("scale", StandardScaler())]), list(numeric))]
    if categorical:
        steps.append(("categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                                                ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), list(categorical)))
    model = Pipeline([("preprocess", ColumnTransformer(steps, sparse_threshold=0)),
                      ("model", LogisticRegression(C=1.0, tol=1e-8, max_iter=5000, random_state=SEED))])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        model.fit(train, train.label.to_numpy() if y is None else y)
    if any(issubclass(w.category, ConvergenceWarning) for w in caught):
        raise RuntimeError("Logistic fit did not converge; no unreliable output emitted")
    return model.predict_proba(test)[:, 1], model


def score_metrics(y, p, qtrain):
    return dict(zip(METRICS, ScoreCache(y, p, qtrain).evaluate()[:4]))


def metrics_frame(test, predictions, qtrain):
    return pd.DataFrame([{"model": name, "n": len(test), "positives": int(test.label.sum()),
                          "prevalence": float(test.label.mean()), **score_metrics(test.label, p, qtrain)}
                         for name, p in predictions.items()])


def paired_bootstrap(test, predictions, qtrain, contrasts, draws, seed):
    """Paper's paired, fixed-model, whole-repository percentile bootstrap."""
    names = list(predictions)
    caches = [ScoreCache(test.label, predictions[name], qtrain) for name in names]
    _, codes = np.unique(test.repo, return_inverse=True)
    g = int(codes.max() + 1)
    rng = np.random.default_rng(seed)
    result = np.empty((draws, len(names), len(METRICS)))
    points = np.array([cache.evaluate()[:4] for cache in caches])
    for b in range(draws):
        weights = rng.multinomial(g, np.full(g, 1 / g))[codes]
        result[b] = [cache.evaluate(weights)[:4] for cache in caches]
    rows = []
    for plus, base in contrasts:
        ix, iy = names.index(plus), names.index(base)
        for j, metric in enumerate(METRICS):
            d = result[:, ix, j] - result[:, iy, j]
            finite = d[np.isfinite(d)]
            lo, hi = np.quantile(finite, [.025, .975]) if len(finite) else [np.nan, np.nan]
            rows.append({"comparator": plus, "baseline": base, "metric": metric,
                         "estimate": points[ix, j] - points[iy, j], "ci_low": lo, "ci_high": hi,
                         "n_draws": draws, "n_valid": len(finite), "repository_blocks": g,
                         "inference_scope": "fixed fitted models and supplied labels; selected repositories"})
    return pd.DataFrame(rows), result, names


def bands(train, test):
    rank_decile = pd.qcut(test.composite_score.rank(method="first"), 10, labels=False).to_numpy() + 1
    legacy = np.where(rank_decile <= 4, "low_Q1_Q4", np.where(rank_decile <= 6, "middle_Q5_Q6", "high_Q7_Q10"))
    cuts = train.composite_score.quantile([.25, .5, .75]).to_numpy()
    quartile = np.searchsorted(cuts, test.composite_score.to_numpy(), side="left") + 1
    return {"legacy_holdout_deciles": legacy, "training_quartiles": np.array([f"Q{i}" for i in quartile])}


def band_rows(train, test, predictions):
    out = []
    for definition, allocation in bands(train, test).items():
        for band in sorted(set(allocation)):
            ix = allocation == band
            y = test.label.to_numpy()[ix]
            for name, score in predictions.items():
                p = np.asarray(score)[ix]
                prevalence = float(y.mean())
                out.append({"definition": definition, "band": band, "model": name, "n": int(ix.sum()),
                            "positives": int(y.sum()), "observed_prevalence": prevalence,
                            "mean_score": float(p.mean()), "observed_minus_predicted": float(y.mean() - p.mean()),
                            "score_prevalence_ratio": float(p.mean() / prevalence) if prevalence else np.nan,
                            **score_metrics(y, p, float(train.label.mean()))})
    return pd.DataFrame(out)


def p2_high_low(train, test, p, y=None):
    allocation = bands(train, test)["legacy_holdout_deciles"]
    yy = test.label.to_numpy() if y is None else np.asarray(y)
    high, low = allocation == "high_Q7_Q10", allocation == "low_Q1_Q4"
    gh = float(np.mean(yy[high] - p[high])); gl = float(np.mean(yy[low] - p[low]))
    return {"high_observed_minus_predicted": gh, "low_observed_minus_predicted": gl,
            "high_minus_low_signed_gap": gh - gl,
            "high_minus_low_absolute_gap": abs(gh) - abs(gl),
            "high_prevalence": float(yy[high].mean()), "low_prevalence": float(yy[low].mean())}


def shuffled_feature(frame, rng, conditional):
    values = frame.composite_score.to_numpy().copy()
    if not conditional: return values[rng.permutation(len(values))]
    # Quantile boundaries use only LOC, separately within each repository/split.
    deciles = frame.groupby("repo", sort=False)["loc"].transform(
        lambda s: pd.qcut(s, 10, labels=False, duplicates="drop").fillna(0))
    for _, idx in frame.groupby([frame.repo, deciles], sort=False).groups.items():
        ix = np.asarray(list(idx), dtype=int)
        values[ix] = values[rng.permutation(ix)]
    return values


def task_a1(args, train, test, out):
    conventional, _ = fit_predict(train, test, HISTORY + STRUCTURE)
    replacement, _ = fit_predict(train, test, HISTORY + ["composite_score"])
    additive, _ = fit_predict(train, test, HISTORY + STRUCTURE + ["composite_score"])
    gzip, _ = fit_predict(train, test, HISTORY + ["ci_gzip"])
    gzip_added, _ = fit_predict(train, test, HISTORY + STRUCTURE + ["ci_gzip"])
    gzip_only, _ = fit_predict(train, test, ["ci_gzip"], categorical=())
    predictions = {"conventional": conventional, "omega_replacement": replacement,
                   "omega_additive": additive, "gzip_replacement": gzip,
                   "gzip_additive": gzip_added, "gzip_unadjusted": gzip_only}
    q = float(train.label.mean())
    metrics_frame(test, predictions, q).to_csv(out / "observed_metrics.csv", index=False)
    baseline = score_metrics(test.label, conventional, q)
    draws = []
    for kind in ("within_repository_loc_decile", "marginal_permutation"):
        rng = np.random.default_rng(np.random.SeedSequence([args.seed, 11, kind == "marginal_permutation"]))
        for draw in range(args.placebo_replicates):
            tr, te = train.copy(), test.copy()
            tr["placebo"] = shuffled_feature(tr, rng, kind.startswith("within"))
            te["placebo"] = shuffled_feature(te, rng, kind.startswith("within"))
            for parameterization, cols in [("replacement", HISTORY), ("additive", HISTORY + STRUCTURE)]:
                p, _ = fit_predict(tr, te, cols + ["placebo"])
                m = score_metrics(test.label, p, q)
                draws.append({"placebo": kind, "draw": draw, "parameterization": parameterization,
                              **m, **{f"delta_{k}": m[k] - baseline[k] for k in METRICS}})
            if (draw + 1) % 25 == 0: print(f"A1 {kind}: {draw+1}/{args.placebo_replicates}", flush=True)
    df = pd.DataFrame(draws)
    df.to_csv(out / "placebo_distribution.csv", index=False)
    summary = []
    for (kind, parameterization), part in df.groupby(["placebo", "parameterization"]):
        observed = score_metrics(test.label, predictions[f"omega_{parameterization}"], q)
        for metric in ("roc_auc", "average_precision"):
            value = observed[metric] - baseline[metric]
            dist = part[f"delta_{metric}"].to_numpy()
            lo, hi = np.quantile(dist, [.025, .975])
            count = int((dist >= value).sum())
            tail = (1 + count) / (1 + len(dist))
            summary.append({"placebo": kind, "parameterization": parameterization, "metric": metric,
                            "observed_delta": value, "placebo_q025": lo, "placebo_median": np.median(dist),
                            "placebo_q975": hi, "inside_central_95pct_placebo_envelope": lo <= value <= hi,
                            "upper_tail_fraction_plus_one": tail, "tail_mc_se_approx": np.sqrt(tail*(1-tail)/len(dist)),
                            "n_replicates": len(dist), "formal_randomization_p_value": False})
    pd.DataFrame(summary).to_csv(out / "placebo_comparison.csv", index=False)
    ci, raw, names = paired_bootstrap(test, predictions, q,
        [(name, "conventional") for name in predictions if name != "conventional"], args.bootstrap, args.seed + 11)
    ci.to_csv(out / "observed_paired_repository_intervals.csv", index=False)
    np.savez_compressed(out / "observed_bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "placebo_replicates": args.placebo_replicates, "bootstrap_draws": args.bootstrap,
        "notes": ["Fresh tightly optimized fits; do not subtract a placebo fit from the frozen loosely optimized comparator.",
                  "Marginal permutation preserves each split's empirical omega distribution exactly; labels are never used.",
                  "Row-level conditional permutations break repeated-file correlations. The empirical envelope is a sensitivity benchmark, not an exact null test.",
                  "Replacement comparison changes conventional-feature parameterization; additive comparison retains both conventional features."]})


def rcs_basis(x, knots):
    """Restricted cubic spline: linear term + K-2 nonlinear terms, linear tails."""
    x = np.asarray(x, dtype=float)
    t = np.asarray(knots, dtype=float)
    result = [x]
    for knot in t[:-2]:
        h = (np.maximum(x-knot, 0)**3
             - np.maximum(x-t[-2], 0)**3*(t[-1]-knot)/(t[-1]-t[-2])
             + np.maximum(x-t[-1], 0)**3*(t[-2]-knot)/(t[-1]-t[-2])) / (t[-1]-t[0])**2
        result.append(h)
    return np.column_stack(result)


def spline_design(train, test, interactions):
    tr, te = train.copy(), test.copy()
    names = [c for c in HISTORY if c not in ("log_loc", "log_size_bytes", "file_age_days")] + STRUCTURE
    details = []
    language_levels = sorted(train.language.unique())
    for column in ("log_loc", "log_size_bytes", "log_age"):
        median = float(train[column].median())
        knots = np.unique(train[column].fillna(median).quantile([.05, .275, .5, .725, .95]).to_numpy())
        if len(knots) < 3: raise ValueError(f"Too few unique spline knots for {column}")
        for frame in (tr, te):
            basis = rcs_basis(frame[column].fillna(median), knots)
            for j in range(basis.shape[1]):
                frame[f"{column}_rcs{j}"] = basis[:, j]
                if interactions:
                    # Reference language omitted to avoid duplicate common basis.
                    for lang in language_levels[1:]:
                        frame[f"{column}_rcs{j}_by_{lang}"] = basis[:, j] * frame.language.eq(lang)
        names += [f"{column}_rcs{j}" for j in range(len(knots)-1)]
        if interactions:
            names += [f"{column}_rcs{j}_by_{lang}" for j in range(len(knots)-1) for lang in language_levels[1:]]
        details.append({"variable": column, "training_median": median, "knots": knots.tolist(),
                        "knot_quantiles": [.05, .275, .5, .725, .95], "basis_df": len(knots)-1})
    return tr, te, names, details


def task_a2(args, train, test, out):
    support = pd.concat([train.assign(split="training"), test.assign(split="holdout")]).groupby(
        ["split", "language"]).label.agg(n="size", positives="sum").reset_index()
    support.to_csv(out / "language_support.csv", index=False)
    absent = sorted(set(test.language) - set(train.language))
    predictions = {}
    metadata = {}
    for interactions in (False, True):
        tr, te, columns, knots = spline_design(train, test, interactions)
        prefix = "language_interactions" if interactions else "pooled_splines"
        for extra in (False, True):
            name = prefix + ("_omega" if extra else "_conventional")
            predictions[name], model = fit_predict(tr, te, columns + (["composite_score"] if extra else []),
                                                  categorical=("suffix", "language"))
            metadata[name] = {"numeric_features": columns + (["composite_score"] if extra else []),
                              "knots": knots, "unseen_target_languages": absent,
                              "valid_target_language_interaction_estimates": not absent if interactions else None,
                              "iterations": int(model.named_steps["model"].n_iter_[0])}
    q = float(train.label.mean())
    metrics_frame(test, predictions, q).to_csv(out / "metrics.csv", index=False)
    ci, raw, names = paired_bootstrap(test, predictions, q,
        [(f"{p}_omega", f"{p}_conventional") for p in ("pooled_splines", "language_interactions")],
        args.bootstrap, args.seed + 22)
    ci.to_csv(out / "paired_repository_intervals.csv", index=False)
    np.savez_compressed(out / "bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    write_json(out / "model_details.json", metadata)
    write_json(out / "status.json", {"status": "PARTIAL: pooled spline sensitivity RUN; requested target-language interaction control NOT ESTIMABLE" if absent else "RUN",
        "analysis_class": ANALYSIS_CLASS, "unseen_holdout_languages": absent,
        "notes": ["All knots, imputation and scaling are fitted on training data only.",
                  "Unknown target languages receive the common spline prediction. This is a fallback assumption, not an estimated language interaction.",
                  "No current training data identify Python/Go interactions. New labelled training repositories are needed; moving test labels into fitting would violate the heldout design."]})


def task_a3(args, train, test, out):
    version_rows = []
    for version in VERSIONS:
        tr, te = load_panel(args.source, version)
        p = load_frozen(args.source, te, version)
        base = score_metrics(te.label, p[FROZEN_BASE], float(tr.label.mean()))
        plus = score_metrics(te.label, p[FROZEN_PLUS], float(tr.label.mean()))
        version_rows.append({"version": version, "n": len(te), "positives": int(te.label.sum()),
                             "n_repositories": te.repo.nunique(), "repositories": ";".join(sorted(te.repo.unique())),
                             **{f"conventional_{m}": base[m] for m in METRICS},
                             **{f"composite_{m}": plus[m] for m in METRICS},
                             **{f"delta_{m}": plus[m]-base[m] for m in METRICS}})
    pd.DataFrame(version_rows).to_csv(out / "holdout_versions.csv", index=False)
    p = load_frozen(args.source, test)
    rows = []
    repos = sorted(test.repo.unique())
    for size in range(1, len(repos)+1):
        for subset in itertools.combinations(repos, size):
            ix = test.repo.isin(subset).to_numpy()
            n_positive = int(test.label.to_numpy()[ix].sum())
            if n_positive < 20: continue
            base = score_metrics(test.label.to_numpy()[ix], p[FROZEN_BASE][ix], float(train.label.mean()))
            plus = score_metrics(test.label.to_numpy()[ix], p[FROZEN_PLUS][ix], float(train.label.mean()))
            rows.append({"repositories": ";".join(subset), "n_repositories": size, "n": int(ix.sum()),
                         "positives": n_positive, "prevalence": n_positive/int(ix.sum()),
                         **{f"conventional_{m}": base[m] for m in METRICS},
                         **{f"composite_{m}": plus[m] for m in METRICS},
                         **{f"delta_{m}": plus[m]-base[m] for m in METRICS}})
    df = pd.DataFrame(rows)
    df.to_csv(out / "all_repository_subsets_min20positives.csv", index=False)
    summary = []
    for metric in ("roc_auc", "average_precision"):
        a = df[f"delta_{metric}"]
        summary.append({"metric": metric, "eligible_subsets": len(a), "minimum": a.min(),
                        "q025": a.quantile(.025), "q25": a.quantile(.25), "median": a.median(),
                        "q75": a.quantile(.75), "q975": a.quantile(.975), "maximum": a.max(),
                        "negative_subsets": int((a < 0).sum()), "zero_subsets": int((a == 0).sum()),
                        "positive_subsets": int((a > 0).sum())})
    pd.DataFrame(summary).to_csv(out / "selection_sensitivity_summary.csv", index=False)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "minimum_positives": 20, "notes": ["Historical archived models/splits are recomputed from saved scores; no refitting or overwriting.",
        "Subsets overlap extensively. Their empirical distribution is a finite sensitivity enumeration, not a sampling distribution or selection-adjusted confidence interval.",
        "AP also changes with subset prevalence. Counts and prevalence accompany every subset; all eligible subsets are retained.",
        "Historical versions can differ in observations and fitted models as well as repository composition."]})


def optional_checked_csv(path, digest, description):
    if path is None: return None
    if not digest or sha256(path) != digest: raise ValueError(f"A matching --{description}-sha256 is required")
    return pd.read_csv(path)


def fn_flip(frame, rng, rate, unit):
    y = frame.label.to_numpy().copy()
    positives = np.flatnonzero(y == 1)
    target = int(np.ceil(rate * len(positives)))
    if unit == "row": selected = rng.choice(positives, min(target, len(positives)), replace=False)
    else:
        selected = []
        positive_groups = list(frame.loc[frame.label.eq(1)].groupby(["repo", "file_path"], sort=True).groups.values())
        for j in rng.permutation(len(positive_groups)):
            selected.extend(positive_groups[j])
            if len(selected) >= target: break
        selected = np.asarray(selected, dtype=int)
    y[selected] = 0
    return y, len(selected), target


def fp_candidates(frame, candidates, split):
    if candidates is None: return np.array([], dtype=int)
    required = set(KEY + ["split", "fixing_commit", "verified_cochanged"])
    if not required.issubset(candidates): raise ValueError(f"Cochanged candidates require {sorted(required)}")
    selected = candidates.loc[candidates.split.eq(split) & candidates.verified_cochanged.astype(str).str.lower().isin(["true", "1"])]
    matched = frame.reset_index(names="row_index").merge(selected[KEY].drop_duplicates(), on=KEY, how="inner", validate="one_to_one")
    return matched.loc[matched.label.eq(0), "row_index"].to_numpy(dtype=int)


def task_a4(args, train, test, out):
    candidates = optional_checked_csv(args.cochanged_candidates, args.cochanged_sha256, "cochanged")
    q = float(train.label.mean())
    clean_predictions = {}
    for model, cols in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"])]:
        clean_predictions[model], _ = fit_predict(train, test, cols)
    metrics_frame(test, clean_predictions, q).to_csv(out / "clean_metrics.csv", index=False)
    band_rows(train, test, clean_predictions).to_csv(out / "clean_calibration_bands.csv", index=False)
    candidate_train, candidate_test = fp_candidates(train, candidates, "training"), fp_candidates(test, candidates, "holdout")
    rows = []
    scenarios = ["false_negatives_only"] + (["false_negatives_plus_cochanged_false_positives"] if candidates is not None else [])
    for rate in (.05, .10, .20):
        for unit in ("row", "file_block"):
            for draw in range(args.noise_replicates):
                rng = np.random.default_rng(np.random.SeedSequence([args.seed, 44, int(rate*100), int(unit == "file_block"), draw]))
                ytr, ntr, targettr = fn_flip(train, rng, rate, unit)
                yte, nte, targette = fn_flip(test, rng, rate, unit)
                for scenario in scenarios:
                    yt, yh = ytr.copy(), yte.copy()
                    fptr = fpte = 0
                    if scenario.endswith("false_positives"):
                        fptr, fpte = min(ntr, len(candidate_train)), min(nte, len(candidate_test))
                        yt[rng.choice(candidate_train, fptr, replace=False)] = 1
                        yh[rng.choice(candidate_test, fpte, replace=False)] = 1
                    for regime in ("evaluation_labels_only", "refit_noisy_training_and_evaluation"):
                        results = {}
                        for model, cols in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"])]:
                            p = clean_predictions[model] if regime == "evaluation_labels_only" else fit_predict(train, test, cols, y=yt)[0]
                            results[model] = {**score_metrics(yh, p, float(yt.mean())), **p2_high_low(train, test, p, yh)}
                        rows.append({"scenario": scenario, "unit": unit, "target_rate": rate, "draw": draw, "regime": regime,
                                     "training_fn_target": targettr, "training_fn_actual": ntr, "holdout_fn_target": targette,
                                     "holdout_fn_actual": nte, "training_fp_actual": fptr, "holdout_fp_actual": fpte,
                                     "training_fn_realized_rate": ntr/int(train.label.sum()),
                                     "holdout_fn_realized_rate": nte/int(test.label.sum()),
                                     "training_positive_labels_after": int(yt.sum()), "holdout_positive_labels_after": int(yh.sum()),
                                     **{f"{model}_{k}": value for model in results for k, value in results[model].items()},
                                     **{f"delta_{k}": results['composite'][k]-results['conventional'][k] for k in METRICS}})
            print(f"A4 rate={rate}, unit={unit}: {args.noise_replicates} repetitions", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "noise_replicates.csv", index=False)
    summary = []
    endpoints = ["delta_roc_auc", "delta_average_precision", "composite_high_observed_minus_predicted",
                 "composite_high_minus_low_signed_gap", "composite_high_minus_low_absolute_gap"]
    for keys, part in df.groupby(["scenario", "unit", "target_rate", "regime"]):
        for metric in endpoints:
            z = part[metric]
            summary.append(dict(zip(["scenario", "unit", "target_rate", "regime"], keys),
                                metric=metric, n_repetitions=len(z), q025=z.quantile(.025), median=z.median(),
                                q975=z.quantile(.975), fraction_above_zero=(z > 0).mean()))
    pd.DataFrame(summary).to_csv(out / "noise_summary.csv", index=False)
    pd.DataFrame(columns=KEY + ["split", "fixing_commit", "verified_cochanged"]).to_csv(out / "cochanged_candidates_REQUIRED_SCHEMA.csv", index=False)
    write_json(out / "status.json", {"status": "PARTIAL: false-negative sensitivity RUN; cochanged false-positive scenario NOT RUN" if candidates is None else "RUN",
        "analysis_class": ANALYSIS_CLASS, "noise_replicates": args.noise_replicates,
        "cochanged_source": str(args.cochanged_candidates) if candidates is not None else None,
        "cochanged_sha256": args.cochanged_sha256,
        "notes": ["Rounding is ceiling(rate * positives); with rare positives, the realized fraction can differ from target.",
                  "File-block deletion changes all positive snapshots of the same path and may overshoot the requested fraction. It approximates missed path mappings, not advisory-specific label removal.",
                  "The row scenario is exact after integer rounding but ignores repeated-file dependence; both are reported.",
                  "Missingness simulation does not estimate actual label-error rates. Surviving conclusions are conditional on these noise mechanisms.",
                  "No cochanged-file candidate pool is supplied. Ordinary negatives are not silently relabelled as verified cochanged files.",
                  "Intervals across noise repetitions describe the stipulated perturbation distribution, not population confidence intervals."]})


def task_a5(args, train, test, out):
    predictions, oof_rows, fold_rows, parameters = {}, [], [], []
    logo = LeaveOneGroupOut()
    for model_name, columns in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"])]:
        oof = np.full(len(train), np.nan)
        for fold, (itr, ite) in enumerate(logo.split(train, train.label, train.repo)):
            heldout_repo = ";".join(sorted(train.repo.iloc[ite].unique()))
            if set(train.repo.iloc[itr]) & set(train.repo.iloc[ite]): raise AssertionError("CV repository leakage")
            p, fitted = fit_predict(train.iloc[itr], train.iloc[ite], columns)
            oof[ite] = p
            fold_rows.append({"model": model_name, "fold": fold, "validation_repository": heldout_repo,
                              "training_n": len(itr), "training_positives": int(train.label.iloc[itr].sum()),
                              "validation_n": len(ite), "validation_positives": int(train.label.iloc[ite].sum()),
                              "iterations": int(fitted.named_steps["model"].n_iter_[0])})
        if not np.isfinite(oof).all(): raise AssertionError("Incomplete OOF scores")
        full, _ = fit_predict(train, test, columns)
        pclip = np.clip(oof, 1e-15, 1-1e-15)
        logits = np.log(pclip/(1-pclip)).reshape(-1, 1)
        platt = LogisticRegression(C=1e6, tol=1e-10, max_iter=5000, random_state=args.seed)
        platt.fit(logits, train.label)
        fclip = np.clip(full, 1e-15, 1-1e-15)
        iso = IsotonicRegression(out_of_bounds="clip").fit(oof, train.label)
        predictions[f"{model_name}_raw"] = full
        predictions[f"{model_name}_platt"] = platt.predict_proba(np.log(fclip/(1-fclip)).reshape(-1, 1))[:, 1]
        predictions[f"{model_name}_isotonic"] = iso.predict(full)
        oof_rows.append(train[KEY + ["label"]].assign(model=model_name, oof_score=oof))
        parameters.append({"model": model_name, "platt_intercept": float(platt.intercept_[0]),
                           "platt_logit_slope": float(platt.coef_[0, 0]), "platt_C": 1e6,
                           "isotonic_X_thresholds": iso.X_thresholds_.tolist(),
                           "isotonic_y_thresholds": iso.y_thresholds_.tolist()})
    q = float(train.label.mean())
    pd.concat(oof_rows, ignore_index=True).to_csv(out / "training_repository_oof_scores.csv", index=False)
    pd.DataFrame(fold_rows).to_csv(out / "training_cv_folds.csv", index=False)
    metrics_frame(test, predictions, q).to_csv(out / "metrics.csv", index=False)
    band_rows(train, test, predictions).to_csv(out / "all_observation_calibration_bands.csv", index=False)
    score_table = test[KEY + ["label", "composite_score"]].copy()
    for name, values in predictions.items(): score_table[name] = values
    score_table.to_csv(out / "holdout_scores.csv", index=False)
    contrasts = [(f"{model}_{method}", f"{model}_raw") for model in ("conventional", "composite") for method in ("platt", "isotonic")]
    ci, raw, names = paired_bootstrap(test, predictions, q, contrasts, args.bootstrap, args.seed + 55)
    ci.to_csv(out / "paired_recalibration_intervals.csv", index=False)
    np.savez_compressed(out / "bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    allocations = bands(train, test)
    _, codes = np.unique(test.repo, return_inverse=True)
    g = int(codes.max() + 1)
    rng = np.random.default_rng(args.seed + 56)
    weights = rng.multinomial(g, np.full(g, 1/g), size=args.bootstrap)[:, codes]
    br = []
    for definition, alloc in allocations.items():
        for band in sorted(set(alloc)):
            ix = alloc == band
            w = weights[:, ix]
            denominator = w.sum(axis=1)
            valid = denominator > 0
            for model, p in predictions.items():
                gap = w[valid] @ (test.label.to_numpy()[ix] - p[ix]) / denominator[valid]
                lo, hi = np.quantile(gap, [.025, .975])
                br.append({"definition": definition, "band": band, "model": model,
                           "observed_minus_predicted": float(np.mean(test.label.to_numpy()[ix] - p[ix])),
                           "ci_low": lo, "ci_high": hi, "n_bootstrap": args.bootstrap,
                           "n_valid": int(valid.sum()), "cluster": "repository"})
    pd.DataFrame(br).to_csv(out / "band_signed_gap_repository_intervals.csv", index=False)
    write_json(out / "calibrator_parameters.json", parameters)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "calibration_training": "leave-one-training-repository-out OOF probabilities, pooled training labels only",
        "notes": ["No holdout label is used for model fitting, calibrator fitting, knot placement or method selection.",
                  "Both recalibration methods are reported; no winner is selected from holdout results.",
                  "Training-repository calibration need not repair a different target prevalence or unobserved language shift.",
                  "Platt uses an intercept and slope on clipped log-odds with weak L2 regularization C=1e6; isotonic may create score ties.",
                  "Uncertainty is conditional on fitted calibrators and models. Repeated training-fit uncertainty is not included."]})


def task_a6(args, train, test, out):
    labels = optional_checked_csv(args.bugfix_panel, args.bugfix_sha256, "bugfix")
    if labels is None:
        pd.DataFrame(columns=["split"] + KEY + ["ordinary_bugfix_label", "window_complete", "coding_rule"] ).to_csv(
            out / "bugfix_panel_REQUIRED_SCHEMA.csv", index=False)
        write_json(out / "status.json", {"status": "NOT RUN", "analysis_class": ANALYSIS_CLASS,
            "reason": "Attached ordinary-bugfix audit contains selected matched controls, not complete forward-window event labels for the training and holdout panels.",
            "next_step": "Use task_a_prepare_labels.py with local Git repositories; blind-code all candidates and attest coverage, then map events and run this task with the resulting SHA-256.",
            "invalid_shortcut": "Do not code every file absent from the matched-control audit as an ordinary-bugfix negative."})
        return
    required = {"split", *KEY, "ordinary_bugfix_label", "window_complete", "coding_rule"}
    if not required.issubset(labels): raise ValueError(f"Bugfix panel requires {sorted(required)}")
    frames = []
    for split, frame in [("training", train), ("holdout", test)]:
        joined = frame.merge(labels.loc[labels.split.eq(split), KEY + ["ordinary_bugfix_label", "window_complete", "coding_rule"]],
                             on=KEY, how="left", validate="one_to_one")
        if joined.ordinary_bugfix_label.isna().any() or not joined.window_complete.astype(str).str.lower().isin(["true", "1"]).all():
            raise ValueError("Every panel observation needs a documented complete ordinary-bugfix window")
        if not set(joined.ordinary_bugfix_label.unique()).issubset({0, 1}): raise ValueError("Bugfix labels must be binary")
        joined["security_label"] = joined.label
        joined["label"] = joined.ordinary_bugfix_label.astype(int)
        frames.append(joined)
    tr, te = frames
    if tr.label.nunique() != 2 or te.label.nunique() != 2: raise ValueError("Both outcomes required in each split")
    predictions = {}
    for name, columns in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"]),
                           ("conventional_plus_omega", HISTORY + STRUCTURE + ["composite_score"])]:
        predictions[name], _ = fit_predict(tr, te, columns)
    q = float(tr.label.mean())
    metrics_frame(te, predictions, q).to_csv(out / "bugfix_metrics.csv", index=False)
    band_rows(tr, te, predictions).to_csv(out / "bugfix_calibration_bands.csv", index=False)
    ci, raw, names = paired_bootstrap(te, predictions, q,
        [("composite", "conventional"), ("conventional_plus_omega", "conventional")], args.bootstrap, args.seed + 66)
    ci.to_csv(out / "bugfix_paired_repository_intervals.csv", index=False)
    np.savez_compressed(out / "bugfix_bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "bugfix_panel_sha256": args.bugfix_sha256,
        "notes": ["Compare within-outcome increments, not raw AP values across outcomes with different prevalence.",
                  "A positive bugfix association weakens security specificity; failure to detect one does not establish specificity or equivalence.",
                  "The bugfix endpoint is the prospectively declared coding rule, not a guarantee of all latent maintenance defects."]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=PACKAGE / "inputs/blinded_package")
    parser.add_argument("--manifest", type=Path, default=PACKAGE / "inputs/source_sha256.json")
    parser.add_argument("--out", type=Path, default=PACKAGE / "results/task_a")
    parser.add_argument("--task", choices=["all", "a1", "a2", "a3", "a4", "a5", "a6"], default="all")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--placebo-replicates", type=int, default=499)
    parser.add_argument("--noise-replicates", type=int, default=100)
    parser.add_argument("--cochanged-candidates", type=Path)
    parser.add_argument("--cochanged-sha256")
    parser.add_argument("--bugfix-panel", type=Path)
    parser.add_argument("--bugfix-sha256")
    args = parser.parse_args()
    if min(args.bootstrap, args.placebo_replicates, args.noise_replicates) < 1:
        parser.error("Replication counts must be positive")
    args.out.mkdir(parents=True, exist_ok=True)
    checked = verify_inputs(args.source, args.manifest)
    global ScoreCache
    ScoreCache = import_archived_metrics(args.source)
    train, test = load_panel(args.source)
    pd.DataFrame(checked).to_csv(args.out / "verified_input_sha256.csv", index=False)
    functions = {"a1": task_a1, "a2": task_a2, "a3": task_a3, "a4": task_a4, "a5": task_a5, "a6": task_a6}
    for name in (list(functions) if args.task == "all" else [args.task]):
        out = args.out / name
        out.mkdir(parents=True, exist_ok=True)
        t0 = time.monotonic()
        print(f"Starting {name}; {ANALYSIS_CLASS}", flush=True)
        functions[name](args, train, test, out)
        receipt = {"task": name, "analysis_class": ANALYSIS_CLASS, "command": sys.argv,
                   "seed": args.seed, "bootstrap": args.bootstrap, "placebo_replicates": args.placebo_replicates,
                   "noise_replicates": args.noise_replicates, "python": platform.python_version(),
                   "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                   "source_manifest_sha256": sha256(args.manifest), "script_sha256": sha256(__file__),
                   "elapsed_seconds": time.monotonic()-t0,
                   "output_sha256": {p.name: sha256(p) for p in sorted(out.iterdir()) if p.is_file() and p.name != "run_receipt.json"}}
        write_json(out / "run_receipt.json", receipt)
        print(f"Completed {name} in {receipt['elapsed_seconds']:.1f} seconds", flush=True)


if __name__ == "__main__":
    main()
```


## code/task_a_checks.py

```python
#!/usr/bin/env python3
"""Independent numerical and design checks for Task A. Python >=3.11."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, log_loss
import task_a as a


def main():
    source = a.PACKAGE / "inputs/blinded_package"
    a.verify_inputs(source, a.PACKAGE / "inputs/source_sha256.json")
    a.ScoreCache = a.import_archived_metrics(source)
    train, test = a.load_panel(source)
    findings = []
    y = np.array([0, 1, 0, 1, 1, 0, 0, 1])
    p = np.array([.1, .2, .2, .9, .8, .8, .1, .9])
    w = np.array([2, 1, 0, 3, 1, 2, 1, 2])
    yy, pp = np.repeat(y, w), np.repeat(p, w)
    expected = [roc_auc_score(yy, pp), average_precision_score(yy, pp), brier_score_loss(yy, pp), log_loss(yy, pp)]
    actual = a.ScoreCache(y, p, .1).evaluate(w)[:4]
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
    findings.append({"check": "Archived weighted metrics agree with independent sklearn metrics on duplicated rows including score ties", "status": "PASS", "max_absolute_error": float(np.max(np.abs(actual-expected)))})
    knots = np.array([0, 1, 2, 3, 4], dtype=float)
    for x in (np.array([-3., -2., -1.]), np.array([5., 6., 7.])):
        z = a.rcs_basis(x, knots)
        np.testing.assert_allclose(z[2]-2*z[1]+z[0], 0, atol=1e-12)
    findings.append({"check": "Restricted cubic basis has linear lower and upper tails", "status": "PASS"})
    _, _, _, k1 = a.spline_design(train, test, True)
    perturbed = test.copy()
    for c in ("log_loc", "log_size_bytes", "log_age"): perturbed[c] = 100000
    _, _, _, k2 = a.spline_design(train, perturbed, True)
    assert k1 == k2
    findings.append({"check": "Replacing all holdout spline inputs cannot change training-derived knots or imputation", "status": "PASS"})
    shuffled = a.shuffled_feature(train, np.random.default_rng(99), True)
    strata = train.groupby("repo")["loc"].transform(lambda s: pd.qcut(s, 10, labels=False, duplicates="drop").fillna(0))
    for _, idx in train.groupby([train.repo, strata]).groups.items():
        np.testing.assert_equal(np.sort(shuffled[list(idx)]), np.sort(train.composite_score.iloc[list(idx)]))
    findings.append({"check": "Conditional placebo preserves every repository-LOC-decile omega multiset", "status": "PASS"})
    for unit in ("row", "file_block"):
        yy, count, target = a.fn_flip(test, np.random.default_rng(4), .10, unit)
        assert np.all(yy[test.label.eq(0)] == 0)
        assert count == int(test.label.sum()-yy.sum())
        assert count >= target
        if unit == "file_block":
            for _, group in test.loc[test.label.eq(1)].groupby(["repo", "file_path"]):
                assert len(set(yy[group.index])) == 1
    findings.append({"check": "FN perturbations leave existing negatives untouched; file-block mechanism jointly changes repeated positive snapshots", "status": "PASS"})
    versions = pd.read_csv(a.PACKAGE / "results/task_a/a3/holdout_versions.csv")
    error = []
    for _, row in versions.iterrows():
        tr, te = a.load_panel(source, row.version)
        pp = a.load_frozen(source, te, row.version)
        for metric, fun in [("roc_auc", roc_auc_score), ("average_precision", average_precision_score)]:
            delta = fun(te.label, pp[a.FROZEN_PLUS])-fun(te.label, pp[a.FROZEN_BASE])
            error.append(abs(delta-row[f"delta_{metric}"]))
    subsets = pd.read_csv(a.PACKAGE / "results/task_a/a3/all_repository_subsets_min20positives.csv")
    pp = a.load_frozen(source, test)
    for _, row in subsets.iterrows():
        mask = test.repo.isin(row.repositories.split(";"))
        assert int(test.label[mask].sum()) >= 20
        for metric, fun in [("roc_auc", roc_auc_score), ("average_precision", average_precision_score)]:
            delta = fun(test.label[mask], pp[a.FROZEN_PLUS][mask])-fun(test.label[mask], pp[a.FROZEN_BASE][mask])
            error.append(abs(delta-row[f"delta_{metric}"]))
    assert max(error) < 1e-12
    findings.append({"check": "Every historical-version and eligible-subset AUC/AP difference independently agrees with sklearn", "status": "PASS", "contrasts_checked": len(error), "max_absolute_error": max(error)})
    out = a.PACKAGE / "checks/task_a_checks.json"
    a.write_json(out, {"script": "code/task_a_checks.py", "script_sha256": a.sha256(__file__), "checks": findings})
    print(json.dumps(findings, indent=2))


if __name__ == "__main__": main()
```


## code/task_a_compare_outcomes.py

```python
#!/usr/bin/env python3
"""A6 paired comparison of opacity increments for security and ordinary bug fixes.

NOT RUN without a complete, reviewed ordinary-bugfix panel. This companion avoids
comparing raw AP across outcomes with different prevalence. Python >=3.11.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import task_a as a


def joined_labels(frame, supplied, split):
    columns = a.KEY + ["ordinary_bugfix_label", "window_complete", "coding_rule"]
    result = frame.merge(supplied.loc[supplied.split.eq(split), columns], on=a.KEY,
                         how="left", validate="one_to_one")
    if result.ordinary_bugfix_label.isna().any(): raise ValueError("Missing bugfix labels")
    if not result.window_complete.astype(str).str.lower().isin(["true", "1"]).all():
        raise ValueError("Incomplete bugfix ascertainment windows")
    if not set(result.ordinary_bugfix_label.unique()).issubset({0, 1}): raise ValueError("Nonbinary bugfix labels")
    return result


def standardized_ap(cache, weights, target_prevalence):
    y = cache.y
    observed = np.average(y, weights=weights)
    if not 0 < observed < 1: return np.nan
    reweight = np.where(y == 1, target_prevalence / observed,
                        (1-target_prevalence)/(1-observed))
    return cache.evaluate(weights * reweight)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=a.PACKAGE / "inputs/blinded_package")
    parser.add_argument("--manifest", type=Path, default=a.PACKAGE / "inputs/source_sha256.json")
    parser.add_argument("--bugfix-panel", type=Path, required=True)
    parser.add_argument("--bugfix-sha256", required=True)
    parser.add_argument("--out", type=Path, default=a.PACKAGE / "results/task_a/a6/comparative")
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=a.SEED + 67)
    args = parser.parse_args()
    a.verify_inputs(args.source, args.manifest)
    a.ScoreCache = a.import_archived_metrics(args.source)
    supplied = a.optional_checked_csv(args.bugfix_panel, args.bugfix_sha256, "bugfix")
    train, test = a.load_panel(args.source)
    tr, te = joined_labels(train, supplied, "training"), joined_labels(test, supplied, "holdout")
    args.out.mkdir(parents=True, exist_ok=True)
    target_prevalence = float(train.label.mean())
    caches, scores = {}, te[a.KEY].copy()
    for outcome, label in [("security", "label"), ("ordinary_bugfix", "ordinary_bugfix_label")]:
        ytr, yte = tr[label].to_numpy(), te[label].to_numpy()
        scores[outcome + "_label"] = yte
        if len(set(ytr)) != 2 or len(set(yte)) != 2: raise ValueError("Both classes required for each outcome and split")
        for model, cols in [("conventional", a.HISTORY + a.STRUCTURE),
                            ("composite_replacement", a.HISTORY + ["composite_score"]),
                            ("omega_additive", a.HISTORY + a.STRUCTURE + ["composite_score"])]:
            p, _ = a.fit_predict(tr, te, cols, y=ytr)
            key = outcome + "__" + model
            scores[key] = p
            caches[key] = a.ScoreCache(yte, p, ytr.mean())
    scores.to_csv(args.out / "paired_outcome_scores.csv", index=False)
    _, codes = np.unique(te.repo, return_inverse=True)
    g = int(codes.max()+1)
    rng = np.random.default_rng(args.seed)
    names = list(caches)
    metric_names = ["roc_auc", "average_precision", "ap_at_common_prevalence"]
    point = np.array([[*caches[k].evaluate()[:2], standardized_ap(caches[k], np.ones(len(te)), target_prevalence)] for k in names])
    draws = np.empty((args.bootstrap, len(names), len(metric_names)))
    for b in range(args.bootstrap):
        weights = rng.multinomial(g, np.full(g, 1/g))[codes]
        draws[b] = [[*caches[k].evaluate(weights)[:2], standardized_ap(caches[k], weights, target_prevalence)] for k in names]
    rows = []
    for comparator in ("composite_replacement", "omega_additive"):
        for j, metric in enumerate(metric_names):
            sc, sb = names.index("security__" + comparator), names.index("security__conventional")
            bc, bb = names.index("ordinary_bugfix__" + comparator), names.index("ordinary_bugfix__conventional")
            ds, db = point[sc, j]-point[sb, j], point[bc, j]-point[bb, j]
            empirical = (draws[:, bc, j]-draws[:, bb, j]) - (draws[:, sc, j]-draws[:, sb, j])
            valid = empirical[np.isfinite(empirical)]
            lo, hi = np.quantile(valid, [.025, .975]) if len(valid) else [np.nan, np.nan]
            rows.append({"comparator": comparator, "metric": metric, "security_increment": ds,
                         "ordinary_bugfix_increment": db, "bugfix_minus_security_increment": db-ds,
                         "ci_low": lo, "ci_high": hi, "n_valid": len(valid), "n_bootstrap": args.bootstrap,
                         "common_prevalence": target_prevalence if metric == "ap_at_common_prevalence" else np.nan})
    pd.DataFrame(rows).to_csv(args.out / "comparative_increment_contrasts.csv", index=False)
    np.savez_compressed(args.out / "paired_outcome_bootstrap_draws.npz", draws=draws, models=names, metrics=metric_names)
    a.write_json(args.out / "status.json", {"status": "RUN", "analysis_class": a.ANALYSIS_CLASS,
        "script_sha256": a.sha256(__file__), "input_bugfix_sha256": args.bugfix_sha256,
        "seed": args.seed, "bootstrap_draws": args.bootstrap,
        "common_prevalence_source": "original training security-label prevalence; fixed in all resamples",
        "interpretation": ["Positive increments for both outcomes weaken security specificity.",
                           "Intervals overlapping zero do not establish equal predictive effects. No equivalence margin has been retrospectively declared.",
                           "Common-prevalence AP is a standardized diagnostic, not either outcome's natural-population precision.",
                           "Models are fitted separately for the two outcomes; repository resampling is paired across outcomes."]})


if __name__ == "__main__": main()
```


## code/task_a_prepare_labels.py

```python
#!/usr/bin/env python3
"""Prepare missing A4/A6 label inputs from local Git clones; no network or commits.

Collection is NOT independent label validation. Ordinary-bugfix candidates must
be reviewed, blind to model scores, before a forward-window panel is emitted.
Only the selected explicit commit-message ascertainment rule is covered; no
claim of exhaustive latent bug coverage is made. Python >=3.11.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
import pandas as pd
import task_a as a

ELIGIBLE = {".c", ".h", ".cc", ".cpp", ".py", ".go"}
BUG = re.compile(r"\b(fix(?:es|ed|ing)?|bug|defect|crash|regression)\b", re.I)
SECURITY = re.compile(r"\b(CVE-\d{4}-|GHSA-|secur\w*|vulnerab\w*|exploit\w*)", re.I)
RULE = "nonmerge_commit_subject_bug_keyword_v1__known_security_and_security_subject_excluded__blind_manual_review"


def git(clone, *arguments):
    result = subprocess.run(["git", "-C", str(clone), *arguments], capture_output=True, text=True, check=True)
    return result.stdout


def paths_at_commit(clone, commit):
    return [p for p in git(clone, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", commit).split("\0")
            if Path(p).suffix.lower() in ELIGIBLE]


def checked_json(path, expected):
    if not expected or a.sha256(path) != expected: raise ValueError(f"SHA-256 mismatch: {path}")
    return json.loads(Path(path).read_text())


def source_inputs(args):
    a.verify_inputs(args.source, args.manifest)
    tr, te = a.load_panel(args.source)
    audit = pd.read_csv(args.source / "repository/data/processed/security_event_file_audit_curated.csv")
    clones = checked_json(args.clones, args.clones_sha256)
    for repo in sorted(set(tr.repo) | set(te.repo)):
        if repo not in clones or not Path(clones[repo]).is_dir():
            raise ValueError(f"A local complete clone is required for {repo}")
        if git(clones[repo], "rev-parse", "--is-shallow-repository").strip() != "false":
            raise ValueError(f"Shallow history is inadequate: {repo}")
    return tr, te, audit, clones


def collect_ordinary(args):
    tr, te, audit, clones = source_inputs(args)
    rows, coverage, provenance = [], [], []
    combined = pd.concat([tr.assign(split="training"), te.assign(split="holdout")], ignore_index=True)
    for repo, panel in combined.groupby("repo", sort=True):
        start = pd.to_datetime(panel.snapshot_date, utc=True).min()
        end = pd.to_datetime(panel.snapshot_date, utc=True).max() + pd.Timedelta(days=730)
        clone = clones[repo]
        known_security = set(audit.loc[audit.repo.eq(repo), "fixed_commit"].dropna().astype(str))
        # Ref traversal covers locally available refs. The author must attest the
        # cloned refs and the inspected history before declaring window coverage.
        log = git(clone, "log", "--all", "--no-merges", f"--since={start.isoformat()}",
                  f"--until={end.isoformat()}", "--format=%H%x09%cI%x09%s")
        scanned, candidates = 0, 0
        for line in log.splitlines():
            if not line: continue
            commit, date, subject = line.split("\t", 2)
            scanned += 1
            if commit in known_security or SECURITY.search(subject) or not BUG.search(subject): continue
            for path in paths_at_commit(clone, commit):
                rows.append({"repo": repo, "fixed_commit": commit, "event_date": date, "file_path": path,
                             "subject": subject, "coding_rule": RULE, "review_decision": "pending",
                             "review_blinded_to_model_scores": False, "reviewer": "", "evidence_notes": ""})
                candidates += 1
        coverage.append({"repo": repo, "window_from": start.isoformat(), "window_through": end.isoformat(),
                         "complete_commit_history": False, "all_candidates_reviewed": False,
                         "coding_rule": RULE, "scanned_nonmerge_commits": scanned, "candidate_file_events": candidates,
                         "author_attestation": "REQUIRED: refs/history coverage and blind candidate review"})
        provenance.append({"repo": repo, "head_commit": git(clone, "rev-parse", "HEAD").strip(),
                           "refs_sha256": hashlib.sha256(git(clone, "show-ref").encode()).hexdigest(),
                           "commit_catalog_sha256": hashlib.sha256(log.encode()).hexdigest()})
    columns = ["repo", "fixed_commit", "event_date", "file_path", "subject", "coding_rule", "review_decision",
               "review_blinded_to_model_scores", "reviewer", "evidence_notes"]
    pd.DataFrame(rows, columns=columns).drop_duplicates(["repo", "fixed_commit", "file_path"]).to_csv(args.out / "ordinary_candidates_FOR_BLIND_REVIEW.csv", index=False)
    pd.DataFrame(coverage).to_csv(args.out / "coverage_FOR_AUTHOR_ATTESTATION.csv", index=False)
    pd.DataFrame(provenance).to_csv(args.out / "git_collection_provenance.csv", index=False)
    a.write_json(args.out / "status.json", {"status": "CANDIDATES COLLECTED; NOT A LABELLED OUTCOME PANEL",
        "analysis_class": a.ANALYSIS_CLASS, "rule": RULE,
        "limitations": ["Only locally fetched refs and nonmerge commits are scanned.",
                        "Commit-subject screening misses fixes without these words and can misclassify security fixes.",
                        "The selected-control audit is used only to exclude known security commits, not to label all remaining files negative.",
                        "Manual review and explicit coverage attestation are required before mapping zeros."]})


def map_ordinary(args):
    a.verify_inputs(args.source, args.manifest)
    if not args.events or not args.coverage: raise ValueError("--events and --coverage required")
    events = a.optional_checked_csv(args.events, args.events_sha256, "events")
    coverage = a.optional_checked_csv(args.coverage, args.coverage_sha256, "coverage")
    required = {"repo", "fixed_commit", "event_date", "file_path", "coding_rule", "review_decision", "review_blinded_to_model_scores"}
    if not required.issubset(events): raise ValueError(f"Events require {sorted(required)}")
    if not set(events.review_decision).issubset({"accept", "reject"}):
        raise ValueError("Resolve every candidate; pending/unclear events preclude complete-window negatives")
    if not events.review_blinded_to_model_scores.astype(str).str.lower().isin(["true", "1"]).all():
        raise ValueError("All candidate reviews must be declared score-blinded")
    if not events.coding_rule.eq(RULE).all(): raise ValueError("Unregistered ordinary-bugfix rule")
    events["date"] = pd.to_datetime(events.event_date, utc=True, errors="raise")
    accepted = events.loc[events.review_decision.eq("accept")]
    tr, te = a.load_panel(args.source)
    outputs = []
    for split, panel in [("training", tr), ("holdout", te)]:
        result = panel[a.KEY].copy()
        result["split"] = split
        result["ordinary_bugfix_label"] = 0
        result["window_complete"] = True
        result["coding_rule"] = RULE
        snapshot_dates = pd.to_datetime(panel.snapshot_date, utc=True)
        for repo, indices in panel.groupby("repo").groups.items():
            row = coverage.loc[coverage.repo.eq(repo)]
            if len(row) != 1: raise ValueError(f"One coverage row required: {repo}")
            row = row.iloc[0]
            for flag in ("complete_commit_history", "all_candidates_reviewed"):
                if str(row[flag]).lower() not in ("true", "1"): raise ValueError(f"Unattested coverage: {repo}/{flag}")
            if row.coding_rule != RULE: raise ValueError("Coverage coding rule differs")
            first, last = pd.to_datetime(row.window_from, utc=True), pd.to_datetime(row.window_through, utc=True)
            if (snapshot_dates.loc[indices] < first).any() or ((snapshot_dates.loc[indices] + pd.Timedelta(days=730)) > last).any():
                raise ValueError(f"Incomplete outcome windows: {repo}")
            repo_events = accepted.loc[accepted.repo.eq(repo)]
            for index in indices:
                dates = repo_events.loc[repo_events.file_path.eq(panel.loc[index, "file_path"]), "date"]
                start = snapshot_dates.loc[index]
                result.loc[index, "ordinary_bugfix_label"] = int(((dates > start) & (dates <= start + pd.Timedelta(days=730))).any())
        outputs.append(result)
    pd.concat(outputs, ignore_index=True).to_csv(args.out / "ordinary_bugfix_panel.csv", index=False)
    a.write_json(args.out / "status.json", {"status": "PANEL MAPPED", "analysis_class": a.ANALYSIS_CLASS,
        "coding_rule": RULE, "events_sha256": args.events_sha256, "coverage_sha256": args.coverage_sha256,
        "panel_sha256": a.sha256(args.out / "ordinary_bugfix_panel.csv"),
        "notes": ["Zeros mean absence of an accepted event under the declared screening rule.",
                  "Renames are not reconstructed; commit date defines the ordinary-bugfix event date."]})


def collect_cochanged(args):
    tr, te, audit, clones = source_inputs(args)
    audit = audit.loc[audit.review_decision.eq("accept")].copy()
    audit["date"] = pd.to_datetime(audit.published_at, utc=True, errors="coerce")
    candidates, failures = [], []
    panels = {"training": tr, "holdout": te}
    for (repo, commit), events in audit.groupby(["repo", "fixed_commit"], sort=True):
        if repo not in clones: continue
        try:
            paths = paths_at_commit(clones[repo], str(commit))
            dates = events.date.dropna()
            if dates.empty: raise ValueError("No recorded security event date; do not silently substitute a new date")
            for split, panel in panels.items():
                ix = panel.repo.eq(repo) & panel.file_path.isin(paths) & panel.label.eq(0)
                for index in panel.index[ix]:
                    start = pd.to_datetime(panel.loc[index, "snapshot_date"], utc=True)
                    if ((dates > start) & (dates <= start + pd.Timedelta(days=730))).any():
                        candidates.append({**panel.loc[index, a.KEY].to_dict(), "split": split,
                                           "fixing_commit": commit, "verified_cochanged": True})
        except (subprocess.CalledProcessError, ValueError) as error:
            failures.append({"repo": repo, "commit": commit, "reason": str(error)})
    pd.DataFrame(candidates, columns=a.KEY + ["split", "fixing_commit", "verified_cochanged"]).drop_duplicates().to_csv(args.out / "cochanged_candidates.csv", index=False)
    pd.DataFrame(failures, columns=["repo", "commit", "reason"]).to_csv(args.out / "cochanged_collection_failures.csv", index=False)
    a.write_json(args.out / "status.json", {"status": "CANDIDATES COLLECTED" if not failures else "PARTIAL COLLECTION; inspect failures",
        "analysis_class": a.ANALYSIS_CLASS, "candidate_sha256": a.sha256(args.out / "cochanged_candidates.csv"),
        "notes": ["Git confirms cochange, not non-vulnerability. Adding a positive label here is a simulated observed-label false positive, not proof the true security state is negative.",
                  "Candidates require the recorded event date inside the existing forward window and an existing observed zero.",
                  "An empty pool is a valid result; the code never substitutes arbitrary negatives."]})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["ordinary-collect", "ordinary-map", "cochanged-collect"])
    p.add_argument("--source", type=Path, default=a.PACKAGE / "inputs/blinded_package")
    p.add_argument("--manifest", type=Path, default=a.PACKAGE / "inputs/source_sha256.json")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--clones", type=Path, help="JSON mapping panel repo IDs to local nonshallow clone paths")
    p.add_argument("--clones-sha256")
    p.add_argument("--events", type=Path)
    p.add_argument("--events-sha256")
    p.add_argument("--coverage", type=Path)
    p.add_argument("--coverage-sha256")
    args = p.parse_args()
    if args.command.endswith("collect") and args.clones is None: p.error("--clones and --clones-sha256 required")
    args.out.mkdir(parents=True, exist_ok=True)
    {"ordinary-collect": collect_ordinary, "ordinary-map": map_ordinary, "cochanged-collect": collect_cochanged}[args.command](args)
    a.write_json(args.out / "execution_provenance.json", {"script_sha256": a.sha256(__file__),
        "source_manifest_sha256": a.sha256(args.manifest), "command": args.command,
        "clones_spec_sha256": args.clones_sha256,
        "outputs": {f.name: a.sha256(f) for f in args.out.iterdir() if f.is_file() and f.name != "execution_provenance.json"}})


if __name__ == "__main__": main()
```


## code/task_a_report.py

````python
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
````


## code/task_b_power.py

```python
#!/usr/bin/env python3
"""Simulation planning for future CKU study: NOT confirmatory empirical evidence.

Python 3.11. All numerical results are written with run/input provenance.
Ranking simulations condition on exactly the planned positive count. Calibration
simulations use that count in expectation. They are separate DGPs, not multiple
endpoints on one imagined empirical dataset. Scores are frozen; development-fit
uncertainty, label errors and incomplete follow-up are NOT included. Therefore
these are conditional planning calculations, not a guarantee of study power.
"""
from __future__ import annotations

import os
for _k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ.setdefault(_k,"1")
import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.special import expit, logit
from scipy.stats import norm, t
import sklearn
import statsmodels
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT=Path(__file__).resolve().parents[1]
SEED=2026121207
EXPECTED_SOURCE_MANIFEST_SHA256="608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74"


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    def convert(x):
        if isinstance(x,dict): return {str(k):convert(v) for k,v in x.items()}
        if isinstance(x,(list,tuple)): return [convert(v) for v in x]
        if isinstance(x,np.ndarray): return convert(x.tolist())
        if isinstance(x,(np.integer,)): return int(x)
        if isinstance(x,(np.bool_,)): return bool(x)
        if isinstance(x,(float,np.floating)): return float(x) if np.isfinite(x) else None
        return x
    Path(path).write_text(json.dumps(convert(data),indent=2,sort_keys=True,allow_nan=False)+"\n")


def verify_inputs(source,manifest):
    if sha(manifest)!=EXPECTED_SOURCE_MANIFEST_SHA256: raise ValueError("Source manifest hash differs from the supplied v2 package")
    expected=json.loads(manifest.read_text())
    for rel,digest in expected.items():
        if sha(source/rel)!=digest: raise ValueError(f"Input changed: {rel}")


def empirical_inputs(source):
    p=source/"repository/data/results/e20_external_replication__expanded7_with_gitea__audited_v1/holdout_file_level_dataset.csv"
    df=pd.read_csv(p)
    label=next(c for c in ["label","y","security_event_label","vulnerable","is_positive"] if c in df.columns)
    counts=df.groupby("repo").size()
    return {"analysis_class":"b: simulation-based design planning only; no new confirmatory outcomes", "source_file":str(p.relative_to(source)),"source_sha256":sha(p),"observations":len(df),"positives":int(df[label].sum()),"prevalence":float(df[label].mean()),"repository_count":len(counts),"repository_size_cv":float(counts.std(ddof=1)/counts.mean()),"label_column":label,"note":"Existing data inform design prevalence/imbalance only; simulations are not findings about CKU."}


def wilson(success,n,alpha=.05):
    if not n:return np.nan,np.nan
    z=norm.ppf(1-alpha/2);p=success/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d;h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return c-h,c+h


def rank_metrics_and_jackknife(y,score,g,groups):
    """AUC/AP plus delete-one-repository estimates, optimized for continuous scores.

    Simulation scores have continuous errors. If exact ties occur, use sklearn
    for the affected dataset instead of relying on rank tie-breaking.
    """
    order=np.argsort(-score,kind="stable");ys=y[order].astype(float);gs=g[order]
    n=len(ys);P=ys.sum();N=n-P
    if not (P>0 and N>0): return np.array([np.nan,np.nan]),np.full((groups,2),np.nan)
    if len(np.unique(score))!=n:
        full=np.array([roc_auc_score(y,score),average_precision_score(y,score)])
        jk=[]
        for j in range(groups):
            keep=g!=j
            jk.append([roc_auc_score(y[keep],score[keep]),average_precision_score(y[keep],score[keep])] if len(np.unique(y[keep]))==2 else [np.nan,np.nan])
        return full,np.asarray(jk)
    cp=np.cumsum(ys);ranks=np.arange(1,n+1,dtype=float);cn=ranks-cp
    full=np.array([1-np.dot(ys,cn)/(P*N),np.dot(ys,cp/ranks)/P])
    jk=np.empty((groups,2))
    for j in range(groups):
        remove=gs==j;yr=ys*remove;pr=yr.sum();nr=remove.sum()-pr
        if P-pr<=0 or N-nr<=0:jk[j]=np.nan;continue
        cpr=cp-np.cumsum(yr);remaining_ranks=ranks-np.cumsum(remove);cnr=remaining_ranks-cpr
        yr_kept=ys*(~remove)
        precision=np.divide(cpr,remaining_ranks,out=np.zeros(n),where=remaining_ranks>0)
        jk[j]=[1-np.dot(yr_kept,cnr)/((P-pr)*(N-nr)),np.dot(yr_kept,precision)/(P-pr)]
    return full,jk


def rank_rep(seed,G,P,auc_gain,repo_sd,prevalence,size_cv):
    rng=np.random.default_rng(seed);n=max(P+G,round(P/prevalence))
    spread=np.sqrt(np.log1p(size_cv**2));weights=rng.lognormal(0,spread,G);weights/=weights.sum()
    # Positive incidence may differ by repository, independently of scores.
    posw=weights*np.exp(rng.normal(0,.6,G));posw/=posw.sum()
    pc=rng.multinomial(P,posw);nc=rng.multinomial(n-P-G,weights)+1
    g=np.repeat(np.arange(G),pc+nc)
    y=np.concatenate([np.r_[np.ones(a),np.zeros(b)] for a,b in zip(pc,nc)]).astype(int)
    u=rng.normal(0,repo_sd,G)
    # Marginal variance is 1+repo_sd^2 in either class. The target AUC is an
    # unclustered population planning value; actual simulated effects are saved.
    mu0=np.sqrt(2*(1+repo_sd**2))*norm.ppf(.83)
    mu1=np.sqrt(2*(1+repo_sd**2))*norm.ppf(.83+auc_gain)
    e0=rng.normal(size=n);e1=.95*e0+np.sqrt(1-.95**2)*rng.normal(size=n)
    s0=mu0*y+u[g]+e0;s1=mu1*y+u[g]+e1
    m0,j0=rank_metrics_and_jackknife(y,s0,g,G);m1,j1=rank_metrics_and_jackknife(y,s1,g,G)
    d=m1-m0;jd=j1-j0;valid=np.isfinite(jd).all()
    se=np.sqrt((G-1)/G*np.sum((jd-jd.mean(axis=0))**2,axis=0)) if valid else np.full(2,np.nan)
    crit=t.ppf(.975,G-1);lo=d-crit*se;hi=d+crit*se
    pval=2*t.sf(np.abs(np.divide(d,se,out=np.full(2,np.inf),where=se>0)),G-1)
    return {"repositories":G,"planned_positives":P,"rows":n,"realized_positives":int(y.sum()),"target_auc_gain":auc_gain,"repository_score_sd":repo_sd,"positive_repositories":int((pc>0).sum()),"valid":bool(valid),"auc_baseline":m0[0],"auc_plus":m1[0],"auc_difference":d[0],"auc_se":se[0],"auc_ci_low":lo[0],"auc_ci_high":hi[0],"auc_p":pval[0],"auc_reject_two_sided":bool(pval[0]<.05) if valid else False,"auc_detect_benefit":bool(lo[0]>0) if valid else False,"ap_baseline":m0[1],"ap_plus":m1[1],"ap_difference":d[1],"ap_se":se[1],"ap_ci_low":lo[1],"ap_ci_high":hi[1],"ap_p":pval[1],"ap_reject_two_sided":bool(pval[1]<.05) if valid else False,"ap_detect_benefit":bool(lo[1]>0) if valid else False}


def calibrate_intercept(eta,prevalence):
    # Newton's method with bounded steps is fast for the rare-event panels.
    guess=logit(prevalence)-float(np.mean(eta))-.5*float(np.var(eta))
    for _ in range(25):
        p=expit(eta+guess);error=float(p.mean()-prevalence)
        if abs(error)<1e-12:return guess
        derivative=float(np.mean(p*(1-p)))
        if derivative<=0:break
        guess-=np.clip(error/derivative,-2.,2.)
    # Monotone fallback covers extreme user-supplied scenarios.
    low,high=-25.,10.
    for _ in range(45):
        mid=(low+high)/2
        if expit(eta+mid).mean()>prevalence:high=mid
        else:low=mid
    return (low+high)/2


def residual_projection(X,residual,g):
    """CR1 covariance with t(G-1); equations checked against statsmodels."""
    n,k=X.shape;G=len(np.unique(g));xx=np.linalg.inv(X.T@X);coef=xx@(X.T@residual);e=residual-X@coef
    meat=np.zeros((k,k))
    for group in range(G):
        z=X[g==group].T@e[g==group];meat+=np.outer(z,z)
    cov=xx@meat@xx*(G/(G-1))*((n-1)/(n-k));se=np.sqrt(np.diag(cov));crit=t.ppf(.975,G-1)
    return coef,se,coef-crit*se,coef+crit*se,cov


def calibration_rep(seed,G,P,beta,repo_sd,prevalence,size_cv,mode):
    rng=np.random.default_rng(seed);n=max(G*10,round(P/prevalence));spread=np.sqrt(np.log1p(size_cv**2))
    weights=rng.lognormal(0,spread,G);weights/=weights.sum();counts=rng.multinomial(n-G,weights)+1
    g=np.repeat(np.arange(G),counts);language=(g%3)
    x=rng.normal(size=n)
    r=np.sqrt(.2)*rng.normal(size=G)[g]+np.sqrt(.8)*rng.normal(size=n)
    c=.3*r+np.sqrt(.91)*rng.normal(size=n)
    u=rng.normal(0,repo_sd,G);u-=np.average(u,weights=counts)
    eta=.9*x+.1*(language==1)-.1*(language==2)
    eta0=eta+u[g] if mode=="oracle_repository_intercept" else eta
    a0=calibrate_intercept(eta0,prevalence);a1=calibrate_intercept(eta+u[g]+beta*r,prevalence)
    p0=expit(a0+eta0);truth=expit(a1+eta+u[g]+beta*r);y=rng.binomial(1,truth)
    X=np.column_stack([np.ones(n),r,c,language==1,language==2])
    co,se,lo,hi,cov=residual_projection(X,y-p0,g)
    truthco=np.linalg.lstsq(X,truth-p0,rcond=None)[0]
    se_diff=np.sqrt(max(0,cov[1,1]+cov[2,2]-2*cov[1,2]));crit=t.ppf(.975,G-1)
    diff=co[1]-co[2]
    return {"repositories":G,"planned_positives":P,"rows":n,"realized_positives":int(y.sum()),"resistance_logit_beta":beta,"repository_logit_sd":repo_sd,"calibration_mode":mode,"true_finite_panel_calibration_slope":truthco[1],"true_calibration_slope":truthco[1],"estimated_calibration_slope":co[1],"calibration_se":se[1],"calibration_ci_low":lo[1],"calibration_ci_high":hi[1],"calibration_reject_two_sided":bool(lo[1]>0 or hi[1]<0),"calibration_detect_positive":bool(lo[1]>0),"calibration_primary_gate":bool(lo[1]>.002),"point_threshold_plus_direction":bool(lo[1]>0 and co[1]>=.002),"compression_slope":co[2],"compression_ci_low":lo[2],"compression_ci_high":hi[2],"compression_equivalent_within_001":bool(lo[2]>-.001 and hi[2]<.001),"resistance_minus_compression":diff,"contrast_ci_low":diff-crit*se_diff,"contrast_ci_high":diff+crit*se_diff,"specificity_gate":bool(lo[1]>.002 and diff-crit*se_diff>0 and lo[2]>-.001 and hi[2]<.001),"valid":True}


def numerical_checks(output):
    rng=np.random.default_rng(SEED);n=713;g=rng.integers(0,7,n);y=rng.binomial(1,.08,n);s=rng.normal(size=n)
    full,jk=rank_metrics_and_jackknife(y,s,g,7)
    differences=[abs(full[0]-roc_auc_score(y,s)),abs(full[1]-average_precision_score(y,s))]
    for group in range(7):
        keep=g!=group;differences.extend([abs(jk[group,0]-roc_auc_score(y[keep],s[keep])),abs(jk[group,1]-average_precision_score(y[keep],s[keep]))])
    X=np.c_[np.ones(n),rng.normal(size=(n,4))];e=rng.normal(size=n);coef,se,*_=residual_projection(X,e,g)
    fit=sm.OLS(e,X).fit(cov_type="cluster",cov_kwds={"groups":g,"use_correction":True},use_t=True)
    check={"ranking_max_absolute_difference_from_sklearn":max(differences),"projection_coefficient_max_difference_from_statsmodels":float(np.max(np.abs(coef-fit.params))),"cr1_se_max_difference_from_statsmodels":float(np.max(np.abs(se-fit.bse)))}
    if max(check.values())>1e-10:raise RuntimeError(check)
    write_json(output/"numerical_checks.json",check)


def summarize_power(frame,kind):
    if kind=="ranking":
        keys=["repositories","planned_positives","target_auc_gain","repository_score_sd"]
        endpoints=[("auc","auc_difference","auc_reject_two_sided","auc_detect_benefit"),("ap","ap_difference","ap_reject_two_sided","ap_detect_benefit")]
    else:
        keys=["repositories","planned_positives","resistance_logit_beta","repository_logit_sd","calibration_mode"]
        endpoints=[("calibration","estimated_calibration_slope","calibration_reject_two_sided","calibration_detect_positive"),("primary_gate","estimated_calibration_slope","calibration_primary_gate","calibration_primary_gate"),("specificity_gate","estimated_calibration_slope","specificity_gate","specificity_gate")]
    rows=[]
    for values,group in frame.groupby(keys,dropna=False):
        base=dict(zip(keys,values));valid=group[group.valid];m=len(valid)
        for endpoint,effect,reject,benefit in endpoints:
            count=int(valid[reject].sum());benefitcount=int(valid[benefit].sum());low,high=wilson(count,m);blo,bhi=wilson(benefitcount,m)
            null=(base.get("target_auc_gain",base.get("resistance_logit_beta"))==0)
            rows.append({**base,"endpoint":endpoint,"simulations":len(group),"valid_simulations":m,"mean_effect":float(valid[effect].mean()),"mean_true_calibration_slope":float(valid.true_calibration_slope.mean()) if kind=="calibration" else np.nan,"rejection_probability":count/m if m else np.nan,"rejection_mc_ci_low":low,"rejection_mc_ci_high":high,"positive_detection_probability":benefitcount/m if m else np.nan,"positive_detection_mc_ci_low":blo,"positive_detection_mc_ci_high":bhi,"is_null_scenario":null,"nominal_size_warning":bool(null and low>.05),"mean_realized_positives":float(valid.realized_positives.mean())})
    return pd.DataFrame(rows)


def power(args, empirical):
    ranking=[];calibration=[];start=time.monotonic();counter=0
    for G in args.repositories:
        for P in args.positives:
            for sd in args.cluster_sd:
                for effect in args.auc_gains:
                    for rep in range(args.simulations):
                        seed=np.random.SeedSequence([SEED,1,G,P,round(sd*1000),round(effect*10000),rep])
                        row=rank_rep(seed,G,P,effect,sd,empirical["prevalence"],empirical["repository_size_cv"]);row["replicate"]=rep;ranking.append(row)
                    counter+=1;print(f"ranking scenario {counter}: G={G} P={P} gain={effect} sd={sd}",flush=True)
                # Checkpoint after each repository/positive/heterogeneity block.
                pd.DataFrame(ranking).to_csv(args.output/"ranking_power_replicates.csv",index=False)
                for mode in args.calibration_modes:
                    for beta in args.calibration_betas:
                        for rep in range(args.simulations):
                            seed=np.random.SeedSequence([SEED,2,G,P,round(sd*1000),round(beta*1000),rep])
                            row=calibration_rep(seed,G,P,beta,sd,empirical["prevalence"],empirical["repository_size_cv"],mode);row["replicate"]=rep;calibration.append(row)
                        print(f"calibration: G={G} P={P} beta={beta} sd={sd} mode={mode}",flush=True)
                pd.DataFrame(calibration).to_csv(args.output/"calibration_power_replicates.csv",index=False)
    r=pd.DataFrame(ranking);c=pd.DataFrame(calibration)
    summarize_power(r,"ranking").to_csv(args.output/"ranking_power_summary.csv",index=False)
    summarize_power(c,"calibration").to_csv(args.output/"calibration_power_summary.csv",index=False)
    return {"ranking_replicates":len(r),"calibration_replicates":len(c),"elapsed_seconds":time.monotonic()-start}


def kappa_from_counts(counts):
    counts=np.asarray(counts,float);n=counts.sum(axis=-1);p=np.divide(counts,n[...,None],out=np.zeros_like(counts),where=n[...,None]>0)
    po=p[...,0]+p[...,3];pa=p[...,2]+p[...,3];pb=p[...,1]+p[...,3];pe=pa*pb+(1-pa)*(1-pb)
    return np.divide(po-pe,1-pe,out=np.full_like(po,np.nan),where=(1-pe)>1e-12)


def kappa(args):
    rows=[];start=time.monotonic();G=20;sen=.90;spe=.98;concentration=8.
    for n in args.kappa_sizes:
        for prevalence in [.05,.20,.50]:
            # Joint binary ratings under conditional independence given truth.
            joint=np.array([(1-prevalence)*spe**2+prevalence*(1-sen)**2,(1-prevalence)*spe*(1-spe)+prevalence*(1-sen)*sen,(1-prevalence)*(1-spe)*spe+prevalence*sen*(1-sen),(1-prevalence)*(1-spe)**2+prevalence*sen**2])
            true=float(kappa_from_counts(joint))
            for rep in range(args.simulations):
                rng=np.random.default_rng(np.random.SeedSequence([SEED,3,n,int(prevalence*100),rep]));group=np.arange(n)%G
                cluster_p=rng.beta(prevalence*concentration,(1-prevalence)*concentration,G)
                truth=rng.random(n)<cluster_p[group]
                a=rng.random(n)<np.where(truth,sen,1-spe);b=rng.random(n)<np.where(truth,sen,1-spe)
                counts=np.zeros((G,4),int);np.add.at(counts,(group,2*a.astype(int)+b.astype(int)),1)
                point=float(kappa_from_counts(counts.sum(axis=0)))
                # Retain ordinary percentile intervals and evaluate a studentized
                # cluster bootstrap as an explicit sensitivity, never hide poor coverage.
                selected=rng.integers(0,G,size=(args.kappa_bootstrap,G))
                sampled=counts[selected];total=sampled.sum(axis=1)
                boot=kappa_from_counts(total);valid=boot[np.isfinite(boot)]
                plo,phi=np.quantile(valid,[.025,.975]) if len(valid) else [np.nan,np.nan]
                jack=kappa_from_counts(counts.sum(axis=0)-counts)
                se=np.sqrt((G-1)/G*np.sum((jack-np.mean(jack))**2))
                boot_jack=kappa_from_counts(total[:,None,:]-sampled)
                boot_se=np.sqrt((G-1)/G*np.sum((boot_jack-np.mean(boot_jack,axis=1)[:,None])**2,axis=1))
                student=np.divide(boot-point,boot_se,out=np.full_like(boot,np.nan),where=boot_se>1e-12)
                student=student[np.isfinite(student)]
                qlo,qhi=np.quantile(student,[.025,.975]) if len(student) else [np.nan,np.nan]
                valid_ci=bool(np.isfinite([point,se,qlo,qhi]).all() and se>0 and len(student)>=.9*args.kappa_bootstrap)
                low=max(-1.,point-qhi*se) if valid_ci else np.nan
                high=min(1.,point-qlo*se) if valid_ci else np.nan
                rows.append({"sample_size":n,"repositories":G,"latent_acceptance_prevalence":prevalence,"rater_sensitivity_assumed":sen,"rater_specificity_assumed":spe,"cluster_beta_concentration":concentration,"population_kappa_assumed_dgp":true,"replicate":rep,"kappa":point,"ci_method":"studentized_repository_bootstrap","ci_valid":valid_ci,"ci_low":low,"ci_high":high,"ci_halfwidth":(high-low)/2,"covers_population_kappa":low<=true<=high,"halfwidth_at_most_010":(high-low)/2<=.10,"bootstrap_valid":len(student),"percentile_ci_low":plo,"percentile_ci_high":phi,"percentile_ci_halfwidth":(phi-plo)/2,"percentile_covers":plo<=true<=phi})
            print(f"kappa n={n} prevalence={prevalence}",flush=True)
    df=pd.DataFrame(rows);df.to_csv(args.output/"kappa_replicates.csv",index=False);summary=[]
    for key,d in df.groupby(["sample_size","latent_acceptance_prevalence"]):
        m=len(d);success=int(d.halfwidth_at_most_010.sum());lo,hi=wilson(success,m)
        cov=int(d.covers_population_kappa.sum());clo,chi=wilson(cov,m)
        summary.append({"sample_size":key[0],"latent_acceptance_prevalence":key[1],"repositories":G,"simulations":m,"valid_ci_simulations":int(d.ci_valid.sum()),"ci_failure_fraction":float((~d.ci_valid).mean()),"population_kappa_assumed_dgp":float(d.population_kappa_assumed_dgp.iloc[0]),"mean_kappa":float(d.kappa.mean()),"ci_method":"studentized_repository_bootstrap","median_ci_halfwidth":float(d.ci_halfwidth.median()),"p90_ci_halfwidth":float(d.ci_halfwidth.quantile(.9)),"probability_halfwidth_at_most_010":success/m,"precision_probability_mc_low":lo,"precision_probability_mc_high":hi,"coverage":float(d.covers_population_kappa.mean()),"coverage_mc_low":clo,"coverage_mc_high":chi,"coverage_warning":bool(chi<.95),"percentile_median_halfwidth":float(d.percentile_ci_halfwidth.median()),"percentile_coverage":float(d.percentile_covers.mean())})
    pd.DataFrame(summary).to_csv(args.output/"kappa_summary.csv",index=False)
    return {"kappa_replicates":len(df),"elapsed_seconds":time.monotonic()-start}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT/"inputs/blinded_package")
    parser.add_argument("--manifest",type=Path,default=ROOT/"inputs/source_sha256.json")
    parser.add_argument("--output",type=Path,default=ROOT/"results/task_b_power")
    parser.add_argument("--mode",choices=["power","kappa","all","check"],default="all")
    parser.add_argument("--simulations",type=int,default=1000)
    parser.add_argument("--repositories",type=int,nargs="+",default=[7,10,15,20])
    parser.add_argument("--positives",type=int,nargs="+",default=[50,100,200])
    parser.add_argument("--cluster-sd",type=float,nargs="+",default=[0.,.4])
    parser.add_argument("--auc-gains",type=float,nargs="+",default=[0.,.02,.05])
    parser.add_argument("--calibration-betas",type=float,nargs="+",default=[0.,.4,1.])
    parser.add_argument("--calibration-modes",nargs="+",choices=["unmodelled_repository_intercept","oracle_repository_intercept"],default=["unmodelled_repository_intercept"])
    parser.add_argument("--kappa-sizes",type=int,nargs="+",default=[200,400,800,1200])
    parser.add_argument("--kappa-bootstrap",type=int,default=999)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    verify_inputs(args.source,args.manifest);empirical=empirical_inputs(args.source)
    write_json(args.output/"empirical_design_inputs.json",empirical);numerical_checks(args.output)
    result={"status":"RUN: conditional SIMULATION PLANNING, not empirical CKU confirmation","analysis_class":empirical["analysis_class"],"seed":SEED,"command":sys.argv,"python":platform.python_version(),"versions":{x.__name__:x.__version__ for x in [np,pd,scipy,sklearn,statsmodels]},"input_manifest_sha256":sha(args.manifest),"script_sha256":sha(__file__),"arguments":{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},"inference":"Paired delete-one-repository jackknife t(G-1) for AUC/AP. CR1 t(G-1) for calibration slope. Studentized repository bootstrap for kappa, with percentile sensitivity retained. Fixed scores, not full training-pipeline simulations.","limitations":["Simulated future design; not confirmatory observations.","Only listed DGPs, cluster sizes, score correlations and error mechanisms are assessed.","Two ranking endpoints are not multiplicity adjusted in power tables; these are marginal power upper bounds for a multiple-endpoint claim.","The approximate specificity gate uses individual 95% intervals, not the registered Holm/TOST family. It is not exact power for the preregistered compound claim.","Actual analysis-resistance measurements, applicability and label ascertainment remain unknown.","Resistance has assumed within-repository correlation 0.2. The default p0 omits the repository intercept; the optional oracle mode includes it. Exact residualization is still a favorable assumption.","In the omitted-intercept mode, true_calibration_slope is the finite-panel projection and need not equal zero in every null replicate; the population DGP has beta=0 and independent repository effects/resistance means.","No study sample-size guarantee follows from these conditional simulations."]}
    if args.mode in {"power","all"}:result["power"]=power(args,empirical)
    if args.mode in {"kappa","all"}:result["kappa"]=kappa(args)
    write_json(args.output/f"run_manifest_{args.mode}.json",result)
    print(json.dumps({"mode":args.mode,"status":result["status"],"output":str(args.output)},indent=2),flush=True)


if __name__=="__main__": main()
```


## code/task_b_selection.py

```python
#!/usr/bin/env python3
"""Outcome-blind candidate selection for a FUTURE confirmatory study.

This program reads repository metadata, never advisory/event records or labels.
It freezes a candidate list by hash. It does NOT register a study or make a git
commit. The author must review/build-check, preregister and commit before labels.
Python 3.11; standard library only. Offline reruns use saved API responses.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SOURCE_MANIFEST_SHA256 = "608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74"
CONFIG = {
    "analysis_class": "b: design preparation only; NOT PREREGISTERED; no confirmatory outcome analysis",
    "protocol_date": "2026-12-12",
    "candidate_index": "First 100 GitHub public repository search results per language, ordered by stars descending; exact responses cached",
    "languages": ["C", "Python", "Go"],
    "min_stars": 100,
    "min_size_kib": 100,
    "max_size_kib": 200000,
    "created_on_or_before": "2024-12-12",
    "pushed_on_or_after": "2025-12-12",
    "holdout_quotas": {"C": 7, "Python": 7, "Go": 6},
    "development_quotas": {"C": 7, "Python": 7, "Go": 6},
    "reserve_per_language": 2,
    "ranking_salt": "CKU-future-analysis-resistance-2026-12-12-v1",
    "exclude_topics": ["awesome", "awesome-list", "tutorial", "tutorials", "interview", "interview-questions", "cheatsheet", "book", "books"],
    "exclude_metadata_text_patterns": ["\\b(?:curated|comprehensive|collective) (?:list|collection)\\b", "\\blist of .*apis\\b", "\\blearn[- ](?:regex|regular expressions)\\b", "\\btutorials?\\b", "\\binterview (?:questions|preparation)\\b"],
    "advisory_source_eligibility": "Public GitHub repositories with an accessible public metadata API and a repository-addressable GHSA channel. OSV may supplement ecosystem records after freeze. No minimum observed advisory count.",
    "coverage_limitation": "This checks source eligibility, not completeness or existence of matching advisories. Actual coverage audit occurs after author freeze; no outcome-count-based replacement is permitted.",
    "selection_status": "CANDIDATE FREEZE ONLY: author build eligibility checks, dated commit and OSF registration pending",
    "reserve_rule": "Replace only for predefined technical ineligibility before outcome collection, in hash rank order within language; preserve exclusion log. Never replace for low positive counts.",
}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def verify_source(source: Path, manifest: Path) -> None:
    if sha(manifest) != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise ValueError("The source manifest differs from the attached v2 package manifest")
    expected = json.loads(manifest.read_text())
    bad = [name for name, digest in expected.items() if not (source/name).is_file() or sha(source/name) != digest]
    if bad:
        raise ValueError(f"Source SHA-256 verification failed: {bad[:8]}")


def historical_exclusions(source: Path) -> tuple[set[str], list[dict]]:
    """Over-inclusive exclusions from ALL retained result/source/config files.

    Names alone are also excluded to catch owner renames and short repo labels.
    Exclusion is conservative; these are not claimed to be all previously scored.
    """
    names: set[str] = set()
    evidence: list[dict] = []
    repo_fields = {"repo", "repository", "repo_name", "repository_name", "full_name", "repo_full_name", "project", "repo_url", "repository_url", "url", "clone_url", "html_url"}

    def add(value, rel, field):
        if not isinstance(value, str):
            return
        v = value.strip().rstrip("/")
        match = re.search(r"github\.com[/:]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", v)
        if match:
            v = match.group(1).removesuffix(".git")
        elif "/" in v and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", v):
            return
        elif not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?", v):
            return
        if v.lower() in {"nan", "none", "unknown", "null", "repo", "repository"}:
            return
        for token in (v.lower(), v.lower().rsplit("/", 1)[-1]):
            names.add(token)
        evidence.append({"repository_token": v.lower(), "source_file": rel, "field": field})

    def walk(obj, rel, field=""):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key.lower() in repo_fields:
                    add(value, rel, key)
                walk(value, rel, key)
        elif isinstance(obj, list):
            for value in obj:
                walk(value, rel, field)

    for path in sorted((source/"repository").rglob("*")):
        if not path.is_file() or path.suffix not in {".csv", ".json", ".yaml", ".yml", ".py", ".md"}:
            continue
        rel = str(path.relative_to(source))
        if path.suffix == ".csv":
            with path.open(newline="", errors="replace") as stream:
                for row in csv.DictReader(stream):
                    for field in repo_fields.intersection(row):
                        add(row[field], rel, field)
        elif path.suffix == ".json":
            try:
                walk(json.loads(path.read_text()), rel)
            except (ValueError, UnicodeError):
                continue
        text = path.read_text(errors="replace")
        for m in re.finditer(r"https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", text):
            add(m.group(), rel, "github_url")
    unique = {(row["repository_token"],row["source_file"],row["field"]): row for row in evidence}
    return names, list(unique.values())


def csv_write(path: Path, rows: list[dict], fields: list[str] | None = None):
    fields = fields or (list(rows[0]) if rows else ["status"])
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def api_metadata(language: str, cache: Path, fetch: bool) -> dict:
    path = cache/f"github_search_{language.lower()}.json"
    query = (f"language:{language} stars:>={CONFIG['min_stars']} "
             f"size:{CONFIG['min_size_kib']}..{CONFIG['max_size_kib']} "
             f"created:<={CONFIG['created_on_or_before']} "
             f"pushed:>={CONFIG['pushed_on_or_after']} fork:false archived:false")
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({"q":query,"sort":"stars","order":"desc","per_page":100,"page":1})
    receipt_path=cache/f"github_search_{language.lower()}_receipt.json"
    if fetch:
        request = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json", "User-Agent":"CKU-metadata-selection/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            raw = response.read()
        obj = json.loads(raw)
        if obj.get("incomplete_results"):
            raise RuntimeError(f"Incomplete repository search for {language}; do not silently select")
        path.write_bytes(raw)
        write_json(receipt_path, {"url":url,"retrieved_at_utc":datetime.now(timezone.utc).isoformat(),"sha256":sha(path),"reads_outcomes":False})
    if not path.exists():
        raise FileNotFoundError(f"Missing cached metadata {path}. Run with --fetch before any label collection.")
    receipt=json.loads(receipt_path.read_text())
    if receipt["sha256"]!=sha(path) or receipt["url"]!=url:
        raise ValueError("Cached metadata hash/query mismatch. Use a new, explicit output directory for a changed discovery rule.")
    obj=json.loads(path.read_text())
    if obj.get("incomplete_results"):
        raise ValueError("Cached search reports incomplete results")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT/"inputs/blinded_package")
    parser.add_argument("--manifest", type=Path, default=ROOT/"inputs/source_sha256.json")
    parser.add_argument("--output", type=Path, default=ROOT/"results/task_b_selection")
    parser.add_argument("--fetch", action="store_true", help="Download metadata only. Omit for exact cached rerun.")
    args = parser.parse_args()
    if args.fetch and (args.output/"freeze_manifest.json").exists():
        raise ValueError("A candidate freeze already exists. Fetch into a new output directory to create a visibly separate selection version.")
    verify_source(args.source,args.manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    cache=args.output/"metadata";cache.mkdir(exist_ok=True)
    write_json(args.output/"selection_config.json", CONFIG)
    excluded, exclusion_rows=historical_exclusions(args.source)
    csv_write(args.output/"historical_exclusion_evidence.csv",exclusion_rows)
    write_json(args.output/"historical_exclusion_tokens.json",sorted(excluded))
    candidates=[]
    for language in CONFIG["languages"]:
        data=api_metadata(language,cache,args.fetch)
        for item in data["items"]:
            repo=item["full_name"]
            topics=set(item.get("topics",[]))
            reasons=[]
            if repo.lower() in excluded or repo.lower().split("/")[-1] in excluded: reasons.append("previously_exposed_repository_or_alias")
            if item.get("language") != language: reasons.append("primary_language_mismatch")
            if not item.get("license") or item["license"].get("spdx_id") in {None,"NOASSERTION"}: reasons.append("no_machine_identified_license")
            if topics.intersection(CONFIG["exclude_topics"]): reasons.append("educational_or_catalogue_topic")
            description=item.get("description") or ""
            if any(re.search(pattern,repo+" "+description,re.I) for pattern in CONFIG["exclude_metadata_text_patterns"]): reasons.append("educational_or_catalogue_metadata_text")
            if item.get("fork") or item.get("archived") or item.get("disabled"): reasons.append("inactive_or_fork")
            rank=hashlib.sha256((CONFIG["ranking_salt"]+"|"+repo.lower()).encode()).hexdigest()
            candidates.append({"repository":repo,"language":language,"description":description,"size_kib":item["size"],"stars":item["stargazers_count"],"created_at":item["created_at"],"pushed_at":item["pushed_at"],"license":(item.get("license") or {}).get("spdx_id",""),"default_branch":item["default_branch"],"metadata_url":item["url"],"advisory_source":"public_GHSA_repository_channel; completeness_unmeasured","advisory_labels_read":False,"eligible":not reasons,"exclusion_reason":";".join(reasons),"selection_hash":rank})
    candidates.sort(key=lambda r:(r["language"],r["selection_hash"]))
    csv_write(args.output/"candidates.csv",candidates)
    holdout=[];development=[];reserves=[];shortfalls=[]
    for language in CONFIG["languages"]:
        available=[row for row in candidates if row["language"]==language and row["eligible"]]
        nh=CONFIG["holdout_quotas"][language];nd=CONFIG["development_quotas"][language];nr=CONFIG["reserve_per_language"]
        if len(available)<nh+nd+nr: shortfalls.append({"language":language,"eligible":len(available),"needed":nh+nd+nr})
        holdout += [{**row,"role":"candidate_holdout","within_language_rank":i+1} for i,row in enumerate(available[:nh])]
        development += [{**row,"role":"candidate_development","within_language_rank":nh+i+1} for i,row in enumerate(available[nh:nh+nd])]
        reserves += [{**row,"role":"candidate_reserve","within_language_rank":nh+nd+i+1} for i,row in enumerate(available[nh+nd:nh+nd+nr])]
    for name, rows in [("selected_holdout",holdout),("selected_development",development),("reserves",reserves)]: csv_write(args.output/f"{name}.csv",rows)
    manifest={
        "status":"CANDIDATE_LIST_HASHED; AUTHOR_COMMIT_AND_PREREGISTRATION_NOT_DONE",
        "analysis_class":CONFIG["analysis_class"],"protocol_date":CONFIG["protocol_date"],
        "outcomes_collected":False,"python":sys.version,"source_manifest_sha256":sha(args.manifest),"script_sha256":sha(__file__),
        "holdout_repositories":len(holdout),"development_repositories":len(development),"reserves":len(reserves),
        "candidate_rows":len(candidates),"historical_exclusion_tokens":len(excluded),"shortfalls":shortfalls,
        "files":{str(path.relative_to(args.output)):sha(path) for path in sorted(args.output.rglob("*")) if path.is_file() and path.name!="freeze_manifest.json"},
        "author_commit":None,"osf_registration":None,
    }
    write_json(args.output/"freeze_manifest.json",manifest)
    print(json.dumps({key:manifest[key] for key in ["status","holdout_repositories","development_repositories","reserves","shortfalls"]},indent=2))


if __name__=="__main__":
    main()
```


## code/task_d_audit.py

```python
#!/usr/bin/env python3
"""Read-only, occurrence-level consistency audit of supplied v2 Word documents.
Python 3.11+. Run from any directory; no source files are modified.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re, sys, zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import pandas as pd

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
WORDS={'zero':0,'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'thirteen':13,'fourteen':14,'fifteen':15,'sixteen':16,'seventeen':17,'eighteen':18,'nineteen':19,'twenty':20,'twenty-five':25,'twenty-six':26,'thirty':30,'fifty':50,'one hundred':100,'first':1,'second':2,'third':3,'fourth':4}
for _tens,_tv in [('twenty',20),('thirty',30),('forty',40),('fifty',50),('sixty',60),('seventy',70),('eighty',80),('ninety',90)]:
 WORDS[_tens]=_tv
 for _unit,_uv in [('one',1),('two',2),('three',3),('four',4),('five',5),('six',6),('seven',7),('eight',8),('nine',9)]:WORDS[_tens+'-'+_unit]=_tv+_uv
WORDS['two thousand']=2000
PATTERN = re.compile(r'(?<![\w.])(?:[+−-]?(?:\d{1,3}(?:,\d{3})+|\d+|\.\d+)(?:\.\d+)?(?:\s*×\s*10[⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+)?|10[⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+)(?:[eE][+−-]?\d+)?|\b(?:'+ '|'.join(sorted(WORDS,key=len,reverse=True))+r')\b|(?<=[a-zA-Z])\d+',re.I)
# Superscript exponent needs precedence over plain numeral.
PATTERN = re.compile(r'(?:[+−-]?(?:\d+(?:\.\d+)?|\.\d+)\s*×\s*)?10[⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+|(?<![\w.])[+−-]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?:[eE][+−-]?\d+)?|\b(?:'+ '|'.join(sorted(WORDS,key=len,reverse=True))+r')\b|(?<=[a-zA-Z])\d+',re.I)
SUP=str.maketrans('⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹','-+0123456789')
DOC_NAMES=['Manuscript_Revised_Anonymous','Supplementary_Methods_and_Results','Response_to_Reviewers']

def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def readtext(el):return ''.join(e.text or '' for e in el.iter() if e.tag in (f'{{{NS["w"]}}}t',f'{{{NS["m"]}}}t'))
def parse_value(token):
 s=token.lower().replace(',','').replace('−','-').strip()
 if s in WORDS:return float(WORDS[s])
 if any(c in s for c in '⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹'):
  m=re.fullmatch(r'(?:(.+?)\s*×\s*)?10([⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+)',s)
  if m:return float(m.group(1) or 1)*10**int(m.group(2).translate(SUP))
 return float(s)
def tolerance(token):
 s=token.lower().replace(',','').replace('−','-').strip()
 if s in WORDS:return 1e-12
 if any(c in s for c in '⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹'):
  m=re.fullmatch(r'(?:(.+?)\s*×\s*)?10([⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+)',s)
  if m:
   mant=m.group(1) or '1'; places=len(mant.partition('.')[2]);return .5*10**(int(m.group(2).translate(SUP))-places)
 mant,_,exp=s.partition('e');places=len(mant.partition('.')[2]);return .5*10**(int(exp or 0)-places)+1e-12

def blocks(path):
 with zipfile.ZipFile(path) as z:tree=ET.fromstring(z.read('word/document.xml'))
 body=tree.find('w:body',NS);pi=ti=0;section='Title';out=[]
 for el in body:
  tag=el.tag.split('}')[-1]
  if tag=='p':
   pi+=1;text=readtext(el)
   if re.match(r'^(?:\d+(?:\.\d+)?\.?\s+[A-Z]|S\d\.\s+|Abstract$|References$|Editorial requirements$|Reviewer [12]$|[ER][12]?-\S+ —)',text):section=text
   out.append({'location':f'P{pi:04d}','section':section,'text':text,'kind':'paragraph'})
  elif tag=='tbl':
   ti+=1
   for ri,row in enumerate(el.findall('w:tr',NS),1):
    for ci,cell in enumerate(row.findall('w:tc',NS),1):
     out.append({'location':f'T{ti:02d}.R{ri:03d}.C{ci:02d}','section':section,'text':readtext(cell),'kind':'table_cell'})
 return out

def classification(b,m):
 text=b['text'];s,e=m.span();token=m.group();pre=text[max(0,s-30):s];after=text[e:e+30]
 if text.startswith('Comment:'):return 'reviewer_quotation'
 if re.match(r'^\[\d+\]',text):return 'bibliographic_metadata'
 if text.startswith('Location in revised manuscript:'):return 'response_locator'
 if re.match(r'^[ER][12]?-\S+ —',text):return 'comment_identifier'
 if re.match(r'^(?:\d+(?:\.\d+)?\.?\s+[A-Z]|S\d\.\s+)',text) and s<8:return 'section_identifier'
 if pre.endswith('[') or re.search(r'\[[\d, –−-]*$',pre):return 'citation_identifier'
 if (s and text[s-1].isalpha()) or after.startswith(('_','/')) and re.search(r'[_/]',text):return 'technical_identifier'
 if re.search(r'(?:Table|Figure|Section|Supplement|Equation)\s+(?:S|P)?$',pre,re.I):return 'cross_reference'
 if re.search(r'\b(?:e|P|S)\d',text[max(0,s-1):e]):return 'technical_identifier'
 if 'line' in pre.lower() and 'Response:' not in text:return 'response_locator'
 if s==0 and text.startswith(('Note:','Source:')):return 'other'
 if b['kind']=='table_cell' and text in ('Select one','Date (2026)'):return 'template_or_date'
 if re.search(r'(?:repo|files|positive|AUC|AP |ratio|mean|preval|pairs|matched|bootstrap|recompute|interval|observ|log loss|p-value|correlation|n =|n=|days|horizon|seed|penalty|tolerance|iteration|decile|quartile|history|model|components|rows|accepted|ambiguous|τ|ranks|compression|losses|quantiles|records|audit|parameters|α|λ|σ)',text,re.I):return 'study_number_pending'
 return 'other_numeric_context'

def csvwrite(path,rows,fields=None):
 if not rows and not fields:return
 with path.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=DEFAULT_ROOT);args=p.parse_args();root=args.root.resolve();src=root/'inputs/blinded_package';out=root/'results/task_d';out.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((root/'inputs/source_sha256.json').read_text());mismatch=[str(k) for k,v in manifest.items() if not (src/k).is_file() or sha(src/k)!=v]
 if mismatch:raise SystemExit('INPUT HASH MISMATCH: '+str(mismatch))
 rows=[];blocklist=[];occmap={};docs={}
 for name in DOC_NAMES:
  bs=blocks(src/'submission'/f'{name}.docx');docs[name]=bs
  md=(src/'submission'/f'{name}.md').read_text().splitlines()
  for b in bs:
   b={'document':name,**b};blocklist.append(b)
   norm=lambda t: re.sub(r'[*`#]|\s+','',t)
   match=[i+1 for i,t in enumerate(md) if norm(b['text']) and norm(b['text'])==norm(t)]
   for idx,m in enumerate(PATTERN.finditer(b['text']),1):
    rid=f'{name}:{b["location"]}:N{idx:03d}'
    row={'occurrence_id':rid,'document':name,'section':b['section'],'location':b['location'],'markdown_line':';'.join(map(str,match)),'token_index':idx,'char_start':m.start(),'char_end':m.end(),'value_in_text':m.group(),'numeric_value':parse_value(m.group()),'category':classification(b,m),'value_in_file':'','file_path':'','source_locator':'','transformation':'','match':'','status':'UNRESOLVED','note':'','context':b['text']}
    if row['category'] in ('citation_identifier','section_identifier','comment_identifier','technical_identifier','cross_reference','response_locator','bibliographic_metadata','template_or_date'):
     row['status']='NOT_A_STUDY_RESULT';row['match']='not applicable';row['note']='Audited separately from numerical study findings.'
    if row['category']=='reviewer_quotation':row['status']='REVIEWER_QUOTATION';row['match']='not applicable';row['note']='Reports the supplied reviewer position; not asserted as a revised result.'
    rows.append(row);occmap[(name,b['location'],idx)]=row
  (out/(name+'_extract.txt')).write_text('\n'.join(f'{b["location"]} [{b["section"]}] {b["text"]}' for b in bs))
 # semantic bindings are maintained in a readable, machine-executable companion module.
 from task_d_bindings import bind_all
 bind_all(root,src,rows,occmap,docs)
 csvwrite(out/'numeric_occurrences.csv',rows)
 csvwrite(out/'numeric_findings.csv',[r for r in rows if r['match'] in ('yes','no')])
 csvwrite(out/'numeric_unresolved.csv',[r for r in rows if r['status']=='UNRESOLVED'],fields=list(rows[0]))
 csvwrite(out/'document_blocks.csv',blocklist)
 summ={'python':sys.version,'audit_code_sha256':{p.name:sha(p) for p in [Path(__file__),Path(__file__).with_name('task_d_bindings.py')]},'analysis_status':'(a) exploratory audit of existing, inspected holdout and supplied documents; no new confirmatory evidence','script':'code/task_d_audit.py + code/task_d_bindings.py','source_files_verified':len(manifest),'input_mismatches':mismatch,'numeric_occurrences':len(rows),'by_document':dict(Counter(r['document'] for r in rows)),'status_counts':dict(Counter(r['status'] for r in rows)),'match_counts':dict(Counter(r['match'] for r in rows)),'coverage_definition':'All Arabic digit tokens (including digits in identifiers), superscript scientific notation, and listed English cardinal/ordinal words in Word body paragraphs, native equations and table cells. Each occurrence has one ledger row. Raster figure text is separately inventoried; headers/footers and dynamically generated line numbers are layout, not scientific results.','limitation':'Complete occurrence accounting is not the same as complete substantive verification. UNRESOLVED rows are explicitly unverified; bibliography and locators have separate audits. No substantive value is marked yes solely because the same number appears somewhere in a result file.','source_document_sha256':{name:sha(src/'submission'/f'{name}.docx') for name in DOC_NAMES}}
 (out/'audit_summary.json').write_text(json.dumps(summ,indent=2)+'\n');print(json.dumps(summ,indent=2))
if __name__=='__main__':main()
```


## code/task_d_bindings.py

```python
"""Explicit semantic bindings for the v2 consistency ledger.
No fuzzy number matching: every checked value selects a named source field.
"""
from pathlib import Path
import json, math, re
import numpy as np
import pandas as pd

M='Manuscript_Revised_Anonymous';S='Supplementary_Methods_and_Results';R='Response_to_Reviewers'

def bind_all(root,src,rows,occmap,docs):
 from task_d_audit import tolerance, csvwrite
 res=src/'repository/revision/results'; cache={}
 def data(file):
  if file not in cache:cache[file]=pd.read_csv(res/file)
  return cache[file]
 def jf(file,pointer,scale=1):
  z=json.loads((res/file).read_text())
  for k in pointer.split('/'):
   if k:z=z[int(k)] if isinstance(z,list) else z[k]
  return [float(z)*scale,'repository/revision/results/'+file,pointer,'' if scale==1 else f'multiply by {scale}']
 def cf(file,selection,col,scale=1):
  d=data(file);hit=d
  for k,v in selection.items():hit=hit[hit[k].astype(str)==str(v)]
  if len(hit)!=1:raise RuntimeError((file,selection,col,len(hit)))
  return [float(hit.iloc[0][col])*scale,'repository/revision/results/'+file,','.join(f'{k}={v}' for k,v in selection.items())+'; column='+col,'' if scale==1 else f'multiply by {scale}']
 def derived(value,files,formula):return [float(value),files,formula,'derived arithmetic, recomputed by audit']
 def fixed(value,file,locator):return [float(value),file,locator,'declared setting or mathematical identity; not an empirical finding']
 def bind(doc,loc,expected,indices=None,note=''):
  rr=sorted([r for r in rows if r['document']==doc and r['location']==loc],key=lambda r:r['token_index'])
  if indices is not None:rr=[r for r in rr if r['token_index'] in indices]
  if len(rr)!=len(expected):raise RuntimeError((doc,loc,len(rr),len(expected),[(r['token_index'],r['value_in_text']) for r in rr]))
  for r,z in zip(rr,expected):
   ok=abs(r['numeric_value']-z[0])<=tolerance(r['value_in_text'])
   r.update(category='explicit_source_field_comparison',value_in_file=z[0],file_path=z[1],source_locator=z[2],transformation=z[3],match='yes' if ok else 'no',status='VERIFIED' if ok else 'MISMATCH',note=note)
 def set_status(doc,loc,status,note,indices=None):
  for r in rows:
   if r['document']==doc and r['location']==loc and (indices is None or r['token_index'] in indices):r.update(status=status,match='not applicable',note=note)
 def cell(doc,t,r,c,ex):bind(doc,f'T{t:02d}.R{r:03d}.C{c:02d}',ex)
 def metric(model,metric):return cf('prediction_metrics.csv',{'model':model},metric)
 def ci(model,metric):return [cf('prediction_metric_intervals.csv',{'model':model,'metric':metric},c) for c in ('ci_low','ci_high')]
 def paired(scheme,metric,col):return cf('prediction_primary_paired_intervals.csv',{'scheme':scheme,'metric':metric},col)
 def pval(metric,col):return cf('prediction_primary_paired_tests.csv',{'metric':metric},col)
 def effect(horizon,metric,col):return cf('supporting_intervention_effects.csv',{'horizon_days':horizon,'model':'baseline_plus_composite','subset':'all_pairs','metric':metric},col)
 # Main tables, read directly from the authoritative Word XML.
 counts=data('prediction_repository_counts.csv')
 for ri,split in enumerate(['training','holdout'],2):
  c=counts[counts.split==split]
  def agg(value,formula):return derived(value,'repository/revision/results/prediction_repository_counts.csv',f'split={split}; '+formula)
  ex=[[agg(len(c),'row count'),agg(c.n_snapshots.sum(),'sum(n_snapshots)')],[agg(c.n_rows.sum(),'sum(n_rows)')],[agg(c.n_positive_rows.sum(),'sum(n_positive_rows)')],[agg(100*c.n_positive_rows.sum()/c.n_rows.sum(),'100*sum(n_positive_rows)/sum(n_rows)')],[agg(c.n_unique_files.sum(),'sum(n_unique_files)'),agg(c.n_positive_unique_files.sum(),'sum(n_positive_unique_files)')]]
  for ci_,ee in enumerate(ex,2):cell(M,1,ri,ci_,ee)
 original=['frozen_size','frozen_history','frozen_history_conventional','frozen_history_composite','frozen_gbt_history_conventional','constant_training_prevalence','constant_holdout_prevalence_oracle']
 for ti,endpoints in [(2,['roc_auc','average_precision','brier_score']),(3,['log_loss','ece10'])]:
  for ri,model in enumerate(original,2):
   for ci_,ep in enumerate(endpoints,2):cell(M,ti,ri,ci_,[metric(model,ep)]+ci(model,ep))
   if ti==3:cell(M,ti,ri,4,[cf('prediction_metrics.csv',{'model':model},'brier_skill_oracle',100)])
 endpoints=['roc_auc','average_precision','brier_score','log_loss','ece10','recall_at_10','recall_at_100','recall_at_500']
 linked=next(x for x in data('prediction_primary_paired_intervals.csv').scheme.unique() if x!='repository')
 for ri,ep in enumerate(endpoints,2):
  ex=[[paired('repository',ep,'estimate')],[paired('repository',ep,k) for k in ['ci_low','ci_high']],[paired(linked,ep,k) for k in ['ci_low','ci_high']],[pval(ep,'p_repository_swap')],[pval(ep,'p_holm_8_endpoints')]]
  for ci_,ee in enumerate(ex,2):cell(M,4,ri,ci_,ee)
 new=['lr_size','lr_history','lr_history_conventional','lr_history_composite','lr_history_all_components','lr_compression_only','lr_history_compression','lr_history_entropy','lr_history_conventional_compression','lr_history_conventional_entropy','lr_history_conventional_composite','lr_history_logage_conventional','lr_history_logage_all_components','gbt_history_conventional','gbt_history_composite','gbt_history_all_components']
 for ri,model in enumerate(new,2):
  for ci_,ep in enumerate(['roc_auc','average_precision'],2):cell(M,5,ri,ci_,[metric(model,ep)]+ci(model,ep))
 for ri,(model,band) in enumerate([(m,b) for m in ['frozen_history_composite','frozen_history_conventional'] for b in ['low_Q1_Q4','middle_Q5_Q6','high_Q7_Q10']],2):
  def bandfield(col,scale=1):return cf('prediction_opacity_bands.csv',{'model':model,'subset':band},col,scale)
  ex=[[bandfield('n'),bandfield('positives')],[bandfield('mean_score',100)],[bandfield('prevalence',100)],[bandfield('score_prevalence_ratio')],[bandfield('roc_auc')]]
  for ci_,ee in enumerate(ex,2):cell(M,6,ri,ci_,ee)
 cov=data('supporting_intervention_pair_covariates.csv');base=cov.composite_score_intervention_pre.mean()
 struct=jf('supporting_summary.json','intervention/structural_did/mean_did')
 structex=[[derived(base,'repository/revision/results/supporting_intervention_pair_covariates.csv','mean(composite_score_intervention_pre)')],[struct],[jf('supporting_summary.json','intervention/structural_did/'+k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[derived(100*struct[0]/base,'repository/revision/results/supporting_summary.json; supporting_intervention_pair_covariates.csv','100*structural_did/mean(pre opacity)')],[jf('supporting_summary.json','intervention/structural_did/sign_flip_two_sided_p')]]
 for ci_,ee in enumerate(structex,2):cell(M,7,2,ci_,ee)
 for ri,ep in enumerate(['absolute_error','brier','log_loss','underprediction_loss','positive_log_loss'],3):
  ex=[[effect(1825,ep,'treated_pre_mean')],[effect(1825,ep,'mean_did')],[effect(1825,ep,k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[effect(1825,ep,'effect_percent_of_treated_pre')],[effect(1825,ep,'sign_flip_two_sided_p')]]
  for ci_,ee in enumerate(ex,2):cell(M,7,ri,ci_,ee)
 # Supplement numeric tables.
 for ri,z in enumerate(counts.itertuples(),2):
  for ci_,(col,scale) in enumerate([('n_rows',1),('n_positive_rows',1),('prevalence',100),('n_unique_files',1),('n_snapshots',1)],3):cell(S,1,ri,ci_,[cf('prediction_repository_counts.csv',{'split':z.split,'repo':z.repo},col,scale)])
 inv=data('supporting_experiment_inventory_e01_e26.csv')
 for ri,z in enumerate(inv.itertuples(),2):cell(S,2,ri,3,[cf('supporting_experiment_inventory_e01_e26.csv',{'experiment':z.experiment},'result_directories')])
 # S1b: the historical output directories identify exact estimands. Chronology needs commit evidence.
 names=['e20_external_replication__larger_in_corpus_to_external__audited','e20_external_replication__expanded7_no_gitea__audited_v1','e20_external_replication__expanded7_with_gitea__audited_v1']
 histories={}
 for ri,name in enumerate(names,4):
  file='repository/data/results/'+name+'/summary.json';z=json.loads((src/file).read_text());histories[name]=z
  def hf(key):
   zz=z
   for k in key.split('/'):zz=zz[k]
   return [float(zz),file,key,'']
  expected=[hf('n_holdout_repos'),hf('n_holdout_positive_files'),hf('models/baseline_history_plus_structure/roc_auc'),hf('models/baseline_plus_composite/roc_auc')]
  indices=[4,5,6,7] if ri==4 else [1,2,3,4]
  bind(S,f'T03.R{ri:03d}.C02',expected,indices)
 for ri in range(2,10):set_status(S,f'T03.R{ri:03d}.C01','UNVERIFIED_CHRONOLOGY','Dates are asserted in Table S1b but no commit objects or dated commit log is included in this archive. File timestamps and the earlier SHA manifest do not independently establish timing.')
 agreement=data('measurement_file_compressor_agreement.csv');agree=agreement[agreement.scope=='all_file_snapshot_rows']
 for ri,z in enumerate(agree.itertuples(),2):
  for ci_,col in enumerate(['n_rows','spearman_rho','mean_absolute_ratio_difference','max_absolute_ratio_difference'],2):cell(S,4,ri,ci_,[cf('measurement_file_compressor_agreement.csv',{'scope':z.scope,'algorithm_a':z.algorithm_a,'algorithm_b':z.algorithm_b},col)])
 sens=data('prediction_sensitivity.csv')
 choices=[(None,None,False),('minimum_test_LOC','20',False),('minimum_test_LOC','50',False),('minimum_test_LOC','100',False),('one_snapshot_per_file','earliest',False),('nonoverlapping_730day_snapshot_windows','earliest_greedy',False),('minimum_LOC_train_and_test_refit','50',True),('minimum_LOC_train_and_test_refit','100',True)]
 for ri,(analysis,subset,refit) in enumerate(choices,2):
  a='lr_history_conventional' if refit else 'frozen_history_conventional';b='lr_history_composite' if refit else 'frozen_history_composite'
  def ss(model,col):return metric(model,col) if analysis is None else cf('prediction_sensitivity.csv',{'analysis':analysis,'subset':subset,'model':model},col)
  ex=[ss(a,'n'),ss(a,'positives'),ss(a,'roc_auc'),ss(b,'roc_auc'),ss(a,'average_precision'),ss(b,'average_precision')]
  for ci_,ee in enumerate(ex,2):cell(S,5,ri,ci_,[ee])
 for ri,(horizon,ep) in enumerate([(h,m) for h in [730,1825] for m in ['absolute_error','brier','log_loss','positive_log_loss']],2):
  cell(S,6,ri,1,[fixed(horizon,'repository/revision/reanalyze_supporting.py','horizon_days loop')]);ex=[[effect(horizon,ep,'treated_pre_mean')],[effect(horizon,ep,'mean_did')],[effect(horizon,ep,'effect_percent_of_treated_pre')],[effect(horizon,ep,k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[effect(horizon,ep,'sign_flip_two_sided_p')]]
  for ci_,ee in enumerate(ex,3):cell(S,6,ri,ci_,ee)
 for ri,(column,key) in enumerate([('composite_score','structural_did'),('score_range','score_range_did')],2):
  bs=cov[column+'_intervention_pre'].mean();delta=jf('supporting_summary.json','intervention/'+key+'/mean_did')
  ex=[[derived(bs,'repository/revision/results/supporting_intervention_pair_covariates.csv',f'mean({column}_intervention_pre)')],[delta],[derived(100*delta[0]/bs,'repository/revision/results/supporting_summary.json; supporting_intervention_pair_covariates.csv','100*delta/pre mean')],[jf('supporting_summary.json','intervention/'+key+'/'+k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[jf('supporting_summary.json','intervention/'+key+'/sign_flip_two_sided_p')]]
  for ci_,ee in enumerate(ex,2):cell(S,7,ri,ci_,ee)
 # Explicit narrative maps follow in companion function.
 bind_narrative(root,src,rows,occmap,docs,bind,set_status,jf,cf,derived,fixed,metric,paired,pval,effect,linked)

def bind_narrative(root,src,rows,occmap,docs,bind,set_status,jf,cf,derived,fixed,metric,paired,pval,effect,linked):

 C='frozen_history_composite';V='frozen_history_conventional'
 def bm(doc,loc,mapping):
  for i,z in mapping.items():bind(doc,loc,[z],[i])
 def seq(doc,loc,expected,start=1):bm(doc,loc,{i:z for i,z in enumerate(expected,start)})
 def ps(ptr,scale=1):return jf('prediction_summary.json',ptr,scale)
 def su(ptr,scale=1):return jf('supporting_summary.json',ptr,scale)
 def ms(ptr):return jf('measurement_summary.json',ptr)
 def opt(settings,col):return cf('prediction_optimization_sensitivity.csv',{'model':'lr_history_composite','settings':settings},col)
 def band(model,subset,col,scale=1):return cf('prediction_opacity_bands.csv',{'model':model,'subset':subset},col,scale)
 def bandci(model,col):return cf('prediction_opacity_band_intervals.csv',{'model':model,'analysis':'holdout_original_decile_bands','band':'high_Q7_Q10','metric':'score_prevalence_ratio'},col)
 def abla(col):
  d=pd.read_csv(src/'repository/revision/results/prediction_ablation_contrasts.csv')
  return derived(len(d) if col=='n' else d[col].min(),'repository/revision/results/prediction_ablation_contrasts.csv','number of rows' if col=='n' else 'minimum('+col+')')
 def countfile(file,expr):
  d=pd.read_csv(src/file);v=expr(d);return derived(v,file,expr.__doc__ or 'explicit dataframe aggregation in task_d_bindings.py')
 def old(name,pointer,scale=1):
  file='repository/data/results/'+name+'/summary.json';z=json.loads((src/file).read_text())
  for k in pointer.split('/'):z=z[k]
  return [float(z)*scale,file,pointer,'' if scale==1 else f'multiply by {scale}']
 full='e20_external_replication__expanded7_with_gitea__audited_v1';six='e20_external_replication__expanded7_no_gitea__audited_v1';first='e20_external_replication__larger_in_corpus_to_external__audited'
 def decl(value,desc,file='repository/revision/reanalyze_prediction.py'):return fixed(value,file,desc)
 # Main: abstract and all substantive result paragraphs.
 seq(M,'P0005',[ps('holdout/n_rows'),ps('holdout/n_positives'),ps('holdout/n_unique_positive_files'),ps('holdout/n_repositories'),ps('training/n_rows'),ps('training/n_repositories'),derived(len(json.loads((src/'repository/revision/results/prediction_model_specifications.json').read_text())),'repository/revision/results/prediction_model_specifications.json','number of model specification keys'),su('intervention/matched_pairs')])
 bm(M,'P0006',{1:paired('repository','roc_auc','estimate'),2:decl(95,'percentile intervals at [2.5,97.5]'),3:paired('repository','roc_auc','ci_low'),4:paired('repository','roc_auc','ci_high'),5:paired('repository','average_precision','estimate'),6:paired('repository','average_precision','ci_low'),7:paired('repository','average_precision','ci_high'),9:decl(100,'recall@100 evaluation threshold'),10:metric(V,'positives_at_100'),11:ps('holdout/n_positives'),12:metric(C,'positives_at_100'),13:ps('holdout/n_positives'),14:metric('frozen_size','average_precision'),15:metric(C,'average_precision'),16:su('intervention/matched_rows_with_lower_omega'),17:su('intervention/matched_pairs')})
 bm(M,'P0029',{5:old(full,'parameters/horizon_days'),7:old(first,'n_holdout_repos'),8:old(first,'n_holdout_positive_files'),9:old(first,'models/baseline_plus_composite/roc_auc'),10:old(first,'models/baseline_history_plus_structure/roc_auc'),11:old(six,'n_holdout_repos'),12:old(six,'n_holdout_positive_files'),13:old(six,'models/baseline_plus_composite/roc_auc'),14:old(six,'models/baseline_history_plus_structure/roc_auc'),15:ps('holdout/n_repositories'),19:decl(1825,'Original intervention horizon','repository/revision/reanalyze_supporting.py')})
 seq(M,'P0035',[ps('training/n_repositories'),ps('holdout/n_repositories'),old(full,'parameters/min_loc'),old(full,'parameters/horizon_days'),old(full,'parameters/lookback_years'),old(full,'parameters/min_tag_gap_days')])
 bm(M,'P0037',{1:su('audit/total_records'),2:su('audit/accepted_records'),3:su('audit/ambiguous_records'),5:su('audit/quarantined_missing_path_records'),6:su('audit/quarantined_missing_path_records'),7:su('audit/path_complete_accepted_records'),8:su('audit/path_complete_distinct_advisory_ids')})
 predsum=json.loads((src/'repository/revision/results/prediction_summary.json').read_text())
 def gapn(split):return derived(len(predsum[split]['adjacent_snapshot_gaps_days']),'repository/revision/results/prediction_summary.json',split+'/adjacent_snapshot_gaps_days; list length')
 seq(M,'P0039',[ps('holdout/adjacent_gaps_below_730_days'),gapn('holdout'),old(full,'parameters/horizon_days'),ps('training/adjacent_gaps_below_730_days'),gapn('training')])
 bm(M,'P0046',{3:jf('prediction_estimator_settings.json','legacy_logistic/tol'),4:jf('prediction_estimator_settings.json','revision_logistic/tol')})
 specs=json.loads((src/'repository/revision/results/prediction_model_specifications.json').read_text())
 n_specs=derived(len(specs),'repository/revision/results/prediction_model_specifications.json','number of model specification keys')
 bm(M,'P0047',{1:n_specs,2:decl(4,'compression_mean, entropy, cyclomatic_density, halstead_volume components')})
 bm(M,'P0048',{2:old(full,'holdout_weight_sensitivity/n_draws')})
 seq(M,'P0055',[ps('parameters/bootstrap_replicates'),ps('holdout/n_repositories')])
 bm(M,'P0056',{2:derived(2**int(ps('holdout/n_repositories')[0]),'repository/revision/results/prediction_summary.json','2**holdout/n_repositories'),4:ps('holdout/n_repositories')})
 seq(M,'P0057',[countfile('repository/revision/results/prediction_primary_paired_tests.csv',lambda d:len(d)),abla('n'),derived(abla('n')[0]/2,'repository/revision/results/prediction_ablation_contrasts.csv','number of rows / 2 endpoints'),countfile('repository/revision/results/prediction_continuous_trends.csv',lambda d:int(d.p_holm_4_residual_trends.notna().sum()))])
 bm(M,'P0060',{3:decl(int(ps('holdout/n_repositories')[0])-1,'cluster t degrees of freedom G-1')})
 bm(M,'P0063',{2:su('intervention/accepted_rows'),3:su('intervention/matched_pairs'),4:su('intervention/repositories'),5:su('intervention/min_structure_drops_setting'),6:su('intervention/matched_pairs'),7:su('intervention/treated_unique_commits'),8:su('intervention/treated_unique_files')})
 seq(M,'P0074',[ps('training/n_rows'),ps('training/n_positives'),ps('training/n_unique_files'),ps('training/n_snapshots'),ps('holdout/n_rows'),ps('holdout/n_positives'),ps('holdout/n_unique_files'),ps('holdout/n_snapshots'),ps('training/n_unique_positive_files'),ps('holdout/n_unique_positive_files'),ps('holdout/n_unique_advisory_ids'),ps('dependence/positive_components')])
 bm(M,'P0070',{1:su('supporting_measurement/n_measurement_repositories'),2:ms('retrieved_snapshots'),3:ms('retrieved_rows'),5:su('supporting_measurement/negative_control/n_pairs'),6:su('supporting_measurement/negative_control/n_clusters')})
 seq(M,'P0078',[ps('training/prevalence',100),ps('holdout/prevalence',100),derived(ps('training/prevalence')[0]/ps('holdout/prevalence')[0],'repository/revision/results/prediction_summary.json','training/prevalence divided by holdout/prevalence')])
 seq(M,'P0080',[metric(V,'roc_auc'),metric(C,'roc_auc'),metric(V,'average_precision'),metric(C,'average_precision'),paired('repository','roc_auc','estimate'),paired('repository','roc_auc','ci_low'),paired('repository','roc_auc','ci_high'),paired('repository','average_precision','estimate'),paired('repository','average_precision','ci_low'),paired('repository','average_precision','ci_high')])
 bm(M,'P0080',{12:paired(linked,'roc_auc','ci_low'),13:paired(linked,'roc_auc','ci_high'),14:paired(linked,'average_precision','ci_low'),15:paired(linked,'average_precision','ci_high'),17:paired(linked,'brier_score','ci_low'),18:paired(linked,'brier_score','ci_high')})
 # Remaining text/identifier indices are explicit to avoid matching unrelated repeated values.
 bm(M,'P0081',{1:pval('roc_auc','p_repository_swap'),2:pval('average_precision','p_repository_swap'),3:decl(8,'Holm primary family size'),4:decl(.05,'stated conventional significance threshold')})
 # Locate all recall fractions by exact semantic phrases, below; does not parse a value from a source to choose the phrase.
 def spanmap(doc,loc,phrase,expected):
  block=next(b for b in docs[doc] if b['location']==loc);start=block['text'].find(phrase)
  if start<0:raise RuntimeError(('missing phrase',doc,loc,phrase))
  rr=[r for r in rows if r['document']==doc and r['location']==loc and r['char_start']>=start and r['char_end']<=start+len(phrase)]
  bind(doc,loc,expected,[r['token_index'] for r in rr])
 for k,a,b in [(10,0,1),(100,2,4),(500,14,16)]:
  spanmap(M,'P0081',f'Recall@{k} changes from {a}/50 to {b}/50' if k==10 else f'recall@{k} from {a}/50 to {b}/50',[decl(k,'recall k'),metric(V,f'positives_at_{k}'),ps('holdout/n_positives'),metric(C,f'positives_at_{k}'),ps('holdout/n_positives')])
 # all model performance pairs in matched refits
 for phrase,model in [('AUC/AP 0.8282/0.0227','lr_history_conventional'),('0.8346/0.0234','lr_history_composite'),('0.8321/0.0425','lr_history_all_components'),('0.6775/0.0109','lr_compression_only')]:spanmap(M,'P0097',phrase,[metric(model,'roc_auc'),metric(model,'average_precision')])
 for phrase,model in [('0.8077/0.0228','gbt_history_conventional'),('0.7866/0.0269','gbt_history_composite')]:spanmap(M,'P0101',phrase,[metric(model,'roc_auc'),metric(model,'average_precision')])
 bm(M,'P0097',{11:abla('n')});bm(M,'P0099',{2:jf('prediction_estimator_settings.json','revision_logistic/tol'),4:jf('prediction_estimator_settings.json','legacy_logistic/tol'),5:abla('n')})
 seq(M,'P0102',[metric(C,'average_precision'),metric('lr_history_composite','average_precision'),opt('original','n_iter'),opt('tighter_tolerance','n_iter'),old(full,'holdout_weight_sensitivity/n_draws'),old(full,'holdout_weight_sensitivity/share_positive_auc_lift',100),old(full,'holdout_weight_sensitivity/share_positive_average_precision_lift',100),old(full,'holdout_weight_sensitivity/average_precision_lift_vs_baseline/median')])
 def ss(analysis,subset,model,col):return cf('prediction_sensitivity.csv',{'analysis':analysis,'subset':subset,'model':model},col)
 def sizediff(threshold):
  a=ss('minimum_test_LOC',str(threshold),C,'roc_auc');b=ss('minimum_test_LOC',str(threshold),V,'roc_auc');return derived(a[0]-b[0],a[1],f'analysis=minimum_test_LOC,subset={threshold}; composite roc_auc - conventional roc_auc')
 bm(M,'P0103',{1:decl(50,'minimum_test_LOC threshold'),2:sizediff(50),3:decl(100,'minimum_test_LOC threshold'),4:sizediff(100),5:decl(100,'minimum_LOC_train_and_test_refit threshold'),6:ss('minimum_LOC_train_and_test_refit','100','lr_history_conventional','roc_auc'),7:ss('minimum_LOC_train_and_test_refit','100','lr_history_composite','roc_auc')})
 bands=['low_Q1_Q4','middle_Q5_Q6','high_Q7_Q10']
 seq(M,'P0105',[band(C,b,'n') for b in bands]+[band(C,b,'positives') for b in bands]+[band(C,b,'mean_score',100) for b in bands]+[band(C,b,'prevalence',100) for b in bands]+[band(C,b,'score_prevalence_ratio') for b in bands]+[band(V,bands[-1],'score_prevalence_ratio'),bandci(V,'ci_low'),bandci(V,'ci_high')])
 bm(M,'P0105',{20:bandci(C,'ci_low'),21:bandci(C,'ci_high')})
 coef=opt('original','omega_coef_standardized')
 seq(M,'P0112',[coef,derived(np.exp(coef[0]),coef[1],'exp(omega_coef_standardized); settings=original'),*[cf('prediction_continuous_trends.csv',{'model':C,'outcome':'calibration_residual_y_minus_p'},col) for col in ['omega_coefficient_per_holdout_sd','ci_low','ci_high','p_cluster_t']]])
 def diag(model,band,col):return cf('prediction_positive_diagnostic_summary.csv',{'model':model,'band':band},col)
 bm(M,'P0113',{1:derived(diag(C,'low','n_positive_rows')[0]+diag(C,'high','n_positive_rows')[0],'repository/revision/results/prediction_positive_diagnostic_summary.csv','low + high positive rows; composite model'),2:derived(diag(C,'low','n_unique_positive_files')[0]+diag(C,'high','n_unique_positive_files')[0],'repository/revision/results/prediction_positive_diagnostic_summary.csv','low+high unique files; checked no cross-band shared path'),3:decl(2,'two compared historical score specifications'),4:countfile('repository/data/results/e24_external_quantification_failure__expanded7_with_gitea__audited_v1/positive_failure_frame.csv',lambda d:len(d)),5:ps('holdout/n_unique_positive_files'),6:diag(C,'low','n_positive_rows'),7:diag(C,'low','n_unique_positive_files'),8:diag(C,'high','n_positive_rows'),9:diag(C,'high','n_unique_positive_files')})
 for phrase,model,top,band_ in [('16/34',C,10,'low'),('9/9',C,10,'high'),('5/34',C,25,'low'),('7/9',C,25,'high'),('13/34',V,10,'low'),('4/34',V,25,'low'),('8/9',V,25,'high')]:spanmap(M,'P0113',phrase,[diag(model,band_,f'misses_top_{top}_percent'),diag(model,band_,'n_positive_rows')])
 # The second 9/9 belongs to conventional top-10.
 rr=[r for r in rows if r['document']==M and r['location']=='P0113'];text=rr[0]['context'];pos=text.rfind('9/9');bind(M,'P0113',[diag(V,'high','misses_top_10_percent'),diag(V,'high','n_positive_rows')],[r['token_index'] for r in rr if r['char_start']>=pos and r['char_end']<=pos+3])
 seq(M,'P0116',[su('intervention/matched_rows_with_lower_omega'),su('intervention/matched_pairs'),su('intervention/structural_did/mean_did'),su('intervention/structural_did/sign_flip_two_sided_p'),decl(1825,'legacy label horizon'),effect(1825,'absolute_error','mean_did'),effect(1825,'absolute_error','effect_percent_of_treated_pre'),effect(1825,'absolute_error','treated_pre_mean'),effect(1825,'log_loss','mean_did'),su('intervention/repositories'),effect(1825,'log_loss','sign_flip_two_sided_p'),decl(12,'six endpoints times two horizons','repository/revision/reanalyze_supporting.py')])
 bm(M,'P0118',{1:su('intervention/matched_pairs'),3:su('intervention/labels_by_horizon/1825/2/sum'),4:su('intervention/repositories'),5:su('intervention/structural_did/sign_patterns'),7:decl(730,'shorter label horizon')})
 def balance(var,col):return cf('supporting_intervention_balance.csv',{'variable':var},col)
 seq(M,'P0123',[su('intervention/labels_by_horizon/1825/2/sum'),su('intervention/labels_by_horizon/1825/0/sum'),balance('loc','treated_mean'),balance('loc','control_mean'),balance('loc','standardized_mean_difference'),balance('file_age_days','n_complete_pairs'),balance('file_age_days','treated_mean'),balance('file_age_days','control_mean'),balance('file_age_days','standardized_mean_difference')])
 bm(M,'P0124',{4:su('intervention/calendar_window_audit/by_horizon/1825/anchor_rows_with_unelapsed_windows'),5:derived(su('intervention/matched_pairs')[0]*4,'repository/revision/results/supporting_summary.json','matched_pairs * four roles/periods'),6:derived(su('intervention/matched_pairs')[0]-su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed')[0],'repository/revision/results/supporting_summary.json','matched_pairs - pairs_all_four_windows_elapsed'),7:su('intervention/calendar_window_audit/by_horizon/1825/negative_anchor_rows_with_unelapsed_windows'),10:su('intervention/labels_by_horizon/730/2/sum'),11:su('intervention/labels_by_horizon/730/0/sum'),12:su('intervention/label_changes_at_730'),13:effect(730,'absolute_error','mean_did'),14:effect(730,'log_loss','mean_did'),15:effect(730,'log_loss','sign_flip_two_sided_p')})
 def decomp(col):return cf('supporting_logit_change_decomposition_summary.csv',{'model':'baseline_plus_composite'},col)
 seq(M,'P0125',[decomp(c) for c in ['did_structure','did_size','did_history_and_other','did_total_logit']])
 bm(M,'P0127',{1:su('supporting_measurement/n_measurement_repositories'),2:su('supporting_measurement/compressor_agreement/0/spearman_rho'),3:su('supporting_measurement/compressor_agreement/2/spearman_rho'),4:su('supporting_measurement/compressor_agreement/2/mean_absolute_difference'),6:su('supporting_measurement/prior_label_check/one_sided_greater_p')})
 bm(M,'P0128',{1:ms('retrieved_rows'),2:ms('unique_source_blobs'),4:ms('maximum_absolute_mean_difference'),5:decl(1e-12,'measurement tolerance','repository/revision/recompute_compressors.py'),6:ms('agreement/0/spearman_rho'),7:ms('agreement/1/spearman_rho'),8:ms('agreement/2/spearman_rho'),9:ms('agreement/3/spearman_rho')})
 bm(M,'P0129',{1:su('supporting_measurement/negative_control/mean_did'),2:su('supporting_measurement/negative_control/n_pairs'),3:su('supporting_measurement/negative_control/bootstrap_ci_low'),4:su('supporting_measurement/negative_control/bootstrap_ci_high'),5:su('supporting_measurement/negative_control/sign_flip_two_sided_p'),7:su('supporting_measurement/negative_control/wilcoxon_one_sided_greater_p_ignores_cluster_dependence')})
 bm(M,'P0130',{1:su('supporting_measurement/insurance/analytic_expected_loss_aware'),2:su('supporting_measurement/insurance/analytic_expected_loss_blind'),3:su('supporting_measurement/insurance/analytic_relative_expected_loss_gap_percent')})
 bm(M,'P0137',{2:ps('training/zero_halstead_fraction',100),3:ps('holdout/zero_halstead_fraction',100)})
 seq(M,'P0139',[ps('holdout/n_positives'),ps('holdout/n_repositories')])
 # Supplement: direct crosschecks with source schemas, preserving every occurrence.
 seq(S,'P0004',[ps('training/n_rows'),ps('training/n_positives'),ps('training/n_repositories'),ps('holdout/n_rows'),ps('holdout/n_positives'),ps('holdout/n_repositories'),ps('training/n_unique_files'),ps('holdout/n_unique_files'),ps('holdout/n_positives'),ps('holdout/n_unique_positive_files'),ps('holdout/n_unique_advisory_ids')])
 bm(S,'P0005',{2:derived(ps('training/n_repositories')[0]+ps('holdout/n_repositories')[0],'repository/revision/results/prediction_summary.json','training+n_holdout repository counts')})
 seq(S,'P0008',[old(full,'parameters/min_loc'),old(full,'parameters/horizon_days'),old(full,'parameters/lookback_years'),old(full,'parameters/min_tag_gap_days'),ps('holdout/adjacent_gaps_below_730_days'),gapn('holdout'),ps('training/adjacent_gaps_below_730_days'),gapn('training')])
 bm(S,'P0009',{1:su('audit/total_records'),2:su('audit/accepted_records'),3:su('audit/ambiguous_records'),5:su('audit/quarantined_missing_path_records'),6:su('audit/path_complete_accepted_records'),7:su('audit/path_complete_distinct_advisory_ids'),8:su('audit/path_complete_accepted_records')})
 bm(S,'P0010',{1:su('experiment_inventory/script_count'),2:su('experiment_inventory/result_directory_count')});bm(S,'P0011',{2:su('experiment_inventory/script_count')});seq(S,'P0012',[su('experiment_inventory/script_count'),su('experiment_inventory/result_directory_count')])
 bm(S,'P0017',{6:ps('holdout/n_compression_mean_above_one'),7:ps('training/n_compression_mean_above_one')});bm(S,'P0023',{3:ps('holdout/zero_halstead_fraction',100),4:ps('training/zero_halstead_fraction',100)})
 bm(S,'P0027',{4:su('supporting_measurement/n_measurement_repositories'),5:su('supporting_measurement/compressor_agreement/2/spearman_rho'),6:su('supporting_measurement/compressor_agreement/2/mean_absolute_difference'),7:su('supporting_measurement/compressor_agreement/0/spearman_rho'),8:su('supporting_measurement/prior_label_check/high_mean'),9:su('supporting_measurement/prior_label_check/low_mean'),11:su('supporting_measurement/prior_label_check/one_sided_greater_p')})
 bm(S,'P0029',{3:su('supporting_measurement/n_measurement_repositories')})
 bm(S,'P0031',{1:ms('retrieved_rows'),2:ms('retrieved_snapshots'),3:ms('unique_source_blobs'),4:ms('license_notice_files'),6:ms('maximum_absolute_gzip_difference'),7:ms('maximum_absolute_mean_difference')})
 bm(S,'P0032',{2:ms('retrieved_rows')});bm(S,'P0035',{1:ms('agreement/0/spearman_rho'),2:ms('agreement/1/spearman_rho'),4:ms('agreement/3/spearman_rho'),5:ms('agreement/4/spearman_rho')});bm(S,'P0037',{2:ms('retrieved_rows')})
 bm(S,'P0042',{2:jf('prediction_estimator_settings.json','legacy_logistic/C'),3:jf('prediction_estimator_settings.json','legacy_logistic/tol'),4:jf('prediction_estimator_settings.json','legacy_logistic/max_iter'),5:jf('prediction_estimator_settings.json','revision_logistic/tol'),6:jf('prediction_estimator_settings.json','revision_logistic/max_iter'),7:opt('original','n_iter'),8:opt('tighter_tolerance','n_iter'),9:metric(C,'average_precision'),10:metric('lr_history_composite','average_precision'),11:metric('lr_history_conventional','average_precision'),12:cf('prediction_ablation_contrasts.csv',{'baseline':'lr_history_conventional','comparator':'lr_history_composite','metric':'average_precision'},'estimate'),13:opt('original','omega_coef_standardized'),14:opt('tighter_tolerance','omega_coef_standardized')})
 bm(S,'P0043',{1:n_specs,2:decl(3,'GBT conventional/composite/all-components specifications'),**{i:jf('prediction_estimator_settings.json','histogram_gradient_boosting/'+key) for i,key in [(3,'learning_rate'),(4,'max_leaf_nodes'),(6,'l2_regularization'),(7,'max_bins'),(8,'min_samples_leaf'),(9,'random_state'),(10,'tol'),(11,'n_iter_no_change'),(12,'max_iter')]},13:jf('prediction_estimator_settings.json','histogram_gradient_boosting/validation_fraction',100),14:cf('prediction_gbt_fit_details.csv',{'model':'gbt_history_conventional'},'iterations_performed'),15:cf('prediction_gbt_fit_details.csv',{'model':'gbt_history_composite'},'iterations_performed'),16:cf('prediction_gbt_fit_details.csv',{'model':'gbt_history_all_components'},'iterations_performed')})
 bm(S,'P0049',{6:countfile('repository/revision/results/prediction_metrics.csv',lambda d:len(d))})
 bm(S,'P0050',{**{i:band(C,b,'positives') for i,b in enumerate(bands,14)},**{i:band(C,b,'n') for i,b in enumerate(bands,17)},**{i:band(C,b,'score_prevalence_ratio') for i,b in enumerate(bands,22)}})
 bm(S,'P0051',{1:ps('bands/training_quartile_cutpoints/0'),2:ps('bands/training_quartile_cutpoints/1'),3:ps('bands/training_quartile_cutpoints/2'),6:decl(6,'G-1 cluster degrees of freedom'),7:ps('holdout/n_repositories')})
 bm(S,'P0053',{2:ps('holdout/n_repositories'),3:ps('parameters/bootstrap_replicates'),4:ps('dependence/file_advisory_components'),5:ps('dependence/positive_components'),6:ps('dependence/largest_component_rows'),7:ps('parameters/band_bootstrap_replicates'),8:ps('parameters/seed')})
 bm(S,'P0054',{1:derived(2**int(ps('holdout/n_repositories')[0]),'repository/revision/results/prediction_summary.json','2**holdout/n_repositories'),4:decl(8,'primary Holm family'),5:abla('n'),6:decl(4,'residual-trend family')})
 bm(S,'P0058',{10:sizediff(50),12:sizediff(100),14:ss('minimum_LOC_train_and_test_refit','100','lr_history_conventional','roc_auc'),15:ss('minimum_LOC_train_and_test_refit','100','lr_history_composite','roc_auc')})
 bm(S,'P0064',{2:su('supporting_measurement/insurance/analytic_expected_loss_aware')});bm(S,'P0065',{3:su('supporting_measurement/insurance/analytic_expected_loss_blind')})
 bm(S,'P0066',{1:su('supporting_measurement/insurance/analytic_relative_expected_loss_gap_percent'),7:su('supporting_measurement/insurance/released_100k_simulated_mean_aware'),8:su('supporting_measurement/insurance/released_100k_simulated_mean_blind'),9:su('supporting_measurement/insurance/released_100k_gaps_percent/VaR_90_gap_pct'),10:su('supporting_measurement/insurance/released_100k_gaps_percent/VaR_95_gap_pct'),11:su('supporting_measurement/insurance/released_100k_gaps_percent/VaR_99_gap_pct'),15:su('supporting_measurement/insurance/released_100k_gaps_percent/CVaR_99_gap_pct')})
 bm(S,'P0069',{2:su('intervention/accepted_rows'),3:su('intervention/matched_pairs'),4:su('intervention/matched_repository_counts/django-django'),5:su('intervention/matched_repository_counts/traefik-traefik'),6:su('intervention/matched_repository_counts/prometheus-prometheus'),7:su('intervention/matched_repository_counts/go-gitea-gitea'),8:su('intervention/treated_unique_commits'),9:su('intervention/treated_unique_files'),10:su('intervention/control_unique_files'),11:su('intervention/min_structure_drops_setting'),12:su('intervention/accepted_rows_with_no_decrease_in_any_screened_structure_metric'),13:su('intervention/matched_rows_with_lower_omega'),14:su('intervention/anchor_timing/1/median_hours_parent_to_commit'),15:su('intervention/anchor_timing/0/median_hours_parent_to_commit')})
 bm(S,'P0073',{1:su('intervention/matched_pairs')});bm(S,'P0075',{1:su('intervention/matched_pairs'),2:su('intervention/repositories'),6:countfile('repository/revision/results/supporting_intervention_effects.csv',lambda d:len(d))})
 bm(S,'P0077',{2:su('intervention/labels_by_horizon/1825/2/sum'),3:su('intervention/labels_by_horizon/1825/0/sum'),5:su('intervention/labels_by_horizon/730/2/sum'),6:su('intervention/labels_by_horizon/730/0/sum'),7:su('intervention/label_changes_at_730'),8:derived(4*su('intervention/matched_pairs')[0],'repository/revision/results/supporting_summary.json','4*matched_pairs'),11:su('intervention/calendar_window_audit/by_horizon/1825/anchor_rows_with_unelapsed_windows'),13:su('intervention/calendar_window_audit/by_horizon/1825/negative_anchor_rows_with_unelapsed_windows'),14:derived(su('intervention/matched_pairs')[0]-su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed')[0],'repository/revision/results/supporting_summary.json','matched_pairs - calendar-complete pairs'),17:su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed'),18:decl(4,'two roles times two periods')})
 bm(S,'P0081',{1:su('bootstrap_replicates'),2:su('intervention/structural_did/sign_patterns'),4:derived(2/su('intervention/structural_did/sign_patterns')[0],'repository/revision/results/supporting_summary.json','2 / exact sign patterns'),5:su('intervention/repositories'),6:decl(12,'six endpoints at two horizons'),7:decl(6,'intervention scoring endpoints'),11:su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed')})
 bm(S,'P0082',{1:balance('loc','treated_mean'),2:balance('loc','control_mean'),3:balance('loc','standardized_mean_difference'),4:balance('file_age_days','n_complete_pairs'),5:balance('file_age_days','treated_mean'),6:balance('file_age_days','control_mean'),7:balance('file_age_days','standardized_mean_difference'),8:cf('supporting_intervention_delta_correlations.csv',{'model':'baseline_plus_composite','horizon_days':1825,'endpoint':'absolute_error'},'spearman_delta_omega_vs_delta_error'),10:cf('supporting_intervention_delta_correlations.csv',{'model':'baseline_plus_composite','horizon_days':730,'endpoint':'absolute_error'},'spearman_delta_omega_vs_delta_error'),12:su('logit_decomposition/refit_checks/3/max_absolute_difference_from_saved_anchor_probability'),**{i:decomp(c) for i,c in enumerate(['did_structure','did_size','did_history_and_other','did_total_logit'],13)}})
 seq(S,'P0083',[su('supporting_measurement/negative_control/'+k) for k in ['n_pairs','n_security_events','n_clusters','mean_did','bootstrap_ci_low','bootstrap_ci_high','sign_flip_two_sided_p']])
 # Reviewer response: repeated paragraphs inherit the same semantic checks only
 # when their entire text is identical; mere numeric equality is never used.
 bm(R,'P0008',{2:su('audit/quarantined_missing_path_records')})
 seq(R,'P0044',[paired('repository','roc_auc','estimate'),decl(95,'95% percentile bootstrap interval'),paired('repository','roc_auc','ci_low'),paired('repository','roc_auc','ci_high'),paired('repository','average_precision','estimate'),paired('repository','average_precision','ci_low'),paired('repository','average_precision','ci_high'),pval('roc_auc','p_repository_swap'),pval('average_precision','p_repository_swap'),ps('holdout/n_repositories'),decl(8,'primary Holm family size')])
 seq(R,'P0048',[ps('holdout/n_positives'),metric(V,'positives_at_10'),ps('holdout/n_positives'),metric(C,'positives_at_10'),ps('holdout/n_positives'),decl(10,'recall k'),metric(V,'positives_at_100'),ps('holdout/n_positives'),metric(C,'positives_at_100'),ps('holdout/n_positives'),decl(100,'recall k'),metric(V,'positives_at_500'),ps('holdout/n_positives'),metric(C,'positives_at_500'),ps('holdout/n_positives'),decl(500,'recall k'),derived(metric(C,'positives_at_100')[0]-metric(V,'positives_at_100')[0],'repository/revision/results/prediction_metrics.csv','composite minus conventional positives_at_100'),decl(100,'recall k')])
 seq(R,'P0052',[metric('frozen_size','average_precision'),metric(C,'average_precision'),derived(metric('frozen_size','average_precision')[0]-metric(C,'average_precision')[0],'repository/revision/results/prediction_metrics.csv','size average_precision minus composite average_precision'),metric('frozen_size','average_precision'),metric('frozen_size','average_precision'),metric('frozen_history','roc_auc'),metric(V,'roc_auc')])
 seq(R,'P0056',[n_specs,decl(4,'four component features'),decl(3,'GBT feature bundles'),decl(2,'two conventional structural features'),decl(1,'single composite feature')])
 bm(R,'P0060',{2:sizediff(50),3:decl(50,'minimum_test_LOC threshold'),4:sizediff(100),5:decl(100,'minimum_test_LOC threshold')})
 seq(R,'P0064',[decl(10,'top 10 percent'),diag(C,'high','n_positive_rows'),diag(C,'high','n_unique_positive_files'),diag(C,'high','n_positive_rows')])
 seq(R,'P0072',[decl(10,'top 10 percent'),diag(V,'high','misses_top_10_percent'),diag(V,'high','n_positive_rows'),diag(V,'low','misses_top_10_percent'),diag(V,'low','n_positive_rows'),diag(C,'low','misses_top_10_percent'),diag(C,'low','n_positive_rows')])
 bm(R,'P0076',{3:band(C,bands[0],'score_prevalence_ratio'),4:band(C,bands[1],'score_prevalence_ratio'),5:band(C,bands[2],'score_prevalence_ratio'),6:band(V,bands[2],'score_prevalence_ratio'),7:bandci(C,'ci_low'),8:bandci(C,'ci_high')})
 seq(R,'P0088',[su('intervention/structural_did/mean_did'),su('intervention/matched_rows_with_lower_omega'),su('intervention/matched_pairs'),su('intervention/min_structure_drops_setting'),su('intervention/repositories')])
 bm(R,'P0097',{1:su('intervention/matched_pairs'),2:su('intervention/treated_unique_commits'),3:su('intervention/treated_unique_files'),4:su('intervention/repositories'),7:su('intervention/labels_by_horizon/1825/2/sum'),8:su('intervention/labels_by_horizon/1825/0/sum'),9:decl(1825,'legacy label horizon'),10:decl(730,'shorter label horizon'),11:su('intervention/calendar_window_audit/by_horizon/1825/anchor_rows_with_unelapsed_windows'),12:derived(4*su('intervention/matched_pairs')[0],'repository/revision/results/supporting_summary.json','4*matched_pairs'),14:decl(730,'shorter label horizon'),15:su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed'),18:su('intervention/repositories'),20:derived(2/su('intervention/structural_did/sign_patterns')[0],'repository/revision/results/supporting_summary.json','2/sign_patterns')})
 bm(R,'P0102',{2:su('supporting_measurement/prior_label_check/one_sided_greater_p'),3:su('supporting_measurement/n_measurement_repositories')})
 seq(R,'P0106',[su('supporting_measurement/n_measurement_repositories'),su('supporting_measurement/compressor_agreement/2/spearman_rho'),ms('retrieved_rows'),ms('retrieved_snapshots'),ms('agreement/0/spearman_rho'),ms('agreement/1/spearman_rho'),ms('agreement/2/spearman_rho'),ms('maximum_absolute_mean_difference')])
 bm(R,'P0110',{3:su('audit/quarantined_missing_path_records'),4:su('audit/path_complete_accepted_records'),5:su('audit/path_complete_distinct_advisory_ids')});bm(R,'P0135',{4:su('supporting_measurement/n_measurement_repositories')})
 seq(R,'P0144',[old(full,'holdout_weight_sensitivity/share_positive_auc_lift',100),old(full,'holdout_weight_sensitivity/share_positive_average_precision_lift',100),old(full,'holdout_weight_sensitivity/average_precision_lift_vs_baseline/median')])
 seq(R,'P0164',[coef,derived(np.exp(coef[0]),coef[1],'exp(omega_coef_standardized); settings=original'),*[cf('prediction_continuous_trends.csv',{'model':C,'outcome':'calibration_residual_y_minus_p'},col) for col in ['omega_coefficient_per_holdout_sd','ci_low','ci_high','p_cluster_t']]])
 seq(R,'P0185',[ps('training/n_positives'),ps('training/n_rows'),ps('training/prevalence',100),ps('holdout/n_positives'),ps('holdout/n_rows'),ps('holdout/prevalence',100),cf('prediction_metrics.csv',{'model':V},'brier_skill_oracle',100),cf('prediction_metrics.csv',{'model':C},'brier_skill_oracle',100)])
 bm(R,'P0189',{1:su('supporting_measurement/negative_control/mean_did'),2:su('supporting_measurement/negative_control/bootstrap_ci_low'),3:su('supporting_measurement/negative_control/bootstrap_ci_high'),4:su('supporting_measurement/negative_control/sign_flip_two_sided_p'),6:su('supporting_measurement/negative_control/wilcoxon_one_sided_greater_p_ignores_cluster_dependence')})
 bm(R,'P0202',{6:diag(C,'low','miss_rate_top_10_percent'),7:diag(C,'low','misses_top_10_percent'),8:diag(C,'low','n_positive_rows')})
 bm(R,'P0206',{2:old(full,'parameters/horizon_days'),4:old(first,'n_holdout_repos'),5:old(first,'n_holdout_positive_files'),6:old(first,'models/baseline_plus_composite/roc_auc'),7:old(first,'models/baseline_history_plus_structure/roc_auc'),8:old(six,'n_holdout_repos'),9:old(six,'models/baseline_plus_composite/roc_auc'),10:old(six,'models/baseline_history_plus_structure/roc_auc'),11:ps('holdout/n_repositories')})
 bm(R,'P0211',{3:ps('holdout/n_rows'),4:ps('holdout/n_unique_files'),5:ps('holdout/n_positives'),6:ps('holdout/n_unique_positive_files')});bm(R,'P0227',{2:ps('holdout/n_repositories')})
 bm(R,'P0231',{2:effect(1825,'absolute_error','mean_did'),3:effect(1825,'absolute_error','effect_percent_of_treated_pre'),4:effect(1825,'absolute_error','treated_pre_mean'),5:su('intervention/matched_pairs')});bm(R,'P0272',{1:ps('holdout/n_positives')});bm(R,'P0301',{1:su('intervention/repositories')})
 # Upper-bound claims are comparisons, not rounding claims.
 for doc,loc,idx,operator in [(M,'P0128',4,'<='),(M,'P0128',9,'>='),(S,'P0082',12,'<='),(R,'P0106',8,'<=')]:
  r=occmap[(doc,loc,idx)];ok=float(r['value_in_file'])<=r['numeric_value'] if operator=='<=' else float(r['value_in_file'])>=r['numeric_value']
  r.update(match='yes' if ok else 'no',status='VERIFIED' if ok else 'MISMATCH',transformation='Check inequality: source '+operator+' stated bound',note='The text says within/above; checked as an inequality, not as nearest-decimal rounding.')
 # Copy only checks of identical whole paragraphs, not similar prose or values.
 bytext={}
 for r in rows:
  if r['status'] in ('VERIFIED','MISMATCH'):bytext[(r['context'],r['token_index'])]=r
 for r in rows:
  donor=bytext.get((r['context'],r['token_index']))
  if donor and r['status'] not in ('VERIFIED','MISMATCH'):
   for k in ['value_in_file','file_path','source_locator','transformation','match','status','note']:r[k]=donor[k]
 # Remaining numerical findings (settings and prose quantifiers are categorized below).
 bm(M,'P0093',{1:metric('frozen_size','average_precision'),2:metric('frozen_size','positives_at_100'),3:ps('holdout/n_positives'),5:decl(100,'recall k'),6:metric(C,'average_precision'),7:metric(C,'positives_at_100'),8:ps('holdout/n_positives'),9:metric('frozen_size','roc_auc'),10:derived(metric('frozen_size','average_precision')[0]-metric(C,'average_precision')[0],'repository/revision/results/prediction_metrics.csv','size average_precision minus composite average_precision'),11:metric('frozen_history','roc_auc')})
 seq(M,'P0094',[metric(V,'brier_score'),metric(C,'brier_score'),metric('constant_holdout_prevalence_oracle','brier_score'),metric('constant_training_prevalence','brier_score'),cf('prediction_metrics.csv',{'model':V},'brier_skill_oracle',100),cf('prediction_metrics.csv',{'model':C},'brier_skill_oracle',100),metric(C,'score_prevalence_ratio'),cf('prediction_metrics.csv',{'model':'frozen_size'},'brier_skill_oracle',100)])
 z=pd.read_csv(src/'repository/revision/results/prediction_legacy_refit_agreement.csv');maxerr=derived(z.max_absolute_score_difference.max(),'repository/revision/results/prediction_legacy_refit_agreement.csv','maximum(max_absolute_score_difference)');bm(M,'P0095',{1:maxerr});r=occmap[(M,'P0095',1)];r.update(match='yes' if r['numeric_value']>=maxerr[0] else 'no',status='VERIFIED' if r['numeric_value']>=maxerr[0] else 'MISMATCH',transformation='Check source <= stated upper bound')
 e24='e24_external_quantification_failure__expanded7_with_gitea__audited_v1'
 gapjson=json.loads((src/f'repository/data/results/{e24}/summary.json').read_text())
 gapkey=next(k for k in gapjson['gaps'] if k.startswith('baseline_plus_composite:') and 'top25' in k and k.endswith(':repo'))
 def gapci(i):return [float(gapjson['gaps'][gapkey]['ci_95'][i]),f'repository/data/results/{e24}/summary.json','gaps/'+gapkey+'/ci_95/'+str(i),'']
 bm(M,'P0114',{3:gapci(0),4:gapci(1)});bm(R,'P0068',{1:gapci(0),2:gapci(1)})
 corrfile='repository/data/results/e03_cve/correlations.json';corr=json.loads((src/corrfile).read_text())
 bm(M,'P0127',{7:[corr['composite_score_vs_cve_density']['spearman_rho'],corrfile,'composite_score_vs_cve_density/spearman_rho',''],8:[corr['composite_score_vs_mean_cvss']['spearman_rho'],corrfile,'composite_score_vs_mean_cvss/spearman_rho','']})
 e23='e23_external_intervention_mechanism__expanded7_no_gitea__audited_v1';e25='e25_external_intervention_long_horizon__expanded7_no_gitea__h1825_v1'
 bm(S,'P0010',{7:old(e23,'n_matched_pairs'),8:old(e23,'n_positive_pair_rows'),9:old(e23+'__strong3of4','n_matched_pairs'),10:decl(1825,'legacy intervention horizon'),12:old(e25,'n_positive_pair_rows'),13:old(e25+'__strong3of4','n_positive_pair_rows')})
 def insurance(file,key):
  path='repository/data/results/e05_insurance/'+file;z=json.loads((src/path).read_text())
  for k in key.split('/'):z=z[k]
  return [float(z),path,key,'']
 bm(S,'P0060',{2:insurance('simulation_result.json','n_firms'),3:su('supporting_measurement/n_measurement_repositories'),9:insurance('simulation_result.json','opacity_distribution/min'),10:insurance('simulation_result.json','opacity_distribution/max')})
 bm(S,'P0066',{2:insurance('simulation_result.json','n_simulations'),3:insurance('convergence_check.json','n_simulations'),6:insurance('convergence_check.json','n_simulations')});bm(M,'P0130',{4:insurance('convergence_check.json','n_simulations'),6:insurance('simulation_result.json','n_simulations'),8:insurance('convergence_check.json','n_simulations')})
 # Setting counts have sources distinct from empirical estimates.
 bm(M,'P0068',{7:su('intervention/structural_did/sign_patterns'),8:su('intervention/repositories'),10:derived(2/su('intervention/structural_did/sign_patterns')[0],'repository/revision/results/supporting_summary.json','2/sign_patterns'),11:decl(6,'intervention scoring endpoints','repository/revision/reanalyze_supporting.py'),14:decl(12,'six endpoints times two horizons','repository/revision/reanalyze_supporting.py')})
 seq(M,'P0085',[ps('parameters/bootstrap_replicates'),ps('holdout/n_repositories'),decl(10,'ECE number of rank bins')])
 bm(M,'P0088',{4:ps('holdout/n_repositories')});seq(M,'P0091',[derived(2**int(ps('holdout/n_repositories')[0]),'repository/revision/results/prediction_summary.json','2**holdout/n_repositories'),decl(8,'primary endpoint family')])
 bm(M,'P0121',{3:su('intervention/repositories')});bm(S,'P0053',{1:ps('parameters/bootstrap_replicates')});bm(S,'P0056',{1:ps('holdout/n_repositories')})
 # Proportional effect, grouping cut points and formulas are method definitions;
 # they are explicitly NOT presented as estimates from result files.
 method_paragraphs={M:{'P0041','P0042','P0043','P0044','P0051','P0052','P0053','P0054','P0059','P0060','P0061','P0064','P0065','P0066','P0107','P0110','P0117'},S:{'P0017','P0019','P0020','P0022','P0025','P0026','P0041','P0045','P0047','P0049','P0050','P0051','P0058','P0061','P0062','P0063','P0064','P0065','P0070','P0073','P0075','P0079'},R:{'P0018','P0084','P0172','P0293'}}
 language_words={'first','second','third','one','two','three','four','zero'}
 for r in rows:
  if r['status']!='UNRESOLVED':continue
  text=r['context'];token=str(r['value_in_text']).lower();loc=r['location'];doc=r['document']
  if re.search(r'(?:SHA|UTF)-$',text[max(0,r['char_start']-4):r['char_start']]) or text.startswith(('Reviewer 1','Reviewer 2')) or (doc==R and loc=='P0040'):
   r.update(status='IDENTIFIER_NOT_ESTIMATE',match='not applicable',note='Algorithm/encoding/reviewer identifier, not a reported estimate.')
  elif re.search(r'Sections?\s+[\d.–-]*$',text[max(0,r['char_start']-15):r['char_start']]) or (doc==M and loc=='P0187') or (doc==R and loc=='P0002'):
   r.update(status='IDENTIFIER_NOT_ESTIMATE',match='not applicable',note='Section, SDG or manuscript identifier; not a result-file value.')
  elif (loc in method_paragraphs.get(doc,set())) or (r['location'].startswith('T') and ('.R001.' in loc or loc in ['T04.R007.C01','T04.R008.C01','T04.R009.C01','T05.R003.C01','T05.R004.C01','T05.R005.C01','T05.R008.C01','T05.R009.C01'])):
   r.update(status='METHOD_DEFINITION',match='not applicable',note='Declared formula, endpoint label, confidence level, cutpoint, grouping rule or model configuration, not an estimated result. Do not interpret as independently verified against outcome data.')
  elif token in language_words:
   r.update(status='PROSE_QUANTIFIER',match='not applicable',note='Ordinal, hypothesis enumeration, algebraic constant or ordinary-language quantifier; no standalone empirical estimate. Associated substantive claim is evaluated in claims_and_promises.csv.')
  elif doc==R and loc=='P0251':r.update(status='BIBLIOGRAPHIC_MENTION',match='not applicable',note='Reference year, checked via the citation/entry audit.')
 # Date/horizon references are explicit design/provenance statements.
 date_locs={M:{'P0068','P0124','P0118','P0121','P0135'},S:{'P0077','P0082'},R:{'P0097','P0099','P0180','P0182','P0301'}}
 for r in rows:
  if r['status']=='UNRESOLVED' and r['location'] in date_locs.get(r['document'],set()) and r['numeric_value'] in [5,730,1825,12,2026,29,2028,30,2025]:
   r.update(status='DESIGN_DATE_OR_HORIZON',match='not applicable',file_path='repository/revision/results/supporting_summary.json',source_locator='intervention/calendar_window_audit or labels_by_horizon',note='Calendar comparison date, horizon definition or endpoint date. Distinct from a computed loss estimate; calendar maturity is not ascertainment completeness.')
 # Some source settings are not in the CSV/JSON outputs; retain a transparent list.
 source_setting_locs={M:{'P0125','P0113','P0114'},R:{'P0068','P0097','P0180','P0223'},S:{'T03.R002.C02','T03.R003.C02','T03.R008.C02','P0031','P0056','P0060','P0066','P0081','P0086'}}
 for r in rows:
  if r['status']=='UNRESOLVED' and r['location'] in source_setting_locs.get(r['document'],set()):
   r.update(status='SETTING_NOT_RESULT_FIELD',match='not applicable',note='Design constant, historical gate, simulation seed or comparison level declared in text/source code; not an estimated study finding in the selected results.')
 # Propagate identical paragraph checks including newly bound historical intervals.
 bytext={}
 for r in rows:
  if r['status']!='UNRESOLVED':bytext[(r['context'],r['token_index'])]=r
 for r in rows:
  donor=bytext.get((r['context'],r['token_index']))
  if donor and r['status']=='UNRESOLVED':
   for k in ['value_in_file','file_path','source_locator','transformation','match','status','note']:r[k]=donor[k]

 for doc,loc in [(M,'P0088'),(R,'P0076'),(R,'P0168')]:
  for r in rows:
   if r['document']==doc and r['location']==loc and r['status']=='UNRESOLVED':r.update(status='METHOD_DEFINITION',match='not applicable',note='Confidence level or algebraic unit constant, not an estimated result.')
 # Independent spot-review corrections: empirical repetitions retain empirical bindings.
 bm(R,'P0223',{1:gapci(0),2:gapci(1)})
 eff=pd.read_csv(src/'repository/revision/results/supporting_intervention_effects.csv')
 holm=eff.loc[eff['holm_p_primary_12_tests'].notna(),'holm_p_primary_12_tests']
 assert len(holm)==12 and holm.nunique()==1
 bm(S,'P0081',{9:derived(holm.iloc[0],'repository/revision/results/supporting_intervention_effects.csv','all 12 nonmissing holm_p_primary_12_tests values checked identical')})
 bytext={(r['context'],r['token_index']):r for r in rows if r['status'] in ('VERIFIED','MISMATCH')}
 for r in rows:
  donor=bytext.get((r['context'],r['token_index']))
  if donor and r['status'] not in ('VERIFIED','MISMATCH'):
   for k in ['value_in_file','file_path','source_locator','transformation','match','status','note']:r[k]=donor[k]
 # Hardcoded method declarations are not numerical verification of a source file.
 for r in rows:
  if str(r['transformation']).startswith('declared setting or mathematical identity'):
   r.update(category='method_definition',status='METHOD_DEFINITION',match='not applicable',file_path='',source_locator='',value_in_file='',note='Method constant declared in document; not counted as a checked empirical field. No claim that a hardcoded expectation independently verifies source code.')
 for loc,idx in [('P0045',1),('P0060',6),('P0073',5)]:
  occmap[(S,loc,idx)].update(status='METHOD_DEFINITION',match='not applicable',category='method_definition',note='Lower boundary of a mathematical interval, not a bibliographic citation.')
 tailfile='repository/data/results/e24_external_quantification_failure__expanded7_with_gitea__audited_v1/positive_failure_frame.csv'
 tail=pd.read_csv(src/tailfile)
 bm(M,'P0113',{1:derived(len(tail[['repo','snapshot_key','file_path']].drop_duplicates()),tailfile,'distinct repo/snapshot_key/file_path count'),2:derived(len(tail[['repo','file_path']].drop_duplicates()),tailfile,'distinct repo/file_path count')})
```


## code/task_d_integrity.py

```python
#!/usr/bin/env python3
"""Audit v2 package integrity, citation resolution, promise coverage and figure provenance.
Exploratory document audit, not a fresh validation study. Does not modify inputs.
"""
from __future__ import annotations
import argparse, hashlib,json,re,zipfile,sys
from pathlib import Path
from collections import Counter,defaultdict
import pandas as pd
from pypdf import PdfReader
from task_d_audit import blocks,sha,csvwrite,DOC_NAMES,DEFAULT_ROOT

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=DEFAULT_ROOT);a=p.parse_args();root=a.root.resolve();src=root/'inputs/blinded_package';out=root/'results/task_d';out.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((root/'inputs/source_sha256.json').read_text());assert all(sha(src/k)==v for k,v in manifest.items()),'Source changed'
 checks=[]
 for line in (src/'SHA256SUMS.txt').read_text().splitlines():
  digest,rel=line.split(None,1);rel=rel.lstrip('*').strip();actual=sha(src/rel) if (src/rel).is_file() else ''
  checks.append({'file':rel,'expected_sha256_in_supplied_manifest':digest,'actual_sha256':actual,'match':'yes' if digest==actual else 'no'})
 csvwrite(out/'supplied_manifest_checks.csv',checks)
 sourceaudit=pd.read_csv(src/'reports/reference_audit_blinded.csv').fillna('')
 refrows=[];citrows=[];formatrows=[];figrows=[];unicode_rows=[]
 for name in DOC_NAMES:
  bs=blocks(src/'submission'/f'{name}.docx');refmap={}
  for b in bs:
   m=re.match(r'^\[(\d+)\]\s*(.*)',b['text'])
   if m:refmap[int(m.group(1))]=(b,m.group(2))
  # Reference number expansion resolves every bracketed in-text citation.
  for b in bs:
   if re.match(r'^\[\d+\]',b['text']):continue
   for m in re.finditer(r'\[(\d+(?:(?:\s*[,–-]\s*)\d+)*)\]',b['text']):
    expanded=[]
    for x in m.group(1).split(','):
     bits=re.split('[–-]',x)
     expanded.extend(range(int(bits[0]),int(bits[1])+1) if len(bits)>1 else [int(bits[0])])
    for n in expanded:
     citrows.append({'document':name,'location':b['location'],'section':b['section'],'citation_number':n,'citation_token':m.group(),'resolves':'yes' if n in refmap else 'no','reference':refmap[n][1] if n in refmap else '', 'context':b['text']})
  for n,(b,entry) in refmap.items():
   # Compare full normalized entry to the bundled prior publisher-checked registry.
   def norm(t):return re.sub(r'[\W_]+','',str(t)).lower()
   candidates=sourceaudit[sourceaudit['Verified IEEE entry'].map(norm)==norm(entry)]
   used=sum(1 for c in citrows if c['document']==name and c['citation_number']==n)
   refrows.append({'document':name,'reference_number':n,'location':b['location'],'entry':entry,'intext_occurrences':used,'prior_registry_exact_entry_match':'yes' if len(candidates)==1 else 'no','prior_registry_key':candidates.iloc[0]['Key'] if len(candidates)==1 else '', 'prior_registry_main_number':str(candidates.iloc[0]['Main no.']) if len(candidates)==1 else '', 'verification_status':'ENTRY_UNCHANGED_FROM_INCLUDED_PRIOR_AUDIT' if len(candidates)==1 else 'REQUIRES_SEPARATE_VERIFICATION','scope':'Checks transcription against included prior audit, not a new independent full-text/publisher verification.'})
  pdf=PdfReader(src/'submission'/f'{name}.pdf');pdftext='\n'.join(pg.extract_text() or '' for pg in pdf.pages);(out/(name+'_pdf_text.txt')).write_text(pdftext)
  mdtext=(src/'submission'/f'{name}.md').read_text();title=bs[0]['text']
  normsimple=lambda s:re.sub(r'[^A-Za-z0-9]','',s).lower()
  formatrows.append({'document':name,'docx_sha256':sha(src/'submission'/f'{name}.docx'),'pdf_sha256':sha(src/'submission'/f'{name}.pdf'),'markdown_sha256':sha(src/'submission'/f'{name}.md'),'pdf_pages':len(pdf.pages),'title_matches_pdf':normsimple(title) in normsimple(pdftext),'title_matches_markdown':normsimple(title) in normsimple(mdtext),'scope':'Title and selected explicit findings; not a claim of full typography/visual certification.'})
  # Embedded figure bytes must map to named released plots; no reading values off pixels.
  known={sha(p):str(p.relative_to(src)) for p in (src/'repository/revision/figures').glob('*') if p.is_file()}
  with zipfile.ZipFile(src/'submission'/f'{name}.docx') as z:
   for file in z.namelist():
    if file.startswith('word/media/'):
     digest=hashlib.sha256(z.read(file)).hexdigest();figrows.append({'document':name,'embedded_part':file,'sha256':digest,'source_plot':known.get(digest,''),'byte_match':'yes' if digest in known else 'no','scope':'Exact figure-byte provenance. Raster axis ticks are graphical scales; study estimates must be checked through corresponding numeric tables/figure data. This does not OCR or certify every raster glyph.'})
  for b in bs:
   for m in re.finditer(r'[₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+',b['text']):
    unicode_rows.append({'document':name,'location':b['location'],'token':m.group(),'context':b['text'],'status':'MATHEMATICAL_NOTATION_OR_SCIENTIFIC_EXPONENT','note':'Scientific powers are incorporated in the main ledger; subscript logarithm bases, powers and quantile labels are also inventoried here.'})
 repair=sourceaudit[sourceaudit['Supplement no.'].astype(str).str.strip()!=''].copy()
 repair['Supplement no.']=pd.to_numeric(repair['Supplement no.'])
 repair=repair.sort_values('Supplement no.')
 repair.to_csv(out/'supplement_citation_repair_map.csv',index=False,encoding='utf-8-sig')
 (out/'proposed_missing_supplement_references.md').write_text('# Proposed restoration of the missing local supplement bibliography\n\nThis is a repair proposal only. The supplied manuscript, supplement and reported results have not been edited. Entries below are recovered from the included prior reference audit, not presented as newly independently verified.\n\n'+'\n\n'.join('['+str(int(z['Supplement no.']))+'] '+z['Verified IEEE entry'] for _,z in repair.iterrows())+'\n')
 csvwrite(out/'reference_entry_audit.csv',refrows);csvwrite(out/'intext_citation_resolution.csv',citrows);csvwrite(out/'document_format_inventory.csv',formatrows);csvwrite(out/'embedded_figure_provenance.csv',figrows);csvwrite(out/'unicode_math_notation.csv',unicode_rows)
 # All comment IDs in response versus supplied previous tracker register.
 expected=json.loads((src/'reports/comments_raw.json').read_text());response=blocks(src/'submission/Response_to_Reviewers.docx');idmap={}
 for b in response:
  m=re.match(r'^([ER][12]?-\S+) —',b['text'])
  if m:idmap[m.group(1)]=b['location']
 cov=[{'comment_id':e['id'],'topic':e['topic'],'found_in_v2_response':e['id'] in idmap,'v2_location':idmap.get(e['id'],''),'included_tracker_source':'reports/comments_raw.json','note':'Deadline item is administrative; manuscript does not need a scientific result for it.' if e['id']=='E-07' else ''} for e in expected]
 csvwrite(out/'response_comment_coverage.csv',cov)
 # Track source workbook without authoring or altering it.
 from xml.etree import ElementTree as ET
 words=[]
 xn={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 with zipfile.ZipFile(src/'submission/Editor_Response_Tracker.xlsx') as z:
  shared=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   shared=[''.join(t.text or '' for t in el.iter() if t.tag.endswith('}t')) for el in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  names=[el.attrib['name'] for el in ET.fromstring(z.read('xl/workbook.xml')).find('m:sheets',xn)]
  for i,sn in enumerate(names,1):
   for c in ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('.//m:c',xn):
    value=c.find('m:v',xn)
    if c.attrib.get('t')=='s' and value is not None:value=shared[int(value.text)]
    elif c.attrib.get('t')=='inlineStr':value=''.join(t.text or '' for t in c.iter() if t.tag.endswith('}t'))
    else:continue
    words.append((sn,c.attrib.get('r',''),value))
 tracker=[]
 for sn,loc,value in words:
  if any(k in value for k in ['Structural Opacity and Prediction Error','No independent human audit','28 numbered','26 distinct','CKU','E-07','line','page']):
   tracker.append({'sheet':sn,'cell':loc,'value':value,'scope':'Selected tracker cells for version comparison; no assumption that every cell remained unchanged.'})
 csvwrite(out/'tracker_selected_cells.csv',tracker)
 # Recompute endpoint/outcome count for e24 instead of relying on reported label.
 tail=pd.read_csv(src/'repository/data/results/e24_external_quantification_failure__expanded7_with_gitea__audited_v1/positive_failure_frame.csv')
 core={'e24_tail_export_rows':len(tail),'e24_tail_export_columns':list(tail.columns)}
 (out/'tail_export_inventory.json').write_text(json.dumps(core,indent=2)+'\n')
 # Compute language-support audit from immutable frozen panels.
 panel_dir=src/'repository/data/results/e20_external_replication__expanded7_with_gitea__audited_v1'
 train=pd.read_csv(panel_dir/'train_file_level_dataset.csv');test=pd.read_csv(panel_dir/'holdout_file_level_dataset.csv')
 language_rows=[]
 for split,d in [('training',train),('holdout',test)]:
  for suffix,g in d.groupby('suffix',dropna=False):language_rows.append({'split':split,'suffix':suffix,'rows':len(g),'positive_rows':int(g['label'].sum()),'seen_in_training':suffix in set(train.suffix)})
 csvwrite(out/'language_support.csv',language_rows)
 unseen={'training_suffixes':sorted(train.suffix.unique().tolist()),'holdout_suffixes':sorted(test.suffix.unique().tolist()),'holdout_rows':len(test),'holdout_rows_with_unseen_suffix':int((~test.suffix.isin(train.suffix)).sum()),'interpretation':'All holdout suffix categories are unseen at training. Target-language-specific coefficients/interactions cannot be estimated from the frozen training panel. Ignoring unknown one-hot levels is pooled extrapolation, not language-specific adjustment.'}
 (out/'language_support.json').write_text(json.dumps(unseen,indent=2)+'\n')
 # Scope and promises: manually specified, checkable clauses with explicit targets.
 promises=[
  ('D-P11','high','Manuscript P0044/P0140; proposed Task A2','Language adjustment in external prediction','results/task_d/language_support.csv; repository/revision/results/prediction_estimator_settings.json','NON_IDENTIFIABLE_TARGET_LANGUAGE_INTERACTIONS','Every holdout suffix is absent from training. Unknown one-hot categories are ignored by the released encoder. Python/Go-specific spline interactions cannot be learned from the available C/C++ training panel; report pooled extrapolation or supply training data for target languages.'),
  ('D-P00','critical','Supplement S1–S3, citations [1]–[11]','Numbered citations are supplied without a bibliography','submission/Supplementary_Methods_and_Results.docx; reports/reference_audit_blinded.csv','MISSING_REFERENCES','The v2 supplement ends at S6 and contains no reference list. Its citations retain local numbering; interpreting them using the main bibliography produces incorrect attributions (e.g. Shannon [4] would point to Knight). Restore the local numbered bibliography or consistently renumber every supplement citation against the main list.'),
  ('D-P01','high','Response P0006','Every predictive comparison now has paired repository and file/advisory bootstrap intervals, score-swap tests and Holm adjustment','repository/revision/results/prediction_ablation_contrasts.csv','OVERBROAD','Paired file/advisory contrasts are reported for the original comparison; the ablation-contrast file contains repository intervals only. Individual model linked intervals are not paired linked intervals for every contrast.'),
  ('D-P02','high','Response P0260','The revised occurrence ledger records the supported claim and verified source for every citation','reports/revised_intext_citation_audit.csv; reports/reference_audit_blinded.csv','STALE','Bundled reports are declared to describe the earlier documents. The new main reference [3] shifts later main numbers. Regenerate the occurrence/claim ledger for v2; resolving citations alone does not establish claim support.'),
  ('D-P03','info','Response P0014','An Excel tracker with the same identifiers is supplied','submission/Editor_Response_Tracker.xlsx; reports/comments_raw.json','ADMINISTRATIVE_DIFFERENCE','The response and supplied updated tracker cover the reviewer IDs. E-07 in the previous register concerns the submission deadline and is absent from the v2 response; this is administrative, not an omitted scientific reviewer point. Source reports explicitly describe the earlier documents.'),
  ('D-P04','high','Manuscript P0029; Supplement S1b','Version history dates each analytic decision; weights before any external holdout result existed','Supplement Table S1b; repository/data/results/e20*/summary.json','PARTLY_VERIFIABLE','Attached historical outcomes support the changing holdout, but this blinded archive has no .git objects or authenticated commit timeline. Commit dates can establish when something was committed, not prove when a decision was made or which uncommitted results were already seen.'),
  ('D-P05','medium','Manuscript P0028; Supplement P0003','Released files are byte-identical to public code repository','repository/revision/results/supporting_input_sha256.csv','SCOPE_AMBIGUOUS','This can apply to selected original panels, not all newly created revision files. Internal SHA256SUMS also predates v2 document changes. State the exact input scope and publish an updated manifest.'),
  ('D-P06','high','Manuscript P0007/P0021/P0142; Response P0005/P0080/P0193/P0310','All three predictions fail; failure refutes this operationalization','repository/revision/results/prediction_primary_paired_intervals.csv; supporting_summary.json','CLAIM_STRONGER_THAN_EVIDENCE','P1 intervals include meaningful positive gains and no equivalence test rejects such gains. P3 did not reliably reduce opacity and does not identify a causal effect. Lack of support is not a joint falsification.'),
  ('D-P07','high','Manuscript P0021/P0105/P0142','P2 requires miscalibration specific to high opacity; assessed as absence of underprediction','repository/revision/results/prediction_opacity_bands.csv; prediction_opacity_band_intervals.csv','ESTIMAND_DRIFT','Miscalibration is two-sided. A ratio above one is overprediction, which is also miscalibration. Absence of mean underprediction does not refute all opacity-specific calibration failures; a joint interaction or differential calibration endpoint is required.'),
  ('D-P08','high','Manuscript P0144','Residual miscalibration after flexible controls is a prediction reducible explanations do not share','Manuscript P0144','UNIDENTIFIED_THEORETICAL_CLAIM','Finite residual patterns also follow from omitted variables, concept shift, measurement error, imperfect model classes and computational budgets. The suggested design does not establish irreducibility by itself.'),
  ('D-P09','medium','Manuscript P0183 / AI statement','The author reviewed the analyses, sources and interpretations','Manuscript declaration table T11','AUTHOR_ATTESTATION_REQUIRED','This package cannot establish what the author personally executed or reviewed. The statement should describe actual completed author review, including the later Claude revision when required by journal policy.'),
  ('D-P10','medium','Manuscript P0037; Response P0110/P0197','No item-level record of manual review exists; no second rater assessed mappings','repository/revision/results/supporting_summary.json audit/agreement_reason','PROVENANCE_SCOPE','Supplied files contain no such record. Absence from the archive cannot establish that no human review ever occurred. Ask author to confirm factual history; do not invent ratings.'),
 ]
 csvwrite(out/'claims_and_promises.csv',[dict(zip(['issue_id','severity','location','claim','evidence_path','status','assessment'],r)) for r in promises])
 summ={'analysis_status':'(a) exploratory document/package audit','script':'code/task_d_integrity.py','supplied_manifest_entries':len(checks),'supplied_manifest_mismatches':sum(x['match']=='no' for x in checks),'references':len(refrows),'reference_entries_unchanged_from_prior_registry':sum(r['prior_registry_exact_entry_match']=='yes' for r in refrows),'intext_citation_occurrences':len(citrows),'unresolved_intext_citations':sum(r['resolves']=='no' for r in citrows),'response_comment_ids':len(idmap),'previous_register_comment_ids':len(expected),'missing_response_comment_ids':[r['comment_id'] for r in cov if not r['found_in_v2_response']],'figure_parts':len(figrows),'figure_parts_matching_released_bytes':sum(r['byte_match']=='yes' for r in figrows),'python':sys.version,'claims_and_promises_issues':len(promises),'source_write_policy':'No input modified. New outputs only.'}
 (out/'integrity_summary.json').write_text(json.dumps(summ,indent=2)+'\n');print(json.dumps(summ,indent=2))
if __name__=='__main__':main()
```


## code/task_d_pdf_locators.py

```python
#!/usr/bin/env python3
"""Map authoritative DOCX paragraphs to supplied PDF printed line numbers where exact.
Generated layout numbers do not count as study estimates. A failed exact match stays blank.
"""
from pathlib import Path
import argparse,json,re,unicodedata
from pypdf import PdfReader
from task_d_audit import DEFAULT_ROOT,DOC_NAMES,blocks,csvwrite

def norm(s):return ''.join(c.lower() for c in unicodedata.normalize('NFKC',s) if c.isalnum())
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=DEFAULT_ROOT);a=p.parse_args();root=a.root;src=root/'inputs/blinded_package';out=root/'results/task_d'
 maps=[];all_lines=[]
 for name in DOC_NAMES:
  reader=PdfReader(src/'submission'/f'{name}.pdf');allspans=[]
  for pi,page in enumerate(reader.pages,1):
   spans=[]
   def visitor(t,cm,tm,font,size):
    if t.strip():spans.append({'x':float(tm[4]),'y':float(tm[5]),'text':t.strip(),'page':pi})
   page.extract_text(visitor_text=visitor)
   linenums=[x for x in spans if x['x']<80 and x['text'].isdigit()] if name==DOC_NAMES[0] else []
   body=[x for x in spans if x not in linenums]
   for s in body:
    nearest=min(linenums,key=lambda l:abs(l['y']-s['y'])) if linenums else None
    s['printed_line']=int(nearest['text']) if nearest is not None and abs(nearest['y']-s['y'])<2 else ''
    allspans.append(s)
    all_lines.append({'document':name,**s})
  blob='';positions=[]
  for s in allspans:
   part=norm(s['text']);blob+=part;positions.extend([(s['page'],s['printed_line'])]*len(part))
  for b in blocks(src/'submission'/f'{name}.docx'):
   target=norm(b['text']);ix=blob.find(target) if target else -1
   unique=ix>=0 and blob.find(target,ix+1)<0
   hit=positions[ix:ix+len(target)] if unique else []
   pp=sorted(set(x[0] for x in hit));ll=sorted(set(x[1] for x in hit if x[1]!=''))
   maps.append({'document':name,'location':b['location'],'section':b['section'],'pdf_pages':','.join(map(str,pp)),'pdf_printed_line_start':min(ll) if ll else '', 'pdf_printed_line_end':max(ll) if ll else '', 'match':'exact unique normalized-text match' if unique else 'no unique exact match; use DOCX block locator','text':b['text']})
 csvwrite(out/'pdf_text_positions.csv',all_lines);csvwrite(out/'document_pdf_locators.csv',maps)
 print(json.dumps({'script':'code/task_d_pdf_locators.py','blocks':len(maps),'blocks_with_unique_pdf_text_match':sum(m['match'].startswith('exact') for m in maps),'blocks_with_printed_line_number':sum(bool(m['pdf_printed_line_start']) for m in maps),'main_discrepancy_locator':[m for m in maps if m['document']==DOC_NAMES[0] and m['location']=='P0029']},indent=2))
if __name__=='__main__':main()
```


## code/task_d_report.py

````python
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
````


## code/verify_package.py

```python
#!/usr/bin/env python3
"""Verify immutable inputs, analysis lineage and the delivered follow-up package.

Run without flags for a read-only check. --write-report writes the verification
receipt before the release SHA256SUMS file is generated. This does not rerun
scientific analyses or certify undocumented historical events.
"""
from __future__ import annotations
import argparse, ast, csv, hashlib, json, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
EXPECTED_INPUT_MANIFEST='608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(name):return json.loads((ROOT/name).read_text())
def rows(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--write-report',action='store_true');args=ap.parse_args()
    checks=[]
    def check(name,condition,detail=None):
        checks.append({'check':name,'passed':bool(condition),'detail':detail})
    source_manifest=ROOT/'inputs/source_sha256.json'
    check('Pinned source manifest SHA-256',sha(source_manifest)==EXPECTED_INPUT_MANIFEST)
    source=read('inputs/source_sha256.json')
    bad=[n for n,h in source.items() if not (ROOT/'inputs/blinded_package'/n).is_file() or sha(ROOT/'inputs/blinded_package'/n)!=h]
    check('Every supplied source file unchanged',not bad,{'files':len(source),'mismatches':bad})
    code_files=list((ROOT/'code').glob('*.py'));parse_errors=[]
    for p in code_files:
        try:ast.parse(p.read_text(),filename=str(p),feature_version=(3,11))
        except SyntaxError as e:parse_errors.append({'file':p.name,'error':str(e)})
    check('All new Python scripts parse under Python 3.11 grammar',not parse_errors,{'files':len(code_files),'errors':parse_errors})
    for directory in sorted((ROOT/'results/task_a').glob('a?')):
        receipt=json.loads((directory/'run_receipt.json').read_text())
        hashes={n:sha(directory/n)==h for n,h in receipt['output_sha256'].items()}
        check(f'{directory.name}: analysis script and all output hashes',sha(ROOT/'code/task_a.py')==receipt['script_sha256'] and all(hashes.values()),hashes)
        check(f'{directory.name}: Python 3.11 reference run and input pin',receipt['python'].startswith('3.11.') and receipt['source_manifest_sha256']==EXPECTED_INPUT_MANIFEST)
    independent=read('checks/task_a_checks.json')
    check('Independent Task A numerical/design checks',all(x['status']=='PASS' for x in independent['checks']))
    power=read('results/task_b_power/run_manifest_all.json')
    check('Power analysis script matches executed script',sha(ROOT/'code/task_b_power.py')==power['script_sha256'])
    check('Power reference-run settings retained',power['arguments']['simulations']==200 and power['python'].startswith('3.11.') and power['input_manifest_sha256']==EXPECTED_INPUT_MANIFEST)
    selection=read('results/task_b_selection/freeze_manifest.json')
    selection_hashes={n:sha(ROOT/'results/task_b_selection'/n)==h for n,h in selection['files'].items()}
    check('Metadata selection script and file hashes',sha(ROOT/'code/task_b_selection.py')==selection['script_sha256'] and all(selection_hashes.values()),selection_hashes)
    check('Selection does not claim an author commit or registration',selection['author_commit'] is None and selection['osf_registration'] is None and selection['outcomes_collected'] is False)
    groups=[rows('results/task_b_selection/'+n) for n in ['selected_holdout.csv','selected_development.csv','reserves.csv']]
    identities=[r['repository'].lower() for g in groups for r in g]
    check('Candidate roles are disjoint',len(identities)==len(set(identities)),{'counts':[len(g) for g in groups]})
    audit=read('results/task_d/audit_summary.json');numeric=rows('results/task_d/numeric_occurrences.csv')
    counts={m:sum(r['match']==m for r in numeric) for m in ['yes','no','not applicable']}
    check('Numeric ledger counts and unique IDs',len(numeric)==audit['numeric_occurrences'] and counts==audit['match_counts'] and len({r['occurrence_id'] for r in numeric})==len(numeric),counts)
    check('Numeric audit code matches recorded execution',all(sha(ROOT/'code'/n)==h for n,h in audit['audit_code_sha256'].items()))
    second=read('results/task_d_second_round/checks.json')
    check('Second-round spot review and mismatch confirmation',second['spot_checks_all_pass'] and second['recorded_mismatches_all_confirmed'])
    check('Second-round checker script matches execution',sha(ROOT/second['script'])==second['script_sha256'])
    figures=read('results/task_d_figures/figure_check_summary.json')
    check('Scientific figure annotations and plot-data source checks',figures['scientific_annotation_mismatches']==0 and figures['plot_data_numeric_mismatches']==0,{'annotations':figures['scientific_annotation_occurrences'],'plot_export_values':figures['plot_data_numeric_values_compared'],'scope':figures['scope_limit']})
    check('Figure-audit script and output hashes',sha(ROOT/figures['script'])==figures['script_sha256'] and all(sha(ROOT/n)==h for n,h in figures['output_sha256'].items()))
    reference=read('results/reference_metadata/final_reference_summary.json')
    reference_hashes={n:sha(ROOT/n)==h for n,h in reference['input_sha256'].items()}
    reference_hashes.update({n:sha(ROOT/n)==h for n,h in reference['output_sha256'].items()})
    check('Fresh reference audit lineage',all(reference_hashes.values()) and sha(ROOT/reference['script'])==reference['script_sha256'],reference_hashes)
    workbook_data=read('checks/workbook_data.json')
    fresh={int(r['reference_number']):r for r in rows('results/reference_metadata/final_reference_checks.csv')}
    ws_refs=next(s for s in workbook_data['sheets'] if s['name']=='References')['rows']
    check('Workbook contains the final reference statuses',all(r[4]==fresh[int(r[0])]['final_status'] and r[5]==fresh[int(r[0])]['primary_source_url'] for r in ws_refs))
    if (ROOT/'results/reference_metadata/citation_claim_checks.csv').exists():
        claim_rows=rows('results/reference_metadata/citation_claim_checks.csv')
        original_citations=rows('results/task_d/intext_citation_resolution.csv')
        key=lambda r:(r['document'],r['location'],str(r['citation_number']))
        check('Every citation occurrence has a separate claim-support assessment',len(claim_rows)==len(original_citations) and {key(r) for r in claim_rows}=={key(r) for r in original_citations} and all(r['claim_support_status'] and r['claim_assessment'] for r in claim_rows))
        claim_manifest=read('results/reference_metadata/citation_claim_summary.json')
        claim_hashes={n:sha(ROOT/n)==h for n,h in claim_manifest['input_sha256'].items()}
        claim_hashes.update({n:sha(ROOT/n)==h for n,h in claim_manifest['output_sha256'].items()})
        check('Citation claim audit script and evidence hashes',all(claim_hashes.values()) and sha(ROOT/claim_manifest['script'])==claim_manifest['script_sha256'])
    response_rows=rows('results/workbook_sources/reviewer_responses.csv')
    check('Every located reviewer response is transcribed into the tracker',all(r['existing_response'] and r['existing_response']!='No corresponding response located' for r in response_rows if r['found_in_v2_response'].lower()=='true'))
    readback=read('checks/workbook_readback.json')
    check('Workbook export/reimport preserves summary calculations',readback['overview_counts']==readback['expected'])
    changed=read('checks/workbook_counts.json')['author_status_change_test']
    check('Author status edits update the summary and restore',changed['changed']==changed['before']-1 and changed['restored']==changed['before'])
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(ROOT/'CKU_Followup_Audit.xlsx') as z:
        check('Workbook ZIP integrity',z.testzip() is None)
        wb=ET.fromstring(z.read('xl/workbook.xml'));calc=wb.find('s:calcPr',ns)
        check('Workbook calculation settings',calc is not None and calc.get('calcMode')=='autoNoTable' and calc.get('iterate')=='1')
        sheet_nodes=wb.find('s:sheets',ns)
        check('Workbook sheet inventory',len(sheet_nodes)==len(workbook_data['sheets'])+1)
        errors=[];panes=[]
        for i,sheet in enumerate(sheet_nodes,1):
            xml=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
            errors.extend([sheet.get('name')+':'+c.get('r') for c in xml.findall('.//s:c',ns) if c.get('t')=='e'])
            if i>1:
                pane=xml.find('s:sheetViews/s:sheetView/s:pane',ns)
                panes.append(pane is not None and pane.get('xSplit')=='2' and pane.get('ySplit')=='6')
        check('No saved Excel error cells',not errors,errors)
        check('Header and identifier panes preserved in all detail sheets',all(panes))
    if (ROOT/'SHA256SUMS.txt').exists():
        mismatches=[];checked=0
        for line in (ROOT/'SHA256SUMS.txt').read_text().splitlines():
            if not line:continue
            h,n=line.split('  ',1);p=ROOT/n;checked+=1
            if not p.is_file() or sha(p)!=h:mismatches.append(n)
        check('Release file manifest',not mismatches,{'files':checked,'mismatches':mismatches})
    result={'status':'PASS' if all(c['passed'] for c in checks) else 'FAIL','python':sys.version,'script':'code/verify_package.py','script_sha256':sha(__file__),'scope':'Integrity and recorded-check verification. Not a new substantive validation of labels, selection history or theory.','checks':checks}
    if args.write_report:(ROOT/'checks/package_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'checks':len(checks),'failed':[c for c in checks if not c['passed']]},indent=2))
    if result['status']!='PASS':raise SystemExit(1)
if __name__=='__main__':main()
```
