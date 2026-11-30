"""Frozen blend on next two days with at least75 complete fixed provider VMs; no tuning."""
import csv,io,json,zipfile,hashlib,math,sys
from collections import defaultdict
from datetime import datetime,timezone
from evaluate_blend_selector import select as previous,CODE,fit
from lad_candidate import select


def main():
 root=CODE/'results/predictor_investigation/rnd_lad_stable_fixed_days'
 assert not (root/'results.json').exists();root.mkdir(exist_ok=True)
 provenance=json.loads((CODE/'results/predictor_investigation/rnd_lad_september/provenance.json').read_text())
 files=list(provenance['chosen_file_sha256']);archive=CODE/'target/bitbrains-rnd.zip'
 model=CODE/'scripts/research/lad_candidate.py';frozen=model.read_bytes()
 (root/'plan.json').write_text(json.dumps(dict(scope='Numerical-repair rerun of fixed September Rnd cohort, NOT fresh validation; next2laterdays selected by completeness before forecast outcomes. Same provider, cross-day validation, not new independent VMs.',selection='Fixed76VMs from blend holdout; Exactly next2calendar days after original cohort day. Keep all complete VMs from original76 in original order; require at least half cohort, no skipping days or CPU selection. Earlier75-complete design infeasible and recorded separately.',model_sha256=hashlib.sha256(frozen).hexdigest(),threshold=.99,horizon_seconds=300,primary='MAE and RMSE; onset warnings descriptive'),indent=2)+'\n')
 assert hashlib.sha256(archive.read_bytes()).hexdigest()==provenance['archive_sha256']
 data={}
 with zipfile.ZipFile(archive) as z:
  for name in files:
   raw=z.read(name);assert hashlib.sha256(raw).hexdigest()==provenance['chosen_file_sha256'][name]
   days=defaultdict(dict);bad=set();last={}
   for r in list(csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';'))[1:]:
    if not r or not r[0].strip():continue
    ts=float(r[0]);ts=ts/1000 if ts>=1e11 else ts;day=int(ts//86400);slot=int(ts%86400//300);v=float(r[4])/100
    if not 0<=v<=1 or slot in days[day] or (day in last and abs(ts-last[day]-300)>1):bad.add(day)
    days[day][slot]=v;last[day]=ts
   data[name]={d:[x[i] for i in range(288)] for d,x in days.items() if d not in bad and set(x)==set(range(288))}
 first=int(datetime.fromisoformat(provenance['selected_day']).replace(tzinfo=timezone.utc).timestamp()//86400)
 common=sorted(set.union(*(set(x) for x in data.values())));chosen=[first+1,first+2];assert all(sum(d in x for x in data.values())>=38 for d in chosen),'Fewer than half cohort complete on fixed validation days';
 if len(chosen)!=2:
  counts={str(d):sum(d in x for x in data.values()) for d in sorted(set.union(*(set(x) for x in data.values()))) if d>first}
  (root/'eligibility_failure.json').write_text(json.dumps(dict(reason='Fewer than2 complete later days shared by all76 fixed VMs',common_days=common,later_day_complete_vm_counts=counts,no_model_outcomes_evaluated=True),indent=2)+'\n')
  print('Eligibility failure',counts);return
 rows=[]
 for day in chosen:
  for size in (4,8):
   models=('persistence','ols10','previous','blend');stats={m:dict(n=0,absolute=0,square=0,tp=0,fp=0,fn=0) for m in models}
   eligible=[n for n in files if day in data[n]]
   for k in range(0,len(eligible),size):
    g=[data[n][day] for n in eligible[k:k+size]]
    for t in range(40,287):
     target=sum(v[t+1] for v in g)*.25;current=sum(v[t] for v in g)*.25
     pred={'persistence':current,'ols10':sum(fit(v,t) for v in g)*.25,'previous':sum(previous(v,t) for v in g)*.25,'blend':sum(select(v,t) for v in g)*.25}
     for m,p in pred.items():
      s=stats[m];s['n']+=1;s['absolute']+=abs(p-target);s['square']+=(p-target)**2
      if current<=.99:
       if p>.99 and target>.99:s['tp']+=1
       elif p>.99:s['fp']+=1
       elif target>.99:s['fn']+=1
   for s in stats.values():s['mae_pp']=100*s.pop('absolute')/s['n'];s['rmse_pp']=100*math.sqrt(s.pop('square')/s['n'])
   rows.append(dict(complete_vms=len(eligible),day=datetime.fromtimestamp(day*86400,timezone.utc).strftime('%Y-%m-%d'),size=size,models=stats))
 assert model.read_bytes()==frozen
 (root/'results.json').write_text(json.dumps(dict(rows=rows,settings_unchanged=True,scope='Overlapping group views of2days; onset threshold99% project choice, not universal SLA; no energy claim'),indent=2)+'\n')
 for r in rows:print(r['day'],r['size'],{m:round(s['mae_pp'],6) for m,s in r['models'].items()},'onset',r['models']['blend']['tp'],r['models']['blend']['fn'])
if __name__=='__main__':main()
