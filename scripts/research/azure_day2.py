"""Disjoint Azure follow-up with a flag for each subsequent trace day."""
import gzip, hashlib, json, sys
from prepare_azure_shutdown import ROOT, CACHE, RESULTS, SOURCE
from audit_plan_transfers import analyse

DAY10 = "--day10" in sys.argv
DAY9 = "--day9" in sys.argv
DAY8 = "--day8" in sys.argv
DAY7 = "--day7" in sys.argv
DAY6 = "--day6" in sys.argv
DAY5 = "--day5" in sys.argv
DAY4 = "--day4" in sys.argv
DAY3 = "--day3" in sys.argv
INDEX, PREVIOUS, START, PREFIX, TAG, PARTS = (
    ("201909", "201908", 777600, b"IJKLMNOP", "day10", range(59, 66)) if DAY10 else
    ("201908", "201907", 691200, b"ABCDEFGH", "day9", range(52, 60)) if DAY9 else
    ("201907", "201906", 604800, b"456789+/", "day8", range(46, 53)) if DAY8 else
    ("201906", "201905", 518400, b"wxyz0123", "day7", range(39, 47)) if DAY7 else
    ("201905", "201904", 432000, b"opqrstuv", "day6", range(33, 40)) if DAY6 else
    ("201904", "201903", 345600, b"ghijklmn", "day5", range(26, 34)) if DAY5 else
    ("201903", "201902", 259200, b"YZabcdef", "day4", range(20, 27)) if DAY4 else
    ("201902", "201901", 172800, b"QRSTUVWX", "day3", range(13, 22)) if DAY3 else
    ("201901", "201900", 86400, b"IJKLMNOP", "day2", range(7, 15))
)
OUT = RESULTS / f"azure_{TAG}"
BANDS = (50, 65, 80)

def extract(i):
    rows = {}
    with gzip.open(CACHE / f"azure-{i}.gz", "rb") as f:
        for line in f:
            t, vm, _, _, cpu = line.split(b",")
            t = int(t)
            if not START <= t < START + 86400 or vm[0] not in PREFIX:
                continue
            assert t % 300 == 0
            rows.setdefault(vm, []).append(((t-START)//300, float(cpu)))
    with gzip.open(CACHE / f"{TAG}-{i}.gz", "wt", compresslevel=1) as f:
        json.dump({hashlib.sha256(k).hexdigest():v for k,v in rows.items()}, f)

def prepare():
    if (DAY5 or DAY6 or DAY7 or DAY8 or DAY9 or DAY10) and (OUT / "days.json").exists():
        raise FileExistsError(f"{TAG} workloads have already been selected")
    used = set()
    for path in RESULTS.glob("online_holdout_*/provenance.json"):
        if path.parent.name in {f'online_holdout_{INDEX}{c}' for c in BANDS}:
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for name, digest in data.get("per_file_sha256", {}).items():
            used.update((name, digest))
    rows, hashes = {}, {}
    for i in PARTS:
        with open(CACHE / f"azure-{i}.gz", "rb") as f:
            hashes[i] = hashlib.file_digest(f, "sha256").hexdigest()
        with gzip.open(CACHE / f"{TAG}-{i}.gz", "rt") as f:
            for k,v in json.load(f).items():
                rows.setdefault(k, []).extend(v)
    groups = {c: [] for c in BANDS}
    for k,v in rows.items():
        if len(v)!=288 or any(t!=j or not 0<=x<=100 for j,(t,x) in enumerate(v)):
            continue
        mean = sum(x for t,x in v)/288
        for c in BANDS:
            if c-5<=mean<c+5:
                groups[c].append((-sum((x-mean)**2 for t,x in v), k))
    print({c:len(g) for c,g in groups.items()},flush=True)
    OUT.mkdir(exist_ok=True)
    labels = []
    for c,g in groups.items():
        label = f"{INDEX}{c}"
        labels.append(label)
        folder = RESULTS / f"online_holdout_{label}"
        paths, digests = [], {}
        for _,k in sorted(g):
            name = k+".txt"
            raw = "".join(f"{x}\n" for t,x in rows[k]).encode()
            digest = hashlib.sha256(raw).hexdigest()
            if name in used or digest in used:
                continue
            used.update((name,digest))
            path = folder/"traces"/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            paths.append(path.relative_to(ROOT).as_posix())
            digests[name] = digest
            if len(paths)==16:
                break
        assert len(paths)==16
        (folder/"manifests").mkdir(exist_ok=True)
        for case in ("heavy","real_a","real_b","real_c","diurnal"):
            (folder/"manifests"/(case+".txt")).write_text("\n".join(paths)+"\n")
        meta = dict(source=SOURCE,kind="azure2019",day_semantics=f"Registry key only. Trace seconds [{START},{START+86400}).",
            case_labels={"heavy":f"Azure {c-5} to under {c+5}% mean CPU"},archive_sha256=hashes,
            per_file_sha256=digests,eligible=len(g),selection=f"{chr(PREFIX[0])}-{chr(PREFIX[-1])} prefix, complete day, highest variance first, unique IDs and traces. Heavy slot only.")
        (folder/"provenance.json").write_text(json.dumps(meta,indent=2)+"\n")
    (OUT/"days.json").write_text(json.dumps(labels)+"\n")

def compare():
    results = {}
    for day in json.loads((OUT/"days.json").read_text()):
        pair = {}
        for arm in ("cap4", sys.argv[2] if DAY3 or DAY4 else "adaptive"):
            run = RESULTS/f"online_holdout_{day}"/f"unseen_{arm}"
            old = RESULTS/f"online_holdout_{day.replace(INDEX,PREVIOUS)}"/run.name
            def options(p):
                return json.loads((p/"run.json").read_text(encoding="utf-8-sig"))["java_options"]
            assert options(run)==options(old).replace(PREVIOUS,INDEX)
            check = json.loads((OUT/f"{day}_{arm}_checks.json").read_text())
            assert check["counts"]["continuous_work_checks"]==3 and check["max_trend_replay_difference"]==0
            pair[arm],_ = analyse(run)
        a,b = pair.values()
        assert abs(a["offered_mi"]-b["offered_mi"])<.01
        pair["energy_saved_pct"] = 100*(1-b["energy_kwh"]/a["energy_kwh"])
        results[day]=pair
        print(day, pair["energy_saved_pct"],[(r["energy_kwh"],r["migrations"],r["cpu_work_loss_percent"],r["powered_host_hours"]) for r in (a,b)])
    (OUT/"comparison.json").write_text(json.dumps(results,indent=2)+"\n")

if __name__=="__main__":
    if sys.argv[1]=="compare":
        if DAY5 or DAY6 or DAY7 or DAY8 or DAY9 or DAY10:
            raise SystemExit("Use the dedicated history comparison for this cohort")
        compare()
    elif sys.argv[1]=="prepare":
        prepare()
    else:
        extract(int(sys.argv[1]))
