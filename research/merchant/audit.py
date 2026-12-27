"""Second implementation. No imports from allocator, books, run or optimizer code.

A direct chronological valuation reconstructs the decision inputs. A separate
finite-state verifier uses shifted capacity indices. Evaluation calculates levels
with and without the intervention first, then subtracts them.
"""

from __future__ import annotations

import math

import numpy as np

COSTS = np.array([0, 1, 2, 3, 2, 4, 6])
LENGTHS = np.array([0, 15, 30, 45, 15, 30, 45])
POLICIES = ("none", "uniform", "gross", "bank", "reference", "covered", "candidate", "greedy")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def match(plus, minus):
    """Count identical keys with multiplicity two only when both pairs are identical."""
    x, y = plus.transpose(2, 0, 1)
    r, s = minus.transpose(2, 0, 1)
    # With sorted slots, copies of an identical credit are taken from debit copies.
    same = (r//16)*(r == x) + (s//16)*(s == x)
    diff = (x//16)*((x == r) | (x == s)) + (y//16)*((y == r) | (y == s))
    return np.where(x == y, same, diff) * 50.


def _season(region, offset, n):
    cal = np.arange(offset, offset+n)
    cells = np.array([[1 + .16*math.sin(math.pi*(t+3*r)/15) +
                       .09*math.cos(2*math.pi*(t+r)/7) + .12*int(t%30 < 4)
                       for t in cal] for r in range(4)])
    return cells[region]


def valuations(x):
    # Independent bases for cash contribution per active season and one-day liquidity.
    windows = _season(x.region, -90, 91)*x.on
    cover = x.covered
    total = ((x.credit[:, :, 0]//16 + x.credit[:, :, 1]//16)*50.).sum(axis=1)
    joined = match(x.credit, x.debit)
    known = joined.sum(axis=1)
    scaled = np.clip(known / x.coverage, 0., total)
    visible = ((x.credit//16).sum(axis=2)*50*cover).sum(axis=1)

    def rates(inflow, cycle, mask=1):
        den = (windows[:,1:]*mask).sum(axis=1)
        pre = (windows[:,:-1]*mask).sum(axis=1)
        return (np.where(den > 0, inflow/np.where(den == 0, 1, den), 0),
                np.where(pre > 0, cycle/np.where(pre == 0, 1, pre), 0))

    flows = dict(gross=rates(total+x.internal.sum(axis=1), 0),
                 bank=rates(total, 0), reference=rates(total-known, known),
                 covered=rates(visible-known, known, cover), candidate=rates(total-scaled, scaled))
    d = _season(x.region, 1, 90)
    p0 = .07+.4*x.digital+.15*x.activity
    rates1 = (.17+.16*x.digital)[:,None]
    rates2 = (.19+.28*x.activity+.12*x.segment)[:,None]
    addon = np.arange(7)[None,:] > 3
    daily = np.where(addon, rates2, rates1) * LENGTHS/15
    step = (1-p0[:,None])*(-np.expm1(-daily))
    bottom = .22+.115*x.segment[:,None]+.07*addon
    carry = .66+.05*x.segment[:,None]
    closing, cash, costs = np.zeros((3, len(p0), 7))
    for t in range(1,91):
        decay = np.exp(np.minimum(0, LENGTHS-t)/18)
        amount = d[:, t-1, None] * step * (decay + bottom*(1-decay))
        closing = carry*closing + amount
        cash += amount*15/10000 + closing*4/36500
        if t < 90:
            costs += amount*4/36500
    return {k: cash*a[:,None] - costs*b[:,None] - COSTS*15 for k,(a,b) in flows.items()}


def feasible(choice, allowed, cap):
    require(type(choice) in (tuple, list) and len(choice) == len(allowed), "Wrong allocation size")
    require(all(type(a) is int and 0 <= a <= 6 for a in choice), "Unknown package")
    require(all(a == 0 or ok for a, ok in zip(choice, allowed)), "Consent or frequency violation")
    cost = int(COSTS[list(choice)].sum())
    require(cost <= cap, "Budget violation")
    return cost


def optimality(matrix, allowed, cap, choice):
    """Evaluate independent full Bellman inequalities at the submitted plan and its prefixes."""
    spent = feasible(choice, allowed, cap)
    b = np.arange(cap+1)
    index = b[None,:] - COSTS[:,None]
    valid = index >= 0
    index = np.maximum(0, index)
    values = np.zeros(cap+1)
    # Prefix at the capacity left after reserving the costs of all later choices.
    used = cap-spent
    actual = 0.
    for h in np.flatnonzero(allowed):
        scores = values[index] + matrix[h, :, None]
        scores[~valid] = -np.inf
        values = scores.max(axis=0)
        a = choice[h]
        used += COSTS[a]
        actual += float(matrix[h,a])
        require(abs(values[used]-actual) < 1e-6, "Suboptimal prefix")
        require(not (scores[:a,used] >= scores[a,used]-1e-9).any(), "Tie order")
    require(used == cap and abs(values[-1]-actual) < 1e-6, "Objective mismatch")
    return float(values[-1])


def verify_choices(x, choices):
    require(set(choices) == set(POLICIES), "Missing policy")
    allowed = x.consent & (x.recent <= 1)
    for row in choices.values():
        feasible(row, allowed, 192)
    require(not any(choices["none"]), "Invalid natural control")
    require(list(choices["uniform"]) == (allowed & (allowed.cumsum() <= 192)).astype(int).tolist(),
            "Invalid uniform policy")
    matrix = valuations(x)
    for name, m in matrix.items():
        optimality(m, allowed, 192, choices[name])
    ranked = sorted((-matrix["candidate"][i,a]/COSTS[a], i, a)
                    for i in np.flatnonzero(allowed) for a in range(1,7))
    picks, spare = [0]*len(allowed), 192
    for neg, i, a in ranked:
        if neg < -1e-9 and picks[i] == 0 and spare >= COSTS[a]:
            picks[i] = a
            spare -= COSTS[a]
    require(picks == list(choices["greedy"]), "Invalid ratio rule")
    return matrix


def _independent_tapes(tape, label):
    if label == "stable":
        sales, circular = tape.sales, tape.loop
    elif label == "cycling":
        sales = ((8*tape.sales + 250)//500)*50
        circular = ((17*tape.loop + 250)//500)*50
    elif label == "switch":
        sales, circular = tape.sales+tape.loop, np.zeros_like(tape.loop)
    else:
        raise ValueError("Scene")
    require(not circular[:, -1].any(), "Unclosed round trips")
    return sales, tape.internal, circular


def _levels(x, data, tape, label):
    sales, _, circular = data
    n = len(x.consent)
    p0 = (.07 + .15*x.activity + .4*x.digital)[:,None]
    kind = np.arange(7)[None, :] >= 4
    rate = np.where(kind, (.19+.28*x.activity+.12*x.segment)[:,None], (.17+.16*x.digital)[:,None])
    gains = (1-p0) * (-np.expm1(-LENGTHS*rate*tape.demand[:,None]/15))
    floor = .22 + .115*x.segment[:, None] + .07*kind
    if label == "cycling":
        floor *= .5
    tau = 9 if label == "cycling" else 18
    active = np.zeros((n, 7, 90), dtype=bool)
    closing = np.empty_like(active, dtype=float)
    last = np.zeros((n, 7))
    for offset in range(90):
        left = np.maximum(0, offset+1-LENGTHS)
        p = p0 + gains * (1 + (1-floor)*np.expm1(-left/tau))
        on = tape.propensity[:,offset,None] < p
        active[:, :, offset] = on
        last = last*(.66+.05*x.segment[:,None]) + sales[:,offset,None]*on
        closing[:, :, offset] = last-circular[:,offset,None]*on
    require(not (active[:, :1, :] & ~active).any(), "Activation monotonicity")
    value = ((active*sales[:,None,:]).sum(axis=2)*15/10000
             + closing.sum(axis=2)*4/36500 - COSTS*15)
    return active, closing, value-value[:, :1]


def _independent_score(data, active, closing, choice, best):
    sales, internal, circular = data
    j, a = np.arange(len(choice)), np.asarray(choice)
    picked = a != 0
    counter = active[:, 0, :]
    taken = active[j, a, :]
    after = LENGTHS[a][:,None] < np.arange(1,91)
    more = taken.astype(int) - counter.astype(int)
    income = more*sales
    withdrawn = circular * more
    returned = np.roll(withdrawn, 1, axis=1)
    received = income + internal*more + returned
    paid = internal*more + withdrawn
    balances = closing[j, a] - closing[:, 0]
    delta = np.diff(balances, axis=1, prepend=0.)
    released = received-paid-delta
    require(released.min() > -1e-6, "Negative daily spend")
    end = balances[:, -1]
    require(np.max(abs(end-income.sum(axis=1)+released.sum(axis=1))) < 1e-6,
            "External source not reconciled")
    profits = income*15/10000 + balances*4/36500
    positive = income > 0
    daily = {name: item.sum(axis=0).astype(float) for name, item in dict(
        sales=income, internal=internal*more, returns=returned, withdrawals=withdrawn, credits=received,
        debits=paid, released=released, balance=balances, sale_days=positive,
        sale_days_post=positive & after, gain=profits, post_gain=profits*after).items()}
    cost = int(15*COSTS[a].sum())
    total = received.sum(axis=1)
    other = total-income.sum(axis=1)
    true_days = ((taken*sales) > 0).sum(axis=1)
    old_days = ((counter*sales) > 0).sum(axis=1)
    verified = (true_days >= 3) & picked
    score = float(profits.sum() - cost)
    metrics = dict(
        score=score, spend=cost, selected=int(np.count_nonzero(picked)),
        misdirected=int(np.count_nonzero((total > 0) & (5*other >= 4*total))),
        no_extra=int(np.count_nonzero(picked & (total==0))),
        active=int(np.count_nonzero(true_days-old_days >= 3)),
        retained=int(np.count_nonzero(positive[:, -30:].sum(axis=1) >= 3)),
        observed=int(np.count_nonzero(verified)), natural=int(np.count_nonzero(picked & (old_days>=3))),
        newly_active=int(np.count_nonzero(verified & (old_days<3))),
        gross=float(received.sum()), sales=float(income.sum()), internal=float((internal*more).sum()),
        returned=float(returned.sum()), mean_balance=float(balances.sum()/90),
        final_balance=float(end.sum()), after_gain=float((profits*after).sum()),
        service_gain=float(income.sum()*15/10000), funding_gain=float(balances.sum()*4/36500),
        regret=best-score)
    require(best+1e-6 >= score, "Clairvoyant bound")
    return metrics, daily


def same(given, expected):
    require(set(given) == set(expected), "Wrong metric fields")
    for k, x in expected.items():
        v = given[k]
        if isinstance(x, np.ndarray):
            a = np.asarray(v)
            require(type(v) is list and all(type(t) in (int, float) for t in v)
                    and a.shape == x.shape and a.dtype.kind in "iuf"
                    and np.isfinite(a).all() and np.max(abs(a-x)) <= 1e-6, "Daily " + k)
        elif type(x) is int:
            require(type(v) is int and v == x, k)
        else:
            require(type(v) in (int, float) and math.isfinite(v) and abs(v-x) <= 1e-6, k)


def verify_scene(x, raw_tape, name, choices, ceiling, scores, daily):
    allowed = x.consent & (x.recent < 2)
    data = _independent_tapes(raw_tape, name)
    active, closing, true = _levels(x, data, raw_tape, name)
    best = optimality(true, allowed, 192, ceiling)
    require(set(scores) == set(daily) == {*POLICIES, "perfect"}, "Missing results")
    for method, choice in {**choices, "perfect": ceiling}.items():
        feasible(choice, allowed, 192)
        metrics, path = _independent_score(data, active, closing, choice, best)
        same(scores[method], metrics)
        same(daily[method], path)
