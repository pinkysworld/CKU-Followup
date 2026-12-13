#!/usr/bin/env python3
"""Simulation planning for future CKU study: NOT confirmatory empirical evidence.

Python 3.11. All numerical results are written with run/input provenance.
Ranking simulations condition on exactly the planned positive count. Calibration
simulations use that count in expectation. They are separate DGPs, not multiple
endpoints on one imagined empirical dataset. Scores are frozen; development-fit
uncertainty, label errors and incomplete follow-up are NOT included. Therefore
these are conditional planning calculations, not a guarantee of study power.
"""
from __future__ import annotations

import os
for _k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ.setdefault(_k,"1")
import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy.special import expit, logit
from scipy.stats import norm, t
import sklearn
import statsmodels
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT=Path(__file__).resolve().parents[1]
SEED=2026121207
EXPECTED_SOURCE_MANIFEST_SHA256="608bcdf9943b971efa39bb4c9bc6817c5d29c7d85eea3925c5f3878e68e73d74"


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    def convert(x):
        if isinstance(x,dict): return {str(k):convert(v) for k,v in x.items()}
        if isinstance(x,(list,tuple)): return [convert(v) for v in x]
        if isinstance(x,np.ndarray): return convert(x.tolist())
        if isinstance(x,(np.integer,)): return int(x)
        if isinstance(x,(np.bool_,)): return bool(x)
        if isinstance(x,(float,np.floating)): return float(x) if np.isfinite(x) else None
        return x
    Path(path).write_text(json.dumps(convert(data),indent=2,sort_keys=True,allow_nan=False)+"\n")


def verify_inputs(source,manifest):
    if sha(manifest)!=EXPECTED_SOURCE_MANIFEST_SHA256: raise ValueError("Source manifest hash differs from the supplied v2 package")
    expected=json.loads(manifest.read_text())
    for rel,digest in expected.items():
        if sha(source/rel)!=digest: raise ValueError(f"Input changed: {rel}")


def empirical_inputs(source):
    p=source/"repository/data/results/e20_external_replication__expanded7_with_gitea__audited_v1/holdout_file_level_dataset.csv"
    df=pd.read_csv(p)
    label=next(c for c in ["label","y","security_event_label","vulnerable","is_positive"] if c in df.columns)
    counts=df.groupby("repo").size()
    return {"analysis_class":"b: simulation-based design planning only; no new confirmatory outcomes", "source_file":str(p.relative_to(source)),"source_sha256":sha(p),"observations":len(df),"positives":int(df[label].sum()),"prevalence":float(df[label].mean()),"repository_count":len(counts),"repository_size_cv":float(counts.std(ddof=1)/counts.mean()),"label_column":label,"note":"Existing data inform design prevalence/imbalance only; simulations are not findings about CKU."}


def wilson(success,n,alpha=.05):
    if not n:return np.nan,np.nan
    z=norm.ppf(1-alpha/2);p=success/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d;h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return c-h,c+h


def rank_metrics_and_jackknife(y,score,g,groups):
    """AUC/AP plus delete-one-repository estimates, optimized for continuous scores.

    Simulation scores have continuous errors. If exact ties occur, use sklearn
    for the affected dataset instead of relying on rank tie-breaking.
    """
    order=np.argsort(-score,kind="stable");ys=y[order].astype(float);gs=g[order]
    n=len(ys);P=ys.sum();N=n-P
    if not (P>0 and N>0): return np.array([np.nan,np.nan]),np.full((groups,2),np.nan)
    if len(np.unique(score))!=n:
        full=np.array([roc_auc_score(y,score),average_precision_score(y,score)])
        jk=[]
        for j in range(groups):
            keep=g!=j
            jk.append([roc_auc_score(y[keep],score[keep]),average_precision_score(y[keep],score[keep])] if len(np.unique(y[keep]))==2 else [np.nan,np.nan])
        return full,np.asarray(jk)
    cp=np.cumsum(ys);ranks=np.arange(1,n+1,dtype=float);cn=ranks-cp
    full=np.array([1-np.dot(ys,cn)/(P*N),np.dot(ys,cp/ranks)/P])
    jk=np.empty((groups,2))
    for j in range(groups):
        remove=gs==j;yr=ys*remove;pr=yr.sum();nr=remove.sum()-pr
        if P-pr<=0 or N-nr<=0:jk[j]=np.nan;continue
        cpr=cp-np.cumsum(yr);remaining_ranks=ranks-np.cumsum(remove);cnr=remaining_ranks-cpr
        yr_kept=ys*(~remove)
        precision=np.divide(cpr,remaining_ranks,out=np.zeros(n),where=remaining_ranks>0)
        jk[j]=[1-np.dot(yr_kept,cnr)/((P-pr)*(N-nr)),np.dot(yr_kept,precision)/(P-pr)]
    return full,jk


def rank_rep(seed,G,P,auc_gain,repo_sd,prevalence,size_cv):
    rng=np.random.default_rng(seed);n=max(P+G,round(P/prevalence))
    spread=np.sqrt(np.log1p(size_cv**2));weights=rng.lognormal(0,spread,G);weights/=weights.sum()
    # Positive incidence may differ by repository, independently of scores.
    posw=weights*np.exp(rng.normal(0,.6,G));posw/=posw.sum()
    pc=rng.multinomial(P,posw);nc=rng.multinomial(n-P-G,weights)+1
    g=np.repeat(np.arange(G),pc+nc)
    y=np.concatenate([np.r_[np.ones(a),np.zeros(b)] for a,b in zip(pc,nc)]).astype(int)
    u=rng.normal(0,repo_sd,G)
    # Marginal variance is 1+repo_sd^2 in either class. The target AUC is an
    # unclustered population planning value; actual simulated effects are saved.
    mu0=np.sqrt(2*(1+repo_sd**2))*norm.ppf(.83)
    mu1=np.sqrt(2*(1+repo_sd**2))*norm.ppf(.83+auc_gain)
    e0=rng.normal(size=n);e1=.95*e0+np.sqrt(1-.95**2)*rng.normal(size=n)
    s0=mu0*y+u[g]+e0;s1=mu1*y+u[g]+e1
    m0,j0=rank_metrics_and_jackknife(y,s0,g,G);m1,j1=rank_metrics_and_jackknife(y,s1,g,G)
    d=m1-m0;jd=j1-j0;valid=np.isfinite(jd).all()
    se=np.sqrt((G-1)/G*np.sum((jd-jd.mean(axis=0))**2,axis=0)) if valid else np.full(2,np.nan)
    crit=t.ppf(.975,G-1);lo=d-crit*se;hi=d+crit*se
    pval=2*t.sf(np.abs(np.divide(d,se,out=np.full(2,np.inf),where=se>0)),G-1)
    return {"repositories":G,"planned_positives":P,"rows":n,"realized_positives":int(y.sum()),"target_auc_gain":auc_gain,"repository_score_sd":repo_sd,"positive_repositories":int((pc>0).sum()),"valid":bool(valid),"auc_baseline":m0[0],"auc_plus":m1[0],"auc_difference":d[0],"auc_se":se[0],"auc_ci_low":lo[0],"auc_ci_high":hi[0],"auc_p":pval[0],"auc_reject_two_sided":bool(pval[0]<.05) if valid else False,"auc_detect_benefit":bool(lo[0]>0) if valid else False,"ap_baseline":m0[1],"ap_plus":m1[1],"ap_difference":d[1],"ap_se":se[1],"ap_ci_low":lo[1],"ap_ci_high":hi[1],"ap_p":pval[1],"ap_reject_two_sided":bool(pval[1]<.05) if valid else False,"ap_detect_benefit":bool(lo[1]>0) if valid else False}


def calibrate_intercept(eta,prevalence):
    # Newton's method with bounded steps is fast for the rare-event panels.
    guess=logit(prevalence)-float(np.mean(eta))-.5*float(np.var(eta))
    for _ in range(25):
        p=expit(eta+guess);error=float(p.mean()-prevalence)
        if abs(error)<1e-12:return guess
        derivative=float(np.mean(p*(1-p)))
        if derivative<=0:break
        guess-=np.clip(error/derivative,-2.,2.)
    # Monotone fallback covers extreme user-supplied scenarios.
    low,high=-25.,10.
    for _ in range(45):
        mid=(low+high)/2
        if expit(eta+mid).mean()>prevalence:high=mid
        else:low=mid
    return (low+high)/2


def residual_projection(X,residual,g):
    """CR1 covariance with t(G-1); equations checked against statsmodels."""
    n,k=X.shape;G=len(np.unique(g));xx=np.linalg.inv(X.T@X);coef=xx@(X.T@residual);e=residual-X@coef
    meat=np.zeros((k,k))
    for group in range(G):
        z=X[g==group].T@e[g==group];meat+=np.outer(z,z)
    cov=xx@meat@xx*(G/(G-1))*((n-1)/(n-k));se=np.sqrt(np.diag(cov));crit=t.ppf(.975,G-1)
    return coef,se,coef-crit*se,coef+crit*se,cov


def calibration_rep(seed,G,P,beta,repo_sd,prevalence,size_cv,mode):
    rng=np.random.default_rng(seed);n=max(G*10,round(P/prevalence));spread=np.sqrt(np.log1p(size_cv**2))
    weights=rng.lognormal(0,spread,G);weights/=weights.sum();counts=rng.multinomial(n-G,weights)+1
    g=np.repeat(np.arange(G),counts);language=(g%3)
    x=rng.normal(size=n)
    r=np.sqrt(.2)*rng.normal(size=G)[g]+np.sqrt(.8)*rng.normal(size=n)
    c=.3*r+np.sqrt(.91)*rng.normal(size=n)
    u=rng.normal(0,repo_sd,G);u-=np.average(u,weights=counts)
    eta=.9*x+.1*(language==1)-.1*(language==2)
    eta0=eta+u[g] if mode=="oracle_repository_intercept" else eta
    a0=calibrate_intercept(eta0,prevalence);a1=calibrate_intercept(eta+u[g]+beta*r,prevalence)
    p0=expit(a0+eta0);truth=expit(a1+eta+u[g]+beta*r);y=rng.binomial(1,truth)
    X=np.column_stack([np.ones(n),r,c,language==1,language==2])
    co,se,lo,hi,cov=residual_projection(X,y-p0,g)
    truthco=np.linalg.lstsq(X,truth-p0,rcond=None)[0]
    se_diff=np.sqrt(max(0,cov[1,1]+cov[2,2]-2*cov[1,2]));crit=t.ppf(.975,G-1)
    diff=co[1]-co[2]
    return {"repositories":G,"planned_positives":P,"rows":n,"realized_positives":int(y.sum()),"resistance_logit_beta":beta,"repository_logit_sd":repo_sd,"calibration_mode":mode,"true_finite_panel_calibration_slope":truthco[1],"true_calibration_slope":truthco[1],"estimated_calibration_slope":co[1],"calibration_se":se[1],"calibration_ci_low":lo[1],"calibration_ci_high":hi[1],"calibration_reject_two_sided":bool(lo[1]>0 or hi[1]<0),"calibration_detect_positive":bool(lo[1]>0),"calibration_primary_gate":bool(lo[1]>.002),"point_threshold_plus_direction":bool(lo[1]>0 and co[1]>=.002),"compression_slope":co[2],"compression_ci_low":lo[2],"compression_ci_high":hi[2],"compression_equivalent_within_001":bool(lo[2]>-.001 and hi[2]<.001),"resistance_minus_compression":diff,"contrast_ci_low":diff-crit*se_diff,"contrast_ci_high":diff+crit*se_diff,"specificity_gate":bool(lo[1]>.002 and diff-crit*se_diff>0 and lo[2]>-.001 and hi[2]<.001),"valid":True}


def numerical_checks(output):
    rng=np.random.default_rng(SEED);n=713;g=rng.integers(0,7,n);y=rng.binomial(1,.08,n);s=rng.normal(size=n)
    full,jk=rank_metrics_and_jackknife(y,s,g,7)
    differences=[abs(full[0]-roc_auc_score(y,s)),abs(full[1]-average_precision_score(y,s))]
    for group in range(7):
        keep=g!=group;differences.extend([abs(jk[group,0]-roc_auc_score(y[keep],s[keep])),abs(jk[group,1]-average_precision_score(y[keep],s[keep]))])
    X=np.c_[np.ones(n),rng.normal(size=(n,4))];e=rng.normal(size=n);coef,se,*_=residual_projection(X,e,g)
    fit=sm.OLS(e,X).fit(cov_type="cluster",cov_kwds={"groups":g,"use_correction":True},use_t=True)
    check={"ranking_max_absolute_difference_from_sklearn":max(differences),"projection_coefficient_max_difference_from_statsmodels":float(np.max(np.abs(coef-fit.params))),"cr1_se_max_difference_from_statsmodels":float(np.max(np.abs(se-fit.bse)))}
    if max(check.values())>1e-10:raise RuntimeError(check)
    write_json(output/"numerical_checks.json",check)


def summarize_power(frame,kind):
    if kind=="ranking":
        keys=["repositories","planned_positives","target_auc_gain","repository_score_sd"]
        endpoints=[("auc","auc_difference","auc_reject_two_sided","auc_detect_benefit"),("ap","ap_difference","ap_reject_two_sided","ap_detect_benefit")]
    else:
        keys=["repositories","planned_positives","resistance_logit_beta","repository_logit_sd","calibration_mode"]
        endpoints=[("calibration","estimated_calibration_slope","calibration_reject_two_sided","calibration_detect_positive"),("primary_gate","estimated_calibration_slope","calibration_primary_gate","calibration_primary_gate"),("specificity_gate","estimated_calibration_slope","specificity_gate","specificity_gate")]
    rows=[]
    for values,group in frame.groupby(keys,dropna=False):
        base=dict(zip(keys,values));valid=group[group.valid];m=len(valid)
        for endpoint,effect,reject,benefit in endpoints:
            count=int(valid[reject].sum());benefitcount=int(valid[benefit].sum());low,high=wilson(count,m);blo,bhi=wilson(benefitcount,m)
            null=(base.get("target_auc_gain",base.get("resistance_logit_beta"))==0)
            rows.append({**base,"endpoint":endpoint,"simulations":len(group),"valid_simulations":m,"mean_effect":float(valid[effect].mean()),"mean_true_calibration_slope":float(valid.true_calibration_slope.mean()) if kind=="calibration" else np.nan,"rejection_probability":count/m if m else np.nan,"rejection_mc_ci_low":low,"rejection_mc_ci_high":high,"positive_detection_probability":benefitcount/m if m else np.nan,"positive_detection_mc_ci_low":blo,"positive_detection_mc_ci_high":bhi,"is_null_scenario":null,"nominal_size_warning":bool(null and low>.05),"mean_realized_positives":float(valid.realized_positives.mean())})
    return pd.DataFrame(rows)


def power(args, empirical):
    ranking=[];calibration=[];start=time.monotonic();counter=0
    for G in args.repositories:
        for P in args.positives:
            for sd in args.cluster_sd:
                for effect in args.auc_gains:
                    for rep in range(args.simulations):
                        seed=np.random.SeedSequence([SEED,1,G,P,round(sd*1000),round(effect*10000),rep])
                        row=rank_rep(seed,G,P,effect,sd,empirical["prevalence"],empirical["repository_size_cv"]);row["replicate"]=rep;ranking.append(row)
                    counter+=1;print(f"ranking scenario {counter}: G={G} P={P} gain={effect} sd={sd}",flush=True)
                # Checkpoint after each repository/positive/heterogeneity block.
                pd.DataFrame(ranking).to_csv(args.output/"ranking_power_replicates.csv",index=False)
                for mode in args.calibration_modes:
                    for beta in args.calibration_betas:
                        for rep in range(args.simulations):
                            seed=np.random.SeedSequence([SEED,2,G,P,round(sd*1000),round(beta*1000),rep])
                            row=calibration_rep(seed,G,P,beta,sd,empirical["prevalence"],empirical["repository_size_cv"],mode);row["replicate"]=rep;calibration.append(row)
                        print(f"calibration: G={G} P={P} beta={beta} sd={sd} mode={mode}",flush=True)
                pd.DataFrame(calibration).to_csv(args.output/"calibration_power_replicates.csv",index=False)
    r=pd.DataFrame(ranking);c=pd.DataFrame(calibration)
    summarize_power(r,"ranking").to_csv(args.output/"ranking_power_summary.csv",index=False)
    summarize_power(c,"calibration").to_csv(args.output/"calibration_power_summary.csv",index=False)
    return {"ranking_replicates":len(r),"calibration_replicates":len(c),"elapsed_seconds":time.monotonic()-start}


def kappa_from_counts(counts):
    counts=np.asarray(counts,float);n=counts.sum(axis=-1);p=np.divide(counts,n[...,None],out=np.zeros_like(counts),where=n[...,None]>0)
    po=p[...,0]+p[...,3];pa=p[...,2]+p[...,3];pb=p[...,1]+p[...,3];pe=pa*pb+(1-pa)*(1-pb)
    return np.divide(po-pe,1-pe,out=np.full_like(po,np.nan),where=(1-pe)>1e-12)


def kappa(args):
    rows=[];start=time.monotonic();G=20;sen=.90;spe=.98;concentration=8.
    for n in args.kappa_sizes:
        for prevalence in [.05,.20,.50]:
            # Joint binary ratings under conditional independence given truth.
            joint=np.array([(1-prevalence)*spe**2+prevalence*(1-sen)**2,(1-prevalence)*spe*(1-spe)+prevalence*(1-sen)*sen,(1-prevalence)*(1-spe)*spe+prevalence*sen*(1-sen),(1-prevalence)*(1-spe)**2+prevalence*sen**2])
            true=float(kappa_from_counts(joint))
            for rep in range(args.simulations):
                rng=np.random.default_rng(np.random.SeedSequence([SEED,3,n,int(prevalence*100),rep]));group=np.arange(n)%G
                cluster_p=rng.beta(prevalence*concentration,(1-prevalence)*concentration,G)
                truth=rng.random(n)<cluster_p[group]
                a=rng.random(n)<np.where(truth,sen,1-spe);b=rng.random(n)<np.where(truth,sen,1-spe)
                counts=np.zeros((G,4),int);np.add.at(counts,(group,2*a.astype(int)+b.astype(int)),1)
                point=float(kappa_from_counts(counts.sum(axis=0)))
                # Retain ordinary percentile intervals and evaluate a studentized
                # cluster bootstrap as an explicit sensitivity, never hide poor coverage.
                selected=rng.integers(0,G,size=(args.kappa_bootstrap,G))
                sampled=counts[selected];total=sampled.sum(axis=1)
                boot=kappa_from_counts(total);valid=boot[np.isfinite(boot)]
                plo,phi=np.quantile(valid,[.025,.975]) if len(valid) else [np.nan,np.nan]
                jack=kappa_from_counts(counts.sum(axis=0)-counts)
                se=np.sqrt((G-1)/G*np.sum((jack-np.mean(jack))**2))
                boot_jack=kappa_from_counts(total[:,None,:]-sampled)
                boot_se=np.sqrt((G-1)/G*np.sum((boot_jack-np.mean(boot_jack,axis=1)[:,None])**2,axis=1))
                student=np.divide(boot-point,boot_se,out=np.full_like(boot,np.nan),where=boot_se>1e-12)
                student=student[np.isfinite(student)]
                qlo,qhi=np.quantile(student,[.025,.975]) if len(student) else [np.nan,np.nan]
                valid_ci=bool(np.isfinite([point,se,qlo,qhi]).all() and se>0 and len(student)>=.9*args.kappa_bootstrap)
                low=max(-1.,point-qhi*se) if valid_ci else np.nan
                high=min(1.,point-qlo*se) if valid_ci else np.nan
                rows.append({"sample_size":n,"repositories":G,"latent_acceptance_prevalence":prevalence,"rater_sensitivity_assumed":sen,"rater_specificity_assumed":spe,"cluster_beta_concentration":concentration,"population_kappa_assumed_dgp":true,"replicate":rep,"kappa":point,"ci_method":"studentized_repository_bootstrap","ci_valid":valid_ci,"ci_low":low,"ci_high":high,"ci_halfwidth":(high-low)/2,"covers_population_kappa":low<=true<=high,"halfwidth_at_most_010":(high-low)/2<=.10,"bootstrap_valid":len(student),"percentile_ci_low":plo,"percentile_ci_high":phi,"percentile_ci_halfwidth":(phi-plo)/2,"percentile_covers":plo<=true<=phi})
            print(f"kappa n={n} prevalence={prevalence}",flush=True)
    df=pd.DataFrame(rows);df.to_csv(args.output/"kappa_replicates.csv",index=False);summary=[]
    for key,d in df.groupby(["sample_size","latent_acceptance_prevalence"]):
        m=len(d);success=int(d.halfwidth_at_most_010.sum());lo,hi=wilson(success,m)
        cov=int(d.covers_population_kappa.sum());clo,chi=wilson(cov,m)
        summary.append({"sample_size":key[0],"latent_acceptance_prevalence":key[1],"repositories":G,"simulations":m,"valid_ci_simulations":int(d.ci_valid.sum()),"ci_failure_fraction":float((~d.ci_valid).mean()),"population_kappa_assumed_dgp":float(d.population_kappa_assumed_dgp.iloc[0]),"mean_kappa":float(d.kappa.mean()),"ci_method":"studentized_repository_bootstrap","median_ci_halfwidth":float(d.ci_halfwidth.median()),"p90_ci_halfwidth":float(d.ci_halfwidth.quantile(.9)),"probability_halfwidth_at_most_010":success/m,"precision_probability_mc_low":lo,"precision_probability_mc_high":hi,"coverage":float(d.covers_population_kappa.mean()),"coverage_mc_low":clo,"coverage_mc_high":chi,"coverage_warning":bool(chi<.95),"percentile_median_halfwidth":float(d.percentile_ci_halfwidth.median()),"percentile_coverage":float(d.percentile_covers.mean())})
    pd.DataFrame(summary).to_csv(args.output/"kappa_summary.csv",index=False)
    return {"kappa_replicates":len(df),"elapsed_seconds":time.monotonic()-start}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT/"inputs/blinded_package")
    parser.add_argument("--manifest",type=Path,default=ROOT/"inputs/source_sha256.json")
    parser.add_argument("--output",type=Path,default=ROOT/"results/task_b_power")
    parser.add_argument("--mode",choices=["power","kappa","all","check"],default="all")
    parser.add_argument("--simulations",type=int,default=1000)
    parser.add_argument("--repositories",type=int,nargs="+",default=[7,10,15,20])
    parser.add_argument("--positives",type=int,nargs="+",default=[50,100,200])
    parser.add_argument("--cluster-sd",type=float,nargs="+",default=[0.,.4])
    parser.add_argument("--auc-gains",type=float,nargs="+",default=[0.,.02,.05])
    parser.add_argument("--calibration-betas",type=float,nargs="+",default=[0.,.4,1.])
    parser.add_argument("--calibration-modes",nargs="+",choices=["unmodelled_repository_intercept","oracle_repository_intercept"],default=["unmodelled_repository_intercept"])
    parser.add_argument("--kappa-sizes",type=int,nargs="+",default=[200,400,800,1200])
    parser.add_argument("--kappa-bootstrap",type=int,default=999)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    verify_inputs(args.source,args.manifest);empirical=empirical_inputs(args.source)
    write_json(args.output/"empirical_design_inputs.json",empirical);numerical_checks(args.output)
    result={"status":"RUN: conditional SIMULATION PLANNING, not empirical CKU confirmation","analysis_class":empirical["analysis_class"],"seed":SEED,"command":sys.argv,"python":platform.python_version(),"versions":{x.__name__:x.__version__ for x in [np,pd,scipy,sklearn,statsmodels]},"input_manifest_sha256":sha(args.manifest),"script_sha256":sha(__file__),"arguments":{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},"inference":"Paired delete-one-repository jackknife t(G-1) for AUC/AP. CR1 t(G-1) for calibration slope. Studentized repository bootstrap for kappa, with percentile sensitivity retained. Fixed scores, not full training-pipeline simulations.","limitations":["Simulated future design; not confirmatory observations.","Only listed DGPs, cluster sizes, score correlations and error mechanisms are assessed.","Two ranking endpoints are not multiplicity adjusted in power tables; these are marginal power upper bounds for a multiple-endpoint claim.","The approximate specificity gate uses individual 95% intervals, not the registered Holm/TOST family. It is not exact power for the preregistered compound claim.","Actual analysis-resistance measurements, applicability and label ascertainment remain unknown.","Resistance has assumed within-repository correlation 0.2. The default p0 omits the repository intercept; the optional oracle mode includes it. Exact residualization is still a favorable assumption.","In the omitted-intercept mode, true_calibration_slope is the finite-panel projection and need not equal zero in every null replicate; the population DGP has beta=0 and independent repository effects/resistance means.","No study sample-size guarantee follows from these conditional simulations."]}
    if args.mode in {"power","all"}:result["power"]=power(args,empirical)
    if args.mode in {"kappa","all"}:result["kappa"]=kappa(args)
    write_json(args.output/f"run_manifest_{args.mode}.json",result)
    print(json.dumps({"mode":args.mode,"status":result["status"],"output":str(args.output)},indent=2),flush=True)


if __name__=="__main__": main()
