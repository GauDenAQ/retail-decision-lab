"""Fixed public counterexamples and newly generated interactions, all synthetic."""

from __future__ import annotations

from copy import deepcopy
from random import Random

from dispatch import audit
from research.portfolio_solver.cases import exchange, last_place


def _entry(client, product, channel, region, gain, reserve=0):
    return dict(client=client, product=product, channel=channel, region=region,
                minutes=0 if channel else 12 + 4*product, gain=gain, reserve=reserve)


def switch(phone=True):
    p = exchange(601, 1_000_000)
    if phone:
        p["offers"].append(_entry(601, 0, 0, 0, 1))
        p["staff"].append(dict(region=0, skills=[0], minutes=12))
        p["capacity"][0] = 1
        p["n"] += 1
    return p


def linked(kind):
    """The same 601 SMS plus 4 zones, one optional link at a time, then all links."""
    if kind not in ("regions", "quota", "odd", "client", "history", "all"):
        raise ValueError("Unknown interaction")
    p = switch(False)
    offers = p["offers"]
    p["n"] += 12
    quota = kind in ("quota", "all")
    odd = kind in ("odd", "all")
    same = kind in ("client", "all")
    historical = kind in ("history", "all")
    p["capacity"][0] = 5 if quota else 12
    if odd:
        p["budget"] += 11
    if historical:
        p["penalties"] = [600, 200, 50]
        p["blocked"] = [604]
    for zone in range(4):
        p["staff"].append(dict(region=zone, skills=[0, 1, 2], minutes=29))
        for product, gain in enumerate((9001, 8000, 14001)):
            i = 601 + 3*zone + product
            if same and i == 601:
                i = 600  # May receive the only cheap SMS OR join the call list.
            amount = (1, 3, 5)[product] if odd else 0
            if historical and product == 0:
                p["prior"].append([len(offers), zone])
                if zone == 2:
                    gain = -1
            offers.append(_entry(i, product, 0, zone, gain + zone, amount))
    if historical:
        p["staff"][3]["minutes"] = 0
        p["staff"].append(dict(region=3, skills=[0, 1], minutes=17))
        offers.append(_entry(610, 1, 2, 3, 7000))
        p["capacity"][2] = 1
    return p


def linked_value(p):
    """At most ONE of clients 1..599 fits. Client 1 dominates the rest."""
    tiny = deepcopy(p)
    q = tiny["offers"]
    assert p["budget"] < 102_000_000
    assert all(o["client"] not in range(1, 600) for o in q[601:])
    assert all(j >= 601 for j, _ in p["prior"]) and all(i >= 601 for i in p["blocked"])
    tiny["offers"] = q[:2] + q[600:]
    tiny["prior"] = [[j-598, a] for j, a in p["prior"]]
    return audit.oracle(tiny)


def powers(n=17):
    """An extra 2**n-1 units buy n distinct calls but still cannot buy a third SMS."""
    if not 1 <= n <= 19:
        raise ValueError("Outside the proof range")
    p = switch(False)
    p["budget"] += (1 << n) - 1
    p["capacity"][0] = n
    p["n"] += n
    p["staff"] = [dict(region=r, skills=[0], minutes=60) for r in range(4)]
    for k in range(n):
        p["offers"].append(_entry(601+k, 0, 0, k % 4, 1, 1 << k))
    return p


def proportional():
    """Every smaller subset of phone costs is also less valuable."""
    p = powers(17)
    p["budget"] = 101_000_000 + (1 << 16) - 1
    for o in p["offers"][601:]:
        o["gain"] = o["reserve"]
    return p


def ragged(seed, count):
    """Known optimum, many distinct costs. No staff competition by construction."""
    if count not in (16, 36):
        raise ValueError("Outside the certified construction")
    p = switch(False)
    weights = Random(seed).sample(range(5_000, 25_000), count)
    rest = sum(weights[:count//2])
    p["budget"] += rest
    p["capacity"][0] = count
    p["n"] += count
    p["staff"] = [dict(region=r, skills=[k], minutes=60) for r in range(4) for k in range(3)]
    for i, w in enumerate(weights):
        job = i // 3
        p["offers"].append(_entry(601+i, job % 3, 0, job // 3, w, w))
    return p, 10_074_999 + rest


def teams(seed):
    """Four independent substitution markets with odd regional minutes."""
    rng, width = Random(seed), 40
    p = dict(n=4*width, capacity=[4*width, 0, 4*width], offers=[], budget=0,
             staff=[], prior=[], penalties=[0, 0, 0], blocked=[])
    optimum = 0
    for r in range(4):
        minutes = rng.choice((27, 29, 31, 33, 35))
        p["staff"].append(dict(region=r, skills=[0, 1, 2], minutes=minutes))
        gains = []
        for slot in range(width):
            k = rng.randrange(3)
            client = r*width + slot
            call, app = rng.randint(-1500, 6000), rng.randint(-500, 3000)
            p["offers"].extend([_entry(client, k, 0, r, call),
                                _entry(client, 0, 2, r, app)])
            optimum += max(app, 0)
            gains.append((12 + 4*k, call - max(app, 0)))
        # Fewer than 36 minutes fit at most two phone calls in any zone.
        options = [0] + [value for length, value in gains if length <= minutes]
        options += [v+w for i, (d, v) in enumerate(gains)
                    for e, w in gains[i+1:] if d + e <= minutes]
        optimum += max(options)
    return p, optimum


def mixed(seed):
    """Each of 4 zones now competes for every global channel and the last few dong."""
    rng, n = Random(seed), 184
    p = dict(n=n, capacity=[15, 37, 22], budget=224_793, offers=[],
             staff=[], prior=[], penalties=[600, 200, 50], blocked=[])
    for r in range(4):
        p["staff"].extend([dict(region=r, skills=[0, 1], minutes=37),
                           dict(region=r, skills=[0, 2], minutes=29)])
    for i in range(n):
        r, k = i % 4, rng.randrange(3)
        if i % 17 == 0:
            p["blocked"].append(i)
        if i % 4 == 0 or rng.random() < 0.1:
            p["prior"].append([len(p["offers"]), 2*r + int(k == 2)])
        p["offers"].append(_entry(i, k, 0, r, rng.randint(-800, 7200), rng.randint(1, 6101)))
        for channel in (1, 2):
            p["offers"].append(_entry(i, rng.randrange(2), channel, r, rng.randint(-800, 4900),
                                      rng.randint(1001, 5303)))
    return p


def panels():
    """Do not remove hard or incomplete cases from the measured panel."""
    for phone in (False, True):
        yield "known", "phone" if phone else "sms", None, switch(phone), 10_074_999 + int(phone)
    for k in (48, 64):
        optimum = (k-1) * 3_400_000 - sum(range(k-1, 2*k-2)) + 3_290_000
        yield "known", f"last_{k}", None, last_place(k), optimum
    for kind in ("regions", "quota", "odd", "client", "history", "all"):
        p = linked(kind)
        yield "links", kind, None, p, linked_value(p)
    for k in (8, 17):
        yield "links", f"powers_{k}", None, powers(k), 10_074_999 + k
    yield "links", "proportional", None, proportional(), 10_074_999 + (1 << 16) - 1
    for seed in range(7601, 7606):
        p, optimum = teams(seed)
        yield "teams", "regional", seed, p, optimum
        yield "mixed", "shared", seed, mixed(seed), None
    for seed in range(7701, 7706):
        for n in (16, 36):
            p, optimum = ragged(seed, n)
            yield "ragged", f"odd_{n}", seed, p, optimum
