"""Explain the energy change in the matched VM-selection runs."""
import csv
import gzip
import json
import math
import re
from collections import Counter
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / 'results/predictor_investigation'
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')


def audit(run, *, include_empty_periods=False):
    with (run / 'experiments.csv').open() as stream:
        row = next(row for row in csv.DictReader(stream) if row['policy'] == 'LR')
    initial = {}
    transfers = []
    ledger = None
    active = False
    with gzip.open(run / 'simulation.log.gz', 'rt') as stream:
        for raw in stream:
            line = ANSI.sub('', raw).strip()
            kind, _, body = line.partition(' ')
            if kind not in ('CASE_START', 'FLUID_WORK_SLICE', 'MIGRATION_AUDIT', 'FLUID_WORK_AUDIT'):
                continue
            fields = dict(item.split('=', 1) for item in body.split())
            if kind == 'CASE_START':
                active = fields['scenario'] == 'heavy' and fields['policy'] == 'LR'
            elif active and kind == 'FLUID_WORK_SLICE':
                initial.setdefault(fields['vm'], (fields['host'], float(fields['from'])))
            elif active and kind == 'MIGRATION_AUDIT':
                transfers.append((float(fields['finish']), fields['vm'], fields['source'], fields['destination']))
            elif active and kind == 'FLUID_WORK_AUDIT':
                ledger = fields

    assert ledger is not None and len(transfers) == int(row['migrations'])
    assert len(initial) == int(row['vms_created'])
    if transfers:
        assert max(start for _, start in initial.values()) < min(t for t, *_ in transfers)
    owners = {vm: host for vm, (host, _) in initial.items()}
    resident_counts = Counter(owners.values())
    empty_events = 0
    # Group transfers with the same logged finish time (millisecond resolution).
    # Ownership stays on the source until transfer completion.
    occupied_seconds = 0.
    previous = 0.
    empty_since = {}
    empty_periods = []
    for finish, batch in groupby(sorted(transfers, key=lambda t: t[0]), key=lambda t: t[0]):
        occupied_seconds += sum(count > 0 for count in resident_counts.values()) * (finish - previous)
        before = resident_counts.copy()
        completed = list(batch)
        for _, vm, source, destination in completed:
            assert owners[vm] == source, (run.name, vm, source, owners[vm])
            owners[vm] = destination
            resident_counts[source] -= 1
            resident_counts[destination] += 1
        empty_events += sum(before[h] > 0 and count == 0 for h, count in resident_counts.items())
        if include_empty_periods:
            for host, count in resident_counts.items():
                if before[host] > 0 and count == 0:
                    empty_since[host] = (finish, [vm for _, vm, source, _ in completed if source == host])
                elif count > 0 and host in empty_since:
                    start, vms = empty_since.pop(host)
                    empty_periods.append(dict(host=host, start=start, end=finish, seconds=finish-start,
                                              departed_vms=vms, still_empty_at_end=False))
        previous = finish
    end = float(row['end_time_s'])
    occupied_seconds += sum(count > 0 for count in resident_counts.values()) * (end - previous)
    for host, (start, vms) in empty_since.items():
        empty_periods.append(dict(host=host, start=start, end=end, seconds=end-start,
                                  departed_vms=vms, still_empty_at_end=True))

    energy_j = float(row['energy_j'])
    work_energy_j = 75 / 8000 * float(ledger['deliveredMI'])
    powered_hours = (energy_j - work_energy_j) / (175 * 3600)
    assert math.isclose(energy_j, float(ledger['energyFromWorkJ']), abs_tol=.11)
    assert math.isclose(powered_hours, float(row['active_host_hours']), abs_tol=.000051)
    result = dict(energy_kwh=energy_j / 3.6e6, powered_host_hours=powered_hours,
                base_energy_kwh=(energy_j - work_energy_j) / 3.6e6,
                work_energy_kwh=work_energy_j / 3.6e6, emptied_source_events=empty_events,
                occupied_host_hours=occupied_seconds / 3600, migrations=len(transfers))
    if include_empty_periods:
        assert len(empty_periods) == empty_events
        result['empty_periods'] = empty_periods
    return result


def main():
    rows = []
    for day in ('20110420', '20110409'):
        folder = RESULTS / f'online_holdout_{day}'
        current = audit(folder / 'stepselection_current')
        decline = audit(folder / 'stepselection_decline')
        rows.append(dict(day=day, current=current, decline=decline,
                         decline_minus_current={key: decline[key] - current[key] for key in current}))
    result = dict(scope='Retrospective decomposition of examined heavy development runs.',
                  occupancy_note='Transfers reconstruct resident occupancy from first work slices. Initial residents are treated as present at time zero. Empty-source completions are not direct power-off events.',
                  energy_note='The fluid model charges 175 W per active host plus 75/8000 joules per delivered MI. Power time is reconstructed from total energy and delivered work and checked against active_host_hours.',
                  rows=rows)
    output = RESULTS / 'step_selection_validation/energy_mechanism.json'
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
