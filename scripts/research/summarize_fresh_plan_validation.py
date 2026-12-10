"""Compare fresh-workload simulations using checked traces and power ledgers."""
import hashlib
import json

from summarize_evacuation_uptime import RESULTS, ROOT, measures

OUT = RESULTS / 'evacuation_fresh_validation'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    plan = json.loads((OUT / 'plan.json').read_text())
    for name, expected in plan['source_sha256'].items():
        assert sha(ROOT / 'scripts/research' / name) == expected
    rows = []
    for case in ('rnd_new_vms', 'staggered_plateaus'):
        provenance = json.loads((OUT / case / 'provenance.json').read_text())
        for path, expected in provenance['derived_trace_sha256'].items():
            assert sha(ROOT / path) == expected
        arms = {}
        checks = {}
        arm_metadata = {}
        for arm in ('current', 'planscore'):
            run = RESULTS / f'online_holdout_20110420/fresh_{case}_{arm}'
            arm_metadata[arm] = json.loads((run / 'run.json').read_text())
            assert arm_metadata[arm]['forecast_evacuation_only']
            arms[arm] = measures(run)
            check = json.loads((OUT / f'{case}_{arm}_checks.json').read_text())
            assert check['max_trend_replay_difference'] == 0
            checks[arm] = check['counts']
            assert not checks[arm].get('overload_warnings') and not checks[arm].get('destination_checks')
        for key in ('workload_provenance_sha256', 'risk_threshold', 'vm_selection',
                    'post_transfer_review', 'observation_mode', 'idle_shutdown_seconds'):
            assert arm_metadata['current'][key] == arm_metadata['planscore'][key]
        delta = {key: value - arms['current'][key] for key, value in arms['planscore'].items()
                 if key != 'empty_periods'}
        win = (delta['powered_host_hours'] < -1e-7 and delta['energy_kwh'] < -1e-7
               and delta['cpu_work_loss_percent'] <= 1e-10)
        rows.append(dict(case=case, arms=arms, delta=delta, meets_all_three=win, checks=checks))
        print(case, delta, 'changed_plans', checks['planscore'].get('changed_plans', 0), 'win', win)
    (OUT / 'summary.json').write_text(json.dumps(dict(scope=plan['scope'], rows=rows), indent=2) + '\n')


if __name__ == '__main__':
    main()
