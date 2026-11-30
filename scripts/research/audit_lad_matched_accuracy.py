"""Matched issued-forecast accuracy of LAD versus prior models; examined runs."""
import csv,gzip,json,math
from pathlib import Path
CODE=Path(__file__).resolve().parents[2]
def collect(run,case):
 data={};inputs={r['vm']:[float(x)/100 for x in (CODE/r['trace']).read_text().split()] for r in csv.DictReader((run/f'metric_audit/{case}-LR-vms.csv').open())}
 active=False
 for line in gzip.open(run/'simulation.log.gz','rt'):
  if line.startswith('CASE_START '):
   f=dict(x.split('=',1) for x in line.split()[1:]);active=f['scenario']==case and f['policy']=='LR'
  elif active and line.startswith('VM_BLEND_FORECAST '):
   f=dict(x.split('=',1) for x in line.split()[1:]);time=float(f['time']);bin=int(time//300)
   if time+300>=86400:continue
   key=(f['vm'],bin)
   if key not in data:data[key]=(float(f['estimate']),inputs[f['vm']][bin+1],inputs[f['vm']][bin])
 return data

def main():
 root=CODE/'results/predictor_investigation';out=root/'fluid_cpu/lad_matched_issued_accuracy.json';assert not out.exists()
 cases=[('20110420','diurnal'),('20110420','heavy'),('20110409','heavy'),('20130813','real_c')];rows=[]
 for day,case in cases:
  runs={'prior':root/f'online_holdout_{day}/blend_bins_v2_full','cautious':root/f'online_holdout_{day}/cautious_v1_{case}','lad':root/f'online_holdout_{day}/lad_stable_v1_{case}'}
  values={m:collect(run,case) for m,run in runs.items()};common=set.intersection(*(set(x) for x in values.values()));assert common
  errors={m:[] for m in (*values,'persistence')}
  for key in sorted(common):
   actual=values['lad'][key][1];current=values['lad'][key][2]
   for m,d in values.items():assert d[key][1:]==(actual,current);errors[m].append(d[key][0]-actual)
   errors['persistence'].append(current-actual)
  rows.append(dict(day=day,case=case,matched_vm_bins=len(common),available={m:len(d) for m,d in values.items()},scores={m:dict(mae_vm_cpu_pp=100*sum(map(abs,e))/len(e),rmse_vm_cpu_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}))
 result=dict(scope='Examined integration runs; intersection of first issued forecast per VM/bin, including warmup; conditional planning-call sample, not unbiased full sequence or fresh validation. Held five-minute demand target, identical labels checked across policies.',rows=rows)
 out.write_text(json.dumps(result,indent=2)+'\n')
 for r in rows:print(r['day'],r['case'],r['matched_vm_bins'],{m:round(s['mae_vm_cpu_pp'],5) for m,s in r['scores'].items()})
if __name__=='__main__':main()
