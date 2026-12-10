"""Offline comparison of a one-split regression tree and the existing CPU forecasts."""
import json
from pathlib import Path

import numpy as np

from evaluate_lad_overload_onsets import CAPACITY, CASES, DATA, ROOT, VM_CAPACITY, digest
from lad_candidate import select

OUTPUT = DATA / 'cpu_split_forecast'
MODELS = ('persistence', 'lad', 'one_split_tree')


def features(values, t):
    return values[t], values[t] - values[t - 1]


def predict(values, t):
    """Predict next CPU using at most 60 completed examples from this VM."""
    if t < 17:
        return values[t]
    issues = range(max(1, t - 60), t)
    observed = np.asarray([features(values, i) for i in issues])
    next_cpu = np.asarray([values[i + 1] for i in issues])
    best = float(np.median(next_cpu))
    best_error = float(np.abs(next_cpu - best).sum())
    latest = features(values, t)
    for column, value in enumerate(latest):
        axis = observed[:, column]
        for boundary in np.unique(np.quantile(axis, [0.25, 0.5, 0.75])):
            left = axis <= boundary
            if not 8 <= left.sum() <= len(left) - 8:
                continue
            below, above = next_cpu[left], next_cpu[~left]
            low, high = np.median(below), np.median(above)
            error = np.abs(below - low).sum() + np.abs(above - high).sum()
            if error < best_error - 1e-12:
                best_error, best = error, float(low if value <= boundary else high)
    return best


def metrics(current, actual, predicted, *, crossings):
    error = predicted - actual
    row = dict(samples=error.size, mae_pp=float(100 * np.mean(np.abs(error))),
               rmse_pp=float(100 * np.sqrt(np.mean(error**2))))
    if crossings:
        eligible = current <= 1
        event, warning = actual > 1, predicted > 1
        row.update(caught=int(np.sum(eligible & event & warning)),
                   missed=int(np.sum(eligible & event & ~warning)),
                   false_alarms=int(np.sum(eligible & ~event & warning)))
    return row


def evaluate(traces):
    issues = range(40, 287)
    values = np.asarray(traces)
    current, actual = values[:, 40:287], values[:, 41:288]
    forecasts = dict(persistence=current,
                     lad=np.array([[select(v, t) for t in issues] for v in traces]),
                     one_split_tree=np.array([[predict(v, t) for t in issues] for v in traces]))
    for vm in traces:
        for t in (40, 100, 286):
            changed_future = vm[:t + 1] + tuple(1 - x for x in vm[t + 1:])
            assert predict(vm, t) == predict(changed_future, t) == predict(vm[:t + 1], t)
    per_vm = {name: metrics(current, actual, pred, crossings=False) for name, pred in forecasts.items()}
    reports = {}
    for size in (5, 6):
        groups = (np.arange(len(traces))[:, None] + np.arange(size)) % len(traces)
        def host_load(array):
            return array[groups].sum(axis=1) * (VM_CAPACITY / CAPACITY)
        reports[str(size)] = {name: metrics(host_load(current), host_load(actual), host_load(pred), crossings=True)
                              for name, pred in forecasts.items()}
    return dict(per_vm=per_vm, host_groups=reports)


def main():
    paths = {name: [ROOT / line.strip() for line in manifest.read_text().splitlines() if line.strip()]
             for name, (manifest, _) in CASES.items()}
    OUTPUT.mkdir(exist_ok=True)
    plan = dict(
        aim='Evaluate an independent five-minute point predictor against persistence and the existing LAD blend.',
        candidate='One-split regression tree. Use current CPU and last change as possible split variables. The output is the median of the matching branch. Pick the split minimizing total absolute training error.',
        settings='Last 60 completed pairs, at least 8 per branch, splits at training quartiles. Use the overall median unless a split improves the fit. No parameter search.',
        scope='Same examined traces and fixed cyclic 5/6-VM groups as the prior onset audit. Evaluation cases are frozen, not fresh real workloads. No policy or energy test.',
        gate='Reduce missed overloads with no extra false alarms in any evaluation view and no higher per-VM MAE on any evaluation workload.',
        case_roles={name: role for name, (_, role) in CASES.items()},
        source_hashes={p.name: digest(p) for p in (Path(__file__), Path(__file__).with_name('evaluate_lad_overload_onsets.py'), Path(__file__).with_name('lad_candidate.py'), Path(__file__).with_name('cpu_lad.py'))},
        trace_hashes={p.relative_to(ROOT).as_posix(): digest(p) for files in paths.values() for p in files},
    )
    registration = OUTPUT / 'plan.json'
    if registration.exists():
        assert plan == json.loads(registration.read_text()), 'Frozen inputs changed'
    else:
        registration.write_text(json.dumps(plan, indent=2) + '\n')
    cases = {}
    for name, files in paths.items():
        traces = [tuple(float(x) / 100 for x in p.read_text().split()) for p in files]
        assert len(traces) == 16 and all(len(v) == 288 and all(0 <= x <= 1 for x in v) for v in traces)
        cases[name] = evaluate(traces)
        print(name, {m: round(cases[name]['per_vm'][m]['mae_pp'], 3) for m in MODELS}, flush=True)
    evaluation = [row for name, row in cases.items() if CASES[name][1] == 'evaluation']
    comparisons = [(views['lad'], views['one_split_tree']) for row in evaluation for views in row['host_groups'].values()]
    gate = (sum(old['missed'] - new['missed'] for old, new in comparisons) > 0
            and all(new['false_alarms'] <= old['false_alarms'] for old, new in comparisons)
            and all(row['per_vm']['one_split_tree']['mae_pp'] <= row['per_vm']['lad']['mae_pp'] for row in evaluation))
    out = dict(cases=cases, future_perturbation_checks=240, passes_gate=gate)
    (OUTPUT / 'results.json').write_text(json.dumps(out, indent=2) + '\n')
    print('Passes comparison gate:', gate)


if __name__ == '__main__':
    main()
