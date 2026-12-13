"""Recompute file-level compressor agreement from immutable heldout source blobs.

Default: read the supplied measurement_source_archive.zip entirely offline.
For source recovery: add --fetch --source-dir /path/to/temporary/git-cache.
Recovered values do not replace the original features or original predictions.
"""
from __future__ import annotations
import argparse,concurrent.futures,datetime,gzip,hashlib,io,itertools,json,lzma
import os,platform,re,subprocess,sys,time,zipfile,zlib
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import zstandard

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'revision/results'
PANEL=ROOT/'data/results/e20_external_replication__expanded7_with_gitea__audited_v1/holdout_file_level_dataset.csv'
URLS={
 'django-django':'https://github.com/django/django.git',
 'fastapi-fastapi':'https://github.com/fastapi/fastapi.git',
 'go-gitea-gitea':'https://github.com/go-gitea/gitea.git',
 'prometheus-prometheus':'https://github.com/prometheus/prometheus.git',
 'psf-requests':'https://github.com/psf/requests.git',
 'scrapy-scrapy':'https://github.com/scrapy/scrapy.git',
 'traefik-traefik':'https://github.com/traefik/traefik.git',
}

def sha256(data):return hashlib.sha256(data).hexdigest()

def git(path,*args,input=None):
    p=subprocess.run(['git','-C',str(path),*args],input=input,capture_output=True,timeout=900)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8','replace')[-2000:])
    return p.stdout

def fetch_repo(name,commits,source):
    path=source/name;path.mkdir(parents=True,exist_ok=True)
    if not (path/'HEAD').exists():
        p=subprocess.run(['git','init','--bare',str(path)],capture_output=True,timeout=30)
        if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace'))
    git(path,'config','remote.origin.url',URLS[name])
    git(path,'config','remote.origin.promisor','true')
    git(path,'config','remote.origin.partialclonefilter','blob:limit=2m')
    missing=[]
    for commit in commits:
        if not re.fullmatch('[a-f0-9]{40}',commit):raise ValueError('Invalid commit identifier')
        p=subprocess.run(['git','-C',str(path),'cat-file','-e',commit+'^{commit}'],capture_output=True)
        if p.returncode:missing.append(commit)
    if missing:git(path,'fetch','--depth=1','--no-tags','--filter=blob:limit=2m','origin',*missing)
    return name

def tree(path,commit):
    answer={}
    for record in git(path,'ls-tree','-r','-z',commit).split(b'\0'):
        if not record:continue
        meta,name=record.split(b'\t',1)
        mode,kind,blob=meta.decode('ascii').split()
        if kind=='blob':answer[name.decode('utf8','replace')]=blob
    return answer

def read_blobs(path,ids):
    ids=list(dict.fromkeys(ids))
    payload=git(path,'cat-file','--batch',input=('\n'.join(ids)+'\n').encode())
    pos=0;answer={}
    for expected in ids:
        end=payload.find(b'\n',pos)
        header=payload[pos:end].decode('ascii').split()
        if len(header)!=3 or header[0]!=expected or header[1]!='blob':raise ValueError('Invalid git blob response '+repr(header))
        size=int(header[2]);pos=end+1
        raw=payload[pos:pos+size];pos+=size
        if payload[pos:pos+1]!=b'\n':raise ValueError('Invalid blob framing')
        pos+=1
        # Git blob object identity is an independent content-integrity check.
        if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=expected:raise ValueError('Git object hash mismatch')
        answer[expected]=raw
    if pos!=len(payload):raise ValueError('Trailing git batch data')
    return answer

def deterministic_zip_entry(archive,name,data):
    info=zipfile.ZipInfo(name,date_time=(2026,12,12,0,0,0))
    info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
    archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)

def recover_sources(panel,source,archive):
    groups=list(panel.groupby('repo',sort=False))
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as ex:
        for name in ex.map(lambda item:fetch_repo(item[0],item[1].snapshot_commit.unique(),source),groups):
            print('Source commits available:',name,flush=True)
    manifest=[];licenses=[];all_blobs={};license_payload={}
    for name,group in groups:
        path=source/name;trees={}
        for commit in group.snapshot_commit.unique():trees[commit]=tree(path,commit)
        required=[]
        for row in group.itertuples():
            key=trees[row.snapshot_commit].get(row.file_path)
            if key is None:raise FileNotFoundError(f'{name} {row.snapshot_commit} {row.file_path}')
            required.append(key)
            manifest.append(dict(row_index=int(row.Index),repo=name,snapshot_tag=row.snapshot_tag,
                                 snapshot_commit=row.snapshot_commit,file_path=row.file_path,git_blob_sha1=key,
                                 upstream_url=URLS[name]))
        license_keys=[]
        for commit,entries in trees.items():
            for name_in_tree,blob in entries.items():
                base=Path(name_in_tree).name.upper()
                if base.startswith(('LICENSE','LICENCE','COPYING','COPYRIGHT','NOTICE')):
                    license_keys.append(blob)
                    licenses.append(dict(repo=name,snapshot_commit=commit,file_path=name_in_tree,git_blob_sha1=blob))
        blobs=read_blobs(path,required+license_keys)
        for blob,raw in blobs.items():all_blobs[sha256(raw)]=raw
        for row in manifest:
            if row['repo']!=name:continue
            raw=blobs[row['git_blob_sha1']]
            row.update(raw_sha256=sha256(raw),raw_bytes=len(raw),
                       normalized_sha256=sha256(raw.decode('utf8','replace').encode('utf8','replace')))
        for row in licenses:
            if row['repo']!=name:continue
            raw=blobs[row['git_blob_sha1']]
            row.update(raw_sha256=sha256(raw),raw_bytes=len(raw))
            license_payload[f"licenses/{name}/{row['snapshot_commit']}/{row['file_path']}"]=raw
    manifest=pd.DataFrame(manifest).sort_values('row_index').reset_index(drop=True)
    license_manifest=pd.DataFrame(licenses)
    manifest.to_csv(OUT/'measurement_source_manifest.csv',index=False)
    license_manifest.to_csv(OUT/'measurement_license_manifest.csv',index=False)
    readme=('Immutable source bytes for the heldout file-snapshot panel.\n'
            'Source files are stored by SHA-256 under blobs/. source_manifest.csv maps each original panel row to its blob.\n'
            'Original Git commit, path, Git blob SHA-1 and upstream URL are recorded. Git object hashes were checked.\n'
            'Files are unmodified upstream content. Original licenses, notices and copyright files found in each\n'
            'retrieved source tree are retained under licenses/. Consult those terms before redistribution.\n'
            'Analysis reads UTF-8 with replacement, then re-encodes UTF-8, matching the original panel extractor.\n'
            'Source recovery does not verify vulnerability labels or construct validity.\n').encode()
    with zipfile.ZipFile(archive,'w') as z:
        deterministic_zip_entry(z,'README.txt',readme)
        deterministic_zip_entry(z,'source_manifest.csv',manifest.to_csv(index=False).encode())
        deterministic_zip_entry(z,'license_manifest.csv',license_manifest.to_csv(index=False).encode())
        for digest,raw in sorted(all_blobs.items()):deterministic_zip_entry(z,'blobs/'+digest,raw)
        for name,raw in sorted(license_payload.items()):deterministic_zip_entry(z,name,raw)
    return manifest,all_blobs,license_manifest

def load_archive(archive):
    with zipfile.ZipFile(archive) as z:
        manifest=pd.read_csv(io.BytesIO(z.read('source_manifest.csv')))
        licenses=pd.read_csv(io.BytesIO(z.read('license_manifest.csv')))
        blobs={d:z.read('blobs/'+d) for d in manifest.raw_sha256.unique()}
    for digest,raw in blobs.items():
        if sha256(raw)!=digest:raise ValueError('Source archive SHA-256 mismatch')
    return manifest,blobs,licenses

def compress_one(item):
    digest,raw=item
    normalized=raw.decode('utf8','replace').encode('utf8','replace')
    n=len(normalized)
    gz=len(gzip.compress(normalized,compresslevel=9,mtime=0))
    xz=len(lzma.compress(normalized,preset=9))
    zst=len(zstandard.ZstdCompressor(level=22).compress(normalized))
    return dict(raw_sha256=digest,normalized_bytes=n,ci_gzip_recomputed=gz/n,
                ci_lzma_recomputed=xz/n,ci_zstd_recomputed=zst/n,
                gzip_bytes=gz,lzma_bytes=xz,zstd_bytes=zst,
                source_bytes_changed_by_utf8_replacement=normalized!=raw)

def all_agreement(frame):
    rows=[]
    algs=['ci_gzip_recomputed','ci_lzma_recomputed','ci_zstd_recomputed']
    scopes=[('all_file_snapshot_rows','all',frame),
            ('unique_repository_paths_earliest','all',frame.sort_values('snapshot_date',kind='stable').drop_duplicates(['repo','file_path'])),
            ('unique_raw_source_blobs','all',frame.drop_duplicates('raw_sha256'))]
    for repo,g in frame.groupby('repo'):scopes.append(('repository',repo,g))
    for low,high in [(5,20),(20,50),(50,100),(100,500),(500,np.inf)]:
        g=frame[(frame['loc']>=low)&(frame['loc']<high)]
        scopes.append(('LOC_band',f'[{low},{high})',g))
    for scope,band,d in scopes:
        for a,b in itertools.combinations(algs,2):
            rows.append(dict(scope=scope,subset=band,n_rows=len(d),algorithm_a=a,algorithm_b=b,
                             spearman_rho=stats.spearmanr(d[a],d[b]).statistic,
                             mean_absolute_ratio_difference=float(abs(d[a]-d[b]).mean()),
                             max_absolute_ratio_difference=float(abs(d[a]-d[b]).max()),
                             interpretation='Descriptive agreement of algorithms on same bytes; not construct or risk validation; no iid p-value'))
    return pd.DataFrame(rows)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--source-dir',type=Path,default=ROOT.parent/'source_recovery')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args(argv);OUT.mkdir(exist_ok=True,parents=True)
    panel=pd.read_csv(PANEL).reset_index().rename(columns={'index':'row_index'})
    archive=OUT/'measurement_source_archive.zip'
    if args.fetch:
        manifest,blobs,licenses=recover_sources(panel,args.source_dir,archive)
    else:
        if not archive.exists():raise FileNotFoundError('Provide measurement_source_archive.zip or run with --fetch')
        manifest,blobs,licenses=load_archive(archive)
        manifest.to_csv(OUT/'measurement_source_manifest.csv',index=False)
        licenses.to_csv(OUT/'measurement_license_manifest.csv',index=False)
    assert manifest.row_index.tolist()==list(range(len(panel)))
    assert manifest.snapshot_commit.tolist()==panel.snapshot_commit.tolist()
    assert manifest.file_path.tolist()==panel.file_path.tolist()
    relevant={digest:blobs[digest] for digest in manifest.raw_sha256.unique()}
    print('Recompressing',len(relevant),'distinct raw source blobs for',len(panel),'rows',flush=True)
    rows=[];start=time.monotonic()
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,row in enumerate(pool.map(compress_one,relevant.items(),chunksize=8),1):
            rows.append(row)
            if i%500==0:print('Compressed',i,'blobs in',round(time.monotonic()-start,1),'seconds',flush=True)
    blob_metrics=pd.DataFrame(rows)
    blob_metrics.to_csv(OUT/'measurement_unique_blob_metrics.csv',index=False)
    frame=panel.merge(manifest[['row_index','git_blob_sha1','raw_sha256','raw_bytes','normalized_sha256']],on='row_index',validate='one_to_one')
    frame=frame.merge(blob_metrics,on='raw_sha256',validate='many_to_one')
    frame['compression_mean_recovered']=(frame.composite_score-.25*frame.shannon_entropy-.25*frame.cyclomatic_density-.15*frame.halstead_volume)/.35
    frame['compression_mean_recomputed']=frame[['ci_gzip_recomputed','ci_lzma_recomputed','ci_zstd_recomputed']].mean(axis=1)
    frame['gzip_ratio_difference']=frame.ci_gzip_recomputed-frame.ci_gzip
    frame['mean_ratio_difference']=frame.compression_mean_recomputed-frame.compression_mean_recovered
    frame['normalized_size_difference']=frame.normalized_bytes-frame.size_bytes
    frame.to_csv(OUT/'measurement_file_compressor_metrics.csv',index=False)
    agreement=all_agreement(frame)
    agreement.to_csv(OUT/'measurement_file_compressor_agreement.csv',index=False)
    verification=[]
    for repo,g in frame.groupby('repo'):
        verification.append(dict(repo=repo,n_rows=len(g),snapshots=g.snapshot_commit.nunique(),unique_blobs=g.raw_sha256.nunique(),
                                 missing_source_files=0,normalized_size_mismatches=int((g.normalized_size_difference!=0).sum()),
                                 gzip_mismatches_gt_1e_12=int((abs(g.gzip_ratio_difference)>1e-12).sum()),
                                 maximum_absolute_gzip_difference=float(abs(g.gzip_ratio_difference).max()),
                                 mean_component_mismatches_gt_1e_12=int((abs(g.mean_ratio_difference)>1e-12).sum()),
                                 maximum_absolute_mean_difference=float(abs(g.mean_ratio_difference).max())))
    pd.DataFrame(verification).to_csv(OUT/'measurement_source_verification.csv',index=False)
    summary=dict(analysis_status='Post-review file-level reconstruction; fixed historical commits, no model refit with new values',
                 retrieved_rows=len(frame),retrieved_repositories=frame.repo.nunique(),retrieved_snapshots=frame.snapshot_commit.nunique(),
                 unique_source_blobs=len(relevant),license_notice_files=len(licenses),
                 source_archive_sha256=sha256(archive.read_bytes()),source_archive_bytes=archive.stat().st_size,
                 normalized_size_mismatches=int((frame.normalized_size_difference!=0).sum()),
                 raw_byte_rows_changed_by_utf8_replacement=int(frame.source_bytes_changed_by_utf8_replacement.sum()),
                 gzip_mismatches_gt_1e_12=int((abs(frame.gzip_ratio_difference)>1e-12).sum()),
                 mean_component_mismatches_gt_1e_12=int((abs(frame.mean_ratio_difference)>1e-12).sum()),
                 maximum_absolute_gzip_difference=float(abs(frame.gzip_ratio_difference).max()),
                 maximum_absolute_mean_difference=float(abs(frame.mean_ratio_difference).max()),
                 agreement=agreement[agreement.scope.isin(['all_file_snapshot_rows','unique_raw_source_blobs'])].to_dict('records'),
                 software=dict(python=platform.python_version(),zlib=zlib.ZLIB_RUNTIME_VERSION,zstandard_python=zstandard.__version__,
                               zstandard_library='.'.join(map(str,zstandard.ZSTD_VERSION))),
                 compression_settings=dict(gzip_level=9,gzip_mtime=0,lzma_preset=9,lzma_container='XZ default',zstd_level=22),
                 interpretation='Agreement measures compressor rank consistency on identical inputs. It does not validate opacity as a distinct construct, predict risk, or identify Knightian uncertainty. Repeated rows are disclosed; no independence-based p-values are used.')
    (OUT/'measurement_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:summary[k] for k in ['retrieved_rows','unique_source_blobs','normalized_size_mismatches','gzip_mismatches_gt_1e_12','mean_component_mismatches_gt_1e_12']},indent=2),flush=True)

if __name__=='__main__':main()
