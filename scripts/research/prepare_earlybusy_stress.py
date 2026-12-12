"""Build a predeclared higher-load stress test from the fresh Bitbrains traces."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[2]
results = root / "results/predictor_investigation"
source = results / "earlybusy_bitbrains"
out = results / "earlybusy_bitbrains_stress"
out.mkdir(exist_ok=True)
labels = []
for day in json.loads((source / "days.json").read_text()):
    label = "2091" + day[4:]
    old = results / f"online_holdout_{day}"
    folder = results / f"online_holdout_{label}"
    (folder / "traces").mkdir(parents=True, exist_ok=True)
    (folder / "manifests").mkdir(exist_ok=True)
    provenance = json.loads((old / "provenance.json").read_text())
    digests = {}
    paths = []
    for name in (old / "manifests/heavy.txt").read_text().splitlines():
        original = root / name
        path = folder / "traces" / original.name
        values = [min(100.0, 50.0 + float(x)) for x in original.read_text().split()]
        path.write_bytes((" ".join(map(str, values)) + "\n").replace(" ", "\n").encode())
        digests[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        paths.append(path.relative_to(root).as_posix())
    for case in ("heavy", "real_a", "real_b", "real_c", "diurnal"):
        (folder / "manifests" / (case + ".txt")).write_text("\n".join(paths) + "\n")
    provenance.update(registry_key=label, source_registry_key=day,
                      cpu_transform="Add 50 percentage points capped at 100",
                      per_file_sha256=digests, kind="rnd_transformed_stress")
    (folder / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    labels.append(label)
(out / "days.json").write_text(json.dumps(labels) + "\n")
