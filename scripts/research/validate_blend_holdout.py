"""Frozen AR1 first-use validation on the next unexamined provider block."""
import csv,gzip,hashlib,json,sys
from pathlib import Path
import validate_bitbrains as source
from evaluate_ar1_accuracy import fit,CODE
from evaluate_blend_selector import select as ar
from evaluate_ar1_selector import select as previous

def main():
 root=CODE/'results/predictor_investigation/blend_frozen_holdout'
 assert not root.exists()
 root.mkdir()
 model=CODE/'scripts/research/evaluate_blend_selector.py'; frozen=model.read_bytes()
 (root/'evaluate_blend_selector.py.source.txt').write_bytes(frozen)
 (root/'evaluate_ar1_accuracy.py.source.txt').write_bytes((CODE/'scripts/research/evaluate_ar1_accuracy.py').read_bytes())
 plan=dict(candidate='Constrained exact L1 blend AR1/persistence, past20 resolved pairs,min10; no tuning',controls=['persistence','OLS10'],primary='MAE; RMSE secondary',skip_numeric_files=1024,inspection_limit=128,selection='First76 complete VMs, earliest common complete day; no CPU selection',model_sha256=hashlib.sha256(frozen).hexdigest(),scope='First outcome use of disjoint VMs from examined provider; settings frozen, no retuning')
 (root/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 source.evaluate=lambda groups:dict(summary={},preparation_only=True)
 sys.argv=[sys.argv[0],'--label',root.name,'--skip-files','1024'];source.main()
 with gzip.open(root/'normalized_vm_cpu.csv.gz','rt') as f:data=[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]
 rows=[]
 for size in (4,8):
  groups=[]
  for k in range(0,len(data),size):
   group=data[k:k+size];errors={m:[] for m in ('persistence','ols10','selector','previous_selector')}
   for t in range(40,287):
    actual=sum(v[t+1] for v in group)*.25
    predictions={'persistence':sum(v[t] for v in group)*.25,'ols10':sum(fit(v,t) for v in group)*.25,'selector':sum(ar(v,t) for v in group)*.25,'previous_selector':sum(previous(v,t) for v in group)*.25}
    for m,p in predictions.items():errors[m].append(p-actual)
   groups.append({m:dict(n=len(e),absolute=sum(map(abs,e)),square=sum(x*x for x in e)) for m,e in errors.items()})
  scores={m:dict(mae_pp=100*sum(g[m]['absolute'] for g in groups)/sum(g[m]['n'] for g in groups),rmse_pp=100*(sum(g[m]['square'] for g in groups)/sum(g[m]['n'] for g in groups))**.5) for m in errors}
  rows.append(dict(group_size=size,groups=len(groups),scores=scores,ar1_mae_wins_both=sum(g['selector']['absolute']<min(g[m]['absolute'] for m in ('persistence','ols10')) for g in groups)))
 assert model.read_bytes()==frozen
 (root/'selector_results.json').write_text(json.dumps(dict(rows=rows,model_unchanged=True,scope='Forecast-only; group sizes are overlapping views, not independent datasets. No energy claim.'),indent=2)+'\n')
 print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
