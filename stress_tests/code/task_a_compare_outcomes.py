#!/usr/bin/env python3
"""A6 paired comparison of opacity increments for security and ordinary bug fixes.

NOT RUN without a complete, reviewed ordinary-bugfix panel. This companion avoids
comparing raw AP across outcomes with different prevalence. Python >=3.11.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import task_a as a


def joined_labels(frame, supplied, split):
    columns = a.KEY + ["ordinary_bugfix_label", "window_complete", "coding_rule"]
    result = frame.merge(supplied.loc[supplied.split.eq(split), columns], on=a.KEY,
                         how="left", validate="one_to_one")
    if result.ordinary_bugfix_label.isna().any(): raise ValueError("Missing bugfix labels")
    if not result.window_complete.astype(str).str.lower().isin(["true", "1"]).all():
        raise ValueError("Incomplete bugfix ascertainment windows")
    if not set(result.ordinary_bugfix_label.unique()).issubset({0, 1}): raise ValueError("Nonbinary bugfix labels")
    return result


def standardized_ap(cache, weights, target_prevalence):
    y = cache.y
    observed = np.average(y, weights=weights)
    if not 0 < observed < 1: return np.nan
    reweight = np.where(y == 1, target_prevalence / observed,
                        (1-target_prevalence)/(1-observed))
    return cache.evaluate(weights * reweight)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=a.PACKAGE / "inputs/blinded_package")
    parser.add_argument("--manifest", type=Path, default=a.PACKAGE / "inputs/source_sha256.json")
    parser.add_argument("--bugfix-panel", type=Path, required=True)
    parser.add_argument("--bugfix-sha256", required=True)
    parser.add_argument("--out", type=Path, default=a.PACKAGE / "results/task_a/a6/comparative")
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=a.SEED + 67)
    args = parser.parse_args()
    a.verify_inputs(args.source, args.manifest)
    a.ScoreCache = a.import_archived_metrics(args.source)
    supplied = a.optional_checked_csv(args.bugfix_panel, args.bugfix_sha256, "bugfix")
    train, test = a.load_panel(args.source)
    tr, te = joined_labels(train, supplied, "training"), joined_labels(test, supplied, "holdout")
    args.out.mkdir(parents=True, exist_ok=True)
    target_prevalence = float(train.label.mean())
    caches, scores = {}, te[a.KEY].copy()
    for outcome, label in [("security", "label"), ("ordinary_bugfix", "ordinary_bugfix_label")]:
        ytr, yte = tr[label].to_numpy(), te[label].to_numpy()
        scores[outcome + "_label"] = yte
        if len(set(ytr)) != 2 or len(set(yte)) != 2: raise ValueError("Both classes required for each outcome and split")
        for model, cols in [("conventional", a.HISTORY + a.STRUCTURE),
                            ("composite_replacement", a.HISTORY + ["composite_score"]),
                            ("omega_additive", a.HISTORY + a.STRUCTURE + ["composite_score"])]:
            p, _ = a.fit_predict(tr, te, cols, y=ytr)
            key = outcome + "__" + model
            scores[key] = p
            caches[key] = a.ScoreCache(yte, p, ytr.mean())
    scores.to_csv(args.out / "paired_outcome_scores.csv", index=False)
    _, codes = np.unique(te.repo, return_inverse=True)
    g = int(codes.max()+1)
    rng = np.random.default_rng(args.seed)
    names = list(caches)
    metric_names = ["roc_auc", "average_precision", "ap_at_common_prevalence"]
    point = np.array([[*caches[k].evaluate()[:2], standardized_ap(caches[k], np.ones(len(te)), target_prevalence)] for k in names])
    draws = np.empty((args.bootstrap, len(names), len(metric_names)))
    for b in range(args.bootstrap):
        weights = rng.multinomial(g, np.full(g, 1/g))[codes]
        draws[b] = [[*caches[k].evaluate(weights)[:2], standardized_ap(caches[k], weights, target_prevalence)] for k in names]
    rows = []
    for comparator in ("composite_replacement", "omega_additive"):
        for j, metric in enumerate(metric_names):
            sc, sb = names.index("security__" + comparator), names.index("security__conventional")
            bc, bb = names.index("ordinary_bugfix__" + comparator), names.index("ordinary_bugfix__conventional")
            ds, db = point[sc, j]-point[sb, j], point[bc, j]-point[bb, j]
            empirical = (draws[:, bc, j]-draws[:, bb, j]) - (draws[:, sc, j]-draws[:, sb, j])
            valid = empirical[np.isfinite(empirical)]
            lo, hi = np.quantile(valid, [.025, .975]) if len(valid) else [np.nan, np.nan]
            rows.append({"comparator": comparator, "metric": metric, "security_increment": ds,
                         "ordinary_bugfix_increment": db, "bugfix_minus_security_increment": db-ds,
                         "ci_low": lo, "ci_high": hi, "n_valid": len(valid), "n_bootstrap": args.bootstrap,
                         "common_prevalence": target_prevalence if metric == "ap_at_common_prevalence" else np.nan})
    pd.DataFrame(rows).to_csv(args.out / "comparative_increment_contrasts.csv", index=False)
    np.savez_compressed(args.out / "paired_outcome_bootstrap_draws.npz", draws=draws, models=names, metrics=metric_names)
    a.write_json(args.out / "status.json", {"status": "RUN", "analysis_class": a.ANALYSIS_CLASS,
        "script_sha256": a.sha256(__file__), "input_bugfix_sha256": args.bugfix_sha256,
        "seed": args.seed, "bootstrap_draws": args.bootstrap,
        "common_prevalence_source": "original training security-label prevalence; fixed in all resamples",
        "interpretation": ["Positive increments for both outcomes weaken security specificity.",
                           "Intervals overlapping zero do not establish equal predictive effects. No equivalence margin has been retrospectively declared.",
                           "Common-prevalence AP is a standardized diagnostic, not either outcome's natural-population precision.",
                           "Models are fitted separately for the two outcomes; repository resampling is paired across outcomes."]})


if __name__ == "__main__": main()
