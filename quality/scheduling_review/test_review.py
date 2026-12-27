"""Mutations, constructive edge cases and tiny exact controls."""
from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from research.scheduling import certificate, solver

from . import NOTICE
from .proof import review
from .replication import WORKER, source, summarize
from .tiny import challenge, check


def ledger():
    raw = [(0, 0, 0, 300, 1), (0, 1, 1, 325, 2),
           (1, 0, 0, 180, 0), (2, 2, 0, -20, 0),
           (3, 1, 1, 50, 0), (4, 0, 0, 400, 1), (5, 0, 2, 45, 1)]
    offers = [dict(client=i, product=k, region=0, minutes=0 if c else 12+4*k,
                   reserve=b, gain=v, channel=c) for i,k,c,v,b in raw]
    staff = [dict(region=0, skills=[0,1,2], minutes=20), dict(region=0, skills=[0], minutes=24)]
    p = dict(n=6, budget=3, capacity=[3,1,1], offers=offers, staff=staff,
             prior=[[0,1],[2,0],[3,0],[4,None],[5,0]], blocked=[4], penalties=[80,15,10])
    # +325-15 for replacing, +180-10 for relocation, -20 kept,
    # -80 dropped, no penalty from blocked client 4, +45 for new client 5.
    # Uniform zero prices give 310+180-20+50+45.
    r = dict(rows=[[1,None],[2,1],[3,0],[6,None]], proof=dict(budget=0,capacity=[0]*3,staff=[0,0]),
             score=425, ceiling=565, status="FEASIBLE", strategy="manual")
    return p,r


def test_direct_accounting():
    p,r = ledger()
    v = certificate.verify(p,r)
    d = review(p,r,report=v)
    assert r["score"] <= d["upper"] == v["secondary_ceiling"] == 565


@pytest.mark.parametrize("field,value", [
    ("score",426),("score",425.0),("ceiling",564),("ceiling",566),("status","BOUND_MET"),
    ("strategy","invalid name"),("rows",[[1,None],[5,0]]),("rows",[[0,0],[1,None]]),
    ("rows",[[3,1]]),("rows",[[2,0],[3,0]]),("rows",[[3,False]]),("rows",[[False,0]]),
    ("rows",[[1,0]]),("rows",[[1,None],[4,None]]),("rows",[[6,None],[1,None]]),
    ("rows",[[6,None],[6,None]])])
def test_result_mutation(field,value):
    p,r = ledger()
    r[field] = value
    for fn in (certificate.verify, review):
        with pytest.raises(ValueError):
            fn(p,r)


def digital(n=6):
    offers = [dict(client=i,product=0,channel=1,minutes=0,gain=100,region=0,reserve=1)
              for i in range(n)]
    p = dict(n=n,staff=[],offers=offers,budget=n,capacity=[0,1,0],prior=[],penalties=[0]*3,blocked=[])
    r = dict(score=100,ceiling=n*100,rows=[[0,None]],strategy="manual",status="FEASIBLE",
             proof=dict(budget=0,capacity=[0]*3,staff=[]))
    return p,r


def test_partition_without_planner():
    p,r = digital()
    def tree(k=0):
        if k == 3:
            return dict(upper=300, proof=r["proof"])
        return dict(split=k, take=dict(upper=100, proof=r["proof"]), skip=tree(k+1))
    t = tree()
    v = certificate.verify(p,r,t)
    d = review(p,r,t,v)
    assert d["split"] == 300 and d["upper"] == 100 and v["proved"]
    assert d["leaves"][-1]["dp"] == "closed"
    blank = dict(r,rows=[],score=0)
    fresh = certificate.verify(p,blank,t)
    assert not review(p,blank,t,fresh)["proved"]
    with pytest.raises(ValueError):
        review(p,blank,t,v)
    assert not review(p, r, cap=1)["proved"]
    assert not certificate.verify(p,r,limit=1)["proved"]


@pytest.mark.parametrize("mutation", ["missing", "false", "extra", "repeat", "too_deep", "unavailable",
                                      "negative", "huge", "wrong_length", "bool", "loose", "tight"])
def test_tree_mutation(mutation):
    p,r = digital()
    yes = dict(upper=100,proof=deepcopy(r["proof"]))
    no = dict(upper=500,proof=deepcopy(r["proof"]))
    node = dict(split=0,take=yes,skip=no)
    if mutation == "missing":
        del node["take"]
    elif mutation == "false":
        node["split"] = False
    elif mutation == "extra":
        node["label"] = 1
    elif mutation == "repeat":
        node["skip"] = dict(split=0,take=yes,skip=no)
    elif mutation == "too_deep":
        for j in range(4,0,-1):
            no = dict(split=j,take=yes,skip=no)
        node["skip"] = no
    elif mutation == "unavailable":
        node["take"] = dict(split=1,take=yes,skip=no)
    elif mutation == "negative":
        no["proof"]["budget"] = -1
    elif mutation == "huge":
        yes["proof"]["capacity"][1] = 10**18 + 1
    elif mutation == "wrong_length":
        yes["proof"]["staff"].append(0)
    elif mutation == "bool":
        yes["proof"]["capacity"][1] = True
    elif mutation == "loose":
        no["upper"] += 1
    else:
        no["upper"] -= 1
    for fn in (certificate.verify, review):
        with pytest.raises(ValueError):
            fn(p,r,node)


def test_phony_call_split_and_secondary_summary():
    p,r = ledger()
    for fn in (certificate.verify,review):
        with pytest.raises(ValueError):
            fn(p,r,dict(split=0, take={}, skip={}))
    fake = certificate.verify(p,r)
    fake.update(proved=True,secondary_ceiling=r["score"])
    fake["leaves"][0]["reason"] = "enumerated"
    with pytest.raises(ValueError):
        review(p,r,report=fake)


def test_limits_are_not_infeasibility():
    p,r = digital()
    v = certificate.verify(p,r,limit=1)
    assert v["leaves"][0]["reason"] == "state_limit" and not v["proved"]
    assert review(p,r,report=v)["proved"]  # Reviewer DP closes the cap-limited branch.


def test_negative_floor_and_large_price():
    p,r = digital(2)
    p.update(capacity=[0,0,0], budget=1, prior=[[1,None]], penalties=[7,1,1])
    r.update(rows=[], score=-7, status="BOUND_MET", ceiling=-7)
    r["proof"]["budget"] = 999_999
    assert review(p,r,report=certificate.verify(p,r))["proved"]  # floor(-6.000001)
    p["budget"] = 10**11
    r["proof"]["budget"] = 10**18
    r.update(status="FEASIBLE", ceiling=10**23 - 7)
    assert review(p,r,report=certificate.verify(p,r))["proved"]


def test_staff_relaxation_can_remain_open():
    p,r = digital(2)
    for o in p["offers"]:
        o.update(product=1, channel=0, minutes=16)
    p.update(capacity=[2,0,0],staff=[dict(region=0,skills=[1],minutes=31)])
    r["proof"]["staff"] = [0]
    r["rows"] = [[0,0]]
    assert not review(p,r,report=certificate.verify(p,r))["proved"]
    assert r["score"] == 100 and p["staff"][0]["minutes"] < 2*16


def test_earlier_miss_and_locked_counterexample():
    before = challenge(False)
    assert before["before_fill"] == 200_000
    assert before["v1"]["score"] == before["optimum"] == 299_500
    after = challenge(True)
    assert after["indices"] == [1,150]
    assert after["v0"] == after["optimum"] == 10_074_999
    assert after["v1"]["score"] == 5_200_000
    assert not after["secondary"]["proved"] and not after["dp"]["proved"]


def test_independent_tiny():
    out = check(70)
    assert out["counts"]["optimal"] == 70
    assert out["counts"]["negative"] > 0


def test_solver_imports_not_required_in_checker(monkeypatch):
    p,r = digital()
    def fail(*args, **kwargs):
        raise AssertionError("Called optimizer or secondary auditor")
    monkeypatch.setattr(certificate, "verify", fail)
    monkeypatch.setattr(solver, "run", fail)
    assert review(p,r)["proved"]


def test_fallback_without_stale_witness(monkeypatch):
    p,r = digital()
    trace = {"split": 10, "before_fill": 0}
    def fail(c,t,**kwargs):
        t["split"] = 0
        raise RuntimeError("test cancellation")
    monkeypatch.setattr(solver, "_candidate", fail)
    x = solver.run(p,stats=trace)
    assert trace["fallback"] == "RuntimeError" and x["score"] == r["score"]
    tree = solver.witness(x,trace)
    assert "split" not in tree
    review(p,x,tree,certificate.verify(p,x,tree))


def test_integrity_and_recomputed_summaries():
    raw = (WORKER / "development.json").read_bytes().replace(b"\r\n", b"\n")
    report = source(raw)
    assert source(raw.replace(b"\n",b"\r\n")) == report
    edited = deepcopy(report)
    edited["rows"][0]["v0"]["seconds"][0] += 900
    with pytest.raises(ValueError, match="measurements"):
        source(json.dumps(edited).encode())
    expected = dict(small="ef23af60fcb8f200582137b3b47495f8069b5c28c74498cf30bc11a8d4edc133",
                    independent="3297386aa4a8be7952f8d8772d710ac50b183ef721068fbd7fca2ff91f76bc05")
    for name, digest in expected.items():
        saved = Path(__file__).with_name(name+".json").read_bytes().replace(b"\r\n", b"\n")
        assert sha256(saved).hexdigest() == digest
        data = json.loads(saved)
        assert data["disclaimer"] == NOTICE
        if name == "independent":
            assert data["summary"] == summarize(data["rows"],report)
            assert len(data["rows"]) == 30
            for observed, expected_row in zip(data["rows"], report["rows"], strict=True):
                for key in ("profile","case","seed","input_sha256"):
                    assert observed[key] == expected_row[key]
                for key in ("v0","v1"):
                    assert observed[key] == expected_row[key]["hash"]
                assert observed["dp"]["proved"] or not expected_row["verification"]["proved"]


def test_guard_estimate():
    from .fallback import simulate
    by_profile = simulate()
    assert sum(len(item["additional_v0"]) for item in by_profile.values()) == 6
    assert sum(item["wins"] for item in by_profile.values()) == 6
    assert sum(item["ties"] for item in by_profile.values()) == 24
    assert sum(item["slower"] for item in by_profile.values()) == 8


def test_time_only_change_needs_external_fingerprint():
    from research.scheduling import benchmark
    saved = source()
    edited = deepcopy(saved)
    for row in edited["rows"]:
        row["v1"]["seconds"] = [x*7 for x in row["v1"]["seconds"]]
    edited["summary"] = benchmark.summarize(edited["rows"])
    assert edited["summary"] != saved["summary"]
    assert all(benchmark._untimed(a) == benchmark._untimed(b)
               for a,b in zip(saved["rows"],edited["rows"], strict=True))
    with pytest.raises(ValueError, match="measurements"):
        source(json.dumps(edited).encode())

