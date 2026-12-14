"""Measure observed demand after each proposed evacuation, with placement held fixed."""
import json

from audit_selection_energy import ROOT, RESULTS


def main():
    output = RESULTS / 'azure_day4'
    windows = json.loads((output / '45fourth_transfer_windows.json').read_text())
    results = {}
    for day, data in windows.items():
        folder = RESULTS / f'online_holdout_{day}'
        paths = (folder / 'manifests/heavy.txt').read_text().splitlines()
        demand = [[20 * float(value) for value in (ROOT / path).read_text().splitlines()] for path in paths]
        screen = json.loads((output / f'{day}_placement_screen.json').read_text())
        snapshots = {row['minute']: row['residents'] for row in screen['45fourth']['points']}
        results[day] = []
        for candidate in data['candidates']:
            minute = candidate['minute']
            residents = {int(host): list(vms) for host, vms in snapshots[minute].items()}
            for vm, source, target in candidate['moves']:
                residents[source].remove(vm)
                residents[target].append(vm)
            assert not residents[candidate['source']]
            observations = []
            for offset in range(0, 31, 5):
                index = (minute + offset) // 5
                loads = {host: sum(demand[vm][index] for vm in vms) for host, vms in residents.items()}
                busiest = max(loads, key=loads.get)
                observations.append(dict(offset=offset, host=busiest, demand_mips=round(loads[busiest], 3)))
            results[day].append(dict(minute=minute, source=candidate['source'],
                                     transfer_window_clear=candidate['transfer_window_clear'],
                                     observations=observations))
    (output / '45fourth_shutdown_headroom.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
