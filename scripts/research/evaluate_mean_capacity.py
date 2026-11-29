"""One simple mean10 candidate, development replay on already examined inputs."""
import csv,gzip,hashlib,json,math,sys
from pathlib import Path
from datetime import datetime,timezone
sys.dont_write_bytecode=True
from evaluate_capacity_forecasts import CODE,fit

def evaluate(series):
    rows=[]
    for size in (4,8):
        models={name:dict(n=0,absolute=0.,square=0.) for name in ('persistence','ols10','mean10')}
        for start in range(0,len(series),size):
            group=series[start:start+size]
            for issue in range(11,287):
                target=.25*sum(vm[issue+1] for vm in group)
                forecasts={'persistence':.25*sum(vm[issue] for vm in group),
                    'ols10':.25*sum(fit(vm,issue) for vm in group),
                    'mean10':.25*sum(sum(vm[issue-9:issue+1])/10 for vm in group)}
                for name,estimate in forecasts.items():
                    r=models[name];error=estimate-target;r['n']+=1;r['absolute']+=abs(error);r['square']+=error*error
        for r in models.values():r['mae_pp']=100*r.pop('absolute')/r['n'];r['rmse_pp']=100*math.sqrt(r.pop('square')/r['n'])
        rows.append(dict(group_size=size,models=models))
    return rows

def main():
    root=CODE/'results/predictor_investigation/fluid_cpu'
    plan=root/'mean10_plan.json';out=root/'mean10_results.json';assert not plan.exists() and not out.exists()
    plan.write_text(json.dumps(dict(declared_utc=datetime.now(timezone.utc).isoformat(),
        purpose='Test a simpler mean-reversion forecast after OLS failed disjoint-provider generalization. A single model, no window search.',
        model='Mean of latest10CPUobservations including current, same history length asOLS.5minutehorizon. Persistence andOLScomparators.',
        scope='Already examined PlanetLab/daynightandBitbrainscohort; DEVELOPMENT ONLY. No independent claim, Java change or energy claim.',
        metrics='Allcompletefixed4/8VMgroups, finalpartialretained,issue11..286, MAE/RMSE;keepallexceptions.',
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2)+'\n')
    results=[]
    for day in ('20110420','20110409'):
        for case in ('diurnal','real_a','real_b','real_c','heavy'):
            if day=='20110409' and case=='diurnal':continue
            path=CODE/'results/predictor_investigation'/f'online_holdout_{day}'/'manifests'/(case+'.txt')
            series=[[float(v)/100 for v in (CODE/p.strip()).read_text().split()] for p in path.read_text().splitlines() if p.strip() and not p.startswith('#')]
            results.append(dict(dataset=day+'_'+case,rows=evaluate(series)))
    with gzip.open(CODE/'results/predictor_investigation/bitbrains_capacity_frozen/normalized_vm_cpu.csv.gz','rt') as f:
        series=[[float(v) for v in row[2:]] for row in list(csv.reader(f))[1:]]
    results.append(dict(dataset='bitbrains_examined_76',rows=evaluate(series)))
    out.write_text(json.dumps(dict(results=results,development_only=True,no_parameter_search=True),indent=2)+'\n')
    for r in results:print(r['dataset'],[(v['group_size'],{k:round(m['mae_pp'],6) for k,m in v['models'].items()}) for v in r['rows']])

if __name__=='__main__':main()
