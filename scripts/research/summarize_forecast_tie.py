"""Compare the four-VM planner with forecast tie-breaking on the same inputs."""
import argparse
import gzip
import json
from audit_plan_transfers import RESULTS, analyse

out = RESULTS / "evacuation_cost_study"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--variant", choices=["forecast_tie", "fewest", "relief", "band"], default="forecast_tie")
variant = parser.parse_args().variant
summary = {}
for day in ("20110325", "20110403", "20110411", "20110412"):
    folder = RESULTS / f"online_holdout_{day}"
    control = "coststudy_cap4" if day <= "20110403" else "heavy_validation_cap4"
    test = folder / f"coststudy_{variant}"
    check = out / f"{day}_{variant}_checks.json"
    if not check.exists():
        raise SystemExit(f"Waiting for {day}")
    replay = json.loads(check.read_text())
    counts = replay["counts"]
    assert counts["continuous_work_checks"] == 3 and replay["max_trend_replay_difference"] == 0
    assert counts["tie_checks"] == counts["plan_comparisons"]
    a, b = [json.loads((path / "run.json").read_text(encoding="utf-8-sig")) for path in (folder/control, test)]
    options = " -Dcoe619.forecastTieOnly=true"
    if variant == "fewest":
        options = " -Dcoe619.fewestMoves=true" + options
        with gzip.open(test / "simulation.log.gz", "rt") as stream:
            updates = [int(line.split("=")[1]) for line in stream if line.startswith("FEWER_MOVES ")]
        assert len(updates) == counts["plan_comparisons"]
        counts["fewer_move_updates"] = sum(updates)
    if variant == "band":
        options = " -Dcoe619.physicalTrigger=true" + options
    assert options in b["java_options"]
    expected = a["java_options"].replace(control, test.name)
    if variant == "relief":
        expected = expected.replace("vmSelection=mmt", "vmSelection=current")
    assert expected == b["java_options"].replace(options, "")
    base, _ = analyse(folder / control)
    trial, _ = analyse(test)
    assert abs(base["offered_mi"] - trial["offered_mi"]) < .01
    saved = 100 * (1 - trial["energy_kwh"] / base["energy_kwh"])
    minutes = 60 * (base["powered_host_hours"] - trial["powered_host_hours"])
    win = saved > 1e-7 and trial["missed_mi"] <= base["missed_mi"] + .01
    summary[day] = dict(cap4=base, **{variant: trial}, energy_saved_percent=saved,
                        server_minutes_saved=minutes, meets_goal=win, checks=counts)
    if variant == "fewest":
        print("Fewer-move selections", sum(updates))
    if variant != "forecast_tie":
        summary[day]["meets_goal"] = win and trial["migrations"] <= base["migrations"]
    print(day, round(saved, 4), round(minutes, 2), win, counts["accepted_higher_risk_score"],
          [(round(r["cpu_work_loss_percent"], 7), r["migrations"]) for r in (base,trial)])
(out / f"{variant}.json").write_text(json.dumps(summary, indent=2) + "\n")
