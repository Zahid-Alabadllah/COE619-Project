"""Predeclared new synthetic validation, fixed candidate, no outcome tuning."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation/review95_synthetic_validation';assert not base.exists();base.mkdir()
 sources=['scripts/research/ResearchRiskPolicy.java','scripts/research/UnderloadReservationPlanner.java','scripts/research/CpuLadModel.java','scripts/research/CpuForecastBlend.java','scripts/research/FluidDatacenter.java']
 plan=dict(scope='Prospective constructed synthetic validation, NOT new real trace data. Chosen before outcomes, include smooth and abrupt cases, report all.',candidate='Frozen LAD95,MMT,currentbestfit,post-transfer review; no feedback',controls='current95 and repeated THR/IQR under same review/physicalconditions',scenarios=['flat70: every VM70%','staggered triangular40-95%,period4h,phase15min perVM','pulse35-95%,one5min spike everyhour,4phasegroups15min apart'],physical='Existing heavy configuration6hosts16VMs,288held300s samples,24h persistent jobs. UniformVMs, no hardware changes.',sources={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in sources})
 (base/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 for scenario in ('flat','ramp','pulse'):
  folder=base/scenario;(folder/'traces').mkdir(parents=True);(folder/'manifests').mkdir();paths=[];hashes={}
  for vm in range(16):
   values=[]
   for t in range(288):
    if scenario=='flat':value=70.
    elif scenario=='ramp':
     phase=((t+3*vm)%48)/48;value=40+55*(1-abs(2*phase-1))
    else:value=95. if (t+3*(vm%4))%12==0 else 35.
    values.append(value)
   p=folder/'traces'/f'vm_{vm}.txt';p.write_text('\n'.join(format(v,'.15g') for v in values)+'\n');paths.append(str(p.relative_to(ROOT)).replace('\\','/'));hashes[paths[-1]]=hashlib.sha256(p.read_bytes()).hexdigest()
  (folder/'manifests/heavy.txt').write_text('\n'.join(paths)+'\n')
  # Inactive slots satisfy the existing runner; only heavy slot is executed.
  for case in ('diurnal','real_a','real_b','real_c'):(folder/'manifests'/f'{case}.txt').write_bytes((ROOT/f'results/predictor_investigation/online_holdout_20110420/manifests/{case}.txt').read_bytes())
  provenance=dict(kind='frozen_synthetic_validation',day_semantics='Day argument identifies output study container, not a trace date',scenario=scenario,case_labels={'heavy':'Synthetic '+scenario},executed_case='heavy',inactive_cases='Other manifest slots are compatibility placeholders, not validation outcomes',derived_trace_sha256=hashes,plan=str((base/'plan.json').relative_to(ROOT)))
  (folder/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
 print('Frozen three new synthetic scenarios; no model outcomes evaluated')
if __name__=='__main__':main()
