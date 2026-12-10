"""Summarize paired destination-ranking runs after independent replay."""
import csv
import json
from pathlib import Path

from evaluate_lad_overload_onsets import DATA, ROOT, digest

OUTPUT = DATA / 'evacuation_ranking'


def main():
    plan = json.loads((OUTPUT / 'plan.json').read_text())
    for name, expected in plan['sources'].items():
        assert digest(ROOT / 'scripts/research' / name) == expected, name
    cases = []
    for day, case in [('20110420', 'apr20'), ('20110409', 'apr09')]:
        runs = {arm: DATA / f'online_holdout_{day}/evacuation_{case}_{arm}'
                for arm in ('current', 'rank')}
        checks = json.loads((OUTPUT / f'{case}_checks.json').read_text())
        counts = checks['counts']
        assert checks['max_trend_replay_difference'] == 0 and counts['blend_forecasts'] > 0
        assert not counts.get('destination_checks') and not counts.get('overload_warnings')
        outcomes = {}
        for arm, run in runs.items():
            with (run / 'experiments.csv').open(newline='') as stream:
                row = next(row for row in csv.DictReader(stream) if row['policy'] == 'LR')
            outcomes[arm] = dict(energy_kwh=float(row['energy_kwh']),
                                 powered_host_hours=float(row['active_host_hours']),
                                 cpu_work_loss_percent=100 * float(row['unmet_demand']),
                                 migrations=int(row['migrations']))
        delta = {key: value - outcomes['current'][key] for key, value in outcomes['rank'].items()}
        cases.append(dict(case=case, outcomes=outcomes, forecast_minus_current=delta,
                          exact_forecast_replays=counts['blend_forecasts']))
        print(case, delta)
    (OUTPUT / 'summary.json').write_text(json.dumps(dict(scope=plan['scope'], cases=cases), indent=2) + '\n')


if __name__ == '__main__':
    main()
