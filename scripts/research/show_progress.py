"""Print a short advisor brief directly from verified research summaries."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/'results/predictor_investigation'

def read(name):
    return json.loads((DATA/name).read_text())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    stress = read('step_stress_validation/summary.json')
    heavy = read('fluid_cpu/step_forecast_summary.json')
    first = read('rnd_lad_stable_recheck/results.json')
    later = read('rnd_lad_stable_fixed_days/results.json')
    selection = read('step_selection_validation/summary.json')
    gains = [100*(1-r['scores']['blend']['mae_pp']/r['scores']['previous']['mae_pp']) for r in first['rows']]
    gains += [100*(1-r['models']['blend']['mae_pp']/r['models']['previous']['mae_pp']) for r in later['rows']]
    assert len(gains)==6
    lines = [
        'COE619 | Short research progress brief | Prepared 6 December 2026',
        'Zahid Alabadllah | Advisor: Dr. Mohamed Faten Zhani',
        'Research since the November meeting. PR2 remains a separate frozen record.',
        '',
        '1. What changed',
        '- Built a stronger five-minute CPU predictor using recent VM history.',
        '  It fits a line to consecutive readings using absolute errors (LAD),',
        '  then blends that estimate with the current CPU value using past errors.',
        f'- Average forecast error fell {min(gains):.1f}-{max(gains):.1f}% versus our previous blend',
        '  across six grouped views of three September workload days.',
        '  It beat OLS and unchanged CPU on those views, but some large-error',
        '  scores worsened. These are numerical-repair rechecks of examined data,',
        '  not six independent datasets or a claim of universal accuracy.',
        '- Corrected CPU-work timing, migration bookkeeping and power accounting.',
        '- Added a separate CPU-sharing study where overload prevention matters.',
        '- Added a causal risk rule: use a stricter forecast limit when recent',
        '  load changes exceed the spare CPU margin. It never reads future samples.',
        '',
        '2. Current policy results on two heavy DEVELOPMENT cases',
        'Energy: lower is better. CPU loss: requested CPU work not delivered',
        'during the simulation, as a percentage of requested work.',
        'This is our simulation metric, not a measured application SLA.',
        'Case / policy           Energy kWh   CPU loss %   VM moves',
    ]
    for day, label in [('20110420','Heavy A'),('20110409','Heavy B')]:
        for row in heavy['rows']:
            if row['case']==day:
                model='Candidate' if row['model']=='LR' else row['model']
                lines.append(f"{label+' / '+model:<24}{row['energy_kwh']:>9.3f}{row['work_loss_percent']:>13.6f}{row['migrations']:>11}")
        path=DATA/f'online_holdout_{day}/review95_v1_current/experiments.csv'
        control=next(r for r in csv.DictReader(path.open()) if r['policy']=='LR')
        lines.append(f"{label+' / Forecast off':<24}{float(control['energy_kwh']):>9.3f}{100*float(control['unmet_demand']):>13.6f}{int(control['migrations']):>11}")
    lines += [
        'The candidate beats IQR on all three measures in these two cases.',
        'However, forecasting OFF saves still more energy and loses more CPU work.',
        'Therefore the IQR energy gain cannot be credited to prediction alone.',
        '',
        '3. New validation and limits',
        f"- {stress['policy_runs']} constructed stress runs passed power, placement and CPU-work checks.",
        f"- {stress['exact_forecast_replays']:,} forecast calculations matched the independent replay exactly.",
        '- Synchronized ramps and abrupt steps: forecasting made no difference.',
        '- Random bursts: forecasting reduced CPU loss and moves, but used 1.16%',
        '  more energy than the matching forecast-off control.',
        '- A separate unused-VM cohort was quiet: all policies tied. It does not',
        '  establish a predictive benefit under heavy load.',
        '',
        '4. Latest focused experiment: which VM should move?',
        'Choose the VM whose CPU demand is forecast to fall most, versus choosing',
        'the VM using the most CPU now. Everything else stays the same.',
    ]
    for row in selection['comparisons']:
        if row['reference']=='current_selection':
            label='Heavy A' if row['day']=='20110420' else 'Heavy B'
            lines.append(f"- {label}: energy change {row['energy_change_percent']:+.2f}%, "
                         f"CPU-loss change {row['cpu_work_loss_change_percentage_points']:+.6f} percentage points, "
                         f"{row['migration_change']:+d} migrations.")
    lines += [
        'A scoped prediction-driven benefit in Heavy A; Heavy B is a trade-off.',
        'Both are reused development cases. The existing minimum-migration-time',
        'selection still uses slightly less energy in both, so no replacement yet.',
        '',
        '5. What I can confidently say to my advisor',
        'I now have a stronger predictor and a more thoroughly checked simulator.',
        'The complete policy beats IQR in two development cases, but prediction',
        'itself still mainly trades extra energy for lower CPU loss. Forecast-based',
        'VM selection has one demonstrated energy benefit versus current-CPU',
        'selection, but it needs broader validation and does not beat every option.',
        'I need to agree an acceptable CPU-performance constraint before calling',
        'an energy/performance trade-off a final project success.',
        '',
        'Show in VS Code (from COE619-Project-Code):',
        '  python scripts/research/show_progress.py',
        '  scripts/research/CpuLadModel.java: forecast calculation',
        '  scripts/research/CpuForecastBlend.java: weighting from past errors',
        '  scripts/research/ResearchRiskPolicy.java: forecastRiskThreshold/isOverloaded',
        'Evidence: results/predictor_investigation/fluid_cpu/step_forecast_summary.json',
        '          results/predictor_investigation/step_stress_validation/summary.json',
        '          results/predictor_investigation/step_selection_validation/summary.json',
        '          results/predictor_investigation/rnd_lad_stable_recheck/results.json',
        '          results/predictor_investigation/rnd_lad_stable_fixed_days/results.json',
        'The LR output label identifies the experimental candidate in these runs;',
        'it does not mean the original OLS model. Check each run.json for settings.'
    ]
    text='\n'.join(lines)+'\n'
    if args.save:
        folder=ROOT/'docs/meetings/2026-12-06_Research_Progress'
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'Research_Progress_Brief.txt').write_text(text,encoding='utf-8')
    print(text)

if __name__=='__main__':
    main()
