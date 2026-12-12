"""Check that the Azure day-four inputs are disjoint from archived holdouts."""
import hashlib
import json
from audit_selection_energy import RESULTS

root = RESULTS / "azure_day4"
days = json.loads((root / "days.json").read_text())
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
    for name, expected in data["per_file_sha256"].items():
        path = folder / "traces" / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert name not in old_names and name not in fresh_names
        assert digest == expected and digest not in old_hashes and digest not in fresh_hashes
        assert len(path.read_text().splitlines()) == 288
        fresh_names.add(name)
        fresh_hashes.add(digest)
report = {"fresh_traces": len(fresh_hashes), "prior_unique_trace_hashes_checked": len(old_hashes),
          "prior_unique_names_checked": len(old_names)}
print(report)
(root / "disjointness.json").write_text(json.dumps(report, indent=2) + "\n")
