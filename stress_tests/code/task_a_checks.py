#!/usr/bin/env python3
"""Independent numerical and design checks for Task A. Python >=3.11."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, log_loss
import task_a as a


def main():
    source = a.PACKAGE / "inputs/blinded_package"
    a.verify_inputs(source, a.PACKAGE / "inputs/source_sha256.json")
    a.ScoreCache = a.import_archived_metrics(source)
    train, test = a.load_panel(source)
    findings = []
    y = np.array([0, 1, 0, 1, 1, 0, 0, 1])
    p = np.array([.1, .2, .2, .9, .8, .8, .1, .9])
    w = np.array([2, 1, 0, 3, 1, 2, 1, 2])
    yy, pp = np.repeat(y, w), np.repeat(p, w)
    expected = [roc_auc_score(yy, pp), average_precision_score(yy, pp), brier_score_loss(yy, pp), log_loss(yy, pp)]
    actual = a.ScoreCache(y, p, .1).evaluate(w)[:4]
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
    findings.append({"check": "Archived weighted metrics agree with independent sklearn metrics on duplicated rows including score ties", "status": "PASS", "max_absolute_error": float(np.max(np.abs(actual-expected)))})
    knots = np.array([0, 1, 2, 3, 4], dtype=float)
    for x in (np.array([-3., -2., -1.]), np.array([5., 6., 7.])):
        z = a.rcs_basis(x, knots)
        np.testing.assert_allclose(z[2]-2*z[1]+z[0], 0, atol=1e-12)
    findings.append({"check": "Restricted cubic basis has linear lower and upper tails", "status": "PASS"})
    _, _, _, k1 = a.spline_design(train, test, True)
    perturbed = test.copy()
    for c in ("log_loc", "log_size_bytes", "log_age"): perturbed[c] = 100000
    _, _, _, k2 = a.spline_design(train, perturbed, True)
    assert k1 == k2
    findings.append({"check": "Replacing all holdout spline inputs cannot change training-derived knots or imputation", "status": "PASS"})
    shuffled = a.shuffled_feature(train, np.random.default_rng(99), True)
    strata = train.groupby("repo")["loc"].transform(lambda s: pd.qcut(s, 10, labels=False, duplicates="drop").fillna(0))
    for _, idx in train.groupby([train.repo, strata]).groups.items():
        np.testing.assert_equal(np.sort(shuffled[list(idx)]), np.sort(train.composite_score.iloc[list(idx)]))
    findings.append({"check": "Conditional placebo preserves every repository-LOC-decile omega multiset", "status": "PASS"})
    for unit in ("row", "file_block"):
        yy, count, target = a.fn_flip(test, np.random.default_rng(4), .10, unit)
        assert np.all(yy[test.label.eq(0)] == 0)
        assert count == int(test.label.sum()-yy.sum())
        assert count >= target
        if unit == "file_block":
            for _, group in test.loc[test.label.eq(1)].groupby(["repo", "file_path"]):
                assert len(set(yy[group.index])) == 1
    findings.append({"check": "FN perturbations leave existing negatives untouched; file-block mechanism jointly changes repeated positive snapshots", "status": "PASS"})
    versions = pd.read_csv(a.PACKAGE / "results/task_a/a3/holdout_versions.csv")
    error = []
    for _, row in versions.iterrows():
        tr, te = a.load_panel(source, row.version)
        pp = a.load_frozen(source, te, row.version)
        for metric, fun in [("roc_auc", roc_auc_score), ("average_precision", average_precision_score)]:
            delta = fun(te.label, pp[a.FROZEN_PLUS])-fun(te.label, pp[a.FROZEN_BASE])
            error.append(abs(delta-row[f"delta_{metric}"]))
    subsets = pd.read_csv(a.PACKAGE / "results/task_a/a3/all_repository_subsets_min20positives.csv")
    pp = a.load_frozen(source, test)
    for _, row in subsets.iterrows():
        mask = test.repo.isin(row.repositories.split(";"))
        assert int(test.label[mask].sum()) >= 20
        for metric, fun in [("roc_auc", roc_auc_score), ("average_precision", average_precision_score)]:
            delta = fun(test.label[mask], pp[a.FROZEN_PLUS][mask])-fun(test.label[mask], pp[a.FROZEN_BASE][mask])
            error.append(abs(delta-row[f"delta_{metric}"]))
    assert max(error) < 1e-12
    findings.append({"check": "Every historical-version and eligible-subset AUC/AP difference independently agrees with sklearn", "status": "PASS", "contrasts_checked": len(error), "max_absolute_error": max(error)})
    out = a.PACKAGE / "checks/task_a_checks.json"
    a.write_json(out, {"script": "code/task_a_checks.py", "script_sha256": a.sha256(__file__), "checks": findings})
    print(json.dumps(findings, indent=2))


if __name__ == "__main__": main()
