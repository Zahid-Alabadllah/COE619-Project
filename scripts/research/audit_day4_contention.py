"""Trace the measured and forecast demand before fourth-day overloads."""
import gzip
import json
from collections import defaultdict
from audit_azure_margin import overloads
from audit_plan_transfers import RESULTS, analyse
from lad_candidate import select
from audit_selection_energy import ROOT

report = {}
for day in ("20190350", "20190365"):
    folder = RESULTS / f"online_holdout_{day}"
    traces = [tuple(float(x)/100 for x in (ROOT / name).read_text().split())
              for name in (folder / "manifests/heavy.txt").read_text().splitlines()]
    pair = {}
    for arm in ("cap4", "earlybusy"):
        run = folder / f"unseen_{arm}"
        totals, _ = analyse(run)
        result = overloads(run, totals["remaining_loss_mi"])
        # Slot-boundary slices supply resident VM IDs before and at each demand step.
        members = defaultdict(set)
        active = False
        with gzip.open(run / "simulation.log.gz", "rt") as stream:
            for line in stream:
                kind, _, tail = line.partition(" ")
                if kind == "CASE_START":
                    active = "policy=LR" in tail
                if active and kind == "FLUID_WORK_SLICE":
                    fields = dict(item.split("=", 1) for item in tail.split())
                    start = float(fields["from"])
                    if start % 300 == 0:
                        members[int(start)//300, int(fields["host"])].add(int(fields["vm"]))
        events = []
        for loss, start, _, host, demand in result["largest_slices"]:
            k = int(start)//300
            if not k:
                continue
            before = sorted(members[k-1,host])
            during = sorted(members[k,host])
            events.append({"minute": k*5, "host": host, "observed_mips": demand,
                           "same_residents_at_boundaries": before == during,
                           "previous_mips": sum(traces[v][k-1]*2000 for v in before),
                           "previous_forecast_mips": sum(select(traces[v],k-1)*2000 for v in before),
                           "loss_mi_in_largest_slice": loss})
        pair[arm] = {"direct_copy_mi": totals["direct_copy_mi"],
                     "outside_copy_mi": totals["remaining_loss_mi"], "contention": result,
                     "previous_boundary": events}
        print(day, arm, events[:3])
    report[day] = pair
(RESULTS / "azure_day4" / "relief_contention.json").write_text(json.dumps(report, indent=2) + "\n")
