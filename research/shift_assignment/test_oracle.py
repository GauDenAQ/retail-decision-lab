"""Integer, schedule-order and finite probability checks independent of planners."""

from fractions import Fraction
from itertools import product
from random import Random

from . import api, market, nominal, plan
from .audit import Replay


def tiny(probe):
    rng = Random(19701 + probe % 30)
    m = 1 + probe % 3
    n = 2 + probe % 4
    staff = [dict(region=j // 2, skills=[0, 1] if j % 2 == 0 else [1]) for j in range(m)]
    jobs = [dict(id=i, region=rng.randrange(2) if m == 3 else 0, skill=rng.randrange(2),
                 minutes=rng.choice([10, 15, 20, 25]), value=rng.randrange(0, 26) * 1000,
                 previous=rng.choice([None, *range(m)]), switch=rng.choice([0, 9000, 20000]),
                 due=rng.choice([0, 15, 20, 30, 40, 50, 80])) for i in range(n)]
    return dict(jobs=jobs, staff=staff, cut=0, horizon=50, extra=5 * (probe % 2),
                change_fee=6000, queue_fee=8000 if probe % 4 else 0, late_pct=probe * 7 % 101,
                prior=[[0]] + [[] for _ in range(m - 1)] if jobs[0]["region"] == 0
                else [[] for _ in range(m)], locked=[], absent=[0] if probe % 11 == 0 else [])


def exhaustive(p):
    """Try every order on every worker, then compute gross minus costs at the end."""
    dr = p["cut"]
    excluded = set()
    ready = [dr for _ in p["staff"]]
    for i, j, start, known in p["locked"]:
        excluded.add(i)
        if known is None:
            ready[j] = start + p["jobs"][i]["minutes"] + 5
    prior = {i: j for j, r in enumerate(p["prior"]) for i in r}
    ids = [i for i in range(len(p["jobs"])) if i not in excluded]
    lines = [[] for _ in p["staff"]]
    best = -10**20
    count = 0

    def rec(k):
        nonlocal best, count
        if k < len(ids):
            rec(k + 1)
            i = ids[k]
            job = p["jobs"][i]
            for j, s in enumerate(p["staff"]):
                if (j in p["absent"] or job["skill"] not in s["skills"]
                        or job["region"] != s["region"]):
                    continue
                for index in range(len(lines[j]) + 1):
                    lines[j].insert(index, i)
                    rec(k + 1)
                    lines[j].pop(index)
            return
        total = 0
        whom = {}
        for j, line in enumerate(lines):
            t = ready[j]
            for i in line:
                q = p["jobs"][i]
                t += q["minutes"] + p["extra"]
                if t + 5 > p["horizon"]:
                    return
                total += q["value"]
                if t > q["due"]:
                    total -= q["value"] * p["late_pct"] // 100
                if q["previous"] not in (None, j):
                    total -= q["switch"]
                whom[i] = j
        for i in ids:
            if i not in whom:
                total -= p["queue_fee"]
            if i in prior and whom.get(i) != prior[i]:
                total -= p["change_fee"]
        count += 1
        best = max(best, total)

    rec(0)
    return count, best


def check_tiny():
    total = closed = 0
    examples = [market.golden(k)[0] for k in ("deadline", "spill", "locked")]
    examples += [tiny(k) for k in range(30)]
    for p in examples:
        count, optimum = exhaustive(p)
        total += count
        decisions, proof, _ = api.decide(p)
        assert decisions["reference"]["nominal"] == optimum
        for d in decisions.values():
            assert d["nominal"] <= optimum <= d["ceiling"]
            assert (d["status"] == "BOUND_MET") == (d["nominal"] == d["ceiling"])
        validator = Replay(p, [q["minutes"] for q in p["jobs"]])
        assert validator.ceiling(proof) >= optimum
        b = plan.Board(p)
        other = nominal.certificate(b, [i * 3_550_123 for i in range(b.n)])
        assert validator.ceiling(other) >= optimum
        closed += int(decisions["reference"]["status"] == "BOUND_MET")
    return len(examples), total, closed


def test_tiny_all_assignments_and_sequences():
    cases, count, _ = check_tiny()
    assert cases == 33 and count > 200


def _expectation(p, routes):
    """Enumerate all five equiprobable draws per job, conditioning on an active job."""
    pending = set(range(len(p["jobs"]))) - {v[0] for v in p["locked"]}
    booked = {i: j for j, r in enumerate(p["prior"]) for i in r}
    total = count = 0
    for draws in product([-5, 0, 0, 0, 5], repeat=len(p["jobs"])):
        free = [p["cut"]] * len(p["staff"])
        valid = True
        for i, j, a, z in p["locked"]:
            possible = a + p["jobs"][i]["minutes"] + draws[i]
            if z is None:
                if possible <= p["cut"]:
                    valid = False
                free[j] = possible
            elif z != possible:
                valid = False
        if not valid:
            continue
        score, finished = 0, {}
        for j, line in enumerate(routes):
            now = free[j]
            for i in line:
                job = p["jobs"][i]
                length = job["minutes"] + p["extra"]
                if now + length + 5 <= p["horizon"]:
                    now += length + draws[i]
                    score += job["value"]
                    if now > job["due"]:
                        score -= job["value"] * p["late_pct"] // 100
                    if job["previous"] not in (j, None):
                        score -= job["switch"]
                    finished[i] = j
        for i in pending:
            if i not in finished:
                score -= p["queue_fee"]
            if i in booked and booked[i] != finished.get(i):
                score -= p["change_fee"]
        total += score
        count += 1
    return Fraction(total, count)


def test_expectation_matches_exhaustive_probability_tree():
    p, _ = market.golden("locked")
    p["absent"] = []
    p["jobs"][1]["due"] = 40
    # At t=15, a duration-15 completion would have been seen. P(20)=3/4, P(25)=1/4.
    b = plan.Board(p)
    assert b.start_mass[0] == {20: 45, 25: 15}
    r = ((1,), ())
    assert b.expected(r) == _expectation(p, r)
    for name in ("deadline", "locked", "spill"):
        p, _ = market.golden(name)
        b = plan.Board(p)
        for d in api.decide(p)[0].values():
            assert b.expected(plan.ordered(d["routes"])) == _expectation(p, d["routes"])
