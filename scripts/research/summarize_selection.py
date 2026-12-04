"""Matched selection ablation; preserve unfavorable cases and baseline controls."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';out=base/'fluid_cpu/selection_v1_summary.json';assert not out.exists();plan=json.loads((base/'fluid_cpu/selection_v1_plan.json').read_text())
 for p,digest in plan['sources'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest
 rows=[];calls=0
 for day in ('20110420','20110409'):
  original=[r for r in csv.DictReader((base/f'online_holdout_{day}/lad_complete_v1/experiments.csv').open()) if r['scenario']=='heavy']
  arms={'mmt':original}
  for mode in ('current','forecast'):
   run=base/f'online_holdout_{day}/selection_v1_{mode}';x=json.loads((base/f'fluid_cpu/selection_v1_{day}_{mode}_checks.json').read_text());assert x['max_trend_replay_difference']==0;calls+=x['counts']['blend_forecasts']
   values=list(csv.DictReader((run/'experiments.csv').open()));assert values[:2]==original[:2];arms[mode]=values
  for mode,values in arms.items():
   r=values[-1];rows.append(dict(day=day,selection=mode,energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
 assert not (ROOT/'target/meeting-build/classes/kfupm/coe619/CpuLadModel.class').exists()
 result=dict(scope='Examined two heavy cases; same LAD risk/destination rules, current versus future CPU-per-RAM VM selection only. Baselines unchanged. Not fresh validation, no acceptable SLA cutoff invented.',new_policy_runs=12,exact_forecast_calls=calls,rows=rows)
 out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
