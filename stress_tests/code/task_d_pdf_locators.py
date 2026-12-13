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
