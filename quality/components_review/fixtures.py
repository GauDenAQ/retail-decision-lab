"""Synthetic challenge cases. No imports from RDL-92 or its measurement panel."""

from random import Random


def worker(minutes, region=0, skills=(0, 1, 2)):
    return {"region": region, "skills": list(skills), "minutes": minutes}


def offer(i, c, gain, reserve, product=0, region=0):
    return dict(
        client=i,
        channel=c,
        product=product,
        region=region,
        gain=gain,
        reserve=reserve,
        minutes=0 if c else 12 + 4 * product,
    )


def sms(pairs, budget):
    n = len(pairs)
    return dict(
        n=n,
        budget=budget,
        capacity=[0, n, 0],
        staff=[],
        offers=[offer(i, 1, gain, cost) for i, (cost, gain) in enumerate(pairs)],
        prior=[],
        blocked=[],
        penalties=[0, 0, 0],
    )


def overlap():
    # Agent 1 is joint reserve for both products in region 0. Agent 3 is absent.
    return dict(
        n=6,
        budget=7,
        capacity=[3, 2, 1],
        staff=[worker(12, skills=(0,)), worker(28, skills=(0, 1)), worker(20, 1, (2,)), worker(0)],
        offers=[
            offer(0, 0, 12, 3),
            offer(0, 1, 9, 2),
            offer(1, 0, 13, 2, 1),
            offer(1, 2, 10, 2),
            offer(2, 0, 2, 0, 1),
            offer(2, 1, 3, 1),
            offer(3, 0, 99, 4, 2, 1),
            offer(4, 0, -1, 0),
            offer(4, 1, -2, 0, 1),
            offer(5, 0, 10, 2),
            offer(5, 2, 10, 1),
        ],
        prior=[[0, 1], [2, 3], [6, 2], [7, 0]],
        blocked=[3],
        penalties=[11, 4, 3],
    )


def random_case(index):
    r = Random(110_000 + index)
    n = r.randrange(2, 7)
    roster = [
        worker(
            r.choice([0, 11, 12, 15, 16, 20, 27, 28, 32, 43, 60]),
            r.randrange(2),
            sorted(r.sample([0, 1, 2], r.randrange(1, 4))),
        )
        for _ in range(r.randrange(5))
    ]
    items, excluded = [], []
    for i in range(n):
        region = r.randrange(2)
        if r.random() < 0.15:
            excluded.append(i)
        for c, k in r.sample(
            [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (2, 0), (2, 1)], r.randrange(1, 4)
        ):
            prize = r.choice(
                [-5, -1, 0, 1, 2, 3, 7, 20, 10**9]
                if index % 17 == 0
                else [-13, -1, 0, 1, 2, 3, 5, 7, 20, 28]
            )
            amount = r.choice([0, 0, 1, 2, 3, 4, 6, 7, 11])
            items.append(offer(i, c, prize, amount, k, region))
    r.shuffle(items)
    old, seen = [], set()
    for j, o in enumerate(items):
        if o["client"] in seen or r.random() > 0.5:
            continue
        who = (
            [None]
            if o["channel"]
            else [
                a
                for a, w in enumerate(roster)
                if o["region"] == w["region"] and o["product"] in w["skills"]
            ]
        )
        if who:
            old.append([j, r.choice(who)])
            seen.add(o["client"])
    fees = [r.choice([0, 1, 6, 9, 23]) for _ in range(3)]
    return dict(
        n=n,
        budget=r.choice([0, 1, 2, 3, 4, 7, 8, 15, 16, 30]),
        capacity=[r.randrange(n + 1) for _ in range(3)],
        staff=roster,
        offers=items,
        prior=old,
        blocked=excluded,
        penalties=fees,
    )


def prices(p, index):
    r = Random(119_000 + index)
    values = [0, 1, 999999, 1000000, 1000001, 2300000, 3131313, 9000000]
    if index % 9 == 0:
        values.append(10**18)
    return dict(
        budget=r.choice(values),
        capacity=[r.choice(values) for _ in range(3)],
        staff=[r.choice(values) for _ in p["staff"]],
    )


def powers():
    """The exact fill 2**25+8 is unique. Both halves can require thinning."""
    return sms([(2**k, 2**k) for k in range(26)], 2**25 + 8)


def bridge():
    """All clients can swap the same two digital channels under one cash budget."""
    n = 8
    items = []
    for i in range(n):
        cost = 2**i
        items.extend([offer(i, 1, 3 * cost + i, cost), offer(i, 2, 3 * cost + 8 - i, cost + 1)])
    return dict(
        n=n,
        budget=180,
        capacity=[0, 5, 4],
        staff=[],
        offers=items,
        prior=[],
        blocked=[],
        penalties=[0] * 3,
    )


def disjoint():
    """Two genuine components once a loose budget is ignored."""
    return dict(
        n=6,
        budget=1700,
        capacity=[3, 2, 0],
        staff=[worker(20, skills=(0, 1)), worker(12, region=1, skills=(0,))],
        offers=[
            offer(0, 1, 70, 150),
            offer(1, 1, 80, 180),
            offer(2, 1, 90, 170),
            offer(3, 0, 30, 200),
            offer(4, 0, 55, 240, 1),
            offer(5, 0, 30, 300, 0, 1),
        ],
        prior=[],
        blocked=[],
        penalties=[0] * 3,
    )


def cash_case(index):
    r = Random(120_000 + index)
    n = r.randrange(11, 19)
    pairs = [(r.randint(0, 100), r.randint(-5, 100)) for _ in range(n)]
    return sms(pairs, sum(w for w, _ in pairs) // 2)
