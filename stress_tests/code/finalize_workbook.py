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
