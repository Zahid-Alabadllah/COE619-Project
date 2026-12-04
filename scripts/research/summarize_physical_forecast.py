"""Verify physical-forecast limit development outcomes and matched controls."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';e=base/'fluid_cpu';plan=json.loads((e/'physical_forecast_plan.json').read_text())
 for p,h in plan['sources'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
 rows=[];count=0
 for day,label,name,control in [('20110420','physical_forecast_v1','20110420','review95_v1_current'),('20110409','physical_forecast_v1','20110409','review95_v1_current'),('20110420','physical_forecast_v1_ramp','ramp','review95_validation_ramp_current')]:
  values=list(csv.DictReader((base/f'online_holdout_{day}/{label}/experiments.csv').open()));old=list(csv.DictReader((base/f'online_holdout_{day}/{control}/experiments.csv').open()));assert values[:2]==old[:2]
  check=json.loads((e/f'physical_forecast_v1_{name}_checks.json').read_text());assert check['max_trend_replay_difference']==0;count+=check['counts']['blend_forecasts']
  if name=='ramp':
   differences={k for a,b in zip(values,old) for k in a if a[k]!=b[k]};assert differences=={'lr_predictions'},differences
  for r in values:rows.append(dict(case=name,model=r['policy'],energy_kwh=float(r['energy_kwh']),work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
 out=e/'physical_forecast_summary.json';assert not out.exists();out.write_text(json.dumps(dict(scope='Development reused inputs. Reactive95/admission95, forecast risk100, same sharedreview/resources. No new validation or universalwinclaim.',policy_runs=9,exact_forecasts=count,ramp_all_outcome_fields_equal_reactive=True,ramp_diagnostic_difference='Only lr_predictions counter differs; no changes to measured outcomes or predictive trigger count.',rows=rows),indent=2)+'\n');print('All measured ramp outcomes match; only expected prediction-call counter differs')
if __name__=='__main__':main()
