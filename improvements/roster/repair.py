"""Follow-up trial. Reuse frozen P09 clocks and quantify late repair costs."""

import argparse
import csv
import json
from functools import partial
from pathlib import Path
from statistics import fmean

from .__main__ import HERE, digest, dump, lock
from .audit import check
from .engine import run
from .experiment import DEVELOP, NOTICE, SCENES, evaluate, fingerprint, policy, stream
from .summary import interval

FRESH = range(287001001, 287001061)
NAMES = ("proposed", "guard110", "delayed", "earlier", "repair120", "repair240")
TRIAL = ("repair120", "repair240")
METRICS = ("score", "repeat_pending", "on_time", "backlog", "long_wait_count",
           "p95_wait_min", "long_ok", "unreleased", "too_long", "room")


def manifest():
    return dict(notice=NOTICE, sha256_lf={
        name: digest((HERE/name).read_bytes()) for name in ("lock.json", "REPAIR.md", "repair.py")
    })


def revised(q, t, credit):
    """Maintain the original rule except for a known return near its last start."""
    rank, tie = policy.proposed(q, t)
    last_chance = q.attempt and 0 <= 600 - t - q.minutes <= 2
    return (rank - 4*credit if last_chance else rank), tie


def reasons(data, log, expected):
    """Partition pending returns by their physical time window, before considering staff."""
    pending = set(log["queue"]) & set(log["rework"])
    unreleased = too_long = room = 0
    for t, _, i in log["actions"]:
        if i not in pending:
            continue
        minutes = data["jobs"][i]["minutes"]
        available = t + minutes + 12
        if available > 600:
            unreleased += 1
        elif available + (minutes+1)//2 > 600:
            too_long += 1
        else:
            room += 1
    if unreleased + too_long + room != len(pending) or len(pending) != expected:
        raise ValueError("Return classification mismatch")
    return dict(unreleased=unreleased, too_long=too_long, room=room)


def inspect_change(jobs, reference, new):
    """At the first divergence only an expiring return may displace another task."""
    if new["reviews"] != reference["reviews"] or new["starts"] != reference["starts"]:
        raise ValueError("Changed the roster")
    seen = set()
    for a, b in zip(reference["actions"], new["actions"], strict=True):
        if a != b:
            t, _, i = b
            end = t + (jobs[i]["minutes"]+1)//2
            if a[:2] != b[:2] or i not in seen or end not in (598, 599, 600):
                raise ValueError("Unexpected first divergence")
            return 1
        seen.add(b[2])
    return 0


def trial_day(seed, scene):
    data, flags, signature = stream(seed, scene, False)
    for name in NAMES:
        changed = 0
        if name in TRIAL:
            ranker = partial(revised, credit=int(name[6:]))
            log, metrics = run(data, flags.__getitem__, policy.transfer, ranker)
            changed = inspect_change(data["jobs"], reference, log)
        else:
            log, metrics = evaluate(name, data, flags)
            if name == "proposed":
                reference = log
        timely = check(data, flags, name, log, metrics)
        long_ok = sum(ok and q["minutes"] > 30 for ok, q in zip(timely, data["jobs"], strict=True))
        yield dict(seed=seed, scenario=scene, method=name, changed=changed,
                   **{key: metrics[key] for key in METRICS[:6]}, long_ok=long_ok,
                   **reasons(data, log, metrics["repeat_pending"]),
                   input_hash=signature, log_hash=fingerprint(log), notice=NOTICE)


def summarize(rows, seeds):
    table = {(r["seed"], r["scenario"], r["method"]): r for r in rows}
    if len(table) != len(rows) or len(table) != len(NAMES)*len(SCENES)*len(seeds):
        raise ValueError("Incomplete follow-up trial")
    result = {}
    for group in ("equal", *SCENES):
        regimes = SCENES if group == "equal" else (group,)
        cells = {}
        for name in NAMES:
            records = [table[s, r, name] for s in seeds for r in regimes]
            means = {k: round(fmean(row[k] for row in records), 6) for k in METRICS}
            cells[name] = dict(means=means, changed=sum(row["changed"] for row in records))
            if name not in TRIAL:
                continue
            changes = {}
            for metric in ("score", "repeat_pending", "on_time"):
                dx = [fmean(table[s, r, name][metric] - table[s, r, "proposed"][metric]
                            for r in regimes) for s in seeds]
                changes[metric] = dict(delta=round(fmean(dx), 6), ci95=interval(dx))
                if metric != "on_time" and group == "equal" and seeds == FRESH:
                    changes[metric]["simultaneous95"] = interval(dx, 4)
            extra, pending = (changes[m]["delta"] for m in ("score", "repeat_pending"))
            changes["break_even"] = round(.5 + extra/pending, 6) if pending else None
            cells[name]["vs_proposed"] = changes
        result[group] = cells
    return dict(notice=NOTICE, paired_seeds=len(seeds), audited=len(rows), groups=result)


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("phase", choices=("development", "confirmation"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    print(NOTICE, flush=True)
    if (manifest() != json.loads((HERE/"repair_lock.json").read_text(encoding="utf8")) or
            lock() != json.loads((HERE/"lock.json").read_text(encoding="utf8"))):
        raise ValueError("Altered protocol")
    seeds = DEVELOP if args.phase == "development" else FRESH
    rows = []
    for i, seed in enumerate(seeds, 1):
        for scene in SCENES:
            rows.extend(trial_day(seed, scene))
        if i % 10 == 0:
            print(f"{i}/{len(seeds)}", flush=True)
    report = summarize(rows, seeds)
    print(report["groups"]["equal"])
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
        path = args.out / ("repair_" + args.phase + ".csv")
        with path.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        report["csv_sha256_lf"] = digest(path.read_bytes())
        report["lock_sha256_lf"] = digest((HERE/"repair_lock.json").read_bytes())
        dump(path.with_suffix(".json"), report)


if __name__ == "__main__":
    main()
