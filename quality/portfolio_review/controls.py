"""RDL-90. Fresh deterministic fixtures only. No outcome simulation."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
from random import Random

from dispatch import audit, optimizer
from research.portfolio_solver import exact, review, solver
from research.scheduling import solver as challenger
from quality.scheduling_review.cases import enumerate_all, instance
from quality.scheduling_review.proof import require

from . import NOTICE
from .independent import canonical, inspect, stress_value


def remote(index):
    rng = Random(2**48 + index)
    k = index % 3
    n = rng.randrange(4,7)
    capacity = [[0,n,n],[0,1,1],[0,2,2]][k]
    budget = [11,10**9,900_000_005][k]
    offers = []
    prior = []
    for i in range(n):
        offset = len(offers)
        region = i%4
        for channel,product in [(1,0),(2,0),(1,1)][:rng.randint(1,3)]:
            if k == 0:
                reserve = rng.randrange(5)
            elif k == 1:
                reserve = rng.randint(330_000_000,566_000_000)
            else:
                reserve = rng.choice([0,200_000_000,200_000_001,200_000_003])
            reward = rng.choice([rng.randint(-20,240),10**9,10**9-7,0])
            offers.append(dict(client=i,region=region,product=product,channel=channel,minutes=0,
                               gain=reward,reserve=reserve))
        if rng.random() < .45:
            prior.append([rng.randrange(offset,len(offers)),None])
    return dict(n=n,capacity=capacity,budget=budget,prior=prior,offers=offers,staff=[],
                penalties=[rng.choice([0,7,10**6]) for _ in range(3)],
                blocked=[i for i in range(n) if rng.random() < .1])


def difficult(n=601, *, phone=True):
    """One extra independent call can change the specialist's eligibility."""
    funds = [52]+[51]*(n-2)+[50]
    offers = [dict(client=i,region=0,product=0,channel=1,minutes=0,
                   gain=5_200_000 if not i else 5_100_000-i if i<n-1 else 4_975_000,
                   reserve=b*1_000_000) for i,b in enumerate(funds)]
    if phone:
        offers.append(dict(client=n,channel=0,product=0,minutes=12,reserve=0,gain=1,region=0))
    return dict(n=len(offers),budget=101_000_000,capacity=[int(phone),n,0],
                staff=[dict(region=0,skills=[0],minutes=12)] if phone else [],
                offers=offers,prior=[],blocked=[],penalties=[0,0,0])


def challenge(n=601):
    data = []
    for phone in (False,True):
        p = difficult(n,phone=phone)
        optimum = stress_value(difficult(n,phone=False)) + int(phone)
        v0, v1 = optimizer.solve(p), challenger.solve(p)
        result = dict(phone=phone,n=p["n"],optimum=optimum,v0=v0["score"],v1=v1["score"])
        for mode in ("guard","compare"):
            x,r = solver.run(p,mode=mode,strict=True)
            review.verify(p,x,r,reference=v0)
            inspect(p,x,r,v0=v0,v1=v1,optimum=optimum,mode=mode)
            result[mode] = dict(points=x["score"],ids=[j for j,_ in x["rows"]],**r["summary"])
        data.append(result)
    return data


def tiny(per_family=360):
    digest = sha256()
    total = Counter()
    failures = []
    for label in ("mixed","remote"):
        for i in range(per_family):
            p = instance(100_000+i) if label == "mixed" else remote(i)
            old = deepcopy(p)
            audit.validate(p)
            value,_,count = enumerate_all(p)
            trial = exact.try_solve(p)
            if trial is not None:
                method,rows,score = trial
                require(score == review.exact_score(p,method) == value,"Wrong specialist")
                total[method] += 1
            v0,v1 = optimizer.solve(p),challenger.solve(p)
            total["cases"] += 1
            total["schedules"] += count
            total["v0_optimal"] += v0["score"] == value
            total["v1_optimal"] += v1["score"] == value
            for mode in ("guard","compare"):
                x,r = solver.run(p,mode=mode,strict=True)
                review.verify(p,x,r,reference=v0)
                info = inspect(p,x,r,v0=v0,v1=v1,mode=mode,optimum=value)
                require(info["supported"] and canonical(old) == canonical(p),"Input or proof mismatch")
                if r["errors"]:
                    failures.append([label,i,mode,r["errors"],v1["strategy"],x["score"],value])
                total[mode+"_optimal"] += x["score"] == value
                total[mode+"_proved"] += r["summary"]["basis"] == "optimal"
                total[mode+"_v0"] += r["summary"]["v0_called"]
                total[mode+"_different_tie"] += x["score"] == v0["score"] and x["rows"] != v0["rows"]
                digest.update(canonical([p,value,x,r,info]))
    return dict(disclaimer=NOTICE,unit="đồng dự báo trong 30 ngày",counts=dict(total),
                digest=digest.hexdigest(),failures=failures,challenge=challenge())

