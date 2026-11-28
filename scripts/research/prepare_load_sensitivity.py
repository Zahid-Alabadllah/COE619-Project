"""One frozen CPU-load sensitivity grid; generated traces are explicitly transformed."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

CODE=Path(__file__).resolve().parents[2]
ROOT=CODE/'results/predictor_investigation/capacity_risk/load_sensitivity'
SOURCE=CODE/'results/predictor_investigation/online_holdout_20110420/manifests'


def main():
    assert not ROOT.exists(), 'Do not overwrite prepared inputs'
    ROOT.mkdir(parents=True)
    plan=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        factors=[.75,1.25,1.5],reference_factor=1,
        transformation='CPU percentages multiplied by fixed factor and capped at100; same VM/host counts, order and per-PE job lengths.',
        scope='Sensitivity only, not unmodified PlanetLab or fresh validation. No factor selection after results.',
        arms=['reactive99','robust99 forecast guard'],model='Frozen, no tuning',
        primary='Per-case energy and saturation/sampled shortfall, with identical controls and original baselines',
        inputs=[])
    (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    for factor in plan['factors']:
        output=ROOT/f'scale_{round(factor*100)}'
        (output/'manifests').mkdir(parents=True);(output/'traces').mkdir()
        pinned={};clipped=total=0
        for name in ('diurnal','real_a','real_b','real_c','heavy'):
            lines=[]
            for entry in (SOURCE/f'{name}.txt').read_text().splitlines():
                if not entry.strip():continue
                path=CODE/entry.strip();raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
                values=list(map(float,raw.split()));assert len(values)==288 and all(0<=v<=100 for v in values)
                dest=output/'traces'/f'{sha[:20]}.txt'
                if not dest.exists():
                    dest.write_text('\n'.join(format(min(100.,v*factor),'.12g') for v in values)+'\n')
                    clipped+=sum(v*factor>100 for v in values);total+=len(values)
                pinned[str(path.relative_to(CODE))]=sha
                lines.append(dest.relative_to(CODE).as_posix())
            (output/'manifests'/f'{name}.txt').write_text('\n'.join(lines)+'\n')
        (output/'provenance.json').write_text(json.dumps(dict(factor=factor,source_hashes=pinned,
            unique_samples=total,clipped_samples=clipped),indent=2)+'\n')
    print('Prepared fixed factors0.75,1.25,1.50; original inputs unchanged.')


if __name__=='__main__':main()
