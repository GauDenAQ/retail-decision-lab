"""Integral cut envelope, independent of the roster optimizer and any dispatch trace."""
from collections import Counter
from itertools import product
from math import prod

from . import DELTAS, require

# 750 × (9.6,9.6,8) + 8% × cyclic predecessor. Minutes per workday.
TOTAL = (7680, 7776, 6576)
WEIGHTS = (3,5,7,11,10,8,17,19,14,6)
HISTORY = tuple(tuple(load * pct for pct in WEIGHTS) for load in TOTAL)  # hundredths
STAFF = (3,0,1,2) * 17
HOUR = 60*100


def fixed(staff):
    assigned = []
    for j, k in enumerate(staff):
        assigned.append((k + staff[:j].count(k)) % 2)
    return tuple(assigned)


def counts(staff, plan):
    require(len(plan) == len(staff) and all(type(x) is int and x in (0,1) for x in plan),
            "invalid shifts")
    return tuple(sum(group == k and p == 0 for group,p in zip(staff,plan)) for k in range(4))


def nearest(staff, vector):
    """Fewest changes, then smallest complete assignment in employee order."""
    values = list(fixed(staff))
    changes = [x-f for x,f in zip(vector, counts(staff, values), strict=True)]
    for k, d in enumerate(changes):
        eligible = [j for j,g in enumerate(staff) if g == k and values[j] == int(d>0)]
        require(abs(d) <= len(eligible), "impossible count")
        # To move early -> late, change the last zeroes; reverse for late -> early.
        for j in (eligible if d>0 else eligible[::-1])[:abs(d)]:
            values[j] ^= 1
    return tuple(values)


def shifted(history, delta):
    require(delta in DELTAS and type(delta) is int and len(history) == 3 and
            all(len(row) == 10 and all(type(x) is int and x >= 0 for x in row)
                for row in history), "invalid history units")
    hours = []
    for t in range(10):
        # Inverse image of a clipped hour, including both tails.
        sources = [h for h in range(10) if min(9,max(0,h+delta)) == t]
        hours.append(tuple(sum(row[h] for h in sources) for row in history))
    require(tuple(map(sum,zip(*hours))) == tuple(map(sum,history)), "work disappeared")
    return hours


def cut(demand, specialists, unit=HOUR):
    """Largest specialist-only Hall deficit over the 7 nonempty skill cuts."""
    a,b,c = (d - unit*x for d,x in zip(demand,specialists,strict=True))
    return max(0,a,b,c,a+b,a+c,b+c,a+b+c)


def accumulated(deficits, flex_limit, unit=HOUR):
    """Excess workload after x flexible staff, x=0,...,flex_limit.

    Sort deficits d once. At t = unit*x the residual is
        sum(d > t) d - t · count(d > t).
    """
    require(type(flex_limit) is int and flex_limit >= 0 and unit > 0, "capacity")
    left = sorted(deficits,reverse=True)
    residual = sum(left)
    answers = []
    for f in range(flex_limit+1):
        threshold = unit*f
        while left and left[-1] <= threshold:
            residual -= left.pop()
        answers.append(residual - threshold*len(left))
    return answers


def curves(history, totals, unit=HOUR):
    """Enumerate every early vector. All cut capacities and objectives are integers."""
    scenarios = [shifted(history,d) for d in DELTAS]
    total = sum(map(sum,history))
    lim = totals[3]
    common = [total-sum(max(0,cut(day[h],totals[:3],unit)-unit*lim) for h in (4,5))
              for day in scenarios]
    for early in product(*(range(x+1) for x in totals[:3])):
        late = tuple(x-y for x,y in zip(totals,early))
        columns = []
        for fixed_hours, day in zip(common, scenarios):
            a = accumulated((cut(r,early,unit) for r in day[:4]), lim, unit)
            b = accumulated((cut(r,late,unit) for r in day[6:]), lim, unit)
            columns.append([fixed_hours-a[i]-b[lim-i] for i in range(lim+1)])
        for f, row in enumerate(zip(*columns)):
            yield early+(f,), row


def solve(staff=STAFF, history=HISTORY, unit=HOUR):
    require(all(type(g) is int and g in range(4) for g in staff), "staff")
    totals = tuple(staff.count(k) for k in range(4))
    fixed_counts = counts(staff,fixed(staff))
    cube = dict(curves(history,totals,unit))
    require(len(cube) == prod(x+1 for x in totals), "missing vector")
    best = tuple(max(v[j] for v in cube.values()) for j in range(len(DELTAS)))
    ties = Counter()
    winner = None
    nominal = []
    last_ties = []
    for x, y in cube.items():
        losses = tuple(top-achieved for top,achieved in zip(best,y))
        changes = sum(abs(n-f) for n,f in zip(x,fixed_counts))
        key = (max(losses),sum(losses),changes,x)
        if y[2] == best[2]:
            nominal.append(x)
        if winner is None or key < winner:
            winner = key
        # Count ties at the selected frontier without using any service scores.
    for x, y in cube.items():
        loss = tuple(top-achieved for top,achieved in zip(best,y))
        if max(loss) == winner[0]:
            ties["max"] += 1
            if sum(loss) == winner[1]:
                ties["sum"] += 1
                if sum(abs(n-f) for n,f in zip(x,fixed_counts)) == winner[2]:
                    ties["changes"] += 1
                    last_ties.append(x)
    picks = {fixed_counts, winner[3], *nominal, *last_ties}
    return dict(vectors=len(cube), frontier=tuple(ties[k] for k in ("max","sum","changes")),
                optimum=best, nominal=tuple(nominal), balanced=winner[3], rank=winner[:3],
                multiplicity=tuple(sum(y[j] == b for y in cube.values()) for j,b in enumerate(best)),
                candidates=tuple(last_ties),
                fixed=fixed_counts, coverage={x:cube[x] for x in picks})


def cumulative(history, delta):
    """Second path: take adjacent differences of cumulative demand, tails included."""
    by_skill = []
    for line in history:
        sums = [0, *(sum(line[:max(0,min(10,t-delta))]) for t in range(1,10)), sum(line)]
        by_skill.append(tuple(b-a for a,b in zip(sums,sums[1:])))
    return tuple(zip(*by_skill))


def argmin_convex(fn, right):
    """First minimum of a convex integer sequence, via monotone differences."""
    left = 0
    while left < right:
        mid = (left+right)//2
        if fn(mid+1) >= fn(mid):
            right = mid
        else:
            left = mid+1
    return left


def convex_rank(staff=STAFF, history=HISTORY, unit=HOUR):
    """Second exact check: mixed-radix ranking, search only 3 free coordinates.

    For fixed numbers of specialists the historical shortfall in each hour
    is a positive part of an affine function of the early flexible headcount.
    """
    groups = tuple(staff.count(k) for k in range(4))
    total = sum(map(sum, history))
    start = (groups[0]+1)//2, groups[1]//2, (groups[2]+1)//2, groups[3]//2
    limits = tuple(n+1 for n in groups)
    lattice = prod(limits)
    demands = tuple(cumulative(history,delta) for delta in DELTAS)

    def loss_functions(spec):
        result = []
        for day in demands:
            offsets = []
            for t, h in enumerate(day):
                available = spec if t < 4 else groups if t < 6 else tuple(
                    groups[i]-spec[i] for i in range(3))
                # Exchange argument: exhaust each specialist, then use common minutes.
                offsets.append(sum(max(0,h[i]-unit*available[i]) for i in range(3)))
            common = sum(max(0,y-unit*groups[3]) for y in offsets[4:6])
            left = offsets[:4]
            right = [y-unit*groups[3] for y in offsets[6:]]
            def unmet(f, left=left, right=right, common=common):
                tf = unit*f
                return (common + sum(x-tf for x in left if x>tf)
                        + sum(x+tf for x in right if x > -tf))
            result.append(unmet)
        return result

    domains = [range(v) for v in limits[:3]]
    min_loss = [total]*len(DELTAS)
    for spec in product(*domains):
        for i, fn in enumerate(loss_functions(spec)):
            f = argmin_convex(fn,groups[3])
            min_loss[i] = min(min_loss[i],fn(f))

    choice = None
    for pos, spec in enumerate(product(*domains)):
        by_delta = loss_functions(spec)
        edits = sum(abs(spec[i]-start[i]) for i in range(3))
        def score(f):
            regrets = [fn(f)-floor for fn,floor in zip(by_delta,min_loss)]
            ranked = max(regrets)*(len(DELTAS)*total+1)+sum(regrets)
            moved = edits+abs(start[3]-f)
            return (ranked*(len(staff)+1)+moved)*lattice + pos*limits[3]+f
        best_f = argmin_convex(score,groups[3])
        candidate = score(best_f),spec+(best_f,)
        choice = candidate if choice is None else min(choice,candidate)
    encoded = choice[0]//lattice
    regret, changes = divmod(encoded,len(staff)+1)
    highest, aggregate = divmod(regret,len(DELTAS)*total+1)
    return tuple(total-loss for loss in min_loss), choice[1], (highest,aggregate,changes)
