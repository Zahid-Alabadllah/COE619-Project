"""Fixed host-level L1 blend development; examined inputs only."""
import csv,gzip,json,math
from evaluate_ar1_accuracy import ar,fit,CODE
from evaluate_blend_selector import select

def group_blend(actual,raw,t):
 pairs=[]
 for j in range(max(20,t-20),t):
  d=raw[j]-actual[j]
  if abs(d)>1e-12:pairs.append(((actual[j+1]-actual[j])/d,abs(d)))
 if t-max(20,t-20)<10 or not pairs:return actual[t]
 pairs.sort();half=sum(w for _,w in pairs)/2;total=0
 for ratio,w in pairs:
  total+=w
  if total>=half:return actual[t]+max(0,min(1,ratio))*(raw[t]-actual[t])

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/group_blend_development.json';assert not out.exists()
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in ('real_a','real_b','real_c','heavy'):
   manifest=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/p).read_text().split()] for p in manifest.read_text().splitlines() if p and not p.startswith('#')]))
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:datasets.append((cohort,[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 rows=[]
 for name,data in datasets:
  for size in (4,8):
   errors={m:[] for m in ('persistence','ols10','vm_blend','group_blend')}
   for k in range(0,len(data),size):
    g=data[k:k+size];actual=[sum(v[t] for v in g)*.25 for t in range(288)];raw=[sum(ar(v,t) for v in g)*.25 for t in range(287)]
    for t in range(40,287):
     pred={'persistence':actual[t],'ols10':sum(fit(v,t) for v in g)*.25,'vm_blend':sum(select(v,t) for v in g)*.25,'group_blend':group_blend(actual,raw,t)}
     for m,p in pred.items():errors[m].append(p-actual[t+1])
   scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()};rows.append(dict(dataset=name,size=size,scores=scores))
 out.write_text(json.dumps(dict(scope='Examined data development only; past20 resolved group errors; fixed membership; no fresh validation or energy claim.',rows=rows),indent=2)+'\n')
 print('Group beats VM blend MAE',sum(r['scores']['group_blend']['mae_pp']<r['scores']['vm_blend']['mae_pp'] for r in rows),'of',len(rows))
 print('Group beats VM blend RMSE',sum(r['scores']['group_blend']['rmse_pp']<r['scores']['vm_blend']['rmse_pp'] for r in rows),'of',len(rows))
 for r in rows:
  if 'holdout' in r['dataset']:print(r['dataset'],r['size'],{m:round(s['mae_pp'],6) for m,s in r['scores'].items()})
 # Future target perturbation cannot affect a forecast already issued.
 a=[.1,.2,.3,.15]*30;r=[x*.9 for x in a];assert group_blend(a,r,60)==group_blend(a[:61]+[1]*59,r[:61]+[1]*59,60)
if __name__=='__main__':main()
