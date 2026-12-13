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
