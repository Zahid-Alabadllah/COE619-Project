"""Freeze final unparsed FastStorage VM block for policy validation only."""
import csv,gzip,io,json,hashlib,zipfile
from pathlib import Path,PurePosixPath
from collections import defaultdict
from datetime import datetime,timezone
CODE=Path(__file__).resolve().parents[2]
def main():
 root=CODE/'results/predictor_investigation/step_rule_real_holdout';assert not root.exists();root.mkdir()
 files=['scripts/research/ResearchRiskPolicy.java','scripts/research/UnderloadReservationPlanner.java','scripts/research/CpuLadModel.java','scripts/research/CpuForecastBlend.java','scripts/research/FluidDatacenter.java','scripts/research/FluidHost.java']
 plan=dict(scope='First policy outcome exposure for final98 previously unparsed FastStorage files; same provider, not independent provider. No model/setting changes after outcomes.',selection='Numeric files1153..1250,first76complete VMs earliest common UTCday,time/completeness only,no CPU-load selection or scaling',candidate='Frozen step-LAD,reactive95,forecastphysical100exceptmissing/previouschange>5%headroom,MMT,currentbestfit,sharedposttransferreview',controls='current95samepacking/review and repeatedTHR/IQR',reporting='Consecutive20/20/20/16VMgroups; legacyheavy slot is groupD not high-load selection; repeateddiurnal compatibilitycontrol is not newvalidation',sources={f:hashlib.sha256((CODE/f).read_bytes()).hexdigest() for f in files})
 (root/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 archive=CODE/'target/bitbrains-fastStorage.zip';digest=hashlib.sha256(archive.read_bytes()).hexdigest();assert digest=='11313f528a0cbcbe57e63162f8ae5a41a9c7e7c1a79872e294ff3c5bbaa2e671'
 with zipfile.ZipFile(archive) as z:
  names=sorted([n for n in z.namelist() if n.endswith('.csv') and PurePosixPath(n).stem.isdigit()],key=lambda n:int(PurePosixPath(n).stem));assert len(names)==1250;inspected=names[1152:];assert len(inspected)==98
  data={};hashes={}
  for name in inspected:
   raw=z.read(name);hashes[name]=hashlib.sha256(raw).hexdigest();reader=csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';');header=[x.strip() for x in next(reader)];assert header[4]=='CPU usage [%]'
   days=defaultdict(dict);bad=set();last={}
   for row in reader:
    if not row or not row[0].strip():continue
    ts=float(row[0]);ts=ts/1000 if ts>=1e11 else ts;day=int(ts//86400);slot=int(ts%86400//300);v=float(row[4])/100
    if not 0<=v<=1 or slot in days[day] or(day in last and abs(ts-last[day]-300)>1):bad.add(day)
    days[day][slot]=v;last[day]=ts
   data[name]={d:[v[i] for i in range(288)] for d,v in days.items() if d not in bad and set(v)==set(range(288))}
  counts=defaultdict(int)
  for days in data.values():
   for day in days:counts[day]+=1
  eligible=sorted(d for d,n in counts.items() if n>=76);assert eligible,'No eligible cohort; do not relax after outcomes';day=eligible[0];chosen=[n for n in inspected if day in data[n]][:76]
 (root/'traces').mkdir();(root/'manifests').mkdir();paths=[];derived={}
 with gzip.open(root/'normalized_vm_cpu.csv.gz','wt',newline='') as f:
  w=csv.writer(f);w.writerow(['source']+list(range(288)))
  for name in chosen:
   values=data[name][day];w.writerow([name]+values);p=root/'traces'/('vm_'+PurePosixPath(name).stem+'.txt');p.write_text('\n'.join(format(v*100,'.15g') for v in values)+'\n');rel=str(p.relative_to(CODE)).replace('\\','/');paths.append(rel);derived[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
 start=0
 for case,n in [('real_a',20),('real_b',20),('real_c',20),('heavy',16)]:(root/'manifests'/f'{case}.txt').write_text('\n'.join(paths[start:start+n])+'\n');start+=n
 (root/'manifests/diurnal.txt').write_bytes((CODE/'results/predictor_investigation/online_holdout_20110420/manifests/diurnal.txt').read_bytes())
 provenance=dict(kind='frozen_real_validation',day_semantics='Dayargument is output registry key, actual trace day recorded separately',selected_day=datetime.fromtimestamp(day*86400,timezone.utc).strftime('%Y-%m-%d'),source='https://atlarge-research.com/gwa-t-12/',attribution='Bitbrains IT Services,GWA,Shen vanBeek Iosup2015',archive_sha256=digest,inspected_files=inspected,chosen_file_sha256={n:hashes[n] for n in chosen},derived_trace_sha256=derived,remaining_unparsed_faststorage_files=0,case_labels=dict(real_a='NewVMgroupA',real_b='NewVMgroupB',real_c='NewVMgroupC',heavy='NewVMgroupD,nohigh-loadselection',diurnal='Repeatedsyntheticcompatibilitycontrol'))
 (root/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n');print('Prepared76VMs',provenance['selected_day'],'no model outcomes scored')
if __name__=='__main__':main()
