"""Causal forecast-bank selector development; all previous resolved MAE."""
import csv,gzip,json,math
from evaluate_blend_selector import select,CODE,fit

def forecast_bank(v):
 bank={'persistence':v[:-1],'ols':[fit(v,t) for t in range(287)],'blend':[select(v,t) for t in range(287)]}
 output=[];names=('persistence','blend','ols')
 for t in range(287):
  issues=range(40,t)
  if len(issues)<10:output.append(v[t]);continue
  best=min(names,key=lambda m:sum(abs(bank[m][j]-v[j+1]) for j in issues))
  output.append(bank[best][t])
 bank['bank']=output;return bank

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/cumulative_bank_development.json';assert not out.exists()
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in (('diurnal','real_a','real_b','real_c','heavy') if day=='20110420' else ('real_a','real_b','real_c','heavy')):
   manifest=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/p).read_text().split()] for p in manifest.read_text().splitlines() if p and not p.startswith('#')]))
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:datasets.append((cohort,[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 rows=[]
 for name,data in datasets:
  banks=[forecast_bank(v) for v in data]
  for size in (4,8):
   errors={m:[] for m in ('persistence','ols','blend','bank')}
   for k in range(0,len(data),size):
    for t in range(60,287):
     target=sum(v[t+1] for v in data[k:k+size])*.25
     for m in errors:errors[m].append(sum(b[m][t] for b in banks[k:k+size])*.25-target)
   scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()};rows.append(dict(dataset=name,size=size,scores=scores))
 out.write_text(json.dumps(dict(scope='Development only on examined data. All earlier resolved MAE,min10,ties persistence then blend then OLS. Common issue60..286; no future labels or fresh validation.',rows=rows),indent=2)+'\n')
 print('Bank improves blend MAE',sum(r['scores']['bank']['mae_pp']<r['scores']['blend']['mae_pp'] for r in rows),'of',len(rows))
 for r in rows:
  if 'holdout' in r['dataset']:print(r['dataset'],r['size'],{m:round(s['mae_pp'],6) for m,s in r['scores'].items()})
if __name__=='__main__':main()
