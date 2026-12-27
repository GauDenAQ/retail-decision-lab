"""Primal improvement by component separation and exact finite-state optimization."""

from __future__ import annotations

from collections import defaultdict
from typing import NamedTuple

from dispatch.opt_model import Campaign, D, Prices


class Action(NamedTuple):
    use: tuple
    gain: int
    row: tuple | None


class Bundle(NamedTuple):
    # For grouped binary menus, q chooses the first q second alternatives.
    clients: list
    alternatives: list
    resources: tuple

    def restore(self, index):
        if len(self.clients) == 1:
            item = self.clients[0][index]
            if item.row is not None:
                yield list(item.row)
        else:
            for pos, pair in enumerate(self.clients):
                item = pair[int(pos < index)]
                if item.row is not None:
                    yield list(item.row)


def _candidates(problem, base, meter):
    c = Campaign(problem)
    root = base["proof"]
    prices = Prices(c, [root["budget"], *root["capacity"], *root["staff"]])
    if prices.ceiling != base["ceiling"]:
        raise ValueError("Price and plan disagree")
    margin = prices.bound - (base["score"] + 1) * D
    menus = [[] for _ in range(c.n)]
    for i, amount in enumerate(prices.maxima):
        if amount <= margin:
            menus[i].append(Action((), 0, None))
    for k, (offer, value) in enumerate(zip(c.choices, prices.margins)):
        if not k % 1024:
            meter.tick()
        available = margin - prices.maxima[offer.client] + value
        if available < 0:
            continue
        workers = (offer.direct,) if offer.pool is None else c.pools[offer.pool]
        for worker in workers:
            if offer.pool is not None:
                # Campaign also emits an explicit retention bonus on the same worker.
                if prices.staff_loss(offer.pool, worker) > available:
                    continue
                if c.prior.get(offer.client) == (offer.offer, worker) and problem["penalties"][2]:
                    continue
            meter.allow("actions")
            usage = [(offer.channel + 1, 1)]
            if offer.reserve:
                usage.insert(0, (0, offer.reserve))
            if worker is not None:
                usage.append((4 + worker, offer.minutes))
            menus[offer.client].append(Action(tuple(usage), offer.reward, (offer.offer, worker)))
    if any(not menu for menu in menus):
        return None
    return menus, c.base, c.limits, prices.units


def _project(menus, constant, capacity, units, meter):
    """Subtract compulsory use and remove every provably redundant dimension."""
    floor = []
    upper = [0] * len(capacity)
    left = capacity.copy()
    for i, options in enumerate(menus):
        if not i % 1024:
            meter.tick()
        low = dict(options[0].use)
        high = {}
        for action in options:
            if low:
                demand = dict(action.use)
                low = {k: min(v, demand[k]) for k, v in low.items() if k in demand}
            for k, v in action.use:
                high[k] = max(high.get(k, 0), v)
        floor.append(low)
        for k, v in low.items():
            left[k] -= v
            if left[k] < 0:
                return None
        for k, v in high.items():
            upper[k] += v
    active = {k: v for k, v in enumerate(left) if upper[k] > capacity[k]}
    meter.stats.update(dimensions=len(active), customers=0)
    selected, retained = [], []
    for i, options in enumerate(menus):
        if not i % 1024:
            meter.tick()
        best = {}
        low = floor[i]
        for action in options:
            demand = tuple((k, v - low.get(k, 0)) for k, v in action.use
                           if k in active and v > low.get(k, 0))
            if demand not in best or best[demand].gain < action.gain:
                best[demand] = action._replace(use=demand)
        if len(best) == 1:
            fixed = best[()]
            constant += fixed.gain
            if fixed.row is not None:
                selected.append(list(fixed.row))
        else:
            retained.append([best[k] for k in sorted(best)])
    meter.stats["customers"] = len(retained)
    return retained, selected, constant, active, units


def _bundle(menus, active, meter):
    """Compress repeated two-choice menus without assuming equal rewards."""
    common = defaultdict(list)
    unique = []
    for options in menus:
        if len(options) == 2:
            common[options[0].use, options[1].use].append(options)
        else:
            unique.append([options])
    result = []
    for clients in [*unique, *common.values()]:
        meter.tick()
        n = len(clients)
        first = clients[0]
        tasks = tuple(sorted({k for x in first for k, _ in x.use}))
        if n == 1:
            alternatives = [(x.use, x.gain, pos) for pos, x in enumerate(first)]
        else:
            left, right = (dict(x.use) for x in first)
            clients.sort(key=lambda pair: pair[0].gain - pair[1].gain)
            value = sum(pair[0].gain for pair in clients)
            alternatives = []
            for q in range(n + 1):
                if q:
                    a, b = clients[q-1]
                    value += b.gain - a.gain
                use = tuple((k, (n-q)*left.get(k, 0) + q*right.get(k, 0)) for k in tasks)
                if all(amount <= active[k] for k, amount in use):
                    alternatives.append((use, value, q))
        if not alternatives:
            return None
        result.append(Bundle(clients, alternatives, tasks))
    meter.stats["bundles"] = len(result)
    return result


def _separate(bundles):
    """Walk connected components in the customer's resource incidence graph."""
    edges = defaultdict(list)
    for i, bundle in enumerate(bundles):
        for k in bundle.resources:
            edges[k].append(i)

    def order(bundle):
        # Keep jobs touching the same set of workers together. Digital jobs first.
        return (tuple(k for k in bundle.resources if k >= 4), bundle.resources,
                -len(bundle.alternatives))

    seen, groups = set(), []
    for root in range(len(bundles)):
        if root in seen:
            continue
        component = []
        stack = [root]
        seen.add(root)
        while stack:
            i = stack.pop()
            component.append(bundles[i])
            for k in bundles[i].resources:
                for other in edges.pop(k, ()):
                    if other not in seen:
                        seen.add(other)
                        stack.append(other)
        groups.append(sorted(component, key=order))
    return sorted(groups, key=len)


def _words(active):
    """Unsigned packed fields. One extra bit per dimension detects overflow."""
    offsets, bits, bias, flags = {}, {}, 0, 0
    next_bit = 0
    for k, cap in active.items():
        width = cap.bit_length() + 1
        offsets[k] = next_bit
        bits[k] = (1 << (width - 1)) - 1
        bias += (bits[k] - cap) << next_bit
        flags |= 1 << (next_bit + width - 1)
        next_bit += width
    return offsets, bits, bias, flags


def _branches(groups, active, units, constant, target, words):
    shifts = words[0]
    slack = (constant - target) * D + sum(units[k] * cap for k, cap in active.items())
    parts = []
    for group in groups:
        completed = {k: i for i, bundle in enumerate(group) for k in bundle.resources}
        compiled = []
        for i, bundle in enumerate(group):
            offer_list = []
            for use, gain, index in bundle.alternatives:
                if any(amount > active[k] for k, amount in use):
                    continue
                raw = D * gain - sum(units[k]*amount for k, amount in use)
                demand = sum(amount << shifts[k] for k, amount in use)
                offer_list.append((raw, demand, index))
            if not offer_list:
                return -1, []
            best = max(x[0] for x in offer_list)
            slack += best
            losses = [(best - raw, demand, index) for raw, demand, index in offer_list]
            close = [k for k in bundle.resources if completed[k] == i]
            compiled.append((losses, close))
        parts.append(compiled)
    return slack, parts


def _half(part, capacity, meter, resident):
    states = {0: (0, None)}
    meter.state(resident + 1)
    for bundle in part:
        meter.tick()
        meter.allow("transitions", len(states) * len(bundle.alternatives))
        nxt = {}
        for use, reward, index in bundle.alternatives:
            weight = sum(v for _, v in use)  # exactly one resource remains
            for before, (gain, path) in states.items():
                cost = before + weight
                if cost <= capacity and (cost not in nxt or gain + reward > nxt[cost][0]):
                    nxt[cost] = gain + reward, (index, path)
                    meter.state(resident + len(nxt))
        if not nxt:
            return {}
        if len(nxt) > 4096:
            # Last-resort heuristic. Retain the full price range and the best
            # accumulated reward without relying on floating-point bins.
            meter.stats["thinned"] = meter.stats.get("thinned", 0) + len(nxt) - 4096
            ordered = sorted(nxt)
            top = max(ordered, key=lambda c: nxt[c][0])
            indices = {ordered[(len(ordered)-1) * i // 4094] for i in range(4095)}
            indices.add(top)
            if len(indices) < 4096:
                indices.add(next(c for c in ordered if c not in indices))
            nxt = {k: nxt[k] for k in sorted(indices)}
        meter.allow("links", len(nxt))
        states = nxt
    return states


def _join(bundles, active, units, meter):
    """Meet in the middle on one resource. Exact only without thinning."""
    k = bundles[0].resources[0]
    cap = active[k]
    cut = len(bundles) // 2
    left = _half(bundles[:cut], cap, meter, 0)
    if not left:
        return None
    right = _half(bundles[cut:], cap, meter, len(left))
    meter.allow("transitions", len(left) + len(right))
    order = iter(sorted(right))
    head = next(order, None)
    largest = optimum = witnesses = None
    for qty in sorted(left, reverse=True):
        while head is not None and head + qty <= cap:
            if largest is None or right[head][0] > largest[0]:
                largest = right[head]
            head = next(order, None)
        if largest is not None:
            gain = largest[0] + left[qty][0]
            if optimum is None or gain > optimum:
                optimum = gain
                witnesses = left[qty][1], largest[1]
    if witnesses is None:
        return None
    decisions = []
    for path in witnesses:
        reverse = []
        while path is not None:
            choice, path = path
            reverse.append(choice)
        decisions.extend(reversed(reverse))
    # Use the same single-component accounting as the main packed DP.
    bound = units[k] * cap
    for bundle in bundles:
        bound += max(D * value - units[k] * sum(v for _, v in use)
                     for use, value, _ in bundle.alternatives
                     if all(v <= cap for _, v in use))
    return bound - D * optimum, decisions


def _beam(states, active, units, shifts, bits):
    """Heuristic only. Diversify on dual loss and on attained reward."""
    priced = [(shifts[k], bits[k], units[k]) for k in active if units[k]]
    keep = sorted(states, key=lambda key: (states[key][0], key))[:48]
    retained = {key: states[key] for key in keep}

    def reward(key):
        return states[key][0] - sum(price * ((key >> pos) & mask)
                                    for pos, mask, price in priced), key

    other = (key for key in states if key not in retained)
    for key in sorted(other, key=reward)[:48]:
        retained[key] = states[key]
    return retained


def _component(branches, active, units, slack, words, meter, repair):
    shifts, bits, bias, flags = words
    frontier = {0: (0, None)}
    meter.state(1)
    for losses, close in branches:
        meter.tick()
        charge = [(shifts[k], bits[k], units[k], active[k]) for k in close if units[k]]
        keep = ~sum(bits[k] << shifts[k] for k in close)
        options = [(loss, delta, opt) for loss, delta, opt in losses if loss <= slack]
        if not options:
            return None
        meter.allow("transitions", len(frontier) * len(options))
        nxt = {}
        for serial, (state, (cost, path)) in enumerate(frontier.items()):
            if not serial % 512:
                meter.tick()
            for loss, delta, opt in options:
                subtotal = cost + loss
                if subtotal > slack:
                    continue
                used = state + delta
                if (used + bias) & flags:
                    continue
                for shift, mask, price, quota in charge:
                    subtotal += price * (quota - ((used >> shift) & mask))
                if subtotal > slack:
                    continue
                dest = used & keep
                if dest not in nxt or subtotal < nxt[dest][0]:
                    nxt[dest] = subtotal, (opt, path)
                    meter.state(len(nxt))
        if not nxt:
            return None
        if 0 in bits and len(nxt) > 8 and 0 not in close:
            # The budget occupies the lowest bits. Within a common labour/channel
            # signature, increasing cash use must buy strictly more reward.
            field = bits[0]
            previous = threshold = None
            dropped = 0
            for key in sorted(nxt):
                other = key & ~field
                net = nxt[key][0] - units[0] * (key & field)
                if other != previous or net < threshold:
                    previous, threshold = other, net
                else:
                    del nxt[key]
                    dropped += 1
            meter.stats["dominated"] = meter.stats.get("dominated", 0) + dropped
        if repair and len(nxt) > 96:
            meter.stats["discarded"] = meter.stats.get("discarded", 0) + len(nxt) - 96
            nxt = _beam(nxt, active, units, shifts, bits)
        meter.allow("links", len(nxt))
        frontier = nxt
    cost, path = frontier[0]
    decisions = []
    while path is not None:
        option, path = path
        decisions.append(option)
    return cost, reversed(decisions)


def improve(problem, base, meter, *, repair=False):
    """Return a proposed strict improvement or None. Never assert optimality here."""
    raw = _candidates(problem, base, meter)
    if raw is None:
        return None
    projected = _project(*raw, meter)
    del raw
    if projected is None:
        return None
    menus, selected, constant, active, units = projected
    bundles = _bundle(menus, active, meter)
    if bundles is None:
        return None
    groups = _separate(bundles)
    meter.stats["components"] = len(groups)
    meter.stats["largest"] = max(map(len, groups), default=0)
    words = _words(active)
    slack, parts = _branches(groups, active, units, constant, base["score"] + 1, words)
    if slack < 0:
        return None
    original = slack
    for group, branches in zip(groups, parts, strict=True):
        if repair and len({k for b in group for k in b.resources}) == 1:
            meter.stats["joins"] = meter.stats.get("joins", 0) + 1
            answer = _join(group, active, units, meter)
        else:
            answer = _component(branches, active, units, slack, words, meter, repair)
        if answer is None:
            return None
        loss, decisions = answer
        if loss > slack:
            return None
        slack -= loss
        for bundle, key in zip(group, decisions, strict=True):
            selected.extend(bundle.restore(key))
    meter.tick()
    if slack > original or slack % D != 0:
        raise ArithmeticError("The final surplus must be integral")
    return sorted(selected), base["score"] + 1 + slack // D


def recover(problem, base, meter):
    """Run only when the first search stopped at a deterministic size limit."""
    return improve(problem, base, meter, repair=True)
