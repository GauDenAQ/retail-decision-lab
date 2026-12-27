"""Reconstruct prices, targets, and a dual for the restricted columns; no optimization."""
from math import isfinite, floor, fsum
from hashlib import sha256
import json
import re

from . import SCALE, WIDTH

FIELDS = range(4)
UNITS = (1, 1, 1, 1000)
PRICE_MAX = (10**15, 10**15, 10**15, 10**10)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True,
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf8")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def match(got, expected, message):
    require(canonical(got) == canonical(expected), message)


def hexid(value, length=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{%d}" % length, value) is not None


def natural(value):
    return type(value) is int and value >= 0


def number(value):
    return type(value) in (float, int) and isfinite(value) and value >= 0


def resources(v):
    return type(v) is list and len(v) == 4 and all(map(natural, v)) and v[3] % 50 == 0


def cap(blocks):
    # Width is fixed in the approved registration. First three are contacts, last VND.
    return [x * blocks for x in (600, 1500, 2200, 25_000_000)]


def delta(a, b):
    return [a[j] - b[j] for j in FIELDS]


def dot(a, b):
    return sum(a[j] * b[j] for j in FIELDS)


def quantize(v):
    require(type(v) is list and len(v) == 4 and
            all(type(x) is float and number(x) for x in v), "price vector")
    out = []
    for j, x in enumerate(v):
        n, d = x.as_integer_ratio()
        price = -((-n * (SCALE if j == 3 else 1000 * SCALE)) // d)
        require(price <= PRICE_MAX[j], "price overflow")
        out.append(price)
    return out


def verify_columns(cols, change, objective):
    require(1 <= len(cols) <= 42 and cols[0] == [cap(0), 0.0], "null column")
    seen = {}
    for use, gain in cols:
        require(resources(use) and sum(use[:3]) <= WIDTH and number(gain)
                and tuple(use) not in seen, "column")
        seen[tuple(use)] = gain
    require(number(objective) and seen.get(tuple(change), -1) >= objective - 1e-7,
            "no incumbent column")


def verify_mixture(proof, columns, settings, prefix):
    """Use weighted usages to reconstruct the targets; LP diagnostics are in thousands."""
    blocks = len(columns)
    weights, prices = proof["mix"], proof["prices"]
    columns_count = sum(map(len, columns))
    require(set(proof) == {"prices", "mix", "variables", "iterations", "response_sha256", "code"}
            and len(weights) == len(prices) == blocks and natural(proof["iterations"])
            and hexid(proof["response_sha256"]), "restricted master shape")
    match([proof["code"], proof["variables"]],
          [0, columns_count + (4 * blocks if prefix else 4)], "restricted master status")
    totals, primal, dual = [], [], []
    method, price_id = ("pooled", "nested") if prefix else ("free", "shared")
    minimum, excess = [float("inf")] * 4, [0.0] * 4
    positive = 0
    for i, (cols, w, v) in enumerate(zip(columns, weights, prices, strict=True)):
        match(settings[i]["prices"][price_id], quantize(v), "price ceil")
        if i:
            require(all(x <= 0 for x in delta(v, prices[i-1])) if prefix else
                    v == prices[0], "illegal price path")
        require(len(w) == len(cols) and all(type(x) is float and isfinite(x) and x >= -1e-7
                                            for x in w) and abs(fsum(w) - 1) < 1e-7, "weights")
        positive += sum(x > 0 for x in w)
        unit_price = [v[j] / UNITS[j] for j in FIELDS]
        dual.append(fsum(unit_price[j]*cap(1)[j] for j in FIELDS) +
                    max(gain - fsum(used[j]*unit_price[j] for j in FIELDS)
                        for used, gain in cols))
        primal.extend(x * col[1] for x, col in zip(w, cols))
        before = totals[-1] if i else cap(0)
        used = [before[j] + fsum(x*col[0][j] for x, col in zip(w, cols)) for j in FIELDS]
        totals.append(used)
        for j, margin in enumerate(delta(cap(i+1), used)):
            minimum[j] = min(minimum[j], margin)
            if prefix or i+1 == blocks:
                excess[j] = max(excess[j], -margin)
                require(excess[j] <= UNITS[j]*1e-6, "LP feasibility")
    score, gap = fsum(primal), fsum(dual) - fsum(primal)
    require(abs(gap) < 1e-6 + 1e-9*abs(score), "restricted LP gap")
    slack = [max(0, x) for x in delta(cap(blocks), totals[-1])]
    prior = cap(0)
    for i, use in enumerate(totals):
        limit = cap(i+1 if prefix else blocks)
        target = settings[i]["targets"][method]
        rounded = [max(0, min(limit[j], step*floor((use[j]+slack[j])/step+0.5)))
                   for j, step in enumerate((1, 1, 1, 50))]
        match(target, rounded if i+1 < blocks else limit, "rounded LP target")
        require(min(delta(target, prior)) >= 0, "decreasing target")
        prior = target
    return dict(variables=proof["variables"], iterations=proof["iterations"],
                positive_weights=positive, min_signed_prefix_margin=minimum,
                max_constrained_excess=excess, restricted_primal_k=score,
                restricted_dual_minus_primal_k=gap)


def verify_all(first_price, groups, record):
    require(set(record) == {"proof", "settings"} and set(record["proof"]) == {"F", "P"}
            and len(record["settings"]) == len(groups), "pricing shape")
    for i, block in enumerate(record["settings"], 1):
        require(set(block) == {"prices", "targets"} and
                set(block["prices"]) == {"v0", "shared", "nested"} and
                set(block["targets"]) == {"v0", "pooled", "free"}, "block shape")
        match([block["prices"]["v0"], block["targets"]["v0"]],
              [quantize(first_price), cap(i)], "first price or capacity")
    return {k: verify_mixture(record["proof"][k], groups, record["settings"], k == "P")
            for k in ("P", "F")}
