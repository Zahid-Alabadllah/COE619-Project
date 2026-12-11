"""Independent raw-demand/trend-buffer replay for the isolated fluid CPU study."""
import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

CODE=Path(__file__).resolve().parents[2]


def fields(line):
    return dict(item.split('=',1) for item in line.split()[1:])


def trend(points):
    if len(points)<10:return points[0][1]
    mt=sum(p[0] for p in points)/len(points);mu=sum(p[1] for p in points)/len(points)
    xx=sum((p[0]-mt)**2 for p in points)
    xy=sum((p[0]-mt)*(p[1]-mu) for p in points)
    return max(0.,min(1.,mu+(xy/xx if xx else 0)*(points[0][0]+300-mt)))


def window(history,issue,value):
    chosen=[(issue,value)]
    for p in reversed(history):
        if p[0]<issue-1e-6 and chosen[-1][0]-p[0]>=300-1e-6:chosen.append(p)
        if len(chosen)==10:break
    return chosen


def near(actual,expected,label):
    assert abs(actual-expected)<=max(1e-7,abs(expected)*1e-10),(label,actual,expected)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--control',type=Path)
    args=parser.parse_args()
    rows=list(csv.DictReader((args.run/'experiments.csv').open()))
    metadata=json.loads((args.run/'run.json').read_text(encoding='utf-8-sig'))
    assert metadata['fluid_cpu'] and metadata['observation_mode']=='synchronous_exact_window'
    assert metadata['risk_mode'] in ('current','blend','blend_cautious','blend_lad','trend','trend_guard','trend_q90','persistence_guard','persistence_q90'),'Unsupported model replay'
    estimate_points=lambda points:points[0][1] if metadata['risk_mode'].startswith('persistence_') else trend(points)
    inputs={};capacities={};observations=defaultdict(list);counts=defaultdict(int)
    group_scores={};work_ledgers={};max_difference=0.;last_group={}
    for line in gzip.open(args.run/'simulation.log.gz','rt'):
        if line.startswith('CASE_START '):
            state=fields(line);case=state['scenario'];policy=state['policy'];observations=defaultdict(list);last_group={}
            vm_rows=list(csv.DictReader((args.run/'metric_audit'/f'{case}-{policy}-vms.csv').open()))
            assert all(v['job_status']=='INEXEC' for v in vm_rows),'This verifier expects persistent jobs'
            capacities={v['vm']:float(v['capacity_mips']) for v in vm_rows}
            inputs={v['vm']:list(map(float,(CODE/v['trace']).read_text().split())) for v in vm_rows}
        elif line.startswith('VM_DEMAND_SAMPLE '):
            p=fields(line);time=float(p['time']);value=float(p['fraction']);vm=p['vm']
            near(value,inputs[vm][int(time//300)%288]/100,'observed raw input')
            if observations[vm]:assert time-observations[vm][-1][0]>=300-1e-6
            observations[vm].append((time,value));counts['raw_samples']+=1
        elif line.startswith('FORECAST_STEP_LIMIT '):
            p=fields(line);time=float(p['time']);ids=p['vms'].split(';');previous_bin=int(time//300)-1
            current=sum(capacities[v]*inputs[v][int(time//300)%288]/100 for v in ids);past=0.;missing=False
            for vm in ids:
                prior=[(t,y) for t,y in observations[vm] if t<time-1e-6 and int(t//300)==previous_bin]
                if prior:past+=prior[-1][1]*capacities[vm]
                else:missing=True
            near(current,float(p['current']),'step current');near(past,float(p['past']),'step observed past')
            assert (p['missing']=='true')==missing
            headroom=(1-metadata['risk_threshold'])*8000;near(headroom,float(p['headroom']),'step headroom')
            expected=metadata['risk_threshold'] if missing or abs(current-past)>headroom+1e-6 else metadata['forecast_risk_threshold']
            near(expected,float(p['threshold']),'causal step threshold');counts['step_limit_checks']+=1
        elif line.startswith('VM_BLEND_FORECAST '):
            from evaluate_blend_selector import select as blend
            if metadata['risk_mode']=='blend_cautious':from evaluate_regularized_blend import select as blend
            if metadata['risk_mode']=='blend_lad':
                import lad_candidate
                if not hasattr(lad_candidate,'_replay_point_cache'):
                    from functools import lru_cache
                    original_point=lad_candidate.ar_lad
                    @lru_cache(maxsize=8192)
                    def cached_point(values):return original_point(values,len(values)-1)
                    # Numerical fit uses only this causal21-value window. Cache analysis work,
                    # without changing the frozen predictor source or its inputs/results.
                    lad_candidate.ar_lad=lambda values,t:cached_point(tuple(values[max(0,t-20):t+1]))
                    lad_candidate._replay_point_cache=cached_point
                blend=lad_candidate.select
            p=fields(line);time=float(p['time']);vm=p['vm'];values=json.loads(p['samples'])
            # Reconstruct the contiguous five-minute input independently from recorded observations.
            expected=[inputs[vm][int(time//300)%288]/100];last=time;last_bin=int(time//300)
            for timestamp,value in reversed(observations[vm]):
                if timestamp>=time-1e-6:continue
                if p.get('alignment')=='trace_bins':
                    bin_index=int(timestamp//300)
                    if bin_index>=last_bin:continue
                    if last_bin-bin_index!=1:break
                    last_bin=bin_index
                elif abs(last-timestamp-300)>1e-6:break
                expected.append(value);last=timestamp
            expected.reverse()
            assert len(values)==len(expected) and values[:-1]==expected[:-1],'Past blend history differs from recorded observations'
            # Current demand divides MIPS by capacity in Java; raw-file replay can differ by one ULP.
            assert abs(values[-1]-expected[-1])<=1e-12,('Current CPU reconstruction',values[-1],expected[-1])
            estimate=blend(values,len(values)-1);difference=abs(estimate-float(p['estimate']))
            max_difference=max(max_difference,difference);near(estimate,float(p['estimate']),'blend replay')
            counts['blend_forecasts']+=1
        elif line.startswith('VM_TREND_FORECAST '):
            p=fields(line);time=float(p['time']);vm=p['vm']
            samples=[tuple(map(float,item.split(':'))) for item in p['samples'].split(';')]
            assert len(samples)<=10 and samples[0][0]==time
            near(samples[0][1],inputs[vm][int(time//300)%288]/100,'current raw input')
            for old in samples[1:]:
                assert old[0]<time-1e-6 and old in observations[vm]
            assert all(a[0]-b[0]>=300-1e-6 for a,b in zip(samples,samples[1:]))
            estimate=trend(samples);difference=abs(estimate-float(p['estimate']))
            max_difference=max(max_difference,difference);near(estimate,float(p['estimate']),'OLS replay')
            counts['trend_forecasts']+=1
        elif line.startswith('GROUP_FORECAST_RISK '):
            p=fields(line);time=float(p['time']);ids=p['vms'].split(';')
            point=0.
            for vm in ids:
                value=inputs[vm][int(time//300)%288]/100
                point+=capacities[vm]*estimate_points(window(observations[vm],time,value))
            margin=0.;pairs=0;newest=None;residuals=[]
            reference=observations[ids[0]]
            for target,_ in reversed(reference):
                if pairs>=20:break
                if target>=time-1e-6:continue
                error=0.;available=True
                for vm in ids:
                    history=observations[vm];matches=[i for i,pair in enumerate(history) if pair[0]==target]
                    if not matches or matches[0]<1:available=False;break
                    i=matches[0];previous=history[i-1]
                    if abs(target-previous[0]-300)>1:available=False;break
                    estimate=estimate_points(window(history[:i],previous[0],previous[1]))
                    error+=capacities[vm]*(history[i][1]-estimate)
                if available:
                    residuals.append(error);margin=max(margin,error);pairs+=1
                    if newest is None:newest=target
            if pairs>=10 and metadata['risk_mode'].endswith('_q90'):margin=max(0,sorted(residuals)[math.ceil(.9*pairs)-1])
            if pairs<10:margin=0.
            bound=min(sum(capacities[v] for v in ids),point+margin)
            near(float(p['point']),point,'group point');near(float(p['margin']),margin,'past-error margin')
            near(float(p['bound']),bound,'group bound');assert int(p['pairs'])==pairs
            if pairs:assert float(p['newest'])<time-1e-6
            last_group[p['host'],p['time']]=(ids,bound);counts['group_guards']+=1
            if time+300<86400:
                actual=sum(capacities[v]*inputs[v][int((time+300)//300)%288]/100 for v in ids)
                key=(case,policy,time,tuple(ids))
                if key in group_scores:
                    for before,after in zip(group_scores[key],(point,actual,bound)):near(before,after,'repeated group estimate')
                group_scores[key]=(point,actual,bound)
        elif line.startswith('CAPACITY_RISK '):
            p=fields(line)
            assert not metadata.get('forecast_evacuation_only'), 'Forecast used for overload detection'
            assert (p['warning']=='true')==(float(p['forecast'])>float(p.get('threshold',metadata['risk_threshold'])))
            counts['overload_warnings']+=p['warning']=='true'
        elif line.startswith('DESTINATION_RISK '):
            p=fields(line);assert (p['accepted']=='true')==(float(p['forecast'])<=float(p.get('threshold',metadata['risk_threshold'])))
            assert not metadata.get('forecast_evacuation_ranking_only'), 'Ranking study cannot veto a destination'
            if metadata.get('forecast_evacuation_only'):
                assert p['evacuation']=='true' and metadata['risk_mode']=='blend_lad'
            counts['destination_checks']+=1
            counts['destination_rejections']+=p['accepted']=='false'
        elif line.startswith('EVACUATION_PLAN '):
            p=fields(line)
            assert metadata.get('forecast_evacuation_only') and 0<int(p['destinations'])<=int(p['vms'])
            counts['evacuation_plans']+=1
            counts['single_destination_plans']+=int(p['destinations'])==1
        elif line.startswith('POWERED_PLAN_CHOICE '):
            p=fields(line)
            assert metadata['destination_ranking']=='forecast_plan' and int(p['candidates'])>=1
            if 'coe619.forecastTieOnly=true' in metadata['java_options']:
                plan_choice = p
            else:
                assert int(p['selected'])<=int(p['baseline'])
            counts['plan_comparisons']+=1
            counts['changed_plans']+=int(p['selected'])<int(p['baseline'])
        elif line.startswith('FORECAST_TIE '):
            p = fields(line)
            assert 'coe619.forecastTieOnly=true' in metadata['java_options']
            assert int(p['original']) <= int(plan_choice['baseline'])
            assert int(p['selected']) == int(plan_choice['selected']) >= int(p['original'])
            assert int(p['selected']) >= -300 * int(p['sources'])
            assert 0 <= int(p['updates']) < int(plan_choice['candidates'])
            counts['tie_checks'] += 1
            counts['accepted_higher_risk_score'] += int(p['selected']) > int(p['original'])
            counts['tie_updates'] += int(p['updates'])
        elif line.startswith('FLUID_WORK_AUDIT '):
            p=fields(line);work_ledgers[p['scenario'],p['policy']]=p
        elif line.startswith(('POWER_AUDIT ','POWER_HISTORY_AUDIT ')):
            assert line.strip().endswith('=0');counts['zero_power_checks']+=1
        elif line.startswith('PLACEMENT_AUDIT '):
            for key in ('repeatedEntries','crossHostWithoutMigration','wrongHost','overCapacity','missingUnfinished','residentNotCreated'):assert f'{key}=0' in line
            counts['clean_placement_checks']+=1
    if 'coe619.forecastTieOnly=true' in metadata['java_options']:
        assert counts['tie_checks'] == counts['plan_comparisons'] > 0
    assert counts['zero_power_checks']==2*len(rows) and counts['clean_placement_checks']==len(rows)
    if metadata['risk_mode'] in ('trend_guard','trend_q90','persistence_guard','persistence_q90'):assert counts['group_guards']>0
    assert all(float(row['end_time_s'])==86400 and row['vms']==row['vms_created'] and row['cloudlets_finished']=='0' for row in rows)
    metrics=[]
    for row in rows:
        path=args.run/'nominal_cpu_audit'/f"{row['scenario']}-{row['policy']}-samples.csv"
        raw=loss=0.
        for sample in csv.DictReader(path.open()):
            desired=float(sample['raw_demand_mips']);delivered=float(sample['delivered_work_mips']);weight=float(sample['weight_seconds'])
            assert 0<=delivered<=desired+1e-6
            assert sample['listener_time']==sample['observation_time']
            raw+=desired*weight;loss+=max(0,desired-delivered)*weight
        computed=loss/raw if raw else 0.
        if metadata.get('fluid_model_revision')!='time_consistent_v2':near(float(row['unmet_demand']),computed,'sampled nominal shortfall')
        vm_rows=list(csv.DictReader((args.run/'metric_audit'/f"{row['scenario']}-{row['policy']}-vms.csv").open()))
        progress=sum(float(v['progress_mi']) for v in vm_rows)
        if metadata.get('fluid_model_revision')=='time_consistent_v2':
            ledger=work_ledgers[row['scenario'],row['policy']]
            offered=float(ledger['offeredMI']);delivered=float(ledger['deliveredMI'])
            assert 0<=delivered<=offered+1e-6
            near(float(row['unmet_demand']),float(ledger['shortfall']),'continuous shortfall')
            near(float(ledger['shortfall']),(offered-delivered)/offered if offered else 0,'continuous work ratio')
            exact=0.
            for v in vm_rows:
                values=list(map(float,(CODE/v['trace']).read_text().split()));start=float(v['job_start']);end=float(v['observed_end'])
                exact+=sum(max(0,min(end,(i+1)*300)-max(start,i*300))*value/100*float(v['capacity_mips']) for i,value in enumerate(values))
            assert abs(exact-offered)<=max(.01,exact*1e-10),('Offered-work integral',exact,offered)
            assert abs(progress-delivered)<=float(ledger['roundingBoundMI'])+.01,('Framework progress disagrees',progress,delivered)
            assert abs(float(row['energy_j'])-float(ledger['energyFromWorkJ']))<=.11,'Energy/work mismatch'
            counts['continuous_work_checks']+=1
        metrics.append(dict(case=row['scenario'],policy=row['policy'],energy_kwh=float(row['energy_kwh']),
            sampled_nominal_shortfall=computed,saturation=float(row['slatah']),migrations=int(row['migrations']),
            continuous_shortfall=float(row['unmet_demand']) if metadata.get('fluid_model_revision')=='time_consistent_v2' else None,progress_mi=progress))
    if args.control:
        old=list(csv.DictReader((args.control/'experiments.csv').open()));assert len(old)==len(rows)
        for before,after in zip(old,rows):
            if after['policy']!='LR':assert before==after,'Reactive baselines changed across arms'
    scored=list(group_scores.values())
    coverage=dict(unique_issued_groups=len(scored),upper_bound_misses=sum(actual>bound+1e-7 for _,actual,bound in scored),
        empirical_coverage=sum(actual<=bound+1e-7 for _,actual,bound in scored)/len(scored) if scored else None,
        point_mae_mips=sum(abs(actual-point) for point,actual,_ in scored)/len(scored) if scored else None,
        scope='Descriptive coverage of issue-selected hypothetical VM groups under fixed membership, deduplicated. Not a nominal confidence guarantee, full-sequence sample or actual post-migration host outcome.')
    result=dict(counts=counts,max_trend_replay_difference=max_difference,metrics=metrics,issued_group_coverage=coverage,
        forecast_scoring_scope='Issued hypothetical VMgroups under fixed membership, not unbiased operational future-host accuracy. Data provenance is in run.json.',
        historical_targets_strictly_before_issue=True,all_jobs_retained=True)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(counts=counts,max_difference=max_difference),indent=2))


if __name__=='__main__':main()
