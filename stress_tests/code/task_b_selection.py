#!/usr/bin/env python3
"""Outcome-blind candidate selection for a FUTURE confirmatory study.

This program reads repository metadata, never advisory/event records or labels.
It freezes a candidate list by hash. It does NOT register a study or make a git
commit. The author must review/build-check, preregister and commit before labels.
Python 3.11; standard library only. Offline reruns use saved API responses.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SOURCE_MANIFEST_SHA256 = "608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74"
CONFIG = {
    "analysis_class": "b: design preparation only; NOT PREREGISTERED; no confirmatory outcome analysis",
    "protocol_date": "2026-12-12",
    "candidate_index": "First 100 GitHub public repository search results per language, ordered by stars descending; exact responses cached",
    "languages": ["C", "Python", "Go"],
    "min_stars": 100,
    "min_size_kib": 100,
    "max_size_kib": 200000,
    "created_on_or_before": "2024-12-12",
    "pushed_on_or_after": "2025-12-12",
    "holdout_quotas": {"C": 7, "Python": 7, "Go": 6},
    "development_quotas": {"C": 7, "Python": 7, "Go": 6},
    "reserve_per_language": 2,
    "ranking_salt": "CKU-future-analysis-resistance-2026-12-12-v1",
    "exclude_topics": ["awesome", "awesome-list", "tutorial", "tutorials", "interview", "interview-questions", "cheatsheet", "book", "books"],
    "exclude_metadata_text_patterns": ["\\b(?:curated|comprehensive|collective) (?:list|collection)\\b", "\\blist of .*apis\\b", "\\blearn[- ](?:regex|regular expressions)\\b", "\\btutorials?\\b", "\\binterview (?:questions|preparation)\\b"],
    "advisory_source_eligibility": "Public GitHub repositories with an accessible public metadata API and a repository-addressable GHSA channel. OSV may supplement ecosystem records after freeze. No minimum observed advisory count.",
    "coverage_limitation": "This checks source eligibility, not completeness or existence of matching advisories. Actual coverage audit occurs after author freeze; no outcome-count-based replacement is permitted.",
    "selection_status": "CANDIDATE FREEZE ONLY: author build eligibility checks, dated commit and OSF registration pending",
    "reserve_rule": "Replace only for predefined technical ineligibility before outcome collection, in hash rank order within language; preserve exclusion log. Never replace for low positive counts.",
}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def verify_source(source: Path, manifest: Path) -> None:
    if sha(manifest) != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise ValueError("The source manifest differs from the attached v2 package manifest")
    expected = json.loads(manifest.read_text())
    bad = [name for name, digest in expected.items() if not (source/name).is_file() or sha(source/name) != digest]
    if bad:
        raise ValueError(f"Source SHA-256 verification failed: {bad[:8]}")


def historical_exclusions(source: Path) -> tuple[set[str], list[dict]]:
    """Over-inclusive exclusions from ALL retained result/source/config files.

    Names alone are also excluded to catch owner renames and short repo labels.
    Exclusion is conservative; these are not claimed to be all previously scored.
    """
    names: set[str] = set()
    evidence: list[dict] = []
    repo_fields = {"repo", "repository", "repo_name", "repository_name", "full_name", "repo_full_name", "project", "repo_url", "repository_url", "url", "clone_url", "html_url"}

    def add(value, rel, field):
        if not isinstance(value, str):
            return
        v = value.strip().rstrip("/")
        match = re.search(r"github\.com[/:]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", v)
        if match:
            v = match.group(1).removesuffix(".git")
        elif "/" in v and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", v):
            return
        elif not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?", v):
            return
        if v.lower() in {"nan", "none", "unknown", "null", "repo", "repository"}:
            return
        for token in (v.lower(), v.lower().rsplit("/", 1)[-1]):
            names.add(token)
        evidence.append({"repository_token": v.lower(), "source_file": rel, "field": field})

    def walk(obj, rel, field=""):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key.lower() in repo_fields:
                    add(value, rel, key)
                walk(value, rel, key)
        elif isinstance(obj, list):
            for value in obj:
                walk(value, rel, field)

    for path in sorted((source/"repository").rglob("*")):
        if not path.is_file() or path.suffix not in {".csv", ".json", ".yaml", ".yml", ".py", ".md"}:
            continue
        rel = str(path.relative_to(source))
        if path.suffix == ".csv":
            with path.open(newline="", errors="replace") as stream:
                for row in csv.DictReader(stream):
                    for field in repo_fields.intersection(row):
                        add(row[field], rel, field)
        elif path.suffix == ".json":
            try:
                walk(json.loads(path.read_text()), rel)
            except (ValueError, UnicodeError):
                continue
        text = path.read_text(errors="replace")
        for m in re.finditer(r"https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", text):
            add(m.group(), rel, "github_url")
    unique = {(row["repository_token"],row["source_file"],row["field"]): row for row in evidence}
    return names, list(unique.values())


def csv_write(path: Path, rows: list[dict], fields: list[str] | None = None):
    fields = fields or (list(rows[0]) if rows else ["status"])
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def api_metadata(language: str, cache: Path, fetch: bool) -> dict:
    path = cache/f"github_search_{language.lower()}.json"
    query = (f"language:{language} stars:>={CONFIG['min_stars']} "
             f"size:{CONFIG['min_size_kib']}..{CONFIG['max_size_kib']} "
             f"created:<={CONFIG['created_on_or_before']} "
             f"pushed:>={CONFIG['pushed_on_or_after']} fork:false archived:false")
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({"q":query,"sort":"stars","order":"desc","per_page":100,"page":1})
    receipt_path=cache/f"github_search_{language.lower()}_receipt.json"
    if fetch:
        request = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json", "User-Agent":"CKU-metadata-selection/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            raw = response.read()
        obj = json.loads(raw)
        if obj.get("incomplete_results"):
            raise RuntimeError(f"Incomplete repository search for {language}; do not silently select")
        path.write_bytes(raw)
        write_json(receipt_path, {"url":url,"retrieved_at_utc":datetime.now(timezone.utc).isoformat(),"sha256":sha(path),"reads_outcomes":False})
    if not path.exists():
        raise FileNotFoundError(f"Missing cached metadata {path}. Run with --fetch before any label collection.")
    receipt=json.loads(receipt_path.read_text())
    if receipt["sha256"]!=sha(path) or receipt["url"]!=url:
        raise ValueError("Cached metadata hash/query mismatch. Use a new, explicit output directory for a changed discovery rule.")
    obj=json.loads(path.read_text())
    if obj.get("incomplete_results"):
        raise ValueError("Cached search reports incomplete results")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT/"inputs/blinded_package")
    parser.add_argument("--manifest", type=Path, default=ROOT/"inputs/source_sha256.json")
    parser.add_argument("--output", type=Path, default=ROOT/"results/task_b_selection")
    parser.add_argument("--fetch", action="store_true", help="Download metadata only. Omit for exact cached rerun.")
    args = parser.parse_args()
    if args.fetch and (args.output/"freeze_manifest.json").exists():
        raise ValueError("A candidate freeze already exists. Fetch into a new output directory to create a visibly separate selection version.")
    verify_source(args.source,args.manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    cache=args.output/"metadata";cache.mkdir(exist_ok=True)
    write_json(args.output/"selection_config.json", CONFIG)
    excluded, exclusion_rows=historical_exclusions(args.source)
    csv_write(args.output/"historical_exclusion_evidence.csv",exclusion_rows)
    write_json(args.output/"historical_exclusion_tokens.json",sorted(excluded))
    candidates=[]
    for language in CONFIG["languages"]:
        data=api_metadata(language,cache,args.fetch)
        for item in data["items"]:
            repo=item["full_name"]
            topics=set(item.get("topics",[]))
            reasons=[]
            if repo.lower() in excluded or repo.lower().split("/")[-1] in excluded: reasons.append("previously_exposed_repository_or_alias")
            if item.get("language") != language: reasons.append("primary_language_mismatch")
            if not item.get("license") or item["license"].get("spdx_id") in {None,"NOASSERTION"}: reasons.append("no_machine_identified_license")
            if topics.intersection(CONFIG["exclude_topics"]): reasons.append("educational_or_catalogue_topic")
            description=item.get("description") or ""
            if any(re.search(pattern,repo+" "+description,re.I) for pattern in CONFIG["exclude_metadata_text_patterns"]): reasons.append("educational_or_catalogue_metadata_text")
            if item.get("fork") or item.get("archived") or item.get("disabled"): reasons.append("inactive_or_fork")
            rank=hashlib.sha256((CONFIG["ranking_salt"]+"|"+repo.lower()).encode()).hexdigest()
            candidates.append({"repository":repo,"language":language,"description":description,"size_kib":item["size"],"stars":item["stargazers_count"],"created_at":item["created_at"],"pushed_at":item["pushed_at"],"license":(item.get("license") or {}).get("spdx_id",""),"default_branch":item["default_branch"],"metadata_url":item["url"],"advisory_source":"public_GHSA_repository_channel; completeness_unmeasured","advisory_labels_read":False,"eligible":not reasons,"exclusion_reason":";".join(reasons),"selection_hash":rank})
    candidates.sort(key=lambda r:(r["language"],r["selection_hash"]))
    csv_write(args.output/"candidates.csv",candidates)
    holdout=[];development=[];reserves=[];shortfalls=[]
    for language in CONFIG["languages"]:
        available=[row for row in candidates if row["language"]==language and row["eligible"]]
        nh=CONFIG["holdout_quotas"][language];nd=CONFIG["development_quotas"][language];nr=CONFIG["reserve_per_language"]
        if len(available)<nh+nd+nr: shortfalls.append({"language":language,"eligible":len(available),"needed":nh+nd+nr})
        holdout += [{**row,"role":"candidate_holdout","within_language_rank":i+1} for i,row in enumerate(available[:nh])]
        development += [{**row,"role":"candidate_development","within_language_rank":nh+i+1} for i,row in enumerate(available[nh:nh+nd])]
        reserves += [{**row,"role":"candidate_reserve","within_language_rank":nh+nd+i+1} for i,row in enumerate(available[nh+nd:nh+nd+nr])]
    for name, rows in [("selected_holdout",holdout),("selected_development",development),("reserves",reserves)]: csv_write(args.output/f"{name}.csv",rows)
    manifest={
        "status":"CANDIDATE_LIST_HASHED; AUTHOR_COMMIT_AND_PREREGISTRATION_NOT_DONE",
        "analysis_class":CONFIG["analysis_class"],"protocol_date":CONFIG["protocol_date"],
        "outcomes_collected":False,"python":sys.version,"source_manifest_sha256":sha(args.manifest),"script_sha256":sha(__file__),
        "holdout_repositories":len(holdout),"development_repositories":len(development),"reserves":len(reserves),
        "candidate_rows":len(candidates),"historical_exclusion_tokens":len(excluded),"shortfalls":shortfalls,
        "files":{str(path.relative_to(args.output)):sha(path) for path in sorted(args.output.rglob("*")) if path.is_file() and path.name!="freeze_manifest.json"},
        "author_commit":None,"osf_registration":None,
    }
    write_json(args.output/"freeze_manifest.json",manifest)
    print(json.dumps({key:manifest[key] for key in ["status","holdout_repositories","development_repositories","reserves","shortfalls"]},indent=2))


if __name__=="__main__":
    main()
