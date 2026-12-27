"""Post-development error analysis. No additional seeds, sampling or policy fitting."""
from __future__ import annotations

from itertools import product
from math import fsum, sqrt
import json
from pathlib import Path
import statistics
import sys

import lab  # noqa: F401
from studies.capital import api
from studies.capital.contract import NOTICE, N, UNIT, stamp
from studies.capital.experiment import HERE, sources, check
from studies.capital.policy import COMMON, PRIVATE


def pieces(means, cap, region):
    """The maximum over subsets yields the positive parts, also including total excess."""
    for bits in product((0, 1), repeat=4):
        threshold = min(4*region, cap) if all(bits) else sum(bits)*region
        yield fsum(k*b for k, b in zip(means, bits)) - threshold, bits


def gap_bound(means, variances, cap, region):
    """Conditional Jensen gap, with independent idiosyncratic draws across the regions."""
    planes = list(pieces(means, cap, region))
    maximum, active = max(planes)
    terms = []
    for value, bits in planes:
        var = fsum(v for v, x, y in zip(variances, bits, active) if x != y)
        slack = maximum-value
        if var > 0:
            terms.append(.5 * var / (sqrt(slack*slack + var) + slack))
    return min(.5 * fsum(map(sqrt, variances)), fsum(terms))


def per_decision(data, js):
    """Average over common states, analytical moments over omitted individual draws."""
    bounds, proxy = [], []
    c, r = data["capital_cap"], data["region_cap"]
    for shock, probability in COMMON:
        means = [0.] * 4
        variances = [0.] * 4
        for j in js:
            o = data["offers"][j]
            if o["action"] == "review":
                continue
            change = o["limit"] - data["profiles"][o["id"]]["old"]
            support = [(.12 * change * (.31 + .69 * o["q"] * min(1., o["u"] * shock * z)), w)
                       for z, w in PRIVATE]
            mean = fsum(w * k for k, w in support)
            means[o["region"]] += mean
            variances[o["region"]] += fsum(w * (k - mean)**2 for k, w in support)
        bounds.append(probability * gap_bound(means, variances, c, r))
        proxy.append(probability * max(pieces(means, c, r))[0])
    return fsum(proxy), fsum(bounds)


def study():
    main = json.loads((HERE / "development.json").read_text(encoding="utf8"))
    check(sources() == main["source_hashes"], "frozen study differs")
    trace = []
    for pair in main["trace"]:
        seed = pair["seed"]
        rec = api.run(seed, "base")
        check(not api.audit(rec) and stamp(rec["decisions"]) == pair["decisions_hash"]
              and rec["input_hash"] == pair["input_hash"], "decision replay")
        data = api.model.generate(api.make_world(N, seed)[0], {})
        kpi = rec["methods"]["candidate"]
        proxy, upper = per_decision(data, rec["decisions"]["candidate"])
        check(abs(kpi["plan_score_k"] + proxy + kpi["fee_k"] - kpi["plan_net_k"]) < 1e-7,
              "inconsistent proxy")
        lp = rec["certificate"]["plan_bound_k"] - kpi["plan_score_k"]
        trace.append(dict(seed=seed, expected_proxy_k=proxy, jensen_upper_k=upper,
                          integer_gap_k=lp, combined_upper_k=lp+upper,
                          combined_pct=100*(lp+upper)/kpi["plan_score_k"]))
    return dict(disclaimer=NOTICE, unit=UNIT,
                scope="Kiểm tra bổ sung sau phát triển. Chỉ áp dụng cho phân phối rời rạc giả định.",
                summary={key: dict(mean=statistics.mean(row[key] for row in trace),
                                   maximum=max(row[key] for row in trace))
                         for key in trace[0] if key != "seed"}, trace=trace)


if __name__ == "__main__":
    output = study()
    if sys.argv[1:] == ["--save"]:
        with Path(__file__).with_name("bounds.json").open("x", encoding="utf8", newline="\n") as f:
            json.dump(output, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
    print(NOTICE)
    print(json.dumps(output["summary"], indent=2))
