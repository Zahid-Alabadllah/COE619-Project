"""Offline availability-timing sensitivity; all inputs have now been examined."""
import csv,gzip,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
import evaluate_capacity_selector as baseline
from evaluate_capacity_forecasts import CODE,fit

def predictions(values):
    trend=[fit(values,t) for t in range(287)];selected=[];choices=[]
    for issue in range(287):
        # Target==issue is available: values[issue] is already an input to OLS.
        targets=range(max(1,issue-19),issue+1)
        use=len(targets)>=10 and sum(abs(values[j]-trend[j-1]) for j in targets)<sum(abs(values[j]-values[j-1]) for j in targets)
        selected.append(trend[issue] if use else values[issue]);choices.append(use)
    return trend,selected,choices

def main():
    root=CODE/'results/predictor_investigation/fluid_cpu'
    plan=root/'available_error_plan.json';out=root/'available_error_results.json'
    assert not plan.exists() and not out.exists()
    plan.write_text(json.dumps(dict(declared_utc=datetime.now(timezone.utc).isoformat(),
        scope='Development sensitivity on already examined inputs, including Bitbrains. Not a second independent validation.',
        change='Same OLS/persistence perVMselector and20/min10 settings; include the forecast error whose target is the current known CPU reading. Strict future targets excluded. No Java or energy claim.',
        causal_argument='The current raw CPU reading is already used to fit OLS and is available at issue. A forecast issued one reading earlier can be scored now.',
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2)+'\n')
    baseline.predictions=predictions
    a=[i/100 if i<100 else .2 for i in range(288)];b=a[:100]+[.95]*188
    assert all(x[:100]==y[:100] for x,y in zip(predictions(a),predictions(b)))
    results=[]
    for day in ('20110420','20110409'):
        for case in ('diurnal','real_a','real_b','real_c','heavy'):
            if day=='20110409' and case=='diurnal':continue
            manifest=CODE/'results/predictor_investigation'/f'online_holdout_{day}'/'manifests'/(case+'.txt')
            series=[[float(v)/100 for v in (CODE/p.strip()).read_text().split()] for p in manifest.read_text().splitlines() if p.strip() and not p.startswith('#')]
            results.append(dict(dataset=day+'_'+case,**baseline.evaluate(series)))
    with gzip.open(CODE/'results/predictor_investigation/bitbrains_capacity_frozen/normalized_vm_cpu.csv.gz','rt') as f:
        series=[[float(v) for v in row[2:]] for row in list(csv.reader(f))[1:]]
    results.append(dict(dataset='bitbrains_disjoint_76',**baseline.evaluate(series)))
    old=json.loads((root/'selector_results.json').read_text())['results']
    changes=[]
    for before,after in zip(old,results):
        assert before['dataset']==after['dataset']
        for a,b in zip(before['rows'],after['rows']):
            assert a['models']['trend']==b['models']['trend'] and a['models']['persistence']==b['models']['persistence']
            changes.append(dict(dataset=after['dataset'],group=b['group_size_limit'],old_mae=a['models']['selector']['mae_pp'],new_mae=b['models']['selector']['mae_pp'],persistence_mae=b['models']['persistence']['mae_pp']))
    out.write_text(json.dumps(dict(results=results,changes=changes,future_perturbation_check_passed=True,baseline_models_identical=True,offline_only=True),indent=2)+'\n')
    print(json.dumps(changes,indent=2))

if __name__=='__main__':main()
