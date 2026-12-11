"""Compare the four-VM planner with forecast tie-breaking on the same inputs."""
import argparse
import gzip
import hashlib
import json
from audit_plan_transfers import RESULTS, analyse

out = RESULTS / "evacuation_cost_study"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--variant", choices=["forecast_tie", "fewest", "relief", "band", "reserve", "delayed"], default="forecast_tie")
parser.add_argument("--fresh", action="store_true", help="Validate the frozen band rule on March 3 and 6")
parser.add_argument("--unseen", action="store_true", help="Score disjoint Rnd VM groups")
parser.add_argument("--azure", action="store_true", help="Score independent Azure groups")
args = parser.parse_args()
if args.azure:
    args.unseen = True
variant = args.variant
days = ("20110325", "20110403", "20110411", "20110412")
if variant in ("reserve", "delayed"):
    days = ("20110303", "20110306", *days)
if args.fresh:
    if variant != "band":
        parser.error("--fresh requires --variant band")
    days = ("20110303", "20110306")
    out = RESULTS / "band_validation"
if args.unseen:
    if variant != "delayed" or args.fresh:
        parser.error("--unseen requires --variant delayed")
    out = RESULTS / ("azure_shutdown" if args.azure else "unseen_shutdown")
    days = json.loads((out / "days.json").read_text())
summary = {}
for day in days:
    folder = RESULTS / f"online_holdout_{day}"
    control = "coststudy_cap4" if day <= "20110403" else "heavy_validation_cap4"
    test = folder / f"coststudy_{variant}"
    if args.fresh or variant in ("reserve", "delayed"):
        if day <= "20110306":
            control = "fresh_cap4"
        if args.fresh:
            test = folder / "fresh_band"
        provenance = folder / "provenance.json"
        for name, digest in json.loads(provenance.read_text())["per_file_sha256"].items():
            assert hashlib.sha256((folder / "traces" / name).read_bytes()).hexdigest() == digest
    if args.unseen:
        control = "unseen_cap4"
        test = folder / "unseen_delayed"
        baseline = json.loads((out / f"{day}_cap4_checks.json").read_text())
        assert baseline["counts"]["continuous_work_checks"] == 3 and baseline["max_trend_replay_difference"] == 0
    check = out / f"{day}_{variant}_checks.json"
    if not check.exists():
        raise SystemExit(f"Waiting for {day}")
    replay = json.loads(check.read_text())
    counts = replay["counts"]
    assert counts["continuous_work_checks"] == 3 and replay["max_trend_replay_difference"] == 0
    assert counts["tie_checks"] == counts["plan_comparisons"]
    a, b = [json.loads((path / "run.json").read_text(encoding="utf-8-sig")) for path in (folder/control, test)]
    if args.fresh or variant in ("reserve", "delayed"):
        for metadata in (a, b):
            assert metadata["workload_provenance_sha256"].lower() == hashlib.sha256(provenance.read_bytes()).hexdigest()
            assert "maxEvacuationVms=4" in metadata["java_options"]
            assert metadata["risk_threshold"] == .95 and metadata["risk_mode"] == "blend_lad"
    options = " -Dcoe619.forecastTieOnly=true"
    if variant == "fewest":
        options = " -Dcoe619.fewestMoves=true" + options
        with gzip.open(test / "simulation.log.gz", "rt") as stream:
            updates = [int(line.split("=")[1]) for line in stream if line.startswith("FEWER_MOVES ")]
        assert len(updates) == counts["plan_comparisons"]
        counts["fewer_move_updates"] = sum(updates)
    if variant in ("band", "reserve", "delayed"):
        options = " -Dcoe619.physicalTrigger=true" + options
    if variant in ("reserve", "delayed"):
        options = " -Dcoe619.checkReserve=true" + options
        skips = 0
        proposals = 0
        with gzip.open(test / "simulation.log.gz", "rt") as stream:
            for line in stream:
                if line.startswith("RESERVE_CHECK "):
                    fields = dict(item.split("=") for item in line.split()[1:])
                    size = int(fields["largest"])
                    assert 1 <= size <= 4
                    skip = size == 4 and int(fields["score"]) >= 0
                    assert skip == (fields["skip"] == "true")
                    proposals += 1
                    skips += skip
        counts.update(proposals=proposals, skips=skips)
        print("Rejected proposals", skips, "of", proposals)
    if variant == "delayed":
        options = " -Dcoe619.waitForPlan=true" + options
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
    if args.fresh:
        summary[day]["meets_goal"] = (saved > 1e-7 and trial["missed_mi"] < base["missed_mi"] - .01
                                      and trial["migrations"] < base["migrations"])
    print(day, round(saved, 4), round(minutes, 2), summary[day]["meets_goal"], counts["accepted_higher_risk_score"],
          [(round(r["cpu_work_loss_percent"], 7), r["migrations"]) for r in (base,trial)])
(out / f"{variant}.json").write_text(json.dumps(summary, indent=2) + "\n")
