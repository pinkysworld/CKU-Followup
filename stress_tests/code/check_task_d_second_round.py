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
