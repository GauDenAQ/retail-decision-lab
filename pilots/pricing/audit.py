"""Independent replay. No import of the planner, the P02 market engine or their scoring code."""

from __future__ import annotations

from itertools import product
import math

import numpy as np

from projects.P02.market import COSTS, FEATURES, PRICES, SEASON, WAIVERS
from src.retail_lab.world import make_world
from .design import (BURDEN, EXPLANATION, METHODS, N, NOTICE, PLAN, PRECISION, SHOCKS, UNIT,
                     VERSION, WATCH_INCOME, digest, validate)


def _compare(actual, expected, path):
    if type(actual) is not type(expected):
        raise ValueError(path + ": type")
    if type(expected) is dict:
        if actual.keys() != expected.keys():
            raise ValueError(path + ": keys")
        for k, value in expected.items():
            _compare(actual[k], value, path + "/" + k)
    elif type(expected) is list:
        if len(actual) != len(expected):
            raise ValueError(path + ": size")
        for j, value in enumerate(expected):
            _compare(actual[j], value, path + "/" + str(j))
    elif type(expected) is float:
        if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-7):
            raise ValueError(path + ": amount")
    elif actual != expected:
        raise ValueError(path + ": mismatch")


# Index 36 is the missing optional plan. A different layout from the pricing engine.
_OPTIONS = [dict(tier=k+1, fee=float(f), waiver=float(b), benefit=u)
            for k in range(3) for f,b,u in product(PRICES[k], WAIVERS[k], (1,2))]
_GRID = np.array(list(product(range(12), range(12,24), (36,*range(24,36)))))
_ALLOWED = np.array([r["fee"] <= (25 if r["tier"]==1 else 65) and
                     r["waiver"] <= (15000 if r["tier"]==1 else 45000) for r in _OPTIONS])
_MASK = _ALLOWED[_GRID[:,0]] & _ALLOWED[_GRID[:,1]]


class Ledger:
    """Rebuild each alternative's absolute margin, including all three outside choices."""

    def __init__(self, x, state, future=None):
        self.x = x
        n = len(x["income"])
        k, a, d = x["segment"], x["activity"], x["digital"]
        mass = np.take(state.mass, k)
        self.mass = mass / mass.sum() * n
        beta = np.take(state.beta,k) * (.063-.017*k-.004*d)
        balance = state.balance*x["balance"]
        demand = np.full(n, state.demand, dtype=float)
        if future is not None:
            beta *= future[0]
            demand *= future[1]
            balance *= future[2]
        legacy = np.exp(.2+a-.2*d)
        separate = np.exp(.05+.5*d)
        self.out = np.stack([legacy, separate, np.ones(n)])
        self.z0 = legacy + separate + 1
        base = .0015*x["spend"]
        self.g0 = 12*((base+5)*legacy+(.8*base+1)*separate)
        self.old = float(np.sum(self.mass*self.g0/self.z0))

        use = state.usage * demand * (.08 + .42*a + .28*d)
        events = np.zeros(n)
        spend = np.zeros(n)
        for seasonal in SEASON:
            visits = np.minimum(1, seasonal*use)
            events += visits
            spend += x["spend"]*seasonal*visits
        log_appeal = .48*d+.30*a+.30*np.log1p(x["income"]/16000) + np.log(demand)
        self.w = np.zeros((37,n))
        self.g = np.zeros((37,n))
        self.fee = np.zeros((37,n))
        self.cost = np.zeros((37,n))
        self.lost = np.zeros((37,n), dtype=bool)
        for j, row in enumerate(_OPTIONS):
            t = row["tier"]-1
            b = row["benefit"]-1
            price = np.where(balance < row["waiver"], row["fee"], 0.)
            self.lost[j] = (x["balance"] >= row["waiver"]) & (price > 0)
            self.fee[j] = price*12
            self.cost[j] = COSTS[t]*(1+.50*b)*events
            value = log_appeal - .68*np.abs(k-t) + (.36+.29*t+.34*b)*events/6
            self.w[j] = np.exp(value - price*beta)
            annual = 12*(base+price-2-t) + .009*spend*(.05+.025*t+.025*b)
            self.g[j] = self.w[j]*(annual-self.cost[j])

    def all_amounts(self):
        """Independent exhaustive inequality check in 32-row blocks."""
        values = np.empty(len(_GRID))
        for start in range(0, len(values), 32):
            i, j, k = _GRID[start:start+32].T
            gross = self.g0 + self.g[i] + self.g[j] + self.g[k]
            total = self.z0 + self.w[i] + self.w[j] + self.w[k]
            cash = (gross/total*self.mass).sum(axis=1) - self.old
            values[start:start+len(i)] = cash - 10.2*len(self.mass)*np.where(k==36,2,3)
        return values

    def detail(self, index):
        ids = [j for j in _GRID[index] if j != 36]
        common = self.mass / (self.z0 + self.w[ids].sum(axis=0))
        gross = float(np.sum((self.g0+self.g[ids].sum(axis=0))*common))
        overhead = float(10.2*len(ids)*len(self.mass))
        outside = (self.out*common).sum(axis=1)
        uptake = self.w[ids]*common
        selected = uptake.sum(axis=0)
        paid = (self.fee[ids]*uptake).sum(axis=0)
        cost = float((self.cost[ids]*uptake).sum())
        lost = (self.lost[ids]*uptake).sum(axis=0)
        burden = (uptake*(self.fee[ids] > 12*BURDEN*self.x["income"])).sum(axis=0)
        tiers = [float(total) for total in uptake.sum(axis=1)] + [0.]
        out = dict(score=gross-self.old-overhead, violations=0,
                   new_customers=float(selected.sum()),
                   tier1=tiers[0], tier2=tiers[1], tier3=tiers[2],
                   legacy=float(outside[0]), unbundled=float(outside[1]), inactive=float(outside[2]),
                   waived=float(uptake[self.fee[ids]==0].sum()), lost_waiver=float(lost.sum()),
                   fees_k=float(paid.sum()), benefits_k=cost, overhead_k=overhead)
        for label, mask in (("watch",self.x["income"] < WATCH_INCOME),
                            ("other",self.x["income"] >= WATCH_INCOME)):
            size = float(self.mass[mask].sum())
            def total(vec):
                return float(vec[mask].sum())
            out[label+"_mass"] = size
            out[label+"_high_fee"] = total(burden)
            out[label+"_lost_waiver"] = total(lost)
            out[label+"_uptake_pct"] = 100*total(selected)/size if size else None
            out[label+"_high_fee_pct"] = 100*total(burden)/size if size else None
            out[label+"_fees_per_profile_k"] = total(paid)/size if size else None
        return out



def _replay(record):
    seed, scenario = record["seed"], record["scenario"]
    validate(seed, scenario)
    world, hidden = make_world(N, seed)
    x = {k:world[k] for k in FEATURES}
    public = dict(seed=seed, scenario=scenario, n=N, unit=UNIT, version=VERSION,
                  input_hash=digest(x), disclaimer=NOTICE, explanation=EXPLANATION)
    _compare({k:v for k,v in record.items() if k not in ("decisions","methods","certificate")},
             public,"metadata")
    indices = record["certificate"]["indices"]
    if type(indices) is not dict or set(indices) != set(METHODS):
        raise ValueError("bad policy set")
    menus = {}
    for name,i in indices.items():
        if type(i) is not int or i < 0 or i >= len(_GRID):
            raise ValueError("invalid menu number")
        menus[name] = [_OPTIONS[j] for j in _GRID[i] if j != 36]
    _compare(record["decisions"],menus,"decisions")
    if _GRID[indices["baseline"]].tolist() != [4,16,36] or not _MASK[indices["guard"]]:
        raise ValueError("fixed/access menu")

    # Every feasible rival is an inequality on the submitted decision.
    surface = np.stack([Ledger(x,w).all_amounts() for w in PLAN])
    bounds = np.amax(surface,axis=1)
    opportunity_loss = np.maximum.reduce(bounds[:,None]-surface)
    values = {k:surface[:,j].tolist() for k,j in indices.items()}
    proof = dict(grid_size=len(_GRID), guarded_count=int(_MASK.sum()),
                 ceilings=bounds.tolist(), indices=indices, values=values)
    _compare(record["certificate"], proof, "certificate")
    for key, raw in [("reference",surface[0]), ("candidate",-opportunity_loss),
                     ("guard",np.where(_MASK,-opportunity_loss,-np.inf)),
                     ("worst",np.minimum.reduce(surface))]:
        i = indices[key]
        rounded = np.round(raw,PRECISION)
        if (rounded > rounded[i]).any() or (rounded[:i] == rounded[i]).any():
            raise ValueError("dominated or late tie: "+key)

    z = hidden["rng"].standard_normal(N)
    ledger = Ledger(x, SHOCKS[scenario], (hidden["sensitivity"],hidden["demand"],
                                         np.exp(.18*z-.0162)))
    expected = {}
    for name,i in indices.items():
        out = ledger.detail(i)
        out.update(status="FIXED" if name == "baseline" else "OPTIMAL_GRID",
                   forecast=values[name][0], plan_floor=min(values[name]),
                   plan_regret=float(opportunity_loss[i]))
        expected[name] = out
    _compare(record["methods"],expected,"methods")


def audit(record: dict) -> list[str]:
    if type(record) is not dict:
        return ["record: type"]
    try:
        _replay(record)
    except (TypeError, ValueError, KeyError, IndexError, OverflowError, FloatingPointError) as exc:
        return [str(exc)]
    return []

