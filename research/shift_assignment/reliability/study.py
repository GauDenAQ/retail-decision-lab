"""Recheck stored feasible plans, or run a fresh, separate development repeatability study."""

from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from .. import api, market, trial

from threadpoolctl import threadpool_limits

FOLDER = Path(__file__).resolve().parent
ORIGINAL = FOLDER.parent / "development"
CASES = (("small", 19724), ("standard", 19701))
COUNT = 5
TAG = "p07-repeatability/1"


def _need(condition):
    if not condition:
        raise ValueError("Different source, corrupted record or missing measurement")


def _metadata():
    original = trial._manifest(ORIGINAL, True)
    return dict(study=TAG, notice=market.NOTICE, unit=market.UNIT,
                original=original["files"]["records.zip"], count=COUNT,
                module=sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest())


def _record(profile, seed, scenario):
    record = trial.stored(ORIGINAL, seed, scenario, profile)
    _need(not api.audit(record))
    return record


def _attached(source, output, state):
    """Attach a plan to a fixed public record. Recreate hidden scores before auditing."""
    seed, scenario, profile = (source[k] for k in ("seed", "scenario", "profile"))
    p, times = state
    _need(market.digest(p) == source["input_hash"])
    r = api.assemble(seed, scenario, profile, p, times, output)
    trial._review(r, p, times)
    return r


def _delta(r):
    m = r["methods"]
    return m["candidate"]["score"] - m["reference"]["score"]


def _summary(s, c, first, second, turn):
    d = s["diagnostics"]["nominal"]
    r, b = (s["decisions"][k] for k in ("reference", "candidate"))
    return dict(profile=s["profile"], seed=s["seed"], round=turn,
                lp=d["lp"], mip=d["mip"], nodes=d["nodes"],
                input_hash=s["input_hash"], decisions_hash=s["decisions_hash"],
                same=s["decisions_hash"] == first["decisions_hash"],
                reference_gap=r["gap"], candidate_gap=b["gap"],
                slowdown=_delta(s), cluster=_delta(c), original_slowdown=_delta(first),
                original_cluster=_delta(second), notice=market.NOTICE)


def review(saved=None):
    """Without saved data this runs the solvers once per repeat, never once per scenario."""
    meta = _metadata()
    if saved is not None:
        _need(type(saved) is dict and set(saved) == {*meta, "rows", "plans"})
        _need(market.encode({k: saved[k] for k in meta}) == market.encode(meta))
        _need(type(saved["plans"]) is list and len(saved["plans"]) == len(CASES) * COUNT)
    rows, plans = [], []
    for profile, seed in CASES:
        slow, common = (_record(profile, seed, k) for k in ("slowdown", "cluster"))
        trial._paired(common, slow, slow)
        _need(slow["diagnostics"]["nominal"]["mip"] == "limit")
        states = [market.prepare(seed, k, profile) for k in ("slowdown", "cluster")]
        _need(market.encode(states[0][0]) == market.encode(states[1][0]))
        for turn in range(1, COUNT + 1):
            if saved is None:
                output = list(api.decide(states[0][0]))
            else:
                output = saved["plans"][len(plans)]
                _need(type(output) is list and len(output) == 3)
            s = _attached(slow, output, states[0])
            c = _attached(common, output, states[1])
            trial._paired(c, s, s)
            rows.append(_summary(s, c, slow, common, turn))
            plans.append(output)
    raw = dict(**meta, rows=rows, plans=plans)
    if saved is not None:
        _need(market.encode(saved) == market.encode(raw))
    return raw


def main():
    parser = ArgumentParser(description="Rerun or audit the limited development shifts")
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--out", type=Path)
    opts.add_argument("--check", type=Path)
    arguments = parser.parse_args()
    path = arguments.out or arguments.check or FOLDER / "evidence.json"
    print(market.NOTICE)
    if arguments.out is not None:
        if path.exists():
            raise FileExistsError(path)
        with threadpool_limits(limits=1):
            fresh = review()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(market.encode(fresh) + b"\n")
    source = path.read_bytes().replace(b"\r\n", b"\n")
    data = json.loads(source)
    _need(source == market.encode(data) + b"\n")
    for r in review(data)["rows"]:
        print(r["profile"], r["seed"], r["round"], r["mip"], r["nodes"], r["same"],
              r["decisions_hash"][:12], r["slowdown"], r["cluster"])


if __name__ == "__main__":
    main()
