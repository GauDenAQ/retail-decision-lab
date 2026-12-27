"""Small, reproducible planning ablation. No settlement data or saved results."""

from __future__ import annotations

import argparse
from time import perf_counter

from .audit import audit
from .market import SIZE, change_set, eligible, revise, source_check
from .optimizer import _run, solve


def compare(seed, profile):
    original, source = eligible(seed, profile)
    prior = solve(original)
    audit(original, prior)
    source_check(original, source, prior["rows"])
    print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
    print("Đơn vị điểm là đồng trong 30 ngày, thời gian tính theo giây.")
    print("seed profile case nodes width score upper gap seconds columns strategy")
    for case in ("initial", "combined"):
        if case == "initial":
            problem = original
        else:
            change = change_set(case, original["n"], seed)
            problem = revise(original, prior["rows"], **change)
        for nodes, width in ((0, 48), (1, 48), (32, 48), (128, 48), (32, 0)):
            stats = {}
            start = perf_counter()
            result = _run(problem, node_limit=nodes, width=width, stats=stats)
            elapsed = perf_counter() - start
            audit(problem, result)
            source_check(problem, source, result["rows"])
            if case == "initial" and (nodes, width) == (32, 48) and prior != result:
                raise ValueError("Non-repeatable initial decision")
            score, bound = result["score"], result["ceiling"]
            submitted = "+".join(str(s[-1]) for s in stats.get("passes", [])) or "0"
            print(seed, profile, case, nodes, width, score, bound, bound - score,
                  f"{elapsed:.3f}", submitted, result["strategy"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=3701)
    parser.add_argument("--profile", choices=SIZE, default="small")
    args = parser.parse_args()
    compare(args.seed, args.profile)
