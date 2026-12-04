"""Frozen90%headroom study; do not hide cases or shared policy contribution."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';evidence=base/'fluid_cpu';plan=json.loads((evidence/'headroom90_plan.json').read_text())
 for p,digest in plan['sources'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest
 rows=[];calls=0
 for day in ('20110420','20110409'):
  controls=None
  for mode in ('current','blend_lad'):
   run=base/f'online_holdout_{day}/headroom90_v1_{mode}';x=json.loads((evidence/f'headroom90_v1_{day}_{mode}_checks.json').read_text());assert x['max_trend_replay_difference']==0;calls+=x['counts'].get('blend_forecasts',0)
   values=list(csv.DictReader((run/'experiments.csv').open()))
   if controls is None:controls=values[:2]
   else:assert controls==values[:2]
   for r in values:
    if mode!='current' and r['policy']!='LR':continue
    rows.append(dict(day=day,model=mode if r['policy']=='LR' else r['policy'],energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
 result=dict(scope='Single preregistered90% threshold on examined inputs; continuous work loss is not application SLA. Do not credit shared headroom/packing changes to prediction alone.',policy_runs=12,exact_forecasts=calls,rows=rows)
 (evidence/'headroom90_summary.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
