"""Prepare fixed synthetic challenges before observing policy outcomes."""
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'results/predictor_investigation/step_stress_validation'

def main():
    assert not OUT.exists(), 'Preserve the registered study and outcomes'
    OUT.mkdir()
    previous = json.loads((ROOT / 'results/predictor_investigation/step_rule_real_holdout/plan.json').read_text())
    for name, digest in previous['sources'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
    descriptions = {
        'sync_ramp': 'All 16 VMs: triangle 40 to 95 percent, period 2 hours, synchronized phase.',
        'steps': 'All VMs: repeat 30 minutes at 40 percent, 30 minutes at 95 percent; alternate VM groups offset 15 minutes.',
        'bursts': 'Per VM: seeded independent 5-minute samples, 35 percent with probability 0.6 and 95 percent otherwise. Seed 619262. Deliberately unpredictable challenge.'
    }
    plan = dict(scope='Prospective constructed stress validation, not real data; retain all outcomes, no tuning after exposure.',
                candidate=previous['candidate'], controls=previous['controls'], sources=previous['sources'],
                workloads=descriptions, physical='6 hosts,16 VMs; existing heavy configuration; persistent24h,288 samples at300s.',
                interpretation='Energy first with continuous CPU-work loss and migrations reported. No absolute SLA tolerance assumed. Same-rule current95 control isolates forecasting; THR/IQR include shared review.',
                original_git_head='672e7fd')
    (OUT / 'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    rng = random.Random(619262)
    for case, description in descriptions.items():
        folder = OUT / case
        (folder / 'traces').mkdir(parents=True)
        (folder / 'manifests').mkdir()
        paths, hashes = [], {}
        for vm in range(16):
            if case == 'sync_ramp':
                values = [40+55*(1-abs(2*(i%24)/24-1)) for i in range(288)]
            elif case == 'steps':
                values = [40 if ((i+3*(vm%2))%12)<6 else 95 for i in range(288)]
            else:
                values = [35 if rng.random()<0.6 else 95 for _ in range(288)]
            path = folder / 'traces' / f'vm_{vm}.txt'
            path.write_text('\n'.join(format(v,'.15g') for v in values)+'\n')
            rel = path.relative_to(ROOT).as_posix()
            paths.append(rel)
            hashes[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        (folder / 'manifests/heavy.txt').write_text('\n'.join(paths)+'\n')
        for unused in ['diurnal','real_a','real_b','real_c']:
            (folder / f'manifests/{unused}.txt').write_bytes((ROOT / f'results/predictor_investigation/online_holdout_20110420/manifests/{unused}.txt').read_bytes())
        provenance = dict(kind='frozen_synthetic_validation', day_semantics='Day argument is output registry key, not trace date',
                          scenario=case, description=description, case_labels={'heavy':f'Synthetic {case}'}, executed_case='heavy',
                          inactive_cases='Other manifest slots are unexecuted compatibility placeholders', derived_trace_sha256=hashes,
                          plan=(OUT/'plan.json').relative_to(ROOT).as_posix())
        (folder/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print('Prepared three fixed challenges; no outcome selection or model changes.')

if __name__ == '__main__':
    main()
