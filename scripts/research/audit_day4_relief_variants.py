"""Compare shutdown opportunities and CPU work across the three Azure policy arms."""
import json
import sys
from audit_plan_transfers import RESULTS, analyse
from summarize_evacuation_uptime import measures

out = RESULTS / "azure_day4"
days = json.loads((out / "days.json").read_text())
report = {}
flags = {
    "cap4": ((), ()),
    "earlybusy": ((), ()),
    "35soft": (("hourDemandGuard", "hourDemandSteps=7", "hourDemandFourthOnly", "relaxOldestDemand"), ()),
    "40fourth": (("hourDemandGuard", "hourDemandSteps=8", "hourDemandFourthOnly"), ()),
    "35fourth": (("hourDemandGuard", "hourDemandSteps=7", "hourDemandFourthOnly"), ()),
    "30fourth": (("hourDemandGuard", "hourDemandSteps=6", "hourDemandFourthOnly"), ()),
    "45fourth": (("hourDemandGuard", "hourDemandSteps=9", "hourDemandFourthOnly"), ()),
    "45fifth": (("hourDemandGuard", "hourDemandSteps=9", "hourDemandFifthOnly"), ()),
    "45guard": (("hourDemandGuard", "hourDemandSteps=9"), ()),
    "halfguard": (("hourDemandGuard", "hourDemandSteps=6"), ()),
    "hourguard": (("hourDemandGuard",), ()),
    "largestrelief": (("largestReliefVm",), ()),
    "reliefdest": (("forecastReliefTarget",), ()),
    "risewarn": (("recentRiseWarning",), ()),
    "recent": (("recentDemandGuard",), ()),
    "buffwarn": (("widerReliefWarning", "reliefForecastBuffer"), ()),
    "wider": (("widerReliefWarning",), ()),
    "reactive95": (("reactiveReliefMargin",), ("earlyBusyRelief",)),
}
for day in days:
    report[day] = {}
    for arm, (added, removed) in flags.items():
        path = RESULTS / f"online_holdout_{day}" / f"unseen_{arm}"
        row, _ = analyse(path)
        if arm in ("wider", "reactive95", "recent", "buffwarn", "risewarn", "reliefdest", "largestrelief", "hourguard", "halfguard", "45guard", "45fifth", "45fourth", "30fourth", "35fourth", "40fourth", "35soft"):
            def options(folder):
                metadata = json.loads((folder / "run.json").read_text(encoding="utf-8-sig"))
                return metadata["java_options"]
            expected = set(options(path.with_name("unseen_earlybusy")).replace("unseen_earlybusy", f"unseen_{arm}").split())
            expected -= {f"-Dcoe619.{flag}=true" for flag in removed}
            expected |= {f"-Dcoe619.{flag}" if "=" in flag else f"-Dcoe619.{flag}=true" for flag in added}
            assert set(options(path).split()) == expected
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
    (out / "relief_variants.json").write_text(json.dumps(report, indent=2) + "\n")
