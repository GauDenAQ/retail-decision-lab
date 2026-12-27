"""Synthetic, tiny dispatch problems, independently generated without outcome data."""

from itertools import product
from random import Random


def instance(index, n=None):
    r=Random(2**44+index)
    size=n if n else r.randrange(1,8)
    count=r.randrange(4)
    staff=[]
    for i in range(count):
        skills=sorted(r.sample(range(3),r.randint(1,3)))
        staff.append(dict(region=r.randrange(2),skills=skills,minutes=r.choice([0,12,16,20,23,28,31,43,60])))
    offered=[]
    prior=[]
    penalty=[r.choice([0,1,4,12,50,200]) for _ in range(3)]
    big=index%5==1
    for client in range(size):
        where=r.randrange(2)
        same=[]
        for k,c in product(range(3),range(3)):
            if (k==2 and c) or r.random()<.52:
                continue
            agents=[a for a,p in enumerate(staff) if k in p["skills"] and where==p["region"]] if not c else [None]
            if agents:
                same.append([len(offered),r.choice(agents)])
            minutes=(12+4*k) if not c else 0
            reserve=(r.choice([0,1,100,999999997,10**9]) if big else r.choice([0,1,2,3,12,25,61,99]))
            value=(r.choice([-10**9,0,1,999999993,10**9]) if big else r.randrange(-15,120))
            offered.append(dict(client=client,product=k,channel=c,gain=value,reserve=reserve,minutes=minutes,region=where))
        if same and r.random()<.6:
            prior.append(r.choice(same))
    return dict(n=size,staff=staff,capacity=[r.randint(0,size) for _ in range(3)],
                budget=r.choice([0,10**9,10**9-1,10**11]) if big else r.randint(0,120),
                offers=offered,penalties=penalty,prior=prior,blocked=[i for i in range(size) if r.random()<.12])


def enumerate_all(problem):
    """Cartesian product of all legal individual choices, with fresh ledger per tuple."""
    n=problem["n"]
    menu=[[None] for _ in range(n)]
    staff=problem["staff"]
    for j,o in enumerate(problem["offers"]):
        i=o["client"]
        if i in problem["blocked"]:
            continue
        for a,s in enumerate(staff) if o["channel"]==0 else [(None,None)]:
            if a is None or (s["region"]==o["region"] and o["product"] in s["skills"]
                             and o["minutes"]<=s["minutes"]):
                if problem["capacity"][o["channel"]]>0 and o["reserve"]<=problem["budget"]:
                    menu[i].append((j,a))
    best=None
    plan=[]
    checked=0
    for vector in product(*menu):
        rooms=problem["capacity"].copy()
        cash=problem["budget"]
        minutes=[s["minutes"] for s in staff]
        gain=0
        for item in vector:
            if item is None:
                continue
            j,a=item
            o=problem["offers"][j]
            cash-=o["reserve"]
            rooms[o["channel"]]-=1
            if a is not None:
                minutes[a]-=o["minutes"]
            gain+=o["gain"]
        if min([cash,*rooms,*minutes])<0:
            continue
        checked+=1
        for j,a in problem["prior"]:
            i=problem["offers"][j]["client"]
            if i in problem["blocked"]:
                continue
            pair=vector[i]
            p=0 if pair is None else 1 if pair[0]!=j else 2
            if pair!=(j,a):
                gain-=problem["penalties"][p]
        if best is None or gain>best:
            best=gain
            plan=sorted([list(row) for row in vector if row is not None])
    return best,plan,checked

def trap(exchange=True):
    """Constructed development case, accounts 0..150, no phone offers."""
    # Replenishing the slack is useful for the regression case and ineffective
    # for the counterexample because the largest pick must be displaced.
    units = ([52] + [51]*149 + [50]) if exchange else ([2]*150 + [1])
    offers = [dict(client=i, product=0, region=0, channel=1, minutes=0, reserve=u,
                   gain=u*100000-i if i < 150 else u*99500) for i, u in enumerate(units)]
    return dict(n=151, budget=101 if exchange else 3, capacity=[0,151,0], staff=[],
                offers=offers, prior=[], blocked=[], penalties=[0,0,0])


def all_pairs(p):
    """Exhaustive for the two trap problems only. No three offers fit."""
    from itertools import combinations
    offers = p["offers"]
    if sum(sorted(o["reserve"] for o in offers)[:3]) <= p["budget"]:
        raise ValueError("Higher cardinalities possible")
    return max((sum(offers[j]["gain"] for j in ids), ids)
               for k in range(3) for ids in combinations(range(len(offers)), k)
               if sum(offers[j]["reserve"] for j in ids) <= p["budget"])

