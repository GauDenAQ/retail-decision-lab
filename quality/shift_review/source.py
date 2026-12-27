"""Independent source reconstruction. Only the generic synthetic world is shared."""
from fractions import Fraction
import numpy as np

from src.retail_lab.world import make_world

from . import DEV, SCENES, require

HAND = ("deadline", "spill", "locked")
SIZES = {"small":(144,12), "smoke":(48,8), "standard":(288,24)}


def hand(name):
    """Three written cases from the development protocol."""
    def job(i, minutes, due, value, owner=None, skill=0):
        return dict(id=i, minutes=minutes, due=due, value=1000*value, switch=18000,
                    previous=owner, region=0, skill=skill)
    common = dict(cut=0, extra=0, absent=[], change_fee=0, queue_fee=0, late_pct=40,
                  staff=[dict(region=0, skills=[0])], locked=[])
    if name == "deadline":
        jobs = [job(0,20,15,100), job(1,20,20,75)]
        return dict(common, horizon=55, jobs=jobs, prior=[[0,1]]), [20,20]
    if name == "spill":
        jobs = [job(0,25,60,100), job(1,30,55,50)]
        return dict(common, horizon=60, jobs=jobs, prior=[[1,0]]), [30,25]
    require(name == "locked", "unknown hand case")
    jobs = [job(0,20,30,80,0), job(1,20,35,70,0,1), job(2,40,65,50,0,2)]
    staff = [dict(region=0, skills=[0,1,2]), dict(region=0, skills=[1])]
    return dict(common, horizon=70, cut=15, jobs=jobs, staff=staff, prior=[[0,1],[]],
                locked=[[0,0,0,None]], absent=[0], change_fee=6000, queue_fee=8000), [20,20,40]


def agenda(jobs, staff):
    """Benefit per minute ordered as an exact rational. Fees are in VND."""
    edges = []
    for i, task in enumerate(jobs):
        for j, person in enumerate(staff):
            if task["region"] != person["region"] or task["skill"] not in person["skills"]:
                continue
            gain = task["value"] - (task["switch"] if task["previous"] not in (None,j) else 0)
            if gain > 0:
                edges.append((-Fraction(gain, task["minutes"]), -gain, i, j))
    taken = set()
    room = [360]*len(staff)
    routes = [[] for _ in staff]
    for _, _, i, j in sorted(edges):
        if i not in taken and jobs[i]["minutes"] <= room[j]:
            taken.add(i)
            room[j] -= jobs[i]["minutes"]
            routes[j].append(i)
    return [sorted(line, key=lambda i:(jobs[i]["due"], i)) for line in routes]


def freeze(jobs, prior, jitter, cut=125):
    locked = []
    for j, route in enumerate(prior):
        time = 0
        for i in route:
            if time >= cut:
                break
            until = time + jobs[i]["minutes"] + jitter[i]
            locked.append([i,j,time,None if until > cut else until])
            time = until
    return locked


def create(seed, scene, profile):
    if profile == "gold":
        require(seed is None, "unexpected seed")
        return hand(scene)
    require(type(seed) is int and seed in DEV and profile in SIZES and scene in SCENES,
            "outside public development")
    require(profile == "small" or seed == DEV[0], "resource case")
    size, people = SIZES[profile]
    world, _ = make_world(size, seed)
    rng = world["rng"]
    staff = []
    for j in range(people):
        skill = int(rng.integers(3))
        single = rng.random() < .62
        staff.append(dict(region=j%4, skills=[skill] if j >= 4 and single else [0,1,2]))
    jobs = []
    for i in range(size):
        region = int(world["region"][i])
        skill = 2 if world["deposit"][i] > 0 else int(world["limit"][i] > 0)
        length = int(rng.choice([15,20,30,40])) + 5*skill
        value = 20 + 48*world["activity"][i] + 12*world["segment"][i] + 20*skill
        old = int(rng.choice(list(range(region, people, 4)))) if rng.random() < .7 else None
        jobs.append(dict(id=i, region=region, skill=skill, minutes=length,
                         due=int(rng.choice([160,300,480])), value=round(1000*float(value)),
                         previous=old, switch=18000))
    prior = agenda(jobs, staff)
    # Make the hidden duration stream from the fourth spawned child independently.
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(3,)))
    offsets = np.array([-5,0,0,0,5])[rng.integers(5, size=size+4)].tolist()
    locked = freeze(jobs, prior, offsets)
    started = {t[0] for t in locked}
    delay = 5 if scene in ("slowdown", "cluster") else 0
    durations = []
    for i, task in enumerate(jobs):
        shared = scene == "cluster" and i not in started
        noise = offsets[size+task["region"]] if shared else offsets[i]
        durations.append(task["minutes"]+noise+(0 if i in started else delay))
    absent = list(range(4)) if scene == "absence" else []
    problem = dict(cut=125, horizon=360, extra=delay, absent=absent, change_fee=6000,
                   queue_fee=8000, late_pct=40, jobs=jobs, staff=staff, prior=prior, locked=locked)
    return problem, durations
