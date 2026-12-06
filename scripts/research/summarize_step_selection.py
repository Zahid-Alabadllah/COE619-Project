"""Verify matched VM-selection arms without changing model or admission rules."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'results/predictor_investigation'
OUT=DATA/'step_selection_validation'

def main():
    plan=json.loads((OUT/'plan.json').read_text())
    for name,digest in plan['sources'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
    rows=[];comparisons=[];forecasts=0
    for day in plan['days']:
        arms={}
        for selection in ['current','decline']:
            run=DATA/f'online_holdout_{day}/stepselection_{selection}'
            output=OUT/f'{day}_{selection}_checks.json'
            command=[sys.executable,str(ROOT/'scripts/research/check_capacity_model.py'),str(run),'--output',str(output),'--control',str(run.parent/'step_forecast_v1')]
            subprocess.run(command,check=True,cwd=ROOT)
            check=json.loads(output.read_text());assert check['max_trend_replay_difference']==0
            forecasts+=check['counts']['blend_forecasts']
            values=list(csv.DictReader((run/'experiments.csv').open()));assert len(values)==3
            arms[selection]=next(r for r in values if r['policy']=='LR')
            for r in values:
                rows.append(dict(day=day,selection=selection,policy=r['policy'],energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
        mmt=next(r for r in csv.DictReader((DATA/f'online_holdout_{day}/step_forecast_v1/experiments.csv').open()) if r['policy']=='LR')
        candidate=arms['decline']
        for name,reference in [('current_selection',arms['current']),('mmt_selection',mmt)]:
            comparisons.append(dict(day=day,reference=name,energy_change_percent=100*(float(candidate['energy_kwh'])/float(reference['energy_kwh'])-1),cpu_work_loss_change_percentage_points=100*(float(candidate['unmet_demand'])-float(reference['unmet_demand'])),migration_change=int(candidate['migrations'])-int(reference['migrations'])))
    summary=dict(scope=plan['scope'],policy_runs=len(rows),exact_forecasts=forecasts,rows=rows,comparisons=comparisons)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(comparisons,indent=2))

if __name__=='__main__':main()
