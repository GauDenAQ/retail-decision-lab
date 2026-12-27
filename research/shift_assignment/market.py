"""Public inputs, the event at the cut and hidden paired duration draws."""

from __future__ import annotations

from hashlib import sha256
import json

import lab  # Load the same package path and numerical thread policy as P07.
import numpy as np
from projects.P07 import model as p07
from retail_lab.world import make_world


NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCHEMA = "shift-assignment/1"
UNIT = "đồng mô phỏng / ca"
SIZES = {"smoke": (48, 8), "small": (144, 12), "standard": (288, 24)}
SCENARIOS = ("base", "absence", "slowdown", "cluster")
METHODS = ("baseline", "p07", "reference", "candidate")
DEVELOPMENT = range(19701, 19731)
WEIGHTS = ((-5, 1), (0, 3), (5, 1))


def encode(x) -> bytes:
    return json.dumps(x, allow_nan=False, ensure_ascii=False,
                      sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(x) -> str:
    return sha256(encode(x)).hexdigest()


def draw(seed, profile):
    """Generate P07 work. Return raw jobs, staff and two PRIVATE noise arrays."""
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError("Expected an integer seed in [0, 2147483647]")
    if type(profile) is not str or profile not in SIZES:
        raise ValueError("Unknown profile")
    n, m = SIZES[profile]
    world, truth = make_world(n, seed)
    raw = p07.generate(world, {"jobs_per_staff": n // m, "shift_minutes": 360})
    jobs = [dict(q, value=round(1000 * float(q["value"])),
                 switch=round(1000 * float(q["switch"]))) for q in raw["jobs"]]
    staff = [dict(region=s["region"], skills=s["skills"]) for s in raw["staff"]]
    offsets = [-5, 0, 0, 0, 5]
    sample = [offsets[int(u)] for u in truth["rng"].integers(5, size=n + 4)]
    return jobs, staff, sample[:n], sample[n:]


def announce(jobs, staff, horizon):
    """P07's deterministic greedy planner before opening any duration outcome."""
    data = p07.from_jobs(jobs, [dict(s, minutes=horizon) for s in staff])
    routes = [[] for _ in staff]
    for row in p07.greedy(data, {})["rows"]:
        routes[row["staff"]].append(row["id"])
    for route in routes:
        route.sort(key=lambda i: (jobs[i]["due"], i))
    return routes


def prepare(seed, scenario="base", profile="small"):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    jobs, staff, jitter, common = draw(seed, profile)
    prior = announce(jobs, staff, 360)
    locked = []
    times = {}
    for j, route in enumerate(prior):
        clock = 0
        for i in route:
            if clock >= 125:
                break
            times[i] = jobs[i]["minutes"] + jitter[i]
            end = clock + times[i]
            locked.append([i, j, clock, end if end <= 125 else None])
            clock = end
    extra = 5 if scenario in ("slowdown", "cluster") else 0
    for i, job in enumerate(jobs):
        if i not in times:
            noise = common[job["region"]] if scenario == "cluster" else jitter[i]
            times[i] = job["minutes"] + extra + noise
    p = dict(cut=125, horizon=360, extra=extra,
             absent=list(range(4)) if scenario == "absence" else [],
             change_fee=6000, queue_fee=8000, late_pct=40, jobs=jobs,
             staff=staff, prior=prior, locked=locked)
    return p, [times[i] for i in range(len(jobs))]


def golden(name):
    """Hand cases plus the realized durations. No intervention depends on these."""
    def job(i, duration, due, value, skill=0, owner=None):
        return dict(id=i, region=0, skill=skill, minutes=duration, due=due,
                    value=value * 1000, previous=owner, switch=18000)

    p = dict(cut=0, horizon=55, extra=0, absent=[], change_fee=0,
             queue_fee=0, late_pct=40, staff=[dict(region=0, skills=[0])],
             prior=[[0, 1]], locked=[])
    if name == "deadline":
        return dict(p, jobs=[job(0, 20, 15, 100), job(1, 20, 20, 75)]), [20, 20]
    if name == "locked":
        p.update(cut=15, horizon=70, change_fee=6000, queue_fee=8000,
                 jobs=[job(0, 20, 30, 80, 0, 0), job(1, 20, 35, 70, 1, 0),
                       job(2, 40, 65, 50, 2, 0)],
                 staff=[dict(region=0, skills=[0, 1, 2]), dict(region=0, skills=[1])],
                 prior=[[0, 1], []], locked=[[0, 0, 0, None]], absent=[0])
        return p, [20, 20, 40]
    if name == "spill":
        return dict(p, horizon=60, jobs=[job(0, 25, 60, 100), job(1, 30, 55, 50)],
                    prior=[[1, 0]]), [30, 25]
    raise ValueError("Unknown hand case")
