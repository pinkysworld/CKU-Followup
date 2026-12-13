#!/usr/bin/env python3
"""Reproduce delivered revision outputs from packaged inputs, without network."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--skip-compression', action='store_true', help='Use delivered measurement results; record this reduced run scope.')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    root = Path(__file__).resolve().parents[1]
    out = root / 'revision/results'
    out.mkdir(parents=True, exist_ok=True)
    commands = [['-m','unittest','discover','-s','revision','-p','test_*.py','-v']]
    if not args.skip_compression:
        commands.append(['revision/recompute_compressors.py','--workers',str(args.workers)])
    commands.extend([
        ['revision/reanalyze_prediction.py','--bootstrap','2000','--band-bootstrap','1000'],
        ['revision/reanalyze_supporting.py','--bootstrap','10000','--analysis-as-of','2026-12-12'],
        ['revision/prepare_exhibits.py'],
    ])
    env = os.environ.copy()
    for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
        env.setdefault(key,'1')
    records = []
    for cmd in commands:
        print('Running:', ' '.join(cmd), flush=True)
        start = time.monotonic()
        result = subprocess.run([sys.executable,*cmd],cwd=root,env=env,check=False)
        records.append({'command':['python',*cmd],'exit_code':result.returncode,'seconds':round(time.monotonic()-start,3)})
        (out/'reproduction_run.json').write_text(json.dumps({'analysis_as_of':'2026-12-12','compression_rerun':not args.skip_compression,'steps':records},indent=2)+'\n')
        if result.returncode:
            raise SystemExit(result.returncode)
    print('Completed offline revision reproduction.',flush=True)

if __name__ == '__main__':
    main()
