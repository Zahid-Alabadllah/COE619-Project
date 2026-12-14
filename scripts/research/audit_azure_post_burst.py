"""Screen complete evacuations against archived Azure day-three placements."""
import gzip
import itertools
import json
import sys

from audit_selection_energy import ROOT, RESULTS, audit
from lad_candidate import select

day = sys.argv[1] if len(sys.argv) > 1 else "20190250"
custom_run = sys.argv[2] if len(sys.argv) > 2 else None
candidate = custom_run or ("safe4" if day == "20190250" else "45fourth")
folder = RESULTS / f"online_holdout_{day}"
window = range(720, 1070, 5) if custom_run else range(460, 576, 5)
traces = [
    [float(x) * 20 for x in (ROOT / name).read_text().splitlines()]
    for name in (folder / "manifests/heavy.txt").read_text().splitlines()
]
points = range(0, 86400, 300)
fractions = [tuple(x / 2000 for x in series) for series in traces]
replayed = [[select(series, i) * 2000 for series in fractions] for i in range(288)]


def load_run(run):
    owners = {}
    moves = []
    forecast = {}
    decisions = {}
    active = False
    with gzip.open(run / "simulation.log.gz", "rt") as stream:
        for line in stream:
            event, _, rest = line.partition(" ")
            if event == "CASE_START":
                active = "policy=LR" in rest
            if not active or event not in {"FLUID_WORK_SLICE", "MIGRATION_AUDIT", "VM_BLEND_FORECAST", "POWERED_PLAN_CHOICE"}:
                continue
            row = dict(item.split("=", 1) for item in rest.split())
            if event == "POWERED_PLAN_CHOICE":
                decisions[float(row["time"])] = int(row["selected"])
                continue
            vm = int(row["vm"])
            if event == "FLUID_WORK_SLICE":
                owners.setdefault(vm, int(row["host"]))
            elif event == "VM_BLEND_FORECAST":
                key = (float(row["time"]), vm)
                value = float(row["estimate"]) * 2000
                assert key not in forecast or forecast[key] == value
                forecast[key] = value
            else:
                moves.append((float(row["finish"]), float(row["start"]), vm, int(row["source"]), int(row["destination"])))
    assert len(owners) == len(traces) == 16
    return owners, sorted(moves), forecast, decisions


def assignments(residents, blocked, reading, predicted=None, batch_limit=4, history=()):
    """Keep each resident in place except for the VMs from one source."""
    output = {}
    for source, vms in residents.items():
        if source in blocked or not 1 <= len(vms) <= batch_limit:
            continue
        hosts = sorted(set(residents) - {source} - blocked)
        for destinations in itertools.product(hosts, repeat=len(vms)):
            groups = {host: list(residents[host]) for host in hosts}
            for vm, target in zip(vms, destinations):
                groups[target].append(vm)
            # At most eight residents by RAM and reserved CPU. BW permits ten and storage permits 100.
            if any(len(groups[h]) > 8 or sum(reading[v] for v in groups[h]) > 7600
                   for h in set(destinations)):
                continue
            if predicted is not None and any(
                any(predicted[v] is None for v in groups[h]) or sum(predicted[v] for v in groups[h]) > 7600
                for h in set(destinations)
            ):
                continue
            if len(vms) == 4 and any(sum(past[v] for v in groups[h]) > 8000
                                     for h in set(destinations) for past in history):
                continue
            output[source] = list(zip(vms, destinations))
            break
    return output


def occupied_minutes(owners, moves, start, end):
    owners = owners.copy()
    previous = 0
    occupied_seconds = 0
    for finish, _, vm, source, destination in moves:
        occupied_seconds += len(set(owners.values())) * max(0, min(end, finish) - max(start, previous))
        assert owners[vm] == source
        owners[vm] = destination
        previous = finish
        if finish >= end:
            break
    occupied_seconds += len(set(owners.values())) * max(0, end - max(start, previous))
    return occupied_seconds / 60


report = {}
for label in ("cap4", candidate):
    run = folder / (custom_run if custom_run and label == candidate else f"unseen_{label}")
    owners, moves, forecast, decisions = load_run(run)
    end_minute = window.stop if custom_run else 575
    window_occupancy = occupied_minutes(owners, moves, window.start * 60, end_minute * 60)
    hourly = [occupied_minutes(owners, moves, h * 3600, (h + 1) * 3600) for h in range(24)]
    totals = audit(run)
    assert abs(sum(hourly) - totals["occupied_host_hours"] * 60) < .1
    index = 0
    rows = []
    for t in points:
        while index < len(moves) and moves[index][0] <= t:
            _, _, vm, source, destination = moves[index]
            assert owners[vm] == source
            owners[vm] = destination
            index += 1
        residents = {host: sorted(vm for vm,h in owners.items() if h == host) for host in sorted(set(owners.values()))}
        blocked = {host for end, start, _, source, dest in moves if start < t < end for host in (source, dest)}
        reading = [load[t // 300] for load in traces]
        # Treat sources and destinations above the physical limit as busy with overload relief.
        blocked |= {h for h,vms in residents.items() if sum(reading[v] for v in vms) > 8000}
        predicted = replayed[t // 300].copy()
        for vm, estimate in enumerate(predicted):
            if (t, vm) in forecast:
                if day == "20190250":
                    assert abs(forecast[t, vm] - estimate) < 1e-6, (label, t, vm)
                predicted[vm] = forecast[t, vm]
        actual_next = [load[min(t // 300 + 1, 287)] for load in traces]
        history = [[load[t // 300 - j] for load in traces] for j in range(1, 10) if t // 300 >= j]
        history_feasible = assignments(residents, blocked, reading, predicted, batch_limit=5, history=history)
        rows.append(dict(history_feasible=history_feasible, forecast_values_logged=sum((t,v) in forecast for v in range(16)),minute=t // 60, residents=residents, blocked=sorted(blocked),
                         current=assignments(residents, blocked, reading),
                         forecast=assignments(residents, blocked, reading, predicted),
                         next_reading=assignments(residents, blocked, reading, actual_next),
                         five_current=assignments(residents, blocked, reading, batch_limit=5),
                         five_forecast=assignments(residents, blocked, reading, predicted, batch_limit=5),
                         five_next=assignments(residents, blocked, reading, actual_next, batch_limit=5),
                         planner_score=decisions.get(t)))
    report[label] = dict(totals=totals, window_occupied_server_minutes=window_occupancy, hourly_occupied_server_minutes=hourly, points=rows)
    print(label, {key: [r["minute"] for r in rows if r["minute"] in window and r[key]]
                  for key in ("current", "forecast", "next_reading")})
    print("window occupied server-minutes", window_occupancy)
    print("full day feasible points", {key: sum(bool(r[key]) for r in rows)
                                       for key in ("current", "forecast", "next_reading")})
output = (f"azure_day4/{day}_{custom_run}_placement_screen.json" if custom_run
          else "azure_day3/post_burst_placement.json" if day == "20190250"
          else f"azure_day4/{day}_placement_screen.json")
(RESULTS / output).write_text(json.dumps(report, indent=2) + "\n")
