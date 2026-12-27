"""Ex post scoring in thousand VND. Return days and withdrawal days are distinct."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import COST, OPTIONS, UNIT_K
from .allocator import exact

DAY = np.arange(1, 91)
DAYS_ON = np.array([length for _, length in OPTIONS])


@dataclass(frozen=True)
class Outcomes:
    on: np.ndarray
    incremental: np.ndarray
    opportunity: np.ndarray
    profit: np.ndarray


def activation(x, tape, name):
    """Same potential activation rank for all arms and the natural control."""
    base = .07+.40*x.digital+.15*x.activity
    p = np.empty((len(base), 7, 90))
    p[:, 0, :] = base[:, None]
    for code, (kind, length) in enumerate(OPTIONS[1:], 1):
        r = .17 + .16*x.digital if kind == 1 else .19 + .28*x.activity + .12*x.segment
        boost = (1-base) * (1-np.exp(-tape.demand*r*length/15))
        floor = .22 + .115*x.segment + .07*(kind-1)
        tau = 18.
        if name == "cycling":
            floor = .5*floor
            tau = 9.
        tail = floor[:,None] + (1-floor[:,None])*np.exp(-np.maximum(DAY-length,0)/tau)
        p[:, code, :] = base[:, None] + boost[:,None]*tail
    return tape.propensity[:, None, :] < p


def counterfactuals(x, tape, name):
    on = activation(x, tape, name)
    incremental = on & ~on[:, :1, :]
    carry = (.66+.05*x.segment)[:, None]
    annuity = (1-carry**(91-DAY))/(1-carry)
    opportunity = .0015*tape.sales + .04/365*(tape.sales*annuity - tape.loop)
    profit = (incremental * opportunity[:, None, :]).sum(axis=2) - UNIT_K*np.asarray(COST)
    return Outcomes(on, incremental, opportunity, profit)


def daily_book(genuine, internal, loan, keep):
    """Opening sweep first, next-day return on the reserved funds, then new payments."""
    if (genuine.ndim != 2 or genuine.shape[1] == 0 or keep.shape != (len(genuine),)
            or any(a.dtype.kind not in "iuf" or not np.isfinite(a).all() for a in (genuine, internal, loan, keep))
            or genuine.shape != internal.shape or genuine.shape != loan.shape or
            (loan[:, -1] != 0).any() or np.any((keep < 0) | (keep >= 1))
            or (genuine < 0).any() or (internal < 0).any() or (loan < 0).any()):
        raise ValueError("Inconsistent account flows or uncovered last-day withdrawal")
    returning = np.column_stack((np.zeros(len(keep)), loan[:, :-1]))
    credit = genuine + internal + returning
    debit = internal + loan
    closing = np.empty_like(genuine, dtype=float)
    released = np.empty_like(genuine, dtype=float)
    balance = np.zeros(len(keep))
    for t in range(genuine.shape[1]):
        # Amount eligible for the next sweep excludes the reserved cycling float.
        released[:, t] = (balance + returning[:, t])*(1-keep)
        balance = balance + credit[:, t] - debit[:, t] - released[:, t]
        closing[:, t] = balance
    return dict(sales=genuine, internal=internal, returns=returning, withdrawals=loan, credits=credit,
                debits=debit, released=released, balance=closing)


def settle(x, tape, outcomes, choice, capacity):
    if (len(choice) != len(x.consent) or not all(type(a) is int and 0 <= a <= 6 for a in choice)
            or type(capacity) is not int or capacity < 0):
        raise ValueError("Invalid package or capacity")
    arms = np.asarray(choice)
    group = np.arange(len(arms))
    extra = outcomes.incremental[group, arms]
    selected = arms > 0
    cost = int(np.asarray(COST)[arms].sum())
    cutoff = DAYS_ON[arms]
    if (cost > capacity or (selected & (~x.consent | (x.recent >= 2))).any()):
        raise ValueError("Infeasible plan")
    sales = tape.sales * extra
    ledger = daily_book(sales, tape.internal*extra, tape.loop*extra, .66+.05*x.segment)
    late = DAY > cutoff[:, None]
    gain = ledger["balance"]*(.04/365) + sales*.0015
    daily = {key: arr.sum(axis=0).astype(float) for key, arr in ledger.items()}
    daily.update(sale_days=(sales > 0).sum(axis=0).astype(float),
                 sale_days_post=((sales > 0) & late).sum(axis=0).astype(float),
                 gain=gain.sum(axis=0), post_gain=(gain*late).sum(axis=0))
    net = float(gain.sum()) - cost*UNIT_K
    if abs(net - outcomes.profit[group, arms].sum()) > 1e-6:
        raise ArithmeticError("Daily ledger differs from discounted cash flows")
    total = ledger["credits"].sum(axis=1)
    looping = (total > 0) & (sales.sum(axis=1)*5 <= total)
    active = (sales > 0).sum(axis=1) >= 3
    retained = (sales[:, 60:] > 0).sum(axis=1) >= 3
    organic = outcomes.on[:, 0] & (tape.sales > 0)
    observed = outcomes.on[group, arms] & (tape.sales > 0)
    observed_active = selected & (observed.sum(axis=1) >= 3)
    organic_active = selected & (organic.sum(axis=1) >= 3)
    # Three incremental days is distinct from improving a binary activation indicator.
    metrics = dict(
        score=net, spend=int(cost*UNIT_K), selected=int(selected.sum()),
        misdirected=int(looping.sum()), no_extra=int((selected & (total == 0)).sum()),
        active=int(active.sum()), retained=int(retained.sum()), observed=int(observed_active.sum()),
        natural=int(organic_active.sum()), newly_active=int((observed_active & ~organic_active).sum()),
        gross=float(total.sum()), sales=float(sales.sum()), internal=float(daily["internal"].sum()),
        returned=float(daily["returns"].sum()), mean_balance=float(daily["balance"].mean()),
        final_balance=float(daily["balance"][-1]), after_gain=float(daily["post_gain"].sum()),
        service_gain=float(daily["sales"].sum()*.0015),
        funding_gain=float(daily["balance"].sum()*.04/365),
    )
    return metrics, daily


def score_options(x, tape, scene, choices, budget):
    model = counterfactuals(x, tape, scene)
    ceiling, best = exact(model.profit, x.consent & (x.recent < 2), budget)
    scores, daily = {}, {}
    for name, choice in {**choices, "perfect": ceiling}.items():
        scores[name], daily[name] = settle(x, tape, model, choice, budget)
        if scores[name]["score"] > best + 1e-6:
            raise ArithmeticError("Policy exceeded the perfect-information bound")
        scores[name]["regret"] = best - scores[name]["score"]
    return scores, daily, ceiling
