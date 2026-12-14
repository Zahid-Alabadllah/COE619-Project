"""Check matched full-day runs and the per-group decision to advance to fresh data."""
import argparse
import hashlib
import json

from audit_plan_transfers import RESULTS, analyse


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def compare(output, day, label):
    folder = RESULTS / f"online_holdout_{day}"
    digest = hashlib.sha256((folder / "provenance.json").read_bytes()).hexdigest()
    paired = {}
    for name in ("unseen_cap4", label):
        run = folder / name
        meta = read(run / "run.json")
        assert meta["workload_provenance_sha256"].lower() == digest
        assert meta["exact_window"] and meta["energy_demand_window_seconds"] == [0, 86400]
        assert read(run / "invariants.json")["passed"]
        options = meta["java_options"].replace(day, "DAY").split()
        if name == label:
            assert "-Dcoe619.fullRamHistory=true" in options
            assert "-Dcoe619.hourDemandSteps=4" in options
            assert "-Dcoe619.checkResidualDemand=true" in options
        else:
            assert "-Dcoe619.maxEvacuationVms=4" in options
            assert "-Dcoe619.forecastFifth=true" not in options
        reference = (RESULTS / "azure_day4/20190350_residual_fullram_run.json" if name == label
                     else RESULTS / "online_holdout_20190350/unseen_cap4/run.json")
        assert options == read(reference)["java_options"].replace("20190350", "DAY").split()
        row, _ = analyse(run)
        paired[name] = {key: row[key] for key in (
            "energy_kwh", "powered_host_hours", "migrations", "cpu_work_loss_percent",
            "offered_mi", "missed_mi", "direct_copy_mi", "remaining_loss_mi")}
    checks = read(output / f"{day}_{label}_checks.json")
    assert checks["counts"]["continuous_work_checks"] == 3
    assert checks["counts"]["blend_forecasts"] > 0 and checks["max_trend_replay_difference"] == 0
    base, new = paired.values()
    assert abs(base["offered_mi"] - new["offered_mi"]) < 0.01
    paired["energy_saved_percent"] = 100 * (1 - new["energy_kwh"] / base["energy_kwh"])
    paired["server_minutes_saved"] = 60 * (base["powered_host_hours"] - new["powered_host_hours"])
    paired["passed"] = all(new[key] < base[key] for key in ("energy_kwh", "migrations", "missed_mi"))
    print(day, paired["passed"], paired["energy_saved_percent"], paired["server_minutes_saved"])
    return paired


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", choices=("azure_day4", "azure_day5"))
    args = parser.parse_args()
    output = RESULTS / args.cohort
    days = read(output / "days.json")
    assert [day[-2:] for day in days] == ["50", "65", "80"]
    report = {day: compare(output, day, "residual_fullram") for day in days}
    (output / "residual_fullram_comparison.json").write_text(json.dumps(report, indent=2) + "\n")
