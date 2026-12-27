"""A small ambiguity set can be checked via integral worker patterns."""

from __future__ import annotations


from itertools import product

from dispatch.opt_model import D

from .digital import complete


def _region(campaign, region, buckets):
    """Maximize retained appointments for fixed demand in one region."""
    need = tuple(len(ids) for ids in buckets)
    old = campaign.prior
    offers = campaign.data["offers"]
    agents = {a for k in range(3) for a in campaign.pools[region*3+k]}
    if sum(need) > 24 or len(agents) > 16:
        return None
    pref = {}
    for k, ids in enumerate(buckets):
        for j in ids:
            prior = old.get(offers[j]["client"])
            if prior and prior[0] == j:
                pref.setdefault((k, prior[1]), []).append(j)
    frontier = {(0, 0, 0): (0, None)}
    for a in sorted(agents):
        person = campaign.data["staff"][a]
        choices = [range(min(n, person["minutes"] // (12 + 4*k)) + 1)
                   if k in person["skills"] else range(1) for k, n in enumerate(need)]
        updated = {}
        for mix in product(*choices):
            if sum((12 + 4*k) * t for k, t in enumerate(mix)) > person["minutes"]:
                continue
            bonus = sum(min(t, len(pref.get((k, a), []))) for k, t in enumerate(mix))
            for taken, (saved, path) in frontier.items():
                total = taken[0] + mix[0], taken[1] + mix[1], taken[2] + mix[2]
                if total[0] > need[0] or total[1] > need[1] or total[2] > need[2]:
                    continue
                if total not in updated or saved + bonus > updated[total][0]:
                    updated[total] = (saved + bonus, (a, mix, path))
        frontier = updated
    if need not in frontier:
        return False
    match = {}
    spare = [[], [], []]
    _, path = frontier[need]
    while path is not None:
        a, mix, path = path
        for k, t in enumerate(mix):
            locked = pref.get((k, a), [])[:t]
            match.update((j, a) for j in locked)
            spare[k].extend([a] * (t - len(locked)))
    for k, ids in enumerate(buckets):
        for j in ids:
            if j not in match:
                match[j] = spare[k].pop()
    return match


def assign(campaign, offers):
    """Return False if impossible and None if beyond the exact DP size cap."""
    if len(offers) > campaign.limits[1]:
        return False
    by_region = {}
    cost = 0
    for j in offers:
        o = campaign.data["offers"][j]
        cost += o["reserve"]
        by_region.setdefault(o["region"], [[], [], []])[o["product"]].append(j)
    if cost > campaign.limits[0]:
        return False
    workers = {}
    for region, buckets in by_region.items():
        part = _region(campaign, region, buckets)
        if part is None or part is False:
            return part
        workers.update(part)
    return sorted([j, a] for j, a in workers.items())


def _menus(campaign, costs, threshold):
    remote = costs.maxima.copy()
    calls = {}
    for k, q in enumerate(campaign.choices):
        i = q.client
        loss = costs.maxima[i] - costs.margins[k]
        if q.channel:
            remote[i] = min(remote[i], loss)
        elif loss <= threshold:
            menu = calls.setdefault(i, {})
            menu[q.offer] = min(menu.get(q.offer, loss), loss)
    forced, ambiguous = [], []
    for i, offers in calls.items():
        if remote[i] <= threshold:
            offers[None] = remote[i]
        if len(offers) == 1:
            forced.append(next(iter(offers)))
        else:
            ambiguous.append(sorted(offers.items(), key=lambda row: row[1]))
    return forced, ambiguous


def inspect(campaign, costs, rows, calls, completed, trace):
    """Check a small set of possible calls, deferring hard instances to joint MIP."""
    score = campaign.score(rows)
    forced, ambiguous = _menus(campaign, costs, costs.bound - D * (score + 1))
    if len(ambiguous) > 5 or campaign.n > 1600:
        return None, False
    trace["ambiguous"] = len(ambiguous)
    trace["patterns"] = 0
    known = tuple(j for j, a in calls)
    best = None
    exhaustive = True
    for subset in product(*ambiguous):
        if sum(loss for _, loss in subset) > costs.bound - D * (score + 1):
            continue
        ids = sorted(forced + [j for j, _ in subset if j is not None])
        assigned = assign(campaign, ids)
        if assigned is None:
            return best, False
        if assigned is False:
            continue
        if completed and tuple(ids) == known and campaign.score(assigned) == campaign.score(calls):
            continue
        if trace["patterns"] >= 6:
            return best, False
        tr = {}
        newer = complete(campaign, costs, assigned, score, tr, budget=1024)
        trace["patterns"] += 1
        if newer is not None:
            best, score = newer, campaign.score(newer)
        exhaustive &= tr["exhausted"]
    return best, exhaustive
