"""Verify and report all prospective synthetic validation outcomes."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';root=base/'review95_synthetic_validation';plan=json.loads((root/'plan.json').read_text());rows=[];forecasts=0
 for p,h in plan['sources'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
 for case in ('flat','ramp','pulse'):
  provenance=json.loads((root/case/'provenance.json').read_text())
  for p,h in provenance['derived_trace_sha256'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
  control=None
  for mode in ('current','blend_lad'):
   run=base/f'online_holdout_20110420/review95_validation_{case}_{mode}';metadata=json.loads((run/'run.json').read_text(encoding='utf-8-sig'));assert metadata['workload_kind']=='frozen_synthetic_validation' and metadata['case_labels']['heavy']=='Synthetic '+case
   check=json.loads((root/f'{case}_{mode}_checks.json').read_text());assert check['max_trend_replay_difference']==0;forecasts+=check['counts'].get('blend_forecasts',0)
   values=list(csv.DictReader((run/'experiments.csv').open()))
   if control is None:control=values[:2]
   else:assert control==values[:2]
   for r in values:
    if mode=='blend_lad' and r['policy']!='LR':continue
    rows.append(dict(scenario=case,model=mode if r['policy']=='LR' else r['policy'],energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
 out=root/'summary.json';assert not out.exists();out.write_text(json.dumps(dict(scope='Prospective fixed constructed synthetic validation, not new real data. Model and traces unchanged; report all cases. Energy benefit of forecasting isolated by current95 control, not just THR/IQR.',policy_runs=18,exact_forecasts=forecasts,rows=rows),indent=2)+'\n')
 print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
