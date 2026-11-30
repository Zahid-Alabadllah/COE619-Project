"""Diagnostic decomposition of frozen blend errors, no retuning."""
import csv,gzip,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate_blend_selector import select,CODE,fit

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/blend_error_patterns.json';assert not out.exists()
 rows=[]
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:data=[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]
  for size in (4,8):
   buckets={k:{m:dict(n=0,absolute=0.,square=0.) for m in ('persistence','ols','blend')} for k in ('all','rise','fall','steady','top1pct_actual_changes')}
   samples=[]
   for k in range(0,len(data),size):
    g=data[k:k+size]
    for t in range(40,287):
     now=sum(v[t] for v in g)*.25;target=sum(v[t+1] for v in g)*.25
     predictions={'persistence':now,'ols':sum(fit(v,t) for v in g)*.25,'blend':sum(select(v,t) for v in g)*.25}
     samples.append((abs(target-now),target-now,{m:p-target for m,p in predictions.items()}))
   cutoff=sorted(s[0] for s in samples)[max(0,math.ceil(.99*len(samples))-1)]
   for change,direction,errors in samples:
    keys=['all','rise' if direction>1e-12 else 'fall' if direction< -1e-12 else 'steady']
    if change>=cutoff:keys.append('top1pct_actual_changes')
    for key in keys:
     for m,e in errors.items():s=buckets[key][m];s['n']+=1;s['absolute']+=abs(e);s['square']+=e*e
   for models in buckets.values():
    for s in models.values():
     n=s['n'];s['mae_pp']=100*s.pop('absolute')/n if n else None;s['rmse_pp']=100*math.sqrt(s.pop('square')/n) if n else None
   rows.append(dict(cohort=cohort,size=size,top_change_cutoff_pp=100*cutoff,buckets=buckets))
 out.write_text(json.dumps(dict(scope='Retrospective diagnostic on examined inputs. Actual-change buckets cannot be used as causal switching features. No selection or new validation claim.',rows=rows),indent=2)+'\n')
 for r in rows:
  print(r['cohort'],r['size'],{k:{m:round(s['mae_pp'],5) if s['mae_pp'] is not None else None for m,s in models.items()} for k,models in r['buckets'].items() if k in ('steady','top1pct_actual_changes')})
if __name__=='__main__':main()
