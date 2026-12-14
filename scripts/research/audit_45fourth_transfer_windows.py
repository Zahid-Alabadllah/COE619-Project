"""Compare screened plans with the recorded migrations that might interrupt them."""
import gzip
import json
from statistics import median

from audit_selection_energy import ANSI, RESULTS, audit


def recorded_transfers(run):
    active = False
    transfers = []
    with gzip.open(run / 'simulation.log.gz', 'rt') as stream:
        for raw in stream:
            kind, _, body = ANSI.sub('', raw).strip().partition(' ')
            if kind == 'CASE_START':
                active = 'policy=LR' in body and 'scenario=heavy' in body
            elif active and kind == 'MIGRATION_AUDIT':
                fields = dict(item.split('=', 1) for item in body.split())
                transfers.append((float(fields['start']), float(fields['finish']),
                                  int(fields['source']), int(fields['destination'])))
    return sorted(transfers)


def main():
    output = RESULTS / 'azure_day4'
    screened = json.loads((output / '45fourth_sequential_screen.json').read_text())
    results = {}
    for day, rows in screened.items():
        run = RESULTS / f'online_holdout_{day}' / 'unseen_45fourth'
        transfers = recorded_transfers(run)
        observed = audit(run, include_empty_periods=True)
        assert len(transfers) == observed['migrations']
        empty_periods = sorted(observed['empty_periods'], key=lambda event: event['start'])
        duration = median(finish - start for start, finish, _, _ in transfers)
        candidates = []
        for row in rows:
            plan = row['fits_actual_next_reading']
            if plan is None:
                continue
            start = row['minute'] * 60
            finish = start + len(plan['moves']) * duration
            touched = {host for _, donor, receiver in plan['moves'] for host in (donor, receiver)}
            next_touch = next((begin for begin, end, donor, receiver in transfers
                               if end > start and touched.intersection((donor, receiver))), None)
            next_empty = next((event['start'] for event in empty_periods
                               if int(event['host']) == plan['source'] and event['start'] >= start), None)
            candidates.append(dict(minute=row['minute'], source=plan['source'], moves=plan['moves'],
                                   estimated_finish=round(finish, 3), next_recorded_transfer=next_touch,
                                   transfer_window_clear=next_touch is None or finish <= next_touch,
                                   next_recorded_source_empty=next_empty))
        results[day] = dict(observed_median_transfer_seconds=round(duration, 3), candidates=candidates)
    (output / '45fourth_transfer_windows.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
