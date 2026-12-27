"""RDL-39: public interface. Planning accepts no seed, future observations or scenario."""
from __future__ import annotations

from math import isfinite

import numpy as np
from threadpoolctl import threadpool_limits
from studies.capital import api as old

from .contract import CASES, N, NAMES, NOTICE, RULE, UNIT, VERSION, fingerprint, stamp
from .robust import Robust, TOL
from .verify import audit

__all__ = ["run", "audit"]


def plan(data):
    """Call the three frozen methods verbatim, plus a fixed 10% comparator and the new policy."""
    nominal, actions, states, _ = old.plan(data)
    ten = old.fixed(data, .10)
    robust = Robust(data)
    allocation = robust.solve()
    if not isfinite(allocation.value):
        raise ArithmeticError("invalid robust solution")
    choices = dict(baseline=actions["baseline"], reference=actions["reference"],
                   candidate=allocation.picks, scenario_v2=actions["candidate"],
                   fixed_10=[r["offer"] for r in ten["rows"]])
    statuses = dict(baseline=states["baseline"], reference=states["reference"],
                    candidate=allocation.status, scenario_v2=states["candidate"],
                    fixed_10=ten["status"])
    return nominal, robust, choices, statuses, allocation


def stressed(world, truth, scenario):
    """Scoring only. The hidden uniform is independent of observed attributes."""
    if scenario == "base":
        return truth
    hot = int(truth["u"][0] * 4)
    factor = np.where(world["region"] == hot, .45, .20)
    if scenario == "reversal":
        factor = -factor
    elif scenario != "shift":
        raise ValueError("scenario")
    return {**truth, "demand": truth["demand"] * (1. + factor)}


def distance(y, base, delta):
    """L1 distance to downward-closed regional envelope by fractional knapsack."""
    excess = np.maximum(0., y - base)
    remaining = 1.
    for r in np.argsort(-delta):
        if delta[r] <= 0. or remaining <= 0.:
            break
        used = min(remaining, excess[r]/delta[r])
        excess[r] -= used * delta[r]
        remaining -= used
    return max(0., float(excess.sum()))


def score(data, nominal, robust, js, status, truth):
    # Scoring uses the original model once, after the regional adjustment to hidden demand.
    row = old.evaluate(data, truth, "base", nominal, js, status)
    row["scenario_value_k"] = row.pop("plan_score_k")
    row["plan_value_k"] = row["plan_net_k"] - row["fee_k"]
    b = robust.common[:, js].sum(axis=1)
    d = robust.extra[:, js].sum(axis=1)
    vertices = b + np.diag(d)
    total = vertices.sum(axis=1)
    excess = np.maximum(total-data["capital_cap"],
                        np.maximum(vertices-data["region_cap"], 0.).sum(axis=1))
    y = np.zeros(4)
    for j in js:
        o = data["offers"][j]
        if o["action"] == "review":
            continue
        i = o["id"]
        amount = o["limit"] - data["profiles"][i]["old"]
        drawn = min(1., o["u"] * truth["demand"][i]) * o["q"] * amount
        y[o["region"]] += .12 * (.31 * amount + .69 * drawn)
    error = distance(y, b, d)
    if row["shortfall_k"] > float(excess.max()) + error + TOL:
        raise ArithmeticError("invalid misspecification bound")
    row.update(robust_total_k=float(total.max()), robust_peak_k=float(vertices.max()),
               worst_shortfall_k=float(excess.max()), distance_k=error,
               outside_count=int(error > TOL), region_peak_k=float(y.max()))
    return row


def assemble(seed, scenario, world, truth, data, packed):
    nominal, robust, choices, statuses, allocation = packed
    # A time-limited fallback can be inspected inside plan(), never submitted as evidence.
    for name in NAMES:
        if statuses[name] == "TIME_LIMIT_FEASIBLE":
            raise TimeoutError(f"{name}: TIME_LIMIT_FEASIBLE")
        if statuses[name] != "FEASIBLE":
            raise ValueError(f"{name}: invalid study status")
    if (allocation.status != statuses["candidate"] or allocation.prices is None
            or allocation.upper is None or not isfinite(allocation.upper)):
        raise ValueError("missing robust certificate")
    outcomes = stressed(world, truth, scenario)
    metrics = {}
    for name in NAMES:
        row = score(data, nominal, robust, choices[name], statuses[name], outcomes)
        ratio = {"reference": .95, "fixed_10": .90}.get(name, 1.)
        if (row["plan_capital_k"] > ratio*data["capital_cap"] + TOL or
                row["plan_region_max_k"] > ratio*data["region_cap"] + TOL or
                (name == "candidate" and row["worst_shortfall_k"] > TOL)):
            raise ArithmeticError("planning constraints")
        metrics[name] = row
    record = dict(version=VERSION, disclaimer=NOTICE, unit=UNIT, explanation=RULE,
                  n=N, seed=seed, scenario=scenario, decisions=choices, methods=metrics,
                  input_hash=fingerprint({**world, "old": world["limit"]}),
                  certificate=dict(prices=allocation.prices, upper_k=allocation.upper))
    record["checksum"] = stamp(record)
    return record


def run(seed: int, scenario: str) -> dict:
    if type(seed) is not int or seed < 0 or type(scenario) is not str or scenario not in CASES:
        raise ValueError("expected a nonnegative integer seed and base, shift or reversal")
    with threadpool_limits(limits=1):
        world, truth = old.make_world(N, seed)
        data = old.model.generate(world, {})
        packed = plan(data)
        return assemble(seed, scenario, world, truth, data, packed)
