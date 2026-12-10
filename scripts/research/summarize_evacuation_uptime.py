"""Compare actual powered time and reconstructed empty periods in paired runs."""
import csv
import json
import sys
from audit_selection_energy import RESULTS, audit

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
    output = RESULTS / 'evacuation_plan_score' if plan_score else OUTPUT
    treatment_label = 'planscore' if plan_score else 'uptime'
    cases = []
    for day, case in [('20110420', 'apr20'), ('20110409', 'apr09')]:
        folder = RESULTS / f'online_holdout_{day}'
        control = measures(folder / f'evacuation_{case}_current')
        treatment = measures(folder / f'evacuation_{case}_{treatment_label}')
        checks = json.loads((output / f'{case}_checks.json').read_text())
        counts = checks['counts']
        assert checks['max_trend_replay_difference'] == 0 and counts['blend_forecasts'] > 0
        assert not counts.get('destination_checks') and not counts.get('overload_warnings')
        delta = {key: value - control[key] for key, value in treatment.items() if key != 'empty_periods'}
        row = dict(case=case, current=control, exact_forecast_replays=counts['blend_forecasts'])
        row[treatment_label] = treatment
        row[treatment_label + '_minus_current'] = delta
        if plan_score:
            row['plan_comparisons'] = counts['plan_comparisons']
            row['changed_plans'] = counts.get('changed_plans', 0)
            print(case, 'changed plans', row['changed_plans'], 'of', row['plan_comparisons'])
        cases.append(row)
        print(case, delta)
    result = dict(scope='Two examined workloads. Powered hours from the verified energy/work ledger. Empty intervals reconstruct residency from completed transfers, not power-state events.',
                  cases=cases)
    (output / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
