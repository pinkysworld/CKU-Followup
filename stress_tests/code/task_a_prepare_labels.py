#!/usr/bin/env python3
"""Prepare missing A4/A6 label inputs from local Git clones; no network or commits.

Collection is NOT independent label validation. Ordinary-bugfix candidates must
be reviewed, blind to model scores, before a forward-window panel is emitted.
Only the selected explicit commit-message ascertainment rule is covered; no
claim of exhaustive latent bug coverage is made. Python >=3.11.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
import pandas as pd
import task_a as a

ELIGIBLE = {".c", ".h", ".cc", ".cpp", ".py", ".go"}
BUG = re.compile(r"\b(fix(?:es|ed|ing)?|bug|defect|crash|regression)\b", re.I)
SECURITY = re.compile(r"\b(CVE-\d{4}-|GHSA-|secur\w*|vulnerab\w*|exploit\w*)", re.I)
RULE = "nonmerge_commit_subject_bug_keyword_v1__known_security_and_security_subject_excluded__blind_manual_review"


def git(clone, *arguments):
    result = subprocess.run(["git", "-C", str(clone), *arguments], capture_output=True, text=True, check=True)
    return result.stdout


def paths_at_commit(clone, commit):
    return [p for p in git(clone, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", commit).split("\0")
            if Path(p).suffix.lower() in ELIGIBLE]


def checked_json(path, expected):
    if not expected or a.sha256(path) != expected: raise ValueError(f"SHA-256 mismatch: {path}")
    return json.loads(Path(path).read_text())


def source_inputs(args):
    a.verify_inputs(args.source, args.manifest)
    tr, te = a.load_panel(args.source)
    audit = pd.read_csv(args.source / "repository/data/processed/security_event_file_audit_curated.csv")
    clones = checked_json(args.clones, args.clones_sha256)
    for repo in sorted(set(tr.repo) | set(te.repo)):
        if repo not in clones or not Path(clones[repo]).is_dir():
            raise ValueError(f"A local complete clone is required for {repo}")
        if git(clones[repo], "rev-parse", "--is-shallow-repository").strip() != "false":
            raise ValueError(f"Shallow history is inadequate: {repo}")
    return tr, te, audit, clones


def collect_ordinary(args):
    tr, te, audit, clones = source_inputs(args)
    rows, coverage, provenance = [], [], []
    combined = pd.concat([tr.assign(split="training"), te.assign(split="holdout")], ignore_index=True)
    for repo, panel in combined.groupby("repo", sort=True):
        start = pd.to_datetime(panel.snapshot_date, utc=True).min()
        end = pd.to_datetime(panel.snapshot_date, utc=True).max() + pd.Timedelta(days=730)
        clone = clones[repo]
        known_security = set(audit.loc[audit.repo.eq(repo), "fixed_commit"].dropna().astype(str))
        # Ref traversal covers locally available refs. The author must attest the
        # cloned refs and the inspected history before declaring window coverage.
        log = git(clone, "log", "--all", "--no-merges", f"--since={start.isoformat()}",
                  f"--until={end.isoformat()}", "--format=%H%x09%cI%x09%s")
        scanned, candidates = 0, 0
        for line in log.splitlines():
            if not line: continue
            commit, date, subject = line.split("\t", 2)
            scanned += 1
            if commit in known_security or SECURITY.search(subject) or not BUG.search(subject): continue
            for path in paths_at_commit(clone, commit):
                rows.append({"repo": repo, "fixed_commit": commit, "event_date": date, "file_path": path,
                             "subject": subject, "coding_rule": RULE, "review_decision": "pending",
                             "review_blinded_to_model_scores": False, "reviewer": "", "evidence_notes": ""})
                candidates += 1
        coverage.append({"repo": repo, "window_from": start.isoformat(), "window_through": end.isoformat(),
                         "complete_commit_history": False, "all_candidates_reviewed": False,
                         "coding_rule": RULE, "scanned_nonmerge_commits": scanned, "candidate_file_events": candidates,
                         "author_attestation": "REQUIRED: refs/history coverage and blind candidate review"})
        provenance.append({"repo": repo, "head_commit": git(clone, "rev-parse", "HEAD").strip(),
                           "refs_sha256": hashlib.sha256(git(clone, "show-ref").encode()).hexdigest(),
                           "commit_catalog_sha256": hashlib.sha256(log.encode()).hexdigest()})
    columns = ["repo", "fixed_commit", "event_date", "file_path", "subject", "coding_rule", "review_decision",
               "review_blinded_to_model_scores", "reviewer", "evidence_notes"]
    pd.DataFrame(rows, columns=columns).drop_duplicates(["repo", "fixed_commit", "file_path"]).to_csv(args.out / "ordinary_candidates_FOR_BLIND_REVIEW.csv", index=False)
    pd.DataFrame(coverage).to_csv(args.out / "coverage_FOR_AUTHOR_ATTESTATION.csv", index=False)
    pd.DataFrame(provenance).to_csv(args.out / "git_collection_provenance.csv", index=False)
    a.write_json(args.out / "status.json", {"status": "CANDIDATES COLLECTED; NOT A LABELLED OUTCOME PANEL",
        "analysis_class": a.ANALYSIS_CLASS, "rule": RULE,
        "limitations": ["Only locally fetched refs and nonmerge commits are scanned.",
                        "Commit-subject screening misses fixes without these words and can misclassify security fixes.",
                        "The selected-control audit is used only to exclude known security commits, not to label all remaining files negative.",
                        "Manual review and explicit coverage attestation are required before mapping zeros."]})


def map_ordinary(args):
    a.verify_inputs(args.source, args.manifest)
    if not args.events or not args.coverage: raise ValueError("--events and --coverage required")
    events = a.optional_checked_csv(args.events, args.events_sha256, "events")
    coverage = a.optional_checked_csv(args.coverage, args.coverage_sha256, "coverage")
    required = {"repo", "fixed_commit", "event_date", "file_path", "coding_rule", "review_decision", "review_blinded_to_model_scores"}
    if not required.issubset(events): raise ValueError(f"Events require {sorted(required)}")
    if not set(events.review_decision).issubset({"accept", "reject"}):
        raise ValueError("Resolve every candidate; pending/unclear events preclude complete-window negatives")
    if not events.review_blinded_to_model_scores.astype(str).str.lower().isin(["true", "1"]).all():
        raise ValueError("All candidate reviews must be declared score-blinded")
    if not events.coding_rule.eq(RULE).all(): raise ValueError("Unregistered ordinary-bugfix rule")
    events["date"] = pd.to_datetime(events.event_date, utc=True, errors="raise")
    accepted = events.loc[events.review_decision.eq("accept")]
    tr, te = a.load_panel(args.source)
    outputs = []
    for split, panel in [("training", tr), ("holdout", te)]:
        result = panel[a.KEY].copy()
        result["split"] = split
        result["ordinary_bugfix_label"] = 0
        result["window_complete"] = True
        result["coding_rule"] = RULE
        snapshot_dates = pd.to_datetime(panel.snapshot_date, utc=True)
        for repo, indices in panel.groupby("repo").groups.items():
            row = coverage.loc[coverage.repo.eq(repo)]
            if len(row) != 1: raise ValueError(f"One coverage row required: {repo}")
            row = row.iloc[0]
            for flag in ("complete_commit_history", "all_candidates_reviewed"):
                if str(row[flag]).lower() not in ("true", "1"): raise ValueError(f"Unattested coverage: {repo}/{flag}")
            if row.coding_rule != RULE: raise ValueError("Coverage coding rule differs")
            first, last = pd.to_datetime(row.window_from, utc=True), pd.to_datetime(row.window_through, utc=True)
            if (snapshot_dates.loc[indices] < first).any() or ((snapshot_dates.loc[indices] + pd.Timedelta(days=730)) > last).any():
                raise ValueError(f"Incomplete outcome windows: {repo}")
            repo_events = accepted.loc[accepted.repo.eq(repo)]
            for index in indices:
                dates = repo_events.loc[repo_events.file_path.eq(panel.loc[index, "file_path"]), "date"]
                start = snapshot_dates.loc[index]
                result.loc[index, "ordinary_bugfix_label"] = int(((dates > start) & (dates <= start + pd.Timedelta(days=730))).any())
        outputs.append(result)
    pd.concat(outputs, ignore_index=True).to_csv(args.out / "ordinary_bugfix_panel.csv", index=False)
    a.write_json(args.out / "status.json", {"status": "PANEL MAPPED", "analysis_class": a.ANALYSIS_CLASS,
        "coding_rule": RULE, "events_sha256": args.events_sha256, "coverage_sha256": args.coverage_sha256,
        "panel_sha256": a.sha256(args.out / "ordinary_bugfix_panel.csv"),
        "notes": ["Zeros mean absence of an accepted event under the declared screening rule.",
                  "Renames are not reconstructed; commit date defines the ordinary-bugfix event date."]})


def collect_cochanged(args):
    tr, te, audit, clones = source_inputs(args)
    audit = audit.loc[audit.review_decision.eq("accept")].copy()
    audit["date"] = pd.to_datetime(audit.published_at, utc=True, errors="coerce")
    candidates, failures = [], []
    panels = {"training": tr, "holdout": te}
    for (repo, commit), events in audit.groupby(["repo", "fixed_commit"], sort=True):
        if repo not in clones: continue
        try:
            paths = paths_at_commit(clones[repo], str(commit))
            dates = events.date.dropna()
            if dates.empty: raise ValueError("No recorded security event date; do not silently substitute a new date")
            for split, panel in panels.items():
                ix = panel.repo.eq(repo) & panel.file_path.isin(paths) & panel.label.eq(0)
                for index in panel.index[ix]:
                    start = pd.to_datetime(panel.loc[index, "snapshot_date"], utc=True)
                    if ((dates > start) & (dates <= start + pd.Timedelta(days=730))).any():
                        candidates.append({**panel.loc[index, a.KEY].to_dict(), "split": split,
                                           "fixing_commit": commit, "verified_cochanged": True})
        except (subprocess.CalledProcessError, ValueError) as error:
            failures.append({"repo": repo, "commit": commit, "reason": str(error)})
    pd.DataFrame(candidates, columns=a.KEY + ["split", "fixing_commit", "verified_cochanged"]).drop_duplicates().to_csv(args.out / "cochanged_candidates.csv", index=False)
    pd.DataFrame(failures, columns=["repo", "commit", "reason"]).to_csv(args.out / "cochanged_collection_failures.csv", index=False)
    a.write_json(args.out / "status.json", {"status": "CANDIDATES COLLECTED" if not failures else "PARTIAL COLLECTION; inspect failures",
        "analysis_class": a.ANALYSIS_CLASS, "candidate_sha256": a.sha256(args.out / "cochanged_candidates.csv"),
        "notes": ["Git confirms cochange, not non-vulnerability. Adding a positive label here is a simulated observed-label false positive, not proof the true security state is negative.",
                  "Candidates require the recorded event date inside the existing forward window and an existing observed zero.",
                  "An empty pool is a valid result; the code never substitutes arbitrary negatives."]})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["ordinary-collect", "ordinary-map", "cochanged-collect"])
    p.add_argument("--source", type=Path, default=a.PACKAGE / "inputs/blinded_package")
    p.add_argument("--manifest", type=Path, default=a.PACKAGE / "inputs/source_sha256.json")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--clones", type=Path, help="JSON mapping panel repo IDs to local nonshallow clone paths")
    p.add_argument("--clones-sha256")
    p.add_argument("--events", type=Path)
    p.add_argument("--events-sha256")
    p.add_argument("--coverage", type=Path)
    p.add_argument("--coverage-sha256")
    args = p.parse_args()
    if args.command.endswith("collect") and args.clones is None: p.error("--clones and --clones-sha256 required")
    args.out.mkdir(parents=True, exist_ok=True)
    {"ordinary-collect": collect_ordinary, "ordinary-map": map_ordinary, "cochanged-collect": collect_cochanged}[args.command](args)
    a.write_json(args.out / "execution_provenance.json", {"script_sha256": a.sha256(__file__),
        "source_manifest_sha256": a.sha256(args.manifest), "command": args.command,
        "clones_spec_sha256": args.clones_sha256,
        "outputs": {f.name: a.sha256(f) for f in args.out.iterdir() if f.is_file() and f.name != "execution_provenance.json"}})


if __name__ == "__main__": main()
