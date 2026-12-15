"""Compare the day-6 history variants with the four-VM baseline."""
import argparse
import json

from audit_plan_transfers import RESULTS, analyse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day7", action="store_true")
    parser.add_argument("--day8", action="store_true")
    parser.add_argument("--day9", action="store_true")
    parser.add_argument("--day10", action="store_true")
    args = parser.parse_args()
    output = RESULTS / next((f"azure_day{day}" for day in range(7, 11) if getattr(args, f"day{day}")), "azure_day6")
    runs = ("unseen_cap4", "residual_targethistory", "residual_shorthistory",
            "residual_open3", "residual_open2", "residual_open1",
            "residual_fullfifth", "residual_fullfifth1", "residual_fullfourth4")
    if args.day7:
        runs = ("unseen_cap4", "residual_fullfourth4", "residual_fullfourth3",
                "residual_fourthrisk", "residual_fourthsearch")
    if args.day8:
        runs = ("unseen_cap4", "residual_fourthsearch", "residual_fullthird1", "residual_fullthird2", "residual_fullthird3")
    if args.day9:
        runs = ("unseen_cap4", "residual_fullthird3", "residual_earlycpu", "residual_cpuheadroom")
    if args.day10:
        runs = ("unseen_cap4", "residual_cpuheadroom", "residual_day10_noheadroom",
                "residual_day10_fourth3", "residual_day10_fourth2", "residual_day10_fifth3",
                "residual_day10_outlier", "residual_day10_peaktie", "residual_day10_largepeaktie",
                "residual_day10_lowhistory", "residual_day10_recentpeaktie",
                "residual_day10_peak_noheadroom", "residual_day10_busypeaktie",
                "residual_day10_busypeaktie85", "residual_day10_busypeaktie80",
                "residual_day10_busypeaktie85_outlier", "residual_day10_busypeaktie85_outlier_cost")
    report = {}
    for day in json.loads((output / "days.json").read_text()):
        metrics = {}
        for label in runs:
            run = RESULTS / f"online_holdout_{day}" / label
            if not (run / "invariants.json").exists():
                continue
            assert json.loads((run / "invariants.json").read_text())["passed"]
            row, _ = analyse(run)
            trial = {key: row[key] for key in (
                "energy_kwh", "migrations", "offered_mi", "missed_mi",
                "cpu_work_loss_percent", "powered_host_hours")}
            if label != "unseen_cap4":
                baseline = metrics["unseen_cap4"]
                assert abs(trial["offered_mi"] - baseline["offered_mi"]) < 0.01
                trial["passed"] = all(trial[key] < baseline[key]
                                      for key in ("energy_kwh", "migrations", "missed_mi"))
            metrics[label] = trial
        report[day] = metrics
    (output / "history_variants.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
