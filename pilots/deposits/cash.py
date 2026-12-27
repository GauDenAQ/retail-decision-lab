"""Settlement on held-out renewals. The observed panel is generated after planning."""

import math
import numpy as np
from scipy.special import ndtr

from . import population as p


def settle(q, f, decisions, curve, rho):
    """All methods receive the same path-wise counterfactual renewal indicator."""
    if not 0 <= rho < 1 or len(curve) != 3:
        raise ValueError("Invalid rate or dependence scenario")
    a = math.sqrt(rho) * f.common[:, None] + math.sqrt(1 - rho) * f.individual
    uniform = ndtr(np.concatenate((a, -a)))
    before = uniform < f.base
    # A sure renewal should also survive a rounded Gaussian CDF of exactly 1.
    before |= f.base == 1
    price = np.array(curve, dtype=float)
    if not np.isfinite(price).all():
        raise ValueError("Invalid spreads")
    cache = {}

    def block(g, t, bp):
        label = (g, t, bp)
        if label in cache:
            return cache[label]
        pick = np.flatnonzero(q.group == g)
        amount = q.cents[pick] / p.CENT
        balance = q.balance[pick] / p.CENT
        d = q.days[pick, t]
        anchor = f.base[pick]
        p1 = anchor - (1 - anchor) * np.expm1(-f.slope[pick] * p.FIT[t] * bp)
        prior = before[:, pick]
        accepted = (uniform[:, pick] < p1) | (p1 == 1)
        if np.any(prior & ~accepted):
            raise RuntimeError("Renewal must be monotone within each draw")
        induced = (accepted & ~prior).astype(float)
        internal = np.minimum(balance, p.TRANSFER * amount)
        # Integer currency units for all hard constraints.
        reserve = int(np.sum(q.cents[pick] * d)) * bp + len(pick) * p.CALL_CENTS * p.DEN
        interest = amount * d * bp / p.DEN
        data = dict(
            product=induced @ amount,
            transfer=induced @ internal,
            volume=induced @ ((amount - internal) * d / p.DEN),
            switch_cost=induced @ (internal * d * p.CHEAP_BP / p.DEN),
            bonus=accepted.astype(float) @ interest,
            organic=prior.astype(float) @ interest,
            contacts=len(pick),
            principal=int(q.cents[pick].sum()),
            reserve=reserve,
        )
        cache[label] = data
        return data

    return {
        name: _settle_one(q, decision, block, price, len(uniform))
        for name, decision in decisions.items()
    }


def _settle_one(q, decision, block, price, draws):
    product, transfer, bonus, organic, internal_fee = np.zeros((5, draws))
    volume = np.zeros((draws, 3))
    seen = set()
    used = [0, 0, 0, 0]
    calls = 0
    for row in decision["rows"]:
        g, b = row["group"], row["bp"]
        t = p.TERMS.index(row["months"])
        if g in seen or b not in p.BP:
            raise ValueError("Duplicate group or invalid premium")
        seen.add(g)
        x = block(g, t, b)
        if not x["contacts"]:
            raise ValueError("Empty group")
        product += x["product"]
        transfer += x["transfer"]
        bonus += x["bonus"]
        organic += x["organic"]
        volume[:, t] += x["volume"]
        internal_fee += x["switch_cost"]
        used[0] += x["reserve"]
        used[t + 1] += x["principal"] * 100
        calls += x["contacts"]
    if any(a > b for a, b in zip(used, q.limits)):
        raise ValueError("Exceeded hard limits")
    contact = calls * p.CALL_CENTS / p.CENT
    value = np.minimum(volume, q.quota) @ price
    idle = np.maximum(volume - q.quota, 0)
    idle_cost = idle.sum(axis=1) * p.IDLE_BP
    total = bonus + contact + idle_cost + internal_fee
    score = value - total
    exposure = used[0] / (p.CENT * p.DEN)
    if np.any(bonus + contact > exposure + 1e-7):
        raise RuntimeError("Interest reserve exhausted")

    def mean(x):
        return float(np.mean(x))

    return dict(
        score=mean(score),
        violations=0,
        value_k=mean(value),
        cost_k=mean(total),
        interest_k=mean(bonus),
        organic_interest_k=mean(organic),
        contact_k=contact,
        internal_cost_k=mean(internal_fee),
        surplus_cost_k=mean(idle_cost),
        reserved_k=exposure,
        product_k=mean(product),
        internal_k=mean(transfer),
        bank_k=mean(product - transfer),
        negative_paths=int((score < 0).sum()),
        surplus_paths=int(np.any(idle > 0, axis=1).sum()),
        p10_k=float(np.quantile(score, 0.1)),
        contacts=calls,
        groups=len(seen),
        nominal_or_robust_k=decision["objective"],
        bank_3m_days_k=mean(volume[:, 0]) * p.DEN,
        bank_6m_days_k=mean(volume[:, 1]) * p.DEN,
        bank_12m_days_k=mean(volume[:, 2]) * p.DEN,
    )
