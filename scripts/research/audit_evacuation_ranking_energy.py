"""Reconstruct how long each server stayed empty after a completed move."""
import json
from collections import defaultdict

from audit_selection_energy import RESULTS, audit


def main():
    cases = []
    for day, case in [('20110420', 'apr20'), ('20110409', 'apr09')]:
        runs = {arm: audit(RESULTS / f'online_holdout_{day}/evacuation_{case}_{arm}',
                           include_empty_periods=True) for arm in ('current', 'rank')}
        empty_hours = {}
        for arm, row in runs.items():
            total = defaultdict(float)
            for period in row['empty_periods']:
                total[period['host']] += period['seconds'] / 3600
            empty_hours[arm] = total
        hosts = sorted(set(empty_hours['current']) | set(empty_hours['rank']))
        current, rank = runs['current'], runs['rank']
        cases.append(dict(case=case, runs=runs,
                          empty_hours_change_by_host={host: empty_hours['rank'][host] - empty_hours['current'][host]
                                                      for host in hosts}))
        print(case, 'powered-hours change', rank['powered_host_hours'] - current['powered_host_hours'],
              'occupied-hours change', rank['occupied_host_hours'] - current['occupied_host_hours'])
        for arm, row in runs.items():
            print(arm, 'emptied sources', row['emptied_source_events'],
                  'total hours after emptying', round(sum(empty_hours[arm].values()), 4),
                  'longest empty interval in minutes', round(max(p['seconds'] for p in row['empty_periods']) / 60, 2))
    output = dict(scope='Examined development runs; reconstructed from resident VM ownership after completed transfers.',
                  limitation='Empty after migration is not the same as powered off. Hosts initially empty are excluded from interval counts; active hours use the verified energy and delivered-work totals.',
                  cases=cases)
    path = RESULTS / 'evacuation_ranking/energy_mechanism.json'
    path.write_text(json.dumps(output, indent=2) + '\n')


if __name__ == '__main__':
    main()
