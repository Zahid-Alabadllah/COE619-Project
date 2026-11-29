"""First-use disjoint VM validation of frozen OLS and risk buffer; no tuning."""
import csv
from datetime import datetime,timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import validate_bitbrains as source
from evaluate_capacity_forecasts import fit

ROOT=source.CODE/'results/predictor_investigation/bitbrains_capacity_frozen'
NAMES=('persistence','trend','persistence_guard','trend_guard')

def evaluate(unused_groups):
    with gzip.open(ROOT/'normalized_vm_cpu.csv.gz','rt') as stream:
        rows=list(csv.reader(stream))[1:]
    series=[[float(v) for v in row[2:]] for row in rows]
    assert len(series)==76 and all(len(v)==288 for v in series)
    summary={}
    for size in (4,8):
        scores={m:dict(n=0,absolute=0.,square=0.,tp=0,fp=0,fn=0,tn=0,onset_tp=0,onset_fp=0,onset_fn=0,onset_tn=0) for m in NAMES}
        for start in range(0,len(series),size):
            group=series[start:start+size]
            actual=[sum(vm[t] for vm in group)*.25 for t in range(288)]
            forecasts={'persistence':actual[:-1],'trend':[sum(fit(vm,t) for vm in group)*.25 for t in range(287)]}
            for issue in range(11,287):
                target=actual[issue+1]
                for model in ('persistence','trend'):
                    errors=[actual[j]-forecasts[model][j-1] for j in range(max(1,issue-20),issue)]
                    point=forecasts[model][issue]
                    bound=min(len(group)*.25,point+max(0,max(errors)))
                    for name,prediction in ((model,point),(model+'_guard',bound)):
                        row=scores[name];error=prediction-target
                        row['n']+=1;row['absolute']+=abs(error);row['square']+=error*error
                        warning=prediction>.99;overload=target>.99
                        row['tp' if warning and overload else 'fp' if warning else 'fn' if overload else 'tn']+=1
                        if actual[issue]<=.99:
                            row['onset_tp' if warning and overload else 'onset_fp' if warning else 'onset_fn' if overload else 'onset_tn']+=1
        for name,row in scores.items():
            row['mae_pp']=100*row.pop('absolute')/row['n'];row['rmse_pp']=100*math.sqrt(row.pop('square')/row['n'])
            row['precision']=row['tp']/(row['tp']+row['fp']) if row['tp']+row['fp'] else None
            row['recall']=row['tp']/(row['tp']+row['fn']) if row['tp']+row['fn'] else None
            summary[f'group{size}_{name}']=row
    return dict(summary=summary,scope='First model-outcome use of disjoint provider VM block; fixed4/8VMgroups; complete targets; forecast/risk replay only, no simulation or energy claim.',
        primary='Point MAE: frozen OLS versus persistence',strict_historical_target_before_issue=True)

def main():
    assert not ROOT.exists(),'Do not overwrite or reuse holdout outcomes'
    ROOT.mkdir(parents=True)
    files=[Path(__file__),source.CODE/'scripts/research/evaluate_capacity_forecasts.py',Path(source.__file__)]
    hashes={}
    for p in files:
        data=p.read_bytes();hashes[p.name]=hashlib.sha256(data).hexdigest();(ROOT/(p.stem+'_source.py.txt')).write_bytes(data)
    plan=dict(declared_utc=datetime.now(timezone.utc).isoformat(),
        scope='First-use disjoint VM block from previously examined provider; not a new provider or simulator validation.',
        provider='Bitbrains IT Services, Grid Workloads Archive12',source='https://atlarge-research.com/gwa-t-12/',archive_sha256=source.DIGEST,
        skip_numeric_files=512,inspection_limit=128,
        selection='First76 eligible numeric VM IDs after skipping512, within next128, earliest common complete UTC day; timestamp/completeness only. No CPU-level selection.',
        model='Frozen OLS10 timestamp trend at next300seconds, clipped0..1 perVM; current-value persistence baseline. Each optional risk buffer is max positive aggregate residual from last20 already resolved pairs, min10; targets strictly before issue.',
        grouping='Consecutive source IDs in4/8VMgroups, finalpartialretained,2000MIPSperVM/8000physical; all eligibletargets issue11..286.',
        metrics='Primary point MAE, secondary RMSE and99percent warning/onset TP/FP/FN/TN. Undefinedprecision/recallnull. Keep all outcomes, no retuning after holdout.',
        frozen_source_sha256=hashes)
    (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    source.evaluate=evaluate
    sys.argv=[sys.argv[0],'--label',ROOT.name,'--skip-files','512']
    source.main()
    path=ROOT/'results.json';result=json.loads(path.read_text())
    result['scope']='First model-outcome use of disjoint VM block from previously examined provider; complete fixed4/8VMgroups; not a simulator or energy result.'
    path.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
