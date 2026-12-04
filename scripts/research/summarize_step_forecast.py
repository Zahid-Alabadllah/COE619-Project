"""Reproduce causal step-rule development summary, including negative controls."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';e=base/'fluid_cpu';plan=json.loads((e/'step_forecast_plan.json').read_text());rows=[];calls=checks=0
 for f,h in plan['sources'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
 for day,label,key,control in [('20110420','step_forecast_v1','20110420','review95_v1_current'),('20110409','step_forecast_v1','20110409','review95_v1_current'),('20110420','step_forecast_v1_ramp','ramp','review95_validation_ramp_current')]:
  values=list(csv.DictReader((base/f'online_holdout_{day}/{label}/experiments.csv').open()));old=list(csv.DictReader((base/f'online_holdout_{day}/{control}/experiments.csv').open()));assert values[:2]==old[:2]
  x=json.loads((e/f'step_forecast_v1_{key}_checks.json').read_text());assert x['max_trend_replay_difference']==0;calls+=x['counts']['blend_forecasts'];checks+=x['counts']['step_limit_checks']
  if key=='ramp':assert {k for a,b in zip(values,old) for k in a if a[k]!=b[k]}=={'lr_predictions'}
  for r in values:rows.append(dict(case=key,model=r['policy'],energy_kwh=float(r['energy_kwh']),work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
 result=dict(scope='Development on examined cases; independent causal-observation rule replay, no fresh validation.',policy_runs=9,exact_forecasts=calls,exact_step_decisions=checks,ramp_outcomes_equal_reactive=True,rows=rows)
 assert result==json.loads((e/'step_forecast_summary.json').read_text());print('Step-rule summary reproduced exactly')
if __name__=='__main__':main()
