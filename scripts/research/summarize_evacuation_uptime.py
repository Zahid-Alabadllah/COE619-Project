"""Compare actual powered time and reconstructed empty periods in paired runs."""
import csv
import json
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
    cases = []
    for day, case in [('20110420', 'apr20'), ('20110409', 'apr09')]:
        folder = RESULTS / f'online_holdout_{day}'
        control = measures(folder / f'evacuation_{case}_current')
        treatment = measures(folder / f'evacuation_{case}_uptime')
        checks = json.loads((OUTPUT / f'{case}_checks.json').read_text())
        counts = checks['counts']
        assert checks['max_trend_replay_difference'] == 0 and counts['blend_forecasts'] > 0
        assert not counts.get('destination_checks') and not counts.get('overload_warnings')
        delta = {key: value - control[key] for key, value in treatment.items() if key != 'empty_periods'}
        cases.append(dict(case=case, current=control, uptime=treatment, uptime_minus_current=delta,
                          exact_forecast_replays=counts['blend_forecasts']))
        print(case, delta)
    result = dict(scope='Two examined workloads. Powered hours from the verified energy/work ledger. Empty intervals reconstruct residency from completed transfers, not power-state events.',
                  cases=cases)
    (OUTPUT / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
