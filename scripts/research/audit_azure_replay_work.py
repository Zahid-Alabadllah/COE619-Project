"""Locate extra CPU shortfall in an Azure replay relative to its unchanged policy."""
import argparse
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path

from audit_selection_energy import ANSI, RESULTS


def read_loss(run):
    bins = defaultdict(float)
    active = False
    with gzip.open(run / 'simulation.log.gz', 'rt') as stream:
        for raw in stream:
            kind, _, body = ANSI.sub('', raw).strip().partition(' ')
            if kind == 'CASE_START':
                active = 'policy=LR' in body and 'scenario=heavy' in body
            if not active or kind not in ('FLUID_WORK_SLICE', 'FLUID_WORK_AUDIT'):
                continue
            row = dict(field.split('=', 1) for field in body.split())
            if kind == 'FLUID_WORK_AUDIT':
                total = float(row['offeredMI']) - float(row['deliveredMI'])
                assert math.isclose(sum(bins.values()), total, abs_tol=0.05)
                return bins
            start, stop, demand, allocated = (float(row[key]) for key in ('from', 'to', 'demand', 'allocation'))
            if allocated >= demand:
                continue
            for bucket in range(int(start // 300), math.ceil(stop / 300)):
                elapsed = min(stop, (bucket + 1) * 300) - max(start, bucket * 300)
                bins[bucket] += elapsed * (demand - allocated)
    raise ValueError(f'Missing LR work ledger in {run}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('day')
    parser.add_argument('replay')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    folder = RESULTS / f'online_holdout_{args.day}'
    reference = read_loss(folder / 'unseen_45fourth')
    replay = read_loss(folder / args.replay)
    rows = [dict(minute=5 * bucket, reference_mi=reference[bucket], replay_mi=replay[bucket],
                 difference_mi=replay[bucket] - reference[bucket])
            for bucket in sorted(reference.keys() | replay.keys())]
    args.output.write_text(json.dumps(rows, indent=2) + '\n')


if __name__ == '__main__':
    main()
