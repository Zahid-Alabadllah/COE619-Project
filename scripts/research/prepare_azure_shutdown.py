"""Extract first-day Azure VM demand without using any policy outcomes."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "target"
RESULTS = ROOT / "results/predictor_investigation"
OUT = RESULTS / "azure_shutdown"
SOURCE = "https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetV2.md"


def extract(index):
    archive = CACHE / f"azure-{index}.gz"
    selected = {}
    with gzip.open(archive, "rb") as stream:
        for line in stream:
            stamp, vm, _, _, cpu = line.split(b",")
            t = int(stamp)
            if t >= 86400:
                break
            # Deterministic 1/8 sample using the encrypted VM identifier.
            if vm[0] not in b"ABCDEFGH":
                continue
            assert t % 300 == 0
            key = hashlib.sha256(vm).hexdigest()
            selected.setdefault(key, []).append((t // 300, float(cpu)))
    with gzip.open(CACHE / f"azure-part-{index}.json.gz", "wt", compresslevel=1) as stream:
        json.dump(selected, stream)
    print(index, len(selected), flush=True)


def prepare():
    groups = {50: [], 65: [], 80: []}
    pool = {}
    hashes = {}
    for index in range(1, 8):
        with (CACHE / f"azure-{index}.gz").open("rb") as stream:
            hashes[index] = hashlib.file_digest(stream, "sha256").hexdigest()
        with gzip.open(CACHE / f"azure-part-{index}.json.gz", "rt") as stream:
            for key, points in json.load(stream).items():
                pool.setdefault(key, []).extend(points)
    for key, points in pool.items():
        if len(points) != 288 or any(slot != i or not 0 <= v <= 100 for i,(slot,v) in enumerate(points)):
            continue
        values = [v for slot,v in points]
        mean = sum(values) / 288
        variance = sum((v-mean)**2 for v in values) / 288
        for center in groups:
            if center - 5 <= mean < center + 5:
                groups[center].append((-variance,key,values))
    print({k:len(v) for k,v in groups.items()})
    assert all(len(g) >= 16 for g in groups.values())
    OUT.mkdir(exist_ok=True)
    labels = []
    for center, group in groups.items():
        # The runner requires numeric registry keys. No calendar date is supplied.
        label = f"201900{center}"
        labels.append(label)
        folder = RESULTS / f"online_holdout_{label}"
        (folder/"traces").mkdir(parents=True)
        (folder/"manifests").mkdir()
        paths = []
        digests = {}
        for _, key, values in sorted(group)[:16]:
            path = folder/"traces"/f"{key}.txt"
            path.write_bytes(("\n".join(map(str, values))+"\n").encode())
            paths.append(path.relative_to(ROOT).as_posix())
            digests[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        for case in ("heavy","real_a","real_b","real_c","diurnal"):
            (folder/"manifests"/(case+".txt")).write_text("\n".join(paths)+"\n")
        meta = dict(source=SOURCE, kind="azure2019", day_semantics="Registry key only. All groups use trace seconds 0 through 86399.",
                    case_labels={"heavy":f"Azure {center-5} to under {center+5}% mean CPU"},
                    archive_sha256=hashes, per_file_sha256=digests, eligible=len(group),
                    selection="16 highest variances in mean band from complete A-H prefix VMs. Unscaled average CPU. Only heavy slot is run.")
        (folder/"provenance.json").write_text(json.dumps(meta,indent=2)+"\n")
    (OUT/"days.json").write_text(json.dumps(labels)+"\n")


if __name__ == "__main__":
    if len(sys.argv)>1:
        extract(int(sys.argv[1]))
    else:
        prepare()
