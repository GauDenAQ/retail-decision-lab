"""Synthetic adversarial cases outside the paired market panel."""

from __future__ import annotations

import json

from research.portfolio_components import cases
from .benchmark import HOME, DISCLAIMER, UNIT, pin, peak, optimizer, timed
from .limits import DEFAULT, Limits
from .reduction import need
from .replay import fingerprint
from .solver import prove
from .verify import stamp, verify


def wide():
    # 1,000 calls, each requiring 12 minutes. Any employee can do exactly
    # one, yet the continuous relaxation can spread 170 calls over 120 shifts.
    p = dict(n=1000, budget=0, capacity=[1000, 0, 0], prior=[], blocked=[], penalties=[0, 0, 0],
             staff=[dict(region=0, skills=[0], minutes=17) for _ in range(120)],
             offers=[dict(client=i, product=0, channel=0, region=0, minutes=12, reserve=0, gain=1)
                     for i in range(1000)])
    return p, [[i, i] for i in range(120)]


def inputs():
    yield "independent_call", cases.switch(), 10_075_000, None, DEFAULT
    linked = cases.linked("all")
    yield "linked", linked, cases.linked_value(linked), None, DEFAULT
    for count in (16, 36):
        p, expected = cases.ragged(7401, count)
        yield "ragged_" + str(count), p, expected, None, DEFAULT
    for seed in (7402, 7403, 7404):
        yield f"mixed_{seed}", cases.mixed(seed), None, None, DEFAULT
    p, plan = wide()
    yield "many_qualified", p, 120, plan, DEFAULT
    yield "interruption", cases.switch(), 10_075_000, [[0, None], [601, 0]], Limits(seconds=0)


def run():
    pinned = pin()
    rows = []
    for name, p, known, plan, limits in inputs():
        times, stats = {}, {}
        source = "v0" if plan is None else "rows"
        if plan is None:
            plan = timed(times, "planner", optimizer.solve, p)
        record = timed(times, "proof", prove, p, plan, stats=stats, limits=limits)
        s = timed(times, "check", verify, p, plan, record)
        if known is not None:
            need(s["best_score"] <= known <= s["upper"], "Known optimum excluded")
        rows.append(dict(case=name, n=p["n"], problem_sha256=stamp(p), source=source,
                         known_optimum=known, limits=vars(limits), **fingerprint(record),
                         time=times, search=stats, peak_to_date_mib=peak()))
    return dict(disclaimer=DISCLAIMER, unit=UNIT, pinned_one_cpu=pinned, rows=rows)


def stable(report):
    return [{k: v for k, v in row.items() if k not in ("time", "peak_to_date_mib", "search")}
            for row in report["rows"]]


if __name__ == "__main__":
    output = HOME / "challenges.json"
    result = run()
    if output.exists():
        need(stable(json.loads(output.read_bytes())) == stable(result), "Challenge changed")
    else:
        with output.open("xb") as dst:
            dst.write(json.dumps(result, ensure_ascii=False, allow_nan=False,
                                 sort_keys=True, indent=2).encode() + b"\n")
    print(DISCLAIMER)
    for r in result["rows"]:
        print(r["case"], r["summary"]["gain"], r["summary"]["open_gap"], r["search"]["events"])
