"""Audit frozen study inputs and derive aggregate presentation evidence. No fitting."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, average_precision_score, roc_auc_score, brier_score_loss
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from research_pipeline import digest,file_hash
from research_panel import make_targets
from scripts.inspect_climate_panel import inspect,inspect_inventory

def build():
    result=json.loads((ROOT/'docs/artifacts/state_month_exploratory_comparison.json').read_text())
    study=json.loads((ROOT/'config/panel_study.json').read_text())
    source=json.loads((ROOT/'data/private/ucdp/source_manifest.json').read_text())
    raw=ROOT/'data/private/ucdp/south_sudan_ged26.1.csv'
    assert file_hash(raw)==source['country_csv_sha256']
    targets_run=digest({'study':study,'source_sha256':file_hash(raw)})
    target_path=ROOT/'data/private/research-panel'/targets_run/'targets.csv'
    manifest=json.loads(target_path.with_name('manifest.json').read_text())
    assert manifest['targets_sha256']==file_hash(target_path)==result['input_sha256']['targets']
    rebuilt,_=make_targets(pd.read_csv(raw),study)
    assert __import__('hashlib').sha256(rebuilt.to_csv(index=False).encode()).hexdigest()==file_hash(target_path)
    exports=ROOT/'data/private/exports'; prefix=study['study_id']+'_'+digest(study)[:12]
    paths={k:exports/(prefix+'_'+v+'.csv') for k,v in [('features','climate_panel'),('metadata','panel_metadata'),('inventory','panel_sources')]}
    for k,p in paths.items(): assert file_hash(p)==result['input_sha256'][k]
    features=pd.read_csv(paths['features']); metadata=pd.read_csv(paths['metadata']); inventory=pd.read_csv(paths['inventory'])
    verification=inspect(features,metadata,study); lineage=inspect_inventory(inventory,study)
    joined=rebuilt.merge(features,on=['state','month'],validate='one_to_one')
    predictions_path=ROOT/'data/private/panel-evaluation'/result['run_id']/'predictions.csv'
    frozen_manifest=json.loads(predictions_path.with_name('manifest.json').read_text())
    assert file_hash(predictions_path)==frozen_manifest['predictions_sha256']
    predictions=pd.read_csv(predictions_path); test=predictions[predictions.split.eq('test') & predictions.conflict_occurred.notna()]
    assert len(test)==77 and test.conflict_occurred.sum()==19
    for model in ['prevalence','history','history_weather']:
        y=test.conflict_occurred.to_numpy(); p=test[model].to_numpy(); m=result['metrics'][model]
        for name,fn in [('log_loss',log_loss),('average_precision',average_precision_score),('roc_auc',roc_auc_score),('brier',brier_score_loss)]:
            assert np.isclose(fn(y,p),m[name],rtol=0,atol=1e-12),(model,name)
    assert digest({'study':study,'analysis':result['analysis_plan'],'inputs':result['input_sha256'],'code':file_hash(ROOT/'evaluate_panel.py')})==result['run_id']
    def stats(part):
        q=part.quality_ok.eq(1); known=part.conflict_occurred.notna()
        return dict(total=len(part),weather_withheld=int((~q).sum()),weather_accepted=int(q.sum()),
                    uncertain_among_accepted=int((q&~known).sum()),usable=int((q&known).sum()),
                    positive_usable=int((q&part.conflict_occurred.eq(1)).sum()))
    by_state={name:stats(p) for name,p in joined[joined.split.eq('test')].groupby('state')}
    joined['quarter']=pd.to_datetime(joined.month+'-01').dt.quarter
    by_quarter={str(name):stats(p) for name,p in joined[joined.split.eq('test')].groupby('quarter')}
    events=pd.read_csv(raw); starts=pd.to_datetime(events.date_start); ends=pd.to_datetime(events.date_end)
    relevant=events[(ends>=study['start'])&(starts<study['end_exclusive'])].copy()
    labels={'source_records_overlapping_study':len(relevant),'nonexclusive_exclusion_flags':{
        'date_precision_5':int(relevant.date_prec.eq(5).sum()),'clarity_2':int(relevant.event_clarity.eq(2).sum()),
        'geography_precision_over_4':int(relevant.where_prec.gt(4).sum()),
        'date_interval_crosses_month':int((pd.to_datetime(relevant.date_start).dt.to_period('M')!=pd.to_datetime(relevant.date_end).dt.to_period('M')).sum())},
        'violence_type_records':{str(int(k)):int(v) for k,v in relevant.type_of_violence.value_counts().items()}}
    evidence={'frozen_run_id':result['run_id'],'checks':{'target_rebuild_matches_frozen_hash':True,'four_input_hashes_match':True,
        'all_reported_probability_metrics_match_frozen_predictions':True,'model_refitted':False,'climate_structure_verified':True,
        'source_windows_verified':True,'evaluation_code_identity_matches':True},'coverage_by_split':{name:stats(p) for name,p in joined.groupby('split')},
        'test_by_state':by_state,'test_by_calendar_quarter':by_quarter,'record_definition_audit':labels,
        'source_inventory':lineage,'scientific_readiness':'Exploratory student research; independent review pending',
        'remaining_limits':['where_prec=2 uncertainty radius can cross an administrative boundary; not spatially adjudicated',
         'GAUL name harmonization does not establish historical territorial equivalence',
         'Annual NDVI climatology counts valid annual means but has no separate per-year 80 percent area gate',
         'Historical event and satellite publication availability is not reconstructed',
         'Country-only event uncertainty propagates conservatively across every state',
         'Quarter/state resampling does not resolve few-cluster dependence']}
    out=ROOT/'docs/artifacts/package_evidence_audit.json';out.write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps(evidence,indent=2))
if __name__=='__main__': build()
