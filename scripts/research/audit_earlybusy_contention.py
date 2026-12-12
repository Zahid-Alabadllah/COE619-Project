"""Separate CPU contention from direct copying in the light Azure group."""
import json
from audit_azure_margin import overloads
from audit_plan_transfers import RESULTS, analyse

out = RESULTS / "azure_day3"
folder = RESULTS / "online_holdout_20190250"
report = {}
for arm in ("cap4", "headroom5", "earlybusy"):
    run = folder / f"unseen_{arm}"
    row, _ = analyse(run)
    contention = overloads(run, row["remaining_loss_mi"])
    report[arm] = dict(energy_kwh=row["energy_kwh"], migrations=row["migrations"],
                       cpu_work_missed_pct=row["cpu_work_loss_percent"],
                       copying_mi=row["direct_copy_mi"], contention=contention)
    print(arm, report[arm])
(out / "earlybusy_contention.json").write_text(json.dumps(report, indent=2) + "\n")
