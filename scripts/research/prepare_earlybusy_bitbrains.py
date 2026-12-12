"""Prepare three disjoint Bitbrains Rnd cohorts using demand alone."""
import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[2]
results = root / "results/predictor_investigation"
out = results / "earlybusy_bitbrains"
out.mkdir(exist_ok=True)
archive = root / "target/bitbrains-rnd.zip"
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest == "d3d9ddebb689c0b5463f2e4cfd8956e84bdcdf138b4476320855393e2b229a06"
days = []
used = set()
for provenance in results.rglob("*.json"):
    if "provenance" not in provenance.name:
        continue
    import re
    used.update(int(vm) for vm in re.findall(r"rnd/2013-\d+/(\d+)\.csv", provenance.read_text(encoding="utf-8-sig")))
used.update(int(p.stem.split("_")[-1]) for p in results.rglob("rnd_*.txt") if p.stem.split("_")[-1].isdigit())
with zipfile.ZipFile(archive) as source:
    for month, first in [(7,201),(8,301),(9,401)]:
        pool = defaultdict(list)
        for vm in range(first, first+100):
            if vm in used:
                continue
            name = f"rnd/2013-{month}/{vm}.csv"
            raw = source.read(name)
            records = csv.reader(io.StringIO(raw.decode("utf-8-sig")),delimiter=";")
            assert next(records)[4].strip() == "CPU usage [%]"
            samples = defaultdict(list)
            for row in records:
                if not row or not row[0].strip():
                    continue
                t = float(row[0])
                if t >= 1e11:
                    t /= 1000
                date = datetime.fromtimestamp(t, timezone.utc)
                if date.month == month:
                    samples[date.strftime("%Y%m%d")].append((t,float(row[4])))
            for day, points in samples.items():
                if len(points)!=288 or any(int(t%86400//300)!=i or not 0<=v<=100 for i,(t,v) in enumerate(points)):
                    continue
                if any(abs(b[0]-a[0]-300)>1 for a,b in zip(points,points[1:])):
                    continue
                values = [v for t,v in points]
                pool[day].append((sum(values)/288,vm,values,name,hashlib.sha256(raw).hexdigest()))
        groups = {d:sorted(group,key=lambda x:(-x[0],x[1]))[:16] for d,group in pool.items() if len(group)>=16}
        day = min(groups,key=lambda d:(-sum(x[0] for x in groups[d]),d))
        label = "2090" + day[4:]
        days.append(label)
        folder = results / f"online_holdout_{label}"
        (folder/"traces").mkdir(parents=True)
        (folder/"manifests").mkdir()
        paths = []
        hashes = {}
        selected = {}
        for mean,vm,values,name,sha in groups[day]:
            used.add(vm)
            path = folder/"traces"/f"rnd_{vm}.txt"
            path.write_bytes(("\n".join(map(str,values))+"\n").encode())
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            paths.append(path.relative_to(root).as_posix())
            selected[name] = sha
        for case in ("heavy","real_a","real_b","real_c","diurnal"):
            (folder/"manifests"/(case+".txt")).write_text("\n".join(paths)+"\n")
        meta = dict(kind="rnd_shutdown_validation", day=day, archive_sha256=digest,
                    source="https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip",
                    registry_key=label, first_vm=first,last_vm=first+99,chosen_file_sha256=selected,per_file_sha256=hashes,
                    selection="Highest total mean of top 16 complete VMs across eligible UTC days. Only heavy slot is run. Unscaled.")
        (folder/"provenance.json").write_text(json.dumps(meta,indent=2)+"\n")
        print(day,round(sum(x[0] for x in groups[day])/16,2))
(out/"days.json").write_text(json.dumps(days)+"\n")
