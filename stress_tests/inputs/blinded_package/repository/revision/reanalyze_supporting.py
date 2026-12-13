#!/usr/bin/env python3
"""Offline audit and supporting reanalysis of the supplied CKU-Sim release.

This program reads the saved CSV observations. It does not collect source code,
create new human audit judgments, or treat a retrospective analysis as registered.
All inferential quantities are exploratory. In particular, four intervention
repositories do not support a precise causal effect or a parallel-trends test.

Run from any directory: python revision/reanalyze_supporting.py --repo-root PATH
Dependencies: numpy, pandas, scipy, scikit-learn (the coefficient decomposition).
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


HISTORY = ["log_loc", "log_size_bytes", "directory_depth",
           "log_prior_touches_total", "log_prior_touches_365d",
           "log_total_churn", "log_churn_365d", "author_count_total",
           "author_count_365d", "file_age_days"]
MODEL_SPECS = {
    "baseline_size": ["log_loc", "log_size_bytes", "directory_depth"],
    "baseline_history": HISTORY,
    "baseline_history_plus_structure": HISTORY + ["cyclomatic_density", "halstead_volume"],
    "baseline_plus_composite": HISTORY + ["composite_score"],
}
PRIMARY_E20 = "e20_external_replication__expanded7_with_gitea__audited_v1"
PRIMARY_E21 = "e21_security_negative_control__audited"
PRIMARY_E26 = "e26_external_intervention_securityfile_enriched__focused4_h1825_v1"
METRICS = ["score", "absolute_error", "brier", "log_loss",
           "underprediction_loss", "positive_log_loss"]


def finite_json(value):
    if isinstance(value, dict):
        return {str(k): finite_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [finite_json(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def write_json(path, value):
    path.write_text(json.dumps(finite_json(value), indent=2, allow_nan=False) + "\n")


def group_inference(frame, value, group="repo", n_boot=10000, seed=20261212):
    """Row-weighted mean, cluster bootstrap, and complete sign enumeration.

    Sign enumeration assumes independent clusters with sign-symmetric null
    contrasts. It is not randomization inference for nonrandom refactoring.
    Equal-repository t interval targets the mean of repository means, which is
    distinct from the row-weighted primary descriptive mean.
    """
    d = frame[[group, value]].dropna()
    agg = d.groupby(group)[value].agg(["sum", "count", "mean"])
    g = len(agg)
    if not g:
        return {}
    sums, counts = agg["sum"].to_numpy(), agg["count"].to_numpy()
    estimate = float(sums.sum() / counts.sum())
    rng = np.random.default_rng(seed)
    draws = rng.multinomial(g, np.repeat(1 / g, g), size=n_boot)
    bs = (draws @ sums) / (draws @ counts)
    signs = np.array(list(itertools.product([-1.0, 1.0], repeat=g))) if g <= 16 else None
    exact_p = None
    if signs is not None:
        reference = signs @ sums / counts.sum()
        exact_p = float(np.mean(np.abs(reference) >= abs(estimate) - 1e-14))
    means = agg["mean"].to_numpy()
    if g >= 2:
        center = means.mean()
        half = stats.t.ppf(.975, g - 1) * means.std(ddof=1) / np.sqrt(g)
        tlo, thi = center - half, center + half
    else:
        center, tlo, thi = means.mean(), np.nan, np.nan
    return {"n_rows": int(len(d)), "n_clusters": g, "mean_did": estimate,
            "bootstrap_ci_low": float(np.quantile(bs, .025)),
            "bootstrap_ci_high": float(np.quantile(bs, .975)),
            "sign_flip_two_sided_p": exact_p,
            "sign_patterns": 2 ** g if g <= 16 else None,
            "equal_repository_mean": float(center),
            "equal_repository_t_ci_low": float(tlo),
            "equal_repository_t_ci_high": float(thi)}


def make_pairs(frame, metrics):
    assert not frame.duplicated(["intervention_id", "role", "period"]).any()
    p = frame.pivot(index=["intervention_id", "repo"], columns=["role", "period"], values=metrics)
    p.columns = ["_".join(c) for c in p.columns.to_flat_index()]
    p = p.reset_index()
    for metric in metrics:
        for role in ["intervention", "control"]:
            p[f"delta_{metric}_{role}"] = p[f"{metric}_{role}_post"] - p[f"{metric}_{role}_pre"]
        p[f"did_{metric}"] = p[f"delta_{metric}_intervention"] - p[f"delta_{metric}_control"]
    return p


def relabel(frame, audit, horizon):
    d = frame.copy()
    usable = audit.file_path.notna() & ~audit.file_path.astype(str).str.strip().str.casefold().isin({"", "nan", "null", "none", "<na>", "nat"})
    events = audit.loc[usable, ["repo", "file_path", "published_at", "advisory_id"]].drop_duplicates()
    events["date"] = pd.to_datetime(events.published_at, utc=True, errors="coerce")
    if events.date.isna().any():
        raise ValueError("Missing recorded event dates; cannot silently reconstruct labels")
    lookup = {k: g for k, g in events.groupby(["repo", "file_path"])}
    labels, ids = [], []
    for row in d.itertuples():
        event = lookup.get((row.repo, row.file_path))
        t = pd.to_datetime(row.anchor_date, utc=True)
        eligible = [] if event is None else event.loc[(event.date > t) &
                    (event.date <= t + pd.Timedelta(days=horizon)), "advisory_id"].unique().tolist()
        labels.append(int(len(eligible) > 0))
        ids.append(";".join(sorted(eligible)))
    d["original_label"] = d.label
    d["label"] = labels
    d["relabeled_future_event_ids"] = ids
    d["horizon_days"] = horizon
    return d


def endpoint_values(d, score):
    d = d.copy()
    p = np.clip(d[score].to_numpy(float), 1e-12, 1 - 1e-12)
    y = d.label.to_numpy(float)
    d["score"] = p
    d["absolute_error"] = np.abs(y - p)
    d["brier"] = (y - p) ** 2
    d["log_loss"] = -y * np.log(p) - (1 - y) * np.log1p(-p)
    d["underprediction_loss"] = y * (1 - p)
    d["positive_log_loss"] = -y * np.log(p)
    return d


def holm(values):
    p = np.asarray(values, float)
    order = np.argsort(p)
    adjusted = np.minimum(1, np.maximum.accumulate((len(p) - np.arange(len(p))) * p[order]))
    result = np.empty_like(p)
    result[order] = adjusted
    return result


def analyze_interventions(root, out, n_boot, analysis_as_of):
    directory = root / "data/results" / PRIMARY_E26
    scored = pd.read_csv(directory / "scored_anchor_observations.csv")
    audit = pd.read_csv(directory / "accepted_security_audit.csv")
    matched = pd.read_csv(directory / "matched_pairs.csv")
    pool = pd.read_csv(directory / "intervention_pool.csv")
    legacy = pd.read_csv(directory / "pair_did.csv")
    repro = make_pairs(scored, ["composite_score", "score_range", "absolute_error", "underprediction_loss", "positive_log_loss"])
    recheck = repro.merge(legacy, on=["intervention_id", "repo"], suffixes=("_new", "_old"), validate="one_to_one")
    recheck_error = {col: float(np.max(np.abs(recheck[col + "_new"] - recheck[col + "_old"])))
                    for col in legacy if col.startswith("did_")}
    relabeled = {h: relabel(scored, audit, h) for h in [1825, 730]}
    assert (relabeled[1825].label == scored.label).all(), "Saved 1825-day labels did not reproduce"
    observation_audit = []
    complete_pair_ids = {}
    for horizon, labeled in relabeled.items():
        labeled["calendar_horizon_end"] = pd.to_datetime(labeled.anchor_date, utc=True) + pd.Timedelta(days=horizon)
        labeled["calendar_window_elapsed"] = labeled.calendar_horizon_end <= analysis_as_of
        pair_complete = labeled.groupby("intervention_id").calendar_window_elapsed.all()
        complete_pair_ids[horizon] = set(pair_complete.index[pair_complete])
        labeled["all_four_pair_windows_elapsed"] = labeled.intervention_id.isin(complete_pair_ids[horizon])
        observation_audit.append(labeled[["intervention_id", "repo", "role", "period", "label", "anchor_date", "horizon_days",
                                          "calendar_horizon_end", "calendar_window_elapsed", "all_four_pair_windows_elapsed"]])
    pd.concat(observation_audit, ignore_index=True).to_csv(out / "supporting_intervention_observation_window_audit.csv", index=False)
    pframe = make_pairs(scored.assign(log_age=np.log1p(scored.file_age_days)),
                        ["loc", "log_loc", "size_bytes", "log_size_bytes", "file_age_days", "log_age",
                         "total_churn", "log_total_churn", "churn_365d", "log_churn_365d",
                         "composite_score", "score_range", "label"])
    pframe.to_csv(out / "supporting_intervention_pair_covariates.csv", index=False)
    balances = []
    for var in ["loc", "log_loc", "size_bytes", "log_size_bytes", "file_age_days", "log_age",
                "total_churn", "log_total_churn", "churn_365d", "log_churn_365d", "composite_score"]:
        a = pframe[f"{var}_intervention_pre"].to_numpy(float)
        b = pframe[f"{var}_control_pre"].to_numpy(float)
        observed = np.isfinite(a) & np.isfinite(b)
        a, b = a[observed], b[observed]
        sd = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
        balances.append({"variable": var, "n_complete_pairs": len(a), "n_missing_pairs": len(pframe) - len(a), "treated_mean": a.mean(), "control_mean": b.mean(),
                         "treated_median": np.median(a), "control_median": np.median(b),
                         "mean_difference": (a - b).mean(),
                         "standardized_mean_difference": (a.mean() - b.mean()) / sd if sd else np.nan})
    pd.DataFrame(balances).to_csv(out / "supporting_intervention_balance.csv", index=False)
    all_pairs, effects, leaveouts, correlations, adjustments, per_repo = [], [], [], [], [], []
    for horizon, labeled in relabeled.items():
        labeled.to_csv(out / f"supporting_intervention_anchors_h{horizon}.csv", index=False)
        for model in MODEL_SPECS:
            values = endpoint_values(labeled, "score_" + model)
            pairs = make_pairs(values, METRICS + ["label", "composite_score"])
            pairs["horizon_days"], pairs["model"] = horizon, model
            all_pairs.append(pairs)
            for metric in METRICS:
                val = "did_" + metric
                for subset, d in [("all_pairs", pairs),
                                  ("treated_positive", pairs[pairs.label_intervention_pre == 1]),
                                  ("treated_negative", pairs[pairs.label_intervention_pre == 0]),
                                  ("both_negative", pairs[(pairs.label_intervention_pre == 0) & (pairs.label_control_pre == 0)]),
                                  ("all_four_calendar_windows_elapsed", pairs[pairs.intervention_id.isin(complete_pair_ids[horizon])])]:
                    info = group_inference(d, val, n_boot=n_boot)
                    if not info:
                        continue
                    pre = d[f"{metric}_intervention_pre"].mean()
                    effects.append({"horizon_days": horizon, "model": model, "metric": metric, "subset": subset,
                                    "treated_pre_mean": pre, "control_pre_mean": d[f"{metric}_control_pre"].mean(),
                                    "effect_percent_of_treated_pre": info["mean_did"] / pre * 100 if pre != 0 else np.nan, **info})
                for excluded in sorted(pairs.repo.unique()):
                    subset = pairs[pairs.repo != excluded]
                    leaveouts.append({"horizon_days": horizon, "model": model, "metric": metric,
                                      "excluded_repository": excluded, "n_pairs": len(subset),
                                      "mean_did": subset[val].mean()})
                for repo, d in pairs.groupby("repo"):
                    per_repo.append({"horizon_days": horizon, "model": model, "metric": metric, "repo": repo,
                                     "n_pairs": len(d), "mean_did": d[val].mean()})
                if metric in ["absolute_error", "brier", "log_loss"]:
                    a, b = pairs.did_composite_score.to_numpy(), pairs[val].to_numpy()
                    rho = float(stats.spearmanr(a, b).statistic) if np.std(a) and np.std(b) else np.nan
                    correlations.append({"horizon_days": horizon, "model": model, "endpoint": metric,
                                         "n_pairs": len(pairs), "spearman_delta_omega_vs_delta_error": rho,
                                         "inference": "descriptive; repeated files and only four repositories"})
                    cov = pairs.merge(pframe, on=["intervention_id", "repo"], suffixes=("", "_cov"))
                    # Intercept is the projection at zero change/imbalance. This
                    # is a sensitivity projection, not an identified causal effect.
                    x = np.column_stack([
                        np.ones(len(cov)), cov.did_composite_score,
                        cov.log_loc_intervention_pre - cov.log_loc_control_pre,
                        cov.log_age_intervention_pre - cov.log_age_control_pre,
                        cov.did_log_loc, cov.did_log_total_churn])
                    names = ["intercept", "did_omega", "pre_log_LOC_difference", "pre_log_age_difference",
                             "did_log_LOC", "did_log_total_churn"]
                    yreg = cov[val].to_numpy()
                    observed = np.isfinite(x).all(axis=1) & np.isfinite(yreg)
                    x, yreg = x[observed], yreg[observed]
                    beta, *_ = np.linalg.lstsq(x, yreg, rcond=None)
                    for name, coefficient in zip(names, beta):
                        adjustments.append({"horizon_days": horizon, "model": model, "endpoint": metric,
                                            "term": name, "coefficient": coefficient, "n_complete_pairs": len(x), "n_excluded_missing": len(cov) - len(x),
                                            "matrix_rank": np.linalg.matrix_rank(x), "condition_number": np.linalg.cond(x),
                                            "inference": "complete-case descriptive OLS projection only; no causal coefficient or valid small-cluster p asserted"})
    ef = pd.DataFrame(effects)
    # One explicit family: primary composite, all pairs, both horizons, all six
    # scoring endpoints = twelve post-review exploratory tests.
    family = (ef.model == "baseline_plus_composite") & (ef.subset == "all_pairs")
    ef["holm_p_primary_12_tests"] = np.nan
    ef.loc[family, "holm_p_primary_12_tests"] = holm(ef.loc[family, "sign_flip_two_sided_p"])
    ef.to_csv(out / "supporting_intervention_effects.csv", index=False)
    pd.concat(all_pairs, ignore_index=True).to_csv(out / "supporting_intervention_pairs_all_models_horizons.csv", index=False)
    pd.DataFrame(leaveouts).to_csv(out / "supporting_intervention_leave_one_repository_out.csv", index=False)
    pd.DataFrame(per_repo).to_csv(out / "supporting_intervention_repository_effects.csv", index=False)
    pd.DataFrame(correlations).to_csv(out / "supporting_intervention_delta_correlations.csv", index=False)
    pd.DataFrame(adjustments).to_csv(out / "supporting_intervention_adjusted_projections.csv", index=False)
    structural = group_inference(repro, "did_composite_score", n_boot=n_boot)
    range_effect = group_inference(repro, "did_score_range", n_boot=n_boot)
    timing = []
    for role, d in scored.groupby("role"):
        p = d.pivot(index="intervention_id", columns="period", values="anchor_date").apply(lambda c: pd.to_datetime(c, utc=True))
        hours = (p.post - p.pre).dt.total_seconds() / 3600
        timing.append({"role": role, "median_hours_parent_to_commit": hours.median(),
                       "min_hours": hours.min(), "max_hours": hours.max(), "n_pairs": len(p)})
    summary = {"accepted_rows": len(pool), "matched_pairs": len(matched), "repositories": matched.repo.nunique(),
               "input_directory": directory.relative_to(root).as_posix(),
               "label_source_audit_records": len(audit),
               "label_source_records_with_missing_paths_excluded": int(audit.file_path.isna().sum()),
               "treated_unique_commits": matched.intervention_commit.nunique(),
               "treated_unique_files": len(matched[["repo", "intervention_file_path"]].drop_duplicates()),
               "control_unique_files": len(matched[["repo", "maintenance_file_path"]].drop_duplicates()),
               "matched_repository_counts": matched.repo.value_counts().to_dict(),
               "legacy_did_max_absolute_reproduction_error": recheck_error,
               "horizon_1825_label_reproduction_disagreements": int((relabeled[1825].label != scored.label).sum()),
               "labels_by_horizon": {h: d.groupby(["role", "period"]).label.agg(["size", "sum"]).reset_index().to_dict("records") for h, d in relabeled.items()},
               "calendar_window_audit": {"calendar_comparison_date": analysis_as_of.isoformat(),
                    "note": "An elapsed calendar window is necessary but does not prove complete advisory ascertainment. No collection cutoff/absence confirmation is inferred from this date.",
                    "by_horizon": {h: {"anchor_rows_with_unelapsed_windows": int((~d.calendar_window_elapsed).sum()),
                                        "negative_anchor_rows_with_unelapsed_windows": int(((~d.calendar_window_elapsed) & (d.label == 0)).sum()),
                                        "pairs_all_four_windows_elapsed": len(complete_pair_ids[h]),
                                        "latest_horizon_end": d.calendar_horizon_end.max().isoformat()}
                                   for h, d in relabeled.items()}},
               "label_changes_at_730": int((relabeled[730].label != scored.label).sum()),
               "structural_did": structural, "score_range_did": range_effect,
               "min_structure_drops_setting": 0,
               "accepted_rows_with_lower_omega": int((pool.delta_composite_score < 0).sum()),
               "matched_rows_with_lower_omega": int((repro.delta_composite_score_intervention < 0).sum()),
               "accepted_rows_with_no_decrease_in_any_screened_structure_metric": int((pool.structure_drop_count == 0).sum()),
               "anchor_timing": timing,
               "identification_limits": ["One parent and one commit observation per role; no independent pretrend observations.",
                    "Treated file sampling enriched for later security events; maintenance controls have markedly different label prevalence.",
                    "Refactoring keywords did not require a measured opacity reduction (min_structure_drops=0).",
                    "730-day sensitivity uses the same fixed predictions and matching; it is not an independent experiment.",
                    "Some 1,825-day follow-up windows extend beyond the revision date; observed-record negatives are not complete five-year negatives.",
                    "No randomized intervention, independent human re-audit, or prospective registration is claimed.",
                    "Four clusters imply only 16 sign patterns; minimum two-sided exact sign-flip p is 0.125."]}
    return summary, scored


def decompose_frozen_predictions(root, out, anchors):
    train = pd.read_csv(root / "data/results" / PRIMARY_E20 / "train_file_level_dataset.csv")
    all_contributions, check = [], []
    for model, numeric in MODEL_SPECS.items():
        processor = ColumnTransformer([
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
            ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                              ("encoder", OneHotEncoder(handle_unknown="ignore"))]), ["suffix"])])
        pipeline = Pipeline([("preprocess", processor), ("model", LogisticRegression(max_iter=1000))])
        features = numeric + ["suffix"]
        pipeline.fit(train[features], train.label)
        pred = pipeline.predict_proba(anchors[features])[:, 1]
        maximum = float(np.max(np.abs(pred - anchors["score_" + model].to_numpy())))
        check.append({"model": model, "max_absolute_difference_from_saved_anchor_probability": maximum,
                      "interpretation": "current-runtime refit; decomposition applies to this refit"})
        encoded = processor.transform(anchors[features])
        if hasattr(encoded, "toarray"):
            encoded = encoded.toarray()
        names = processor.get_feature_names_out()
        contributions = encoded * pipeline.named_steps["model"].coef_[0]
        part = anchors[["intervention_id", "repo", "role", "period"]].copy()
        component_names = []
        for group, cols in {
            "structure": [i for i, n in enumerate(names) if n in ["num__composite_score", "num__cyclomatic_density", "num__halstead_volume"]],
            "size": [i for i, n in enumerate(names) if n in ["num__log_loc", "num__log_size_bytes"]],
            "history_and_other": [i for i, n in enumerate(names) if n not in ["num__composite_score", "num__cyclomatic_density", "num__halstead_volume", "num__log_loc", "num__log_size_bytes"]],
        }.items():
            part[group] = contributions[:, cols].sum(axis=1) if cols else 0.0
            component_names.append(group)
        part["total_logit"] = pipeline.decision_function(anchors[features])
        pairs = make_pairs(part, component_names + ["total_logit"])
        assert np.allclose(pairs.did_total_logit, pairs.did_structure + pairs.did_size + pairs.did_history_and_other)
        pairs["model"] = model
        all_contributions.append(pairs)
    pd.DataFrame(check).to_csv(out / "supporting_refit_score_checks.csv", index=False)
    decomposition = pd.concat(all_contributions, ignore_index=True)
    decomposition.to_csv(out / "supporting_logit_change_decomposition.csv", index=False)
    aggregate = decomposition.groupby("model")[["did_structure", "did_size", "did_history_and_other", "did_total_logit"]].mean()
    aggregate.to_csv(out / "supporting_logit_change_decomposition_summary.csv")
    return {"refit_checks": check, "mean_logit_did_components": aggregate.reset_index().to_dict("records")}


def analyze_audit(root, out):
    # Preserve textual sentinels in the quarantine, rather than silently turning
    # the original literal "nan" into an empty CSV field on export.
    d = pd.read_csv(root / "data/processed/security_event_file_audit_curated.csv", keep_default_na=False)
    accepted = d[d.review_decision == "accept"].copy()
    sentinel = accepted.file_path.astype(str).str.strip().str.casefold().isin({"", "nan", "null", "none", "<na>", "nat"})
    path_complete = accepted.loc[~sentinel].copy()
    quarantined = accepted.loc[sentinel].copy()
    quarantined["file_path_issue"] = "text_missing_sentinel"
    path_complete.to_csv(out / "supporting_security_audit_path_complete.csv", index=False)
    quarantined.to_csv(out / "supporting_security_audit_quarantined.csv", index=False)
    count = accepted.groupby("repo").agg(mappings=("advisory_id", "size"),
             advisory_ids=("advisory_id", "nunique"), snapshots=("snapshot_tag", "nunique"),
             file_paths=("file_path", "nunique")).reset_index()
    count.to_csv(out / "supporting_security_audit_repository_counts.csv", index=False)
    duplicate_keys = ["repo", "snapshot_tag", "snapshot_commit", "advisory_id", "fixed_commit", "file_path"]
    records = {"total_records": len(d), "accepted_records": len(accepted),
               "ambiguous_records": int((d.review_decision == "ambiguous").sum()),
               "accepted_repositories": accepted.repo.nunique(), "accepted_advisory_ids": accepted.advisory_id.nunique(),
               "accepted_snapshot_pairs": len(accepted[["repo", "snapshot_tag"]].drop_duplicates()),
               "accepted_repository_file_pairs": len(accepted[["repo", "file_path"]].drop_duplicates()),
               "accepted_repository_advisory_file_triples": len(accepted[["repo", "advisory_id", "file_path"]].drop_duplicates()),
               "path_complete_accepted_records": len(path_complete),
               "quarantined_missing_path_records": len(quarantined),
               "path_complete_distinct_advisory_ids": path_complete.advisory_id.nunique(),
               "path_complete_repository_file_pairs": len(path_complete[["repo", "file_path"]].drop_duplicates()),
               "path_complete_repository_advisory_file_triples": len(path_complete[["repo", "advisory_id", "file_path"]].drop_duplicates()),
               "duplicate_full_mapping_rows": int(accepted.duplicated(duplicate_keys).sum()),
               "reviewer_field_counts": d.reviewer.value_counts(dropna=False).to_dict(),
               "source_family_counts": accepted.source_family.value_counts().to_dict(),
               "mapping_basis_counts": accepted.mapping_basis.value_counts().to_dict(),
               "missing_or_sentinel_fields_accepted": {col: int(accepted[col].astype(str).str.strip().str.casefold().isin({"", "nan", "null", "none", "<na>", "nat"}).sum()) for col in duplicate_keys + ["published_at"]},
               "path_completeness_note": "381 path-complete records are not 381 independently verified labels. Five legacy-accepted records had literal file_path='nan'. No such path occurs in either primary frozen panel or intervention anchors; the archived predictions/labels are preserved, but unknown mapping coverage cannot be repaired without source review.",
               "agreement_statistic": None,
               "agreement_reason": "No independently rated replicate labels or individual rater decision matrix is supplied.",
               "protocol": "Seed function explodes advisory-linked fixing-commit changed source files, accepts explicit/reference-supported source families, and labels range-only rows ambiguous. All reviewer fields remain initial_curation and all accepted notes say seeded for researcher review; human verification beyond these machine records cannot be established.",
               "label_estimand": "Later advisory-linked fixing-commit involvement for a file; not proof that each touched file contained the vulnerability, not SZZ bug introduction, and unlabeled files are not verified vulnerability-free.",
               "identifying_fields": ["README.md and CITATION.cff author/name/repository URLs", "LICENSE copyright holder", "original DOCX author table, ORCID, email, self-citation", "reviewer CSV values are generic process labels, not author names"]}
    return records


def supporting_measurement(root, out, n_boot):
    r = root / "data/results"
    corpus = pd.read_csv(r / "e02_corpus/corpus_opacity.csv")
    pair_rows = []
    for a, b in itertools.combinations(["ci_gzip", "ci_lzma", "ci_zstd"], 2):
        stat = stats.spearmanr(corpus[a], corpus[b])
        pair_rows.append({"algorithm_a": a, "algorithm_b": b, "n_repositories": len(corpus),
                          "spearman_rho": stat.statistic, "spearman_p": stat.pvalue,
                          "mean_absolute_difference": np.mean(np.abs(corpus[a] - corpus[b])),
                          "max_absolute_difference": np.max(np.abs(corpus[a] - corpus[b]))})
    pd.DataFrame(pair_rows).to_csv(out / "supporting_compressor_repository_agreement.csv", index=False)
    high = corpus.loc[corpus.category == "high_opacity", "ci_gzip"]
    low = corpus.loc[corpus.category == "low_opacity", "ci_gzip"]
    prior = {"metric": "ci_gzip", "n_high": len(high), "n_low": len(low), "n_other": len(corpus) - len(high) - len(low),
             "high_mean": high.mean(), "low_mean": low.mean(),
             "one_sided_greater_p": stats.mannwhitneyu(high, low, alternative="greater").pvalue,
             "interpretation": "Observed mean gzip ratio in the prior high-opacity group is lower than in the prior low-opacity group; no construct validation."}
    nc = pd.read_csv(r / PRIMARY_E21 / "matched_pairs.csv")
    assert np.allclose(nc.delta_composite, nc.security_composite - nc.bugfix_composite)
    ncstats = group_inference(nc, "delta_composite", n_boot=n_boot)
    ncstats.update({"n_pairs": len(nc), "n_security_events": nc.security_event_id.nunique(),
                    "median_difference": nc.delta_composite.median(),
                    "proportion_positive": (nc.delta_composite > 0).mean(),
                    "wilcoxon_one_sided_greater_p_ignores_cluster_dependence": stats.wilcoxon(nc.delta_composite, alternative="greater").pvalue,
                    "wilcoxon_two_sided_p_ignores_cluster_dependence": stats.wilcoxon(nc.delta_composite).pvalue,
                    "interpretation": "No demonstrated separation of security-linked and ordinary bug-fix opacity; compatible with generic complexity/maintenance marker and also with limited precision. Not evidence of security specificity or equivalence."})
    ncrepo = nc.groupby("repo").delta_composite.agg(["count", "mean", "median"]).reset_index()
    ncrepo.to_csv(out / "supporting_negative_control_repository_summary.csv", index=False)
    original = json.loads((r / "e05_insurance/convergence_check.json").read_text())
    scores = corpus.composite_score.to_numpy()
    rng = np.random.RandomState(42)
    opacity = np.clip(rng.choice(scores, size=100, replace=True) + rng.normal(0, .01, size=100), .01, .99)
    rates, shapes = .15 * (1 + 2 * opacity), 3 - 1.5 * opacity
    analytic_aware = np.sum(rates * 10000 * shapes / (shapes - 1))
    analytic_blind = len(opacity) * rates.mean() * 10000 * shapes.mean() / (shapes.mean() - 1)
    insurance = {"kind": "Assumption-driven compound-Poisson/Pareto illustration; no claims-data validation.",
                 "opacity_source": "100 scores bootstrapped from 15 repository-level composites plus N(0,0.01^2) noise; seed 42, clipped [0.01,0.99]",
                 "incident_rate_equation": "lambda_i = 0.15 (1 + 2 omega_i)",
                 "severity_equation": "X_i = 10000 (1 + Pareto_type_II(alpha_i)), alpha_i = 3 - 1.5 omega_i (equivalently Pareto_type_I minimum 10000)",
                 "blind_parameters": "Arithmetic means of aware rates and shape parameters; not calibrated to preserve total expected loss.",
                 "dependence": "Independent firm Poisson arrivals and severity draws; no catastrophe correlation.",
                 "analytic_expected_loss_aware": analytic_aware,
                 "analytic_expected_loss_blind": analytic_blind,
                 "analytic_relative_expected_loss_gap_percent": (analytic_aware / analytic_blind - 1) * 100,
                 "released_100k_simulated_mean_aware": original["aware_model"]["mean_loss"],
                 "released_100k_simulated_mean_blind": original["blind_model"]["mean_loss"],
                 "released_100k_gaps_percent": original["gaps"],
                 "file_predictions_used": False,
                 "circularity": "Higher opacity raises incident rates and thickens severity tails by construction, so quartile separation does not test the risk effect of opacity.",
                 "convergence_limit": "10k/100k runs use different seeds; a single pair of runs and no repeated Monte Carlo error interval do not demonstrate tail convergence."}
    reconstructed_path = out / "measurement_summary.json"
    if reconstructed_path.exists():
        measured = json.loads(reconstructed_path.read_text())
        file_agreement = {"available": True,
                          "source": "revision/results/measurement_summary.json",
                          "source_sha256": hashlib.sha256(reconstructed_path.read_bytes()).hexdigest(),
                          "retrieved_rows": measured["retrieved_rows"],
                          "unique_source_blobs": measured["unique_source_blobs"],
                          "maximum_absolute_mean_difference": measured["maximum_absolute_mean_difference"],
                          "agreement": measured["agreement"],
                          "interpretation": "The original panels omit individual LZMA/zstd columns, but the revision separately recovered all heldout file-snapshot bytes and recomputed them. Algorithm agreement is not construct or risk validation."}
    else:
        file_agreement = {"available": False,
                          "reason": "Per-file panels store gzip and a composite but not individual LZMA/zstd values. Run the separate measurement reconstruction to create measurement_summary.json; mean compression alone cannot recover two separate compressor ranks."}
    return {"n_measurement_repositories": len(corpus), "compressor_agreement": pair_rows, "prior_label_check": prior,
            "file_level_compressor_agreement": file_agreement,
            "negative_control": ncstats, "insurance": insurance}


def experiment_inventory(root, out):
    names = {1: "Synthetic replication", 2: "Real-codebase survey", 3: "Repository CVE correlation", 4: "Temporal evolution",
             5: "Insurance simulation", 6: "File case-control", 7: "Predictive validation", 8: "Ground-truth policy comparison",
             9: "Ordinary bug-fix negative control", 10: "Forward release panel", 11: "Large corpus builder",
             12: "Prospective file panel", 13: "Prospective label audit", 14: "Prospective robustness",
             15: "Strict negative control", 16: "External holdout", 17: "Bug-fix control audit",
             18: "Quantification limits", 19: "All-file panel", 20: "External replication", 21: "Security negative control",
             22: "Quantification and calibration", 23: "External intervention mechanism", 24: "Positive-case quantification diagnostics",
             25: "External intervention long horizon", 26: "Security-file-enriched intervention"}
    readings = {1: "Synthetic regularity/compressibility relation expected by construction; no CKU test.",
                2: "Repository compressor agreement high, prior-label ordering opposite to expectation; n=15.",
                3: "Near-zero repository composite-CVE association; no aggregate validation.",
                5: "Incident/severity opacity dependence stipulated; no empirical insurance validation.",
                20: "Sparse positives, modest frozen contrast; full paired reanalysis and ablations in revision prediction outputs.",
                21: "Security vs ordinary bug-fix opacity difference not demonstrated.",
                24: "Positive-case score/error identities and repeated predictions; supplemental descriptive analysis only.",
                26: "No mean opacity reduction; 4 repositories, future-event enrichment, horizon mismatch; no causal mechanism confirmation."}
    rows = []
    for number in range(1, 27):
        key = f"e{number:02d}"
        scripts = sorted(p.relative_to(root).as_posix() for p in (root / "experiments").glob(key + "_*.py"))
        results = sorted(p.relative_to(root).as_posix() for p in (root / "data/results").glob(key + "_*"))
        rows.append({"experiment": key, "name_or_available_description": names.get(number, "Not identifiable from supplied artifacts"),
                     "script_present": bool(scripts), "result_present": bool(results),
                     "script_path": "; ".join(scripts), "result_path": "; ".join(results), "result_directories": len(results),
                     "release_status": "Source and historical results available" if scripts and results else "Source available; no matching historical result directory" if scripts else "Not available",
                     "finding_or_limit": readings.get(number, "Historical development/sensitivity analysis; every available JSON result is disclosed in supporting_historical_result_values.csv. Not an independent confirmation of the frozen holdout." if results else "No matching result directory exists; source presence does not establish that the experiment was completed."),
                     "prospective_choice_evidence": "No timestamped preregistration/protocol supplied; defaults documented in code are not proof of choices fixed before holdout."})
    inventory = pd.DataFrame(rows)
    inventory.to_csv(out / "supporting_experiment_inventory_e01_e26.csv", index=False)
    flattened = []
    def flatten(value, locator, source):
        if isinstance(value, dict):
            for key, child in value.items():
                flatten(child, locator + "/" + str(key), source)
        elif isinstance(value, list):
            for i, child in enumerate(value):
                flatten(child, locator + "/" + str(i), source)
        else:
            flattened.append({"source_path": source, "json_pointer": locator,
                              "saved_value": value, "kind": type(value).__name__,
                              "provenance": "Unmodified historical output, disclosed for analytic transparency; not newly validated"})
    for path in sorted((root / "data/results").glob("**/*.json")):
        flatten(json.loads(path.read_text()), "", path.relative_to(root).as_posix())
    pd.DataFrame(flattened).to_csv(out / "supporting_historical_result_values.csv", index=False)
    historical_gate_rows = []
    for path in sorted((root / "data/results").glob("**/summary.json")):
        value = json.loads(path.read_text())
        gates = value.get("gating", {})
        if not gates:
            continue
        for gate, result in gates.items():
            historical_gate_rows.append({"result_directory": path.parent.name, "gate": gate, "historical_result": result,
                                         "horizon_days": value.get("parameters", {}).get("horizon_days"),
                                         "min_structure_drops": value.get("parameters", {}).get("min_structure_drops"),
                                         "matched_pairs": value.get("n_matched_pairs"),
                                         "positive_pair_rows": value.get("n_positive_pair_rows"),
                                         "interpretation": "Historical programmatic gate only; not a validated hypothesis test or scientific confirmation criterion"})
    pd.DataFrame(historical_gate_rows).to_csv(out / "supporting_historical_gate_inventory.csv", index=False)
    file_inventory = []
    for path in sorted((root / "data/results").rglob("*")):
        if path.is_file():
            file_inventory.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                                   "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    pd.DataFrame(file_inventory).to_csv(out / "supporting_historical_file_inventory.csv", index=False)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--output-dir", type=Path)
    p.add_argument("--bootstrap", type=int, default=10000)
    p.add_argument("--analysis-as-of", default="2026-12-12", help="Fixed calendar reference date, not an asserted data collection cutoff")
    args = p.parse_args()
    root = args.repo_root.resolve()
    out = args.output_dir or root / "revision/results"
    out.mkdir(parents=True, exist_ok=True)
    analysis_as_of = pd.Timestamp(args.analysis_as_of, tz="UTC")
    intervention, anchors = analyze_interventions(root, out, args.bootstrap, analysis_as_of)
    decomposition = decompose_frozen_predictions(root, out, anchors)
    audit = analyze_audit(root, out)
    measurement = supporting_measurement(root, out, args.bootstrap)
    inventory = experiment_inventory(root, out)
    input_files = sorted(set((root / "data/processed").glob("*.csv")) | set((root / "data/results").glob("**/*.csv")) | set((root / "data/results").glob("**/*.json")))
    hashes = [{"path": f.relative_to(root).as_posix(), "bytes": f.stat().st_size,
               "sha256": hashlib.sha256(f.read_bytes()).hexdigest()} for f in input_files]
    pd.DataFrame(hashes).to_csv(out / "supporting_input_sha256.csv", index=False)
    summary = {"analysis_version": "review_revision_2026-12-12", "seed": 20261212,
               "primary_input_directories": {"e20": PRIMARY_E20, "e21": PRIMARY_E21, "e26": PRIMARY_E26},
               "bootstrap_replicates": args.bootstrap, "python": platform.python_version(),
               "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__, "sklearn": sklearn.__version__,
               "intervention": intervention, "logit_decomposition": decomposition, "audit": audit,
               "supporting_measurement": measurement,
               "experiment_inventory": {"included": sum(x["script_present"] and x["result_present"] for x in inventory),
                                        "missing": sum(not x["script_present"] for x in inventory),
                                        "script_count": sum(x["script_present"] for x in inventory),
                                        "result_directory_count": sum(x["result_directories"] for x in inventory),
                                        "experiments_without_results": [x["experiment"] for x in inventory if not x["result_present"]]},
               "interpretation": "All new analyses are post-review retrospective sensitivity analyses. Internal AI review is not independent human peer review or independent label verification."}
    write_json(out / "supporting_summary.json", summary)
    print(json.dumps({"written": str(out), "n_output_files": len(list(out.glob("supporting_*"))),
                      "legacy_DiD_reproduction_error": intervention["legacy_did_max_absolute_reproduction_error"],
                      "horizon_730_label_changes": intervention["label_changes_at_730"]}, indent=2))


if __name__ == "__main__":
    main()
