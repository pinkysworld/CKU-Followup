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
