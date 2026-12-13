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
