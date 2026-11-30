"""Causal rolling AR(1) accuracy candidate; examined inputs, not fresh validation."""
import json,math
from pathlib import Path
from evaluate_capacity_forecasts import CODE,fit

def ar(values,t):
    # Fit next CPU from previous CPU using only resolved historical pairs.
    start=max(0,t-20)
    pairs=[(values[j],values[j+1]) for j in range(start,t)]
    if len(pairs)<10:return values[t]
    mx=sum(x for x,y in pairs)/len(pairs);my=sum(y for x,y in pairs)/len(pairs)
    xx=sum((x-mx)**2 for x,y in pairs)
    # Fixed ridge avoids unstable slopes on almost constant histories.
    slope=sum((x-mx)*(y-my) for x,y in pairs)/(xx+1e-6)
    return max(0,min(1,my+slope*(values[t]-mx)))

def main():
    out=CODE/'results/predictor_investigation/fluid_cpu/ar1_accuracy_v1.json'
    assert not out.exists(),'Never overwrite an outcome'
    rows=[]
    for day in ('20110420','20110409','20130813'):
      for case in ('real_a','real_b','real_c','heavy'):
        manifest=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
        data=[[float(v)/100 for v in (CODE/p).read_text().split()] for p in manifest.read_text().splitlines() if p and not p.startswith('#')]
        for size in (4,8):
          errors={m:[] for m in ('persistence','ols10','ar1_20')}
          for k in range(0,len(data),size):
            group=data[k:k+size]
            for t in range(20,287):
              actual=sum(v[t+1] for v in group)*.25
              pred={'persistence':sum(v[t] for v in group)*.25,'ols10':sum(fit(v,t) for v in group)*.25,'ar1_20':sum(ar(v,t) for v in group)*.25}
              for m,p in pred.items():errors[m].append(p-actual)
          scores={m:dict(n=len(e),mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}
          rows.append(dict(day=day,case=case,size=size,scores=scores))
    out.write_text(json.dumps(dict(scope='Complete sequences on examined data; fixed AR1 window20/ridge1e-6, no tuning; no migration or energy claim.',rows=rows),indent=2)+'\n')
    for d in ('20110420','20110409','20130813'):
      subset=[r for r in rows if r['day']==d]
      print(d,'AR1 beats both MAE',sum(r['scores']['ar1_20']['mae_pp']<min(r['scores'][m]['mae_pp'] for m in ('persistence','ols10')) for r in subset),'of',len(subset))
if __name__=='__main__':main()
