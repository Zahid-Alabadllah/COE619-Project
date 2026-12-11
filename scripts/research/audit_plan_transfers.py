"""Match continuous work loss to individual RAM transfers and rapid repeat moves."""
import gzip
import json
import hashlib
from collections import defaultdict
from audit_selection_energy import ANSI, RESULTS
from summarize_evacuation_uptime import measures

OUT = RESULTS / "evacuation_transfer_cost"
OUT.mkdir(exist_ok=True)


def analyse(run):
    moves = defaultdict(list)
    initial = {}
    slices = []
    active = False
    with gzip.open(run / "simulation.log.gz", "rt") as stream:
        for raw in stream:
            kind, _, body = ANSI.sub("", raw).strip().partition(" ")
            if kind == "CASE_START":
                active = "policy=LR" in body
            if not active or kind not in ("MIGRATION_AUDIT", "FLUID_WORK_SLICE", "FLUID_WORK_AUDIT"):
                continue
            p = dict(item.split("=", 1) for item in body.split())
            if kind == "FLUID_WORK_AUDIT":
                offered = float(p["offeredMI"])
                missed = offered - float(p["deliveredMI"])
                break
            vm = int(p["vm"])
            if kind == "MIGRATION_AUDIT":
                history = moves[vm]
                start = float(p["start"])
                repeat = bool(history and start - history[-1]["finish"] < 300)
                history.append(dict(vm=vm, start=start, finish=float(p["finish"]),
                                    source=int(p["source"]), destination=int(p["destination"]),
                                    repeat=repeat, loss_mi=0.0, copy_mi=0.0))
            else:
                initial.setdefault(vm, int(p["host"]))
                gap = float(p["demand"]) - float(p["allocation"])
                if gap > 1e-7:
                    slices.append((vm, int(p["host"]), float(p["from"]), float(p["to"]), gap, float(p["allocation"])))
    outside = 0.0
    for vm, host, begin, end, gap, allocated in slices:
        # Transfer timestamps in the logs are rounded to milliseconds.
        matches = [m for m in moves[vm] if m["source"] == host
                   and m["start"] <= begin + .00051 and end <= m["finish"] + .00051]
        assert len(matches) <= 1
        loss = gap * (end - begin)
        if matches:
            matches[0]["loss_mi"] += loss
            # FluidVmScheduler applies CloudSim's 10% penalty after sharing.
            # Removing it locally restores one ninth of the delivered work.
            copy = allocated * (end - begin) / 9
            assert copy <= loss + 1e-5
            matches[0]["copy_mi"] += copy
        else:
            outside += loss
    events = [m for history in moves.values() for m in history]
    # With equal transfer times a group leaves a source together. Count how
    # many VMs lived there at the start, before any member of the batch left.
    batches = defaultdict(list)
    for event in events:
        batches[event["start"], event["source"]].append(event)
    sizes = defaultdict(list)
    owners = initial.copy()
    pending = sorted(events, key=lambda e: e["finish"], reverse=True)
    for (start, source), batch in sorted(batches.items()):
        while pending and pending[-1]["finish"] <= start:
            move = pending.pop()
            assert owners[move["vm"]] == move["source"]
            owners[move["vm"]] = move["destination"]
        assert all(owners[m["vm"]] == source for m in batch)
        empties = sum(h == source for h in owners.values()) == len(batch)
        for move in batch:
            move.update(batch_size=len(batch), all_residents=empties)
        sizes[len(batch)].append(batch)
    during = sum(m["loss_mi"] for m in events)
    assert abs(during + outside - missed) < .01
    result = measures(run)
    del result["empty_periods"]
    assert len(events) == result["migrations"]
    copy = sum(m["copy_mi"] for m in events)
    result["direct_copy_mi"] = copy
    result["remaining_loss_mi"] = missed - copy
    result["by_batch_size"] = {
        size: dict(batches=len(groups), all_residents=sum(group[0]["all_residents"] for group in groups),
                   copy_mi=sum(m["copy_mi"] for group in groups for m in group))
        for size, groups in sorted(sizes.items())
    }
    result["by_vm"] = {
        vm: dict(count=len(history), copy_mi=sum(m["copy_mi"] for m in history))
        for vm, history in sorted(moves.items())
    }
    result.update(offered_mi=offered, missed_mi=missed, during_transfer_mi=during,
                  outside_transfer_mi=outside, repeats=sum(m["repeat"] for m in events),
                  repeat_loss_mi=sum(m["loss_mi"] for m in events if m["repeat"]))
    return result, events


def main():
    for date in ("20110411", "20110412"):
        folder = RESULTS / ("online_holdout_" + date)
        rows = {}
        provenance = hashlib.sha256((folder / "provenance.json").read_bytes()).hexdigest()
        for arm in ("current", "planscore", "lowcost", "cap4", "cap4_now"):
            run = folder / ("heavy_validation_" + arm)
            meta = json.loads((run / "run.json").read_text(encoding="utf-8-sig"))
            assert meta["workload_provenance_sha256"].lower() == provenance
            assert meta["forecast_evacuation_only"] and meta["risk_threshold"] == .95
            assert meta["vm_selection"] == "mmt" and meta["post_transfer_review"]
            assert meta["risk_mode"] == ("current" if arm in ("current", "cap4_now") else "blend_lad")
            assert meta["destination_ranking"] == ("current" if arm == "current" else "forecast_plan")
            assert ("-Dcoe619.maxEvacuationVms=4" in meta["java_options"]) == arm.startswith("cap4")
            assert ("-Dcoe619.lowTransferCost=true" in meta["java_options"]) == (arm == "lowcost")
            row, events = analyse(run)
            rows[arm] = row
            base = rows["current"]
            assert abs(row["offered_mi"] - base["offered_mi"]) < .01
            row["saved_server_minutes"] = 60 * (base["powered_host_hours"] - row["powered_host_hours"])
            row["energy_saving_percent"] = 100 * (1 - row["energy_kwh"] / base["energy_kwh"])
            row["passes_vs_current"] = (row["saved_server_minutes"] > 1e-5 and row["energy_saving_percent"] > 1e-6
                             and row["missed_mi"] <= base["missed_mi"] + .01)
            print(date, arm, round(row["saved_server_minutes"], 2), round(row["energy_saving_percent"], 3),
                  round(row["cpu_work_loss_percent"], 7), row["migrations"], row["passes_vs_current"],
                  row["by_batch_size"].get(5))
            path = OUT / f"{date}_{arm}_moves.json.gz"
            path.write_bytes(gzip.compress(json.dumps(events).encode(), mtime=0))
        (OUT / f"{date}.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
