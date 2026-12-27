"""Post-hoc paired comparison on the *same* sixty schedules. Recheck all returned proofs."""

from __future__ import annotations

from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median
from time import process_time, perf_counter

from .. import DISCLAIMER
from .. import api
from ..replay import ARCHIVE, HOME, METHODS, RESULTS, UNIT, panel
from ..reduction import need
from ..verify import stamp, canonical
from . import quick


HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "timings.json"
PROOFS = HERE / "quick.jsonl.gz"
MODES = {"ordinary": 30, "screen0": 0, "screen1": 1, "screen30": 30}


def sources():
    root = HOME.parents[1]
    files = [f for f in HERE.glob("*.py") if not f.name.startswith("test_")]
    files.extend([HERE / "PROTOCOL.md", root / "research/scheduling/certificate.py",
                  root / "dispatch/audit.py", root / "dispatch/opt_model.py"])
    files.extend(f for f in HOME.glob("*.py") if not f.name.startswith("test_"))
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for f in sorted(files)}


def inputs():
    archive = ARCHIVE.read_bytes()
    results = json.loads(RESULTS.read_bytes())
    need(sha256(archive).hexdigest() == results["archive_sha256"], "Changed panel")
    with GzipFile(fileobj=io.BytesIO(archive)) as stream:
        for (profile, seed, phase), line, row in zip(panel(), stream, results["rows"], strict=True):
            saved = json.loads(line)
            p, pair = saved["problem"], saved["certificates"]
            need(stamp(p) == row["problem_sha256"] and
                 (profile, seed, phase) == (row["profile"], row["seed"], row["phase"]), "Wrong input")
            for name in METHODS:
                claim = pair[name]
                need(stamp(claim) == row[name]["certificate_sha256"], "Wrong primary record")
                x = claim["original"]
                yield dict(profile=profile, seed=seed, phase=phase, planner=name,
                           schedule_sha256=stamp(x)), p, x, claim


def fact(r):
    s = r["summary"]
    return dict(hash=stamp(r), method=r["proof"]["method"], score=s["best_score"], upper=s["upper"],
                gain=s["gain"], affected=s["affected"], original=s["original_status"])


def summation(rows):
    result = {}
    groups = {"all": rows}
    for key, values in (("planner", METHODS), ("profile", ("smoke", "small", "standard"))):
        groups.update({x: [row for row in rows if row[key] == x] for x in values})
    for name, records in groups.items():
        metrics = result[name] = dict(n=len(records))
        for mode in MODES:
            data = [r["modes"][mode] for r in records]
            wall = [z["proof_s"] + z["verify_s"] for z in data]
            cpu = [z["proof_cpu_s"] + z["verify_cpu_s"] for z in data]
            old = [r["modes"]["ordinary"]["proof_s"] + r["modes"]["ordinary"]["verify_s"]
                   for r in records]
            metrics[mode] = dict(
                screened=sum(z["method"] == "screen" for z in data),
                certified=sum(z["upper"] == z["score"] for z in data),
                beaten=sum(z["gain"] > 0 for z in data),
                max_gap=max(z["upper"] - z["score"] for z in data),
                equal_score=sum(z["score"] == r["modes"]["ordinary"]["score"]
                                for r, z in zip(records, data, strict=True)),
                faster=sum(t < b for t, b in zip(wall, old, strict=True)),
                slower=sum(t > b for t, b in zip(wall, old, strict=True)),
                proof_s=round(sum(z["proof_s"] for z in data), 6),
                verify_s=round(sum(z["verify_s"] for z in data), 6),
                total_s=round(sum(wall), 6), cpu_s=round(sum(cpu), 6),
                median_s=round(median(wall), 6), max_s=round(max(wall), 6),
            )
    return result


def check(manifest, packed):
    need(manifest["disclaimer"] == DISCLAIMER and manifest["unit"] == UNIT and
         manifest["sources"] == sources(), "Wrong protocol or source")
    need(manifest["proofs_sha256"] == sha256(packed).hexdigest(), "Changed claim archive")
    need(manifest["primary_sha256"] == sha256(ARCHIVE.read_bytes()).hexdigest(), "Changed schedule archive")
    need(canonical(manifest["summary"]) == canonical(summation(manifest["rows"])), "Bad summary")
    with GzipFile(fileobj=io.BytesIO(packed)) as stream:
        for i, (row, line, item) in enumerate(zip(manifest["rows"], stream, inputs(), strict=True)):
            ident, p, x, primary = item
            need(all(row[k] == v for k, v in ident.items()), "Mismatched submission")
            records = json.loads(line)
            need(set(records) == set(MODES) and canonical(records) + b"\n" == line, "Unexpected proofs")
            if i % 2 == 0:
                intervals = []
            historical = api.verify(p, x, primary)
            intervals.append((historical["best_score"], historical["upper"]))
            for method, r in records.items():
                v = api.verify if method == "ordinary" else quick.verify
                report = v(p, x, r)
                intervals.append((report["best_score"], report["upper"]))
                for key, val in fact(r).items():
                    need(canonical(row["modes"][method][key]) == canonical(val), "Invalid paired result")
            need(max(a for a, b in intervals) <= min(b for a, b in intervals), "Disjoint intervals")
    return manifest["summary"]

def timed(fields, label, fn, *args, **kwargs):
    t, cpu = perf_counter(), process_time()
    r = fn(*args, **kwargs)
    fields[label + "_s"] = round(perf_counter() - t, 8)
    fields[label + "_cpu_s"] = round(process_time() - cpu, 8)
    return r


def evaluate(p, x, mode):
    method = api if mode == "ordinary" else quick
    info, stats = {}, {}
    limits = api.Limits(seconds=MODES[mode])
    r = timed(info, "proof", method.prove, p, x, limits=limits, stats=stats)
    timed(info, "verify", method.verify, p, x, r)
    info.update(fact(r))
    info["events"] = stats.get("engine", stats).get("events", [])
    return info, r


def execute():
    from ..benchmark import pin, peak
    pinned = pin()
    print(DISCLAIMER, flush=True)
    files = sources()
    _, warm, original, _ = next(inputs())
    for mode in MODES:
        evaluate(warm, original, mode)
    output = io.BytesIO()
    modes, rows = list(MODES), []
    with GzipFile(fileobj=output, mode="wb", mtime=0, compresslevel=6) as target:
        for i, (tag, p, x, _) in enumerate(inputs()):
            key = stamp([p, x])
            j = i % len(modes)
            order = modes[j:] + modes[:j]
            reports, timing = {}, {}
            for method in order:
                timing[method], reports[method] = evaluate(p, x, method)
                need(stamp([p, x]) == key, "Mutation")
            target.write(canonical(reports) + b"\n")
            rows.append(dict(**tag, modes=timing, order=order, peak_to_date_mib=peak()))
            print(i + 1, tag["seed"], tag["phase"], tag["planner"],
                  *(timing[k]["upper"] - timing[k]["score"] for k in modes), flush=True)
    packed = output.getvalue()
    need(len(rows) == 60 and sources() == files, "Missing schedules or changed implementation")
    manifest = dict(disclaimer=DISCLAIMER, unit=UNIT, scope="post_hoc_oracle_screen", sources=files,
                    pinned_one_cpu=pinned, peak_mib=peak(), summary=summation(rows), rows=rows,
                    primary_sha256=sha256(ARCHIVE.read_bytes()).hexdigest(),
                    proofs_sha256=sha256(packed).hexdigest())
    check(manifest, packed)
    return manifest, packed


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    for arg in ("check", "measure", "repeat"):
        modes.add_argument("--" + arg, action="store_true")
    args = cli.parse_args(argv)
    if args.check:
        print(DISCLAIMER, flush=True)
        summary = check(json.loads(OUTPUT.read_bytes()), PROOFS.read_bytes())
    else:
        if args.measure and (OUTPUT.exists() or PROOFS.exists()):
            raise FileExistsError("Use --repeat to take another measurement in memory")
        manifest, packed = execute()
        if args.measure:
            with OUTPUT.open("xb") as fp:
                fp.write(json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                                    indent=2, allow_nan=False).encode() + b"\n")
            with PROOFS.open("xb") as fp:
                fp.write(packed)
        summary = manifest["summary"]
    print(json.dumps(summary["all"], ensure_ascii=False))


if __name__ == "__main__":
    main()
