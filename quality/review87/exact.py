"""Check the four-worker shift by exact dyadic arithmetic, without a solver."""

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


@dataclass(frozen=True)
class Choice:
    index: int | None
    customer: int
    worker: int | None
    gain: int
    cost: int
    used: tuple
    reduced: int


def _plus(left, right):
    return tuple(a + b for a, b in zip(left, right, strict=True))


def _fits(used, limits):
    return all(a <= b for a, b in zip(used, limits, strict=True))


def exact_check(record):
    """Return the best feasible forecast and a count of tested Pareto states.

    Monetary input to the linear problem is rounded once as in the API (binary64).
    All subsequent additions, products, comparisons and dominance checks are exact.
    The budget is relaxed by just over the ledger tolerance, so this supplies an
    upper bound even at a floating-point feasibility boundary.
    """
    market, proof = record["market"], record["certificate"]
    staff = market["staff"]
    require(record["scenario"] == "shift" and len(staff) == 4, "Expected four workers")
    require([s["region"] for s in staff] == list(range(4)), "Expected one worker per region")
    require(all(s["minutes"] == 60 for s in staff), "Unexpected service window")
    prices = [*proof["prices"], *(p for _, _, p in proof["slots"])]
    require(all(p >= 0 and isfinite(p) for p in prices), "Invalid price")
    offers = []
    for index, (i, k, c, region, gross, exp, day, end) in enumerate(market["offers"]):
        require(market["consent"][i] and market["recent"][i] < 2, "Unexpected permission")
        require(0 <= day < end <= 30, "Date")
        worker = region if c == 0 else None
        if worker is not None and k not in staff[region]["skills"]:
            continue
        fee = (3.0, 0.7, 0.18)[c]
        gain = gross - fee
        cost = fee + (exp if k == 2 else exp / 0.6)
        require(isfinite(cost) and cost >= 0 and isfinite(gain), "Malformed offer")
        offers.append((index, i, k, c, worker, gain, cost))
        prices.extend((gain, cost))
    # All denominators of the binary inputs are powers of two.
    scale = max(x.as_integer_ratio()[1] for x in [*prices, market["budget"], 1.001e-8])

    def integer(x):
        p, q = x.as_integer_ratio()
        return p * (scale // q)

    funds, *channels = map(integer, proof["prices"])
    rates = {(s, k): integer(p) for s, k, p in proof["slots"]}
    limits = (*market["capacities"], *(s["minutes"] for s in staff))
    budget = integer(market["budget"]) + integer(1.001e-8)
    blank = (0,) * 7
    options = defaultdict(list)
    table = {}
    for index, i, k, c, worker, gain, cost in offers:
        loads = list(blank)
        loads[c] = 1
        gain, cost = integer(gain), integer(cost)
        residual = (gain - channels[c]) * scale - cost * funds
        if worker is not None:
            loads[3 + worker] = 12 + k * 4
            residual -= rates.get((worker, k), 0) * scale
        item = Choice(index, i, worker, gain, cost, tuple(loads), residual)
        options[i].append(item)
        table[index] = item
    for customer, items in options.items():
        items.append(Choice(None, customer, None, 0, 0, blank, 0))
    best = {i: max(a.reduced for a in choices) for i, choices in options.items()}

    # A dual bound using unbounded knapsacks at each worker. Prices need only
    # be nonnegative. Their optimality, and the MILP status, are not assumed.
    upper = funds * budget + sum(best.values())
    upper += scale * sum(a * b for a, b in zip(channels, limits[:3], strict=True))
    for j, member in enumerate(staff):
        values = [0]
        for t in range(1, member["minutes"] + 1):
            possible = [values[-1]]
            for k in member["skills"]:
                duration = 12 + k * 4
                if t >= duration:
                    possible.append(values[t - duration] + rates.get((j, k), 0))
            values.append(max(possible))
        upper += scale * values[-1]

    picked = []
    for index, worker in record["decisions"]["candidate"]:
        require(table[index].worker == worker, "Unexpected worker")
        picked.append(table[index])
    require(len({a.customer for a in picked}) == len(picked), "Repeated customer")
    require(sum(a.cost for a in picked) <= integer(market["budget"]), "Infeasible incumbent")
    occupied = tuple(sum(a.used[j] for a in picked) for j in range(7))
    require(_fits(occupied, limits), "Invalid occupancy")
    target = sum(a.gain for a in picked)
    allowance = upper - target * scale
    require(allowance >= 0, "Invalid upper bound")
    fixed = []
    free = []
    for i, choices in options.items():
        row = [(a, best[i] - a.reduced) for a in choices if best[i] - a.reduced <= allowance]
        if len(row) == 1:
            fixed.extend(row)
        else:
            free.append(row)
    usage = tuple(sum(a.used[j] for a, _ in fixed) for j in range(7))
    front = {
        usage: [
            (sum(a.cost for a, _ in fixed), sum(a.gain for a, _ in fixed), sum(x for _, x in fixed))
        ]
    }
    tested, peak = 0, 0
    # Each client contributes exactly one choice, with no contact always allowed
    # before pruning. At identical occupancy, lower cost and higher forecast win.
    free.sort(key=lambda row: max(x for _, x in row), reverse=True)
    for row in free:
        next_by_use = defaultdict(list)
        for used, points in front.items():
            for choice, drop in row:
                new_use = _plus(used, choice.used)
                if not _fits(new_use, limits):
                    continue
                for cost, gain, loss in points:
                    tested += 1
                    if loss + drop <= allowance and cost + choice.cost <= budget:
                        next_by_use[new_use].append(
                            (cost + choice.cost, gain + choice.gain, loss + drop)
                        )
        front = {}
        for key, points in next_by_use.items():
            keep = []
            for point in sorted(points, key=lambda p: (p[0], -p[1])):
                if not keep or keep[-1][1] < point[1]:
                    keep.append(point)
            front[key] = keep
        peak = max(peak, sum(map(len, front.values())))
    optimum = max(gain for points in front.values() for _, gain, _ in points)
    require(optimum >= target, "Lost the feasible incumbent")
    return dict(
        customers=len(options),
        fixed=len(fixed),
        free=len(free),
        transitions=tested,
        peak_states=peak,
        bound_relaxed_budget=float(Fraction(upper, scale**2)),
        evaluated_forecast=float(Fraction(target, scale)),
        exact_difference=str(Fraction(optimum - target, scale)),
        matches=optimum == target,
    )
