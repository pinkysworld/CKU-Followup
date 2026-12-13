"""Post-review, offline reanalysis of the released external prediction panel.

No source repositories, advisory services, or holdout-based model selection are used.
Frozen scores remain a separate analysis from new, training-only fitted ablations.
Run from the repository root: python revision/reanalyze_prediction.py
"""
from __future__ import annotations

import os
for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_key, "1")

import argparse
import hashlib
import itertools
import json
import platform
import sys
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import scipy
from scipy import stats
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/results/e20_external_replication__expanded7_with_gitea__audited_v1"
OUT = ROOT / "revision/results"
SEED = 20261212
METRICS = ["roc_auc", "average_precision", "brier_score", "log_loss", "ece10",
           "recall_at_10", "recall_at_100", "recall_at_500", "brier_skill_oracle",
           "brier_skill_training", "mean_score", "score_prevalence_ratio",
           "positives_at_10", "positives_at_100", "positives_at_500"]
TEST_METRICS = METRICS[:8]
KEY = ["repo", "snapshot_key", "file_path"]
SIZE = ["log_loc", "log_size_bytes", "directory_depth"]
HISTORY = SIZE + ["log_prior_touches_total", "log_prior_touches_365d", "log_total_churn",
                  "log_churn_365d", "author_count_total", "author_count_365d", "file_age_days"]
CONVENTIONAL = ["cyclomatic_density", "halstead_volume"]
COMPONENTS = ["compression_mean_recovered", "shannon_entropy"] + CONVENTIONAL
BASE = "frozen_history_conventional"
PLUS = "frozen_history_composite"


def clean_json(obj):
    if isinstance(obj, dict): return {str(k): clean_json(v) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)): return [clean_json(v) for v in obj]
    if isinstance(obj, np.ndarray): return clean_json(obj.tolist())
    if isinstance(obj, (np.integer,)): return int(obj)
    if isinstance(obj, (np.floating, float)):
        return float(obj) if np.isfinite(obj) else None
    if isinstance(obj, (np.bool_,)): return bool(obj)
    return obj


def write_json(path, obj):
    path.write_text(json.dumps(clean_json(obj), indent=2, allow_nan=False) + "\n")


def holm(pvalues):
    vals = np.asarray(pvalues, float)
    ans = np.full(vals.shape, np.nan)
    ix = np.flatnonzero(np.isfinite(vals))
    ordered = ix[np.argsort(vals[ix], kind="stable")]
    running = 0.0
    for rank, i in enumerate(ordered):
        running = max(running, (len(ordered) - rank) * vals[i])
        ans[i] = min(1.0, running)
    return ans


class ScoreCache:
    """Exact frequency-weighted binary metrics with stable score ties.

    Integer weights represent whole-cluster copies. AP/AUC aggregate exact score
    ties. ECE reproduces the release's rank-decile bins, splitting ties by input
    order; it is descriptive and bin-dependent. Constant scores have ECE equal
    to the absolute overall calibration gap and no reported top-k ranking.
    """
    def __init__(self, y, score, train_prevalence, *, oracle_prevalence=False):
        self.y = np.asarray(y, float)
        self.p = np.clip(np.asarray(score, float), 1e-15, 1-1e-15)
        self.qtrain = float(train_prevalence)
        self.oracle_prevalence = bool(oracle_prevalence)
        self.ascending = np.argsort(self.p, kind="stable")
        self.descending = np.argsort(-self.p, kind="stable")
        self.starts_asc = np.r_[0, np.flatnonzero(np.diff(self.p[self.ascending]) != 0) + 1]
        self.starts_desc = np.r_[0, np.flatnonzero(np.diff(self.p[self.descending]) != 0) + 1]
        self.constant = len(self.starts_asc) == 1
        self.brier = (self.p-self.y)**2
        self.logloss = -self.y*np.log(self.p)-(1-self.y)*np.log1p(-self.p)

    @staticmethod
    def prefix_at(weights, values, stops):
        weights = np.asarray(weights)
        cum = np.cumsum(weights)
        cumval = np.r_[0, np.cumsum(weights*values)]
        idx = np.searchsorted(cum, stops, side="left")
        idx = np.clip(idx, 0, len(weights)-1)
        prevcum = np.r_[0, cum[:-1]][idx]
        return cumval[idx] + (np.asarray(stops)-prevcum)*values[idx]

    def evaluate(self, weights=None):
        w = np.ones(len(self.y), dtype=float) if weights is None else np.asarray(weights, float)
        n = float(w.sum())
        if n == 0: return np.full(len(METRICS), np.nan)
        pos = float(w @ self.y); neg = n-pos; prev = pos/n
        if self.oracle_prevalence:
            # This retrospective benchmark is fitted to the evaluated labels;
            # re-estimate it in each resample, unlike the actual frozen models.
            bs=prev*(1-prev)
            ll=-(prev*np.log(prev)+(1-prev)*np.log1p(-prev)) if 0<prev<1 else 0.0
            training=prev*(1-self.qtrain)**2+(1-prev)*self.qtrain**2
            return np.array([.5 if pos>0 and neg>0 else np.nan,
                             prev if pos>0 else np.nan,bs,ll,0.0,
                             np.nan,np.nan,np.nan,0.0 if bs>0 else np.nan,
                             1-bs/training if training>0 else np.nan,
                             prev,1.0 if prev>0 else np.nan,np.nan,np.nan,np.nan])
        brier = float(w @ self.brier/n)
        ll = float(w @ self.logloss/n)
        mean = float(w @ self.p/n)
        order = self.ascending
        wa = w[order]; ya = self.y[order]; pa = self.p[order]
        gp = np.add.reduceat(wa*ya, self.starts_asc)
        gn = np.add.reduceat(wa*(1-ya), self.starts_asc)
        auc = float(np.sum(gp*(np.cumsum(gn)-.5*gn))/(pos*neg)) if pos>0 and neg>0 else np.nan
        wd = w[self.descending]; yd = self.y[self.descending]
        dp = np.add.reduceat(wd*yd, self.starts_desc)
        dw = np.add.reduceat(wd, self.starts_desc)
        valid = dw>0
        cp = np.cumsum(dp); cw = np.cumsum(dw)
        ap = float(np.sum(dp[valid]*cp[valid]/cw[valid])/pos) if pos>0 else np.nan
        if self.constant:
            ece = abs(prev-mean)
            counts = [np.nan]*3
        else:
            bins = min(10, int(n))
            stops = np.r_[0, np.floor(1+(n-1)*np.arange(1,bins)/bins), n]
            cy = self.prefix_at(wa, ya, stops)
            cpred = self.prefix_at(wa, pa, stops)
            ece = float(np.abs(np.diff(cy)-np.diff(cpred)).sum()/n)
            counts = [float(self.prefix_at(wd, yd, [min(k,n)])[0]) for k in (10,100,500)]
        recalls = [c/pos if pos>0 else np.nan for c in counts]
        oracle = prev*(1-prev)
        training = prev*(1-self.qtrain)**2+(1-prev)*self.qtrain**2
        return np.array([auc, ap, brier, ll, ece, *recalls,
                         1-brier/oracle if oracle>0 else np.nan,
                         1-brier/training if training>0 else np.nan,
                         mean, mean/prev if prev>0 else np.nan, *counts])


class UnionFind:
    def __init__(self, n): self.parent = np.arange(n)
    def find(self, a):
        while self.parent[a] != a:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a
    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b: self.parent[b] = a


def linked_clusters(df):
    """Connected components joining repeated repo/path files OR shared advisories.

    Unlike event_observation_id, advisory IDs here do not include snapshot/file.
    Rows with multiple advisory IDs connect those event groups. Negatives remain
    connected with other snapshots of the same file, including positive rows.
    """
    union = UnionFind(len(df)); seen_files = {}; seen_events = {}
    for i, row in enumerate(df.itertuples(index=False)):
        filekey = (row.repo, row.file_path)
        if filekey in seen_files: union.union(i, seen_files[filekey])
        else: seen_files[filekey] = i
        for event in str(row.advisory_ids).split(";"):
            if event in ("", "nan"): continue
            if event in seen_events: union.union(i, seen_events[event])
            else: seen_events[event] = i
    roots = [union.find(i) for i in range(len(df))]
    return pd.factorize(np.asarray(roots), sort=False)[0]


def bootstrap_caches(caches, clusters, n_boot, seed, scheme):
    rng = np.random.default_rng(seed)
    _, codes = np.unique(clusters, return_inverse=True)
    g = int(codes.max()+1)
    names = list(caches)
    point = {name: caches[name].evaluate() for name in names}
    draws = np.empty((n_boot, len(names), len(METRICS)))
    for b in range(n_boot):
        counts = rng.multinomial(g, np.full(g, 1/g))
        weights = counts[codes]
        for j, name in enumerate(names): draws[b,j] = caches[name].evaluate(weights)
    rows=[]
    for j,name in enumerate(names):
        for k,metric in enumerate(METRICS):
            dist=draws[:,j,k]; valid=dist[np.isfinite(dist)]
            lo,hi=np.quantile(valid,[.025,.975]) if len(valid) else (np.nan,np.nan)
            rows.append(dict(scheme=scheme,n_clusters=g,model=name,metric=metric,estimate=point[name][k],
                             ci_low=lo,ci_high=hi,n_valid=len(valid),n_boot=n_boot))
    return pd.DataFrame(rows), draws, names


def paired_bootstrap_summary(draws,names,scheme,baseline=BASE,composite=PLUS):
    a,b=names.index(baseline),names.index(composite)
    rows=[]
    for j,metric in enumerate(METRICS):
        dif=draws[:,b,j]-draws[:,a,j]
        finite=dif[np.isfinite(dif)]
        lo,hi=np.quantile(finite,[.025,.975]) if len(finite) else (np.nan,np.nan)
        rows.append(dict(scheme=scheme,baseline=baseline,comparator=composite,metric=metric,
                         ci_low=lo,ci_high=hi,n_valid=len(finite),n_boot=len(dif)))
    return rows


def exact_repository_swap(y,p0,p1,repo,qtrain):
    """Enumerate score-vector exchange within each of seven repository blocks.

    The null requires joint model-score exchangeability within blocks; this is a
    paired sensitivity test, not a random-assignment causal test. All 2**G
    patterns include observed and global reversal, so the minimum two-sided
    attainable p-value for G=7 is 2/128.
    """
    _,codes=np.unique(repo,return_inverse=True); g=int(codes.max()+1)
    obs=ScoreCache(y,p1,qtrain).evaluate()-ScoreCache(y,p0,qtrain).evaluate()
    distribution=[]
    for bits in itertools.product((False,True),repeat=g):
        flip=np.asarray(bits)[codes]
        a=np.where(flip,p1,p0); b=np.where(flip,p0,p1)
        distribution.append(ScoreCache(y,b,qtrain).evaluate()-ScoreCache(y,a,qtrain).evaluate())
    distribution=np.array(distribution)
    rows=[]
    for j,metric in enumerate(TEST_METRICS):
        p=float(np.mean(np.abs(distribution[:,j]) >= abs(obs[j])-1e-13))
        rows.append(dict(metric=metric,estimate=obs[j],p_repository_swap=p,
                         n_repository_blocks=g,n_patterns=len(distribution)))
    adjusted=holm([r['p_repository_swap'] for r in rows])
    for row,p in zip(rows,adjusted):row['p_holm_8_endpoints']=p
    return pd.DataFrame(rows),distribution


def make_pipeline(numeric,categorical,estimator="logistic",legacy=False):
    pre=ColumnTransformer([
        ("numeric",Pipeline([("impute",SimpleImputer(strategy="median")),("scale",StandardScaler())]),numeric),
        ("categorical",Pipeline([("impute",SimpleImputer(strategy="most_frequent")),
                                 ("encode",OneHotEncoder(handle_unknown="ignore",sparse_output=False))]),categorical)
    ],sparse_threshold=0)
    if estimator=="logistic":
        model=LogisticRegression(max_iter=1000 if legacy else 5000,tol=1e-4 if legacy else 1e-8,C=1.0)
    else:
        model=HistGradientBoostingClassifier(max_iter=100,learning_rate=.1,max_leaf_nodes=15,
                                             l2_regularization=.1,random_state=42)
    return Pipeline([("preprocess",pre),("model",model)])


def specs():
    spec={
        "lr_size":SIZE,
        "lr_history":HISTORY,
        "lr_history_conventional":HISTORY+CONVENTIONAL,
        "lr_history_composite":HISTORY+["composite_score"],
        "lr_history_all_components":HISTORY+COMPONENTS,
        "lr_compression_only":["compression_mean_recovered"],
        "lr_history_compression":HISTORY+["compression_mean_recovered"],
        "lr_history_entropy":HISTORY+["shannon_entropy"],
        "lr_history_conventional_compression":HISTORY+CONVENTIONAL+["compression_mean_recovered"],
        "lr_history_conventional_entropy":HISTORY+CONVENTIONAL+["shannon_entropy"],
        "lr_history_conventional_composite":HISTORY+CONVENTIONAL+["composite_score"],
        "lr_history_logage_conventional":[x for x in HISTORY if x!="file_age_days"]+["log_age"]+CONVENTIONAL,
        "lr_history_logage_all_components":[x for x in HISTORY if x!="file_age_days"]+["log_age"]+COMPONENTS,
        "gbt_history_conventional":HISTORY+CONVENTIONAL,
        "gbt_history_composite":HISTORY+["composite_score"],
        "gbt_history_all_components":HISTORY+COMPONENTS,
    }
    return {k:dict(numeric=v,categorical=[] if k=="lr_compression_only" else ["suffix"],
                   estimator="hist_gradient_boosting" if k.startswith("gbt") else "logistic") for k,v in spec.items()}


def estimator_settings():
    return {
        'legacy_logistic':make_pipeline(HISTORY,['suffix'],legacy=True).named_steps['model'].get_params(),
        'revision_logistic':make_pipeline(HISTORY,['suffix']).named_steps['model'].get_params(),
        'histogram_gradient_boosting':make_pipeline(HISTORY,['suffix'],estimator='hist_gradient_boosting').named_steps['model'].get_params(),
        'numeric_preprocessing':{'imputation':'training median','scaling':'training mean and population SD, StandardScaler defaults'},
        'categorical_preprocessing':{'imputation':'training most frequent','one_hot_handle_unknown':'ignore','revision_sparse_output':False},
        'fit_scope':'Original training repositories only; no holdout-based parameter fitting or selection',
        'effective_logistic_penalty':'L2, with l1_ratio=0 and C=1; sklearn 1.8 reports the legacy penalty parameter as deprecated',
        'gradient_boosting_note':'early_stopping=auto and validation_fraction=.1 are retained sklearn defaults. At 10538 training rows, internal early stopping uses a training-only validation split; max_iter=100 is a cap, not necessarily iterations performed.',
        'version':sklearn.__version__,
    }


def coefficients(model,name,numeric):
    est=model.named_steps['model']
    if not hasattr(est,'coef_'):return []
    pre=model.named_steps['preprocess']
    feature_names=pre.get_feature_names_out()
    scale=pre.named_transformers_['numeric'].named_steps['scale'].scale_
    rows=[]
    for i,(feature,coef) in enumerate(zip(feature_names,est.coef_[0])):
        rows.append(dict(model=name,feature=str(feature),coefficient_standardized=float(coef),
                         coefficient_raw=float(coef/scale[i]) if i<len(scale) else float(coef),
                         odds_ratio_per_training_sd=float(np.exp(coef)) if i<len(scale) else np.nan,
                         training_sd=float(scale[i]) if i<len(scale) else np.nan,
                         intercept=float(est.intercept_[0]),penalty="L2 C=1; not inferential SE"))
    return rows


def profile(train,test):
    info={}; rows=[]; corr=[]
    for split,df in [('training',train),('holdout',test)]:
        snapshots=df[['repo','snapshot_key','snapshot_date']].drop_duplicates().copy()
        snapshots['date']=pd.to_datetime(snapshots.snapshot_date,utc=True)
        adjacent=[]
        for repo,part in snapshots.groupby('repo'):
            part=part.sort_values('date')
            delta=part.date.diff().dt.total_seconds()/86400
            for gap in delta.dropna():adjacent.append(float(gap))
        info[split]=dict(n_rows=len(df),n_positives=int(df.label.sum()),prevalence=float(df.label.mean()),
                         n_unique_files=df.groupby(['repo','file_path']).ngroups,
                         n_unique_positive_files=df[df.label==1].groupby(['repo','file_path']).ngroups,
                         n_snapshots=df.snapshot_key.nunique(),n_repositories=df.repo.nunique(),
                         n_unique_advisory_ids=df.advisory_ids.dropna().str.split(';').explode().nunique(),
                         zero_halstead_fraction=float((df.halstead_volume==0).mean()),
                         compression_mean_min=float(df.compression_mean_recovered.min()),
                         compression_mean_max=float(df.compression_mean_recovered.max()),
                         n_compression_mean_above_one=int((df.compression_mean_recovered>1).sum()),
                         adjacent_snapshot_gaps_days=adjacent,
                         adjacent_gaps_below_730_days=int(sum(v<730 for v in adjacent)),
                         positive_advisory_row_occurrences=int(df.advisory_ids.dropna().str.split(';').explode().size))
        for repo,g in df.groupby('repo'):
            rows.append(dict(split=split,repo=repo,n_rows=len(g),n_positive_rows=int(g.label.sum()),
                             prevalence=float(g.label.mean()),n_unique_files=g.file_path.nunique(),
                             n_positive_unique_files=g[g.label==1].file_path.nunique(),n_snapshots=g.snapshot_key.nunique(),
                             zero_halstead_fraction=float((g.halstead_volume==0).mean())))
        for metric in ['composite_score','compression_mean_recovered','ci_gzip','shannon_entropy','cyclomatic_density','halstead_volume']:
            corr.append(dict(split=split,metric=metric,spearman_with_log_loc=float(stats.spearmanr(df[metric],df.log_loc).statistic),
                             n_rows=len(df),interpretation="descriptive; repeated rows, no iid p-value"))
    pd.DataFrame(rows).to_csv(OUT/'prediction_repository_counts.csv',index=False)
    pd.DataFrame(corr).to_csv(OUT/'prediction_size_correlations.csv',index=False)
    return info


def metrics_rows(df,pred,qtrain,analysis,label):
    out=[]
    for model,p in pred.items():
        vals=ScoreCache(df.label,p,qtrain).evaluate()
        out.append(dict(analysis=analysis,subset=label,model=model,n=len(df),positives=int(df.label.sum()),
                        unique_files=df.groupby(['repo','file_path']).ngroups,prevalence=float(df.label.mean()),
                        **dict(zip(METRICS,vals))))
    return out


def band_analysis(train,test,preds,qtrain,n_boot):
    cuts=train.composite_score.quantile([.25,.5,.75]).to_numpy()
    # Training-derived cutpoints; the choice of four bands itself is post-review.
    labels=pd.cut(test.composite_score,[-np.inf,*cuts,np.inf],labels=['Q1','Q2','Q3','Q4']).astype(str)
    rank=test.composite_score.rank(method='first')
    decile=pd.qcut(rank,10,labels=False)+1
    oldband=pd.Series(np.select([decile<=4,decile>=7],['low_Q1_Q4','high_Q7_Q10'],default='middle_Q5_Q6'))
    row_out=[]; interval_out=[]
    chosen={k:preds[k] for k in ['frozen_size','frozen_history',BASE,PLUS]}
    for kind,bands in [('training_quartiles',labels),('holdout_original_decile_bands',oldband)]:
        for band in sorted(bands.unique()):
            mask=(bands==band).to_numpy(); subset=test.loc[mask].reset_index(drop=True)
            subpred={k:np.asarray(p)[mask] for k,p in chosen.items()}
            row_out += metrics_rows(subset,subpred,qtrain,kind,band)
            caches={k:ScoreCache(subset.label,p,qtrain) for k,p in subpred.items()}
            intervals,_,_=bootstrap_caches(caches,linked_clusters(subset),n_boot,SEED+len(interval_out)+84,"file_advisory_components")
            intervals['analysis']=kind;intervals['band']=band
            interval_out.append(intervals)
    pd.DataFrame(row_out).to_csv(OUT/'prediction_opacity_bands.csv',index=False)
    pd.concat(interval_out,ignore_index=True).to_csv(OUT/'prediction_opacity_band_intervals.csv',index=False)
    test[KEY+['label','composite_score']].assign(training_quartile=labels,holdout_decile=decile,
                                               legacy_decile_band=oldband).to_csv(OUT/'prediction_band_assignments.csv',index=False)
    return dict(training_quartile_cutpoints=cuts.tolist(),legacy_holdout_decile_cutpoints=test.composite_score.quantile(np.arange(.1,1,.1)).tolist(),
                cutpoint_status="Both band definitions are post hoc relative to original holdout; quartile values derived only from training scores.")


def continuous_analysis(test,preds):
    continuous=['composite_score','log_loc','log_size_bytes','log_age','cyclomatic_density','halstead_volume']
    num=test[continuous].to_numpy(); means=num.mean(0); scales=num.std(0); scales[scales==0]=1
    z=(num-means)/scales
    repos=pd.get_dummies(test.repo,drop_first=True,dtype=float)
    x=np.column_stack([np.ones(len(test)),z,repos.to_numpy()]); n,k=x.shape
    inv=np.linalg.pinv(x.T@x)
    codes=pd.factorize(test.repo)[0]; g=int(codes.max()+1)
    rows=[]
    for name in ['frozen_size','frozen_history',BASE,PLUS]:
        for outcome,target in [('observed_label',test.label.to_numpy()),('predicted_score',np.asarray(preds[name])),
                               ('calibration_residual_y_minus_p',test.label.to_numpy()-preds[name])]:
            beta=np.linalg.lstsq(x,target,rcond=None)[0]; resid=target-x@beta
            cluster=np.array([x[codes==i].T@resid[codes==i] for i in range(g)])
            cov=inv@(cluster.T@cluster)@inv*(g/(g-1))*((n-1)/(n-k))
            se=np.sqrt(max(0,cov[1,1])); t=beta[1]/se if se>0 else np.nan
            ci=stats.t.ppf(.975,g-1)*se
            rows.append(dict(model=name,outcome=outcome,omega_coefficient_per_holdout_sd=beta[1],
                             cluster_se=se,ci_low=beta[1]-ci,ci_high=beta[1]+ci,p_cluster_t=2*stats.t.sf(abs(t),g-1),
                             n_rows=n,n_repositories=g,degrees_freedom=g-1,omega_sd=scales[0],
                             adjustment="log LOC, log bytes, log(age+1), cyclomatic proxy, Halstead vocabulary proxy, repository fixed effects",
                             interpretation="Post-review descriptive linear trend; seven clusters; not a causal or Knightian test"))
    out=pd.DataFrame(rows)
    mask=out.outcome=='calibration_residual_y_minus_p'
    out.loc[mask,'p_holm_4_residual_trends']=holm(out.loc[mask,'p_cluster_t'])
    out.to_csv(OUT/'prediction_continuous_trends.csv',index=False)


def sensitivity_analysis(train,test,preds,qtrain,specification):
    rows=[]; chosen={k:preds[k] for k in ['frozen_size','frozen_history',BASE,PLUS]}
    for repo in test.repo.unique():
        mask=(test.repo!=repo).to_numpy(); sub=test.loc[mask]
        rows+=metrics_rows(sub,{k:v[mask] for k,v in chosen.items()},qtrain,'leave_one_holdout_repository_out',repo)
    for minimum in [20,50,100]:
        mask=(test['loc']>=minimum).to_numpy()
        rows+=metrics_rows(test.loc[mask],{k:v[mask] for k,v in chosen.items()},qtrain,'minimum_test_LOC',str(minimum))
    for lo,hi in [(5,50),(50,200),(200,1000),(1000,np.inf)]:
        mask=((test['loc']>=lo)&(test['loc']<hi)).to_numpy()
        if mask.any(): rows+=metrics_rows(test.loc[mask],{k:v[mask] for k,v in chosen.items()},qtrain,'test_LOC_band',f'[{lo},{hi})')
    earliest=test.sort_values('snapshot_date',kind='stable').drop_duplicates(['repo','file_path']).index.to_numpy()
    rows+=metrics_rows(test.loc[earliest],{k:v[earliest] for k,v in chosen.items()},qtrain,'one_snapshot_per_file','earliest')
    selected=[]
    snaps=test[['repo','snapshot_key','snapshot_date']].drop_duplicates().sort_values('snapshot_date')
    for repo,group in snaps.groupby('repo'):
        last=None
        for row in group.itertuples(index=False):
            date=pd.Timestamp(row.snapshot_date)
            if last is None or (date-last).total_seconds()>=730*86400:
                selected.append(row.snapshot_key);last=date
    mask=test.snapshot_key.isin(selected).to_numpy()
    rows+=metrics_rows(test.loc[mask],{k:v[mask] for k,v in chosen.items()},qtrain,'nonoverlapping_730day_snapshot_windows','earliest_greedy')
    for minimum in [20,50,100]:
        tr=train[train['loc']>=minimum]; te=test[test['loc']>=minimum]
        for name in ['lr_history_conventional','lr_history_composite','lr_history_all_components']:
            spec=specification[name]; pipe=make_pipeline(**spec)
            features=spec['numeric']+spec['categorical']
            pipe.fit(tr[features],tr.label)
            p=pipe.predict_proba(te[features])[:,1]
            rows+=metrics_rows(te,{name:p},float(tr.label.mean()),'minimum_LOC_train_and_test_refit',str(minimum))
    pd.DataFrame(rows).to_csv(OUT/'prediction_sensitivity.csv',index=False)
    return selected


def optimization_sensitivity(train,test,preds,qtrain,specification):
    """Record solver settings and iterations without changing archived results."""
    from sklearn.exceptions import ConvergenceWarning
    rows=[]
    for name in ['lr_size','lr_history','lr_history_conventional','lr_history_composite']:
        spec=specification[name]; features=spec['numeric']+spec['categorical']
        for legacy in [True,False]:
            pipe=make_pipeline(**spec,legacy=legacy)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                pipe.fit(train[features],train.label)
            estimator=pipe.named_steps['model']
            p=pipe.predict_proba(test[features])[:,1]
            coef=coefficients(pipe,name,spec['numeric'])
            omega=[r for r in coef if r['feature']=='numeric__composite_score']
            rows.append(dict(model=name,settings='original' if legacy else 'tighter_tolerance',solver='lbfgs',
                             tolerance=estimator.tol,max_iter=estimator.max_iter,n_iter=int(estimator.n_iter_[0]),
                             convergence_warning=any(issubclass(w.category,ConvergenceWarning) for w in caught),
                             intercept=float(estimator.intercept_[0]),
                             omega_coef_standardized=omega[0]['coefficient_standardized'] if omega else np.nan,
                             omega_coef_raw=omega[0]['coefficient_raw'] if omega else np.nan,
                             **dict(zip(METRICS,ScoreCache(test.label,p,qtrain).evaluate()))))
    pd.DataFrame(rows).to_csv(OUT/'prediction_optimization_sensitivity.csv',index=False)
    byrepo=[]
    for repo,group in test.groupby('repo'):
        ix=group.index.to_numpy()
        byrepo+=metrics_rows(group,{k:v[ix] for k,v in preds.items()},qtrain,'per_holdout_repository',repo)
    pd.DataFrame(byrepo).to_csv(OUT/'prediction_metrics_by_repository.csv',index=False)


def positive_diagnostic_reanalysis(test,preds,n_boot):
    """Retain the original diagnostic with middle band, baseline and dependence.

    Underprediction on positives is exactly 1-p, hence a descriptive score
    complement; no independent outcome is created by renaming that quantity.
    """
    decile=pd.qcut(test.composite_score.rank(method='first'),10,labels=False)+1
    bands=np.select([decile<=4,decile>=7],['low','high'],default='middle')
    components=linked_clusters(test)
    frames=[]; summary=[]; intervals=[]
    chosen=['frozen_size','frozen_history',BASE,PLUS]
    for model in chosen:
        frame=test[KEY+['label','composite_score']].copy()
        frame['opacity_band']=bands
        frame['file_advisory_component']=components
        frame['score']=preds[model]
        frame['rank_desc']=frame.groupby(['repo','snapshot_key']).score.rank(method='average',ascending=False)
        frame['snapshot_file_count']=frame.groupby(['repo','snapshot_key']).score.transform('size')
        frame['rank_percentile']=frame.rank_desc/frame.snapshot_file_count
        frame['miss_top_10_percent']=(frame.rank_percentile>.10).astype(int)
        frame['miss_top_25_percent']=(frame.rank_percentile>.25).astype(int)
        frame=frame.loc[frame.label==1].reset_index(drop=True)
        frame['underprediction_score_complement']=1-frame.score
        frame['model']=model;frames.append(frame)
        for band,group in frame.groupby('opacity_band'):
            summary.append(dict(model=model,band=band,n_positive_rows=len(group),
                                 n_unique_positive_files=group.groupby(['repo','file_path']).ngroups,
                                 mean_score=group.score.mean(),mean_one_minus_score=(1-group.score).mean(),
                                 mean_rank_percentile=group.rank_percentile.mean(),
                                 misses_top_10_percent=int(group.miss_top_10_percent.sum()),
                                 misses_top_25_percent=int(group.miss_top_25_percent.sum()),
                                 miss_rate_top_10_percent=group.miss_top_10_percent.mean(),
                                 miss_rate_top_25_percent=group.miss_top_25_percent.mean()))
        metrics=['underprediction_score_complement','rank_percentile','miss_top_10_percent','miss_top_25_percent']
        outcomes=frame[metrics].to_numpy()
        high=(frame.opacity_band=='high').to_numpy();low=(frame.opacity_band=='low').to_numpy()
        observed=outcomes[high].mean(0)-outcomes[low].mean(0)
        for scheme,col in [('repository','repo'),('file_advisory_components','file_advisory_component')]:
            rng=np.random.default_rng(SEED+873)
            _,codes=np.unique(frame[col],return_inverse=True);g=int(codes.max()+1)
            draws=[]
            for b in range(n_boot):
                counts=rng.multinomial(g,np.full(g,1/g));w=counts[codes]
                if w[high].sum()==0 or w[low].sum()==0:continue
                draws.append((w[high]@outcomes[high])/w[high].sum()-(w[low]@outcomes[low])/w[low].sum())
            draws=np.asarray(draws)
            for j,metric in enumerate(metrics):
                lo,hi=np.quantile(draws[:,j],[.025,.975])
                intervals.append(dict(model=model,scheme=scheme,metric=metric,estimate_high_minus_low=observed[j],
                                      ci_low=lo,ci_high=hi,n_clusters=g,n_valid=len(draws),n_boot=n_boot,
                                      interpretation='Post hoc positive-only descriptive diagnostic; one-minus-score is redundant'))
    pd.concat(frames,ignore_index=True).to_csv(OUT/'prediction_positive_diagnostic_rows.csv',index=False)
    pd.DataFrame(summary).to_csv(OUT/'prediction_positive_diagnostic_summary.csv',index=False)
    pd.DataFrame(intervals).to_csv(OUT/'prediction_positive_diagnostic_intervals.csv',index=False)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap',type=int,default=2000)
    parser.add_argument('--band-bootstrap',type=int,default=1000)
    args=parser.parse_args(argv)
    OUT.mkdir(exist_ok=True,parents=True)
    train=pd.read_csv(SOURCE/'train_file_level_dataset.csv')
    test=pd.read_csv(SOURCE/'holdout_file_level_dataset.csv')
    frozen=pd.read_csv(SOURCE/'heldout_predictions.csv')
    for df in [train,test]:
        assert not df.duplicated(KEY).any()
        df['compression_mean_recovered']=(df.composite_score-.25*df.shannon_entropy-.25*df.cyclomatic_density-.15*df.halstead_volume)/.35
        df['log_age']=np.log1p(df.file_age_days.clip(lower=0))
    assert set(train.repo).isdisjoint(test.repo)
    qtrain=float(train.label.mean()); qtest=float(test.label.mean())
    rename={'baseline_size':'frozen_size','baseline_history':'frozen_history',
            'baseline_history_plus_structure':BASE,'baseline_plus_composite':PLUS,
            'gradient_boosted_trees_history_plus_structure':'frozen_gbt_history_conventional'}
    preds={}
    for name,newname in rename.items():
        source=frozen.loc[frozen.model==name,KEY+['label','score']]
        align=test[KEY+['label']].merge(source,on=KEY,validate='one_to_one',how='left',suffixes=('_test','_pred'))
        assert align.score.notna().all() and (align.label_test==align.label_pred).all()
        preds[newname]=align.score.to_numpy()
    preds['constant_training_prevalence']=np.full(len(test),qtrain)
    preds['constant_holdout_prevalence_oracle']=np.full(len(test),qtest)
    baseline_summary=json.loads((SOURCE/'summary.json').read_text())
    checks=[]
    for old,new in rename.items():
        actual=ScoreCache(test.label,preds[new],qtrain).evaluate()
        for metric in METRICS[:5]:
            original=baseline_summary['models'][old]['ece' if metric=='ece10' else metric]
            difference=actual[METRICS.index(metric)]-original
            checks.append(dict(model=new,metric=metric,released=original,recomputed=actual[METRICS.index(metric)],difference=difference))
            assert abs(difference)<1e-10,(new,metric,difference)
    pd.DataFrame(checks).to_csv(OUT/'prediction_frozen_metric_verification.csv',index=False)
    info=profile(train,test)
    print('Frozen metric verification passed; fitting training-only ablations.',flush=True)
    specification=specs(); coef=[]; legacy_refit=[]; gbt_fit_details=[]
    for name,spec in specification.items():
        pipe=make_pipeline(**spec);features=spec['numeric']+spec['categorical']
        pipe.fit(train[features],train.label);preds[name]=pipe.predict_proba(test[features])[:,1]
        coef+=coefficients(pipe,name,spec['numeric'])
        if name.startswith('gbt'):
            est=pipe.named_steps['model']
            gbt_fit_details.append(dict(model=name,iterations_performed=int(est.n_iter_),max_iter=est.max_iter,
                                        early_stopping_setting=est.early_stopping,early_stopping_used=bool(est.do_early_stopping_),
                                        validation_fraction=est.validation_fraction,training_rows_available=len(train)))
        print('Fitted',name,flush=True)
    pd.DataFrame(gbt_fit_details).to_csv(OUT/'prediction_gbt_fit_details.csv',index=False)
    # Original solver settings are checked separately, not silently substituted for archived predictions.
    for new,frozen_name in [('lr_size','frozen_size'),('lr_history','frozen_history'),
                            ('lr_history_conventional',BASE),('lr_history_composite',PLUS),
                            ('gbt_history_conventional','frozen_gbt_history_conventional')]:
        spec=specification[new];pipe=make_pipeline(**spec,legacy=True);features=spec['numeric']+spec['categorical']
        pipe.fit(train[features],train.label);p=pipe.predict_proba(test[features])[:,1]
        legacy_refit.append(dict(model=frozen_name,max_absolute_score_difference=float(np.max(abs(p-preds[frozen_name]))),
                                 mean_absolute_score_difference=float(np.mean(abs(p-preds[frozen_name]))),
                                 interpretation='Current dependency versions; archived scores remain primary'))
        if new=='lr_history_composite':coef+=coefficients(pipe,'legacy_settings_refit_history_composite',spec['numeric'])
    pd.DataFrame(coef).to_csv(OUT/'prediction_coefficients.csv',index=False)
    pd.DataFrame(legacy_refit).to_csv(OUT/'prediction_legacy_refit_agreement.csv',index=False)
    write_json(OUT/'prediction_model_specifications.json',specification)
    write_json(OUT/'prediction_estimator_settings.json',estimator_settings())
    result=test[KEY+['snapshot_date','label','advisory_ids','loc','composite_score','compression_mean_recovered']].copy()
    for name,p in preds.items(): result[name]=p
    result['file_advisory_component']=linked_clusters(test)
    result.to_csv(OUT/'prediction_scores.csv',index=False)
    caches={k:ScoreCache(test.label,p,qtrain,oracle_prevalence=(k=='constant_holdout_prevalence_oracle')) for k,p in preds.items()}
    point=pd.DataFrame([dict(model=k,origin='frozen' if k.startswith('frozen') else 'oracle_diagnostic' if k.endswith('oracle') else 'post_review_train_only',
                             n=len(test),positives=int(test.label.sum()),**dict(zip(METRICS,c.evaluate()))) for k,c in caches.items()])
    point.to_csv(OUT/'prediction_metrics.csv',index=False)
    print('Running paired repository bootstrap.',flush=True)
    ci,draws,names=bootstrap_caches(caches,test.repo.to_numpy(),args.bootstrap,SEED,'repository')
    ci.to_csv(OUT/'prediction_metric_intervals.csv',index=False)
    np.savez_compressed(OUT/'prediction_repository_bootstrap_draws.npz',draws=draws,models=np.array(names),metrics=np.array(METRICS))
    paired=paired_bootstrap_summary(draws,names,'repository')
    linked=linked_clusters(test)
    chosen={k:caches[k] for k in ['frozen_size','frozen_history',BASE,PLUS,'lr_history_conventional','lr_history_all_components']}
    print('Running file/advisory component bootstrap.',flush=True)
    ci_link,draw_link,names_link=bootstrap_caches(chosen,linked,args.bootstrap,SEED+1,'file_advisory_components')
    ci_link.to_csv(OUT/'prediction_linked_metric_intervals.csv',index=False)
    np.savez_compressed(OUT/'prediction_linked_bootstrap_draws.npz',draws=draw_link,models=np.array(names_link),metrics=np.array(METRICS))
    paired+=paired_bootstrap_summary(draw_link,names_link,'file_advisory_components')
    paired=pd.DataFrame(paired)
    difference=caches[PLUS].evaluate()-caches[BASE].evaluate()
    paired['estimate']=paired.metric.map(dict(zip(METRICS,difference)))
    paired.to_csv(OUT/'prediction_primary_paired_intervals.csv',index=False)
    print('Enumerating all 128 repository score swaps.',flush=True)
    tests,swaps=exact_repository_swap(test.label.to_numpy(),preds[BASE],preds[PLUS],test.repo.to_numpy(),qtrain)
    tests.to_csv(OUT/'prediction_primary_paired_tests.csv',index=False)
    np.savez_compressed(OUT/'prediction_primary_repository_swaps.npz',draws=swaps,metrics=np.array(METRICS))
    contrast_pairs=[('lr_history_conventional','lr_history_composite'),('lr_history_conventional','lr_history_all_components'),
                    ('lr_history_conventional','lr_history_conventional_compression'),('lr_history_conventional','lr_history_conventional_entropy'),
                    ('lr_history_conventional','lr_history_conventional_composite'),('lr_history','lr_history_compression'),
                    ('lr_history','lr_history_entropy'),('gbt_history_conventional','gbt_history_composite'),
                    ('gbt_history_conventional','gbt_history_all_components')]
    contrasts=[]
    for a,b in contrast_pairs:
        testcontrast,_=exact_repository_swap(test.label.to_numpy(),preds[a],preds[b],test.repo.to_numpy(),qtrain)
        for metric in ['roc_auc','average_precision']:
            row=testcontrast[testcontrast.metric==metric].iloc[0].to_dict()
            row.pop('p_holm_8_endpoints')
            j=METRICS.index(metric);da=draws[:,names.index(b),j]-draws[:,names.index(a),j]
            row.update(baseline=a,comparator=b,ci_low=float(np.quantile(da,.025)),ci_high=float(np.quantile(da,.975)))
            contrasts.append(row)
    contrasts=pd.DataFrame(contrasts)
    contrasts['p_holm_18_ablation_endpoints']=holm(contrasts.p_repository_swap)
    contrasts.to_csv(OUT/'prediction_ablation_contrasts.csv',index=False)
    print('Computing all-files bands, continuous trends and sensitivity analyses.',flush=True)
    bandinfo=band_analysis(train,test,preds,qtrain,args.band_bootstrap)
    continuous_analysis(test,preds)
    nonoverlap=sensitivity_analysis(train,test,preds,qtrain,specification)
    optimization_sensitivity(train,test,preds,qtrain,specification)
    positive_diagnostic_reanalysis(test,preds,args.bootstrap)
    sizes=pd.Series(linked).value_counts()
    positive_components=np.unique(linked[test.label.to_numpy()==1])
    info['dependence']=dict(file_advisory_components=len(sizes),positive_components=len(positive_components),
                            largest_component_rows=int(sizes.max()),n_repeated_file_rows=int(len(test)-test.groupby(['repo','file_path']).ngroups),
                            nonoverlapping_selected_snapshots=nonoverlap)
    info['bands']=bandinfo
    info['parameters']=dict(seed=SEED,bootstrap_replicates=args.bootstrap,band_bootstrap_replicates=args.band_bootstrap,
                            primary_contrast='frozen history+composite minus frozen history+conventional',
                            inference='percentile cluster bootstrap conditional on fitted models; paired repository score-swap enumeration',
                            significance_claim='Exploratory; no preregistration or new untouched holdout',
                            multiplicity='Holm across eight original-comparison endpoints; separately across 18 ablation discrimination endpoints; separately four continuous residual trends')
    info['software']=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__)
    info['input_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [SOURCE/'train_file_level_dataset.csv',SOURCE/'holdout_file_level_dataset.csv',SOURCE/'heldout_predictions.csv']}
    info['primary_point_contrast']=dict(zip(METRICS,difference))
    info['legacy_refit_agreement']=legacy_refit
    info['notes']=[
        'The unit is a file-snapshot row; all positive counts in pooled retrieval use rows. Unique file counts are reported separately.',
        'Archived event_observation_id contains snapshot and file and is NOT an independent event cluster. Connected components explicitly join shared file OR advisory.',
        'All bootstrap models are fixed: intervals omit training-set variability and source-label ascertainment uncertainty.',
        'Seven repositories cannot support precise distribution-free external-population inference. Connected-component results address known row dependence but cannot remove within-repository unmeasured dependence.',
        'The retrospective holdout-prevalence constant uses test labels and is a diagnostic oracle, not a feasible prospective competitor.',
        'The oracle constant is re-estimated at each bootstrap replicate prevalence; its ECE and oracle-relative Brier skill are zero by construction. Actual model predictions and the training-prevalence constant remain fixed.',
        'The size-only model includes log LOC, log bytes, directory depth and suffix; history-only also includes size and suffix.',
        'New ablation coefficients use L2 logistic regression and are descriptive penalized coefficients, not unbiased causal or significance estimates.',
        'The original-settings fitted composite coefficient is positive (+0.159710 per training SD; raw +2.507668), while composite and predicted probability remain distinct quantities. Low marginal high-opacity scores reflect the joint predictor distribution rather than a negative composite coefficient.',
        'Prediction ablations recover compression means algebraically from the stored composite. A separate measurement reconstruction now verifies all three compressors from exact holdout source blobs; see measurement_summary.json. Original prediction inputs remain unchanged.',
        'Continuous all-files residual trends control size, log age, conventional proxies and repository; small-cluster t intervals use six df and remain exploratory.',
        'Quartile cutpoints use training scores, while the choice of bands and all revision analysis choices were made after the original holdout results were known.',
        'Global recall@k ranks all file-snapshot rows jointly; it differs from e24 within-snapshot top-10-percent/top-25-percent miss rates.',
    ]
    write_json(OUT/'prediction_summary.json',info)
    print('Completed offline prediction reanalysis.',flush=True)


if __name__=='__main__':
    main()
