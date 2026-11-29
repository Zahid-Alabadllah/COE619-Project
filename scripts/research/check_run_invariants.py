"""Fail closed when research power or placement audits are missing or nonzero."""
import csv
import gzip
import json
import re
import sys
from pathlib import Path

run=Path(sys.argv[1])
meta=json.loads((run/'run.json').read_text(encoding='utf-8-sig'))
rows=list(csv.DictReader((run/'experiments.csv').open()))
expected=3 if meta['scenario'] else 15
assert len(rows)==expected,(len(rows),expected)
counts=dict(power=0,history=0,placement=0,continuous_work=0)
for line in gzip.open(run/'simulation.log.gz','rt'):
    if line.startswith('POWER_AUDIT '):
        assert re.search(r'inactiveWorkSamples=0\s*$',line),line
        counts['power']+=1
    elif line.startswith('POWER_HISTORY_AUDIT '):
        assert re.search(r'inactiveCpuEntries=0\s*$',line),line
        counts['history']+=1
    elif line.startswith('PLACEMENT_AUDIT '):
        for key in ('repeatedEntries','crossHostWithoutMigration','wrongHost','overCapacity','missingUnfinished','residentNotCreated'):
            assert re.search(r'\b'+key+r'=0\b',line),line
        counts['placement']+=1
    elif line.startswith('FLUID_WORK_AUDIT '):
        f=dict(item.split('=',1) for item in line.split()[1:])
        assert 0<=float(f['deliveredMI'])<=float(f['offeredMI'])+1e-6
        counts['continuous_work']+=1
if meta['power_audit']:assert counts['power']==counts['history']==expected,counts
if meta['placement_audit']:assert counts['placement']==expected,counts
if meta.get('fluid_model_revision')=='time_consistent_v2':assert counts['continuous_work']==expected,counts
result=dict(passed=True,policy_runs=expected,counts=counts)
(run/'invariants.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
