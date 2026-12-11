"""Compare identical forecast planners with count and estimated payback screens."""
import argparse
import gzip
import json
from audit_plan_transfers import RESULTS, analyse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--combined", action="store_true", help="Check payback with the four-VM limit")
combined = parser.parse_args().combined
variant = "combined" if combined else "payback"
out = RESULTS / "evacuation_cost_study"
summary = {}
for day in ("20110325", "20110403", "20110411", "20110412"):
    folder = RESULTS / f"online_holdout_{day}"
    control = "coststudy_cap4" if day <= "20110403" else "heavy_validation_cap4"
    test = folder / f"coststudy_{variant}"
    if not (out / f"{day}_{variant}_checks.json").exists():
        raise SystemExit(f"Waiting for {day}")
    check = json.loads((out / f"{day}_{variant}_checks.json").read_text())
    assert check["counts"]["continuous_work_checks"] == 3 and check["max_trend_replay_difference"] == 0
    a, b = [json.loads((path / "run.json").read_text(encoding="utf-8-sig")) for path in (folder/control, test)]
    for key in ("workload_provenance_sha256","risk_threshold","risk_mode","destination_ranking","vm_selection","energy_demand_window_seconds"):
        assert a[key] == b[key]
    assert "maxEvacuationVms=4" in a["java_options"] and "payback=true" in b["java_options"]
    assert ("maxEvacuationVms=4" in b["java_options"]) == combined
    assert "payback=true" not in a["java_options"]
    base, _ = analyse(folder / control)
    trial, _ = analyse(test)
    assert abs(base["offered_mi"] - trial["offered_mi"]) < .01
    decisions = []
    periods = []
    with gzip.open(test / "simulation.log.gz", "rt") as log:
        for line in log:
            if line.startswith(("PAYBACK ", "OFF_INTERVAL ")):
                fields = dict(item.split("=") for item in line.split()[1:])
                if line.startswith("OFF_INTERVAL "):
                    periods.append(float(fields["seconds"]))
                else:
                    assert int(fields["history"]) == min(10,len(periods))
                    recent = sorted(periods[-10:])
                    median = recent[(len(recent)-1)//2] if recent else 300
                    assert abs(float(fields["seconds"]) - min(median,300,max(0,86400-float(fields["time"])))) < .00001
                    accepted = fields["accept"] == "true"
                    assert accepted == (float(fields["benefit"]) > float(fields["allowance"]))
                    decisions.append(accepted)
    saved = 100 * (1 - trial["energy_kwh"] / base["energy_kwh"])
    minutes = 60 * (base["powered_host_hours"] - trial["powered_host_hours"])
    summary[day] = dict(cap4=base, **{variant: trial}, energy_saved_percent=saved, server_minutes_saved=minutes,
                        off_intervals=len(periods), accepted=sum(decisions), rejected=decisions.count(False))
    if combined:
        summary[day]["meets_goal"] = saved > 1e-7 and trial["missed_mi"] <= base["missed_mi"] + .01
    print(day,round(saved,3),round(minutes,2),[(round(r["cpu_work_loss_percent"],6),r["migrations"]) for r in (base,trial)],len(periods),sum(decisions),decisions.count(False))
(out / f"{variant}.json").write_text(json.dumps(summary, indent=2) + "\n")
