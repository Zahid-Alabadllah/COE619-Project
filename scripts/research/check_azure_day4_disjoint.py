"""Check Azure inputs against archived holdouts and the other new groups."""
import argparse
import hashlib
import json
from audit_selection_energy import RESULTS, ROOT

parser = argparse.ArgumentParser(description=__doc__)
cohort = parser.add_mutually_exclusive_group()
cohort.add_argument("--day5", action="store_true")
cohort.add_argument("--day6", action="store_true")
cohort.add_argument("--day7", action="store_true")
cohort.add_argument("--day8", action="store_true")
cohort.add_argument("--day9", action="store_true")
args = parser.parse_args()
root = RESULTS / ("azure_day9" if args.day9 else "azure_day8" if args.day8 else "azure_day7" if args.day7 else "azure_day6" if args.day6 else "azure_day5" if args.day5 else "azure_day4")
days = json.loads((root / "days.json").read_text())
assert len(set(days)) == 3
selected = {RESULTS / f"online_holdout_{day}" for day in days}
old_names, old_hashes = set(), set()
for path in RESULTS.glob("online_holdout_*/traces/*.txt"):
    if path.parent.parent not in selected:
        old_names.add(path.name)
        old_hashes.add(hashlib.sha256(path.read_bytes()).hexdigest())
fresh_names, fresh_hashes = set(), set()
for folder in sorted(selected):
    data = json.loads((folder / "provenance.json").read_text())
    assert len(data["per_file_sha256"]) == 16
    entries = (folder / "manifests/heavy.txt").read_text().splitlines()
    assert len(entries) == 16
    assert {ROOT / entry for entry in entries} == {folder / "traces" / name for name in data["per_file_sha256"]}
    center = int(folder.name[-2:])
    for name, expected in data["per_file_sha256"].items():
        path = folder / "traces" / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert name not in old_names and name not in fresh_names
        assert digest == expected and digest not in old_hashes and digest not in fresh_hashes
        readings = [float(value) for value in path.read_text().splitlines()]
        assert len(readings) == 288 and all(0 <= value <= 100 for value in readings)
        assert center - 5 <= sum(readings) / 288 < center + 5
        fresh_names.add(name)
        fresh_hashes.add(digest)
report = {"fresh_traces": len(fresh_hashes), "prior_unique_trace_hashes_checked": len(old_hashes),
          "prior_unique_names_checked": len(old_names)}
print(report)
(root / "disjointness.json").write_text(json.dumps(report, indent=2) + "\n")
