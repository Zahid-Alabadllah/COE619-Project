"""Compare actual issued VM forecasts against matched baselines, post-run only."""
import csv,gzip,json,math,sys
from evaluate_ar1_accuracy import CODE,fit

def main():
 root=CODE/'results/predictor_investigation';rows=[]
 all_issues='--all-issues' in sys.argv;cutoff=0 if all_issues else 12000
 for day in ('20110420','20110409','20130813'):
  run=root/f'online_holdout_{day}/blend_bins_v2_full';unique={};inputs={}
  for line in gzip.open(run/'simulation.log.gz','rt'):
   if line.startswith('CASE_START '):
    f=dict(x.split('=',1) for x in line.split()[1:]);case=f['scenario'];policy=f['policy']
    if policy=='LR':
     inputs={r['vm']:[float(x)/100 for x in (CODE/r['trace']).read_text().split()] for r in csv.DictReader((run/f'metric_audit/{case}-LR-vms.csv').open())}
   elif line.startswith('VM_BLEND_FORECAST '):
    f=dict(x.split('=',1) for x in line.split()[1:]);time=float(f['time']);issue=int(time//300)
    if time<cutoff or time+300>=86400:continue
    v=json.loads(f['samples']);target=inputs[f['vm']][int((time+300)//300)];t=len(v)-1
    # First issued forecast per VM/trace-bin only; no selection based on outcome.
    key=(case,f['vm'],issue)
    if key not in unique:unique[key]=(target,dict(blend=float(f['estimate']),persistence=v[-1],ols=fit(v,t)))
  for case in ('diurnal','real_a','real_b','real_c','heavy'):
   errors={m:[] for m in ('blend','persistence','ols')}
   for (c,vm,issue),(target,predictions) in unique.items():
    if c==case:
     for m,p in predictions.items():errors[m].append(p-target)
   assert errors['blend']
   scores={m:dict(n=len(e),mae_cpu_percentage_points=100*sum(map(abs,e))/len(e),rmse_cpu_percentage_points=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}
   rows.append(dict(day=day,case=case,scores=scores))
 out=root/('fluid_cpu/blend_issued_vm_accuracy_all_issues.json' if all_issues else 'fluid_cpu/blend_issued_vm_accuracy.json');assert not out.exists();out.write_text(json.dumps(dict(minimum_issue_time_seconds=cutoff,scope='Post-run scoring of first issued VM forecast per five-minute bin after the explicitly recorded cutoff, horizon300s. Conditional on issued planning calls, not unbiased full-sequence sample. Actual VM demand from held trace, unaffected by host migration. OLS/persistence use identical available history. VM CPU units, not host CPU; repeated synthetic control not independent.',rows=rows),indent=2)+'\n')
 for r in rows:print(r['day'],r['case'],{m:round(s['mae_cpu_percentage_points'],5) for m,s in r['scores'].items()})
if __name__=='__main__':main()
