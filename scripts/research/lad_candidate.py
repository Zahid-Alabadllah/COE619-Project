"""LAD-AR1/L1 candidate with explicit numerical ties and causal-prefix API."""
from functools import lru_cache
from cpu_lad import ar_lad
@lru_cache(maxsize=128)
def raw(values):
 return tuple(ar_lad(values,t) for t in range(len(values)))
def select(values,t):
 issues=range(max(20,t-20),t)
 if len(issues)<10:return values[t]
 forecasts=raw(tuple(values));pairs=[]
 for j in issues:
  delta=forecasts[j]-values[j]
  if abs(delta)>1e-12:pairs.append(((values[j+1]-values[j])/delta,abs(delta)))
 if not pairs:return values[t]
 pairs.sort();total_weight=sum(w for _,w in pairs);half=total_weight/2;total=0
 for ratio,w in pairs:
  total+=w
  if total>=half-1e-12*max(1.,total_weight):
   return values[t]+max(0,min(1,ratio))*(forecasts[t]-values[t])
