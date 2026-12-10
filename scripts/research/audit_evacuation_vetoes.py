"""Check whether rejected hypothetical destinations would exceed CPU capacity."""
import csv
import gzip
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'results/predictor_investigation'


def fields(line):
    return dict(word.split('=', 1) for word in line.split()[1:])


def audit(run):
    with (run / 'metric_audit/heavy-LR-vms.csv').open(newline='') as stream:
        vms = {row['vm']: (float(row['capacity_mips']),
                         [float(x) / 100 for x in (ROOT / row['trace']).read_text().split()])
               for row in csv.DictReader(stream)}
    bins = {}
    events = Counter()
    last_group = None
    with gzip.open(run / 'simulation.log.gz', 'rt') as stream:
        for line in stream:
            if line.startswith('FORECAST_STEP_LIMIT '):
                last_group = fields(line)
            elif line.startswith('DESTINATION_RISK '):
                decision = fields(line)
                assert decision['evacuation'] == 'true'
                assert last_group is not None
                assert (decision['time'], decision['host']) == (last_group['time'], last_group['host'])
                group = tuple(last_group['vms'].split(';'))
                assert decision['vm'] in group
                if decision['accepted'] == 'false':
                    issue = int(float(decision['time']) // 300)
                    if issue + 1 < 288:
                        actual = sum(vms[vm][0] * vms[vm][1][issue + 1] for vm in group) / 8000
                        category = ('above_physical_capacity' if actual > 1 + 1e-12 else
                                    'above_95_percent_only' if actual > .95 + 1e-12 else 'at_or_below_95_percent')
                        events[category] += 1
                        bins[(issue, group)] = category
                    else:
                        events['target_after_run'] += 1
                last_group = None
    return dict(rejected_attempts=dict(events), unique_rejected_bin_groups=dict(Counter(bins.values())))


def main():
    cases = {case: audit(DATA / f'online_holdout_{day}/evacuation_{case}_blend_lad')
             for case, day in [('apr20', '20110420'), ('apr09', '20110409'), ('ramp', '20110420')]}
    output = dict(scope='Hypothetical destination groups from the forecast run. Sum exogenous VM demand in the next bin under fixed membership. This does not establish where those VMs would actually have ended up or what losses a veto prevented.',
                  cases=cases)
    (DATA / 'evacuation_forecast/veto_audit.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(cases, indent=2))


if __name__ == '__main__':
    main()
