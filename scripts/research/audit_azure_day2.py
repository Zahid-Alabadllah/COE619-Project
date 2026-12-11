"""Compare server vacancy and excess demand against the continuous work ledger."""
from audit_azure_margin import overloads
from audit_plan_transfers import RESULTS, analyse
from summarize_evacuation_uptime import measures
import json
out=RESULTS/'azure_day2'
report={}
for day in json.loads((out/'days.json').read_text()):
    report[day]={}
    for arm in ['cap4','adaptive','spread','guard','first','early','relief','fit','just','select','rise','space','nudge','warm','settle','earned']:
        run=RESULTS/f'online_holdout_{day}'/f'unseen_{arm}'
        r,moves=analyse(run)
        checks=json.loads((out/f'{day}_{arm}_checks.json').read_text())
        assert checks['counts']['continuous_work_checks']==3 and checks['max_trend_replay_difference']==0
        periods=measures(run)['empty_periods']
        r['empty_minutes_by_size']={n:sum(p['seconds']/60 for p in periods if len(p['departed_vms'])==n) for n in range(1,5)}
        r['periods']=periods
        r['largest_shortages']=overloads(run,r['remaining_loss_mi'])
        report[day][arm]=r
        assert abs(r['offered_mi']-report[day]['cap4']['offered_mi'])<.01
        print(day,arm,*[round(r[k],7) for k in ('energy_kwh','migrations','cpu_work_loss_percent')],list(map(round,r['empty_minutes_by_size'].values())),round(r['largest_shortages']['shortage_mi']),round(r['remaining_loss_mi']),flush=True)
(out/'diagnosis.json').write_text(json.dumps(report,indent=2)+'\n')
