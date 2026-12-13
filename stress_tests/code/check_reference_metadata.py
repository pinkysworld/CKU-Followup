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
