"""Check whether up to two additional relocations can unlock a complete evacuation."""
import argparse
import itertools
import json

from audit_selection_energy import ROOT, RESULTS
from lad_candidate import select


def order_helpers(residents, helpers, current):
    for order in itertools.permutations(helpers):
        placement = {host: list(vms) for host, vms in residents.items()}
        for vm, donor, target in order:
            receiving = placement[target]
            if len(receiving) >= 8 or sum(current[v] for v in receiving) + current[vm] > 7600:
                break
            placement[donor].remove(vm)
            receiving.append(vm)
        else:
            return order
    return None


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sequential", action="store_true")
parser.add_argument("--observed-window", type=int, choices=(1, 6), default=1,
                    help="Future readings checked retrospectively, never used for admission")
args = parser.parse_args()
sequential = args.sequential
out = RESULTS / "azure_day4"
results = {}
for day in ("20190350", "20190365"):
    original = RESULTS / f"online_holdout_{day}"
    paths = (original / "manifests/heavy.txt").read_text().splitlines()
    fractions = [tuple(float(x) / 100 for x in (ROOT / p).read_text().splitlines()) for p in paths]
    rows = json.loads((out / f"{day}_placement_screen.json").read_text())["45fourth"]["points"]
    occupied = json.loads((out / "45fourth_hourly_occupancy.json").read_text())[day]["difference"]
    examined = []
    for row in rows:
        minute = row["minute"]
        if occupied[minute // 60] < 9.5 or row["history_feasible"]:
            continue
        index = minute // 5
        residents = {int(h): vms for h, vms in row["residents"].items()}
        blocked = set(row["blocked"])
        current = [2000 * x[index] for x in fractions]
        forecast = [2000 * select(x, index) for x in fractions]
        following = [[2000 * x[index+step] for x in fractions]
                     for step in range(1, args.observed_window + 1)
                     if index + step < min(map(len, fractions))]
        past = [[2000 * x[index-i] for x in fractions] for i in range(1, 10)]
        best = None
        stable = None
        for source, departures in residents.items():
            if source in blocked or len(departures) > 5:
                continue
            receivers = sorted(set(residents) - {source} - blocked)
            choices = [(vm, donor, target) for donor, target in itertools.permutations(receivers, 2)
                       for vm in residents[donor]]
            for count in (1, 2):
                for helpers in itertools.combinations(choices, count):
                    if len({vm for vm, _, _ in helpers}) != count:
                        continue
                    initial = {h: list(residents[h]) for h in receivers}
                    if sequential:
                        helpers = order_helpers(initial, helpers, current)
                        if helpers is None:
                            continue
                    helper_targets = set()
                    for vm, donor, target in helpers:
                        initial[donor].remove(vm)
                        initial[target].append(vm)
                        helper_targets.add(target)
                    if any(len(initial[h]) > 8 or sum(current[v] for v in initial[h]) > 7600
                           for h in helper_targets):
                        continue
                    for destinations in itertools.product(receivers, repeat=len(departures)):
                        groups = {h: list(initial[h]) for h in receivers}
                        for vm, target in zip(departures, destinations):
                            groups[target].append(vm)
                        affected = set(destinations) | helper_targets
                        limit = 7200 if len(departures) == 5 else 7600
                        if any(len(groups[h]) > 8 or max(sum(a[v] for v in groups[h]) for a in (current, forecast)) > limit
                               for h in affected):
                            continue
                        if len(departures) == 4 and any(sum(a[v] for v in groups[h]) > 8000
                                                         for a in past for h in affected):
                            continue
                        plan = {"source": source, "moves": [list(move) for move in helpers] +
                                [[vm, source, h] for vm, h in zip(departures, destinations)]}
                        if best is None or len(plan["moves"]) < len(best["moves"]):
                            best = plan
                        remaining = list(groups.values()) + [vms for h, vms in residents.items()
                                                              if h in blocked and h != source]
                        if len(following) == args.observed_window and all(
                            sum(reading[v] for v in vms) <= 8000
                            for reading in following for vms in remaining
                        ):
                            if stable is None or len(plan["moves"]) < len(stable["moves"]):
                                stable = plan
        examined.append(dict(minute=minute, up_to_two_extra_moves=best, fits_actual_next_reading=stable))
    results[day] = examined
    print(day, [(r["minute"], len(r["up_to_two_extra_moves"]["moves"]) if r["up_to_two_extra_moves"] else None,
                  len(r["fits_actual_next_reading"]["moves"]) if r["fits_actual_next_reading"] else None)
                 for r in examined if r["up_to_two_extra_moves"]])
filename = "45fourth_sequential_screen.json" if sequential else "45fourth_two_move_screen.json"
if args.observed_window != 1:
    filename = f"45fourth_{'sequential' if sequential else 'two_move'}_observed_{args.observed_window}.json"
(out / filename).write_text(json.dumps(results, indent=2) + "\n")
