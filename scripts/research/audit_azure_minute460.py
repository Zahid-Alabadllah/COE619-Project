"""CPU-only lower bounds for the minute-460 overload event."""
import gzip
import json
from audit_plan_transfers import RESULTS

folder = RESULTS / "online_holdout_20190250"
run = folder / "unseen_safe4"
time = 27600
limit = 7600
placement = {}
demand = {}
active = False
with gzip.open(run / "simulation.log.gz", "rt") as stream:
    for line in stream:
        if line.startswith("CASE_START"):
            active = "policy=LR" in line
        if active and line.startswith("FLUID_WORK_SLICE") and " from=27600.0 " in line:
            row = dict(item.split("=") for item in line.split()[1:])
            vm = int(row["vm"])
            placement[vm] = int(row["host"])
            demand[vm] = float(row["demand"])
assert len(placement) == 16
traces = (folder / "manifests/heavy.txt").read_text().splitlines()
future = {}
from audit_selection_energy import ROOT
for vm, name in enumerate(traces):
    trace = (ROOT / name).read_text().splitlines()
    assert abs(float(trace[time // 300]) * 20 - demand[vm]) < 1e-6
    future[vm] = float(trace[time // 300 + 1]) * 20
original_hosts = sorted(set(placement.values()))
hosts = original_hosts + [0]
assert len(hosts) == 3 and len(set(hosts)) == 3

def search(capacity, next_reading, hosts=hosts):
    """Find the feasible CPU placement with the fewest migrations."""
    loads = (demand, future) if next_reading else (demand,)
    if any(sum(load.values()) > len(hosts) * capacity for load in loads):
        return None
    ordered = sorted(placement, key=lambda v: -demand[v])
    remaining = [{h:capacity for h in hosts} for _ in loads]
    best = None
    best_count = len(ordered) + 1
    assignments = {}

    def visit(index, count):
        nonlocal best, best_count
        if count >= best_count:
            return
        if index == len(ordered):
            best = assignments.copy()
            best_count = count
            return
        vm = ordered[index]
        source = placement[vm]
        for host in sorted(hosts, key=lambda h: h != source):
            if any(space[host] + 1e-9 < load[vm] for space, load in zip(remaining, loads)):
                continue
            assignments[vm] = host
            for space, load in zip(remaining, loads):
                space[host] -= load[vm]
            visit(index + 1, count + (host != source))
            for space, load in zip(remaining, loads):
                space[host] += load[vm]

    visit(0, 0)
    if best is None:
        return None
    return {"moves": [[v, placement[v], best[v]] for v in sorted(best) if best[v] != placement[v]],
            "now": {h:sum(demand[v] for v in best if best[v] == h) for h in hosts},
            "next": {h:sum(future[v] for v in best if best[v] == h) for h in hosts}}


initial = {h:sum(demand[v] for v in placement if placement[v] == h) for h in original_hosts}
# Each original host must shed its excess if VMs can only move to the new host.
assert sum(max(0, x-limit) for x in initial.values()) > limit
result = {"time_seconds": time, "limit_mips": limit, "initial_mips": initial, "next_total_mips": sum(future.values()),
          "minimum_offloaded_mips_without_cross_moves": sum(max(0,x-limit) for x in initial.values()),
          "three_servers_current": search(limit, False),
          "three_servers_current_and_next_oracle": search(limit, True)}
result["current_total_mips"] = sum(demand.values())
result["three_servers_at_physical_limit"] = search(8000, False)
result["three_servers_at_physical_limit_with_next_reading"] = search(8000, True)
result["four_servers_current_and_next_oracle"] = search(limit, True, hosts + [3])
print(json.dumps(result, indent=2))
(RESULTS / "azure_day3" / "minute460_cpu_placement.json").write_text(json.dumps(result, indent=2)+"\n")
