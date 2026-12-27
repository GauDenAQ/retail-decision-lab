"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""
from copy import deepcopy
from fractions import Fraction
from math import comb

import numpy as np
import pytest

from . import DEV, boundary, frontier, review
from .book import FIXED


def test_integer_likelihood_matches_binomial():
    probs = [Fraction(1,8),Fraction(1,2),Fraction(3,4)]
    values = np.array([[0.,1.,5.],[1.,2.,3.],[4.,3.,2.]])
    for n in (1,4,9):
        for k in range(n+1):
            mass = [comb(n,k)*p**k*(1-p)**(n-k) for p in probs]
            means = [sum(w*int(x) for w,x in zip(mass,col))/sum(mass) for col in values.T]
            exact,full = boundary.posterior([float(p) for p in probs],n,k,values,[0,2])
            assert exact == [means[0],means[2]]
            assert np.allclose(full,list(map(float,means)),atol=1e-15,rtol=0)


def toy():
    # A single K switches action. Two neighboring weights straddle 1e-9 in the
    # reference. Moving the posterior by less than 1e-10 shifts the diagnostic.
    left = np.zeros((1,145),dtype=int)
    right = left.copy()
    right[0,2] = 1
    values = np.zeros((1,len(FIXED)))
    q = .625
    cost = FIXED[1]*(1-q)
    old = float((cost+9.60e-10)/q)
    values[0,1] = (cost+1.02e-9)/q
    ref = dict(seed=0,k=2,actions=[0,1],means_hex=[0.0.hex(),old.hex()])
    return dict(ref=ref,values=values,p=[.5],means=np.tile(values,(145,1)),
                lottery=[frontier.Rule(.5,r) for r in (left,right)],
                weights=[.5,.5+2**-48],ties=1)


def test_both_diagnostics_are_required():
    d = toy()
    edge = boundary.inspect(**d)
    assert edge["reference"]["count"] == 0
    assert edge["current"]["count"] == 1
    assert edge["current"]["sides"] == [0]
    for bad in [0,True,1.,2]:
        with pytest.raises(ValueError,match="edge_ties"):
            boundary.inspect(**dict(d,ties=bad))


def test_perturbed_crossing_is_not_excused():
    d = toy()
    d["lottery"][1].action[0,1] = 1
    with pytest.raises(ValueError,match="number of menu switches"):
        boundary.inspect(**d)
    d = toy()
    d["ref"]["k"] += 1
    with pytest.raises(ValueError,match="switch identity"):
        boundary.inspect(**d)
    d = toy()
    d["ref"]["means_hex"][1] = (d["values"][0,1]+1e-8).hex()
    with pytest.raises(ValueError,match="integer likelihood"):
        boundary.inspect(**d)
    d = toy()
    d["weights"][1] += 2**-48
    with pytest.raises(ValueError,match="adjacent"):
        boundary.inspect(**d)
    d = toy()
    d["values"][0,14] = d["values"][0,1]
    d["means"][2,14] = d["values"][0,1]
    with pytest.raises(ValueError,match="third candidate"):
        boundary.inspect(**d)
    d = toy()
    d["values"][0,1] += 2e-9
    d["means"][2,1] = d["values"][0,1]
    d["ref"]["means_hex"][1] = float(d["values"][0,1]).hex()
    with pytest.raises(ValueError,match="exact threshold"):
        boundary.inspect(**d)


def test_sealed_and_current_fields_compared_separately():
    saved = review.read(review.HERE/"evidence.json")
    actual = deepcopy(saved)
    actual["details"][1]["plan"]["edge_ties"] = 0
    edges = [dict(seed=seed, current=dict(count=a["plan"]["edge_ties"]),
                  reference=dict(count=b["plan"]["edge_ties"]))
             for seed,a,b in zip(DEV,actual["details"],saved["details"],strict=True)]
    before = deepcopy(actual)
    assert boundary.compare(actual,saved,edges) == 0.
    assert before == actual
    for obj in (actual,saved):
        for bad in (2,False,None):
            bad_result = deepcopy(obj)
            bad_result["details"][0]["plan"]["edge_ties"] = bad
            with pytest.raises(ValueError,match="edge_ties"):
                boundary.compare(bad_result if obj is actual else actual,
                                 bad_result if obj is saved else saved,edges)
    with pytest.raises(ValueError,match="incomplete"):
        boundary.compare(actual,saved,edges[:-1])
    actual["details"][1]["plan"]["cells"] -= 1
    with pytest.raises(ValueError,match="cells"):
        boundary.compare(actual,saved,edges)
    before["comparisons"]["primary"]["mean"] += 1.01e-6
    with pytest.raises(ValueError,match="primary/mean"):
        boundary.compare(before,saved,edges)


def test_archived_counts_follow_from_pinned_binary64_inputs():
    refs = boundary.reference(review.HERE/"edge_reference.json",review.sha,review.read)
    decisions = review.read(review.SRC/"decisions.json")["records"]
    details = review.read(review.HERE/"evidence.json")["details"]
    for rec,d in zip(decisions,details,strict=True):
        ref = refs[rec["seed"]]
        values = [float.fromhex(x) for x in ref["means_hex"]]
        levels = [.25+.75*w for w in rec["proof"]["weights"]]
        stats = boundary.measure(values,ref["actions"],levels)
        assert stats["count"] == d["plan"]["edge_ties"]
    assert review.sha(review.HERE/"evidence.json") == review.EVIDENCE
    with pytest.raises(ValueError,match="changed tie reference"):
        boundary.reference(review.HERE/"examples.json",review.sha,review.read)
