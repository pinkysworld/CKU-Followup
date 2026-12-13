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
