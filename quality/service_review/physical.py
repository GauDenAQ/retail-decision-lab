"""Reconstruct feasible schedules attaining the two physical maxima, then rescore locked policies."""

from __future__ import annotations
import hashlib
import json
from copy import deepcopy
from math import ceil
import numpy as np
from .common import FIXED, METHODS, NOTICE, SCENES, inputs, locked, require, same


def signature(d, *, sorted_keys=True):
    raw = json.dumps(
        d, ensure_ascii=False, allow_nan=False, sort_keys=sorted_keys, separators=(",", ":")
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def optimum(initial, capacities, demand, budget):
    """Forward DP by most recent full visit. Return minimum loss and a concrete 0/full target matrix."""
    demand = np.asarray(demand, dtype=np.int64)
    n, h = demand.shape
    kmax = min(budget, h)
    # Branch 0 never refills. Branch t+1 last refilled before serving demand on day t.
    stock = np.zeros((h + 1, n), dtype=np.int64)
    stock[0] = initial
    served = np.full((h + 1, kmax + 1, n), -(10**12), dtype=np.int64)
    served[0] = 0
    history = []
    best = served[0]
    for t in range(h):
        stock[t + 1] = capacities
        served[t + 1, 1:] = best[:-1]
        flow = np.minimum(stock[: t + 2], demand[:, t])
        stock[: t + 2] -= flow
        lines = served[: t + 2]
        lines += flow[:, None, :]
        history.append(lines.argmax(axis=0))
        best = lines.max(axis=0)
    # Split the network's limit among machines. Each allocation is an allowance, not an obligation.
    previous = np.arange(budget + 1)[None, :] - np.arange(kmax + 1)[:, None]
    valid = previous >= 0
    previous = np.maximum(previous, 0)
    total = np.zeros(budget + 1, dtype=np.int64)
    takes = []
    for column in best.T:
        values = total[previous] + column[:, None]
        values[~valid] = -1
        takes.append(values.argmax(axis=0))
        total = values.max(axis=0)
    targets = np.zeros_like(demand)
    available = budget
    for i in reversed(range(n)):
        k = int(takes[i][available])
        available -= k
        stop = h
        while stop and k:
            index = int(history[stop - 1][k, i])
            if not index:
                break
            targets[i, index - 1] = capacities[i]
            stop, k = index - 1, k - 1
    require(np.count_nonzero(targets) <= budget, "witness budget")
    _, paid, _ = trace(initial, targets, demand)
    require(paid.sum() == total[-1], "witness lower and upper disagree")
    return int((demand - paid).sum()), targets


def trace(initial, targets, demand):
    supplied, served, delivered = (np.empty_like(demand) for _ in range(3))
    stock = np.array(initial, dtype=np.int64)
    for day in range(demand.shape[1]):
        delivered[:, day] = np.maximum(targets[:, day] - stock, 0)
        stock += delivered[:, day]
        supplied[:, day] = stock
        stock = np.maximum(stock - demand[:, day], 0)
        served[:, day] = supplied[:, day] - stock
    return supplied, served, delivered


def requests(data, rng):
    hist = np.asarray(data["history"])

    def mean(x):
        return np.where(x == -1, 0, x).sum(axis=1) / np.maximum((x != -1).sum(axis=1), 1)

    rate = (mean(hist) * 0.75 + mean(hist[:, -7:]) * 0.25)[:, None]
    effect = np.array([1, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74] * 2)
    effect[3] *= 1.45
    daily = rng.lognormal(-(0.19**2) / 2, 0.19, 14)
    machine = rng.lognormal(-(0.14**2) / 2, 0.14, (len(hist), 1))
    rate = rate * (effect / effect.mean()) * daily * machine
    base = deepcopy(rng).poisson(rate * 100 / 100)
    first = rng.poisson(rate * 40 / 100)
    change = first.copy()
    change[:, 7:] = rng.poisson(rate[:, 7:] * 160 / 100)
    return dict(shift=first, base=base, reversal=change)


def witness(data, actual, first, exported):
    cap = data["capacities"]
    require(data["visits"] == 604, "quota")
    free, _ = optimum(data["initial"], cap, actual, 604)
    start, sold, _ = trace(data["initial"], first, actual[:, :4])
    stock = start[:, 3] - sold[:, 3]
    lost = int(actual[:, :4].sum() - sold.sum())
    remaining = int(604 - np.count_nonzero(first))
    future, _ = optimum(stock, cap, actual[:, 4:], remaining)
    rebuilt = dict(
        remaining=remaining,
        demand=int(actual.sum()),
        min_lost_free=free,
        min_lost_fixed4=lost + future,
        locked4_lost=lost,
    )
    same({k: exported[k] for k in rebuilt}, rebuilt, "physical limits")


def targets(rows, cap):
    out = np.zeros((180, 14), dtype=np.int64)
    require(len(rows) <= 604, "budget")
    for line in rows:
        require(len(line) == 3 and all(type(a) is int for a in line), "row format")
        i, t, y = line
        require(
            0 <= i < 180 and 0 <= t < 14 and 1 <= y <= cap[i] and out[i, t] == 0, "invalid visit"
        )
        out[i, t] = y
    return out


def audit_schedule(data, raw, row, method, actual, totals):
    actions = raw["decisions"][method]
    same(signature(actions), row["decision_hash"], "decisions")
    grid = targets(actions, data["capacities"])
    available, paid, delivered = trace(data["initial"], grid, actual)
    end = available - paid
    need = actual.sum(axis=1)
    received = paid.sum(axis=1)
    active = need > 0
    total = int(need.sum())
    r = np.sort(received[active] / need[active])
    missing = actual - paid
    days = missing > 0
    units = int(missing.sum())
    weak = int(np.count_nonzero(10 * received < 9 * need))
    met = 50 * units <= total
    fee = 0 if method in FIXED else 300
    terminal = int(np.maximum(data["terminal"] - end[:, 13], 0).sum())
    direct = len(actions) * 25 + int(end.sum()) + fee
    operating = direct + 12 * units
    full = operating + 12 * terminal
    expected = dict(
        trips=len(actions),
        empty_trips=int(np.count_nonzero((grid > 0) & (delivered == 0))),
        demand_bundles=total,
        served_bundles=total - units,
        delivered_bundles=int(delivered.sum()),
        final_bundles=int(end[:, 13].sum()),
        shortage_bundles=units,
        idle_bundle_days=int(end.sum()),
        terminal_shortfall_bundles=terminal,
        machines_with_demand=len(r),
        below90=weak,
        low_and_met=met and 10 * weak > len(r),
        machines_short3=int(np.count_nonzero(days.sum(axis=1) >= 3)),
        worst_decile=float(r[: ceil(len(r) / 10)].mean()) if len(r) else None,
        worst_machine=float(r[0]) if len(r) else None,
        machine_days_short=int(days.sum()),
        zero_supply_days=int(np.count_nonzero(available == 0)),
        depleted_days=int(np.count_nonzero(end == 0)),
        direct_k=direct,
        operating_k=operating,
        full_k=full,
        score=float(fee - full),
    )
    same({k: row[k] for k in expected}, expected, method)
    same(raw["machine"][method]["short_days_mask"], (days @ (2 ** np.arange(14))).tolist(), "mask")
    same(raw["machine"][method]["demand"], need.tolist(), "per machine demand")
    same(raw["machine"][method]["served"], received.tolist(), "per machine served")
    if method == "premium" and row["scene"] == "shift" and row["seed"] == 2758185422088:
        same(
            (int(received[114]), int(need[114]), np.nonzero(days[114])[0].tolist()),
            (40, 51, [12]),
            "example 114",
        )
    previous = 0
    for t, u, mark in zip([0, 4, 7, 10], [4, 7, 10, 14], raw["updates"][method], strict=True):
        proposed = targets(mark["proposal"], data["capacities"])
        require(
            np.array_equal(proposed[:, t:u], grid[:, t:u]) and not np.any(proposed[:, :t]), "prefix"
        )
        remaining = int(604 - np.count_nonzero(grid[:, :t]))
        require(
            mark["day"] == t and mark["remaining"] == remaining >= len(mark["proposal"]),
            "quota update",
        )
        observed = (
            data["initial"]
            if not t
            else [available[:, previous:t].tolist(), paid[:, previous:t].tolist()]
        )
        same(mark["observed"], signature(observed), "observations")
        if t:
            same(row["factor" + str(t)], mark["factor"], "forecast factor")
        previous = t
    totals += np.vstack((days.sum(axis=0), missing.sum(axis=0), (grid > 0).sum(axis=0)))
    return grid


def run(*, full=False):
    # Reuse the locked generator and policy outputs only; do not use their
    # replay, service score, probability limits or physical bound as the oracle.
    from pilots.refill.spec import public
    from research.service_level.api import _build

    ids = locked()["evaluation"]
    rows, prefix, dates = inputs("evaluation", ids)
    totals = {(s, m): np.zeros((3, 14), dtype=np.int64) for s in SCENES for m in METHODS}
    sample = ids if full else [ids[0], 2758185422088]
    for idx, seed in enumerate(sample, 1):
        data, rng = public(seed)
        same(data["ids"], list(range(180)), "machine positions")
        demand = requests(data, rng)
        results = _build(seed, SCENES)
        first = None
        compiled = {}
        for scenario in SCENES:
            raw = results[scenario]
            cert = prefix[seed, scenario]
            same(signature(data, sorted_keys=False), cert["input_hash"], "source")
            same(signature(raw), cert["record_hash"], "record")
            for method in METHODS:
                slot = seed, scenario, method
                grid = audit_schedule(
                    data, raw, rows[slot], method, demand[scenario], totals[scenario, method]
                )
                compiled[scenario, method] = grid
                if method == "reference" and first is None:
                    first = grid[:, :4]
                if method == "reference" or method not in FIXED:
                    require(np.array_equal(first, grid[:, :4]), "opening four days")
            witness(data, demand[scenario], first, cert)
        for m in METHODS:
            require(
                np.array_equal(compiled["shift", m][:, :10], compiled["reversal", m][:, :10]),
                "plans see the reversal too early",
            )
        if idx % 10 == 0:
            print(f"{idx}/{len(sample)}", flush=True)
    if full:
        for (s, m, day), observed in dates.items():
            names = ("total_short_machines", "total_lost_bundles", "total_visits")
            same([observed[k] for k in names], totals[s, m][:, day].tolist(), "daily totals")
    locked()
    return dict(
        seeds=len(sample),
        schedules=len(sample) * 27,
        upper_bounds=len(sample) * 6,
        daily_tables_checked=full,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    print(NOTICE, flush=True)
    print(run(full=parser.parse_args().full))
