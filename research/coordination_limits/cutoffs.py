"""Post-development cutoff sensitivity on three declared base instances."""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

import lab
from retail_lab import DISCLAIMER
from retail_lab.integrated import build, check, coordinate, settle
from retail_lab.world import make_world
from studies.coordination.audit import _ledger, _prices, fingerprint
from studies.coordination.solver import solve as original

from .api import snapshot
from .audit import _branch
from .solver import solve
from .study import EXCEPTION, saved_limit

HERE = Path(__file__).resolve().parent
GRID = [(t, None) for t in (.25, 1., 4., 5.)] + [
    (5., n) for n in ((1, 1), (4, 16), (16, 128), (16, 512))]


def require(test, message):
    if not test:
        raise ArithmeticError(message)


def ceiling(market, proof, caps):
    if caps is None:
        return _prices(market, proof)
    root = _prices(market, proof["root"])
    split = proof["split"]
    require(split == sorted(set(split)) and len({market["offers"][j][0] for j in split}) <= 1,
            "bad split")
    if proof["reason"] == "safety_stop":
        return root
    upper = []
    for j, leaf in zip([None, *split], proof["branches"], strict=True):
        require(leaf["forced"] == j, "bad partition")
        for k, call in enumerate(leaf["passes"]):
            require(call["cap"] == caps[k] and (call["nodes"] or 0) <= caps[k], "bad cap")
        upper.append(_branch(market, leaf["price"], split, j))
    bound = min(root, max(upper))
    require(abs(proof["upper"]-bound) < 1e-7, "bad bound")
    return bound


def collect():
    primary = [json.loads(line) for line in (HERE/"development/pairs.jsonl").read_bytes().splitlines()]
    saved = saved_limit()
    output = []
    for seed in (3706, 3718, EXCEPTION):
        market_data = build("small", seed, {"staff_pct": 4.})
        prior = coordinate(market_data)
        ref = prior[prior["preferred"]]
        market = snapshot(market_data)
        initial = fingerprint(market)
        anchor = next(r for r in primary if r["seed"] == seed and r["scenario"] == "base")
        require(initial == anchor["input_hash"], "input drift")
        require(seed != EXCEPTION or initial == saved["input_hash"], "changed exception")
        frozen = []
        for rep in range(3 if seed == EXCEPTION else 2):
            for seconds, caps in (GRID if rep % 2 == 0 else GRID[::-1]):
                start = perf_counter()
                if caps is None:
                    plan, proof = original(market_data, ref, seconds=seconds)
                else:
                    plan, proof = solve(market_data, ref, seconds=seconds, caps=caps)
                elapsed = perf_counter()-start
                require(not check(market_data, plan), "invalid plan")
                frozen.append((rep, seconds, caps, plan, proof, elapsed))
        require(fingerprint(snapshot(market_data)) == initial, "market mutation")
        _, truth = make_world(1000, seed)
        for rep, seconds, caps, plan, proof, elapsed in frozen:
            pairs = [[r["offer"], r["staff"]] for r in plan["rows"]]
            value = _ledger(market, pairs, truth)
            upper = ceiling(market, proof, caps)
            actual = settle(market_data, plan, truth)
            require(abs(value["forecast"]-plan["net"]) < 1e-7 and
                    abs(value["score"]-actual["simulated_net"]) < 1e-7 and
                    value["forecast"] + 1e-7 >= ref["net"] and value["forecast"] <= upper+1e-6,
                    "ledger mismatch")
            output.append(dict(seed=seed, rep=rep, seconds=elapsed, input_hash=initial,
                               method="original" if caps is None else "candidate", caps=caps,
                               cutoff_s=seconds, decision_hash=fingerprint(pairs),
                               offers_hash=fingerprint(sorted(i for i, _ in pairs)),
                               reason=proof["reason"], upper=upper,
                               forecast=value["forecast"], score=value["score"], violations=0))
        print(seed, "verified", flush=True)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    print(DISCLAIMER, flush=True)
    if not args.name.isidentifier():
        return 1
    try:
        with (HERE / (args.name+".json")).open("xb") as file:
            rows = collect()
            file.write((json.dumps(dict(disclaimer=DISCLAIMER, scenario="base", rows=rows),
                                   ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n").encode())
        return 2 if any(r["reason"] == "safety_stop" for r in rows) else 0
    except (OSError, ArithmeticError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

