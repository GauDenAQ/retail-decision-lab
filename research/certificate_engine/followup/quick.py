"""Post-hoc price-first route. A different integer DP checks every screen success."""

from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict

from dispatch.opt_model import Campaign, Prices
from research.scheduling.certificate import verify as first_opinion

from ..limits import DEFAULT, Limits
from ..reduction import need
from ..solver import prove as ordinary_prove
from ..verify import assemble, canonical, normalize, verify as ordinary_verify, _json

PAGE = 16_384


def _join(menus, caps, prices, gap):
    """Minimum reduced loss per exact signature, then a prefix minimum by spend."""
    need(len(menus) <= 400, "Too many screened menus")
    menus.sort(key=lambda group: -group[1][0])

    def expand(side):
        states = {(0, 0, 0, 0): 0}
        for group in side:
            fresh = {}
            for burn, use in group:
                for key, cost in states.items():
                    loss = cost + burn
                    if loss > gap:
                        continue
                    added = tuple(key[i] + use[i] for i in range(4))
                    if any(added[i] > caps[i] for i in range(4)):
                        continue
                    if added not in fresh or fresh[added] > loss:
                        need(added in fresh or len(fresh) < PAGE, "Too many signature states")
                        fresh[added] = loss
            states = fresh
        return states

    left, right = expand(menus[::2]), expand(menus[1::2])
    by_channel = defaultdict(list)
    for (b, *suffix), cost in right.items():
        by_channel[tuple(suffix)].append((b, cost - b * prices[0]))
    index = {}
    for suffix, data in by_channel.items():
        amounts, low = [], []
        for amount, value in sorted(data):
            amounts.append(amount)
            low.append(min(low[-1], value) if low else value)
        index[suffix] = amounts, low
    probes = 0
    for (spend, *suffix), burn in left.items():
        remaining = caps[0] - spend
        for right_use, (amounts, low) in index.items():
            probes += 1
            need(probes <= PAGE * 25, "Too many lookup pairs")
            excess = [caps[k + 1] - suffix[k] - right_use[k] for k in range(3)]
            if min(excess) < 0:
                continue
            i = bisect_right(amounts, remaining) - 1
            if i < 0:
                continue
            waste = remaining * prices[0] + sum(excess[k] * prices[k + 1] for k in range(3))
            if burn + waste + low[i] <= gap:
                return False
    return True


def obstruction(p, initial):
    """Independent of the screening implementation, its state counts and labels."""
    if initial["ceiling"] == initial["score"]:
        return True
    hint = initial["proof"]
    q = [hint["budget"], *hint["capacity"], *hint["staff"]]
    campaign = Campaign(p)
    paid = Prices(campaign, q)
    need(paid.ceiling == initial["ceiling"], "Price recomputation failed")
    gap = paid.bound - (initial["score"] + 1) * 10**6
    caps = campaign.limits[:4]
    by_offer = {}
    for choice, margin in zip(campaign.choices, paid.margins, strict=True):
        if margin + q[0] * choice.reserve + q[1 + choice.channel] > 0:
            by_offer[choice.offer] = max(by_offer.get(choice.offer, margin), margin)
    groups = {}
    for j, margin in by_offer.items():
        offer = p["offers"][j]
        i, c = offer["client"], offer["channel"]
        use = (offer["reserve"], int(c == 0), int(c == 1), int(c == 2))
        groups.setdefault(i, [(paid.maxima[i], (0, 0, 0, 0))]).append((paid.maxima[i] - margin, use))
    menus = []
    for group in groups.values():
        survivors = sorted(opt for opt in group if opt[0] <= gap)
        if len(survivors) == 1:
            caps = [c - v for c, v in zip(caps, survivors[0][1], strict=True)]
        else:
            menus.append(survivors)
    return min(caps) < 0 or _join(menus, caps, q, gap)


def prove(problem, schedule, *, limits=DEFAULT, stats=None):
    """Propose a claim only. The user must verify it, as the CLI does."""
    if type(limits) is not Limits:
        raise ValueError("Expected Limits")
    limits.validate()
    if stats is not None and (type(stats) is not dict or stats):
        raise ValueError("Expected empty telemetry")
    initial = normalize(problem, schedule)
    quick = first_opinion(problem, initial, limit=PAGE)
    if stats is not None:
        stats.update(screen=quick["leaves"][0]["reason"], states=quick["states"])
    if quick["proved"]:
        return assemble(problem, schedule, initial, None, dict(method="screen"), initial["score"])
    trace = {}
    result = ordinary_prove(problem, schedule, limits=limits, stats=trace)
    if stats is not None:
        stats["engine"] = trace
    return result


def verify(problem, schedule, record):
    """Check the raw price obstruction without calling first_opinion."""
    if (type(record) is not dict or type(record.get("proof")) is not dict
            or record["proof"].get("method") != "screen"):
        return ordinary_verify(problem, schedule, record)
    _json(record)
    initial = normalize(problem, schedule)
    expect = assemble(problem, schedule, initial, None, dict(method="screen"), initial["score"])
    need(canonical(record) == canonical(expect), "Invalid price-first record")
    need(obstruction(problem, initial), "Unproved workforce relaxation")
    return expect["summary"]
