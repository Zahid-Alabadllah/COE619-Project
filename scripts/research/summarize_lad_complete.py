"""Verify bin-aligned candidate, preserving v1 and all matched controls."""
import csv,gzip,json,hashlib
from pathlib import Path
from evaluate_ar1_accuracy import CODE

def main():
 base=CODE/'results/predictor_investigation';root=base/'fluid_cpu';plan=json.loads((root/'lad_stable_integration_plan.json').read_text())
 for p,digest in plan['sources'].items():assert hashlib.sha256((CODE/p).read_bytes()).hexdigest()==digest
 rows=[];availability=[];calls=0
 for day in ('20110420','20110409','20130813'):
  run=base/f'online_holdout_{day}/lad_complete_v1';checks=json.loads((root/f'lad_complete_v1_{day}_checks.json').read_text());assert checks['max_trend_replay_difference']==0 and checks['counts']['continuous_work_checks']==15
  current=list(csv.DictReader((base/f'online_holdout_{day}/blend_complete_v1_current/experiments.csv').open()));new=list(csv.DictReader((run/'experiments.csv').open()))
  assert [r for r in current if r['policy']!='LR']==[r for r in new if r['policy']!='LR']
  total=short=late=0
  for line in gzip.open(run/'simulation.log.gz','rt'):
   if line.startswith('VM_BLEND_FORECAST '):
    f=dict(x.split('=',1) for x in line.split()[1:]);total+=1
    if len(json.loads(f['samples']))<31:short+=1;late+=float(f['time'])>=12000
  assert late==0,'Unexpected missing late history'
  availability.append(dict(day=day,total_calls=total,warmup_short_calls=short,late_short_calls=late));calls+=total
  for a,b in zip(current,new):
   if b['policy']=='LR':rows.append(dict(day=day,case=b['scenario'],current_energy_kwh=float(a['energy_kwh']),blend_energy_kwh=float(b['energy_kwh']),current_work_deficit_percent=100*float(a['unmet_demand']),blend_work_deficit_percent=100*float(b['unmet_demand']),current_migrations=int(a['migrations']),blend_migrations=int(b['migrations'])))
 assert not (CODE/'target/meeting-build/classes/kfupm/coe619/CpuForecastBlend.class').exists()
 result=dict(scope='Full5case LAD extension on3examined manifest sets, not independent new validation; repeated synthetic cases are compatibility repeats. Matched current control and all numerical/physical checks retained.',policy_runs=45,exact_forecast_calls=calls,availability=availability,rows=rows)
 (root/'lad_complete_v1_summary.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
