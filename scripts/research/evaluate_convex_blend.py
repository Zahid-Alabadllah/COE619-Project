"""Three-forecast constrained squared-error blend; examined-input development."""
import csv,gzip,json,math
from evaluate_ar1_accuracy import ar,fit,CODE
from evaluate_blend_selector import select

def weights(v,aa,oo,t):
 issues=range(max(20,t-20),t)
 if len(issues)<10:return 0.,0.
 x=[aa[j]-v[j] for j in issues];z=[oo[j]-v[j] for j in issues];y=[v[j+1]-v[j] for j in issues]
 xx=sum(a*a for a in x)+1e-6;zz=sum(b*b for b in z)+1e-6;xz=sum(a*b for a,b in zip(x,z));xy=sum(a*b for a,b in zip(x,y));zy=sum(a*b for a,b in zip(z,y))
 clip=lambda w:max(0,min(1,w))
 candidates=[(0,0),(clip(xy/xx),0),(0,clip(zy/zz))]
 # Boundary a+b=1, including the same fixed ridge term.
 denom=xx+zz-2*xz
 a=clip((xy-zy-xz+zz)/denom) if denom>0 else 0
 candidates.append((a,1-a))
 det=xx*zz-xz*xz
 if det>0:
  a=(xy*zz-zy*xz)/det;b=(zy*xx-xy*xz)/det
  if a>=0 and b>=0 and a+b<=1:candidates.append((a,b))
 return min(candidates,key=lambda w:sum((w[0]*a+w[1]*b-c)**2 for a,b,c in zip(x,z,y))+1e-6*(w[0]**2+w[1]**2))

def forecast(v):
 aa=[ar(v,t) for t in range(287)];oo=[fit(v,t) for t in range(287)];out=[]
 for t in range(287):
  a,b=weights(v,aa,oo,t);out.append(v[t]+a*(aa[t]-v[t])+b*(oo[t]-v[t]))
 return out

def main():
 out=CODE/'results/predictor_investigation/fluid_cpu/convex_blend_development.json';assert not out.exists()
 datasets=[]
 for day in ('20110420','20110409','20130813'):
  for case in (('diurnal','real_a','real_b','real_c','heavy') if day=='20110420' else ('real_a','real_b','real_c','heavy')):
   p=CODE/f'results/predictor_investigation/online_holdout_{day}/manifests/{case}.txt'
   datasets.append((day+':'+case,[[float(x)/100 for x in (CODE/n).read_text().split()] for n in p.read_text().splitlines() if n and not n.startswith('#')]))
 for cohort in ('ar1_frozen_holdout','selector_frozen_holdout','blend_frozen_holdout'):
  with gzip.open(CODE/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:datasets.append((cohort,[list(map(float,r[2:])) for r in list(csv.reader(f))[1:]]))
 rows=[]
 for name,data in datasets:
  predictions=[{'persistence':v[:-1],'ols':[fit(v,t) for t in range(287)],'validated_blend':[select(v,t) for t in range(287)],'convex':forecast(v)} for v in data]
  for size in (4,8):
   errors={m:[] for m in predictions[0]}
   for k in range(0,len(data),size):
    for t in range(40,287):
     target=sum(v[t+1] for v in data[k:k+size])*.25
     for m in errors:errors[m].append(sum(p[m][t] for p in predictions[k:k+size])*.25-target)
   rows.append(dict(dataset=name,size=size,scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}))
 out.write_text(json.dumps(dict(scope='Development on examined data; constrained nonnegative weights sum<=1; past20 resolved squared errors,min10,ridge1e-6; no tuned coefficient grid, no fresh validation.',rows=rows),indent=2)+'\n')
 for metric in ('mae_pp','rmse_pp'):print(metric,'improves validated',sum(r['scores']['convex'][metric]<r['scores']['validated_blend'][metric] for r in rows),'of',len(rows))
 for r in rows:
  if 'diurnal' in r['dataset'] or 'holdout' in r['dataset']:print(r['dataset'],r['size'],{m:round(s['mae_pp'],6) for m,s in r['scores'].items()})
if __name__=='__main__':main()
