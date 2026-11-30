"""Development-only median-increment forecast and past-error L1 blend."""
import csv,gzip,json,math,statistics
from evaluate_ar1_accuracy import CODE,fit
from evaluate_blend_selector import select

def robust_trend(v,t):
 if t<9:return v[t]
 delta=statistics.median(v[j]-v[j-1] for j in range(t-8,t+1))
 return max(0,min(1,v[t]+delta))

def blend(v,raw,t):
 issues=range(max(20,t-20),t)
 if len(issues)<10:return v[t]
 pairs=[]
 for j in issues:
  d=raw[j]-v[j]
  if abs(d)>1e-12:pairs.append(((v[j+1]-v[j])/d,abs(d)))
 if not pairs:return v[t]
 pairs.sort();half=sum(w for _,w in pairs)/2;total=0
 for value,w in pairs:
  total+=w
  if total>=half:return v[t]+max(0,min(1,value))*(raw[t]-v[t])

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/median_increment_development.json';assert not out.exists()
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in (('diurnal','real_a','real_b','real_c','heavy') if day=='20110420' else ('real_a','real_b','real_c','heavy')):
   p=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/n).read_text().split()] for n in p.read_text().splitlines() if n and not n.startswith('#')]))
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:datasets.append((cohort,[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 rows=[]
 for name,data in datasets:
  predictions=[]
  for v in data:
   raw=[robust_trend(v,t) for t in range(287)]
   predictions.append({'persistence':v[:-1],'ols':[fit(v,t) for t in range(287)],'validated_blend':[select(v,t) for t in range(287)],'median_trend':raw,'median_blend':[blend(v,raw,t) for t in range(287)]})
  for size in (4,8):
   errors={m:[] for m in predictions[0]}
   for k in range(0,len(data),size):
    for t in range(40,287):
     actual=sum(v[t+1] for v in data[k:k+size])*.25
     for m in errors:errors[m].append(sum(p[m][t] for p in predictions[k:k+size])*.25-actual)
   scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()};rows.append(dict(dataset=name,size=size,scores=scores))
 out.write_text(json.dumps(dict(scope='Examined-input development, fixed median9recent increments and same fixed20resolved-error L1 blend. No tuning grid or new validation.',rows=rows),indent=2)+'\n')
 for m in ('median_trend','median_blend'):print(m,'beats validated MAE',sum(r['scores'][m]['mae_pp']<r['scores']['validated_blend']['mae_pp'] for r in rows),'of',len(rows))
 for r in rows:
  if 'diurnal' in r['dataset']:print(r)
 # Future values cannot affect the median trend.
 v=data[0];assert robust_trend(v,100)==robust_trend(v[:101]+[1]*187,100)
if __name__=='__main__':main()
