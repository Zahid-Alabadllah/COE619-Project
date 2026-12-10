"""Compare actual powered time and reconstructed empty periods in paired runs."""
import csv
import hashlib
import json
import sys
from audit_selection_energy import RESULTS, ROOT, audit

OUTPUT = RESULTS / 'evacuation_uptime'


def measures(run):
    verified = audit(run, include_empty_periods=True)
    with (run / 'experiments.csv').open(newline='') as stream:
        row = next(row for row in csv.DictReader(stream) if row['policy'] == 'LR')
    verified['cpu_work_loss_percent'] = 100 * float(row['unmet_demand'])
    verified['post_migration_empty_hours'] = sum(p['seconds'] for p in verified['empty_periods']) / 3600
    return verified


def main():
    plan_score = sys.argv[1:] == ['--plan-score']
    stress = sys.argv[1:] == ['--plan-score-stress']
    output = RESULTS / 'evacuation_plan_score' if plan_score or stress else OUTPUT
    treatment_label = 'planscore' if plan_score else 'uptime'
    cases = []
    workloads = [('20110420', case) for case in ('sync_ramp', 'steps', 'bursts')] if stress else [
        ('20110420', 'apr20'), ('20110409', 'apr09')]
    if stress:
        plan = json.loads((output / 'stress_plan.json').read_text())
        for name, expected in plan['source_sha256'].items():
            assert hashlib.sha256((ROOT / 'scripts/research' / name).read_bytes()).hexdigest() == expected
        for case, expected in plan['manifests'].items():
            manifest = RESULTS / 'step_stress_validation' / case / 'manifests/heavy.txt'
            assert hashlib.sha256(manifest.read_bytes()).hexdigest() == expected
    for day, case in workloads:
        folder = RESULTS / f'online_holdout_{day}'
        control = measures(folder / (f'stepstress_{case}_current' if stress else f'evacuation_{case}_current'))
        treatment = measures(folder / (f'planscore_stress_{case}' if stress else f'evacuation_{case}_{treatment_label}'))
        checks = json.loads((output / (f'stress_{case}_checks.json' if stress else f'{case}_checks.json')).read_text())
        counts = checks['counts']
        assert checks['max_trend_replay_difference'] == 0
        if not stress:
            assert counts['blend_forecasts'] > 0
        assert not counts.get('destination_checks') and not counts.get('overload_warnings')
        delta = {key: value - control[key] for key, value in treatment.items() if key != 'empty_periods'}
        row = dict(case=case, current=control, exact_forecast_replays=counts.get('blend_forecasts', 0))
        label = 'planscore' if stress else treatment_label
        row[label] = treatment
        row[label + '_minus_current'] = delta
        if plan_score or stress:
            row['plan_comparisons'] = counts.get('plan_comparisons', 0)
            row['changed_plans'] = counts.get('changed_plans', 0)
            print(case, 'changed plans', row['changed_plans'], 'of', row['plan_comparisons'])
        cases.append(row)
        print(case, delta)
    scope = 'Three previously examined constructed stress workloads.' if stress else 'Two examined workloads.'
    result = dict(scope=scope+' Powered hours from the verified energy/work ledger. Empty intervals reconstruct residency from completed transfers, not power-state events.',
                  cases=cases)
    name = 'stress_summary.json' if stress else 'summary.json'
    (output / name).write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
