"""Final frozen blend matrix audit; explicit accuracy/energy separation."""
import csv,json,hashlib,gzip
from pathlib import Path
from evaluate_ar1_accuracy import CODE

def main():
 base=CODE/'results/predictor_investigation';evidence=base/'fluid_cpu';plan=json.loads((evidence/'blend_complete_v1_plan.json').read_text())
 for name,digest in plan['hashes'].items():assert hashlib.sha256((CODE/name).read_bytes()).hexdigest()==digest,'Frozen model source changed'
 rows=[];forecasts=0;operational=[]
 for day in ('20110420','20110409','20130813'):
  controls=None
  for mode in ('current','blend'):
   run=base/f'online_holdout_{day}/blend_complete_v1_{mode}'
   checks=json.loads((evidence/f'blend_complete_v1_{day}_{mode}_checks.json').read_text());assert checks['max_trend_replay_difference']==0
   assert checks['counts']['continuous_work_checks']==15
   forecasts+=checks['counts'].get('blend_forecasts',0)
   if mode=='blend':
    total=warmup=changed=0
    for line in gzip.open(run/'simulation.log.gz','rt'):
     if line.startswith('VM_BLEND_FORECAST '):
      f=dict(x.split('=',1) for x in line.split()[1:]);v=json.loads(f['samples']);total+=1;warmup+=len(v)<31;changed+=abs(float(f['estimate'])-v[-1])>1e-12
    operational.append(dict(day=day,calls=total,warmup_or_short_history=warmup,forecast_differs_from_current=changed,scope='Repeated policy/planning calls, not independent accuracy samples'))
   values=list(csv.DictReader((run/'experiments.csv').open()))
   if mode=='current':controls=values
   else:assert [r for r in values if r['policy']!='LR']==[r for r in controls if r['policy']!='LR']
   for r in values:
    if mode=='blend' and r['policy']!='LR':continue
    rows.append(dict(day=day,case=r['scenario'],arm=mode if r['policy']=='LR' else r['policy'],energy_kwh=float(r['energy_kwh']),migrations=int(r['migrations']),cpu_work_deficit_percent=100*float(r['unmet_demand'])))
 assert not (CODE/'target/meeting-build/classes/kfupm/coe619/CpuForecastBlend.class').exists(),'Research override leaked'
 result=dict(scope='Full5case frozen model integration on examined inputs; repeated synthetic cases are compatibility repeats, not independent validation. Accuracy validation recorded separately.',operational=operational,policy_runs=90,exact_java_forecasts=forecasts,frozen_hashes_unchanged=True,reactive_rows_identical=True,rows=rows)
 (evidence/'blend_complete_v1_summary.json').write_text(json.dumps(result,indent=2)+'\n')
 print('Verified90 runs; exact forecasts',forecasts)
 for r in rows:
  if r['case']=='heavy' or (r['day']=='20130813' and r['case']=='real_c'):print(r)
if __name__=='__main__':main()
