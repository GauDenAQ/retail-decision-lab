"""Public ledger -> two ordered ladders and the historical comparison policies."""
import math

import numpy as np

from pilots.reserves import api as history
from pilots.reserves.robust import Robust
from research.reserve_design.design import expected_use
from . import C, R, EL, REVIEWS, EPS, HISTORY, require

KEYS = ("saturation", *(f"b={(36-i)/200:.3f}" for i in range(21)),
        *(f"d={(30-i)/100:.2f}" for i in range(21)))
RHS = np.array([C]*4 + [R]*4 + [C] + [R]*4 + [EL, REVIEWS])


def check_picks(data, picks):
    offers = data["offers"]
    require(type(picks) is list and all(type(j) is int and 0 <= j < len(offers) for j in picks)
            and picks == sorted(picks), "invalid order or index")
    chosen = [offers[j] for j in picks]
    require(len({o["id"] for o in chosen}) == len(chosen), "duplicate profile")
    capital = math.fsum(o["capital"] for o in chosen)
    require(capital <= C + EPS and math.fsum(o["loss"] for o in chosen) <= EL + EPS
            and sum(o["action"] == "review" for o in chosen) <= REVIEWS
            and all(math.fsum(o["capital"] for o in chosen if o["region"] == r) <= R + EPS
                    for r in range(4)), "nominal capacity")
    return math.fsum(o["net"] for o in chosen) - .02*(C-capital)


class Resources:
    def __init__(self, data):
        require(tuple(data[k] for k in ("capital_cap", "region_cap", "loss_cap", "reviews"))
                == (C, R, EL, REVIEWS), "unexpected configuration")
        self.data = data
        offers = data["offers"]
        self.ids = np.array([o["id"] for o in offers])
        self.mask = np.arange(4)[:, None] == np.array([o["region"] for o in offers])
        self.u = np.array([o.get("u", 0.) for o in offers])
        self.q = np.array([o.get("q", 0.) for o in offers])
        k = np.array([o["capital"] for o in offers])
        self.gain = np.array([o["net"] for o in offers]) + .02*k
        self.scale = k / (.31 + .69*self.q*self.u)
        self.nominal = self.mask*k
        self.fixed = np.vstack([k, self.nominal, [o["loss"] for o in offers],
                                [o["action"] == "review" for o in offers]])

    def capital(self, u):
        return self.mask*(self.scale*(.31 + .69*self.q*u))

    def matrix(self, key):
        if key == "saturation":
            low = high = self.capital(1.)
        elif key.startswith("b="):
            low = high = self.nominal/(1-float(key[2:]))
        else:
            low, high = (self.capital(expected_use(self.u*f, float(key[2:]))) for f in (1.20, 1.45))
        return np.vstack([low.sum(axis=0) + high - low, high, self.fixed])

    def check(self, item, key, matrix=None):
        require(set(item) == {"key", "picks", "plan_value_k", "prices", "upper_k", "status"}
                and item["status"] == "FEASIBLE" and item["key"] == key, "planner status or order")
        picks = item["picks"]
        value = check_picks(self.data, picks)
        require(type(item["prices"]) is list and len(item["prices"]) == 15
                and all(type(v) in (int, float) and math.isfinite(v)
                        for v in [item["upper_k"], item["plan_value_k"], *item["prices"]])
                and min(item["prices"]) >= 0, "missing price or bound")
        a = self.matrix(key) if matrix is None else matrix
        require((a[:, picks].sum(axis=1) <= RHS + EPS).all(), "violated design constraint")
        prices = np.array(item["prices"])
        rents = np.zeros(len(self.data["profiles"]))
        np.maximum.at(rents, self.ids, self.gain - prices @ a)
        bound = prices @ RHS + rents.sum() - .02*C
        require(abs(value - item["plan_value_k"]) <= EPS, "value differs from picks")
        require(abs(bound - item["upper_k"]) <= EPS and value <= bound + EPS, "dual mismatch")
        return value


def solve(data):
    resources = Resources(data)
    planner = Robust(data)
    plans = []
    for key in KEYS:
        planner.A = resources.matrix(key)
        planner.b = RHS.copy()
        planner.density = planner.gain / np.maximum(1., planner.A.max(axis=0))
        result = planner.solve(seconds=4.)
        row = dict(key=key, picks=sorted(result.picks), prices=result.prices, upper_k=result.upper,
                   plan_value_k=result.value, status=result.status)
        row["plan_value_k"] = resources.check(row, key, planner.A)
        plans.append(row)
    _, _, previous, status, certificate = history.plan(data)
    require(set(previous) == set(status) == set(HISTORY) and set(status.values()) == {"FEASIBLE"}
            and certificate.prices is not None and certificate.upper is not None
            and math.isfinite(certificate.upper), "historical solver")
    previous = {k: sorted(v) for k, v in previous.items()}
    for picks in previous.values():
        check_picks(data, picks)
    require(check_picks(data, previous["candidate"]) <= certificate.upper + EPS, "legacy bound")
    return plans, previous
