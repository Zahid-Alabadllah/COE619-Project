"""Median residual calibration of frozen blend; development only."""
import csv,gzip,json,math
from evaluate_ar1_accuracy import fit,CODE
from evaluate_blend_selector import select

def forecast(v):
 import statistics
 raw=[select(v,t) for t in range(287)];output=[]
 for t,prediction in enumerate(raw):
  issues=range(max(40,t-20),t)
  # Median residual is the additive correction minimizing past absolute error.
  correction=statistics.median(v[j+1]-raw[j] for j in issues) if len(issues)>=10 else 0.
  output.append(max(0,min(1,prediction+correction)))
 return output

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/bias_calibration_development.json';assert not out.exists()
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in (('diurnal','real_a','real_b','real_c','heavy') if day=='20110420' else ('real_a','real_b','real_c','heavy')):
   p=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/n).read_text().split()] for n in p.read_text().splitlines() if n and not n.startswith('#')]))
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:datasets.append((cohort,[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 rows=[]
 for name,data in datasets:
  predictions=[{'persistence':v[:-1],'ols':[fit(v,t) for t in range(287)],'validated_blend':[select(v,t) for t in range(287)],'bias_calibration':forecast(v)} for v in data]
  for size in (4,8):
   errors={m:[] for m in predictions[0]}
   for k in range(0,len(data),size):
    for t in range(60,287):
     target=sum(v[t+1] for v in data[k:k+size])*.25
     for m in errors:errors[m].append(sum(p[m][t] for p in predictions[k:k+size])*.25-target)
   rows.append(dict(dataset=name,size=size,scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}))
 out.write_text(json.dumps(dict(scope='Examined-input development. Frozen blend plus median last20 resolved residuals,min10, clipped0..1. Common scoring starts60 to allow calibration. No parameter grid or fresh validation.',rows=rows),indent=2)+'\n')
 for metric in ('mae_pp','rmse_pp'):print(metric,'improves validated',sum(r['scores']['bias_calibration'][metric]<r['scores']['validated_blend'][metric] for r in rows),'of',len(rows))
 for r in rows:
  if 'diurnal' in r['dataset'] or 'holdout' in r['dataset']:print(r['dataset'],r['size'],{m:round(s['mae_pp'],6) for m,s in r['scores'].items()})
if __name__=='__main__':main()
