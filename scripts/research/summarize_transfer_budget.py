from audit_plan_transfers import analyse, RESULTS
import json

out = RESULTS / "evacuation_cost_study"
summary = {}
for day in ("20110325", "20110403"):
    folder = RESULTS / f"online_holdout_{day}"
    rows = {}
    for arm in ("cap4", "budget"):
        run = folder / f"coststudy_{arm}"
        check = json.loads((out / f"{day}_{arm}_checks.json").read_text())
        assert check["counts"]["continuous_work_checks"] == 3
        assert check["max_trend_replay_difference"] == 0
        meta = json.loads((run / "run.json").read_text(encoding="utf-8-sig"))
        assert meta["destination_ranking"] == "forecast_plan" and meta["risk_mode"] == "blend_lad"
        assert ("-Dcoe619.transferBudget=true" in meta["java_options"]) == (arm == "budget")
        assert ("-Dcoe619.maxEvacuationVms=4" in meta["java_options"]) == (arm == "cap4")
        rows[arm], _ = analyse(run)
    base, test = rows.values()
    assert abs(base["offered_mi"] - test["offered_mi"]) < .01
    saved = 100 * (1 - test["energy_kwh"] / base["energy_kwh"])
    minutes = 60 * (base["powered_host_hours"] - test["powered_host_hours"])
    summary[day] = dict(rows=rows, energy_saved_percent=saved, server_minutes_saved=minutes)
    print(day, saved, minutes, [(r["energy_kwh"], r["cpu_work_loss_percent"], r["migrations"]) for r in rows.values()])
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
