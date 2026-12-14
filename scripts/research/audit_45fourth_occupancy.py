"""Locate the occupied server-minute gaps for the four-VM history check."""
import gzip
import json
from audit_selection_energy import RESULTS, audit

OUT = RESULTS / "azure_day4"


def occupancy(run):
    owners, moves = {}, []
    lr = False
    with gzip.open(run / "simulation.log.gz", "rt") as log:
        for line in log:
            kind, _, rest = line.partition(" ")
            if kind == "CASE_START":
                lr = "policy=LR" in rest
            if not lr or kind not in ("FLUID_WORK_SLICE", "MIGRATION_AUDIT"):
                continue
            row = dict(item.split("=", 1) for item in rest.split())
            if kind == "FLUID_WORK_SLICE":
                owners.setdefault(row["vm"], row["host"])
            else:
                moves.append((float(row["finish"]), row["vm"], row["source"], row["destination"]))

    hours = [0.0] * 24
    previous = 0.0

    def account(start, end):
        residents = len(set(owners.values()))
        for hour in range(24):
            hours[hour] += residents * max(0, min(end, (hour + 1) * 3600) - max(start, hour * 3600)) / 60

    for finish, vm, source, dest in sorted(moves):
        account(previous, finish)
        assert owners[vm] == source
        owners[vm] = dest
        previous = finish
    account(previous, 86400)
    assert abs(sum(hours) - audit(run)["occupied_host_hours"] * 60) < .1
    return hours


results = {}
for day in ("20190350", "20190365"):
    folder = RESULTS / f"online_holdout_{day}"
    base = occupancy(folder / "unseen_cap4")
    candidate = occupancy(folder / "unseen_45fourth")
    delta = [b - a for a, b in zip(base, candidate)]
    results[day] = dict(baseline=base, candidate=candidate, difference=delta)
    print(day, sum(delta), sorted(enumerate(delta), key=lambda x: -x[1])[:5])
(OUT / "45fourth_hourly_occupancy.json").write_text(json.dumps(results, indent=2) + "\n")
