"""Summarize fixed cautious integration cases, without selecting favorable rows."""
import csv,json,hashlib
from pathlib import Path
from evaluate_ar1_accuracy import CODE

def main():
 root=CODE/'results/predictor_investigation';evidence=root/'fluid_cpu';plan=json.loads((evidence/'cautious_integration_plan.json').read_text())
 for name,digest in plan['sources'].items():assert hashlib.sha256((CODE/name).read_bytes()).hexdigest()==digest
 rows=[];predictions=0
 for day,case in plan['cases']:
  run=root/f'online_holdout_{day}/cautious_v1_{case}';checks=json.loads((evidence/f'cautious_v1_{day}_{case}_checks.json').read_text());assert checks['max_trend_replay_difference']==0;predictions+=checks['counts']['blend_forecasts']
  new=list(csv.DictReader((run/'experiments.csv').open()));old=[r for r in csv.DictReader((root/f'online_holdout_{day}/blend_bins_v2_full/experiments.csv').open()) if r['scenario']==case]
  control=[r for r in csv.DictReader((root/f'online_holdout_{day}/blend_complete_v1_current/experiments.csv').open()) if r['scenario']==case]
  assert new[:2]==old[:2]==control[:2]
  for label,data in [('cautious',new),('prior_blend',old),('matched_current',control)]:
   r=data[-1];rows.append(dict(day=day,case=case,arm=label,energy_kwh=float(r['energy_kwh']),migrations=int(r['migrations']),cpu_work_deficit_percent=100*float(r['unmet_demand'])))
 assert not (CODE/'target/meeting-build/classes/kfupm/coe619/CpuForecastBlend.class').exists()
 result=dict(scope='Four fixed examined integration cases, no independent energy validation. Compare all outcomes; repeated model calls not independent predictions.',policy_runs=12,forecast_replays=predictions,reactive_rows_identical=True,frozen_sources_unchanged=True,rows=rows)
 (evidence/'cautious_integration_summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
