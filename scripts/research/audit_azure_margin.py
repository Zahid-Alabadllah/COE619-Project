"""Audit CPU loss and transfer timing on the three previously studied Azure groups."""
import gzip
import json
from collections import defaultdict
from audit_plan_transfers import RESULTS, analyse

out = RESULTS / "azure_shutdown"


def overloads(run, expected):
    active = False
    demand = defaultdict(lambda: defaultdict(float))
    with gzip.open(run / "simulation.log.gz", "rt") as stream:
        for line in stream:
            if line.startswith("CASE_START "):
                active = "policy=LR" in line
            if active and line.startswith("FLUID_WORK_SLICE "):
                p = dict(item.split("=") for item in line.split()[1:])
                events = demand[int(p["host"])]
                events[float(p["from"])] += float(p["demand"])
                events[float(p["to"])] -= float(p["demand"])
    losses = []
    for host, events in demand.items():
        total = start = 0
        for end, delta in sorted(events.items()):
            if total > 8000.000001:
                losses.append(((total-8000)*(end-start), start, end, host, total))
            total += delta
            start = end
    total = sum(x[0] for x in losses)
    # Keep any mismatch between integrated host demand and the VM ledger visible.
    return dict(shortage_mi=total, residual_mi=expected-total, overloaded_host_seconds=sum(x[2]-x[1] for x in losses),
                largest_slices=sorted(losses,reverse=True)[:5])


if __name__ == '__main__':
    variants = {
        'buffered': ['batchBuffer', 'adaptiveBatch'],
        'adaptive': ['adaptiveBatch'],
        "margin": ["triggerMargin"],
        "spread": ["spreadForecast"],
        "both": ["spreadForecast", "triggerMargin"],
        "three": ["spreadForecast"],
    }
    summary = {}
    for day in json.loads((out/"days.json").read_text()):
        folder = RESULTS / f"online_holdout_{day}"
        rows = {}
        for arm in ("cap4", "delayed", *variants):
            run = folder / f"unseen_{arm}"
            check = json.loads((out/f"{day}_{arm}_checks.json").read_text())
            assert check["counts"]["continuous_work_checks"] == 3 and check["max_trend_replay_difference"] == 0
            options = json.loads((run/"run.json").read_text(encoding="utf-8-sig"))["java_options"]
            if arm == "delayed":
                original = options
            if arm in variants:
                extra = "".join(f" -Dcoe619.{flag}=true" for flag in variants[arm])
                expected = original.replace("unseen_delayed", f"unseen_{arm}").replace(
                    " -Dcoe619.waitForPlan=true", extra + " -Dcoe619.waitForPlan=true")
                if arm == "three":
                    expected = expected.replace("maxEvacuationVms=4", "maxEvacuationVms=3")
                assert options == expected, (day, arm)
            row, _ = analyse(run)
            row["overload"] = overloads(run, row["remaining_loss_mi"])
            rows[arm] = row
            base = rows["cap4"]
            assert abs(row["offered_mi"] - base["offered_mi"]) < .01
            saving = 100*(1-row["energy_kwh"]/base["energy_kwh"])
            print(day,arm,round(saving,4),row["migrations"],round(row["cpu_work_loss_percent"],7),
                  round(row["direct_copy_mi"]),round(row["remaining_loss_mi"]), round(row["overload"]["residual_mi"],2))
        summary[day] = rows
    (out/"cpu_diagnosis.json").write_text(json.dumps(summary,indent=2)+"\n")
