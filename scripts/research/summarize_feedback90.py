"""Reconcile adaptive-headroom events with completed work and transfer logs."""
import csv,gzip,re,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';e=base/'fluid_cpu';plan=json.loads((e/'feedback90_plan.json').read_text())
 for p,h in plan['sources'].items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 rows=[];calls=0
 for day in ('20110420','20110409'):
  original=[r for r in csv.DictReader((base/f'online_holdout_{day}/lad_complete_v1/experiments.csv').open()) if r['scenario']=='heavy']
  for mode in ('current','blend_lad'):
   run=base/f'online_holdout_{day}/feedback90_v1_{mode}';values=list(csv.DictReader((run/'experiments.csv').open()));assert values[:2]==original[:2]
   check=json.loads((e/f'feedback90_v1_{day}_{mode}_checks.json').read_text());assert check['max_trend_replay_difference']==0;calls+=check['counts'].get('blend_forecasts',0)
   events=[];slices=[];transfers=[];decisions=[];active=False
   for line in gzip.open(run/'simulation.log.gz','rt'):
    line=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',line)
    if line.startswith('CASE_START '):
     f=dict(x.split('=',1) for x in line.split()[1:]);active=f['scenario']=='heavy' and f['policy']=='LR'
    elif active and line.startswith(('HEADROOM_FEEDBACK ','FLUID_WORK_SLICE ','MIGRATION_AUDIT ','CAPACITY_RISK ','DESTINATION_RISK ')):
     name=line.split()[0];f=dict(x.split('=',1) for x in line.split()[1:])
     if name=='HEADROOM_FEEDBACK':events.append(f)
     elif name=='FLUID_WORK_SLICE':slices.append(f)
     elif name=='MIGRATION_AUDIT':transfers.append(f)
     else:decisions.append(f)
   assert len(events)<=1
   for event in events:
    start=float(event['from']);time=float(event['time']);duration=float(event['duration']);assert duration>10 and float(event['host_demand'])>8000 and abs(time-start-duration)<1e-6
    matched=[s for s in slices if s['vm']==event['vm'] and s['host']==event['host'] and abs(float(s['from'])-start)<1e-7 and abs(float(s['to'])-time)<1e-7];assert len(matched)==1
    s=matched[0];assert float(s['demand'])>float(s['allocation'])+1e-6
    middle=(time+start)/2;assert not any(m['vm']==event['vm'] and float(m['start'])-.002<middle<float(m['finish'])+.002 for m in transfers)
    raw=sum(float(s['demand']) for s in slices if s['host']==event['host'] and float(s['from'])<=start+1e-7 and float(s['to'])>start+1e-7)
    assert abs(raw-float(event['host_demand']))<1e-6,('Host snapshot differs',raw,event)
   for f in decisions:
    expected=.90 if events and float(f['time'])>=float(events[0]['time']) else .99
    assert float(f['threshold'])==expected
   if day=='20110420':
    oldlabel='lad_complete_v1' if mode=='blend_lad' else 'blend_complete_v1_current';old=[r for r in csv.DictReader((base/f'online_holdout_{day}/{oldlabel}/experiments.csv').open()) if r['scenario']=='heavy'];assert values==old,'No-trigger case changed'
   r=values[-1];rows.append(dict(day=day,mode=mode,energy_kwh=float(r['energy_kwh']),work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations']),events=events))
 assert not (ROOT/'target/meeting-build/classes/kfupm/coe619/CpuLadModel.class').exists()
 out=e/'feedback90_summary.json';assert not out.exists();out.write_text(json.dumps(dict(scope='Examined developmental cases. Event occurs after completed measured interval, no retroactive changes; sticky global99-to90rule. Source and event/work/ownership/transfer checks pass. Not application SLA or fresh validation.',new_policy_runs=12,exact_forecasts=calls,rows=rows),indent=2)+'\n');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
