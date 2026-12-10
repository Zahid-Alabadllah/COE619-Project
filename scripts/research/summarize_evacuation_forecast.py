"""Verify the forecast-only evacuation comparison and summarize all outcomes."""
import csv
import gzip
import json
import subprocess
import sys
from pathlib import Path

from evaluate_lad_overload_onsets import digest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'results/predictor_investigation'
OUTPUT = DATA / 'evacuation_forecast'


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    plan = json.loads((OUTPUT / 'plan.json').read_text())
    for path, checksum in plan['sources'].items():
        assert digest(ROOT / path) == checksum, path
    results = []
    physical = sys.argv[1:] == ['--physical']
    for case, day, previous in [('apr20', '20110420', 'review95_v1_current'),
                                 ('apr09', '20110409', 'review95_v1_current'),
                                 ('ramp', '20110420', 'stepstress_sync_ramp_current')]:
        folder = DATA / f'online_holdout_{day}'
        if physical and case == 'ramp':
            continue
        control = folder / f'evacuation_{case}_current'
        outcomes = {}
        for mode in ('current', 'blend_lad', 'physical') if physical else ('current', 'blend_lad'):
            run = folder / f'evacuation_{case}_{mode}'
            metadata = json.loads((run / 'run.json').read_text())
            assert metadata['forecast_evacuation_only']
            assert metadata['risk_mode'] == ('blend_lad' if mode == 'physical' else mode)
            if mode == 'physical':
                assert metadata['forecast_rule'] == 'static' and metadata['forecast_risk_threshold'] == 1
                with gzip.open(run / 'simulation.log.gz', 'rt') as stream:
                    checks_logged = [line for line in stream if line.startswith('DESTINATION_RISK ')]
                assert checks_logged and all(' threshold=1.0 evacuation=true' in line for line in checks_logged)
            checks = OUTPUT / f'{case}_{mode}_checks.json'
            command = [sys.executable, str(ROOT / 'scripts/research/check_capacity_model.py'),
                       str(run), '--output', str(checks), '--control', str(control)]
            subprocess.run(command, check=True, cwd=ROOT)
            result = json.loads(checks.read_text())
            assert result['max_trend_replay_difference'] == 0
            rows = read_csv(run / 'experiments.csv')
            if mode == 'current':
                assert rows == read_csv(folder / previous / 'experiments.csv'), 'Current-demand control changed'
            candidate = next(row for row in rows if row['policy'] == 'LR')
            counts = result['counts']
            outcomes[mode] = dict(
                energy_kwh=float(candidate['energy_kwh']),
                cpu_work_loss_percent=100 * float(candidate['unmet_demand']),
                active_host_hours=float(candidate['active_host_hours']),
                migrations=int(candidate['migrations']),
                evacuation_plans=counts.get('evacuation_plans', 0),
                single_destination_plans=counts.get('single_destination_plans', 0),
                forecast_checks=counts.get('destination_checks', 0),
                forecast_rejections=counts.get('destination_rejections', 0),
                exact_forecast_replays=counts.get('blend_forecasts', 0),
            )
        earlier, later = outcomes['current'], outcomes['physical' if physical else 'blend_lad']
        results.append(dict(case=case, modes=outcomes,
                            forecast_minus_current={key: later[key] - earlier[key] for key in earlier}))
    name = 'physical_limit_summary.json' if physical else 'summary.json'
    (OUTPUT / name).write_text(json.dumps(dict(scope=plan['scope'], cases=results), indent=2) + '\n')
    for result in results:
        print(result['case'], result['forecast_minus_current'])


if __name__ == '__main__':
    main()
