"""Replay simulated shocks by region, using only the selected proposal columns."""

from __future__ import annotations

from itertools import combinations
from math import sqrt

import numpy as np

from .book import C, DEV, EL, EPS, N, PAIRS, R
from .gates import cutoff, require

CAL, DIAG = 1_024, 2_048


def sample(seed, study, role):
    require(type(seed) is int and seed in DEV, "development seed required")
    require((study, role) in ((100, 1), (100, 2), (106, 1), (106, 2), (106, 3)),
            "unknown noise source")
    m = CAL if role == 1 else 1 if (study, role) == (106, 2) else DIAG
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, study, role])))
    common, personal = rng.standard_normal(m), rng.standard_normal((m, N))
    pd = regional = None
    if role == 3:
        pd = rng.standard_normal((m, N))
        regional = rng.standard_normal((m, 4))
    position = rng.integers(0, 4, m) if study == 100 else None
    return common, personal, position, pd, regional


def exposures(book, menus, sample_data, *, scenario="envelope", correlated=False, scale=1., el=False):
    """Return separate ordinary / hot amounts, indexed by draw, menu and region."""
    z, personal, _, noise_pd, by_zone = sample_data
    shift = {"low": .095*z, "wide": .15*z, "envelope": np.where(z < 0, .095*z, .15*z)}[scenario]
    plain = np.zeros((len(z), len(menus), 4))
    high = np.zeros_like(plain)
    selected = np.array(sorted({j for picks in menus for j in picks if book.delta[j]}), dtype=int)
    for region in range(4):
        js = selected[book.zone[selected] == region]
        if not len(js):
            continue
        flags = np.zeros((len(menus), len(js)))
        columns = {j: i for i, j in enumerate(js)}
        for i, picks in enumerate(menus):
            flags[i, [columns[j] for j in picks if j in columns]] = 1.
        who = book.ident[js]
        ambient = personal[:, who]
        if correlated:
            ambient = sqrt(.75)*ambient + .5*by_zone[:, region, None]
        multiplier = np.exp(.27*ambient - .27**2/2 + shift[:, None]).clip(.3, 2.)
        if el:
            risk = np.exp(.35*noise_pd[:, who] - .35**2/2 + .5*shift[:, None]).clip(.3, 2.)
            price = np.minimum(1., risk*book.pd[js])*book.lgd[js]*book.delta[js]
        else:
            price = .12*book.delta[js]
        for target, factor in ((plain, 1.20), (high, 1.45)):
            utilization = np.minimum(1., factor*scale*multiplier*book.u[js])
            cost = price * (.31 + .69*utilization*book.q[js])
            target[:, :, region] = cost @ flags.T
    return plain, high


def worst(exposure, *, cap=C, region_cap=R, hot=1, position=None):
    """Enumerate hot subsets explicitly on the same draw, not as extra trials."""
    plain, high = exposure
    biggest = np.zeros(plain.shape[:2])
    worst_total = np.zeros_like(biggest)
    chosen = np.zeros_like(biggest)
    for group in combinations(range(4), hot):
        balances = plain.copy()
        balances[:, :, group] = high[:, :, group]
        total = balances.sum(axis=2)
        local = np.maximum(balances-region_cap, 0.).sum(axis=2)
        e = np.maximum(total - cap, local)
        np.maximum(biggest, e, out=biggest)
        np.maximum(worst_total, total, out=worst_total)
        if position is not None:
            require(hot == 1, "only one recorded position")
            mask = position == group[0]
            chosen[mask] = e[mask]
    return biggest, worst_total, chosen


def events(book, menus, noise, scenario="envelope"):
    q = exposures(book, menus, noise, scenario=scenario)
    return np.sum(worst(q)[0] > EPS, axis=0).tolist()


def tail(column):
    """Expected shortfall, with partial mass even at tied order statistics."""
    n = len(column)
    require(n > 0, "empty tail")
    num, rem = divmod(n, 20)
    vals = np.sort(column)[::-1]
    return float((20*sum(vals[:num]) + rem*vals[num]) / n)


def metrics(book, menus, noise):
    baseline = exposures(book, menus, noise)
    gap, total, _ = worst(baseline)
    regional = (baseline[1] > R+EPS).sum(axis=0).tolist()
    el = worst(exposures(book, menus, noise, el=True))[1]
    double = worst(baseline, hot=2)[0]
    regional_factor = worst(exposures(book, menus, noise, correlated=True))[0]
    tighter = worst(baseline, cap=C*.95, region_cap=R*.95)[0]
    more = worst(exposures(book, menus, noise, scale=1.1))[0]
    union = (gap > EPS).sum(axis=0).tolist()
    out = []
    for j, count in enumerate(union):
        def exceeded(matrix, threshold=0.):
            return int(np.count_nonzero(matrix[:, j] > threshold + EPS))
        row = dict(union=count, total=exceeded(total, C), regions=regional[j],
                   shortfall_k=float(gap[:, j].mean()), es95_k=tail(gap[:, j]),
                   slack_k=float(np.maximum(C-total[:, j], 0.).mean()), el_over=exceeded(el, EL),
                   double_hot=exceeded(double), correlated=exceeded(regional_factor),
                   lower_caps=exceeded(tighter), more_use=exceeded(more))
        require(max(row["regions"] + [row["total"]]) <= count, "inconsistent union")
        require(min(row["double_hot"], row["lower_caps"], row["more_use"]) >= count,
                "monotone stress decreased")
        out.append(row)
    return out


def choose(plans, counts, alpha=.05):
    """All counts are recomputed, even after the mandatory first rejection."""
    require(len(plans) == len(counts) == 43, "grid length")
    require(all(type(x) is int and 0 <= x <= CAL for x in counts), "calibration count")
    require(counts[0] == 0, "saturation breach")
    limit = cutoff(CAL, alpha)
    traces, decisions = {}, {}
    for method, first in zip(PAIRS, (1, 22)):
        values = counts[first:first+21]
        k = next((i for i, v in enumerate(values) if v > limit), 21)
        target = max([*plans[first:first+k], plans[0]], key=lambda row: row["plan_value_k"])
        traces[method] = dict(selected=target["key"], cutoff=limit, passed=k, counts=values[:k+1])
        decisions[method] = target["picks"]
    return traces, decisions


def all_levels(book, plans, seed):
    counts = events(book, [x["picks"] for x in plans], sample(seed, 106, 1))
    traces, decisions = {}, {"keep": [], "saturation": plans[0]["picks"]}
    for level in (2, 3, 4, 5):
        traces[f"0{level}"], picks = choose(plans, counts, level/100)
        for name, menu in picks.items():
            decisions[name if level == 5 else f"{name}_0{level}"] = menu
    return traces, decisions
