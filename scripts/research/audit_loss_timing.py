"""Locate loss in elapsed-work ledger without changing policy or metrics."""
import gzip,json,math,re
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';rows=[]
 for day in ('20110420','20110409'):
  for label,run,policy in [('IQR','lad_complete_v1','IQR'),('LAD99','lad_complete_v1','LR'),('LAD90','headroom90_v1_blend_lad','LR'),('current99','blend_complete_v1_current','LR')]:
   active=False;slices=0;loss=offered=long_loss=firsthour=0.;bins=defaultdict(float);ledger=None
   for line in gzip.open(base/f'online_holdout_{day}/{run}/simulation.log.gz','rt'):
    line=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',line)
    if line.startswith('CASE_START '):
     f=dict(x.split('=',1) for x in line.split()[1:]);active=f['scenario']=='heavy' and f['policy']==policy
    elif active and line.startswith('FLUID_WORK_SLICE '):
     f=dict(x.split('=',1) for x in line.split()[1:]);start=float(f['from']);dt=float(f['to'])-start;demand=float(f['demand']);allocation=float(f['allocation']);missing=max(0,demand-allocation)*dt
     slices+=1;loss+=missing;offered+=demand*dt;bins[int(start//300)]+=missing
     if dt>10:long_loss+=missing
     if start<3600:firsthour+=missing
    elif active and line.startswith('FLUID_WORK_AUDIT '):ledger=dict(x.split('=',1) for x in line.split()[1:])
   assert ledger is not None
   assert slices==int(ledger['positiveSlices']),('Missing logged slice',day,label,slices,ledger['positiveSlices'])
   expected=float(ledger['offeredMI'])-float(ledger['deliveredMI']);assert abs(expected-loss)<=max(.01,offered*1e-10),(label,expected,loss)
   top=sorted(bins.items(),key=lambda x:x[1],reverse=True)[:5]
   rows.append(dict(day=day,model=label,loss_mi=loss,work_loss_percent=100*loss/offered,loss_in_slices_longer10s_percent=100*long_loss/loss if loss else 0,first_hour_loss_percent=100*firsthour/loss if loss else 0,top5_fiveminute_bins_loss_percent=100*sum(v for k,v in top)/loss if loss else 0,top_bins=[dict(start_seconds=k*300,loss_mi=v) for k,v in top]))
 p=base/'fluid_cpu/loss_timing_audit.json';assert not p.exists();p.write_text(json.dumps(dict(scope='Retrospective diagnostic on examined runs. Slice duration is not a migration/contention label; no causal classification or new SLA. Each loss total independently reconciles to continuous work audit.',rows=rows),indent=2)+'\n')
 for r in rows:print(r['day'],r['model'],'loss%',round(r['work_loss_percent'],6),'top5 share%',round(r['top5_fiveminute_bins_loss_percent'],1),'longslice share%',round(r['loss_in_slices_longer10s_percent'],1))
if __name__=='__main__':main()
