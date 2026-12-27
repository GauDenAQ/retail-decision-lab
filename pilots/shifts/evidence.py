"""Development only. Serialize all policies before any hindsight comparison."""
import lab  # noqa: F401  -- runtime thread limits and project imports

import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter, process_time
from statistics import mean

import psutil
from threadpoolctl import threadpool_info

from . import api, check, events, world
from .planning import METHODS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ("base", "shift", "reversal")
SEEDS = range(4301, 4331)
KEYS = ("score", "on_time", "long_wait_count", "backlog", "p95_wait_min", "moved_60",
        "moved_120", "move_cost", "option_cost", "repeat_cost")
PAIRS = [(x, y) for x in range(0, 25, 4) for y in range(0, 25-x, 4)]


def dump(path, obj):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, allow_nan=False, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def wire(obj):
    return json.dumps(obj, allow_nan=False, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def locks():
    paths = [*HERE.glob("*.py"), HERE/"PROTOCOL.md", ROOT/"lab.py", ROOT/"requirements.lock",
             ROOT/"studies/queueing/inputs.py", ROOT/"studies/queueing/policy.py",
             ROOT/"projects/P09/model.py", ROOT/"src/retail_lab/world.py"]
    return dict(disclaimer=world.NOTICE, sha256_lf={
        p.relative_to(ROOT).as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for p in paths})


def grid(record):
    data, flags, _, signature = world.generate(record["seed"], record["scenario"])
    require(signature == record["input_hash"], "world drift")
    table = {}
    digest = sha256()
    for pair in PAIRS:
        d, m = events.simulate(data, flags.__getitem__, "grid", frozen=pair)
        check.replay("grid", data, flags, d, m, pair=pair)
        table[pair] = m["score"]
        digest.update(wire([pair, d, m]) + b"\n")
        for name, stats in record["methods"].items():
            if name == "old_candidate" or (stats["moved_60"], stats["moved_120"]) != pair:
                continue
            require(record["decisions"][name] == d, "offline schedule did not match ledger")
            fee = 2.4 if name == "baseline" else 0
            require(abs(stats["score"] - m["score"] - fee) < 1e-8, "grid vs online")
    x, y = min(table, key=lambda p: (-table[p], sum(p), p))
    return dict(grid_hash=digest.hexdigest(), best_60=x, best_120=y, best_score=table[x, y],
                **{f"regret_{k}": round(table[x, y] - record["methods"][k]["score"], 2)
                   for k in ("candidate", "reference", "threshold", "staged", "delayed")})


def online(out):
    paths, times, audits, lengths = [], [], [], []
    for seed in SEEDS:
        seen = set()
        for scenario in CASES:
            start = perf_counter()
            r = api.run(seed, scenario)
            times.append(perf_counter() - start)
            p = out/f"{seed}_{scenario}.json"
            with p.open("xb") as f:
                lengths.append(f.write(wire(r)))
            paths.append(p)
            r = json.loads(p.read_bytes())
            start = perf_counter()
            errors = api.audit(r)
            audits.append(perf_counter() - start)
            require(not errors, (p.name, errors))
            seen.add(r["world_hash"])
        require(len(seen) == 1, "unpaired world")
    return paths, dict(run_mean_s=mean(times), run_max_s=max(times), audit_mean_s=mean(audits),
                       audit_max_s=max(audits), max_record_bytes=max(lengths))


def offline(paths, out):
    rows, measurements = [], {}
    for p in paths:
        b = p.read_bytes()
        r = json.loads(b)
        seed, s = r["seed"], r["scenario"]
        row = {key: r[key] for key in ("seed", "scenario", "world_hash", "input_hash")}
        row["record_hash"] = sha256(b).hexdigest()
        row["disclaimer"] = world.NOTICE
        a, b1, b2 = r["decisions"]["candidate"]["reviews"][1]["observed"]
        row.update(first=a, follow=b1+b2)
        if s == "reversal":
            e = world.generate(seed, "shift")[0]["jobs"]
            v = world.generate(seed, s)[0]["jobs"]
            same = lambda t: ([q for q in e if q["release"] < t] ==
                              [q for q in v if q["release"] < t])
            require(same(30), "initial signal differs")
            row["same_to_90"] = int(same(90))
        else:
            row["same_to_90"] = ""
        for name in METHODS:
            for key in (KEYS if name in ("candidate", "reference") else ("score",)):
                row[name+"_"+key] = r["methods"][name][key]
        row.update(grid(r))
        measurements[seed, s] = r["methods"]
        rows.append(row)
        if len(rows) % 15 == 0:
            print(len(rows), "days with hindsight checks", flush=True)
    with (out/"days.csv").open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows, measurements


def main():
    print(world.NOTICE, flush=True)
    start, cpu = perf_counter(), process_time()
    out = ROOT/".cache"/"shifts"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out.mkdir(parents=True, exist_ok=False)
    print(out.relative_to(ROOT), flush=True)
    pre = locks()
    dump(out/"lock.json", pre)
    paths, timing = online(out)
    print("Online records saved and validated", len(paths), flush=True)
    rows, measurements = offline(paths, out)
    from .analysis import summarize
    dump(out/"summary.json", summarize(rows, measurements))
    require(locks() == pre, "code drift during run")
    pools = [p["num_threads"] for p in threadpool_info()]
    require(all(n == 1 for n in pools), "unexpected parallelism")
    memory = psutil.Process().memory_info()
    timing.update(disclaimer=world.NOTICE, python=platform.python_version(),
                  system=platform.system(), pool_threads=pools, wall_s=perf_counter() - start,
                  cpu_s=process_time()-cpu, peak_wset_bytes=getattr(memory, "peak_wset", None),
                  records=len(paths), calendars=len(paths)*len(PAIRS))
    dump(out/"measurement.json", timing)
    for f in ("lock.json", "days.csv", "summary.json"):
        if (HERE/f).is_file():
            require((HERE/f).read_bytes().replace(b"\r\n", b"\n") == (out/f).read_bytes(),
                    "different result: " + f)
    print(timing)


if __name__ == "__main__":
    main()
