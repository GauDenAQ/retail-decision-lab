"""Independent development controls. No access to any pre-existing sample lists."""

from __future__ import annotations

import itertools
from collections import Counter
from random import Random
from time import perf_counter

from dispatch import audit, market, optimizer
from dispatch.test_optimizer import random_campaign

from . import certificate, solver
from .benchmark import DISCLAIMER
from .test_scheduler import digital_problem, tied


def varied(seed):
    rng = Random(seed)
    n = rng.randint(3, 16)
    p = digital_problem(
        [(rng.randint(1, 50) if rng.random() < .72 else rng.randint(220, 500),
          rng.randint(1, 500)) for _ in range(n)], rng.randint(150, 1100))
    p["capacity"][1] = rng.randint(1, n)
    p["prior"] = [[j, None] for j in range(n) if rng.random() < .4]
    p["blocked"] = sorted(rng.sample(range(n), rng.randint(0, n // 3)))
    p["penalties"] = [rng.randint(0, 200), 60, 10]
    return p


def plain(p):
    allowed = [j for j in range(p["n"]) if j not in p["blocked"]]
    return max(
        sum(p["offers"][j]["gain"] for j in ids)
        - sum(p["penalties"][0] for j, _ in p["prior"] if j in allowed and j not in ids)
        for k in range(p["capacity"][1] + 1)
        for ids in itertools.combinations(allowed, k)
        if sum(p["offers"][j]["reserve"] for j in ids) <= p["budget"])


def controls():
    for label, size in (("mixed", 2500), ("digital", 700)):
        counts = Counter()
        for seed in range(size):
            if label == "mixed":
                p = random_campaign(seed, 1 if seed < 1250 else 80_000_000)
                oracle = audit.oracle(p)
            else:
                p = varied(seed)
                oracle = plain(p)
            tr = {}
            x = solver.run(p, stats=tr)
            tree = solver.witness(x, tr)
            v = certificate.verify(p, x, tree)
            if not x["score"] <= oracle <= v["secondary_ceiling"] <= v["split_ceiling"] <= x["ceiling"]:
                raise ArithmeticError((label, seed))
            counts["optimal"] += x["score"] == oracle
            counts["met"] += x["status"] == "BOUND_MET"
            counts["proved"] += v["proved"]
            counts["branch"] += "branches" in tr
            counts["fallback"] += "fallback" in tr
            prior = sum(p["offers"][j]["client"] not in p["blocked"] for j, _ in p["prior"])
            low = -p["penalties"][0] * prior
            blank = dict(x, rows=[], score=low, status="BOUND_MET" if low == x["ceiling"] else "FEASIBLE")
            if certificate.verify(p, blank, tree, limit=512)["secondary_ceiling"] < oracle:
                raise ArithmeticError("Blank schedule falsely certified")
        print(label, size, dict(counts), flush=True)


def components():
    p = tied()
    for name, method in (("v0", optimizer.solve), ("menus", solver.solve)):
        x = method(p)
        audit.audit(p, x)
        print(name, x["score"], x["ceiling"], x["strategy"], flush=True)
    for profile, seed in (("smoke", 7021), ("small", 7025), ("standard", 7021)):
        p, source = market.eligible(seed, profile)
        for name, settings in (("v0", {}), ("full_lp", {"full": True}),
                               ("no_branch", {"branch": 0}), ("no_split", {"weight_limit": 0}),
                               ("no_joint", {"polish": False}), ("v1", {})):
            tr = {}
            start = perf_counter()
            x = optimizer.solve(p) if name == "v0" else solver.run(p, stats=tr, **settings)
            elapsed = perf_counter() - start
            audit.audit(p, x)
            market.source_check(p, source, x["rows"])
            tree = None if name == "v0" else solver.witness(x, tr)
            v = certificate.verify(p, x, tree)
            print(profile, seed, name, x["score"], x["ceiling"], v["split_ceiling"],
                  v["secondary_ceiling"], f"{elapsed:.4f}s", tr.get("lp_columns"), flush=True)


if __name__ == "__main__":
    print(DISCLAIMER)
    controls()
    components()
