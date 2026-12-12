"""Compare shutdown opportunities and CPU work across the three Azure policy arms."""
import json
import sys
from audit_plan_transfers import RESULTS, analyse
from summarize_evacuation_uptime import measures

out = RESULTS / "azure_day3"
days = json.loads((out / "days.json").read_text())
report = {}
for day in days[:1] if "--trace" in sys.argv else days:
    report[day] = {}
    for arm in ("cap4", "earned") if "--trace" in sys.argv else ("cap4", "earned", "safe4", "forecast5", "headroom5", "earlybusy"):
        path = RESULTS / f"online_holdout_{day}" / f"unseen_{arm}"
        row, _ = analyse(path)
        if arm in ("safe4", "forecast5", "headroom5", "earlybusy"):
            def options(folder):
                return json.loads((folder / "run.json").read_text(encoding="utf-8-sig"))["java_options"]
            expected = options(path.with_name("unseen_earned")).replace("unseen_earned", f"unseen_{arm}")
            actual = options(path)
            flags = {"safe4": ("safeFourth",), "pay4": ("safeFourth", "fourthPayback"),
                     "pay10": ("safeFourth", "fourthPayback", "twoIntervals"), "active4": ("safeFourth", "fourthActiveOnly"), "forecast5": ("safeFourth", "forecastFifth"), "headroom5": ("safeFourth", "forecastFifth", "fifthHeadroom"), "earlybusy": ("safeFourth", "forecastFifth", "fifthHeadroom", "earlyBusyRelief")}
            for flag in flags[arm]:
                arg = f" -Dcoe619.{flag}=true"
                assert arg in actual
                actual = actual.replace(arg, "", 1)
            assert actual == expected
            checks = json.loads((out / f"{day}_{arm}_checks.json").read_text())
            assert checks["counts"]["continuous_work_checks"] == 3
            assert checks["max_trend_replay_difference"] == 0
        row["empty_periods"] = measures(path)["empty_periods"]
        report[day][arm] = row
        assert abs(row["offered_mi"] - report[day]["cap4"]["offered_mi"]) < .01
        periods = row["empty_periods"]
        four = [r for r in periods if len(r["departed_vms"]) == 4]
        print(day, arm, round(row["energy_kwh"],5), row["migrations"], round(row["cpu_work_loss_percent"],7),
              round(row["powered_host_hours"],3), len(periods), len(four), round(sum(r["seconds"] for r in four)/60),
              [(round(r["start"]/60),round(r["end"]/60),r["host"]) for r in four][:12], flush=True)
if "--trace" not in sys.argv:
    (out / "earlybusy_comparison.json").write_text(json.dumps(report, indent=2) + "\n")
