"""Freeze an unused VM block for the first cross-provider fluid-policy simulation."""
import csv,gzip,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
sys.dont_write_bytecode=True
import validate_bitbrains as source
CODE=source.CODE
ROOT=CODE/'results/predictor_investigation/bitbrains_q90_holdout'

def main():
    assert not ROOT.exists(),'Do not reuse or overwrite a holdout'
    ROOT.mkdir(parents=True)
    files=[Path(__file__),Path(source.__file__),CODE/'scripts/research/UnderloadReservationPlanner.java',CODE/'scripts/research/ResearchRiskPolicy.java',CODE/'scripts/research/FluidVmScheduler.java',CODE/'scripts/research/FluidHost.java',CODE/'scripts/research/FluidDatacenter.java',CODE/'scripts/framework/MutableMigrationMapPatch.java',CODE/'src/main/java/kfupm/coe619/ConsolidationExperiment.java']
    hashes={}
    for p in files:
        data=p.read_bytes();hashes[str(p.relative_to(CODE)).replace('\\','/')]=hashlib.sha256(data).hexdigest()
        (ROOT/(p.name+'.source.txt')).write_bytes(data)
    plan=dict(declared_utc=datetime.now(timezone.utc).isoformat(),
        scope='First simulation/forecast-outcome use of disjoint VM block from previously examined provider, not a new provider. All predictor and physical settings frozen before reading cohort.',
        source='https://atlarge-research.com/gwa-t-12/',archive_sha256=source.DIGEST,skip_numeric_files=640,inspection_limit=128,
        selection='First76eligiblefileswithin numericIDs641..768, earliest common complete UTCday, file order/completeness only. No CPU-level selection or stress scaling.',
        primary_candidate='trend_q90: same OLS10+empirical90thpercentile,last20/min10,99percentrisklimit,300secondhorizon.',
        controls='current99 and persistence_q90, plus THR80/IQR repeated in each batch; exact86400window,2:1nominalCPUsharing,allotherresourceshard.',
        groups='Consecutive20/20/20/16VMs. Legacyreal_a/real_b/real_c/heavy configuration slots map to provider groupsA/B/C/D; heavy is NOT a high-load selection. Repeated syntheticdiurnal is a compatibility control, not newvalidation.',
        metrics='Allcases:energy,shortfall,saturation,migrations,progress;fullcausalreplay,power/placement,unchangedreactivebaselines. No retuning after outcomes. No claimofuniversalenergywin.',
        frozen_source_sha256=hashes)
    (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    source.evaluate=lambda groups:dict(summary={},preparation_only=True)
    sys.argv=[sys.argv[0],'--label',ROOT.name,'--skip-files','640'];source.main()
    (ROOT/'results.json').write_text(json.dumps(dict(preparation_only=True,model_outcomes_evaluated=False),indent=2)+'\n')
    provenance=json.loads((ROOT/'provenance.json').read_text());day=provenance['selected_day_utc'].replace('-','')
    study=CODE/'results/predictor_investigation'/('online_holdout_'+day)
    assert not study.exists(),'Do not mix separate cohorts with the same dated study'
    (study/'traces').mkdir(parents=True);(study/'manifests').mkdir()
    with gzip.open(ROOT/'normalized_vm_cpu.csv.gz','rt') as f:rows=list(csv.reader(f))[1:]
    assert len(rows)==76
    paths=[];derived={}
    for row in rows:
        values=list(map(float,row[2:]));assert len(values)==288 and all(0<=v<=1 for v in values)
        p=study/'traces'/('bitbrains_vm_'+row[0]+'.txt');p.write_bytes(('\n'.join(format(v*100,'.15g') for v in values)+'\n').encode())
        paths.append(str(p.relative_to(CODE)).replace('\\','/'));derived[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    start=0
    for case,n in [('real_a',20),('real_b',20),('real_c',20),('heavy',16)]:
        (study/'manifests'/(case+'.txt')).write_text('\n'.join(paths[start:start+n])+'\n');start+=n
    (study/'manifests/diurnal.txt').write_bytes((CODE/'src/main/resources/workloads/diurnal.txt').read_bytes())
    provenance.update(kind='bitbrains_fluid_simulation',cohort_plan=str((ROOT/'plan.json').relative_to(CODE)),derived_trace_sha256=derived,
        case_labels=dict(real_a='Bitbrains groupA',real_b='Bitbrains groupB',real_c='Bitbrains groupC',heavy='Bitbrains groupD, no heavy-load selection',diurnal='Repeated synthetic compatibility control'))
    (study/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print('Prepared fixed simulation manifests:',day,'; remaining unparsed:',provenance['unparsed_reserved_files'])

if __name__=='__main__':main()
