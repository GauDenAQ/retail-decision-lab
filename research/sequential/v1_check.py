"""Exhaustive, independent V1 default-menu checker for the development study only."""
from __future__ import annotations

from itertools import product
from math import erfc, fsum, isclose, isfinite, sqrt

from scipy.special import ndtri


def menu(data, g):
    """Map each (pairs, days, looks) to full reservation and path-weighted value."""
    result = {(0, 0, 0): (0, 0.)}
    capacity = data["capacity"][g]
    if capacity <= 0:
        return result
    delta = data["effect"][g]
    for looks in (1, 2):
        z = -float(ndtri(.05/(3*looks)))
        for n in range(20, 1+240//looks, 20):
            duration = (n+capacity-1)//capacity
            if looks*duration > 28:
                continue
            cost = n*data["unit_cost"][g]+duration*data["day_cost"][g]
            mu = delta*sqrt(n/2)/data["sd"][g]
            win = erfc((z-mu)/sqrt(2))/2
            lose = erfc((z+mu)/sqrt(2))/2
            between = 1-win-lose
            total = []
            # Enumerate all terminal paths; only a neutral first block can continue.
            terminal = [("up",), ("down",)]
            terminal += ([("middle",)] if looks == 1 else
                         [("middle", event) for event in ("up", "middle", "down")])
            for path in terminal:
                steps = len(path)
                probability = 1.
                for event in path[:steps]:
                    probability *= {"up": win, "middle": between, "down": lose}[event]
                market = (90-duration*steps)*data["traffic"][g] if path[steps-1] == "up" else 0
                total.append(probability * ((n*steps+market)*delta - steps*cost))
            result[n*looks, duration*looks, looks] = (cost*looks, fsum(total))
    return result


def inspect(data, record, budget=950):
    """Validate nominal OPTIMAL claims against a full independent grid, without the V1 solver."""
    def check(condition, name):
        if not condition:
            raise ValueError(name)
    groups = [menu(data, g) for g in range(3)]
    check(type(record["rows"]) is list and len(record["rows"]) == 3, "groups")
    rows = []
    for g, row in enumerate(record["rows"]):
        check(set(row) == {"segment", "pairs", "days", "looks"} and
              all(type(v) is int for v in row.values()) and row["segment"] == g, "row")
        key = (row["pairs"], row["days"], row["looks"])
        check(key in groups[g], "inadmissible")
        rows.append(groups[g][key])
    charge = sum(c for c, _ in rows)
    check(type(record["committed"]) is int and charge == record["committed"] <= budget, "cost")
    value = fsum(x for _, x in rows)
    def close(x, y):
        return type(x) in (int, float) and isfinite(x) and isclose(x, y, abs_tol=1e-7, rel_tol=1e-12)
    check(close(record["objective"], value), "objective")
    candidates = [fsum(x for _, x in triple) for triple in product(*(m.values() for m in groups))
                  if sum(c for c, _ in triple) <= budget]
    upper = max(candidates)
    if record["status"] == "OPTIMAL":
        check(close(record["bound"], upper) and close(record["gap"], 0.) and close(value, upper),
              "false optimum")
    else:
        check(record["status"] == "FEASIBLE" and record["bound"] is record["gap"] is None, "status")
    return dict(feasible=len(candidates), best=upper, shortfall=max(0., upper-value))

