"""Independent neighborhood replay from public data. No imported optimization routines."""
from fractions import Fraction
from functools import lru_cache

from . import identical, require


def neighbors(b, region, routes):
    """Enumerate edits in the published tie order, validating final loads after each edit."""
    staff = [j for j,x in enumerate(b.staff) if x["region"] == region]
    waiting = sorted(set(b.pending)-{i for r in routes for i in r})
    def fits(j, route):
        return sum(b.minutes[i] for i in route) <= b.room[j]
    for j in staff:
        for k in range(len(routes[j])):
            shorter = list(routes[j])
            item = shorter.pop(k)
            yield {j:tuple(shorter)}
            for pos in range(len(shorter)+1):
                if pos != k:
                    edited = shorter.copy()
                    edited.insert(pos, item)
                    yield {j:tuple(edited)}
    for i in waiting:
        for j in staff:
            if j not in b.can[i]:
                continue
            original = routes[j]
            for pos in range(len(original)+1):
                longer = list(original)
                longer.insert(pos, i)
                if fits(j, longer):
                    yield {j:tuple(longer)}
            for pos in range(len(original)):
                edited = list(original)
                edited[pos] = i
                if fits(j, edited):
                    yield {j:tuple(edited)}
    for j in staff:
        for k,i in enumerate(routes[j]):
            remove = list(routes[j])
            remove.pop(k)
            for h in staff:
                if j == h or h not in b.can[i]:
                    continue
                for pos in range(len(routes[h])+1):
                    longer = list(routes[h])
                    longer.insert(pos, i)
                    if fits(h, longer):
                        yield {j:tuple(remove), h:tuple(longer)}
                if h > j:
                    for pos, other in enumerate(routes[h]):
                        if j not in b.can[other]:
                            continue
                        left, right = list(routes[j]), list(routes[h])
                        left[k], right[pos] = other, i
                        if fits(j, left) and fits(h, right):
                            yield {j:tuple(left), h:tuple(right)}


def replay(b, warm, candidate, diagnostics, passes):
    """Evaluate the value of remaining routes backward as integers, scaled by 5**length."""
    gains = {(j,i): b.net(i,j,0)-b.unscheduled[i] for i in b.pending for j in b.can[i]}
    losses = [job["value"]*b.p["late_pct"]//100 for job in b.jobs]

    @lru_cache(65536)
    def weighted(j, line, t):
        if not line:
            return 0
        i, rest = line[0], line[1:]
        end = t+b.minutes[i]
        if end+5 > b.p["horizon"]:
            return 5*weighted(j, rest, t)
        due = b.jobs[i]["due"]
        delays = int(end-5 > due) + 3*int(end > due) + int(end+5 > due)
        now = (5*gains[j,i] - delays*losses[i])*5**len(rest)
        return now + weighted(j,rest,end-5) + 3*weighted(j,rest,end) + weighted(j,rest,end+5)

    @lru_cache(None)
    def incremental(j, line):
        mass = sum(n for _,n in b.distribution[j])
        numerator = sum(n*weighted(j,line,t) for t,n in b.distribution[j])
        return Fraction(numerator, mass*5**len(line))

    routes = [tuple(line) for line in warm]
    require([incremental(j,r) for j,r in enumerate(routes)] == b.net_increments(routes),
            "regional expectations disagree")
    checked = accepted = truncated = 0
    rounds = []
    for region in sorted({s["region"] for s in b.staff}):
        for _ in range(passes):
            champion, gain = {}, 0
            before = checked
            for rank, edit in enumerate(neighbors(b, region, routes)):
                if rank == 2000:
                    truncated += 1
                    break
                checked += 1
                diff = sum(incremental(j,line)-incremental(j,routes[j]) for j,line in edit.items())
                if diff > gain:
                    champion, gain = edit, diff
            rounds.append(dict(region=region, examined=checked-before,
                               move=[[j,list(line)] for j,line in champion.items()]))
            if not champion:
                break
            accepted += 1
            for j,line in champion.items():
                routes[j] = line
    require([incremental(j,r) for j,r in enumerate(routes)] == b.net_increments(routes),
            "final expectations disagree")
    weighted.cache_clear()
    incremental.cache_clear()
    identical(rounds, diagnostics["rounds"], "incorrect best move or round")
    identical(candidate, [list(x) for x in routes], "local search result")
    identical({k:diagnostics[k] for k in ("checked","accepted","truncated")},
              dict(checked=checked, accepted=accepted, truncated=truncated), "edited counters")
