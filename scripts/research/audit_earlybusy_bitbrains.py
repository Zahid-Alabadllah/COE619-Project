"""Verify the frozen Azure settings and compare the fresh Bitbrains runs."""
import hashlib
import sys
import json

from audit_plan_transfers import RESULTS, analyse

out = RESULTS / ("earlybusy_bitbrains_stress" if "--stress" in sys.argv else "earlybusy_bitbrains")
days = json.loads((out / "days.json").read_text())
folders = [RESULTS / f"online_holdout_{day}" for day in days]
old_traces = {
    hashlib.sha256(path.read_bytes()).hexdigest()
    for path in RESULTS.glob("online_holdout_*/traces/*.txt")
    if path.parent.parent not in folders
}
seen = set(old_traces)
fresh_ids = set()
report = {}
for day, folder in zip(days, folders):
    provenance = json.loads((folder / "provenance.json").read_text())
    assert len(provenance["per_file_sha256"]) == 16
    for name, expected in provenance["per_file_sha256"].items():
        digest = hashlib.sha256((folder / "traces" / name).read_bytes()).hexdigest()
        assert digest == expected and digest not in seen and name not in fresh_ids
        seen.add(digest)
        fresh_ids.add(name)
    pair = {}
    for arm in ("cap4", "earlybusy"):
        run = folder / f"unseen_{arm}"
        original = RESULTS / "online_holdout_20190250" / run.name
        def options(path):
            return json.loads((path / "run.json").read_text(encoding="utf-8-sig"))["java_options"]
        assert set(options(run).split()) == set(options(original).replace("20190250", day).split())
        checks = json.loads((out / f"{day}_{arm}_checks.json").read_text())
        assert checks["counts"]["continuous_work_checks"] == 3
        assert checks["max_trend_replay_difference"] == 0
        pair[arm], _ = analyse(run)
    assert abs(pair["cap4"]["offered_mi"] - pair["earlybusy"]["offered_mi"]) < .01
    report[day] = dict(recording_date=provenance["day"], **pair)
    print(day, [(a, round(r["energy_kwh"],6), r["migrations"], round(r["cpu_work_loss_percent"],8))
                for a,r in pair.items()], flush=True)
(out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
