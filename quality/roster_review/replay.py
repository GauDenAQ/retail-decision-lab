"""Simulate EDF with a chronological scan and a single sorted waiting list.

Only the old 20 development draws are allowed. The only non-stdlib imports
are for the published P09 random stream and byte serialization contract.
"""
from bisect import insort
from hashlib import sha256
from math import floor, ceil

from . import DAYS, DELTAS, require
from .oracle import STAFF, HISTORY, WEIGHTS, counts


def stamp(value):
    import orjson
    raw = orjson.dumps(value, option=orjson.OPT_SERIALIZE_NUMPY | orjson.OPT_NON_STR_KEYS)
    return sha256(raw).hexdigest()


def day_input(seed, delta):
    """Independently reconstruct the two used substreams, without calling P09."""
    require(type(seed) is int and seed in DAYS and type(delta) is int and delta in DELTAS,
            "outside the development design")
    import numpy as np
    simulation, hidden = np.random.SeedSequence(seed).spawn(4)[1:3]
    generator = np.random.default_rng(simulation)
    n = 750
    density = np.array(WEIGHTS)/100
    # Reproduce the earlier float expression only for the input digest, never the optimizer.
    load = [0.48*20, 0.32*30, 0.20*40]
    history = [[float(n*((m + load[g-1]*16/200)*rate)) for rate in density]
               for g,m in enumerate(load)]
    require(all(abs(x*100-y) < 1e-6 for a,b in zip(history,HISTORY)
                for x,y in zip(a,b)), "different historical demand")
    h = generator.choice(10, size=n, p=density).tolist()
    offset = generator.integers(0,60,size=n).tolist()
    kind = generator.choice(3,size=n,p=[0.48,0.32,0.2]).tolist()
    duration = generator.choice([-10,-5,0,5,10],size=n).tolist()
    window = generator.choice([60,90,120,180],size=n,p=[0.12,0.22,0.46,0.2]).tolist()
    jobs = []
    for i in range(n):
        release = 60*min(9,max(h[i]+delta,0)) + offset[i]
        jobs.append(dict(id=i,release=release,minutes=20+10*kind[i]+duration[i],
                         skill=kind[i],due=min(600,release+window[i])))
    truth = np.random.default_rng(hidden)
    # world.make_world consumes one drift and three n-element lognormal predictors.
    truth.standard_normal(1+3*n)
    u = truth.random(n)
    data = dict(jobs=jobs,staff=list(STAFF),history=history,rework_pct=16,
                rework_delay=12,long_wait=120)
    return data,u


def percentile(waits, q):
    if not waits:
        return None
    pos = (len(waits)-1)*q
    a = waits[floor(pos)]
    return a + (waits[ceil(pos)]-a)*(pos-floor(pos))


def replay(data, shifts, reveal):
    """All availability is processed before work starts in a minute, including minute 600."""
    staff = data["staff"]
    counts(staff,shifts)
    require(all(type(x) is int and x in range(4) for x in staff), "invalid skill")
    jobs = {x["id"]:x for x in data["jobs"]}
    require(len(jobs) == len(data["jobs"]), "duplicate jobs")
    ready_at = [[] for _ in range(601)]
    finished_at = [[] for _ in range(601)]
    for identity, q in jobs.items():
        require(all(type(q[k]) is int for k in ("id","release","due","minutes","skill"))
                and 0 <= q["release"] < 600 and q["due"] >= q["release"] and q["minutes"] > 0
                and q["skill"] in (0,1,2), "invalid job")
        ready_at[q["release"]].append((identity,0))
    order = sorted(range(len(staff)),key=lambda j:(staff[j] == 3,shifts[j],j))
    free = [s*240 for s in shifts]
    close = [s+360 for s in free]
    rows, waiting, repeat = [], [], []
    delays = dict.fromkeys(jobs,0)
    completed = {}
    for t in range(601):
        if not (ready_at[t] or finished_at[t] or t in (0,240)):
            continue
        for i,a in finished_at[t]:
            if not a and reveal(i):
                repeat.append(i)
                r = t + data["rework_delay"]
                if r <= 600:
                    ready_at[r].append((i,1))
            else:
                completed[i] = t
        for i,a in ready_at[t]:
            q = jobs[i]
            duration = ceil(q["minutes"]/2) if a else q["minutes"]
            insort(waiting, (q["due"],t,i,a,(q["skill"]+a)%3,duration))
        for j in order:
            if not waiting:
                break
            if not free[j] <= t < close[j]:
                continue
            for pos, (_,r,i,a,k,d) in enumerate(waiting):
                if (staff[j] == k or staff[j] == 3) and t+d <= close[j]:
                    del waiting[pos]
                    free[j] = t+d
                    finished_at[t+d].append((i,a))
                    rows.append(dict(id=i,attempt=a,staff=j,ready=r,start=t,end=t+d))
                    delays[i] += t-r
                    break
    for _,r,i,_,_,_ in waiting:
        delays[i] += 600-r
    waits = sorted(delays.values())
    score = sum(end <= jobs[i]["due"] for i,end in completed.items())
    queue = sorted(jobs.keys()-completed.keys())
    out = dict(rows=rows,queue=queue,rework=sorted(repeat),on_time=score)
    stats = dict(on_time=score,late_completed=len(completed)-score,backlog=len(queue),
                 p50_wait_min=percentile(waits,.50),p95_wait_min=percentile(waits,.95),
                 long_wait_count=sum(t > data["long_wait"] for t in waits),
                 repeat_required=len(repeat),repeat_done=sum(r["attempt"] for r in rows),
                 service_min=sum(r["end"]-r["start"] for r in rows))
    require(score+stats["late_completed"]+len(queue)==len(jobs)
            and stats["repeat_done"] <= len(repeat), "incidence")
    return out, stats
