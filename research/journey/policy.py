"""The policy receives only current states and a fixed response forecast."""
from math import prod
from typing import NamedTuple

import numpy as np

from .world import DURATION, Case

NAMES = ("none", "fifo", "rate", "rolling", "booked", "candidate", "timing_now", "timing_wait")
SCALE = 10**9


class Offer(NamedTuple):
    i: int
    j: int
    c: int
    period: int
    minutes: int
    value: int


def allowed(q, c, t):
    return (q.consent and q.recent < 2 and q.age+24*t <= 72 and
            (c == 1 or q.digital >= .25))


def gain(q, j, c, t):
    r = (.40+.25*q.digital)*q.p[j] if t else 0.
    conditional = (q.p[j]-r)/(1-r)
    increased = max(0., min(1., conditional+(1-conditional)*q.lift[t][c]))
    return (increased-conditional)*prod(q.p[j+1:])


def reservation(q, c):
    total, reach = 0., .92
    for j in range(q.stage, 4):
        early = (.40+.25*q.digital)*q.p[j]
        total += reach*(1-early)*gain(q, j, c, 1)
        reach *= early
    return total


def offers(cases: tuple[Case, ...], period=0, observations=None, used=(), reserve=False):
    result = []
    for q in sorted(cases, key=lambda x: x.id):
        j, permission = observations[q.id] if period else (q.stage, q.consent)
        if j == 4 or not permission or q.id in used:
            continue
        options = []
        for t in ((0, 1) if reserve else (period,)):
            for c in (0, 1):
                if not allowed(q, c, t):
                    continue
                book = reserve and t == 1
                duration = max(DURATION[c][j:]) if book else DURATION[c][j]
                raw = reservation(q, c) if book else gain(q, j, c, t)
                value = round(raw*SCALE)
                if value > 0:
                    options.append(Offer(q.id, j, c, t, duration, value))
        if options:
            result.append(options)
    return result


def optimize(groups, caps):
    """Two-resource multiple-choice DP, one group per case. Single-period uses a zero axis."""
    x, y = caps
    if type(x) is not int or type(y) is not int or not 0 <= x <= 300 or not 0 <= y <= 300:
        raise ValueError("invalid minute caps")
    best = np.zeros((x+1, y+1), dtype=np.int64)
    trace = np.zeros((len(groups), x+1, y+1), dtype=np.uint8)
    for r, group in enumerate(groups):
        new = best.copy()
        for idx, offer in enumerate(group, 1):
            a, b = (offer.minutes, 0) if not offer.period else (0, offer.minutes)
            if a > x or b > y:
                continue
            proposed = best[:x+1-a, :y+1-b] + offer.value
            view = new[a:, b:]
            trace[r, a:, b:][proposed > view] = idx
            np.maximum(view, proposed, out=view)
        best = new
    chosen = []
    for r in range(len(groups)-1, -1, -1):
        index = int(trace[r, x, y])
        if index:
            a = groups[r][index-1]
            chosen.append(a)
            if a.period:
                y -= a.minutes
            else:
                x -= a.minutes
    return chosen[::-1]


def greedy(groups, cases, cap, fifo=False):
    result = []
    if fifo:
        age = {q.id: q.age for q in cases}
        for group in sorted(groups, key=lambda g: (-age[g[0].i], g[0].i)):
            fits = [a for a in group if a.minutes <= cap]
            if fits:
                a = max(fits, key=lambda o: (o.value, -o.minutes, -o.c))
                cap -= a.minutes
                result.append(a)
    else:
        used = set()
        for a in sorted((a for g in groups for a in g),
                        key=lambda o: (-o.value/o.minutes, o.i, o.c)):
            if a.i not in used and a.minutes <= cap:
                used.add(a.i)
                cap -= a.minutes
                result.append(a)
    return result


def first(cases, caps):
    now = offers(cases)
    joint = optimize(offers(cases, reserve=True), caps)
    indexed = {q.id: q for q in cases}
    matched = [[a._replace(minutes=max(DURATION[a.c][a.j:])) for a in group
                if allowed(indexed[a.i], a.c, 1)] for group in now]
    timed = greedy(matched, cases, min(caps))
    # Only case and channel are materialized to pass between periods.
    def pairs(row):
        return {a.i: a.c for a in row}

    immediate = pairs([a for a in joint if not a.period])
    reserved = pairs([a for a in joint if a.period])
    return {
        "none": ({}, {}),
        "fifo": (pairs(greedy(now, cases, caps[0], True)), {}),
        "rate": (pairs(greedy(now, cases, caps[0])), {}),
        "rolling": (pairs(optimize(now, (caps[0], 0))), {}),
        "booked": (immediate.copy(), reserved.copy()),
        "candidate": (immediate, reserved),
        "timing_now": (pairs(timed), {}),
        "timing_wait": ({}, pairs(timed)),
    }


def second(name, cases, observations, used, reserved, cap):
    if name in ("none", "timing_now"):
        return {}
    groups = offers(cases, 1, observations, used)
    if name in ("booked", "timing_wait"):
        chosen = [a for g in groups for a in g if reserved.get(a.i) == a.c]
    elif name in ("fifo", "rate"):
        chosen = greedy(groups, cases, cap, name == "fifo")
    else:
        chosen = optimize(groups, (0, cap))
    return {a.i: a.c for a in chosen}
