"""Build manuscript exhibits from the executed revision result tables."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

REPO = Path(__file__).resolve().parents[1]
R = REPO / 'revision/results'
OUT = REPO / 'revision/figures'
OUT.mkdir(parents=True, exist_ok=True)
P = json.loads((R/'prediction_summary.json').read_text())
S = json.loads((R/'supporting_summary.json').read_text())
M = pd.read_csv(R/'prediction_metrics.csv').set_index('model')
CI = pd.read_csv(R/'prediction_metric_intervals.csv')
D = pd.read_csv(R/'prediction_primary_paired_intervals.csv')
T = pd.read_csv(R/'prediction_primary_paired_tests.csv').set_index('metric')
B = pd.read_csv(R/'prediction_opacity_bands.csv')
BI = pd.read_csv(R/'prediction_opacity_band_intervals.csv')
E = pd.read_csv(R/'supporting_intervention_effects.csv')
NAMES = {
 'frozen_size':'Size bundle', 'frozen_history':'History bundle',
 'frozen_history_conventional':'History + conventional',
 'frozen_history_composite':'History + composite',
 'frozen_gbt_history_conventional':'GBT + conventional',
 'constant_training_prevalence':'Training-prevalence constant',
 'constant_holdout_prevalence':'Holdout-prevalence oracle',
 'lr_size':'LR: size bundle','lr_history':'LR: history bundle',
 'lr_history_conventional':'LR: history + conventional',
 'lr_history_composite':'LR: history + composite',
 'lr_history_all_components':'LR: history + four components',
 'lr_compression_only':'LR: compression alone',
 'lr_history_compression':'LR: history + compression',
 'lr_history_entropy':'LR: history + entropy',
 'lr_history_conventional_compression':'LR: conventional + compression',
 'lr_history_conventional_entropy':'LR: conventional + entropy',
 'lr_history_conventional_composite':'LR: conventional + composite',
 'lr_history_logage_conventional':'LR: log-age + conventional',
 'lr_history_logage_all_components':'LR: log-age + four components',
 'gbt_history_conventional':'GBT: conventional',
 'gbt_history_composite':'GBT: composite',
 'gbt_history_all_components':'GBT: four components',
}
constant_names=[x for x in M.index if x.startswith('constant')]
print('Constants:',constant_names)
for x in constant_names:
 if 'train' in x:NAMES[x]='Training-prevalence constant'
 else:NAMES[x]='Holdout-prevalence oracle'

def fmt(x,d=4):
 if x is None or pd.isna(x):return 'Not estimable'
 return f'{float(x):.{d}f}'.replace('-','−')

def metric_ci(model, metric, d=4):
 z=CI[(CI.model==model)&(CI.metric==metric)]
 if z.empty:return fmt(M.loc[model,metric],d)
 z=z.iloc[0]
 return f'{fmt(z.estimate,d)}\n[{fmt(z.ci_low,d)}, {fmt(z.ci_high,d)}]'

tables={}
tables['TABLE_1']={
 'caption':'Table 1. Observation counts and event prevalence in the released panels.',
 'headers':['Split','Repositories / snapshots','File–snapshot rows','Positive rows','Prevalence','Distinct files / positive files'],
 'rows':[[label,f"{z['n_repositories']} / {z['n_snapshots']}",f"{z['n_rows']:,}",str(z['n_positives']),f"{100*z['prevalence']:.4f}%",f"{z['n_unique_files']:,} / {z['n_unique_positive_files']:,}"] for label,z in [('Training',P['training']),('Holdout',P['holdout'])]],
 'note':'A positive row is a file at a snapshot linked to a retained later advisory event. Distinct file identity is repository plus path. Counts by repository are in Supplement S1. Source: prediction_repository_counts.csv and prediction_summary.json.',
 'widths':[.75,.95,1.05,.75,.9,1.6]}

orig=['frozen_size','frozen_history','frozen_history_conventional','frozen_history_composite','frozen_gbt_history_conventional']+constant_names
tables['TABLE_2']={
 'caption':'Table 2. Released holdout performance and constant-predictor benchmarks.',
 'panels':[
 {'label':'A. Discrimination and Brier score','headers':['Model','ROC AUC (95% interval)','AP (95% interval)','Brier score (95% interval)'],
  'rows':[[NAMES[x],metric_ci(x,'roc_auc'),metric_ci(x,'average_precision'),metric_ci(x,'brier_score',6)] for x in orig],
  'widths':[1.65,1.42,1.42,1.51]},
 {'label':'B. Probability scoring and calibration','headers':['Model','Log loss (95% interval)','ECE (95% interval)','Brier skill vs holdout oracle'],
  'rows':[[NAMES[x],metric_ci(x,'log_loss',5),metric_ci(x,'ece10',5),f"{100*M.loc[x,'brier_skill_oracle']:.2f}%"] for x in orig],
  'widths':[1.65,1.65,1.65,1.05]}],
 'note':'Intervals use 2,000 repository-bootstrap resamples, conditional on the fitted predictions and recorded labels; seven repositories limit precision. AP = average precision; ECE = ten approximately equal-frequency score-rank bins. The holdout-prevalence constant uses evaluation labels and is a retrospective oracle. Oracle prevalence is re-estimated within each resample; actual model predictions and the training-prevalence constant remain fixed. Constant ranks are tied; no top-k interpretation is assigned to their arbitrary order. Source: prediction_metrics.csv and prediction_metric_intervals.csv.'}

metrics=[('roc_auc','ROC AUC',4),('average_precision','Average precision',4),('brier_score','Brier score',6),('log_loss','Log loss',6),('ece10','ECE',6),('recall_at_10','Recall@10',3),('recall_at_100','Recall@100',3),('recall_at_500','Recall@500',3)]
rows=[]
for k,label,d in metrics:
 v=D[(D.scheme=='repository')&(D.metric==k)].iloc[0]
 linked=D[(D.scheme!='repository')&(D.metric==k)].iloc[0]
 rows.append([label,fmt(v.estimate,d),f'[{fmt(v.ci_low,d)}, {fmt(v.ci_high,d)}]',f'[{fmt(linked.ci_low,d)}, {fmt(linked.ci_high,d)}]',fmt(T.loc[k,'p_repository_swap']),fmt(T.loc[k,'p_holm_8_endpoints'])])
tables['TABLE_3']={'caption':'Table 3. Paired differences for the released composite minus conventional model.','headers':['Endpoint','Difference','Repository 95% interval','File/advisory 95% interval','Swap p','Holm p'],'rows':rows,'widths':[1.05,.65,1.55,1.55,.65,.65],
 'note':'The models use identical evaluated observations. Positive discrimination/recall differences and negative scoring-rule differences favor the composite. Score-swap enumeration uses all 128 repository assignments and assumes exchangeability under the comparison null; Holm adjustment covers the eight listed endpoints. These are exploratory, conditional analyses. Source: prediction_primary_paired_intervals.csv and prediction_primary_paired_tests.csv.'}

new=[x for x in M.index if str(M.loc[x,'origin']) not in ['frozen','constant'] and x not in constant_names]
tables['TABLE_4']={'caption':'Table 4. Post-review comparisons with matched model settings.','headers':['Specification','ROC AUC (95% interval)','AP (95% interval)'],
 'rows':[[NAMES.get(x,x),metric_ci(x,'roc_auc'),metric_ci(x,'average_precision')] for x in new],
 'widths':[2.7,1.9,1.9],
 'note':'All logistic refits use L2 regularization and tolerance 10⁻⁸. Released scores in Table 2 used tolerance 10⁻⁴ and remain a separate reproduction target. GBT settings are matched across feature bundles. Every model uses the same original split unless a sensitivity is explicitly identified. The complete feature manifest, scoring metrics and eighteen adjusted discrimination tests appear in Supplement S3. Source: prediction_model_specifications.json, prediction_metrics.csv and prediction_metric_intervals.csv.'}

bandtype=[x for x in B.analysis.unique() if x!='training_quartiles'][0]
bb=B[(B.analysis==bandtype)&B.model.isin(['frozen_history_conventional','frozen_history_composite'])].copy()
band_order=['low_Q1_Q4','middle_Q5_Q6','high_Q7_Q10']
band_labels={'low_Q1_Q4':'Low','middle_Q5_Q6':'Middle','high_Q7_Q10':'High'}
bb['band_order']=bb.subset.map({k:i for i,k in enumerate(band_order)})
bb=bb.sort_values(['model','band_order'])
print('Legacy bands',bandtype,bb.subset.unique())
tables['TABLE_5']={'caption':'Table 5. All-observation calibration and discrimination in the historical opacity bands.','headers':['Model / band','Rows / positives','Mean prediction','Observed prevalence','Prediction / prevalence','ROC AUC'],
 'rows':[[NAMES[r.model]+' / '+band_labels[r.subset],f'{r.n:,} / {r.positives}',f'{100*r.mean_score:.3f}%',f'{100*r.prevalence:.3f}%',fmt(r.score_prevalence_ratio,2),fmt(r.roc_auc,4)] for r in bb.itertuples()],
 'widths':[1.7,.9,1.0,1.0,1.0,.5],
 'note':'Low = holdout opacity deciles 1–4; middle = deciles 5–6; high = deciles 7–10. All positive and negative observations are included. A ratio above one indicates mean overprediction relative to the recorded outcome rate. These post hoc groups do not identify a causal opacity effect. Band intervals and training-defined quartiles are in Supplement S3. Source: prediction_opacity_bands.csv.'}

ee=E[(E.model=='baseline_plus_composite')&(E.horizon_days==1825)&(E.subset=='all_pairs')].set_index('metric')
z=S['intervention']['structural_did']
scored=pd.read_csv(R/'supporting_intervention_anchors_h1825.csv')
print('Anchor columns',list(scored.columns))
try:
 omega_pre=scored[(scored.role=='intervention')&(scored.period=='pre')].composite_score.mean()
except Exception:omega_pre=np.nan
erows=[['Composite ω',fmt(omega_pre,5),fmt(z['mean_did'],6),f"[{fmt(z['bootstrap_ci_low'],6)}, {fmt(z['bootstrap_ci_high'],6)}]",f"{100*z['mean_did']/omega_pre:.3f}%" if np.isfinite(omega_pre) else 'See source',fmt(z['sign_flip_two_sided_p'],3)]]
for k,label in [('absolute_error','Absolute error'),('brier','Brier score'),('log_loss','Binary log loss'),('underprediction_loss','Positive residual contribution'),('positive_log_loss','Positive log-loss contribution')]:
 if k not in ee.index:
  print('Missing intervention metric',k);continue
 v=ee.loc[k]
 erows.append([label,fmt(v.treated_pre_mean,5),fmt(v.mean_did,6),f'[{fmt(v.bootstrap_ci_low,6)}, {fmt(v.bootstrap_ci_high,6)}]',f'{v.effect_percent_of_treated_pre:.3f}%',fmt(v.sign_flip_two_sided_p,3)])
tables['TABLE_6']={'caption':'Table 6. Matched parent/commit contrasts for the composite model under the original 1,825-day label.','headers':['Endpoint','Treated pre mean','Pair-average contrast','Repository bootstrap 95% interval','Relative to pre mean','Sign-flip p'],'rows':erows,'widths':[1.3,.85,.85,1.6,1.0,.5],
 'note':'All loss contrasts average thirty pairs. Positive-only contributions equal zero for negative roles; they are not means over only eighteen positive pairs. Four repository blocks yield sixteen sign patterns. Bootstrap precision is unreliable with so few blocks, and some five-year windows are calendar-incomplete. The 730-day and complete-calendar-window sensitivities are in Supplement S5. No causal effect is identified. Source: supporting_intervention_effects.csv and supporting_summary.json.'}

(REPO/'revision/results/manuscript_tables.json').write_text(json.dumps(tables,ensure_ascii=False,indent=2))

# Figure settings: vector and 300-dpi exports share identical source data.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':10,'axes.labelsize':9,'savefig.bbox':'tight','axes.grid':False})
blue='#28506B'; orange='#B66A36'; gray='#68737B'; pale='#EAF0F4'
figures={}
def save(fig,key,stem,caption,sources):
 fig.savefig(OUT/(stem+'.png'),dpi=300)
 fig.savefig(OUT/(stem+'.pdf'))
 fig.savefig(OUT/(stem+'.svg'))
 plt.close(fig)
 figures[key]={'file':'revision/figures/'+stem+'.png','stem':stem,'caption':caption,'sources':sources}

fig,ax=plt.subplots(figsize=(6.55,4.0));ax.axis('off');ax.set(xlim=(0,10.6),ylim=(0,7))
boxes=[(.2,5.4,4.35,1.3,'Training panel\n9 repositories; 10,538 rows\n189 positive rows'),(5.2,5.4,4.55,1.3,'External holdout\n7 repositories; 9,263 rows\n50 positive rows'),(.2,3.55,4.35,1.05,'Released pipelines + matched refits\nTransformations fit on training data'),(5.2,3.55,4.55,1.05,'Frozen and new holdout scores\nPaired comparisons and diagnostics'),(.2,.8,4.35,1.5,'Matched parent/commit scores\n30 pairs in 4 holdout repositories\nSame pipelines; different anchors'),(5.2,.8,4.55,1.5,'Source measurement reconstruction\n16 commits; 9,263 observations\nSeparate reproducibility check')]
for x,y,w,h,t in boxes:
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.06,rounding_size=0.08',ec=blue,fc=pale,lw=.8));ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=7.3)
for a,b in [((2.35,5.35),(2.35,4.65)),((7.45,5.35),(7.45,4.65)),((4.6,4.05),(5.15,4.05)),((2.35,3.5),(2.35,2.4))]:
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=10,color=gray,lw=1))
ax.plot([9.85,10.25,10.25],[6.05,6.05,1.55],color=gray,lw=1)
ax.add_patch(FancyArrowPatch((10.25,1.55),(9.83,1.55),arrowstyle='-|>',mutation_scale=10,color=gray,lw=1))
ax.text(5.2,.12,'Shared observations and training prevent treating these branches\nas independent confirmations.',ha='center',fontsize=7.3)
save(fig,'FIGURE_1','figure_1_design','Figure 1. Units and dependencies in the reanalysis. Arrows indicate data or model reuse. The measurement reconstruction checks source metrics; it supplies no new security outcomes. The matched-change branch shares the training panel and several holdout repositories and events. Counts refer to file–snapshot observations unless otherwise stated.',['prediction_summary.json','supporting_summary.json','measurement_summary.json'])

fig,axs=plt.subplots(2,2,figsize=(6.55,4.2));fig.subplots_adjust(hspace=.75,wspace=.42)
plotdata=[]
for ax,(k,label,scale) in zip(axs.flat,[('roc_auc','ROC AUC difference',1),('average_precision','AP difference',1),('brier_score','Brier difference (×10⁻⁴)',10000),('log_loss','Log-loss difference (×10⁻⁴)',10000)]):
 for j,(scheme,lab,col) in enumerate([('repository','Repository',blue),('file_advisory_components','File/advisory',orange)]):
  v=D[(D.scheme==scheme)&(D.metric==k)].iloc[0]
  point=float(v.estimate)*scale;lo=float(v.ci_low)*scale;hi=float(v.ci_high)*scale
  ax.errorbar(point,j,xerr=[[point-lo],[hi-point]],fmt='o',color=col,capsize=3,ms=4,lw=1.3)
  plotdata.append({'metric':k,'scheme':scheme,'estimate':v.estimate,'ci_low':v.ci_low,'ci_high':v.ci_high,'plot_scale':scale})
 ax.axvline(0,color=gray,lw=.8,ls='--');ax.set_yticks([0,1],['Repository','File/advisory']);ax.set_ylim(-.6,1.6);ax.invert_yaxis();ax.set_xlabel(label);ax.tick_params(labelsize=8);ax.spines['left'].set_visible(False)
save(fig,'FIGURE_2','figure_2_paired_contrasts','Figure 2. Paired composite-minus-conventional differences and 95% percentile bootstrap intervals under two dependence assumptions. Both scores use each resampled observation. Positive AUC/AP differences favor the composite; negative Brier/log-loss differences favor it. Intervals condition on fitted models and recorded labels. The seven-repository resampling distribution gives especially imprecise AP differences.',['prediction_primary_paired_intervals.csv'])
pd.DataFrame(plotdata).to_csv(OUT/'figure_2_data.csv',index=False)

fig,axs=plt.subplots(1,2,figsize=(6.55,3.05));fig.subplots_adjust(wspace=.38)
for model,col,lab in [('frozen_history_conventional',gray,'Conventional'),('frozen_history_composite',blue,'Composite')]:
 zz=B[(B.analysis==bandtype)&(B.model==model)].set_index('subset').loc[band_order]
 x=np.arange(len(zz));offset=-.05 if model.endswith('conventional') else .05
 axs[0].plot(x,100*zz.mean_score,marker='o',color=col,label=lab,lw=1.3,ms=4)
 for xi,(band,row) in enumerate(zz.iterrows()):
  ic=BI[(BI.analysis==bandtype)&(BI.band==band)&(BI.model==model)&(BI.metric=='score_prevalence_ratio')]
  if len(ic):
   v=ic.iloc[0];est=row.score_prevalence_ratio
   axs[1].errorbar(xi+offset,est,yerr=[[max(0,est-v.ci_low)],[max(0,v.ci_high-est)]],fmt='o',color=col,capsize=2,ms=4,lw=.9)
axs[0].plot(x,100*zz.prevalence,marker='s',color=orange,label='Observed',lw=1.3,ms=4)
labels=['Low\n34 positives','Middle\n7 positives','High\n9 positives']
for ax in axs:ax.set_xticks(x,labels);ax.set_xlabel('Holdout opacity band');ax.tick_params(labelsize=8)
axs[0].set_ylabel('Mean probability / prevalence (%)');axs[0].set_ylim(bottom=0);axs[0].legend(frameon=False,fontsize=7.5)
axs[1].axhline(1,color=gray,ls='--',lw=.8);axs[1].set_ylabel('Prediction / prevalence');axs[1].set_ylim(bottom=0)
save(fig,'FIGURE_3','figure_3_all_observation_calibration','Figure 3. All-observation assessment of the historical opacity bands. Left: mean predictions and observed event prevalence; all three groups are overpredicted on average by both models. Right: prediction/prevalence ratios with file/advisory-component bootstrap 95% intervals, conditional on each post hoc band. Positive counts are shown under the band labels. This differs from conditioning the analysis on eventual positives.',['prediction_opacity_bands.csv','prediction_opacity_band_intervals.csv'])
bb.to_csv(OUT/'figure_3_data.csv',index=False)

repoeffects=pd.read_csv(R/'supporting_intervention_repository_effects.csv')
print('Repo effects columns',','.join(repoeffects.columns))
fig,axs=plt.subplots(1,2,figsize=(6.55,3.1));fig.subplots_adjust(wspace=.55)
# Plot original pair data directly, keeping repository composition visible.
pair=pd.read_csv(REPO/'data/results/e26_external_intervention_securityfile_enriched__focused4_h1825_v1/pair_did.csv')
repos=list(pair.repo.unique());short={x:x.split('-')[-1] for x in repos}
for ax,column,title,scale in [(axs[0],'did_composite_score','Composite change contrast (×10⁻³)',1000),(axs[1],'did_absolute_error','Absolute-error contrast (×10⁻³)',1000)]:
 for i,repo in enumerate(repos):
  vals=pair.loc[pair.repo==repo,column].to_numpy()*scale
  jit=np.linspace(-.11,.11,len(vals))
  ax.scatter(vals,i+jit,s=12,alpha=.55,color=blue,zorder=3)
  ax.plot(np.mean(vals),i,'D',color=orange,ms=4,zorder=4)
 ax.axvline(0,color=gray,ls='--',lw=.8);ax.set_yticks(np.arange(len(repos)),[f'{short[x]} (n={sum(pair.repo==x)})' for x in repos]);ax.invert_yaxis();ax.set_xlabel(title);ax.tick_params(labelsize=8);ax.spines['left'].set_visible(False)
save(fig,'FIGURE_4','figure_4_matched_change_distribution','Figure 4. Pair-level treated-minus-control changes in composite opacity and absolute error under the original five-year label. Blue points are matched pairs; orange diamonds are repository means. The display shows the four-cluster composition rather than implying precise population inference. Parent/commit labels are unchanged, some five-year windows are incomplete, and selection is not randomized.',['e26/pair_did.csv','supporting_intervention_observation_window_audit.csv'])
pair[['repo','intervention_id','did_composite_score','did_absolute_error']].to_csv(OUT/'figure_4_data.csv',index=False)

corpus=pd.read_csv(REPO/'data/results/e02_corpus/corpus_opacity.csv')
print('Corpus cols',','.join(corpus.columns))
fig,axs=plt.subplots(1,2,figsize=(6.55,3.35));fig.subplots_adjust(wspace=.45,bottom=.18)
namecol='name' if 'name' in corpus else 'repo'
corpus=corpus.sort_values('composite_score')
axs[0].barh(np.arange(len(corpus)),corpus.composite_score,color=blue,height=.65)
axs[0].set_yticks(np.arange(len(corpus)),corpus[namecol]);axs[0].tick_params(labelsize=6.9);axs[0].set_xlabel('Repository composite score (unitless)')
axs[1].scatter(corpus.ci_lzma,corpus.ci_zstd,color=blue,s=20)
lo=min(corpus.ci_lzma.min(),corpus.ci_zstd.min());hi=max(corpus.ci_lzma.max(),corpus.ci_zstd.max())
axs[1].plot([lo,hi],[lo,hi],ls='--',color=gray,lw=.8);axs[1].set_xlabel('LZMA compressed/raw byte ratio');axs[1].set_ylabel('zstd compressed/raw byte ratio');axs[1].text(.03,.94,'n = 15 repositories\nSpearman ρ = 1.000\nAbsolute values differ',transform=axs[1].transAxes,va='top',fontsize=8)
save(fig,'FIGURE_S1','figure_s1_repository_measurements','Figure S1. Regenerated source for the former manuscript Figure 3. Left: the fifteen released repository composite scores. Right: LZMA and zstd compression ratios, with identity line. Perfect rank agreement does not imply equality of values or validate the proposed uncertainty construct. Every plotted value comes from the released e02 corpus_opacity.csv; no figure is reconstructed from visual estimates.',['e02_corpus/corpus_opacity.csv'])
corpus.to_csv(OUT/'figure_s1_data.csv',index=False)

measurement=pd.read_csv(R/'measurement_file_compressor_metrics.csv')
print('Measurement columns',','.join(measurement.columns))
fig,axs=plt.subplots(1,2,figsize=(6.55,3.5));fig.subplots_adjust(wspace=.4,bottom=.30)
gz=next(k for k in ['ci_gzip_recomputed','ci_gzip_new','ci_gzip'] if k in measurement)
lz=next(k for k in ['ci_lzma_recomputed','ci_lzma_new','ci_lzma'] if k in measurement)
zs=next(k for k in ['ci_zstd_recomputed','ci_zstd_new','ci_zstd'] if k in measurement)
h0=axs[0].hexbin(measurement[gz],measurement[lz],gridsize=38,mincnt=1,cmap='Blues',bins='log');axs[0].set_xlabel('gzip compressed/raw byte ratio');axs[0].set_ylabel('LZMA compressed/raw byte ratio')
h1=axs[1].hexbin(measurement[lz],measurement[zs],gridsize=38,mincnt=1,cmap='Blues',bins='log');axs[1].set_xlabel('LZMA compressed/raw byte ratio');axs[1].set_ylabel('zstd compressed/raw byte ratio')
for ax in axs:ax.set_xlim(left=0);ax.set_ylim(bottom=0)
from matplotlib.colors import LogNorm
norm=LogNorm(vmin=1,vmax=max(h0.get_array().max(),h1.get_array().max()))
h0.set_norm(norm);h1.set_norm(norm)
cax=fig.add_axes([.28,.07,.45,.025]);cb=fig.colorbar(h0,cax=cax,orientation='horizontal');cb.set_label('Observations per hexagon (log scale)',fontsize=8)
save(fig,'FIGURE_S2','figure_s2_file_compressors','Figure S2. Recomputed file-level compression ratios for all 9,263 held-out observations. Hexagonal shading shows observation density on a logarithmic count scale. The full source-level results and counts by size and repository are supplied. Ratios above one are possible because of compression overhead; this plot does not test the validity of opacity as an uncertainty measure.',['measurement_file_compressor_metrics.csv','measurement_file_compressor_agreement.csv'])

(REPO/'revision/results/manuscript_figures.json').write_text(json.dumps(figures,ensure_ascii=False,indent=2))
print('Prepared',len(tables),'main tables and',len(figures),'figures')
