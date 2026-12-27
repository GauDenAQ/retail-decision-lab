"""Evaluate a finite neighborhood of whole routes under a common duration law."""

from .plan import Board, ordered

PASSES = 4
NEIGHBORS = 2000


def _exchange(a, i, val):
    return a[:i] + (val,) + a[i + 1:]


def _neighbors(b: Board, group, pending, routes):
    """All single-person reorderings by insertion, then simple interchanges."""
    room = {j: b.cap[j] - sum(b.period[i] for i in routes[j]) for j in group}
    queue = sorted(set(pending).difference(*(routes[j] for j in group)))
    for j in group:
        r = routes[j]
        for k, item in enumerate(r):
            rest = r[:k] + r[k + 1:]
            yield ((j, rest),)
            for t in range(len(r)):
                if t != k:
                    yield ((j, rest[:t] + (item,) + rest[t:]),)
    for i in queue:
        for j in group:
            if (i, j) not in b.gain:
                continue
            r = routes[j]
            if b.period[i] <= room[j]:
                for k in range(len(r) + 1):
                    yield ((j, r[:k] + (i,) + r[k:]),)
            for k, other in enumerate(r):
                if b.period[i] <= room[j] + b.period[other]:
                    yield ((j, _exchange(r, k, i)),)
    for j in group:
        r = routes[j]
        for k, i in enumerate(r):
            for u in group:
                if u == j or (i, u) not in b.gain:
                    continue
                other = routes[u]
                if b.period[i] <= room[u]:
                    rest = r[:k] + r[k + 1:]
                    for t in range(len(other) + 1):
                        yield ((j, rest), (u, other[:t] + (i,) + other[t:]))
                if j < u:
                    for t, item in enumerate(other):
                        if ((item, j) in b.gain and
                                -room[u] <= b.period[item] - b.period[i] <= room[j]):
                            yield ((j, _exchange(r, k, item)), (u, _exchange(other, t, i)))


def choose(b: Board, options, passes=PASSES):
    """Start with the best modeled mean by region and apply improving exchanges."""
    routes = [()] * b.m
    selected = []
    source = []
    rounds = []
    checked = accepted = truncated = 0
    for region in sorted({s["region"] for s in b.staff}):
        group = [j for j, s in enumerate(b.staff) if s["region"] == region]
        pending = [i for i in b.ids if b.jobs[i]["region"] == region]
        name, champion = max(options, key=lambda v: sum(b.expected_gain(j, v[1][j]) for j in group))
        source.append(name)
        for j in group:
            routes[j] = champion[j]
        selected.extend((j, routes[j]) for j in group)
        for _ in range(passes):
            old = {j: b.expected_gain(j, routes[j]) for j in group}
            best, move = 0, ()
            before = checked
            for idx, changes in enumerate(_neighbors(b, group, pending, routes)):
                if idx >= NEIGHBORS:
                    truncated += 1
                    break
                checked += 1
                diff = sum(b.expected_gain(j, r) - old[j] for j, r in changes)
                if diff > best:
                    best, move = diff, changes
            rounds.append(dict(region=region, examined=checked - before,
                               move=[[j, list(r)] for j, r in move]))
            if best <= 0:
                break
            for j, r in move:
                routes[j] = r
            accepted += 1
    warm = ordered(r for j, r in sorted(selected))
    solution = ordered(routes)
    b.check(solution)
    return solution, warm, dict(region_sources=source, checked=checked, rounds=rounds,
                                accepted=accepted, truncated=truncated)
