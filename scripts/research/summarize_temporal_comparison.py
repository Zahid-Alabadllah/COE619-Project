"""Summarize the complete repaired matrix, preserving every energy/work tradeoff."""
import csv,gzip,json,sys
from pathlib import Path
CODE=Path(__file__).resolve().parents[2]

def main():
    rows=[];audits=dict(policy_runs=0,power=0,history=0,placement=0,continuous_work=0)
    for day in ('20110420','20110409','20130813'):
        base=CODE/'results/predictor_investigation'/('online_holdout_'+day)
        provenance=json.loads((base/'provenance.json').read_text(encoding='utf-8-sig'))
        controls=None
        for mode in ('current','trend_q90','persistence_q90'):
            run=base/('temporal_v2r1_'+mode)
            meta=json.loads((run/'run.json').read_text(encoding='utf-8-sig'));assert meta['fluid_model_revision']=='time_consistent_v2'
            values=list(csv.DictReader((run/'experiments.csv').open()));assert len(values)==15
            checks=json.loads((run/'invariants.json').read_text());assert checks['passed'] and checks['policy_runs']==15
            audits['policy_runs']+=15
            for key in ('power','history','placement','continuous_work'):audits[key]+=checks['counts'][key]
            current=[r for r in values if r['policy']!='LR']
            if controls is None:controls=current
            else:assert controls==current,'Reactive controls changed across arms'
            ledger={}
            for line in gzip.open(run/'simulation.log.gz','rt'):
                if line.startswith('FLUID_WORK_AUDIT '):
                    f=dict(x.split('=',1) for x in line.split()[1:]);ledger[f['scenario'],f['policy']]=f
            for r in values:
                assert r['end_time_s']=='86400.0' and r['vms']==r['vms_created'] and r['cloudlets_finished']=='0'
                if mode!='current' and r['policy']!='LR':continue
                work=ledger[r['scenario'],r['policy']]
                rows.append(dict(day=day,case=r['scenario'],display_case=provenance.get('case_labels',{}).get(r['scenario'],r['scenario']),
                    arm=r['policy'] if r['policy']!='LR' else mode,energy_kwh=float(r['energy_kwh']),
                    continuous_cpu_work_deficit_percent=100*float(r['unmet_demand']),saturation_percent=100*float(r['slatah']),
                    migrations=int(r['migrations']),active_host_hours=float(r['active_host_hours']),
                    offered_mi=float(work['offeredMI']),delivered_mi=float(work['deliveredMI']),framework_progress_mi=float(work['progressMI'])))
    output=CODE/'results/predictor_investigation/fluid_cpu/temporal_v2r1_comparison.json'
    output.write_text(json.dumps(dict(scope='Physics repair reruns on examined inputs. Synthetic control repeats across days, not independent observations.',
        policy_audits=audits,reactive_controls_identical=True,rows=rows,
        caveats=['Continuous CPU work deficit is our simulation metric, not application latency or universal SLA.','Legacy PDM/SLAV/ESV remain qualified.','Do not attribute shared packing/threshold changes to forecasting.']),indent=2)+'\n')
    print('All repaired arms present; audits:',audits)
    for r in rows:
        if r['case']=='heavy' or (r['day']=='20130813' and r['case']=='real_c'):
            print(r['day'],r['display_case'],r['arm'],r['energy_kwh'],r['continuous_cpu_work_deficit_percent'],r['migrations'])

if __name__=='__main__':main()
