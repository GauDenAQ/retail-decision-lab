"""Two-stage reproducible evaluation. Never select on confirmation data."""
import argparse
import csv
import gzip
import json
import hashlib
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from .stream import batches, generate, MODES, NOTICE
from .decision import fit, propose, METHODS
from .audit import ledger, evaluate, RATES, require

ROOT = Path(__file__).parent
LOCK = ROOT / "lock.json"
MARGINS = (0, 250000, 1000000)


def keys(stage):
    offset, count = {"train": (10000, 20), "calibrate": (20000, 20), "test": (30000, 600)}[stage]
    for i, mode in enumerate(MODES):
        for j in range(count):
            yield mode, offset+1000*i+j


def run_week(mode, seed, model, margin, save=None, rates=RATES):
    events, labels = generate(mode, seed)
    book = ledger(events, labels)
    inputs, outputs, tables = {}, {}, {}
    logs = {m: [] for m in METHODS}
    for b in batches(events):
        decisions = propose(b, model, margin, complete=True)
        for name in METHODS:
            logs[name].extend((*x, b.at, int(len(b.orders) > 1)) for x in decisions[name])
    for name in METHODS:
        outputs[name], clock = evaluate(book, labels, logs[name], rates)
        main = clock[20]
        tables[name] = {k: c if k == 20 or c != main else 20 for k, c in clock.items()}
    if save:
        inputs.update(notice=NOTICE, mode=mode, seed=seed, events=events,
                      labels=labels, credits=book[-2], refunds=book[-1],
                      decisions=logs, clocks=tables, results=outputs)
        data = json.dumps(inputs, separators=(",", ":"), ensure_ascii=False).encode()
        path = Path(save) / f"{mode}-{seed}.json.gz"
        with path.open("wb") as f:
            with gzip.GzipFile(filename="", fileobj=f, mode="wb", compresslevel=1, mtime=0) as g:
                g.write(data)
        return outputs, hashlib.sha256(data).hexdigest()
    return outputs


def compact(data, method):
    values = [x[method] for x in data]
    return {"weeks_with_errors": sum(bool(x["errors"]) for x in values),
            "wrong": sum(len(x["errors"]) for x in values),
            "ticks": sum(x["measures"][20]["ticks"] for x in values),
            "late": sum(x["measures"][20]["late"] for x in values)}


def develop():
    model = fit(generate(*x) for x in keys("train"))
    score = {}
    for margin in MARGINS:
        weeks = [run_week(*x, model, margin, rates=(20,)) for x in keys("calibrate")]
        score[margin] = {m: compact(weeks, m) for m in METHODS}
    def rank(z):
        return (z["weeks_with_errors"], z["wrong"], z["ticks"], z["late"])
    winner = min(MARGINS, key=lambda k: (rank(score[k]["cost"]), -k))
    main = min(("ref", "near"), key=lambda m: rank(score[winner][m]))
    # A more conservative challenger is designated before looking at confirmation.
    return dict(notice=NOTICE, primary="forced", comparator=main, margin=winner,
                model=[[*k, val] for k, val in sorted(model.items())],
                calibration=score)


def dumps(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False)+"\n").encode()


def parameters():
    data = json.loads(LOCK.read_bytes())
    return {tuple(row[:-1]): row[-1] for row in data["model"]}, data["margin"]


def trial(args):
    mode, seed, save = args
    return (mode, seed, *run_week(mode, seed, *parameters(), save))


def aggregate(records, dest):
    rows, summary, calibration = [], {}, []
    ref = json.loads(LOCK.read_bytes())["comparator"]
    for mode in MODES:
        sample = [r for r in records if r[0] == mode]
        require([k for _, k, *_ in sample] == [k for m, k in keys("test") if m == mode], "seeds")
        for _, seed, results, digest in sample:
            for name, x in results.items():
                n, sent, wrong, _ = x["groups"]["all"]
                row = dict(mode=mode, seed=seed, method=name, orders=n, sent=sent,
                           wrong=wrong, tasks=sum(x["reasons"].values()), sha256=digest)
                for rate, measurements in x["measures"].items():
                    row.update({k+"_"+str(rate): v for k, v in measurements.items()})
                rows.append(row)
        summary[mode] = {}
        indices = np.random.default_rng(17170+MODES.index(mode)).integers(600, size=(20000, 600), dtype=np.int32)
        group = [r for r in rows if r["mode"] == mode]
        for m in METHODS:
            a = [r for r in group if r["method"] == m]
            b = [r for r in group if r["method"] == ref]
            n = sum(r["orders"] for r in a)
            tasks = sum(r["tasks"] for r in a)
            details = summary[mode][m] = dict(
                orders=n, tasks=tasks, suggested=sum(r["sent"] for r in a),
                wrong=sum(r["wrong"] for r in a), unsafe=sum(r["wrong"] > 0 for r in a),
                rates={})
            for rate in RATES:
                def col(week, field):
                    return np.array([r[field+"_"+str(rate)] for r in week], dtype=np.int64)
                x, y = col(a, "ticks"), col(b, "ticks")
                baseline = y[indices].sum(axis=1)
                require(baseline.min() > 0, "zero control")
                lower = float(np.quantile(1-x[indices].sum(axis=1)/baseline, .005))
                delay = float((col(a, "late")-col(b, "late")).sum()/tasks)
                details["rates"][rate] = dict(
                    minutes=float(x.sum()*250/n), reduction=float(1-x.sum()/y.sum()),
                    lower=lower, late=float(col(a, "late").sum()/tasks),
                    late_diff=delay, backlog=float(col(a, "backlog").mean()/4),
                    worst=float(col(a, "max_wait").max()/4),
                    passed=bool(lower > .05 and delay <= .005 and not details["unsafe"]
                                and not any(r["wrong"] for r in b)))
            groups = [z[m]["groups"] for _, _, z, _ in sample]
            for g in sorted(set.union(*(set(t) for t in groups))):
                cnt, sent, bad, risks = map(sum, zip(*(t.get(g, [0]*4) for t in groups)))
                calibration.append(dict(mode=mode, method=m, group=g, orders=cnt, sent=sent,
                                        errors=bad, predicted_errors=risks/1e6 if g.startswith("ppm") else ""))
    for name, data in [("weeks", rows), ("calibration", calibration)]:
        with (dest / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    (dest / "summary.json").write_bytes(dumps(dict(notice=NOTICE, comparator=ref, results=summary)))


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("stage", choices=["develop", "confirm", "example"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=[1, 2, 3, 4], default=1)
    args = parser.parse_args()
    print(NOTICE, flush=True)
    dest = args.out
    dest.mkdir(parents=True, exist_ok=False)
    if args.stage == "develop":
        result = develop()
        (dest / "lock.json").write_bytes(dumps(result))
        print(result["comparator"], result["margin"], result["calibration"][result["margin"]])
    elif args.stage == "example":
        for mode, seed in (("regular", 20000), ("peak", 21000), ("lag", 22000)):
            print(mode, trial((mode, seed, dest))[-1])
    else:
        require(dumps(develop()) == LOCK.read_bytes().replace(b"\r\n", b"\n"), "lock drift")
        path = dest / "traces"
        path.mkdir()
        records = []
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for row in pool.map(trial, [(m, k, path) for m, k in keys("test")]):
                records.append(row)
                if len(records)%100 == 0:
                    print(len(records), row[0], row[1], flush=True)
        aggregate(records, dest)


if __name__ == "__main__":
    main()
