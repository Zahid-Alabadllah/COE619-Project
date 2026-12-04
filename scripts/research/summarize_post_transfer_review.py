"""Reproduce shared post-transfer review comparison without overwriting evidence."""
import csv,gzip,re,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';e=base/'fluid_cpu';plan=json.loads((e/'post_transfer_review_plan.json').read_text());rows=[];count=0
 for p,h in plan['sources'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
 for day in ('20110420','20110409'):
  control=None
  for mode in ('current','blend_lad'):
   run=base/f'online_holdout_{day}/post_transfer_v1_{mode}';values=list(csv.DictReader((run/'experiments.csv').open()))
   if control is None:control=values[:2]
   else:assert control==values[:2]
   check=json.loads((e/f'post_transfer_v1_{day}_{mode}_checks.json').read_text());assert check['max_trend_replay_difference']==0;count+=check['counts'].get('blend_forecasts',0)
   events=[];policy=None
   for line in gzip.open(run/'simulation.log.gz','rt'):
    line=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',line)
    if line.startswith('CASE_START '):policy=dict(x.split('=',1) for x in line.split()[1:])['policy']
    elif line.startswith('POST_TRANSFER_REVIEW '):
     f=dict(x.split('=',1) for x in line.split()[1:]);assert float(f['due'])>float(f['time']) and float(f['raw_fraction'])>1;events.append(policy)
   for r in values:
    if mode=='blend_lad' and r['policy']!='LR':continue
    rows.append(dict(day=day,model=mode if r['policy']=='LR' else r['policy'],energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations']),review_events=events.count(r['policy'])))
 result=dict(scope='Shared post-transfer review timing on examined heavycases, allTHR/IQR rerun under same rule. Timing contributions must not be credited solely to forecast. Accounting unchanged.',policy_runs=12,exact_forecasts=count,rows=rows)
 recorded=json.loads((e/'post_transfer_review_summary.json').read_text());assert result==recorded,'Recorded summary differs';print('Reproduced shared review summary exactly')
if __name__=='__main__':main()
