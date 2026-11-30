"""Causal AR1/persistence selector development, all inputs already examined."""
import csv,gzip,json,math
from pathlib import Path
from evaluate_ar1_accuracy import fit,CODE
from cpu_ar2 import ar

def select(v,t):
 issues=list(range(max(20,t-20),t))
 if len(issues)<10:return v[t]
 # Exact constrained L1 blend: weighted median of error-correcting weights.
 pairs=[]
 for j in issues:
  delta=ar(v,j)-v[j]
  if abs(delta)>1e-12:pairs.append(((v[j+1]-v[j])/delta,abs(delta)))
 if not pairs:return v[t]
 pairs.sort();half=sum(w for _,w in pairs)/2;total=0;weight=0
 for value,w in pairs:
  total+=w
  if total>=half:weight=max(0,min(1,value));break
 return v[t]+weight*(ar(v,t)-v[t])

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/ar2_blend_development.json'
 assert not out.exists()
 rows=[]
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in ('real_a','real_b','real_c','heavy'):
   manifest=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/p).read_text().split()] for p in manifest.read_text().splitlines() if p and not p.startswith('#')]))
 with gzip.open(CODE/'results/predictor_investigation/ar1_frozen_holdout/normalized_vm_cpu.csv.gz','rt') as f:
  datasets.append(('examined_ar1_holdout',[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 for name,data in datasets:
  for size in (4,8):
   errors={m:[] for m in ('persistence','ols10','ar2','selector')}
   for k in range(0,len(data),size):
    g=data[k:k+size]
    for t in range(40,287):
     target=sum(v[t+1] for v in g)*.25
     pred={'persistence':sum(v[t] for v in g)*.25,'ols10':sum(fit(v,t) for v in g)*.25,'ar2':sum(ar(v,t) for v in g)*.25,'selector':sum(select(v,t) for v in g)*.25}
     for m,p in pred.items():errors[m].append(p-target)
   scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}
   rows.append(dict(dataset=name,size=size,scores=scores))
 result=dict(scope='Development on examined inputs only. Exact L1 blend on past20 resolved pairs,min10; constrained weight0..1, no tuned mixing coefficient. No future target used, no independent validation or energy claim.',rows=rows)
 out.write_text(json.dumps(result,indent=2)+'\n')
 for key in ('20110420','20110409','20130813','examined_ar1_holdout'):
  subset=[r for r in rows if r['dataset'].startswith(key)]
  print(key,'selector beats persistence MAE',sum(r['scores']['selector']['mae_pp']<r['scores']['persistence']['mae_pp'] for r in subset),'/',len(subset))
  if key=='examined_ar1_holdout':print(json.dumps(subset,indent=2))
 # Future perturbation must never change a forecast already issued.
 v=data[0];t=100; changed=v[:t+1]+[1-x for x in v[t+1:]]
 assert select(v,t)==select(changed,t)
 print('Causality perturbation check passed')
if __name__=='__main__':main()
