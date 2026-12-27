"""Unoptimized independent checks of every allocation on deliberately small inputs."""

from copy import deepcopy
from itertools import product
from random import Random

import pytest

from .audit import audit, oracle, validate


def tiny(seed):
    rng = Random(seed)
    n = rng.randint(1, 4)
    staff = []
    for _ in range(rng.randint(0, 3)):
        staff.append(
            dict(
                region=rng.randrange(2),
                skills=sorted(rng.sample(range(3), rng.randint(1, 3))),
                minutes=rng.choice([0, 11, 12, 15, 16, 19, 20, 24, 32, 60]),
            )
        )
    offers = []
    last = []
    for i in range(n):
        region = rng.randrange(2)
        eligible = []
        for k, c in rng.sample(
            [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0)], rng.randint(0, 4)
        ):
            j = len(offers)
            offers.append(
                dict(
                    client=i,
                    product=k,
                    channel=c,
                    region=region,
                    minutes=(12 + 4 * k) if c == 0 else 0,
                    gain=rng.randrange(-40, 61),
                    reserve=rng.randrange(11),
                )
            )
            if c:
                eligible.append([j, None])
            else:
                eligible.extend(
                    [j, a]
                    for a, s in enumerate(staff)
                    if s["region"] == region and k in s["skills"]
                )
        if eligible and rng.random() < 0.8:
            last.append(rng.choice(eligible))
    return dict(
        n=n,
        budget=rng.randrange(22),
        capacity=[rng.randint(0, n) for _ in range(3)],
        staff=staff,
        offers=offers,
        prior=last,
        blocked=[i for i in range(n) if rng.random() < 0.15],
        penalties=[rng.randint(0, 55) for _ in range(3)],
    )


def direct_score(p, rows):
    """Compare sets. Replacement takes precedence over employee changes."""

    def who(j):
        return p["offers"][j]["client"]

    old = {who(j): (j, a) for j, a in p["prior"] if who(j) not in p["blocked"]}
    now = {who(j): (j, a) for j, a in rows}
    old_clients = old.keys()
    new_clients = now.keys()
    absent = len(old_clients - new_clients)
    changed = sum(old[i][0] != now[i][0] for i in old_clients & new_clients)
    swapped = len(set(old.values()) - set(now.values())) - absent - changed
    penalties = sum(q * k for q, k in zip((absent, changed, swapped), p["penalties"], strict=True))
    return sum(p["offers"][j]["gain"] for j, _ in rows) - penalties


def resources(p, rows):
    use = [0] * (4 + len(p["staff"]))
    for j, a in rows:
        o = p["offers"][j]
        use[0] += o["reserve"]
        use[1 + o["channel"]] += 1
        if a is not None:
            use[4 + a] += o["minutes"]
    return use


def enumerate_all(p, proof):
    limits = [p["budget"], *p["capacity"], *(s["minutes"] for s in p["staff"])]
    prices = [proof["budget"], *proof["capacity"], *proof["staff"]]

    def flat(use):
        return sum(b * u for u, b in zip(use, prices, strict=True))

    def permitted(use):
        return all(b <= cap for b, cap in zip(use, limits, strict=True))

    options = [[None] for _ in range(p["n"])]
    for j, o in enumerate(p["offers"]):
        i = o["client"]
        if i in p["blocked"]:
            continue
        candidates = (
            [None]
            if o["channel"]
            else [
                a
                for a, s in enumerate(p["staff"])
                if o["region"] == s["region"] and o["product"] in s["skills"]
            ]
        )
        for a in candidates:
            if permitted(resources(p, [[j, a]])):
                options[i].append([j, a])
    base = direct_score(p, [])
    bound = base * 10**6 + flat(limits)
    for choices in options:
        best = 0
        for pair in choices[1:]:
            increment = direct_score(p, [pair]) - base
            best = max(best, increment * 10**6 - flat(resources(p, [pair])))
        bound += best
    ceiling = bound // 10**6
    optimum = None
    for combination in product(*options):
        schedule = sorted(pair for pair in combination if pair is not None)
        if permitted(resources(p, schedule)):
            score = direct_score(p, schedule)
            result = dict(
                rows=schedule,
                score=score,
                ceiling=ceiling,
                strategy="enumeration",
                proof=proof,
                status="BOUND_MET" if score == ceiling else "FEASIBLE",
            )
            assert score <= ceiling
            assert audit(p, result) is None
            optimum = score if optimum is None else max(score, optimum)
    return optimum


def test_tiny_catalogue():
    for seed in range(200):
        p = tiny(seed)
        original = deepcopy(p)
        validate(p)
        rng = Random(seed + 10000)

        def quote():
            return rng.choice((0, 1, 999999, 10**18, rng.randint(1, 10**7)))

        for price in (lambda: 0, quote):
            proof = dict(
                budget=price(),
                capacity=[price() for _ in range(3)],
                staff=[price() for _ in p["staff"]],
            )
            assert oracle(p) == enumerate_all(p, proof)
            assert original == p


def reassignment(seed):
    """Every incumbent is on a call. Half of them may require a replacement."""
    rng = Random(seed)
    n = 5
    staff = [
        dict(region=0, skills=[0, 1, 2], minutes=m)
        for m in (
            0,
            rng.choice((12, 16, 20, 32)),
            rng.choice((16, 20, 28, 48)),
            rng.choice((12, 16, 24, 60)),
        )
    ]
    offers = []
    prior = []
    for i in range(n):
        k = rng.randrange(3)
        prior.append([len(offers), i % 4])
        for j, channel in ((k, 0), ((k + 1) % 3, 0), (rng.randrange(2), 1), (rng.randrange(2), 2)):
            offers.append(
                dict(
                    client=i,
                    region=0,
                    channel=channel,
                    product=j,
                    gain=rng.randint(-10, 100),
                    reserve=rng.randint(0, 16),
                    minutes=0 if channel else 12 + 4 * j,
                )
            )
    blocked = [4] if seed % 4 == 0 else []
    return dict(
        n=n,
        staff=staff,
        blocked=blocked,
        capacity=[rng.randint(1, 5), 1, 1],
        budget=rng.randint(15, 65),
        offers=offers,
        prior=prior,
        penalties=[rng.randint(0, 80), rng.randint(0, 80), rng.randint(0, 80)],
    )


def test_dependent_reassignments_and_symmetry_breaking():
    for i in range(20):
        p = reassignment(i)
        # Trim the menu for exhaustive checks, preserving both changing worker
        # and changing offer and the possibility of assigning a remote action.
        p["n"] = 3
        p["capacity"][0] = min(3, p["capacity"][0])
        p["offers"] = p["offers"][:12]
        p["prior"] = p["prior"][:3]
        p["blocked"] = []
        if i % 2:
            p["staff"][3]["minutes"] = p["staff"][2]["minutes"]
        proof = dict(
            budget=1000003,
            capacity=[4000001, 12000001, 3000001],
            staff=[1, 1700000, 1000000, 500000],
        )
        assert oracle(p) == enumerate_all(p, proof)


def full_size():
    n = 10000
    staff = [
        dict(region=a % 4, skills=[0, 1, 2], minutes=0 if a % 7 == 0 else 60) for a in range(80)
    ]
    blocked = list(range(0, n, 37))
    excluded = set(blocked)
    offers = []
    before = []
    retained = []
    for i in range(n):
        before.append([len(offers), i % 80])
        for k in range(3):
            for c in range(3 if k < 2 else 1):
                offers.append(
                    dict(
                        client=i,
                        product=k,
                        channel=c,
                        region=i % 4,
                        minutes=0 if c else 12 + 4 * k,
                        gain=100000 if (k, c) == (1, 2) else 1000,
                        reserve=100,
                    )
                )
                if (k, c) == (1, 2) and i not in excluded:
                    retained.append([len(offers) - 1, None])
    p = dict(
        n=n,
        budget=10**11,
        capacity=[n, n, n],
        staff=staff,
        offers=offers,
        prior=before,
        blocked=blocked,
        penalties=[5000, 500, 100],
    )
    score = (n - len(blocked)) * 99500
    r = dict(
        rows=retained,
        score=score,
        ceiling=score,
        status="BOUND_MET",
        strategy="dense",
        proof=dict(budget=0, capacity=[0, 0, 0], staff=[0] * 80),
    )
    return p, r


def test_maximum_distinct_offers():
    p, r = full_size()
    assert len(p["offers"]) == 70000
    assert audit(p, r) is None
    r["proof"]["staff"][-1] = 10**18
    with pytest.raises(ValueError, match="ceiling"):
        audit(p, r)
