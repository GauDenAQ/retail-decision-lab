"""Scoring only, after all method choices have been committed."""
from itertools import combinations
from math import fsum

import numpy as np

from studies.capital.api import model
from . import C, R, EL, EPS, AUX, ARMS, SCENES, require


def gaps(cold, hot, cap=C, local=R):
    total = cold.sum(axis=1, keepdims=True) + (hot-cold)
    excess = np.maximum(cold-local, 0.)
    regional = excess.sum(axis=1, keepdims=True)-excess+np.maximum(hot-local, 0.)
    return np.maximum(total-cap, regional).max(axis=1), total.max(axis=1)


def economic(data, picks, truth, hot, region):
    chosen = [data["offers"][j] for j in picks]
    planned = fsum(o["capital"] for o in chosen)
    el = fsum(o["loss"] for o in chosen)
    fee = .02*(C-planned)
    groups = [[o for o in chosen if o["region"] == r and o["action"] != "review"]
              for r in range(4)]
    decision = dict(rows=[dict(id=o["id"], offer=j) for j, o in zip(picks, chosen)])
    result = {}
    for sc, sign in zip(SCENES, (0, 1, -1)):
        demand = truth["demand"] * (1 + sign*np.where(region == hot, .45, .20))
        metrics = model.evaluate(data, decision, dict(truth, demand=demand), {})
        def capital(o):
            i = o["id"]
            delta = o["limit"] - data["profiles"][i]["old"]
            return .12*delta*(.31 + .69*o["q"]*min(1., o["u"]*demand[i]))
        y = [fsum(capital(o) for o in g) for g in groups]
        overall = float(metrics["realized_capital"])
        require(abs(fsum(y)-overall) <= EPS, "regional capital reconciliation")
        loss = max(overall-C, fsum(max(0., v-R) for v in y))
        result[sc] = dict(score=float(metrics["kpi"])-fee-loss, net_k=float(metrics["kpi"]), fee_k=fee,
                          shortfall_k=loss, capital_k=overall, el_k=float(metrics["realized_loss"]),
                          plan_capital_k=planned, plan_el_k=el, reviews_count=metrics["reviews"],
                          increases_count=metrics["increases"], regions_k=y)
    return result


class Exposure:
    def __init__(self, data, picks):
        rows = [data["offers"][j] for j in picks if data["offers"][j]["action"] != "review"]
        self.ids = np.array([o["id"] for o in rows], dtype=int)
        self.du = np.array([o["limit"]-data["profiles"][o["id"]]["old"] for o in rows])
        self.u = np.array([o["u"] for o in rows])
        self.q = np.array([o["q"] for o in rows])
        self.pd = np.array([o["pd"] for o in rows])
        self.lgd = np.array([o["lgd"] for o in rows])
        self.mask = np.array([o["region"] for o in rows])[:, None] == np.arange(4)

    def levels(self, w, default=None, use=1.):
        # One row per joint draw. Regional contractions use the same masks for both states.
        prob = w[:, self.ids]*self.u*use
        d = np.minimum(1., default[:, self.ids]*self.pd)*self.lgd if default is not None else None
        cap, loss = [], []
        for f in (1.20, 1.45):
            ead = self.du*(.31 + .69*self.q*np.minimum(1., prob*f))
            cap.append(.12*(ead @ self.mask))
            if d is not None:
                loss.append((ead*d) @ self.mask)
        return (*cap, *loss)

    def diagnostic(self, draws):
        a, b, low_el, high_el = self.levels(draws.demand, draws.default)
        shortage, total = gaps(a, b)
        exceeds = lambda values: int(np.count_nonzero(values > EPS))
        el = low_el.sum(axis=1)+(high_el-low_el).max(axis=1)
        pair = np.zeros(AUX)
        for left, right in combinations(range(4), 2):
            both = a.copy()
            both[:, [left, right]] = b[:, [left, right]]
            pair = np.maximum(pair, np.maximum(both.sum(axis=1)-C,
                                               np.maximum(both-R, 0.).sum(axis=1)))
        worst = np.sort(shortage)[::-1]
        return dict(union=exceeds(shortage), total=exceeds(total-C),
                    regions=[exceeds(col-R) for col in b.T],
                    shortfall_k=float(shortage.mean()), es95_k=float((worst[:102].sum()
                    + .4*worst[102])/102.4), slack_k=float(np.maximum(C-total, 0.).mean()),
                    el_over=exceeds(el-EL), double_hot=exceeds(pair),
                    correlated=exceeds(gaps(*self.levels(draws.correlated))[0]),
                    lower_caps=exceeds(gaps(a, b, .95*C, .95*R)[0]),
                    more_use=exceeds(gaps(*self.levels(draws.demand, use=1.10))[0]))


def score(data, selected, event, diagnostic, economy):
    hot, primary, wide = economy
    regions = np.array([p["region"] for p in data["profiles"]])
    results, cache = {}, {}
    for name in ARMS:
        js = selected[name]
        key = tuple(js)
        if key not in cache:
            exposure = Exposure(data, js)
            hit = gaps(*exposure.levels(event.demand))[0][0] > EPS
            cache[key] = dict(event=int(hit), diagnostic=exposure.diagnostic(diagnostic),
                              worlds=economic(data, js, primary, hot, regions),
                              wide=economic(data, js, wide, hot, regions))
        results[name] = cache[key]
    return results
