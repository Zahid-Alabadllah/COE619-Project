"""Energy/performance frontier on identical examined CPU-sharing cases."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 base=ROOT/'results/predictor_investigation';rows=[]
 for day in ('20110420','20110409'):
  candidates={}
  sources={'reactive99':f'blend_complete_v1_current','blend':f'blend_bins_v2_full','cautious':f'cautious_v1_heavy','lad':f'lad_complete_v1'}
  for name,label in sources.items():
   values=[r for r in csv.DictReader((base/f'online_holdout_{day}/{label}/experiments.csv').open()) if r['scenario']=='heavy']
   if name=='reactive99':
    for r in values[:2]:candidates[r['policy']]=dict(energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations']))
   r=values[-1];candidates[name]=dict(energy_kwh=float(r['energy_kwh']),cpu_work_loss_percent=100*float(r['unmet_demand']),migrations=int(r['migrations']))
  for name,value in candidates.items():
   dominated=[other for other,v in candidates.items() if other!=name and v['energy_kwh']<=value['energy_kwh'] and v['cpu_work_loss_percent']<=value['cpu_work_loss_percent'] and (v['energy_kwh']<value['energy_kwh'] or v['cpu_work_loss_percent']<value['cpu_work_loss_percent'])]
   rows.append(dict(day=day,model=name,**value,dominated_by=dominated))
 result=dict(priority='Energy first subject to acceptable CPU performance; acceptable limit not yet agreed with advisor.',scope='Examined heavy cases, identical physical setup. Continuous CPU-work deficit is a project simulation metric, not application SLA. Frontier is descriptive, not fresh validation or a forecasting-attribution claim.',rows=rows)
 out=base/'fluid_cpu/energy_performance_frontier.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n')
 for r in rows:print(r['day'],r['model'],r['energy_kwh'],round(r['cpu_work_loss_percent'],6),'dominated by',r['dominated_by'])
if __name__=='__main__':main()
