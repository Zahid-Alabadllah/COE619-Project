"""Fixed recent-linearity gate; examined-input development."""
import csv,gzip,json,math
from evaluate_ar1_accuracy import fit,CODE
from evaluate_blend_selector import select

def forecast(v):
 out=[]
 for t in range(287):
  use_trend=False
  if t>=9:
   window=v[t-9:t+1];mean=sum(window)/10
   total=sum((y-mean)**2 for y in window)
   covariance=sum((j-4.5)*(y-mean) for j,y in enumerate(window))
   # Fixed project design choice, not a universal confidence threshold.
   r2=covariance*covariance/(82.5*total) if total>1e-12 else 0
   use_trend=r2>=.8
  out.append(fit(v,t) if use_trend else select(v,t))
 return out

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/trend_gate_development.json';assert not out.exists()
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in (('diurnal','real_a','real_b','real_c','heavy') if day=='20110420' else ('real_a','real_b','real_c','heavy')):
   p=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/n).read_text().split()] for n in p.read_text().splitlines() if n and not n.startswith('#')]))
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:datasets.append((cohort,[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 rows=[]
 for name,data in datasets:
  predictions=[{'persistence':v[:-1],'ols':[fit(v,t) for t in range(287)],'validated_blend':[select(v,t) for t in range(287)],'trend_gate':forecast(v)} for v in data]
  for size in (4,8):
   errors={m:[] for m in predictions[0]}
   for k in range(0,len(data),size):
    for t in range(40,287):
     target=sum(v[t+1] for v in data[k:k+size])*.25
     for m in errors:errors[m].append(sum(p[m][t] for p in predictions[k:k+size])*.25-target)
   rows.append(dict(dataset=name,size=size,scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}))
 out.write_text(json.dumps(dict(scope='Development on examined data; OLS10 only if recent10-point R2>=0.8, otherwise frozen L1 blend. Fixed threshold declared before outcomes; no grid, no confidence guarantee, no fresh validation.',rows=rows),indent=2)+'\n')
 for metric in ('mae_pp','rmse_pp'):print(metric,'improves validated',sum(r['scores']['trend_gate'][metric]<r['scores']['validated_blend'][metric] for r in rows),'of',len(rows))
 for r in rows:
  if 'diurnal' in r['dataset'] or 'holdout' in r['dataset']:print(r['dataset'],r['size'],{m:round(s['mae_pp'],6) for m,s in r['scores'].items()})
if __name__=='__main__':main()
