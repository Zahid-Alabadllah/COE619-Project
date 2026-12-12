"""Screen complete evacuations against archived Azure day-three placements."""
import gzip
import itertools
import json

from audit_selection_energy import ROOT, RESULTS, audit
from lad_candidate import select

folder = RESULTS / "online_holdout_20190250"
window = range(460, 576, 5)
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


def assignments(residents, blocked, reading, predicted=None, batch_limit=4):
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
for label in ("cap4", "safe4"):
    run = folder / f"unseen_{label}"
    owners, moves, forecast, decisions = load_run(run)
    window_occupancy = occupied_minutes(owners, moves, 460 * 60, 575 * 60)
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
        predicted = replayed[t // 300]
        for vm, estimate in enumerate(predicted):
            if (t, vm) in forecast:
                assert abs(forecast[t, vm] - estimate) < 1e-6, (label, t, vm)
        actual_next = [load[min(t // 300 + 1, 287)] for load in traces]
        rows.append(dict(minute=t // 60, residents=residents, blocked=sorted(blocked),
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
(RESULTS / "azure_day3/post_burst_placement.json").write_text(json.dumps(report, indent=2) + "\n")
