"""Compare overload warnings in fixed VM groups, without simulating migrations."""
import hashlib
import json
from pathlib import Path

from lad_candidate import select

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'results/predictor_investigation'
OUTPUT = DATA / 'lad_overload_onsets'
CAPACITY = 8000
VM_CAPACITY = 2000
CASES = {
    'planetlab_april20': (DATA / 'online_holdout_20110420/manifests/heavy.txt', 'development'),
    'planetlab_april09': (DATA / 'online_holdout_20110409/manifests/heavy.txt', 'evaluation'),
    **{
        case: (DATA / f'step_stress_validation/{case}/manifests/heavy.txt', 'evaluation')
        for case in ('sync_ramp', 'steps', 'bursts')
    },
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def forecast_warning(baseline, current, previous, earlier):
    # Extend the smaller of two consecutive rises by one reading at most.
    rise = min(current - previous, previous - earlier)
    return baseline or (rise > 0 and current + rise > CAPACITY)


def evaluate(traces):
    point_forecasts = [[select(values, t) for t in range(288)] for values in traces]
    results = []
    for group_size in (5, 6):
        counts = {name: dict(caught=0, missed=0, false_alarms=0, correct_quiet=0)
                  for name in ('lad', 'lad_with_rise_check')}
        added_examples = []
        for start in range(len(traces)):
            group = [(start + offset) % len(traces) for offset in range(group_size)]
            observed = [VM_CAPACITY * sum(traces[vm][t] for vm in group) for t in range(288)]
            for t in range(40, 287):
                if observed[t] > CAPACITY:
                    continue
                actual = observed[t + 1] > CAPACITY
                predicted = VM_CAPACITY * sum(point_forecasts[vm][t] for vm in group)
                baseline = predicted > CAPACITY
                candidate = forecast_warning(baseline, observed[t], observed[t - 1], observed[t - 2])
                for name, warned in [('lad', baseline), ('lad_with_rise_check', candidate)]:
                    key = ('caught' if warned else 'missed') if actual else ('false_alarms' if warned else 'correct_quiet')
                    counts[name][key] += 1
                if candidate and not baseline and len(added_examples) < 5:
                    added_examples.append(dict(group_start=start, issue_bin=t, actual_overload=actual,
                                               recent_demand_mips=observed[t - 2:t + 1],
                                               next_demand_mips=observed[t + 1], forecast_mips=predicted))
        results.append(dict(group_size=group_size, scores=counts, added_examples=added_examples))
    return results


def main():
    OUTPUT.mkdir(exist_ok=True)
    paths = {
        name: [ROOT / line.strip() for line in manifest.read_text().splitlines() if line.strip()]
        for name, (manifest, _) in CASES.items()
    }
    plan = dict(
        aim='Compare five-minute overload warnings with and without a two-rise check.',
        capacity_mips=CAPACITY, vm_capacity_mips=VM_CAPACITY, horizon_seconds=300,
        groups='Cyclic groups of 5 or 6 VMs, one starting at each position in the manifest. Groups overlap.',
        positive='Current total demand <= capacity and next demand > capacity. Score every eligible issue bin 40–286.',
        candidate='Keep all baseline LAD warnings; also warn if two consecutive total-demand changes are positive and current demand plus the smaller rise exceeds capacity.',
        gate='Across the evaluation cases, catch at least one additional crossing and add zero false alarms in every workload and group-size view.',
        scope='Fixed membership replay on examined workloads. Evaluation cases are withheld from candidate design but are not fresh datasets. No simulator policy or energy claim.',
        case_roles={name: role for name, (_, role) in CASES.items()},
        source_hashes={p.name: digest(p) for p in (Path(__file__), Path(__file__).with_name('lad_candidate.py'), Path(__file__).with_name('cpu_lad.py'))},
        trace_hashes={p.relative_to(ROOT).as_posix(): digest(p) for files in paths.values() for p in files},
    )
    plan_path = OUTPUT / 'plan.json'
    if plan_path.exists():
        assert json.loads(plan_path.read_text()) == plan, 'Frozen study inputs changed'
    else:
        plan_path.write_text(json.dumps(plan, indent=2) + '\n')
    assert forecast_warning(False, 7900, 7700, 7500)
    assert not forecast_warning(False, 7900, 7700, 7800)
    assert not forecast_warning(False, 7900, 7850, 7700)
    assert forecast_warning(True, 6000, 6100, 6200)
    cases = {}
    added_catches = added_false_alarms = 0
    for name, files in paths.items():
        traces = [tuple(float(x) / 100 for x in p.read_text().split()) for p in files]
        assert len(traces) == 16 and all(len(v) == 288 and all(0 <= x <= 1 for x in v) for v in traces)
        cases[name] = evaluate(traces)
        for row in cases[name]:
            old, new = (row['scores'][key] for key in ('lad', 'lad_with_rise_check'))
            assert old['caught'] + old['missed'] == new['caught'] + new['missed']
            assert sum(old.values()) == sum(new.values())
            if CASES[name][1] == 'evaluation':
                added_catches += new['caught'] - old['caught']
                added_false_alarms += new['false_alarms'] - old['false_alarms']
            print(name, row['group_size'], old, '→', new)
    output = dict(cases=cases, evaluation_extra_catches=added_catches,
                  evaluation_extra_false_alarms=added_false_alarms,
                  passes_gate=added_catches > 0 and added_false_alarms == 0)
    (OUTPUT / 'results.json').write_text(json.dumps(output, indent=2) + '\n')


if __name__ == '__main__':
    main()
