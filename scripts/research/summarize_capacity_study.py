"""Summarize all fixed arms, preserving energy/performance tradeoffs."""
import csv
import json
import sys
from pathlib import Path

code=Path(__file__).resolve().parents[2]
day=sys.argv[1] if len(sys.argv)>1 else '20110420'
root=code/'results/predictor_investigation'/f'online_holdout_{day}'
labels=['fluid_disk_current','fluid_disk_guard','fluid_disk_persistence'] if day=='20110420' else ['fluid_frozen_current','fluid_frozen_guard','fluid_frozen_persistence']
quantile='--quantile' in sys.argv
if quantile:labels+=['fluid_q90_development','fluid_persistence_q90_development']
arms={label:list(csv.DictReader((root/label/'experiments.csv').open())) for label in labels}
for label in labels:
    checks=json.loads((root/label/'invariants.json').read_text())
    assert checks['passed'] and checks['policy_runs']==15
base=arms[labels[0]]
for label,rows in arms.items():
    assert len(rows)==len(base)
    for a,b in zip(base,rows):
        assert a['scenario']==b['scenario'] and a['policy']==b['policy']
        if b['policy']!='LR':assert a==b,'Reactive controls changed'
        assert b['end_time_s']=='86400.0' and b['vms']==b['vms_created'] and b['cloudlets_finished']=='0'
summary=[]
for case in dict.fromkeys(row['scenario'] for row in base):
    measurements=[]
    for row in base:
        if row['scenario']==case and row['policy']!='LR':measurements.append((row['policy'],row))
    for label,rows in arms.items():
        measurements.append((label,next(row for row in rows if row['scenario']==case and row['policy']=='LR')))
    for label,row in measurements:
        vmfile=root/(labels[0] if label in ('THR','IQR') else label)/'metric_audit'/f"{case}-{row['policy']}-vms.csv"
        progress=sum(float(v['progress_mi']) for v in csv.DictReader(vmfile.open()))
        summary.append(dict(case=case,arm=label,energy_kwh=float(row['energy_kwh']),migrations=int(row['migrations']),
            sampled_nominal_shortfall_percent=100*float(row['unmet_demand']),saturation=float(row['slatah']),progress_mi=progress))
result=dict(day=day,rows=summary,reactive_controls_identical=True,all_jobs_retained=True,
    scope='Already inspected inputs; frozen-policy experiment, not fresh independent data.',
    caveats=['Sampled shortfall is not a continuous integral.','Legacy PDM/SLAV/ESV are not valid performance proof.','Energy improvement versus THR/IQR includes shared policy changes; compare forecasting-off arm.'])
out=code/'results/predictor_investigation/fluid_cpu'/f"comparison_{'q90_' if quantile else ''}{day}.json"
out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
