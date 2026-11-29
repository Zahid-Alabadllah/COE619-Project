"""Frozen past-error selector: use a trend only when it recently beat persistence."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime,timezone
sys.dont_write_bytecode=True
from evaluate_capacity_forecasts import CODE,fit

ROOT=CODE/'results/predictor_investigation/fluid_cpu'
PLAN=ROOT/'selector_plan.json'

def predictions(values):
    trend=[fit(values,t) for t in range(287)];selected=[];choices=[]
    for issue in range(287):
        targets=range(max(1,issue-20),issue)
        enough=len(targets)>=10
        loss_trend=sum(abs(values[j]-trend[j-1]) for j in targets)
        loss_naive=sum(abs(values[j]-values[j-1]) for j in targets)
        use=enough and loss_trend<loss_naive
        selected.append(trend[issue] if use else values[issue]);choices.append(use)
    return trend,selected,choices

def evaluate(series):
    forecasts=[predictions(vm) for vm in series];results=[]
    for size in (4,8):
        scores={m:dict(n=0,absolute=0.,square=0.) for m in ('persistence','trend','selector')}
        for start in range(0,len(series),size):
            for t in range(11,287):
                actual=.25*sum(vm[t+1] for vm in series[start:start+size])
                estimates={
                    'persistence':.25*sum(vm[t] for vm in series[start:start+size]),
                    'trend':.25*sum(f[0][t] for f in forecasts[start:start+size]),
                    'selector':.25*sum(f[1][t] for f in forecasts[start:start+size])}
                for name,point in estimates.items():
                    error=point-actual;row=scores[name];row['n']+=1;row['absolute']+=abs(error);row['square']+=error*error
        for row in scores.values():
            row['mae_pp']=100*row.pop('absolute')/row['n'];row['rmse_pp']=100*(row.pop('square')/row['n'])**.5
        results.append(dict(group_size_limit=size,models=scores))
    return dict(rows=results,vm_trend_choices=sum(sum(f[2][11:287]) for f in forecasts),vm_forecasts=len(series)*276)

def main():
    if '--freeze' in sys.argv:
        assert not PLAN.exists()
        assert not (CODE/'results/predictor_investigation/bitbrains_capacity_frozen/results.json').exists(),'Declare before new holdout outcomes'
        plan=dict(declared_utc=datetime.now(timezone.utc).isoformat(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            purpose='Secondary predeclared simple generalization candidate. Primary OLS holdout remains unchanged.',
            method='Per VM choose OLS10 only if its sum absolute error on last20 targets strictly before issue is lower than persistence, min10 targets. Persistence warmup/tie. No coefficient tuning. Sum selected perVMforecasts for fixed4/8VMgroups.',
            data='Known20110420/20110409manifests plus same newly selected Bitbrains513..640block. Plan frozen while archive is downloading, before any new-cohort outcomes.',
            interpretation='All MAE/RMSE exceptions retained; offline only. No Java promotion or energy claim without later simulator validation.')
        PLAN.write_text(json.dumps(plan,indent=2)+'\n');print('Selector protocol frozen before holdout outcomes.');return
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==json.loads(PLAN.read_text())['source_sha256']
    out=ROOT/'selector_results.json';assert not out.exists()
    results=[]
    for day in ('20110420','20110409'):
        for case in ('diurnal','real_a','real_b','real_c','heavy'):
            if day=='20110409' and case=='diurnal':continue
            manifest=CODE/'results/predictor_investigation'/f'online_holdout_{day}'/'manifests'/(case+'.txt')
            series=[[float(v)/100 for v in (CODE/p.strip()).read_text().split()] for p in manifest.read_text().splitlines() if p.strip() and not p.startswith('#')]
            results.append(dict(dataset=day+'_'+case,scope='reused',**evaluate(series)))
    holdout=CODE/'results/predictor_investigation/bitbrains_capacity_frozen'
    assert (holdout/'results.json').exists(),'Finish primary frozen holdout first'
    with gzip.open(holdout/'normalized_vm_cpu.csv.gz','rt') as f:series=[[float(v) for v in row[2:]] for row in list(csv.reader(f))[1:]]
    results.append(dict(dataset='bitbrains_disjoint_76',scope='First-use VM cohort, secondary preregistered model',**evaluate(series)))
    out.write_text(json.dumps(dict(results=results,strict_past_only=True,offline_only=True),indent=2)+'\n')
    for r in results:print(r['dataset'],[(row['group_size_limit'],{m:round(v['mae_pp'],5) for m,v in row['models'].items()}) for row in r['rows']])

if __name__=='__main__':main()
