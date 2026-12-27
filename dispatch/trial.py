"""Resumable experiments. No random outcomes are read by an optimization call."""

import argparse
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

from .audit import audit
from .engine import prepare, run, verify
from .market import SCENARIO, SIZE, canonical, change_set, eligible, stamp

from retail_lab import DISCLAIMER

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOCK = HERE / "freeze.json"
DEFAULT = HERE / "evidence" / "seeds.json"


def normalized(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def code():
    paths = [ROOT / x for x in ("lab.py", "requirements.lock", "configs/profiles.json")]
    for group in (
        "src/retail_lab",
        "projects/P01",
        "projects/P02",
        "projects/P03",
        "projects/P04",
        "projects/P07",
    ):
        paths.extend(p for p in (ROOT / group).glob("*.py") if not p.name.startswith("test_"))
    paths.extend(
        HERE / x
        for x in (
            "__init__.py",
            "market.py",
            "policies.py",
            "audit.py",
            "optimizer.py",
            "opt_flow.py",
            "opt_model.py",
            "engine.py",
            "trial.py",
            "statistics.py",
        )
    )
    paths.extend(ROOT.glob("configs/*.json"))
    paths.extend(HERE / x for x in ("PROTOCOL.md", "CONTRACT.md", "plan.sha256"))
    return {
        p.relative_to(ROOT).as_posix(): sha256(normalized(p)).hexdigest()
        for p in sorted(set(paths))
    }


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lock():
    registered = json.loads(LOCK.read_bytes())
    actual = code()
    require(registered == actual, "Changes to the locked model or evaluation code")
    return stamp(actual)


def plan(path):
    data = normalized(path)
    require(
        sha256(data).hexdigest() == (HERE / "plan.sha256").read_text().split()[0],
        "Plan commitment differs",
    )
    seeds = json.loads(data)
    require(
        len(seeds) == len(set(seeds)) == 100
        and all(type(s) is int and 0 <= s < 2**31 for s in seeds),
        "Bad plan",
    )
    return seeds


def write_new(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    chunk = canonical(obj) + b"\n"
    # A stale temp file must neither replace a completed run nor prevent a retry.
    file = NamedTemporaryFile(dir=path.parent, suffix=".partial", delete=False)
    tmp = Path(file.name)
    try:
        with file:
            file.write(chunk)
            file.flush()
            os.fsync(file.fileno())
        if os.name == "nt":
            tmp.rename(path)  # Windows rename fails if the destination already exists.
        else:
            path.hardlink_to(tmp)
    finally:
        tmp.unlink(missing_ok=True)


def build(seed, profile, scenarios):
    book = prepare(seed, profile)
    pairs = {}
    for name in scenarios:
        change = change_set(name, book["original"]["n"], seed)
        pairs[name] = run(book, change)
    return dict(book=book, scenarios=pairs, notice=DISCLAIMER)


def examine(data, seed, profile, scenarios, *, fresh=False, cross=False):
    require(
        set(data) == {"book", "scenarios", "notice"} and data["notice"] == DISCLAIMER,
        "Missing notice",
    )
    b = data["book"]
    require(
        set(b) == {"seed", "profile", "original", "source", "proposed"}
        and type(b["seed"]) is int
        and b["seed"] == seed
        and b["profile"] == profile,
        "Wrong identity",
    )
    require(
        set(data["scenarios"]) == set(scenarios) and b["original"]["n"] == SIZE[profile][0],
        "Incomplete scenarios",
    )
    audit(b["original"], b["proposed"])
    if fresh:
        require(stamp(b) == stamp(prepare(seed, profile)), "Initial portfolio differs on replay")
    else:
        d, source = eligible(seed, profile)
        require(
            stamp(d) == stamp(b["original"]) and stamp(source) == stamp(b["source"]),
            "Synthetic inputs differ",
        )
    for name in scenarios:
        rec = data["scenarios"][name]
        expected = change_set(name, b["original"]["n"], seed)
        require(stamp(expected) == stamp(rec["change"]), "Scenario does not match plan")
        verify(b, rec, resolve=fresh)
        if cross:
            from quality.replan import inspect

            inspect(b, rec)


def checked_bytes(raw, identity):
    stored = json.loads(raw)
    require(
        type(stored) is dict and set(stored) == {"data", "code", "hash", "seconds"},
        "Unexpected envelope",
    )
    require(
        type(stored["seconds"]) in (float, int)
        and isfinite(stored["seconds"])
        and stored["seconds"] >= 0,
        "Unexpected duration",
    )
    require(
        stored["code"] == identity and stored["hash"] == stamp(stored["data"]),
        "Wrong code or archive hash",
    )
    require(raw == canonical(stored) + b"\n", "Noncanonical trial file")
    return stored


def one(path, seed, profile, scenarios, identity):
    start = perf_counter()
    if not path.exists():
        data = build(seed, profile, scenarios)
        elapsed = perf_counter() - start
        obj = dict(data=data, hash=stamp(data), code=identity, seconds=elapsed)
        write_new(path, obj)
    stored = checked_bytes(path.read_bytes(), identity)
    examine(stored["data"], seed, profile, scenarios)
    return stored


def batch(plan_path, folder):
    seeds = plan(plan_path)
    identity = lock()
    for k, seed in enumerate(seeds, 1):
        require(identity == lock(), "Code changed")
        obj = one(folder / f"{seed}.json", seed, "small", SCENARIO, identity)
        print(f"{k:03d}/100 {obj['hash'][:14]} {obj['seconds']:.3f}s", flush=True)
    require(identity == lock(), "Source changed during experiment")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("freeze")
    group = sub.add_parser("confirm")
    group.add_argument("--plan", type=Path, default=DEFAULT)
    group.add_argument("--out", type=Path, required=True)
    single = sub.add_parser("run")
    single.add_argument("--out", type=Path, required=True)
    single.add_argument("--seed", type=int, default=3701)
    single.add_argument("--profile", choices=list(SIZE), default="small")
    single.add_argument("--scenario", choices=[*SCENARIO, "all"], default="combined")
    args = p.parse_args()
    print(DISCLAIMER, flush=True)
    if args.cmd == "freeze":
        write_new(LOCK, code())
        print(lock())
    elif args.cmd == "confirm":
        batch(args.plan, args.out)
    else:
        scenarios = list(SCENARIO) if args.scenario == "all" else [args.scenario]
        args.out.mkdir(exist_ok=False, parents=True)
        obj = one(args.out / "trial.json", args.seed, args.profile, scenarios, stamp(code()))
        for name, r in obj["data"]["scenarios"].items():
            print(name, "·", r["policy"]["reference"], "→", r["policy"]["recommendation"])
            for key, v in r["methods"].items():
                print(
                    f"{key:14s} {v['contacts']:4d} lượt | kế hoạch {v['score']:10d} | sau biến động {v['realized']:10d} đồng"
                )
        print(obj["hash"], args.out)


if __name__ == "__main__":
    main()
