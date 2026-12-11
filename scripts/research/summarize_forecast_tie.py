"""Compare the four-VM planner with forecast tie-breaking on the same inputs."""
import json
from audit_plan_transfers import RESULTS, analyse

out = RESULTS / "evacuation_cost_study"
summary = {}
for day in ("20110325", "20110403", "20110411", "20110412"):
    folder = RESULTS / f"online_holdout_{day}"
    control = "coststudy_cap4" if day <= "20110403" else "heavy_validation_cap4"
    test = folder / "coststudy_forecast_tie"
    check = out / f"{day}_forecast_tie_checks.json"
    if not check.exists():
        raise SystemExit(f"Waiting for {day}")
    replay = json.loads(check.read_text())
    counts = replay["counts"]
    assert counts["continuous_work_checks"] == 3 and replay["max_trend_replay_difference"] == 0
    assert counts["tie_checks"] == counts["plan_comparisons"]
    a, b = [json.loads((path / "run.json").read_text(encoding="utf-8-sig")) for path in (folder/control, test)]
    assert a["java_options"].replace(control, test.name) == b["java_options"].replace(" -Dcoe619.forecastTieOnly=true", "")
    base, _ = analyse(folder / control)
    trial, _ = analyse(test)
    assert abs(base["offered_mi"] - trial["offered_mi"]) < .01
    saved = 100 * (1 - trial["energy_kwh"] / base["energy_kwh"])
    minutes = 60 * (base["powered_host_hours"] - trial["powered_host_hours"])
    win = saved > 1e-7 and trial["missed_mi"] <= base["missed_mi"] + .01
    summary[day] = dict(cap4=base, forecast_tie=trial, energy_saved_percent=saved,
                        server_minutes_saved=minutes, meets_goal=win, checks=counts)
    print(day, round(saved, 4), round(minutes, 2), win, counts["accepted_higher_risk_score"],
          [(round(r["cpu_work_loss_percent"], 7), r["migrations"]) for r in (base,trial)])
(out / "forecast_tie.json").write_text(json.dumps(summary, indent=2) + "\n")
