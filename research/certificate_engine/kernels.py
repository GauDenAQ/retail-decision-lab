"""Integer proof kernels. No optimizer or floating-point arithmetic here."""

from __future__ import annotations

from bisect import bisect_right
from itertools import product
from math import gcd, prod

from .limits import PACK_BITS, PRICES, SCALE, Stop
from .reduction import dot, need


def dynamic(m, meter, witness=False):
    """Exact multiple-choice DP indexed by actual active usages, not rounded buckets."""
    if len(m.caps) > 8 or sum((len(g) - 1).bit_length() for g in m.groups) > 8192:
        raise Stop("dp_width")
    zero = (0,) * len(m.caps)
    states = {zero: (m.constant, 0)}
    for menu in m.groups:
        fresh = {}
        width = len(menu)
        for digit, k in enumerate(menu):
            meter.spend(len(states))
            _, value, use = m.options[k]
            for key, (gain, code) in states.items():
                new = list(key)
                for h, amt in use:
                    new[h] += amt
                    if new[h] > m.caps[h]:
                        break
                else:
                    z = tuple(new)
                    old = fresh.get(z)
                    if old is None or old[0] < gain + value:
                        if old is None and len(fresh) >= meter.limits.dp_states:
                            meter.dp_peak = max(meter.dp_peak, len(fresh))
                            raise Stop("dp_states")
                        fresh[z] = gain + value, (code * width + digit if witness else 0)
        if not fresh:
            return None
        meter.dp_peak = max(meter.dp_peak, len(fresh))
        states = fresh
    score, code = max(states.values())
    columns = []
    if witness:
        for g in reversed(m.groups):
            code, index = divmod(code, len(g))
            columns.append(g[index])
    return score, columns


def halves(m, meter, witness=False):
    """Exact one-axis join with independent unrounded value and witness."""
    width = sum((len(g) - 1).bit_length() for g in m.groups)
    if len(m.caps) != 1 or width > 52:
        raise Stop("halves_width")
    if not meter.limits.half_states:
        raise Stop("half_states")
    capacity = m.caps[0]

    def expand(side):
        states = {0: (0, 0)}
        for menu in side:
            fresh = {}
            for digit, j in enumerate(menu):
                meter.spend(len(states))
                action = m.options[j]
                demand = action.use[0][1] if action.use else 0
                for k, (value, code) in states.items():
                    use = k + demand
                    if use > capacity:
                        continue
                    gain = value + action.value
                    old = fresh.get(use)
                    if old is None or gain > old[0]:
                        if old is None and len(fresh) >= meter.limits.half_states:
                            meter.half_peak = max(meter.half_peak, len(fresh))
                            raise Stop("half_states")
                        fresh[use] = (gain, code * len(menu) + digit if witness else 0)
            meter.half_peak = max(meter.half_peak, len(fresh))
            states = fresh
        return states

    a, b = m.groups[::2], m.groups[1::2]
    left, right = expand(a), expand(b)
    meter.spend(len(left) + len(right))
    keys = sorted(right)
    best = None
    for key in keys:
        if best is None or right[key][0] > best[0]:
            best = right[key]
        right[key] = best
    optimum = None
    for key, (value, lcode) in left.items():
        idx = bisect_right(keys, capacity - key) - 1
        if idx >= 0:
            gain, rcode = right[keys[idx]]
            score = value + gain + m.constant
            if optimum is None or score > optimum[0]:
                optimum = score, lcode, rcode
    if optimum is None:
        return None
    columns = []
    if witness:
        for menu_list, code in ((a, optimum[1]), (b, optimum[2])):
            for menu in reversed(menu_list):
                code, digit = divmod(code, len(menu))
                columns.append(menu[digit])
    return optimum[0], columns


def envelope(m, domains, prices):
    need(type(prices) is list and len(prices) == len(m.caps)
         and all(type(t) is int and 0 <= t <= PRICES for t in prices), "Invalid local price")
    total = SCALE * m.constant + sum(h * z for h, z in zip(m.caps, prices, strict=True))
    for g in domains:
        total += max(SCALE * m.options[k].value - dot(m.options[k].use, prices) for k in g)
    return total


def obstruction(m, domains, prices, raw, target, meter):
    """Can the projection *exclude* every assignment of integer score >= target?"""
    slack = raw - SCALE * target
    if slack < 0:
        return True
    axes = [j for j, q in enumerate(prices) if q > 0]
    if not axes or len(axes) > 32 or len(axes) * len(m.options) > 1_000_000:
        raise Stop("projection_width")
    meter.spend(sum(map(len, domains)))
    rem = [m.caps[j] for j in axes]
    units = [prices[j] for j in axes]
    live = []
    for g in domains:
        best = {}
        for k in g:
            action = m.options[k]
            resources = dict(action.use)
            use = tuple(resources.get(h, 0) for h in axes)
            value = action.value * SCALE - dot(action.use, prices)
            if use not in best or best[use] < value:
                best[use] = value
        peak = max(best.values())
        menu = sorted((peak - v, u) for u, v in best.items() if peak - v <= slack)
        if len(menu) == 1:
            rem = [x - v for x, v in zip(rem, menu[0][1], strict=True)]
        else:
            live.append(menu)
    if min(rem) < 0:
        return True
    live.sort(key=lambda g: g[1][0])
    return _cover(live, rem, units, slack, meter)


def _cover(live, rem, units, slack, meter):
    # Every real schedule uses a multiple of this divisor, and no more than
    # the sum of individual maxima. Charge unavoidable unused capacity now.
    maxima = [0] * len(rem)
    divisors = [0] * len(rem)
    for menu in live:
        for d in range(len(rem)):
            maxima[d] += max(v[d] for _, v in menu)
            for _, v in menu:
                divisors[d] = gcd(divisors[d], v[d])
    for d in range(len(rem)):
        step = divisors[d] or 1
        divisors[d] = step
        reach = min(rem[d], maxima[d]) // step
        slack -= (rem[d] - reach * step) * units[d]
        rem[d] = reach
        maxima[d] //= step
        units[d] *= step
    if slack < 0:
        return True
    if not live:
        return False
    # Treat the widest waste axis by a sorted prefix minimum, avoiding a
    # loop over every possible unused cent of a large budget.
    tol = [min(c, slack // q) for c, q in zip(rem, units, strict=True)]
    axes = sorted(range(len(rem)), key=lambda d: -tol[d])
    h = axes[0]
    steps, stride = [0] * len(rem), 1
    for d in axes:
        steps[d] = stride
        stride *= maxima[d] + 1
    if stride.bit_length() > PACK_BITS:
        raise Stop("pack")
    width = maxima[h] + 1
    other = axes[1:]
    scan = prod(tol[d] + 1 for d in other)
    if scan > 8192:
        raise Stop("waste")

    def half(menus):
        if not meter.limits.half_states:
            raise Stop("half_states")
        states = {0: 0}
        for menu in reversed(menus):
            fresh = {}
            for loss, use in menu:
                if loss > slack:
                    continue
                meter.spend(len(states))
                shift = sum(steps[d] * (use[d] // divisors[d]) for d in axes)
                for key, burn in states.items():
                    total = burn + loss
                    if total <= slack:
                        code = key + shift
                        value = fresh.get(code)
                        if value is None or value > total:
                            if value is None and len(fresh) >= meter.limits.half_states:
                                meter.half_peak = max(meter.half_peak, len(fresh))
                                raise Stop("half_states")
                            fresh[code] = total
            meter.half_peak = max(meter.half_peak, len(fresh))
            states = fresh
        return states

    left = half(live[::2])
    right = half(live[1::2])
    if len(left) > len(right):
        left, right = right, left
    meter.spend(len(right))
    keys = sorted(right)
    prefix = []
    prev = -1
    for key in keys:
        group, x = divmod(key, width)
        value = right[key] - units[h] * x
        prefix.append(value if group != prev else min(prefix[-1], value))
        prev = group
    # All digits of every full assignment are bounded by maxima. Equality
    # of packed sums therefore implies coordinate-by-coordinate equality.
    for waste in product(*(range(tol[d] + 1) for d in other)):
        budget = slack - sum(z * units[d] for d, z in zip(other, waste, strict=True))
        if budget < 0:
            continue
        want = sum(steps[d] * (rem[d] - z) for d, z in zip(other, waste, strict=True)) // width
        meter.spend(len(left))
        for code, burn in left.items():
            if burn > budget:
                continue
            group, x = divmod(code, width)
            capacity = rem[h] - x
            if capacity < 0 or want < group:
                continue
            match = want - group
            idx = bisect_right(keys, match * width + capacity) - 1
            if idx >= 0 and keys[idx] // width == match:
                if burn + units[h] * capacity + prefix[idx] <= budget:
                    return False
    return True
