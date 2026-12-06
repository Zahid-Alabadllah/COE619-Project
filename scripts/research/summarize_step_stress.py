"""Verify frozen stress runs and report every candidate/control outcome."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'results/predictor_investigation/step_stress_validation'

def main():
    plan = json.loads((OUT/'plan.json').read_text())
    for name, digest in plan['sources'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
    rows, comparisons = [], []
    forecasts = decisions = 0
    for case in plan['workloads']:
        provenance = json.loads((OUT/case/'provenance.json').read_text())
        for name, digest in provenance['derived_trace_sha256'].items():
            assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
        arms = {}
        for mode in ('current','blend_lad'):
            run = ROOT/f'results/predictor_investigation/online_holdout_20110420/stepstress_{case}_{mode}'
            output = OUT/f'{case}_{mode}_checks.json'
            command = [sys.executable, str(ROOT/'scripts/research/check_capacity_model.py'), str(run), '--output', str(output)]
            if mode == 'blend_lad':
                command += ['--control',str(run.parent/f'stepstress_{case}_current')]
            subprocess.run(command,check=True,cwd=ROOT)
            checks = json.loads(output.read_text())
            assert checks['max_trend_replay_difference'] == 0
            forecasts += checks['counts'].get('blend_forecasts',0)
            decisions += checks['counts'].get('step_limit_checks',0)
            values = list(csv.DictReader((run/'experiments.csv').open()))
            assert len(values)==3
            arms[mode] = {r['policy']:r for r in values}
            for r in values:
                rows.append(dict(case=case,arm=mode,policy=r['policy'],energy_kwh=float(r['energy_kwh']),
                                 cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations'])))
        candidate = arms['blend_lad']['LR']
        for name, baseline in [('current95',arms['current']['LR']),('THR',arms['current']['THR']),('IQR',arms['current']['IQR'])]:
            comparisons.append(dict(case=case,reference=name,
                energy_change_percent=100*(float(candidate['energy_kwh'])/float(baseline['energy_kwh'])-1),
                cpu_work_loss_change_percentage_points=100*(float(candidate['unmet_demand'])-float(baseline['unmet_demand'])),
                migration_change=int(candidate['migrations'])-int(baseline['migrations'])))
    summary=dict(scope=plan['scope'],policy_runs=len(rows),exact_forecast_replays=forecasts,step_limit_checks=decisions,
                 rows=rows,comparisons=comparisons,
                 limitations='Constructed stress tests, not independent real-world datasets; CPU-work loss is our simulation metric, not a guaranteed application SLA. THR/IQR comparisons do not isolate forecasting.')
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(comparisons,indent=2))

if __name__=='__main__':
    main()
