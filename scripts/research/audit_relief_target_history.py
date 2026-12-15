"""Trace the move before the largest light-group CPU spike and compare the trial."""
import argparse
import csv
import hashlib
import json

from audit_selection_energy import ROOT, RESULTS


def read_metrics(run):
    with (run / "experiments.csv").open(newline="") as stream:
        row = next(row for row in csv.DictReader(stream) if row["policy"] == "LR")
    checks = json.loads((run / "invariants.json").read_text())
    assert checks["passed"] and checks["counts"]["continuous_work"] == 3
    metadata = json.loads((run / "run.json").read_text(encoding="utf-8-sig"))
    digest = hashlib.sha256((run.parent / "provenance.json").read_bytes()).hexdigest()
    assert metadata["workload_provenance_sha256"].lower() == digest
    assert row["end_time_s"] == "86400.0" and metadata["energy_demand_window_seconds"] == [0, 86400]
    reference = RESULTS / "online_holdout_20190450" / run.name / "run.json"
    if reference.exists():
        normalized = metadata["java_options"].replace(metadata["day"], "DAY").split()
        old = json.loads(reference.read_text(encoding="utf-8-sig"))
        assert set(normalized) == set(old["java_options"].replace(old["day"], "DAY").split())
    return {
        "energy_kwh": float(row["energy_j"]) / 3_600_000,
        "migrations": int(row["migrations"]),
        "missed_cpu_percent": 100 * float(row["unmet_demand"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day6", action="store_true")
    args = parser.parse_args()
    folder = RESULTS / "online_holdout_20190450"
    paths = (folder / "manifests/heavy.txt").read_text().splitlines()
    readings = [[20 * float(value) for value in (ROOT / path).read_text().splitlines()] for path in paths]
    peak = json.loads((RESULTS / "azure_day5/light_peak.json").read_text())
    residents = [int(vm) for vm in peak["runs"]["residual_fullram"]["vm_demand_mips"]["2"]]
    # The LR migration log puts VM 1 on host 2 at minute 730. The other
    # members stay in place until the two overload moves at minute 735.
    assert 1 in residents
    report = {"light_peak": [
        {"minute": minute, "mips_without_vm_1": sum(readings[vm][minute // 5] for vm in residents if vm != 1),
         "mips_with_vm_1": sum(readings[vm][minute // 5] for vm in residents)}
        for minute in range(705, 736, 5)
    ], "runs": {}}
    for cohort in (("201905",) if args.day6 else ("201903", "201904")):
        for band in ("50", "65", "80"):
            day = cohort + band
            folder = RESULTS / f"online_holdout_{day}"
            baseline = read_metrics(folder / "unseen_cap4")
            trial = read_metrics(folder / "residual_targethistory")
            report["runs"][day] = dict(baseline=baseline, trial=trial,
                                       passed=all(trial[key] < baseline[key] for key in trial))
            if not args.day6:
                report["runs"][day]["frozen"] = read_metrics(folder / "residual_fullram")
            cohort_folder = "azure_day6" if args.day6 else "azure_day4" if cohort == "201903" else "azure_day5"
            checks = json.loads((RESULTS / cohort_folder / f"{day}_residual_targethistory_checks.json").read_text())
            assert checks["counts"]["continuous_work_checks"] == 3
            assert checks["max_trend_replay_difference"] == 0
    output = RESULTS / ("azure_day6" if args.day6 else "azure_day5")
    (output / "relief_target_history.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
