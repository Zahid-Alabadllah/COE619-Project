"""Causal least-absolute-deviation AR1 candidate; fixed20 resolved pairs."""
import numpy as np

def ar_lad(v,t):
 start=max(0,t-20)
 if t-start<10:return v[t]
 x=np.asarray(v[start:t],dtype=float);y=np.asarray(v[start+1:t+1],dtype=float)
 i,j=np.triu_indices(len(x),1);dx=x[i]-x[j];valid=np.abs(dx)>1e-12
 slopes=np.unique(np.concatenate(([0.],(y[i[valid]]-y[j[valid]])/dx[valid])))
 intercepts=np.median(y[None,:]-slopes[:,None]*x[None,:],axis=1)
 costs=np.sum(np.abs(y[None,:]-intercepts[:,None]-slopes[:,None]*x[None,:]),axis=1)
 # Stable exact-cost tie preference: smaller absolute slope.
 eligible=np.flatnonzero(costs<=float(np.min(costs))+1e-12)
 best=eligible[np.argmin(np.abs(slopes[eligible]))]
 return max(0.,min(1.,float(intercepts[best]+slopes[best]*v[t])))
