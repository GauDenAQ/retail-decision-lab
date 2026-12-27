"""Exact oracle built from disjoint subsets, plus direct enumeration on smaller instances."""
from fractions import Fraction
from itertools import product
from . import D, need

ZERO = (0,0,0,0,0)


def item(c,cash,v):
    return (int(c==0),int(c==1),int(c==2),cash,v)


def feasible(x,lim):
    return all(x[j]<=lim[j] for j in range(4))


def combine(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def pareto(states,limit):
    # Within a fixed triple of channel counts, cheaper and no worse dominates.
    last,best = {},{}
    for row in states:
        if feasible(row,limit) and row[4]>best.get(row[:4],-1):
            best[row[:4]] = row[4]
    for key in sorted(best):
        if best[key]>last.get(key[:3],-1):
            last[key[:3]]=best[key]
            yield (*key,best[key])


def halves(group,limit):
    if not group:
        return [ZERO]
    if len(group)==1:
        return list(pareto([ZERO]+[item(*opt) for opt in group[0]],limit))
    m = len(group)//2
    a = halves(group[:m],limit)
    b = halves(group[m:],limit)
    return list(pareto((combine(x,y) for x in a for y in b),limit))


def exact(groups,caps,prefix):
    """Meet block frontiers at each boundary. There is no dependence on approximate prices."""
    need(sum(map(len,groups))<=24 and len(groups)==len(caps),"oracle scope")
    current = [ZERO]
    for b,people in enumerate(groups):
        limit = caps[b] if prefix else caps[-1]
        other = halves(people,limit)
        current = list(pareto((combine(x,y) for x in current for y in other),limit))
    return Fraction(max(row[-1] for row in current),D)


def brute(groups,caps):
    choices = [[ZERO]+[item(*opt) for opt in person] for block in groups for person in block]
    need(len(choices)<=7,"enumeration scope")
    p,f,total = 0,0,0
    for plan in product(*choices):
        total += 1
        idx,ok,used = 0,True,ZERO
        for people,limit in zip(groups,caps,strict=True):
            for _ in people:
                used=combine(used,plan[idx])
                idx+=1
            ok &= feasible(used,limit)
        if ok:
            p = max(p,used[-1])
        if feasible(used,caps[-1]):
            f = max(f,used[-1])
    return Fraction(p,D),Fraction(f,D),total
