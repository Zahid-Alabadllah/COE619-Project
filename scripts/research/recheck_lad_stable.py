"""First-use frozen-blend validation on official Rnd workload subset."""
import csv,gzip,hashlib,io,json,math,zipfile
from pathlib import Path,PurePosixPath
from collections import defaultdict
from datetime import datetime,timezone
from evaluate_blend_selector import select as previous,CODE,fit
from lad_candidate import select


def main():
 root=CODE/'results/predictor_investigation/rnd_lad_stable_recheck'
 root.mkdir(exist_ok=True);assert not (root/'results.json').exists()
 frozen=(CODE/'scripts/research/lad_candidate.py').read_bytes()
 archive=CODE/'target/bitbrains-rnd.zip'
 plan=dict(scope='Numerical-repair rerun of examined September Rnd outcomes, NOT fresh validation; same provider and possible repeated VM identities across months. Temporal validation, not independent VM/provider claim.',source='https://atlarge-research.com/gwa-t-12/',archive_url='https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip',selection='Third chronological month directory (September), fixed before outcomes, first128 numeric VM filenames; first76 complete VMs on earliest common complete UTCday. Time/completeness only, no CPU selection.',candidate='Same LAD-AR1/L1 formula with explicit1e-12 cost and weighted median ties. Rerun after cross-language repair; no accuracy tuning',metrics='MAE primary, RMSE secondary; fixed groups4/8 overlapping views; issue40..286. Report all outcomes; no retuning.',model_sha256=hashlib.sha256(frozen).hexdigest())
 if not (root/'plan.json').exists():(root/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 else:assert json.loads((root/'plan.json').read_text())==plan
 with zipfile.ZipFile(archive) as z:
  names=[n for n in z.namelist() if n.endswith('.csv') and PurePosixPath(n).stem.isdigit()]
  parent=sorted(set(str(PurePosixPath(n).parent) for n in names))[2]
  inspected=sorted([n for n in names if str(PurePosixPath(n).parent)==parent],key=lambda n:int(PurePosixPath(n).stem))[:128]
  assert len(inspected)==128
  series={};hashes={}
  for name in inspected:
   raw=z.read(name);hashes[name]=hashlib.sha256(raw).hexdigest();reader=csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';');header=[x.strip() for x in next(reader)];assert header[4]=='CPU usage [%]'
   days=defaultdict(dict);bad=set();last={}
   for r in reader:
    if not r or not r[0].strip():continue
    ts=float(r[0]);ts=ts/1000 if ts>=1e11 else ts;d=int(ts//86400);slot=int(ts%86400//300);v=float(r[4])/100
    if not 0<=v<=1 or slot in days[d] or(d in last and abs(ts-last[d]-300)>1):bad.add(d)
    days[d][slot]=v;last[d]=ts
   series[name]={d:[v[i] for i in range(288)] for d,v in days.items() if d not in bad and set(v)==set(range(288))}
  counts=defaultdict(int)
  for v in series.values():
   for day in v:counts[day]+=1
  eligible=sorted(d for d,n in counts.items() if n>=76);assert eligible,'No cohort; do not relax after seeing outcomes'
  day=eligible[0];chosen=[n for n in inspected if day in series[n]][:76];data=[series[n][day] for n in chosen]
 provenance=dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),archive_digest_origin='Locally acquired archive pin, not a publisher-provided checksum',directory=parent,selected_day=datetime.fromtimestamp(day*86400,timezone.utc).strftime('%Y-%m-%d'),inspected_files=inspected,chosen_file_sha256={n:hashes[n] for n in chosen},source_attribution='Bitbrains IT Services; GWA; Shen, van Beek and Iosup2015',remaining_files_not_scored='All other VM/month files; same VMs can repeat across months')
 (root/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
 with gzip.open(root/'normalized_vm_cpu.csv.gz','wt',newline='') as f:
  w=csv.writer(f);w.writerow(['source']+list(range(288)))
  for n,v in zip(chosen,data):w.writerow([n]+v)
 preds=[dict(persistence=v[:-1],ols=[fit(v,t) for t in range(287)],previous=[previous(v,t) for t in range(287)],blend=[select(v,t) for t in range(287)]) for v in data]
 rows=[]
 for size in (4,8):
  errors={m:[] for m in preds[0]};wins=0
  for k in range(0,76,size):
   group={m:[] for m in errors}
   for t in range(40,287):
    target=sum(v[t+1] for v in data[k:k+size])*.25
    for m in errors:group[m].append(sum(p[m][t] for p in preds[k:k+size])*.25-target)
   wins+=sum(map(abs,group['blend']))<min(sum(map(abs,group[m])) for m in ('persistence','ols'))
   for m,e in group.items():errors[m].extend(e)
  rows.append(dict(size=size,group_wins_both=wins,scores={m:dict(mae_pp=100*sum(map(abs,e))/len(e),rmse_pp=100*math.sqrt(sum(x*x for x in e)/len(e))) for m,e in errors.items()}))
 assert (CODE/'scripts/research/lad_candidate.py').read_bytes()==frozen
 (root/'results.json').write_text(json.dumps(dict(rows=rows,settings_unchanged=True,scope=plan['scope']),indent=2)+'\n');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
