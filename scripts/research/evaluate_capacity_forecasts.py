"""Complete-sequence point accuracy and risk-warning audit, independent of migrations."""
import json
import math
import sys
from pathlib import Path

CODE=Path(__file__).resolve().parents[2]

def fit(values,issue):
    if issue<9:return values[issue]
    ys=values[issue-9:issue+1];mean=sum(ys)/10
    slope=sum((j-4.5)*(value-mean) for j,value in enumerate(ys))/82.5
    return max(0,min(1,mean+slope*5.5))

def main():
    root=CODE/'results/predictor_investigation/fluid_cpu'
    assert (root/'sequence_audit_plan.json').exists()
    onsets='--onsets' in sys.argv
    output=root/('sequence_accuracy_onsets.json' if onsets else 'sequence_accuracy.json')
    assert not output.exists(),'Do not overwrite measured outcomes'
    if onsets:assert (root/'onset_audit_plan.json').exists()
    results=[]
    for day in ('20110420','20110409'):
        manifests=CODE/'results/predictor_investigation'/f'online_holdout_{day}'/'manifests'
        for case in ('diurnal','real_a','real_b','real_c','heavy'):
            paths=[CODE/line.strip() for line in (manifests/(case+'.txt')).read_text().splitlines() if line.strip() and not line.startswith('#')]
            series=[[float(v)/100 for v in p.read_text().split()] for p in paths]
            assert all(len(v)==288 and all(0<=x<=1 for x in v) for v in series)
            for size in (4,8):
                scores={name:dict(n=0,absolute=0.,square=0.,tp=0,fp=0,fn=0,tn=0,onset_tp=0,onset_fp=0,onset_fn=0,onset_tn=0) for name in ('persistence','trend','persistence_guard','trend_guard')}
                for start in range(0,len(series),size):
                    group=series[start:start+size]
                    actual=[sum(vm[t] for vm in group)*.25 for t in range(288)]
                    forecasts={
                        'persistence':actual[:-1],
                        'trend':[sum(fit(vm,t) for vm in group)*.25 for t in range(287)]}
                    for issue in range(11,287):
                        target=actual[issue+1]
                        for model in ('persistence','trend'):
                            # Historical target j must be strictly before the issue.
                            errors=[actual[j]-forecasts[model][j-1] for j in range(max(1,issue-20),issue)]
                            assert len(errors)>=10
                            point=forecasts[model][issue]
                            bound=min(len(group)*.25,point+max(0,max(errors)))
                            for name,prediction in ((model,point),(model+'_guard',bound)):
                                row=scores[name];error=prediction-target
                                row['n']+=1;row['absolute']+=abs(error);row['square']+=error*error
                                warning=prediction>.99;overload=target>.99
                                row['tp' if warning and overload else 'fp' if warning else 'fn' if overload else 'tn']+=1
                                if onsets and actual[issue]<=.99:
                                    row['onset_tp' if warning and overload else 'onset_fp' if warning else 'onset_fn' if overload else 'onset_tn']+=1
                for row in scores.values():
                    row['mae_pp']=100*row.pop('absolute')/row['n']
                    row['rmse_pp']=100*math.sqrt(row.pop('square')/row['n'])
                    row['precision']=row['tp']/(row['tp']+row['fp']) if row['tp']+row['fp'] else None
                    row['recall']=row['tp']/(row['tp']+row['fn']) if row['tp']+row['fn'] else None
                results.append(dict(day=day,case=case,group_size_limit=size,groups=math.ceil(len(series)/size),models=scores))
    result=dict(scope='Complete fixed VM groups on reused inputs, no migration effects, no fresh validation; repeated synthetic day/night must not count as independent.',
        host_capacity_mips=8000,vm_capacity_mips=2000,strict_historical_target_before_issue=True,rows=results)
    output.write_text(json.dumps(result,indent=2)+'\n')
    for row in results:
        s=row['models']
        print(row['day'],row['case'],row['group_size_limit'],'MAE persistence/trend',round(s['persistence']['mae_pp'],4),round(s['trend']['mae_pp'],4),
            'trendGuard TP/FP/FN',s['trend_guard']['tp'],s['trend_guard']['fp'],s['trend_guard']['fn'])

if __name__=='__main__':main()
