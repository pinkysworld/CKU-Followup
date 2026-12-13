"""Explicit semantic bindings for the v2 consistency ledger.
No fuzzy number matching: every checked value selects a named source field.
"""
from pathlib import Path
import json, math, re
import numpy as np
import pandas as pd

M='Manuscript_Revised_Anonymous';S='Supplementary_Methods_and_Results';R='Response_to_Reviewers'

def bind_all(root,src,rows,occmap,docs):
 from task_d_audit import tolerance, csvwrite
 res=src/'repository/revision/results'; cache={}
 def data(file):
  if file not in cache:cache[file]=pd.read_csv(res/file)
  return cache[file]
 def jf(file,pointer,scale=1):
  z=json.loads((res/file).read_text())
  for k in pointer.split('/'):
   if k:z=z[int(k)] if isinstance(z,list) else z[k]
  return [float(z)*scale,'repository/revision/results/'+file,pointer,'' if scale==1 else f'multiply by {scale}']
 def cf(file,selection,col,scale=1):
  d=data(file);hit=d
  for k,v in selection.items():hit=hit[hit[k].astype(str)==str(v)]
  if len(hit)!=1:raise RuntimeError((file,selection,col,len(hit)))
  return [float(hit.iloc[0][col])*scale,'repository/revision/results/'+file,','.join(f'{k}={v}' for k,v in selection.items())+'; column='+col,'' if scale==1 else f'multiply by {scale}']
 def derived(value,files,formula):return [float(value),files,formula,'derived arithmetic, recomputed by audit']
 def fixed(value,file,locator):return [float(value),file,locator,'declared setting or mathematical identity; not an empirical finding']
 def bind(doc,loc,expected,indices=None,note=''):
  rr=sorted([r for r in rows if r['document']==doc and r['location']==loc],key=lambda r:r['token_index'])
  if indices is not None:rr=[r for r in rr if r['token_index'] in indices]
  if len(rr)!=len(expected):raise RuntimeError((doc,loc,len(rr),len(expected),[(r['token_index'],r['value_in_text']) for r in rr]))
  for r,z in zip(rr,expected):
   ok=abs(r['numeric_value']-z[0])<=tolerance(r['value_in_text'])
   r.update(category='explicit_source_field_comparison',value_in_file=z[0],file_path=z[1],source_locator=z[2],transformation=z[3],match='yes' if ok else 'no',status='VERIFIED' if ok else 'MISMATCH',note=note)
 def set_status(doc,loc,status,note,indices=None):
  for r in rows:
   if r['document']==doc and r['location']==loc and (indices is None or r['token_index'] in indices):r.update(status=status,match='not applicable',note=note)
 def cell(doc,t,r,c,ex):bind(doc,f'T{t:02d}.R{r:03d}.C{c:02d}',ex)
 def metric(model,metric):return cf('prediction_metrics.csv',{'model':model},metric)
 def ci(model,metric):return [cf('prediction_metric_intervals.csv',{'model':model,'metric':metric},c) for c in ('ci_low','ci_high')]
 def paired(scheme,metric,col):return cf('prediction_primary_paired_intervals.csv',{'scheme':scheme,'metric':metric},col)
 def pval(metric,col):return cf('prediction_primary_paired_tests.csv',{'metric':metric},col)
 def effect(horizon,metric,col):return cf('supporting_intervention_effects.csv',{'horizon_days':horizon,'model':'baseline_plus_composite','subset':'all_pairs','metric':metric},col)
 # Main tables, read directly from the authoritative Word XML.
 counts=data('prediction_repository_counts.csv')
 for ri,split in enumerate(['training','holdout'],2):
  c=counts[counts.split==split]
  def agg(value,formula):return derived(value,'repository/revision/results/prediction_repository_counts.csv',f'split={split}; '+formula)
  ex=[[agg(len(c),'row count'),agg(c.n_snapshots.sum(),'sum(n_snapshots)')],[agg(c.n_rows.sum(),'sum(n_rows)')],[agg(c.n_positive_rows.sum(),'sum(n_positive_rows)')],[agg(100*c.n_positive_rows.sum()/c.n_rows.sum(),'100*sum(n_positive_rows)/sum(n_rows)')],[agg(c.n_unique_files.sum(),'sum(n_unique_files)'),agg(c.n_positive_unique_files.sum(),'sum(n_positive_unique_files)')]]
  for ci_,ee in enumerate(ex,2):cell(M,1,ri,ci_,ee)
 original=['frozen_size','frozen_history','frozen_history_conventional','frozen_history_composite','frozen_gbt_history_conventional','constant_training_prevalence','constant_holdout_prevalence_oracle']
 for ti,endpoints in [(2,['roc_auc','average_precision','brier_score']),(3,['log_loss','ece10'])]:
  for ri,model in enumerate(original,2):
   for ci_,ep in enumerate(endpoints,2):cell(M,ti,ri,ci_,[metric(model,ep)]+ci(model,ep))
   if ti==3:cell(M,ti,ri,4,[cf('prediction_metrics.csv',{'model':model},'brier_skill_oracle',100)])
 endpoints=['roc_auc','average_precision','brier_score','log_loss','ece10','recall_at_10','recall_at_100','recall_at_500']
 linked=next(x for x in data('prediction_primary_paired_intervals.csv').scheme.unique() if x!='repository')
 for ri,ep in enumerate(endpoints,2):
  ex=[[paired('repository',ep,'estimate')],[paired('repository',ep,k) for k in ['ci_low','ci_high']],[paired(linked,ep,k) for k in ['ci_low','ci_high']],[pval(ep,'p_repository_swap')],[pval(ep,'p_holm_8_endpoints')]]
  for ci_,ee in enumerate(ex,2):cell(M,4,ri,ci_,ee)
 new=['lr_size','lr_history','lr_history_conventional','lr_history_composite','lr_history_all_components','lr_compression_only','lr_history_compression','lr_history_entropy','lr_history_conventional_compression','lr_history_conventional_entropy','lr_history_conventional_composite','lr_history_logage_conventional','lr_history_logage_all_components','gbt_history_conventional','gbt_history_composite','gbt_history_all_components']
 for ri,model in enumerate(new,2):
  for ci_,ep in enumerate(['roc_auc','average_precision'],2):cell(M,5,ri,ci_,[metric(model,ep)]+ci(model,ep))
 for ri,(model,band) in enumerate([(m,b) for m in ['frozen_history_composite','frozen_history_conventional'] for b in ['low_Q1_Q4','middle_Q5_Q6','high_Q7_Q10']],2):
  def bandfield(col,scale=1):return cf('prediction_opacity_bands.csv',{'model':model,'subset':band},col,scale)
  ex=[[bandfield('n'),bandfield('positives')],[bandfield('mean_score',100)],[bandfield('prevalence',100)],[bandfield('score_prevalence_ratio')],[bandfield('roc_auc')]]
  for ci_,ee in enumerate(ex,2):cell(M,6,ri,ci_,ee)
 cov=data('supporting_intervention_pair_covariates.csv');base=cov.composite_score_intervention_pre.mean()
 struct=jf('supporting_summary.json','intervention/structural_did/mean_did')
 structex=[[derived(base,'repository/revision/results/supporting_intervention_pair_covariates.csv','mean(composite_score_intervention_pre)')],[struct],[jf('supporting_summary.json','intervention/structural_did/'+k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[derived(100*struct[0]/base,'repository/revision/results/supporting_summary.json; supporting_intervention_pair_covariates.csv','100*structural_did/mean(pre opacity)')],[jf('supporting_summary.json','intervention/structural_did/sign_flip_two_sided_p')]]
 for ci_,ee in enumerate(structex,2):cell(M,7,2,ci_,ee)
 for ri,ep in enumerate(['absolute_error','brier','log_loss','underprediction_loss','positive_log_loss'],3):
  ex=[[effect(1825,ep,'treated_pre_mean')],[effect(1825,ep,'mean_did')],[effect(1825,ep,k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[effect(1825,ep,'effect_percent_of_treated_pre')],[effect(1825,ep,'sign_flip_two_sided_p')]]
  for ci_,ee in enumerate(ex,2):cell(M,7,ri,ci_,ee)
 # Supplement numeric tables.
 for ri,z in enumerate(counts.itertuples(),2):
  for ci_,(col,scale) in enumerate([('n_rows',1),('n_positive_rows',1),('prevalence',100),('n_unique_files',1),('n_snapshots',1)],3):cell(S,1,ri,ci_,[cf('prediction_repository_counts.csv',{'split':z.split,'repo':z.repo},col,scale)])
 inv=data('supporting_experiment_inventory_e01_e26.csv')
 for ri,z in enumerate(inv.itertuples(),2):cell(S,2,ri,3,[cf('supporting_experiment_inventory_e01_e26.csv',{'experiment':z.experiment},'result_directories')])
 # S1b: the historical output directories identify exact estimands. Chronology needs commit evidence.
 names=['e20_external_replication__larger_in_corpus_to_external__audited','e20_external_replication__expanded7_no_gitea__audited_v1','e20_external_replication__expanded7_with_gitea__audited_v1']
 histories={}
 for ri,name in enumerate(names,4):
  file='repository/data/results/'+name+'/summary.json';z=json.loads((src/file).read_text());histories[name]=z
  def hf(key):
   zz=z
   for k in key.split('/'):zz=zz[k]
   return [float(zz),file,key,'']
  expected=[hf('n_holdout_repos'),hf('n_holdout_positive_files'),hf('models/baseline_history_plus_structure/roc_auc'),hf('models/baseline_plus_composite/roc_auc')]
  indices=[4,5,6,7] if ri==4 else [1,2,3,4]
  bind(S,f'T03.R{ri:03d}.C02',expected,indices)
 for ri in range(2,10):set_status(S,f'T03.R{ri:03d}.C01','UNVERIFIED_CHRONOLOGY','Dates are asserted in Table S1b but no commit objects or dated commit log is included in this archive. File timestamps and the earlier SHA manifest do not independently establish timing.')
 agreement=data('measurement_file_compressor_agreement.csv');agree=agreement[agreement.scope=='all_file_snapshot_rows']
 for ri,z in enumerate(agree.itertuples(),2):
  for ci_,col in enumerate(['n_rows','spearman_rho','mean_absolute_ratio_difference','max_absolute_ratio_difference'],2):cell(S,4,ri,ci_,[cf('measurement_file_compressor_agreement.csv',{'scope':z.scope,'algorithm_a':z.algorithm_a,'algorithm_b':z.algorithm_b},col)])
 sens=data('prediction_sensitivity.csv')
 choices=[(None,None,False),('minimum_test_LOC','20',False),('minimum_test_LOC','50',False),('minimum_test_LOC','100',False),('one_snapshot_per_file','earliest',False),('nonoverlapping_730day_snapshot_windows','earliest_greedy',False),('minimum_LOC_train_and_test_refit','50',True),('minimum_LOC_train_and_test_refit','100',True)]
 for ri,(analysis,subset,refit) in enumerate(choices,2):
  a='lr_history_conventional' if refit else 'frozen_history_conventional';b='lr_history_composite' if refit else 'frozen_history_composite'
  def ss(model,col):return metric(model,col) if analysis is None else cf('prediction_sensitivity.csv',{'analysis':analysis,'subset':subset,'model':model},col)
  ex=[ss(a,'n'),ss(a,'positives'),ss(a,'roc_auc'),ss(b,'roc_auc'),ss(a,'average_precision'),ss(b,'average_precision')]
  for ci_,ee in enumerate(ex,2):cell(S,5,ri,ci_,[ee])
 for ri,(horizon,ep) in enumerate([(h,m) for h in [730,1825] for m in ['absolute_error','brier','log_loss','positive_log_loss']],2):
  cell(S,6,ri,1,[fixed(horizon,'repository/revision/reanalyze_supporting.py','horizon_days loop')]);ex=[[effect(horizon,ep,'treated_pre_mean')],[effect(horizon,ep,'mean_did')],[effect(horizon,ep,'effect_percent_of_treated_pre')],[effect(horizon,ep,k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[effect(horizon,ep,'sign_flip_two_sided_p')]]
  for ci_,ee in enumerate(ex,3):cell(S,6,ri,ci_,ee)
 for ri,(column,key) in enumerate([('composite_score','structural_did'),('score_range','score_range_did')],2):
  bs=cov[column+'_intervention_pre'].mean();delta=jf('supporting_summary.json','intervention/'+key+'/mean_did')
  ex=[[derived(bs,'repository/revision/results/supporting_intervention_pair_covariates.csv',f'mean({column}_intervention_pre)')],[delta],[derived(100*delta[0]/bs,'repository/revision/results/supporting_summary.json; supporting_intervention_pair_covariates.csv','100*delta/pre mean')],[jf('supporting_summary.json','intervention/'+key+'/'+k) for k in ['bootstrap_ci_low','bootstrap_ci_high']],[jf('supporting_summary.json','intervention/'+key+'/sign_flip_two_sided_p')]]
  for ci_,ee in enumerate(ex,2):cell(S,7,ri,ci_,ee)
 # Explicit narrative maps follow in companion function.
 bind_narrative(root,src,rows,occmap,docs,bind,set_status,jf,cf,derived,fixed,metric,paired,pval,effect,linked)

def bind_narrative(root,src,rows,occmap,docs,bind,set_status,jf,cf,derived,fixed,metric,paired,pval,effect,linked):

 C='frozen_history_composite';V='frozen_history_conventional'
 def bm(doc,loc,mapping):
  for i,z in mapping.items():bind(doc,loc,[z],[i])
 def seq(doc,loc,expected,start=1):bm(doc,loc,{i:z for i,z in enumerate(expected,start)})
 def ps(ptr,scale=1):return jf('prediction_summary.json',ptr,scale)
 def su(ptr,scale=1):return jf('supporting_summary.json',ptr,scale)
 def ms(ptr):return jf('measurement_summary.json',ptr)
 def opt(settings,col):return cf('prediction_optimization_sensitivity.csv',{'model':'lr_history_composite','settings':settings},col)
 def band(model,subset,col,scale=1):return cf('prediction_opacity_bands.csv',{'model':model,'subset':subset},col,scale)
 def bandci(model,col):return cf('prediction_opacity_band_intervals.csv',{'model':model,'analysis':'holdout_original_decile_bands','band':'high_Q7_Q10','metric':'score_prevalence_ratio'},col)
 def abla(col):
  d=pd.read_csv(src/'repository/revision/results/prediction_ablation_contrasts.csv')
  return derived(len(d) if col=='n' else d[col].min(),'repository/revision/results/prediction_ablation_contrasts.csv','number of rows' if col=='n' else 'minimum('+col+')')
 def countfile(file,expr):
  d=pd.read_csv(src/file);v=expr(d);return derived(v,file,expr.__doc__ or 'explicit dataframe aggregation in task_d_bindings.py')
 def old(name,pointer,scale=1):
  file='repository/data/results/'+name+'/summary.json';z=json.loads((src/file).read_text())
  for k in pointer.split('/'):z=z[k]
  return [float(z)*scale,file,pointer,'' if scale==1 else f'multiply by {scale}']
 full='e20_external_replication__expanded7_with_gitea__audited_v1';six='e20_external_replication__expanded7_no_gitea__audited_v1';first='e20_external_replication__larger_in_corpus_to_external__audited'
 def decl(value,desc,file='repository/revision/reanalyze_prediction.py'):return fixed(value,file,desc)
 # Main: abstract and all substantive result paragraphs.
 seq(M,'P0005',[ps('holdout/n_rows'),ps('holdout/n_positives'),ps('holdout/n_unique_positive_files'),ps('holdout/n_repositories'),ps('training/n_rows'),ps('training/n_repositories'),derived(len(json.loads((src/'repository/revision/results/prediction_model_specifications.json').read_text())),'repository/revision/results/prediction_model_specifications.json','number of model specification keys'),su('intervention/matched_pairs')])
 bm(M,'P0006',{1:paired('repository','roc_auc','estimate'),2:decl(95,'percentile intervals at [2.5,97.5]'),3:paired('repository','roc_auc','ci_low'),4:paired('repository','roc_auc','ci_high'),5:paired('repository','average_precision','estimate'),6:paired('repository','average_precision','ci_low'),7:paired('repository','average_precision','ci_high'),9:decl(100,'recall@100 evaluation threshold'),10:metric(V,'positives_at_100'),11:ps('holdout/n_positives'),12:metric(C,'positives_at_100'),13:ps('holdout/n_positives'),14:metric('frozen_size','average_precision'),15:metric(C,'average_precision'),16:su('intervention/matched_rows_with_lower_omega'),17:su('intervention/matched_pairs')})
 bm(M,'P0029',{5:old(full,'parameters/horizon_days'),7:old(first,'n_holdout_repos'),8:old(first,'n_holdout_positive_files'),9:old(first,'models/baseline_plus_composite/roc_auc'),10:old(first,'models/baseline_history_plus_structure/roc_auc'),11:old(six,'n_holdout_repos'),12:old(six,'n_holdout_positive_files'),13:old(six,'models/baseline_plus_composite/roc_auc'),14:old(six,'models/baseline_history_plus_structure/roc_auc'),15:ps('holdout/n_repositories'),19:decl(1825,'Original intervention horizon','repository/revision/reanalyze_supporting.py')})
 seq(M,'P0035',[ps('training/n_repositories'),ps('holdout/n_repositories'),old(full,'parameters/min_loc'),old(full,'parameters/horizon_days'),old(full,'parameters/lookback_years'),old(full,'parameters/min_tag_gap_days')])
 bm(M,'P0037',{1:su('audit/total_records'),2:su('audit/accepted_records'),3:su('audit/ambiguous_records'),5:su('audit/quarantined_missing_path_records'),6:su('audit/quarantined_missing_path_records'),7:su('audit/path_complete_accepted_records'),8:su('audit/path_complete_distinct_advisory_ids')})
 predsum=json.loads((src/'repository/revision/results/prediction_summary.json').read_text())
 def gapn(split):return derived(len(predsum[split]['adjacent_snapshot_gaps_days']),'repository/revision/results/prediction_summary.json',split+'/adjacent_snapshot_gaps_days; list length')
 seq(M,'P0039',[ps('holdout/adjacent_gaps_below_730_days'),gapn('holdout'),old(full,'parameters/horizon_days'),ps('training/adjacent_gaps_below_730_days'),gapn('training')])
 bm(M,'P0046',{3:jf('prediction_estimator_settings.json','legacy_logistic/tol'),4:jf('prediction_estimator_settings.json','revision_logistic/tol')})
 specs=json.loads((src/'repository/revision/results/prediction_model_specifications.json').read_text())
 n_specs=derived(len(specs),'repository/revision/results/prediction_model_specifications.json','number of model specification keys')
 bm(M,'P0047',{1:n_specs,2:decl(4,'compression_mean, entropy, cyclomatic_density, halstead_volume components')})
 bm(M,'P0048',{2:old(full,'holdout_weight_sensitivity/n_draws')})
 seq(M,'P0055',[ps('parameters/bootstrap_replicates'),ps('holdout/n_repositories')])
 bm(M,'P0056',{2:derived(2**int(ps('holdout/n_repositories')[0]),'repository/revision/results/prediction_summary.json','2**holdout/n_repositories'),4:ps('holdout/n_repositories')})
 seq(M,'P0057',[countfile('repository/revision/results/prediction_primary_paired_tests.csv',lambda d:len(d)),abla('n'),derived(abla('n')[0]/2,'repository/revision/results/prediction_ablation_contrasts.csv','number of rows / 2 endpoints'),countfile('repository/revision/results/prediction_continuous_trends.csv',lambda d:int(d.p_holm_4_residual_trends.notna().sum()))])
 bm(M,'P0060',{3:decl(int(ps('holdout/n_repositories')[0])-1,'cluster t degrees of freedom G-1')})
 bm(M,'P0063',{2:su('intervention/accepted_rows'),3:su('intervention/matched_pairs'),4:su('intervention/repositories'),5:su('intervention/min_structure_drops_setting'),6:su('intervention/matched_pairs'),7:su('intervention/treated_unique_commits'),8:su('intervention/treated_unique_files')})
 seq(M,'P0074',[ps('training/n_rows'),ps('training/n_positives'),ps('training/n_unique_files'),ps('training/n_snapshots'),ps('holdout/n_rows'),ps('holdout/n_positives'),ps('holdout/n_unique_files'),ps('holdout/n_snapshots'),ps('training/n_unique_positive_files'),ps('holdout/n_unique_positive_files'),ps('holdout/n_unique_advisory_ids'),ps('dependence/positive_components')])
 bm(M,'P0070',{1:su('supporting_measurement/n_measurement_repositories'),2:ms('retrieved_snapshots'),3:ms('retrieved_rows'),5:su('supporting_measurement/negative_control/n_pairs'),6:su('supporting_measurement/negative_control/n_clusters')})
 seq(M,'P0078',[ps('training/prevalence',100),ps('holdout/prevalence',100),derived(ps('training/prevalence')[0]/ps('holdout/prevalence')[0],'repository/revision/results/prediction_summary.json','training/prevalence divided by holdout/prevalence')])
 seq(M,'P0080',[metric(V,'roc_auc'),metric(C,'roc_auc'),metric(V,'average_precision'),metric(C,'average_precision'),paired('repository','roc_auc','estimate'),paired('repository','roc_auc','ci_low'),paired('repository','roc_auc','ci_high'),paired('repository','average_precision','estimate'),paired('repository','average_precision','ci_low'),paired('repository','average_precision','ci_high')])
 bm(M,'P0080',{12:paired(linked,'roc_auc','ci_low'),13:paired(linked,'roc_auc','ci_high'),14:paired(linked,'average_precision','ci_low'),15:paired(linked,'average_precision','ci_high'),17:paired(linked,'brier_score','ci_low'),18:paired(linked,'brier_score','ci_high')})
 # Remaining text/identifier indices are explicit to avoid matching unrelated repeated values.
 bm(M,'P0081',{1:pval('roc_auc','p_repository_swap'),2:pval('average_precision','p_repository_swap'),3:decl(8,'Holm primary family size'),4:decl(.05,'stated conventional significance threshold')})
 # Locate all recall fractions by exact semantic phrases, below; does not parse a value from a source to choose the phrase.
 def spanmap(doc,loc,phrase,expected):
  block=next(b for b in docs[doc] if b['location']==loc);start=block['text'].find(phrase)
  if start<0:raise RuntimeError(('missing phrase',doc,loc,phrase))
  rr=[r for r in rows if r['document']==doc and r['location']==loc and r['char_start']>=start and r['char_end']<=start+len(phrase)]
  bind(doc,loc,expected,[r['token_index'] for r in rr])
 for k,a,b in [(10,0,1),(100,2,4),(500,14,16)]:
  spanmap(M,'P0081',f'Recall@{k} changes from {a}/50 to {b}/50' if k==10 else f'recall@{k} from {a}/50 to {b}/50',[decl(k,'recall k'),metric(V,f'positives_at_{k}'),ps('holdout/n_positives'),metric(C,f'positives_at_{k}'),ps('holdout/n_positives')])
 # all model performance pairs in matched refits
 for phrase,model in [('AUC/AP 0.8282/0.0227','lr_history_conventional'),('0.8346/0.0234','lr_history_composite'),('0.8321/0.0425','lr_history_all_components'),('0.6775/0.0109','lr_compression_only')]:spanmap(M,'P0097',phrase,[metric(model,'roc_auc'),metric(model,'average_precision')])
 for phrase,model in [('0.8077/0.0228','gbt_history_conventional'),('0.7866/0.0269','gbt_history_composite')]:spanmap(M,'P0101',phrase,[metric(model,'roc_auc'),metric(model,'average_precision')])
 bm(M,'P0097',{11:abla('n')});bm(M,'P0099',{2:jf('prediction_estimator_settings.json','revision_logistic/tol'),4:jf('prediction_estimator_settings.json','legacy_logistic/tol'),5:abla('n')})
 seq(M,'P0102',[metric(C,'average_precision'),metric('lr_history_composite','average_precision'),opt('original','n_iter'),opt('tighter_tolerance','n_iter'),old(full,'holdout_weight_sensitivity/n_draws'),old(full,'holdout_weight_sensitivity/share_positive_auc_lift',100),old(full,'holdout_weight_sensitivity/share_positive_average_precision_lift',100),old(full,'holdout_weight_sensitivity/average_precision_lift_vs_baseline/median')])
 def ss(analysis,subset,model,col):return cf('prediction_sensitivity.csv',{'analysis':analysis,'subset':subset,'model':model},col)
 def sizediff(threshold):
  a=ss('minimum_test_LOC',str(threshold),C,'roc_auc');b=ss('minimum_test_LOC',str(threshold),V,'roc_auc');return derived(a[0]-b[0],a[1],f'analysis=minimum_test_LOC,subset={threshold}; composite roc_auc - conventional roc_auc')
 bm(M,'P0103',{1:decl(50,'minimum_test_LOC threshold'),2:sizediff(50),3:decl(100,'minimum_test_LOC threshold'),4:sizediff(100),5:decl(100,'minimum_LOC_train_and_test_refit threshold'),6:ss('minimum_LOC_train_and_test_refit','100','lr_history_conventional','roc_auc'),7:ss('minimum_LOC_train_and_test_refit','100','lr_history_composite','roc_auc')})
 bands=['low_Q1_Q4','middle_Q5_Q6','high_Q7_Q10']
 seq(M,'P0105',[band(C,b,'n') for b in bands]+[band(C,b,'positives') for b in bands]+[band(C,b,'mean_score',100) for b in bands]+[band(C,b,'prevalence',100) for b in bands]+[band(C,b,'score_prevalence_ratio') for b in bands]+[band(V,bands[-1],'score_prevalence_ratio'),bandci(V,'ci_low'),bandci(V,'ci_high')])
 bm(M,'P0105',{20:bandci(C,'ci_low'),21:bandci(C,'ci_high')})
 coef=opt('original','omega_coef_standardized')
 seq(M,'P0112',[coef,derived(np.exp(coef[0]),coef[1],'exp(omega_coef_standardized); settings=original'),*[cf('prediction_continuous_trends.csv',{'model':C,'outcome':'calibration_residual_y_minus_p'},col) for col in ['omega_coefficient_per_holdout_sd','ci_low','ci_high','p_cluster_t']]])
 def diag(model,band,col):return cf('prediction_positive_diagnostic_summary.csv',{'model':model,'band':band},col)
 bm(M,'P0113',{1:derived(diag(C,'low','n_positive_rows')[0]+diag(C,'high','n_positive_rows')[0],'repository/revision/results/prediction_positive_diagnostic_summary.csv','low + high positive rows; composite model'),2:derived(diag(C,'low','n_unique_positive_files')[0]+diag(C,'high','n_unique_positive_files')[0],'repository/revision/results/prediction_positive_diagnostic_summary.csv','low+high unique files; checked no cross-band shared path'),3:decl(2,'two compared historical score specifications'),4:countfile('repository/data/results/e24_external_quantification_failure__expanded7_with_gitea__audited_v1/positive_failure_frame.csv',lambda d:len(d)),5:ps('holdout/n_unique_positive_files'),6:diag(C,'low','n_positive_rows'),7:diag(C,'low','n_unique_positive_files'),8:diag(C,'high','n_positive_rows'),9:diag(C,'high','n_unique_positive_files')})
 for phrase,model,top,band_ in [('16/34',C,10,'low'),('9/9',C,10,'high'),('5/34',C,25,'low'),('7/9',C,25,'high'),('13/34',V,10,'low'),('4/34',V,25,'low'),('8/9',V,25,'high')]:spanmap(M,'P0113',phrase,[diag(model,band_,f'misses_top_{top}_percent'),diag(model,band_,'n_positive_rows')])
 # The second 9/9 belongs to conventional top-10.
 rr=[r for r in rows if r['document']==M and r['location']=='P0113'];text=rr[0]['context'];pos=text.rfind('9/9');bind(M,'P0113',[diag(V,'high','misses_top_10_percent'),diag(V,'high','n_positive_rows')],[r['token_index'] for r in rr if r['char_start']>=pos and r['char_end']<=pos+3])
 seq(M,'P0116',[su('intervention/matched_rows_with_lower_omega'),su('intervention/matched_pairs'),su('intervention/structural_did/mean_did'),su('intervention/structural_did/sign_flip_two_sided_p'),decl(1825,'legacy label horizon'),effect(1825,'absolute_error','mean_did'),effect(1825,'absolute_error','effect_percent_of_treated_pre'),effect(1825,'absolute_error','treated_pre_mean'),effect(1825,'log_loss','mean_did'),su('intervention/repositories'),effect(1825,'log_loss','sign_flip_two_sided_p'),decl(12,'six endpoints times two horizons','repository/revision/reanalyze_supporting.py')])
 bm(M,'P0118',{1:su('intervention/matched_pairs'),3:su('intervention/labels_by_horizon/1825/2/sum'),4:su('intervention/repositories'),5:su('intervention/structural_did/sign_patterns'),7:decl(730,'shorter label horizon')})
 def balance(var,col):return cf('supporting_intervention_balance.csv',{'variable':var},col)
 seq(M,'P0123',[su('intervention/labels_by_horizon/1825/2/sum'),su('intervention/labels_by_horizon/1825/0/sum'),balance('loc','treated_mean'),balance('loc','control_mean'),balance('loc','standardized_mean_difference'),balance('file_age_days','n_complete_pairs'),balance('file_age_days','treated_mean'),balance('file_age_days','control_mean'),balance('file_age_days','standardized_mean_difference')])
 bm(M,'P0124',{4:su('intervention/calendar_window_audit/by_horizon/1825/anchor_rows_with_unelapsed_windows'),5:derived(su('intervention/matched_pairs')[0]*4,'repository/revision/results/supporting_summary.json','matched_pairs * four roles/periods'),6:derived(su('intervention/matched_pairs')[0]-su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed')[0],'repository/revision/results/supporting_summary.json','matched_pairs - pairs_all_four_windows_elapsed'),7:su('intervention/calendar_window_audit/by_horizon/1825/negative_anchor_rows_with_unelapsed_windows'),10:su('intervention/labels_by_horizon/730/2/sum'),11:su('intervention/labels_by_horizon/730/0/sum'),12:su('intervention/label_changes_at_730'),13:effect(730,'absolute_error','mean_did'),14:effect(730,'log_loss','mean_did'),15:effect(730,'log_loss','sign_flip_two_sided_p')})
 def decomp(col):return cf('supporting_logit_change_decomposition_summary.csv',{'model':'baseline_plus_composite'},col)
 seq(M,'P0125',[decomp(c) for c in ['did_structure','did_size','did_history_and_other','did_total_logit']])
 bm(M,'P0127',{1:su('supporting_measurement/n_measurement_repositories'),2:su('supporting_measurement/compressor_agreement/0/spearman_rho'),3:su('supporting_measurement/compressor_agreement/2/spearman_rho'),4:su('supporting_measurement/compressor_agreement/2/mean_absolute_difference'),6:su('supporting_measurement/prior_label_check/one_sided_greater_p')})
 bm(M,'P0128',{1:ms('retrieved_rows'),2:ms('unique_source_blobs'),4:ms('maximum_absolute_mean_difference'),5:decl(1e-12,'measurement tolerance','repository/revision/recompute_compressors.py'),6:ms('agreement/0/spearman_rho'),7:ms('agreement/1/spearman_rho'),8:ms('agreement/2/spearman_rho'),9:ms('agreement/3/spearman_rho')})
 bm(M,'P0129',{1:su('supporting_measurement/negative_control/mean_did'),2:su('supporting_measurement/negative_control/n_pairs'),3:su('supporting_measurement/negative_control/bootstrap_ci_low'),4:su('supporting_measurement/negative_control/bootstrap_ci_high'),5:su('supporting_measurement/negative_control/sign_flip_two_sided_p'),7:su('supporting_measurement/negative_control/wilcoxon_one_sided_greater_p_ignores_cluster_dependence')})
 bm(M,'P0130',{1:su('supporting_measurement/insurance/analytic_expected_loss_aware'),2:su('supporting_measurement/insurance/analytic_expected_loss_blind'),3:su('supporting_measurement/insurance/analytic_relative_expected_loss_gap_percent')})
 bm(M,'P0137',{2:ps('training/zero_halstead_fraction',100),3:ps('holdout/zero_halstead_fraction',100)})
 seq(M,'P0139',[ps('holdout/n_positives'),ps('holdout/n_repositories')])
 # Supplement: direct crosschecks with source schemas, preserving every occurrence.
 seq(S,'P0004',[ps('training/n_rows'),ps('training/n_positives'),ps('training/n_repositories'),ps('holdout/n_rows'),ps('holdout/n_positives'),ps('holdout/n_repositories'),ps('training/n_unique_files'),ps('holdout/n_unique_files'),ps('holdout/n_positives'),ps('holdout/n_unique_positive_files'),ps('holdout/n_unique_advisory_ids')])
 bm(S,'P0005',{2:derived(ps('training/n_repositories')[0]+ps('holdout/n_repositories')[0],'repository/revision/results/prediction_summary.json','training+n_holdout repository counts')})
 seq(S,'P0008',[old(full,'parameters/min_loc'),old(full,'parameters/horizon_days'),old(full,'parameters/lookback_years'),old(full,'parameters/min_tag_gap_days'),ps('holdout/adjacent_gaps_below_730_days'),gapn('holdout'),ps('training/adjacent_gaps_below_730_days'),gapn('training')])
 bm(S,'P0009',{1:su('audit/total_records'),2:su('audit/accepted_records'),3:su('audit/ambiguous_records'),5:su('audit/quarantined_missing_path_records'),6:su('audit/path_complete_accepted_records'),7:su('audit/path_complete_distinct_advisory_ids'),8:su('audit/path_complete_accepted_records')})
 bm(S,'P0010',{1:su('experiment_inventory/script_count'),2:su('experiment_inventory/result_directory_count')});bm(S,'P0011',{2:su('experiment_inventory/script_count')});seq(S,'P0012',[su('experiment_inventory/script_count'),su('experiment_inventory/result_directory_count')])
 bm(S,'P0017',{6:ps('holdout/n_compression_mean_above_one'),7:ps('training/n_compression_mean_above_one')});bm(S,'P0023',{3:ps('holdout/zero_halstead_fraction',100),4:ps('training/zero_halstead_fraction',100)})
 bm(S,'P0027',{4:su('supporting_measurement/n_measurement_repositories'),5:su('supporting_measurement/compressor_agreement/2/spearman_rho'),6:su('supporting_measurement/compressor_agreement/2/mean_absolute_difference'),7:su('supporting_measurement/compressor_agreement/0/spearman_rho'),8:su('supporting_measurement/prior_label_check/high_mean'),9:su('supporting_measurement/prior_label_check/low_mean'),11:su('supporting_measurement/prior_label_check/one_sided_greater_p')})
 bm(S,'P0029',{3:su('supporting_measurement/n_measurement_repositories')})
 bm(S,'P0031',{1:ms('retrieved_rows'),2:ms('retrieved_snapshots'),3:ms('unique_source_blobs'),4:ms('license_notice_files'),6:ms('maximum_absolute_gzip_difference'),7:ms('maximum_absolute_mean_difference')})
 bm(S,'P0032',{2:ms('retrieved_rows')});bm(S,'P0035',{1:ms('agreement/0/spearman_rho'),2:ms('agreement/1/spearman_rho'),4:ms('agreement/3/spearman_rho'),5:ms('agreement/4/spearman_rho')});bm(S,'P0037',{2:ms('retrieved_rows')})
 bm(S,'P0042',{2:jf('prediction_estimator_settings.json','legacy_logistic/C'),3:jf('prediction_estimator_settings.json','legacy_logistic/tol'),4:jf('prediction_estimator_settings.json','legacy_logistic/max_iter'),5:jf('prediction_estimator_settings.json','revision_logistic/tol'),6:jf('prediction_estimator_settings.json','revision_logistic/max_iter'),7:opt('original','n_iter'),8:opt('tighter_tolerance','n_iter'),9:metric(C,'average_precision'),10:metric('lr_history_composite','average_precision'),11:metric('lr_history_conventional','average_precision'),12:cf('prediction_ablation_contrasts.csv',{'baseline':'lr_history_conventional','comparator':'lr_history_composite','metric':'average_precision'},'estimate'),13:opt('original','omega_coef_standardized'),14:opt('tighter_tolerance','omega_coef_standardized')})
 bm(S,'P0043',{1:n_specs,2:decl(3,'GBT conventional/composite/all-components specifications'),**{i:jf('prediction_estimator_settings.json','histogram_gradient_boosting/'+key) for i,key in [(3,'learning_rate'),(4,'max_leaf_nodes'),(6,'l2_regularization'),(7,'max_bins'),(8,'min_samples_leaf'),(9,'random_state'),(10,'tol'),(11,'n_iter_no_change'),(12,'max_iter')]},13:jf('prediction_estimator_settings.json','histogram_gradient_boosting/validation_fraction',100),14:cf('prediction_gbt_fit_details.csv',{'model':'gbt_history_conventional'},'iterations_performed'),15:cf('prediction_gbt_fit_details.csv',{'model':'gbt_history_composite'},'iterations_performed'),16:cf('prediction_gbt_fit_details.csv',{'model':'gbt_history_all_components'},'iterations_performed')})
 bm(S,'P0049',{6:countfile('repository/revision/results/prediction_metrics.csv',lambda d:len(d))})
 bm(S,'P0050',{**{i:band(C,b,'positives') for i,b in enumerate(bands,14)},**{i:band(C,b,'n') for i,b in enumerate(bands,17)},**{i:band(C,b,'score_prevalence_ratio') for i,b in enumerate(bands,22)}})
 bm(S,'P0051',{1:ps('bands/training_quartile_cutpoints/0'),2:ps('bands/training_quartile_cutpoints/1'),3:ps('bands/training_quartile_cutpoints/2'),6:decl(6,'G-1 cluster degrees of freedom'),7:ps('holdout/n_repositories')})
 bm(S,'P0053',{2:ps('holdout/n_repositories'),3:ps('parameters/bootstrap_replicates'),4:ps('dependence/file_advisory_components'),5:ps('dependence/positive_components'),6:ps('dependence/largest_component_rows'),7:ps('parameters/band_bootstrap_replicates'),8:ps('parameters/seed')})
 bm(S,'P0054',{1:derived(2**int(ps('holdout/n_repositories')[0]),'repository/revision/results/prediction_summary.json','2**holdout/n_repositories'),4:decl(8,'primary Holm family'),5:abla('n'),6:decl(4,'residual-trend family')})
 bm(S,'P0058',{10:sizediff(50),12:sizediff(100),14:ss('minimum_LOC_train_and_test_refit','100','lr_history_conventional','roc_auc'),15:ss('minimum_LOC_train_and_test_refit','100','lr_history_composite','roc_auc')})
 bm(S,'P0064',{2:su('supporting_measurement/insurance/analytic_expected_loss_aware')});bm(S,'P0065',{3:su('supporting_measurement/insurance/analytic_expected_loss_blind')})
 bm(S,'P0066',{1:su('supporting_measurement/insurance/analytic_relative_expected_loss_gap_percent'),7:su('supporting_measurement/insurance/released_100k_simulated_mean_aware'),8:su('supporting_measurement/insurance/released_100k_simulated_mean_blind'),9:su('supporting_measurement/insurance/released_100k_gaps_percent/VaR_90_gap_pct'),10:su('supporting_measurement/insurance/released_100k_gaps_percent/VaR_95_gap_pct'),11:su('supporting_measurement/insurance/released_100k_gaps_percent/VaR_99_gap_pct'),15:su('supporting_measurement/insurance/released_100k_gaps_percent/CVaR_99_gap_pct')})
 bm(S,'P0069',{2:su('intervention/accepted_rows'),3:su('intervention/matched_pairs'),4:su('intervention/matched_repository_counts/django-django'),5:su('intervention/matched_repository_counts/traefik-traefik'),6:su('intervention/matched_repository_counts/prometheus-prometheus'),7:su('intervention/matched_repository_counts/go-gitea-gitea'),8:su('intervention/treated_unique_commits'),9:su('intervention/treated_unique_files'),10:su('intervention/control_unique_files'),11:su('intervention/min_structure_drops_setting'),12:su('intervention/accepted_rows_with_no_decrease_in_any_screened_structure_metric'),13:su('intervention/matched_rows_with_lower_omega'),14:su('intervention/anchor_timing/1/median_hours_parent_to_commit'),15:su('intervention/anchor_timing/0/median_hours_parent_to_commit')})
 bm(S,'P0073',{1:su('intervention/matched_pairs')});bm(S,'P0075',{1:su('intervention/matched_pairs'),2:su('intervention/repositories'),6:countfile('repository/revision/results/supporting_intervention_effects.csv',lambda d:len(d))})
 bm(S,'P0077',{2:su('intervention/labels_by_horizon/1825/2/sum'),3:su('intervention/labels_by_horizon/1825/0/sum'),5:su('intervention/labels_by_horizon/730/2/sum'),6:su('intervention/labels_by_horizon/730/0/sum'),7:su('intervention/label_changes_at_730'),8:derived(4*su('intervention/matched_pairs')[0],'repository/revision/results/supporting_summary.json','4*matched_pairs'),11:su('intervention/calendar_window_audit/by_horizon/1825/anchor_rows_with_unelapsed_windows'),13:su('intervention/calendar_window_audit/by_horizon/1825/negative_anchor_rows_with_unelapsed_windows'),14:derived(su('intervention/matched_pairs')[0]-su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed')[0],'repository/revision/results/supporting_summary.json','matched_pairs - calendar-complete pairs'),17:su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed'),18:decl(4,'two roles times two periods')})
 bm(S,'P0081',{1:su('bootstrap_replicates'),2:su('intervention/structural_did/sign_patterns'),4:derived(2/su('intervention/structural_did/sign_patterns')[0],'repository/revision/results/supporting_summary.json','2 / exact sign patterns'),5:su('intervention/repositories'),6:decl(12,'six endpoints at two horizons'),7:decl(6,'intervention scoring endpoints'),11:su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed')})
 bm(S,'P0082',{1:balance('loc','treated_mean'),2:balance('loc','control_mean'),3:balance('loc','standardized_mean_difference'),4:balance('file_age_days','n_complete_pairs'),5:balance('file_age_days','treated_mean'),6:balance('file_age_days','control_mean'),7:balance('file_age_days','standardized_mean_difference'),8:cf('supporting_intervention_delta_correlations.csv',{'model':'baseline_plus_composite','horizon_days':1825,'endpoint':'absolute_error'},'spearman_delta_omega_vs_delta_error'),10:cf('supporting_intervention_delta_correlations.csv',{'model':'baseline_plus_composite','horizon_days':730,'endpoint':'absolute_error'},'spearman_delta_omega_vs_delta_error'),12:su('logit_decomposition/refit_checks/3/max_absolute_difference_from_saved_anchor_probability'),**{i:decomp(c) for i,c in enumerate(['did_structure','did_size','did_history_and_other','did_total_logit'],13)}})
 seq(S,'P0083',[su('supporting_measurement/negative_control/'+k) for k in ['n_pairs','n_security_events','n_clusters','mean_did','bootstrap_ci_low','bootstrap_ci_high','sign_flip_two_sided_p']])
 # Reviewer response: repeated paragraphs inherit the same semantic checks only
 # when their entire text is identical; mere numeric equality is never used.
 bm(R,'P0008',{2:su('audit/quarantined_missing_path_records')})
 seq(R,'P0044',[paired('repository','roc_auc','estimate'),decl(95,'95% percentile bootstrap interval'),paired('repository','roc_auc','ci_low'),paired('repository','roc_auc','ci_high'),paired('repository','average_precision','estimate'),paired('repository','average_precision','ci_low'),paired('repository','average_precision','ci_high'),pval('roc_auc','p_repository_swap'),pval('average_precision','p_repository_swap'),ps('holdout/n_repositories'),decl(8,'primary Holm family size')])
 seq(R,'P0048',[ps('holdout/n_positives'),metric(V,'positives_at_10'),ps('holdout/n_positives'),metric(C,'positives_at_10'),ps('holdout/n_positives'),decl(10,'recall k'),metric(V,'positives_at_100'),ps('holdout/n_positives'),metric(C,'positives_at_100'),ps('holdout/n_positives'),decl(100,'recall k'),metric(V,'positives_at_500'),ps('holdout/n_positives'),metric(C,'positives_at_500'),ps('holdout/n_positives'),decl(500,'recall k'),derived(metric(C,'positives_at_100')[0]-metric(V,'positives_at_100')[0],'repository/revision/results/prediction_metrics.csv','composite minus conventional positives_at_100'),decl(100,'recall k')])
 seq(R,'P0052',[metric('frozen_size','average_precision'),metric(C,'average_precision'),derived(metric('frozen_size','average_precision')[0]-metric(C,'average_precision')[0],'repository/revision/results/prediction_metrics.csv','size average_precision minus composite average_precision'),metric('frozen_size','average_precision'),metric('frozen_size','average_precision'),metric('frozen_history','roc_auc'),metric(V,'roc_auc')])
 seq(R,'P0056',[n_specs,decl(4,'four component features'),decl(3,'GBT feature bundles'),decl(2,'two conventional structural features'),decl(1,'single composite feature')])
 bm(R,'P0060',{2:sizediff(50),3:decl(50,'minimum_test_LOC threshold'),4:sizediff(100),5:decl(100,'minimum_test_LOC threshold')})
 seq(R,'P0064',[decl(10,'top 10 percent'),diag(C,'high','n_positive_rows'),diag(C,'high','n_unique_positive_files'),diag(C,'high','n_positive_rows')])
 seq(R,'P0072',[decl(10,'top 10 percent'),diag(V,'high','misses_top_10_percent'),diag(V,'high','n_positive_rows'),diag(V,'low','misses_top_10_percent'),diag(V,'low','n_positive_rows'),diag(C,'low','misses_top_10_percent'),diag(C,'low','n_positive_rows')])
 bm(R,'P0076',{3:band(C,bands[0],'score_prevalence_ratio'),4:band(C,bands[1],'score_prevalence_ratio'),5:band(C,bands[2],'score_prevalence_ratio'),6:band(V,bands[2],'score_prevalence_ratio'),7:bandci(C,'ci_low'),8:bandci(C,'ci_high')})
 seq(R,'P0088',[su('intervention/structural_did/mean_did'),su('intervention/matched_rows_with_lower_omega'),su('intervention/matched_pairs'),su('intervention/min_structure_drops_setting'),su('intervention/repositories')])
 bm(R,'P0097',{1:su('intervention/matched_pairs'),2:su('intervention/treated_unique_commits'),3:su('intervention/treated_unique_files'),4:su('intervention/repositories'),7:su('intervention/labels_by_horizon/1825/2/sum'),8:su('intervention/labels_by_horizon/1825/0/sum'),9:decl(1825,'legacy label horizon'),10:decl(730,'shorter label horizon'),11:su('intervention/calendar_window_audit/by_horizon/1825/anchor_rows_with_unelapsed_windows'),12:derived(4*su('intervention/matched_pairs')[0],'repository/revision/results/supporting_summary.json','4*matched_pairs'),14:decl(730,'shorter label horizon'),15:su('intervention/calendar_window_audit/by_horizon/1825/pairs_all_four_windows_elapsed'),18:su('intervention/repositories'),20:derived(2/su('intervention/structural_did/sign_patterns')[0],'repository/revision/results/supporting_summary.json','2/sign_patterns')})
 bm(R,'P0102',{2:su('supporting_measurement/prior_label_check/one_sided_greater_p'),3:su('supporting_measurement/n_measurement_repositories')})
 seq(R,'P0106',[su('supporting_measurement/n_measurement_repositories'),su('supporting_measurement/compressor_agreement/2/spearman_rho'),ms('retrieved_rows'),ms('retrieved_snapshots'),ms('agreement/0/spearman_rho'),ms('agreement/1/spearman_rho'),ms('agreement/2/spearman_rho'),ms('maximum_absolute_mean_difference')])
 bm(R,'P0110',{3:su('audit/quarantined_missing_path_records'),4:su('audit/path_complete_accepted_records'),5:su('audit/path_complete_distinct_advisory_ids')});bm(R,'P0135',{4:su('supporting_measurement/n_measurement_repositories')})
 seq(R,'P0144',[old(full,'holdout_weight_sensitivity/share_positive_auc_lift',100),old(full,'holdout_weight_sensitivity/share_positive_average_precision_lift',100),old(full,'holdout_weight_sensitivity/average_precision_lift_vs_baseline/median')])
 seq(R,'P0164',[coef,derived(np.exp(coef[0]),coef[1],'exp(omega_coef_standardized); settings=original'),*[cf('prediction_continuous_trends.csv',{'model':C,'outcome':'calibration_residual_y_minus_p'},col) for col in ['omega_coefficient_per_holdout_sd','ci_low','ci_high','p_cluster_t']]])
 seq(R,'P0185',[ps('training/n_positives'),ps('training/n_rows'),ps('training/prevalence',100),ps('holdout/n_positives'),ps('holdout/n_rows'),ps('holdout/prevalence',100),cf('prediction_metrics.csv',{'model':V},'brier_skill_oracle',100),cf('prediction_metrics.csv',{'model':C},'brier_skill_oracle',100)])
 bm(R,'P0189',{1:su('supporting_measurement/negative_control/mean_did'),2:su('supporting_measurement/negative_control/bootstrap_ci_low'),3:su('supporting_measurement/negative_control/bootstrap_ci_high'),4:su('supporting_measurement/negative_control/sign_flip_two_sided_p'),6:su('supporting_measurement/negative_control/wilcoxon_one_sided_greater_p_ignores_cluster_dependence')})
 bm(R,'P0202',{6:diag(C,'low','miss_rate_top_10_percent'),7:diag(C,'low','misses_top_10_percent'),8:diag(C,'low','n_positive_rows')})
 bm(R,'P0206',{2:old(full,'parameters/horizon_days'),4:old(first,'n_holdout_repos'),5:old(first,'n_holdout_positive_files'),6:old(first,'models/baseline_plus_composite/roc_auc'),7:old(first,'models/baseline_history_plus_structure/roc_auc'),8:old(six,'n_holdout_repos'),9:old(six,'models/baseline_plus_composite/roc_auc'),10:old(six,'models/baseline_history_plus_structure/roc_auc'),11:ps('holdout/n_repositories')})
 bm(R,'P0211',{3:ps('holdout/n_rows'),4:ps('holdout/n_unique_files'),5:ps('holdout/n_positives'),6:ps('holdout/n_unique_positive_files')});bm(R,'P0227',{2:ps('holdout/n_repositories')})
 bm(R,'P0231',{2:effect(1825,'absolute_error','mean_did'),3:effect(1825,'absolute_error','effect_percent_of_treated_pre'),4:effect(1825,'absolute_error','treated_pre_mean'),5:su('intervention/matched_pairs')});bm(R,'P0272',{1:ps('holdout/n_positives')});bm(R,'P0301',{1:su('intervention/repositories')})
 # Upper-bound claims are comparisons, not rounding claims.
 for doc,loc,idx,operator in [(M,'P0128',4,'<='),(M,'P0128',9,'>='),(S,'P0082',12,'<='),(R,'P0106',8,'<=')]:
  r=occmap[(doc,loc,idx)];ok=float(r['value_in_file'])<=r['numeric_value'] if operator=='<=' else float(r['value_in_file'])>=r['numeric_value']
  r.update(match='yes' if ok else 'no',status='VERIFIED' if ok else 'MISMATCH',transformation='Check inequality: source '+operator+' stated bound',note='The text says within/above; checked as an inequality, not as nearest-decimal rounding.')
 # Copy only checks of identical whole paragraphs, not similar prose or values.
 bytext={}
 for r in rows:
  if r['status'] in ('VERIFIED','MISMATCH'):bytext[(r['context'],r['token_index'])]=r
 for r in rows:
  donor=bytext.get((r['context'],r['token_index']))
  if donor and r['status'] not in ('VERIFIED','MISMATCH'):
   for k in ['value_in_file','file_path','source_locator','transformation','match','status','note']:r[k]=donor[k]
 # Remaining numerical findings (settings and prose quantifiers are categorized below).
 bm(M,'P0093',{1:metric('frozen_size','average_precision'),2:metric('frozen_size','positives_at_100'),3:ps('holdout/n_positives'),5:decl(100,'recall k'),6:metric(C,'average_precision'),7:metric(C,'positives_at_100'),8:ps('holdout/n_positives'),9:metric('frozen_size','roc_auc'),10:derived(metric('frozen_size','average_precision')[0]-metric(C,'average_precision')[0],'repository/revision/results/prediction_metrics.csv','size average_precision minus composite average_precision'),11:metric('frozen_history','roc_auc')})
 seq(M,'P0094',[metric(V,'brier_score'),metric(C,'brier_score'),metric('constant_holdout_prevalence_oracle','brier_score'),metric('constant_training_prevalence','brier_score'),cf('prediction_metrics.csv',{'model':V},'brier_skill_oracle',100),cf('prediction_metrics.csv',{'model':C},'brier_skill_oracle',100),metric(C,'score_prevalence_ratio'),cf('prediction_metrics.csv',{'model':'frozen_size'},'brier_skill_oracle',100)])
 z=pd.read_csv(src/'repository/revision/results/prediction_legacy_refit_agreement.csv');maxerr=derived(z.max_absolute_score_difference.max(),'repository/revision/results/prediction_legacy_refit_agreement.csv','maximum(max_absolute_score_difference)');bm(M,'P0095',{1:maxerr});r=occmap[(M,'P0095',1)];r.update(match='yes' if r['numeric_value']>=maxerr[0] else 'no',status='VERIFIED' if r['numeric_value']>=maxerr[0] else 'MISMATCH',transformation='Check source <= stated upper bound')
 e24='e24_external_quantification_failure__expanded7_with_gitea__audited_v1'
 gapjson=json.loads((src/f'repository/data/results/{e24}/summary.json').read_text())
 gapkey=next(k for k in gapjson['gaps'] if k.startswith('baseline_plus_composite:') and 'top25' in k and k.endswith(':repo'))
 def gapci(i):return [float(gapjson['gaps'][gapkey]['ci_95'][i]),f'repository/data/results/{e24}/summary.json','gaps/'+gapkey+'/ci_95/'+str(i),'']
 bm(M,'P0114',{3:gapci(0),4:gapci(1)});bm(R,'P0068',{1:gapci(0),2:gapci(1)})
 corrfile='repository/data/results/e03_cve/correlations.json';corr=json.loads((src/corrfile).read_text())
 bm(M,'P0127',{7:[corr['composite_score_vs_cve_density']['spearman_rho'],corrfile,'composite_score_vs_cve_density/spearman_rho',''],8:[corr['composite_score_vs_mean_cvss']['spearman_rho'],corrfile,'composite_score_vs_mean_cvss/spearman_rho','']})
 e23='e23_external_intervention_mechanism__expanded7_no_gitea__audited_v1';e25='e25_external_intervention_long_horizon__expanded7_no_gitea__h1825_v1'
 bm(S,'P0010',{7:old(e23,'n_matched_pairs'),8:old(e23,'n_positive_pair_rows'),9:old(e23+'__strong3of4','n_matched_pairs'),10:decl(1825,'legacy intervention horizon'),12:old(e25,'n_positive_pair_rows'),13:old(e25+'__strong3of4','n_positive_pair_rows')})
 def insurance(file,key):
  path='repository/data/results/e05_insurance/'+file;z=json.loads((src/path).read_text())
  for k in key.split('/'):z=z[k]
  return [float(z),path,key,'']
 bm(S,'P0060',{2:insurance('simulation_result.json','n_firms'),3:su('supporting_measurement/n_measurement_repositories'),9:insurance('simulation_result.json','opacity_distribution/min'),10:insurance('simulation_result.json','opacity_distribution/max')})
 bm(S,'P0066',{2:insurance('simulation_result.json','n_simulations'),3:insurance('convergence_check.json','n_simulations'),6:insurance('convergence_check.json','n_simulations')});bm(M,'P0130',{4:insurance('convergence_check.json','n_simulations'),6:insurance('simulation_result.json','n_simulations'),8:insurance('convergence_check.json','n_simulations')})
 # Setting counts have sources distinct from empirical estimates.
 bm(M,'P0068',{7:su('intervention/structural_did/sign_patterns'),8:su('intervention/repositories'),10:derived(2/su('intervention/structural_did/sign_patterns')[0],'repository/revision/results/supporting_summary.json','2/sign_patterns'),11:decl(6,'intervention scoring endpoints','repository/revision/reanalyze_supporting.py'),14:decl(12,'six endpoints times two horizons','repository/revision/reanalyze_supporting.py')})
 seq(M,'P0085',[ps('parameters/bootstrap_replicates'),ps('holdout/n_repositories'),decl(10,'ECE number of rank bins')])
 bm(M,'P0088',{4:ps('holdout/n_repositories')});seq(M,'P0091',[derived(2**int(ps('holdout/n_repositories')[0]),'repository/revision/results/prediction_summary.json','2**holdout/n_repositories'),decl(8,'primary endpoint family')])
 bm(M,'P0121',{3:su('intervention/repositories')});bm(S,'P0053',{1:ps('parameters/bootstrap_replicates')});bm(S,'P0056',{1:ps('holdout/n_repositories')})
 # Proportional effect, grouping cut points and formulas are method definitions;
 # they are explicitly NOT presented as estimates from result files.
 method_paragraphs={M:{'P0041','P0042','P0043','P0044','P0051','P0052','P0053','P0054','P0059','P0060','P0061','P0064','P0065','P0066','P0107','P0110','P0117'},S:{'P0017','P0019','P0020','P0022','P0025','P0026','P0041','P0045','P0047','P0049','P0050','P0051','P0058','P0061','P0062','P0063','P0064','P0065','P0070','P0073','P0075','P0079'},R:{'P0018','P0084','P0172','P0293'}}
 language_words={'first','second','third','one','two','three','four','zero'}
 for r in rows:
  if r['status']!='UNRESOLVED':continue
  text=r['context'];token=str(r['value_in_text']).lower();loc=r['location'];doc=r['document']
  if re.search(r'(?:SHA|UTF)-$',text[max(0,r['char_start']-4):r['char_start']]) or text.startswith(('Reviewer 1','Reviewer 2')) or (doc==R and loc=='P0040'):
   r.update(status='IDENTIFIER_NOT_ESTIMATE',match='not applicable',note='Algorithm/encoding/reviewer identifier, not a reported estimate.')
  elif re.search(r'Sections?\s+[\d.–-]*$',text[max(0,r['char_start']-15):r['char_start']]) or (doc==M and loc=='P0187') or (doc==R and loc=='P0002'):
   r.update(status='IDENTIFIER_NOT_ESTIMATE',match='not applicable',note='Section, SDG or manuscript identifier; not a result-file value.')
  elif (loc in method_paragraphs.get(doc,set())) or (r['location'].startswith('T') and ('.R001.' in loc or loc in ['T04.R007.C01','T04.R008.C01','T04.R009.C01','T05.R003.C01','T05.R004.C01','T05.R005.C01','T05.R008.C01','T05.R009.C01'])):
   r.update(status='METHOD_DEFINITION',match='not applicable',note='Declared formula, endpoint label, confidence level, cutpoint, grouping rule or model configuration, not an estimated result. Do not interpret as independently verified against outcome data.')
  elif token in language_words:
   r.update(status='PROSE_QUANTIFIER',match='not applicable',note='Ordinal, hypothesis enumeration, algebraic constant or ordinary-language quantifier; no standalone empirical estimate. Associated substantive claim is evaluated in claims_and_promises.csv.')
  elif doc==R and loc=='P0251':r.update(status='BIBLIOGRAPHIC_MENTION',match='not applicable',note='Reference year, checked via the citation/entry audit.')
 # Date/horizon references are explicit design/provenance statements.
 date_locs={M:{'P0068','P0124','P0118','P0121','P0135'},S:{'P0077','P0082'},R:{'P0097','P0099','P0180','P0182','P0301'}}
 for r in rows:
  if r['status']=='UNRESOLVED' and r['location'] in date_locs.get(r['document'],set()) and r['numeric_value'] in [5,730,1825,12,2026,29,2028,30,2025]:
   r.update(status='DESIGN_DATE_OR_HORIZON',match='not applicable',file_path='repository/revision/results/supporting_summary.json',source_locator='intervention/calendar_window_audit or labels_by_horizon',note='Calendar comparison date, horizon definition or endpoint date. Distinct from a computed loss estimate; calendar maturity is not ascertainment completeness.')
 # Some source settings are not in the CSV/JSON outputs; retain a transparent list.
 source_setting_locs={M:{'P0125','P0113','P0114'},R:{'P0068','P0097','P0180','P0223'},S:{'T03.R002.C02','T03.R003.C02','T03.R008.C02','P0031','P0056','P0060','P0066','P0081','P0086'}}
 for r in rows:
  if r['status']=='UNRESOLVED' and r['location'] in source_setting_locs.get(r['document'],set()):
   r.update(status='SETTING_NOT_RESULT_FIELD',match='not applicable',note='Design constant, historical gate, simulation seed or comparison level declared in text/source code; not an estimated study finding in the selected results.')
 # Propagate identical paragraph checks including newly bound historical intervals.
 bytext={}
 for r in rows:
  if r['status']!='UNRESOLVED':bytext[(r['context'],r['token_index'])]=r
 for r in rows:
  donor=bytext.get((r['context'],r['token_index']))
  if donor and r['status']=='UNRESOLVED':
   for k in ['value_in_file','file_path','source_locator','transformation','match','status','note']:r[k]=donor[k]

 for doc,loc in [(M,'P0088'),(R,'P0076'),(R,'P0168')]:
  for r in rows:
   if r['document']==doc and r['location']==loc and r['status']=='UNRESOLVED':r.update(status='METHOD_DEFINITION',match='not applicable',note='Confidence level or algebraic unit constant, not an estimated result.')
 # Independent spot-review corrections: empirical repetitions retain empirical bindings.
 bm(R,'P0223',{1:gapci(0),2:gapci(1)})
 eff=pd.read_csv(src/'repository/revision/results/supporting_intervention_effects.csv')
 holm=eff.loc[eff['holm_p_primary_12_tests'].notna(),'holm_p_primary_12_tests']
 assert len(holm)==12 and holm.nunique()==1
 bm(S,'P0081',{9:derived(holm.iloc[0],'repository/revision/results/supporting_intervention_effects.csv','all 12 nonmissing holm_p_primary_12_tests values checked identical')})
 bytext={(r['context'],r['token_index']):r for r in rows if r['status'] in ('VERIFIED','MISMATCH')}
 for r in rows:
  donor=bytext.get((r['context'],r['token_index']))
  if donor and r['status'] not in ('VERIFIED','MISMATCH'):
   for k in ['value_in_file','file_path','source_locator','transformation','match','status','note']:r[k]=donor[k]
 # Hardcoded method declarations are not numerical verification of a source file.
 for r in rows:
  if str(r['transformation']).startswith('declared setting or mathematical identity'):
   r.update(category='method_definition',status='METHOD_DEFINITION',match='not applicable',file_path='',source_locator='',value_in_file='',note='Method constant declared in document; not counted as a checked empirical field. No claim that a hardcoded expectation independently verifies source code.')
 for loc,idx in [('P0045',1),('P0060',6),('P0073',5)]:
  occmap[(S,loc,idx)].update(status='METHOD_DEFINITION',match='not applicable',category='method_definition',note='Lower boundary of a mathematical interval, not a bibliographic citation.')
 tailfile='repository/data/results/e24_external_quantification_failure__expanded7_with_gitea__audited_v1/positive_failure_frame.csv'
 tail=pd.read_csv(src/tailfile)
 bm(M,'P0113',{1:derived(len(tail[['repo','snapshot_key','file_path']].drop_duplicates()),tailfile,'distinct repo/snapshot_key/file_path count'),2:derived(len(tail[['repo','file_path']].drop_duplicates()),tailfile,'distinct repo/file_path count')})
