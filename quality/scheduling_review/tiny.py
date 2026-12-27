"""Fresh development controls. Do not call dispatch.audit.oracle."""
from __future__ import annotations

import json
from collections import Counter
from hashlib import sha256

from dispatch import optimizer
from research.scheduling import certificate, solver

from . import NOTICE
from .cases import all_pairs, enumerate_all, instance, trap
from .proof import require, review


def challenge(exchange):
    p = trap(exchange)
    best, ids = all_pairs(p)
    old = optimizer.solve(p)
    review(p, old)
    trace = {}
    r = solver.run(p, stats=trace)
    tree = solver.witness(r, trace)
    v = certificate.verify(p, r, tree)
    d = review(p, r, tree, v)
    require(old["score"] <= best <= old["ceiling"], "invalid old solution")
    require(r["score"] <= best <= min(v["secondary_ceiling"], d["upper"]), "invalid bound")
    return dict(budget=p["budget"], optimum=best, indices=list(ids), v0=old["score"],
                v1=r, secondary=v, dp=d, before_fill=trace.get("before_fill"))


def check(count=3200):
    h = sha256()
    c = Counter()
    reasons = Counter()
    for index in range(count):
        p = instance(index)
        initial = json.dumps(p, sort_keys=True)
        best, _, size = enumerate_all(p)
        tr = {}
        r = solver.run(p, stats=tr)
        tree = solver.witness(r, tr)
        v = certificate.verify(p, r, tree)
        d = review(p, r, tree, v)
        require(r["score"] <= best <= min(v["secondary_ceiling"],d["upper"])
                <= v["split_ceiling"] <= r["ceiling"], f"oracle disagreement {index}")
        c.update(dict(problems=1, schedules=size, optimal=int(r["score"] == best),
                      contract=int(r["status"] == "BOUND_MET"), secondary=int(v["proved"]),
                      dp=int(d["proved"]), partition=int("split" in tree),
                      fallback=int("fallback" in tr), negative=int(best < 0)))
        reasons.update(leaf["dp"] for leaf in d["leaves"])
        # Degrade the incumbent to empty. A proof must remain safe.
        blank = -p["penalties"][0]*sum(p["offers"][j]["client"] not in p["blocked"]
                                      for j, _ in p["prior"])
        plain = dict(r,score=blank,rows=[],status="BOUND_MET" if blank == r["ceiling"] else "FEASIBLE")
        w = certificate.verify(p, plain, tree, limit=256)
        z = review(p, plain, tree, w)
        require(blank <= best <= min(w["secondary_ceiling"],z["upper"]), f"empty plan {index}")
        c["strictly_suboptimal_empty"] += blank < best
        h.update(json.dumps([p,best,size,r,tree,v,d,w,z],sort_keys=True,separators=(",", ":")).encode())
        require(json.dumps(p, sort_keys=True) == initial, "input changed")
    return dict(disclaimer=NOTICE, unit="đồng dự báo trong 30 ngày", counts=dict(c), leaves=dict(reasons),
                digest=h.hexdigest(), regression=challenge(False), exchange=challenge(True))

