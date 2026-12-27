"""Exact projection of the strict target onto priced coordinates only."""

from itertools import product
from math import prod

from ..certificate import SCALE, upper
from ..oracle import need

PAGE = 450000


def project(m, domain, prices, target):
    """Return a certified upper bound for all schedules that could reach target.

    Ignoring a zero-price capacity enlarges the set of schedules. A menu assignment
    is eligible for joining only if its total foregone reduced gain fits in slack.
    """
    ceiling = upper(m, domain, prices)
    if ceiling < target:
        return dict(bound=ceiling, sizes=[0, 0], groups=0)
    indices = [i for i, q in enumerate(prices) if q > 0]
    need(indices and indices[0] == 0 and len(indices) <= 5, "Expected a priced budget")
    caps = tuple(m.capacity[i] for i in indices)
    units = tuple(prices[i] for i in indices)
    slack = sum(a * b for a, b in zip(units, caps, strict=True)) - SCALE * target
    menus = []
    for options in domain:
        best = {}
        for k in options:
            use = tuple(m.requirements[k][i] for i in indices)
            best[use] = max(best.get(use, m.reward[k]), m.reward[k])
        values = [
            (gain * SCALE - sum(a * b for a, b in zip(units, use, strict=True)), use, gain)
            for use, gain in best.items()
        ]
        top = max(v for v, _, _ in values)
        slack += top
        menus.append(sorted((top - v, use, gain) for v, use, gain in values))
    need(slack >= 0, "Negative slack")
    live = []
    for group in menus:
        kept = [(loss, use, gain) for loss, use, gain in group if loss <= slack]
        if len(kept) == 1:
            _, use, gain = kept[0]
            caps = tuple(c - v for c, v in zip(caps, use, strict=True))
        else:
            live.append(kept)
    if min(caps) < 0:
        return dict(bound=target - 1, sizes=[0, 0], groups=len(live))
    live.sort(key=lambda choices: choices[1][0])

    return obstruction(live, caps, units, slack, target, ceiling)


def obstruction(live, caps, units, slack, target, ceiling, max_size=PAGE):
    """Check all signatures against the threshold for up to five priced resources."""
    product_bounds = [
        sum(max(z[1][i] for z in options) for options in live) for i in range(len(caps))
    ]
    strides = [1]
    for maximum in product_bounds[:-1]:
        strides.append(strides[-1] * (maximum + 1))

    def pack(vec):
        return sum(w * x for w, x in zip(strides, vec, strict=True))

    def half(table):
        current = {0: 0}
        for choices in reversed(table):
            nxt = {}
            for loss, use, gain in choices:
                v = pack(use)
                ceiling = slack - loss
                for previous, cost in current.items():
                    if cost <= ceiling:
                        dest = previous + v
                        val = cost + loss
                        if dest not in nxt or val < nxt[dest]:
                            nxt[dest] = val
                            if len(nxt) > max_size:
                                raise OverflowError(f"{len(nxt)} reached memory ceiling")
            current = nxt
        return current

    tolerances = [min(c, slack // q) for c, q in zip(caps, units, strict=True)]

    need(prod(t + 1 for t in tolerances) <= 5000, "Too many waste vectors")
    left = half(live[::2])
    right = half(live[1::2])
    summary = dict(bound=target - 1, sizes=[len(left), len(right)], groups=len(live))
    if len(left) > len(right):
        left, right = right, left
    for waste in product(*(range(t + 1) for t in tolerances)):
        available = slack - sum(w * q for w, q in zip(waste, units, strict=True))
        if available < 0:
            continue
        if any(v - w > z for v, w, z in zip(caps, waste, product_bounds, strict=True)):
            continue
        want = pack(caps) - pack(waste)
        for position, burn in left.items():
            if burn <= available and right.get(want - position, slack + 1) <= available - burn:
                return dict(summary, bound=ceiling)
    return summary
