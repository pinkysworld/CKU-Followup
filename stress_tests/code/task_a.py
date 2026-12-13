#!/usr/bin/env python3
"""Exploratory stress tests of the inspected CKU holdout; Python >=3.11.

No manuscript is modified. All estimators are fitted on training repositories.
Run ``python code/task_a.py --task all`` from the follow-up package directory.
The immutable supplied ScoreCache implements the paper's frequency-weighted
metrics; its source is checked against the input SHA-256 manifest before import.
"""
from __future__ import annotations

import os
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")
import argparse
import hashlib
import importlib.util
import itertools
import json
import platform
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.exceptions import ConvergenceWarning

PACKAGE = Path(__file__).resolve().parents[1]
EXPECTED_MANIFEST_SHA256 = "608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74"
ANALYSIS_CLASS = "(a) reanalysis of existing holdout; exploratory; holdout not untouched"
SEED = 20261212
MAIN = "e20_external_replication__expanded7_with_gitea__audited_v1"
VERSIONS = ["e20_external_replication__larger_in_corpus_to_external__audited",
            "e20_external_replication__expanded7_no_gitea__audited_v1", MAIN]
KEY = ["repo", "snapshot_key", "file_path"]
HISTORY = ["log_loc", "log_size_bytes", "directory_depth",
           "log_prior_touches_total", "log_prior_touches_365d", "log_total_churn",
           "log_churn_365d", "author_count_total", "author_count_365d", "file_age_days"]
STRUCTURE = ["cyclomatic_density", "halstead_volume"]
METRICS = ["roc_auc", "average_precision", "brier_score", "log_loss"]
FROZEN_BASE = "baseline_history_plus_structure"
FROZEN_PLUS = "baseline_plus_composite"


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, (float, np.floating)): return float(o) if np.isfinite(o) else None
    if isinstance(o, Path): return str(o)
    return o


def write_json(path, value):
    Path(path).write_text(json.dumps(clean(value), indent=2, allow_nan=False) + "\n")


def verify_inputs(source, manifest):
    if sha256(manifest) != EXPECTED_MANIFEST_SHA256:
        raise ValueError("Source manifest hash differs from the frozen supplied-package manifest")
    expected = json.loads(Path(manifest).read_text())
    checked = []
    for rel, digest in expected.items():
        path = source / rel
        if not path.exists() and rel.split("/")[0] != "repository":
            # Public release: confidential peer-review documents (manuscript drafts,
            # reviewer comments, review registers) are withheld; all data and code
            # inputs under repository/ are still verified byte for byte.
            checked.append({"path": rel, "sha256": None, "withheld_in_public_release": True})
            continue
        actual = sha256(path)
        if actual != digest: raise ValueError(f"Input SHA-256 mismatch: {rel}")
        checked.append({"path": rel, "sha256": actual})
    return checked


def import_archived_metrics(source):
    path = source / "repository/revision/reanalyze_prediction.py"
    spec = importlib.util.spec_from_file_location("archived_prediction", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ScoreCache


def prepare(df):
    df = df.copy().reset_index(drop=True)
    if df.duplicated(KEY).any(): raise ValueError("Duplicate panel key")
    if not set(df.label.unique()).issubset({0, 1}): raise ValueError("Nonbinary label")
    df["log_age"] = np.log1p(df.file_age_days.clip(lower=0))
    df["language"] = df.suffix.map({".c": "C_family", ".h": "C_family", ".cc": "C_family",
                                     ".cpp": "C_family", ".py": "Python", ".go": "Go"}).fillna("Other")
    return df


def load_panel(source, version=MAIN):
    path = source / "repository/data/results" / version
    return (prepare(pd.read_csv(path / "train_file_level_dataset.csv")),
            prepare(pd.read_csv(path / "holdout_file_level_dataset.csv")))


def load_frozen(source, test, version=MAIN):
    f = pd.read_csv(source / "repository/data/results" / version / "heldout_predictions.csv")
    scores = {}
    for name in (FROZEN_BASE, FROZEN_PLUS):
        part = f.loc[f.model.eq(name), KEY + ["label", "score"]]
        aligned = test[KEY + ["label"]].merge(part, on=KEY, how="left", validate="one_to_one",
                                             suffixes=("_panel", "_score"))
        if aligned.score.isna().any() or not aligned.label_panel.equals(aligned.label_score):
            raise ValueError("Saved-score join mismatch")
        scores[name] = aligned.score.to_numpy()
    return scores


def fit_predict(train, test, numeric, categorical=("suffix",), y=None):
    steps = [("numeric", Pipeline([("impute", SimpleImputer(strategy="median")),
                                    ("scale", StandardScaler())]), list(numeric))]
    if categorical:
        steps.append(("categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                                                ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), list(categorical)))
    model = Pipeline([("preprocess", ColumnTransformer(steps, sparse_threshold=0)),
                      ("model", LogisticRegression(C=1.0, tol=1e-8, max_iter=5000, random_state=SEED))])
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        model.fit(train, train.label.to_numpy() if y is None else y)
    if any(issubclass(w.category, ConvergenceWarning) for w in caught):
        raise RuntimeError("Logistic fit did not converge; no unreliable output emitted")
    return model.predict_proba(test)[:, 1], model


def score_metrics(y, p, qtrain):
    return dict(zip(METRICS, ScoreCache(y, p, qtrain).evaluate()[:4]))


def metrics_frame(test, predictions, qtrain):
    return pd.DataFrame([{"model": name, "n": len(test), "positives": int(test.label.sum()),
                          "prevalence": float(test.label.mean()), **score_metrics(test.label, p, qtrain)}
                         for name, p in predictions.items()])


def paired_bootstrap(test, predictions, qtrain, contrasts, draws, seed):
    """Paper's paired, fixed-model, whole-repository percentile bootstrap."""
    names = list(predictions)
    caches = [ScoreCache(test.label, predictions[name], qtrain) for name in names]
    _, codes = np.unique(test.repo, return_inverse=True)
    g = int(codes.max() + 1)
    rng = np.random.default_rng(seed)
    result = np.empty((draws, len(names), len(METRICS)))
    points = np.array([cache.evaluate()[:4] for cache in caches])
    for b in range(draws):
        weights = rng.multinomial(g, np.full(g, 1 / g))[codes]
        result[b] = [cache.evaluate(weights)[:4] for cache in caches]
    rows = []
    for plus, base in contrasts:
        ix, iy = names.index(plus), names.index(base)
        for j, metric in enumerate(METRICS):
            d = result[:, ix, j] - result[:, iy, j]
            finite = d[np.isfinite(d)]
            lo, hi = np.quantile(finite, [.025, .975]) if len(finite) else [np.nan, np.nan]
            rows.append({"comparator": plus, "baseline": base, "metric": metric,
                         "estimate": points[ix, j] - points[iy, j], "ci_low": lo, "ci_high": hi,
                         "n_draws": draws, "n_valid": len(finite), "repository_blocks": g,
                         "inference_scope": "fixed fitted models and supplied labels; selected repositories"})
    return pd.DataFrame(rows), result, names


def bands(train, test):
    rank_decile = pd.qcut(test.composite_score.rank(method="first"), 10, labels=False).to_numpy() + 1
    legacy = np.where(rank_decile <= 4, "low_Q1_Q4", np.where(rank_decile <= 6, "middle_Q5_Q6", "high_Q7_Q10"))
    cuts = train.composite_score.quantile([.25, .5, .75]).to_numpy()
    quartile = np.searchsorted(cuts, test.composite_score.to_numpy(), side="left") + 1
    return {"legacy_holdout_deciles": legacy, "training_quartiles": np.array([f"Q{i}" for i in quartile])}


def band_rows(train, test, predictions):
    out = []
    for definition, allocation in bands(train, test).items():
        for band in sorted(set(allocation)):
            ix = allocation == band
            y = test.label.to_numpy()[ix]
            for name, score in predictions.items():
                p = np.asarray(score)[ix]
                prevalence = float(y.mean())
                out.append({"definition": definition, "band": band, "model": name, "n": int(ix.sum()),
                            "positives": int(y.sum()), "observed_prevalence": prevalence,
                            "mean_score": float(p.mean()), "observed_minus_predicted": float(y.mean() - p.mean()),
                            "score_prevalence_ratio": float(p.mean() / prevalence) if prevalence else np.nan,
                            **score_metrics(y, p, float(train.label.mean()))})
    return pd.DataFrame(out)


def p2_high_low(train, test, p, y=None):
    allocation = bands(train, test)["legacy_holdout_deciles"]
    yy = test.label.to_numpy() if y is None else np.asarray(y)
    high, low = allocation == "high_Q7_Q10", allocation == "low_Q1_Q4"
    gh = float(np.mean(yy[high] - p[high])); gl = float(np.mean(yy[low] - p[low]))
    return {"high_observed_minus_predicted": gh, "low_observed_minus_predicted": gl,
            "high_minus_low_signed_gap": gh - gl,
            "high_minus_low_absolute_gap": abs(gh) - abs(gl),
            "high_prevalence": float(yy[high].mean()), "low_prevalence": float(yy[low].mean())}


def shuffled_feature(frame, rng, conditional):
    values = frame.composite_score.to_numpy().copy()
    if not conditional: return values[rng.permutation(len(values))]
    # Quantile boundaries use only LOC, separately within each repository/split.
    deciles = frame.groupby("repo", sort=False)["loc"].transform(
        lambda s: pd.qcut(s, 10, labels=False, duplicates="drop").fillna(0))
    for _, idx in frame.groupby([frame.repo, deciles], sort=False).groups.items():
        ix = np.asarray(list(idx), dtype=int)
        values[ix] = values[rng.permutation(ix)]
    return values


def task_a1(args, train, test, out):
    conventional, _ = fit_predict(train, test, HISTORY + STRUCTURE)
    replacement, _ = fit_predict(train, test, HISTORY + ["composite_score"])
    additive, _ = fit_predict(train, test, HISTORY + STRUCTURE + ["composite_score"])
    gzip, _ = fit_predict(train, test, HISTORY + ["ci_gzip"])
    gzip_added, _ = fit_predict(train, test, HISTORY + STRUCTURE + ["ci_gzip"])
    gzip_only, _ = fit_predict(train, test, ["ci_gzip"], categorical=())
    predictions = {"conventional": conventional, "omega_replacement": replacement,
                   "omega_additive": additive, "gzip_replacement": gzip,
                   "gzip_additive": gzip_added, "gzip_unadjusted": gzip_only}
    q = float(train.label.mean())
    metrics_frame(test, predictions, q).to_csv(out / "observed_metrics.csv", index=False)
    baseline = score_metrics(test.label, conventional, q)
    draws = []
    for kind in ("within_repository_loc_decile", "marginal_permutation"):
        rng = np.random.default_rng(np.random.SeedSequence([args.seed, 11, kind == "marginal_permutation"]))
        for draw in range(args.placebo_replicates):
            tr, te = train.copy(), test.copy()
            tr["placebo"] = shuffled_feature(tr, rng, kind.startswith("within"))
            te["placebo"] = shuffled_feature(te, rng, kind.startswith("within"))
            for parameterization, cols in [("replacement", HISTORY), ("additive", HISTORY + STRUCTURE)]:
                p, _ = fit_predict(tr, te, cols + ["placebo"])
                m = score_metrics(test.label, p, q)
                draws.append({"placebo": kind, "draw": draw, "parameterization": parameterization,
                              **m, **{f"delta_{k}": m[k] - baseline[k] for k in METRICS}})
            if (draw + 1) % 25 == 0: print(f"A1 {kind}: {draw+1}/{args.placebo_replicates}", flush=True)
    df = pd.DataFrame(draws)
    df.to_csv(out / "placebo_distribution.csv", index=False)
    summary = []
    for (kind, parameterization), part in df.groupby(["placebo", "parameterization"]):
        observed = score_metrics(test.label, predictions[f"omega_{parameterization}"], q)
        for metric in ("roc_auc", "average_precision"):
            value = observed[metric] - baseline[metric]
            dist = part[f"delta_{metric}"].to_numpy()
            lo, hi = np.quantile(dist, [.025, .975])
            count = int((dist >= value).sum())
            tail = (1 + count) / (1 + len(dist))
            summary.append({"placebo": kind, "parameterization": parameterization, "metric": metric,
                            "observed_delta": value, "placebo_q025": lo, "placebo_median": np.median(dist),
                            "placebo_q975": hi, "inside_central_95pct_placebo_envelope": lo <= value <= hi,
                            "upper_tail_fraction_plus_one": tail, "tail_mc_se_approx": np.sqrt(tail*(1-tail)/len(dist)),
                            "n_replicates": len(dist), "formal_randomization_p_value": False})
    pd.DataFrame(summary).to_csv(out / "placebo_comparison.csv", index=False)
    ci, raw, names = paired_bootstrap(test, predictions, q,
        [(name, "conventional") for name in predictions if name != "conventional"], args.bootstrap, args.seed + 11)
    ci.to_csv(out / "observed_paired_repository_intervals.csv", index=False)
    np.savez_compressed(out / "observed_bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "placebo_replicates": args.placebo_replicates, "bootstrap_draws": args.bootstrap,
        "notes": ["Fresh tightly optimized fits; do not subtract a placebo fit from the frozen loosely optimized comparator.",
                  "Marginal permutation preserves each split's empirical omega distribution exactly; labels are never used.",
                  "Row-level conditional permutations break repeated-file correlations. The empirical envelope is a sensitivity benchmark, not an exact null test.",
                  "Replacement comparison changes conventional-feature parameterization; additive comparison retains both conventional features."]})


def rcs_basis(x, knots):
    """Restricted cubic spline: linear term + K-2 nonlinear terms, linear tails."""
    x = np.asarray(x, dtype=float)
    t = np.asarray(knots, dtype=float)
    result = [x]
    for knot in t[:-2]:
        h = (np.maximum(x-knot, 0)**3
             - np.maximum(x-t[-2], 0)**3*(t[-1]-knot)/(t[-1]-t[-2])
             + np.maximum(x-t[-1], 0)**3*(t[-2]-knot)/(t[-1]-t[-2])) / (t[-1]-t[0])**2
        result.append(h)
    return np.column_stack(result)


def spline_design(train, test, interactions):
    tr, te = train.copy(), test.copy()
    names = [c for c in HISTORY if c not in ("log_loc", "log_size_bytes", "file_age_days")] + STRUCTURE
    details = []
    language_levels = sorted(train.language.unique())
    for column in ("log_loc", "log_size_bytes", "log_age"):
        median = float(train[column].median())
        knots = np.unique(train[column].fillna(median).quantile([.05, .275, .5, .725, .95]).to_numpy())
        if len(knots) < 3: raise ValueError(f"Too few unique spline knots for {column}")
        for frame in (tr, te):
            basis = rcs_basis(frame[column].fillna(median), knots)
            for j in range(basis.shape[1]):
                frame[f"{column}_rcs{j}"] = basis[:, j]
                if interactions:
                    # Reference language omitted to avoid duplicate common basis.
                    for lang in language_levels[1:]:
                        frame[f"{column}_rcs{j}_by_{lang}"] = basis[:, j] * frame.language.eq(lang)
        names += [f"{column}_rcs{j}" for j in range(len(knots)-1)]
        if interactions:
            names += [f"{column}_rcs{j}_by_{lang}" for j in range(len(knots)-1) for lang in language_levels[1:]]
        details.append({"variable": column, "training_median": median, "knots": knots.tolist(),
                        "knot_quantiles": [.05, .275, .5, .725, .95], "basis_df": len(knots)-1})
    return tr, te, names, details


def task_a2(args, train, test, out):
    support = pd.concat([train.assign(split="training"), test.assign(split="holdout")]).groupby(
        ["split", "language"]).label.agg(n="size", positives="sum").reset_index()
    support.to_csv(out / "language_support.csv", index=False)
    absent = sorted(set(test.language) - set(train.language))
    predictions = {}
    metadata = {}
    for interactions in (False, True):
        tr, te, columns, knots = spline_design(train, test, interactions)
        prefix = "language_interactions" if interactions else "pooled_splines"
        for extra in (False, True):
            name = prefix + ("_omega" if extra else "_conventional")
            predictions[name], model = fit_predict(tr, te, columns + (["composite_score"] if extra else []),
                                                  categorical=("suffix", "language"))
            metadata[name] = {"numeric_features": columns + (["composite_score"] if extra else []),
                              "knots": knots, "unseen_target_languages": absent,
                              "valid_target_language_interaction_estimates": not absent if interactions else None,
                              "iterations": int(model.named_steps["model"].n_iter_[0])}
    q = float(train.label.mean())
    metrics_frame(test, predictions, q).to_csv(out / "metrics.csv", index=False)
    ci, raw, names = paired_bootstrap(test, predictions, q,
        [(f"{p}_omega", f"{p}_conventional") for p in ("pooled_splines", "language_interactions")],
        args.bootstrap, args.seed + 22)
    ci.to_csv(out / "paired_repository_intervals.csv", index=False)
    np.savez_compressed(out / "bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    write_json(out / "model_details.json", metadata)
    write_json(out / "status.json", {"status": "PARTIAL: pooled spline sensitivity RUN; requested target-language interaction control NOT ESTIMABLE" if absent else "RUN",
        "analysis_class": ANALYSIS_CLASS, "unseen_holdout_languages": absent,
        "notes": ["All knots, imputation and scaling are fitted on training data only.",
                  "Unknown target languages receive the common spline prediction. This is a fallback assumption, not an estimated language interaction.",
                  "No current training data identify Python/Go interactions. New labelled training repositories are needed; moving test labels into fitting would violate the heldout design."]})


def task_a3(args, train, test, out):
    version_rows = []
    for version in VERSIONS:
        tr, te = load_panel(args.source, version)
        p = load_frozen(args.source, te, version)
        base = score_metrics(te.label, p[FROZEN_BASE], float(tr.label.mean()))
        plus = score_metrics(te.label, p[FROZEN_PLUS], float(tr.label.mean()))
        version_rows.append({"version": version, "n": len(te), "positives": int(te.label.sum()),
                             "n_repositories": te.repo.nunique(), "repositories": ";".join(sorted(te.repo.unique())),
                             **{f"conventional_{m}": base[m] for m in METRICS},
                             **{f"composite_{m}": plus[m] for m in METRICS},
                             **{f"delta_{m}": plus[m]-base[m] for m in METRICS}})
    pd.DataFrame(version_rows).to_csv(out / "holdout_versions.csv", index=False)
    p = load_frozen(args.source, test)
    rows = []
    repos = sorted(test.repo.unique())
    for size in range(1, len(repos)+1):
        for subset in itertools.combinations(repos, size):
            ix = test.repo.isin(subset).to_numpy()
            n_positive = int(test.label.to_numpy()[ix].sum())
            if n_positive < 20: continue
            base = score_metrics(test.label.to_numpy()[ix], p[FROZEN_BASE][ix], float(train.label.mean()))
            plus = score_metrics(test.label.to_numpy()[ix], p[FROZEN_PLUS][ix], float(train.label.mean()))
            rows.append({"repositories": ";".join(subset), "n_repositories": size, "n": int(ix.sum()),
                         "positives": n_positive, "prevalence": n_positive/int(ix.sum()),
                         **{f"conventional_{m}": base[m] for m in METRICS},
                         **{f"composite_{m}": plus[m] for m in METRICS},
                         **{f"delta_{m}": plus[m]-base[m] for m in METRICS}})
    df = pd.DataFrame(rows)
    df.to_csv(out / "all_repository_subsets_min20positives.csv", index=False)
    summary = []
    for metric in ("roc_auc", "average_precision"):
        a = df[f"delta_{metric}"]
        summary.append({"metric": metric, "eligible_subsets": len(a), "minimum": a.min(),
                        "q025": a.quantile(.025), "q25": a.quantile(.25), "median": a.median(),
                        "q75": a.quantile(.75), "q975": a.quantile(.975), "maximum": a.max(),
                        "negative_subsets": int((a < 0).sum()), "zero_subsets": int((a == 0).sum()),
                        "positive_subsets": int((a > 0).sum())})
    pd.DataFrame(summary).to_csv(out / "selection_sensitivity_summary.csv", index=False)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "minimum_positives": 20, "notes": ["Historical archived models/splits are recomputed from saved scores; no refitting or overwriting.",
        "Subsets overlap extensively. Their empirical distribution is a finite sensitivity enumeration, not a sampling distribution or selection-adjusted confidence interval.",
        "AP also changes with subset prevalence. Counts and prevalence accompany every subset; all eligible subsets are retained.",
        "Historical versions can differ in observations and fitted models as well as repository composition."]})


def optional_checked_csv(path, digest, description):
    if path is None: return None
    if not digest or sha256(path) != digest: raise ValueError(f"A matching --{description}-sha256 is required")
    return pd.read_csv(path)


def fn_flip(frame, rng, rate, unit):
    y = frame.label.to_numpy().copy()
    positives = np.flatnonzero(y == 1)
    target = int(np.ceil(rate * len(positives)))
    if unit == "row": selected = rng.choice(positives, min(target, len(positives)), replace=False)
    else:
        selected = []
        positive_groups = list(frame.loc[frame.label.eq(1)].groupby(["repo", "file_path"], sort=True).groups.values())
        for j in rng.permutation(len(positive_groups)):
            selected.extend(positive_groups[j])
            if len(selected) >= target: break
        selected = np.asarray(selected, dtype=int)
    y[selected] = 0
    return y, len(selected), target


def fp_candidates(frame, candidates, split):
    if candidates is None: return np.array([], dtype=int)
    required = set(KEY + ["split", "fixing_commit", "verified_cochanged"])
    if not required.issubset(candidates): raise ValueError(f"Cochanged candidates require {sorted(required)}")
    selected = candidates.loc[candidates.split.eq(split) & candidates.verified_cochanged.astype(str).str.lower().isin(["true", "1"])]
    matched = frame.reset_index(names="row_index").merge(selected[KEY].drop_duplicates(), on=KEY, how="inner", validate="one_to_one")
    return matched.loc[matched.label.eq(0), "row_index"].to_numpy(dtype=int)


def task_a4(args, train, test, out):
    candidates = optional_checked_csv(args.cochanged_candidates, args.cochanged_sha256, "cochanged")
    q = float(train.label.mean())
    clean_predictions = {}
    for model, cols in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"])]:
        clean_predictions[model], _ = fit_predict(train, test, cols)
    metrics_frame(test, clean_predictions, q).to_csv(out / "clean_metrics.csv", index=False)
    band_rows(train, test, clean_predictions).to_csv(out / "clean_calibration_bands.csv", index=False)
    candidate_train, candidate_test = fp_candidates(train, candidates, "training"), fp_candidates(test, candidates, "holdout")
    rows = []
    scenarios = ["false_negatives_only"] + (["false_negatives_plus_cochanged_false_positives"] if candidates is not None else [])
    for rate in (.05, .10, .20):
        for unit in ("row", "file_block"):
            for draw in range(args.noise_replicates):
                rng = np.random.default_rng(np.random.SeedSequence([args.seed, 44, int(rate*100), int(unit == "file_block"), draw]))
                ytr, ntr, targettr = fn_flip(train, rng, rate, unit)
                yte, nte, targette = fn_flip(test, rng, rate, unit)
                for scenario in scenarios:
                    yt, yh = ytr.copy(), yte.copy()
                    fptr = fpte = 0
                    if scenario.endswith("false_positives"):
                        fptr, fpte = min(ntr, len(candidate_train)), min(nte, len(candidate_test))
                        yt[rng.choice(candidate_train, fptr, replace=False)] = 1
                        yh[rng.choice(candidate_test, fpte, replace=False)] = 1
                    for regime in ("evaluation_labels_only", "refit_noisy_training_and_evaluation"):
                        results = {}
                        for model, cols in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"])]:
                            p = clean_predictions[model] if regime == "evaluation_labels_only" else fit_predict(train, test, cols, y=yt)[0]
                            results[model] = {**score_metrics(yh, p, float(yt.mean())), **p2_high_low(train, test, p, yh)}
                        rows.append({"scenario": scenario, "unit": unit, "target_rate": rate, "draw": draw, "regime": regime,
                                     "training_fn_target": targettr, "training_fn_actual": ntr, "holdout_fn_target": targette,
                                     "holdout_fn_actual": nte, "training_fp_actual": fptr, "holdout_fp_actual": fpte,
                                     "training_fn_realized_rate": ntr/int(train.label.sum()),
                                     "holdout_fn_realized_rate": nte/int(test.label.sum()),
                                     "training_positive_labels_after": int(yt.sum()), "holdout_positive_labels_after": int(yh.sum()),
                                     **{f"{model}_{k}": value for model in results for k, value in results[model].items()},
                                     **{f"delta_{k}": results['composite'][k]-results['conventional'][k] for k in METRICS}})
            print(f"A4 rate={rate}, unit={unit}: {args.noise_replicates} repetitions", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "noise_replicates.csv", index=False)
    summary = []
    endpoints = ["delta_roc_auc", "delta_average_precision", "composite_high_observed_minus_predicted",
                 "composite_high_minus_low_signed_gap", "composite_high_minus_low_absolute_gap"]
    for keys, part in df.groupby(["scenario", "unit", "target_rate", "regime"]):
        for metric in endpoints:
            z = part[metric]
            summary.append(dict(zip(["scenario", "unit", "target_rate", "regime"], keys),
                                metric=metric, n_repetitions=len(z), q025=z.quantile(.025), median=z.median(),
                                q975=z.quantile(.975), fraction_above_zero=(z > 0).mean()))
    pd.DataFrame(summary).to_csv(out / "noise_summary.csv", index=False)
    pd.DataFrame(columns=KEY + ["split", "fixing_commit", "verified_cochanged"]).to_csv(out / "cochanged_candidates_REQUIRED_SCHEMA.csv", index=False)
    write_json(out / "status.json", {"status": "PARTIAL: false-negative sensitivity RUN; cochanged false-positive scenario NOT RUN" if candidates is None else "RUN",
        "analysis_class": ANALYSIS_CLASS, "noise_replicates": args.noise_replicates,
        "cochanged_source": str(args.cochanged_candidates) if candidates is not None else None,
        "cochanged_sha256": args.cochanged_sha256,
        "notes": ["Rounding is ceiling(rate * positives); with rare positives, the realized fraction can differ from target.",
                  "File-block deletion changes all positive snapshots of the same path and may overshoot the requested fraction. It approximates missed path mappings, not advisory-specific label removal.",
                  "The row scenario is exact after integer rounding but ignores repeated-file dependence; both are reported.",
                  "Missingness simulation does not estimate actual label-error rates. Surviving conclusions are conditional on these noise mechanisms.",
                  "No cochanged-file candidate pool is supplied. Ordinary negatives are not silently relabelled as verified cochanged files.",
                  "Intervals across noise repetitions describe the stipulated perturbation distribution, not population confidence intervals."]})


def task_a5(args, train, test, out):
    predictions, oof_rows, fold_rows, parameters = {}, [], [], []
    logo = LeaveOneGroupOut()
    for model_name, columns in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"])]:
        oof = np.full(len(train), np.nan)
        for fold, (itr, ite) in enumerate(logo.split(train, train.label, train.repo)):
            heldout_repo = ";".join(sorted(train.repo.iloc[ite].unique()))
            if set(train.repo.iloc[itr]) & set(train.repo.iloc[ite]): raise AssertionError("CV repository leakage")
            p, fitted = fit_predict(train.iloc[itr], train.iloc[ite], columns)
            oof[ite] = p
            fold_rows.append({"model": model_name, "fold": fold, "validation_repository": heldout_repo,
                              "training_n": len(itr), "training_positives": int(train.label.iloc[itr].sum()),
                              "validation_n": len(ite), "validation_positives": int(train.label.iloc[ite].sum()),
                              "iterations": int(fitted.named_steps["model"].n_iter_[0])})
        if not np.isfinite(oof).all(): raise AssertionError("Incomplete OOF scores")
        full, _ = fit_predict(train, test, columns)
        pclip = np.clip(oof, 1e-15, 1-1e-15)
        logits = np.log(pclip/(1-pclip)).reshape(-1, 1)
        platt = LogisticRegression(C=1e6, tol=1e-10, max_iter=5000, random_state=args.seed)
        platt.fit(logits, train.label)
        fclip = np.clip(full, 1e-15, 1-1e-15)
        iso = IsotonicRegression(out_of_bounds="clip").fit(oof, train.label)
        predictions[f"{model_name}_raw"] = full
        predictions[f"{model_name}_platt"] = platt.predict_proba(np.log(fclip/(1-fclip)).reshape(-1, 1))[:, 1]
        predictions[f"{model_name}_isotonic"] = iso.predict(full)
        oof_rows.append(train[KEY + ["label"]].assign(model=model_name, oof_score=oof))
        parameters.append({"model": model_name, "platt_intercept": float(platt.intercept_[0]),
                           "platt_logit_slope": float(platt.coef_[0, 0]), "platt_C": 1e6,
                           "isotonic_X_thresholds": iso.X_thresholds_.tolist(),
                           "isotonic_y_thresholds": iso.y_thresholds_.tolist()})
    q = float(train.label.mean())
    pd.concat(oof_rows, ignore_index=True).to_csv(out / "training_repository_oof_scores.csv", index=False)
    pd.DataFrame(fold_rows).to_csv(out / "training_cv_folds.csv", index=False)
    metrics_frame(test, predictions, q).to_csv(out / "metrics.csv", index=False)
    band_rows(train, test, predictions).to_csv(out / "all_observation_calibration_bands.csv", index=False)
    score_table = test[KEY + ["label", "composite_score"]].copy()
    for name, values in predictions.items(): score_table[name] = values
    score_table.to_csv(out / "holdout_scores.csv", index=False)
    contrasts = [(f"{model}_{method}", f"{model}_raw") for model in ("conventional", "composite") for method in ("platt", "isotonic")]
    ci, raw, names = paired_bootstrap(test, predictions, q, contrasts, args.bootstrap, args.seed + 55)
    ci.to_csv(out / "paired_recalibration_intervals.csv", index=False)
    np.savez_compressed(out / "bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    allocations = bands(train, test)
    _, codes = np.unique(test.repo, return_inverse=True)
    g = int(codes.max() + 1)
    rng = np.random.default_rng(args.seed + 56)
    weights = rng.multinomial(g, np.full(g, 1/g), size=args.bootstrap)[:, codes]
    br = []
    for definition, alloc in allocations.items():
        for band in sorted(set(alloc)):
            ix = alloc == band
            w = weights[:, ix]
            denominator = w.sum(axis=1)
            valid = denominator > 0
            for model, p in predictions.items():
                gap = w[valid] @ (test.label.to_numpy()[ix] - p[ix]) / denominator[valid]
                lo, hi = np.quantile(gap, [.025, .975])
                br.append({"definition": definition, "band": band, "model": model,
                           "observed_minus_predicted": float(np.mean(test.label.to_numpy()[ix] - p[ix])),
                           "ci_low": lo, "ci_high": hi, "n_bootstrap": args.bootstrap,
                           "n_valid": int(valid.sum()), "cluster": "repository"})
    pd.DataFrame(br).to_csv(out / "band_signed_gap_repository_intervals.csv", index=False)
    write_json(out / "calibrator_parameters.json", parameters)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "calibration_training": "leave-one-training-repository-out OOF probabilities, pooled training labels only",
        "notes": ["No holdout label is used for model fitting, calibrator fitting, knot placement or method selection.",
                  "Both recalibration methods are reported; no winner is selected from holdout results.",
                  "Training-repository calibration need not repair a different target prevalence or unobserved language shift.",
                  "Platt uses an intercept and slope on clipped log-odds with weak L2 regularization C=1e6; isotonic may create score ties.",
                  "Uncertainty is conditional on fitted calibrators and models. Repeated training-fit uncertainty is not included."]})


def task_a6(args, train, test, out):
    labels = optional_checked_csv(args.bugfix_panel, args.bugfix_sha256, "bugfix")
    if labels is None:
        pd.DataFrame(columns=["split"] + KEY + ["ordinary_bugfix_label", "window_complete", "coding_rule"] ).to_csv(
            out / "bugfix_panel_REQUIRED_SCHEMA.csv", index=False)
        write_json(out / "status.json", {"status": "NOT RUN", "analysis_class": ANALYSIS_CLASS,
            "reason": "Attached ordinary-bugfix audit contains selected matched controls, not complete forward-window event labels for the training and holdout panels.",
            "next_step": "Use task_a_prepare_labels.py with local Git repositories; blind-code all candidates and attest coverage, then map events and run this task with the resulting SHA-256.",
            "invalid_shortcut": "Do not code every file absent from the matched-control audit as an ordinary-bugfix negative."})
        return
    required = {"split", *KEY, "ordinary_bugfix_label", "window_complete", "coding_rule"}
    if not required.issubset(labels): raise ValueError(f"Bugfix panel requires {sorted(required)}")
    frames = []
    for split, frame in [("training", train), ("holdout", test)]:
        joined = frame.merge(labels.loc[labels.split.eq(split), KEY + ["ordinary_bugfix_label", "window_complete", "coding_rule"]],
                             on=KEY, how="left", validate="one_to_one")
        if joined.ordinary_bugfix_label.isna().any() or not joined.window_complete.astype(str).str.lower().isin(["true", "1"]).all():
            raise ValueError("Every panel observation needs a documented complete ordinary-bugfix window")
        if not set(joined.ordinary_bugfix_label.unique()).issubset({0, 1}): raise ValueError("Bugfix labels must be binary")
        joined["security_label"] = joined.label
        joined["label"] = joined.ordinary_bugfix_label.astype(int)
        frames.append(joined)
    tr, te = frames
    if tr.label.nunique() != 2 or te.label.nunique() != 2: raise ValueError("Both outcomes required in each split")
    predictions = {}
    for name, columns in [("conventional", HISTORY + STRUCTURE), ("composite", HISTORY + ["composite_score"]),
                           ("conventional_plus_omega", HISTORY + STRUCTURE + ["composite_score"])]:
        predictions[name], _ = fit_predict(tr, te, columns)
    q = float(tr.label.mean())
    metrics_frame(te, predictions, q).to_csv(out / "bugfix_metrics.csv", index=False)
    band_rows(tr, te, predictions).to_csv(out / "bugfix_calibration_bands.csv", index=False)
    ci, raw, names = paired_bootstrap(te, predictions, q,
        [("composite", "conventional"), ("conventional_plus_omega", "conventional")], args.bootstrap, args.seed + 66)
    ci.to_csv(out / "bugfix_paired_repository_intervals.csv", index=False)
    np.savez_compressed(out / "bugfix_bootstrap_draws.npz", draws=raw, models=names, metrics=METRICS)
    write_json(out / "status.json", {"status": "RUN", "analysis_class": ANALYSIS_CLASS,
        "bugfix_panel_sha256": args.bugfix_sha256,
        "notes": ["Compare within-outcome increments, not raw AP values across outcomes with different prevalence.",
                  "A positive bugfix association weakens security specificity; failure to detect one does not establish specificity or equivalence.",
                  "The bugfix endpoint is the prospectively declared coding rule, not a guarantee of all latent maintenance defects."]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=PACKAGE / "inputs/blinded_package")
    parser.add_argument("--manifest", type=Path, default=PACKAGE / "inputs/source_sha256.json")
    parser.add_argument("--out", type=Path, default=PACKAGE / "results/task_a")
    parser.add_argument("--task", choices=["all", "a1", "a2", "a3", "a4", "a5", "a6"], default="all")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--placebo-replicates", type=int, default=499)
    parser.add_argument("--noise-replicates", type=int, default=100)
    parser.add_argument("--cochanged-candidates", type=Path)
    parser.add_argument("--cochanged-sha256")
    parser.add_argument("--bugfix-panel", type=Path)
    parser.add_argument("--bugfix-sha256")
    args = parser.parse_args()
    if min(args.bootstrap, args.placebo_replicates, args.noise_replicates) < 1:
        parser.error("Replication counts must be positive")
    args.out.mkdir(parents=True, exist_ok=True)
    checked = verify_inputs(args.source, args.manifest)
    global ScoreCache
    ScoreCache = import_archived_metrics(args.source)
    train, test = load_panel(args.source)
    pd.DataFrame(checked).to_csv(args.out / "verified_input_sha256.csv", index=False)
    functions = {"a1": task_a1, "a2": task_a2, "a3": task_a3, "a4": task_a4, "a5": task_a5, "a6": task_a6}
    for name in (list(functions) if args.task == "all" else [args.task]):
        out = args.out / name
        out.mkdir(parents=True, exist_ok=True)
        t0 = time.monotonic()
        print(f"Starting {name}; {ANALYSIS_CLASS}", flush=True)
        functions[name](args, train, test, out)
        receipt = {"task": name, "analysis_class": ANALYSIS_CLASS, "command": sys.argv,
                   "seed": args.seed, "bootstrap": args.bootstrap, "placebo_replicates": args.placebo_replicates,
                   "noise_replicates": args.noise_replicates, "python": platform.python_version(),
                   "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                   "source_manifest_sha256": sha256(args.manifest), "script_sha256": sha256(__file__),
                   "elapsed_seconds": time.monotonic()-t0,
                   "output_sha256": {p.name: sha256(p) for p in sorted(out.iterdir()) if p.is_file() and p.name != "run_receipt.json"}}
        write_json(out / "run_receipt.json", receipt)
        print(f"Completed {name} in {receipt['elapsed_seconds']:.1f} seconds", flush=True)


if __name__ == "__main__":
    main()
