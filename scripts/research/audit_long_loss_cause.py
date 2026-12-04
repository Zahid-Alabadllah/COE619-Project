"""Classify long-loss intervals using overlapping ownership and transfer evidence."""
import gzip,re,json,bisect
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';rows=[]
 for day in ('20110420','20110409'):
  for label,run in [('LAD99','lad_complete_v1'),('LAD90','headroom90_v1_blend_lad')]:
   active=False;slices=[];transfers=defaultdict(list);ledger=None
   for line in gzip.open(base/f'online_holdout_{day}/{run}/simulation.log.gz','rt'):
    line=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',line)
    if line.startswith('CASE_START '):
     f=dict(x.split('=',1) for x in line.split()[1:]);active=f['scenario']=='heavy' and f['policy']=='LR'
    elif active and line.startswith('FLUID_WORK_SLICE '):
     f=dict(x.split('=',1) for x in line.split()[1:]);slices.append(dict(host=f['host'],vm=f['vm'],start=float(f['from']),end=float(f['to']),demand=float(f['demand']),allocation=float(f['allocation'])))
    elif active and line.startswith('MIGRATION_AUDIT '):
     f=dict(x.split('=',1) for x in line.split()[1:]);transfers[f['vm']].append((float(f['start']),float(f['finish'])))
    elif active and line.startswith('FLUID_WORK_AUDIT '):ledger=dict(x.split('=',1) for x in line.split()[1:])
   assert len(slices)==int(ledger['positiveSlices'])
   streams=defaultdict(list)
   for s in slices:streams[s['host'],s['vm']].append(s)
   for values in streams.values():values.sort(key=lambda x:x['start'])
   indexes={k:[s['start'] for s in v] for k,v in streams.items()}
   totals=defaultdict(float);examples=[]
   for s in slices:
    dt=s['end']-s['start'];loss=max(0,s['demand']-s['allocation'])*dt
    if dt<=10 or loss<=1e-6:continue
    midpoint=(s['start']+s['end'])/2
    copying=any(a-.002<midpoint<b+.002 for a,b in transfers[s['vm']])
    demand=0
    for key,values in streams.items():
     if key[0]!=s['host']:continue
     i=bisect.bisect_right(indexes[key],midpoint)-1
     if i>=0 and values[i]['start']<=midpoint<values[i]['end']:demand+=values[i]['demand']
    category='during_transfer' if copying else 'raw_host_demand_exceeds8000' if demand>8000+1e-6 else 'unexplained_underallocation'
    totals[category]+=loss
    if len(examples)<8:examples.append(dict(**s,host_demand_at_midpoint=demand,category=category))
   rows.append(dict(day=day,model=label,long_interval_loss_mi=dict(totals),examples=examples))
 out=base/'fluid_cpu/long_loss_cause_audit.json';assert not out.exists();out.write_text(json.dumps(dict(scope='Retrospective long slices>10s; source ownership from work slices; host capacity8000MIPS fixed study; transfer log timestamps rounded to milliseconds. Midpoint demand classification, not full-interval causal proof or SLA.',rows=rows),indent=2)+'\n')
 for r in rows:print(r['day'],r['model'],r['long_interval_loss_mi'])
if __name__=='__main__':main()
