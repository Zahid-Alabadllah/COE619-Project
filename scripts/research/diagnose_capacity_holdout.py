"""Post-outcome diagnostic, not model fitting or a new holdout evaluation."""
import csv,gzip,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
from evaluate_capacity_selector import CODE,predictions

def main():
    root=CODE/'results/predictor_investigation/bitbrains_capacity_frozen'
    out=root/'error_diagnosis.json';assert not out.exists()
    with gzip.open(root/'normalized_vm_cpu.csv.gz','rt') as f:
        series=[[float(v) for v in row[2:]] for row in list(csv.reader(f))[1:]]
    forecasts=[predictions(vm) for vm in series];results=[]
    for size in (4,8):
        totals={m:[] for m in ('persistence','trend','selector')}
        buckets={r:dict(n=0,absolute={m:0. for m in totals}) for r in ('unchanged','rising','falling')}
        load=[]
        for start in range(0,len(series),size):
            for t in range(11,287):
                current=.25*sum(vm[t] for vm in series[start:start+size]);actual=.25*sum(vm[t+1] for vm in series[start:start+size]);load.append(actual)
                regime='rising' if actual>current else 'falling' if actual<current else 'unchanged'
                bucket=buckets[regime];bucket['n']+=1
                estimates={'persistence':current,'trend':.25*sum(f[0][t] for f in forecasts[start:start+size]),'selector':.25*sum(f[1][t] for f in forecasts[start:start+size])}
                for name,estimate in estimates.items():
                    error=abs(estimate-actual);totals[name].append(error);bucket['absolute'][name]+=error
        for b in buckets.values():b['mae_pp']={m:100*s/b['n'] if b['n'] else None for m,s in b.pop('absolute').items()}
        results.append(dict(group_size=size,samples=len(load),mean_cpu_percent=100*sum(load)/len(load),maximum_cpu_percent=100*max(load),
            by_observed_direction=buckets,top10_absolute_error_share={m:sum(sorted(errors,reverse=True)[:10])/sum(errors) if sum(errors) else 0 for m,errors in totals.items()}))
    out.write_text(json.dumps(dict(scope='Post-outcome explanatory diagnosis. Future target direction is used only as an evaluation label, never a model input. No parameter changes.',results=results),indent=2)+'\n')
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
