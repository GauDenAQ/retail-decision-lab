"""Additional coverage for the exploratory price-grid extension."""
from copy import deepcopy
from dataclasses import replace
from itertools import product
import inspect

import numpy as np
import pytest

from ..dates import prepare
from ..test_dates import tiny
from . import batch, model, proof, review


@pytest.fixture(scope="module")
def fixture():
    q, due = tiny(), np.array([1,17,2,24])
    pair = model.build(q,due)
    review.coefficients(q,due,*pair)
    return pair


@pytest.mark.parametrize("k",[0,1])
def test_small_exact_even_without_lp_prices(fixture,k):
    m = fixture[k]
    cert, bound = model.relaxation(m)
    other = dict(mix=[.25]*4,charges=[0]*4,fraction=[.5]*len(m.X))
    best = -np.inf
    count = 0
    for order in product(range(10),repeat=4):
        js = [9*g+i-1 for g,i in enumerate(order) if i]
        if np.all(m.use[:,js].sum(axis=1)<=m.caps):
            best = max(best,m.score(js))
            count += 1
    assert count>20
    for prices in (cert,other):
        result = proof.solve(m,prices,())
        assert result["closed"] and best == pytest.approx(result["objective"],abs=1e-7)
        assert best <= bound+1e-7 and bound <= result["upper"]+1e-7
        rows = m.rows(result["columns"])
        proof.verify(m,rows,best,prices)
        assert review.split_check(m,rows,best,prices)[0] > 0


def test_better_feasible_solution_rejects_omission(fixture):
    m = fixture[1]
    cert, _ = model.relaxation(m)
    assert proof.solve(m,cert,())["objective"]>0
    with pytest.raises(ValueError,match="better feasible"):
        proof.verify(m,[],0.,cert)
    with pytest.raises(ValueError,match="Better feasible"):
        review.split_check(m,[],0.,cert)
    with pytest.raises(ValueError,match="budget"):
        proof.examine(m,cert,(),budget=0)


@pytest.mark.parametrize("key,value",[("mix",0.0),("charges",-1.0),
                                      ("fraction",1.0001),("fraction",np.nan)])
def test_invalid_prices(fixture,key,value):
    m = fixture[1]
    cert, _ = model.relaxation(m)
    cert[key] = [value]*len(cert[key])
    with pytest.raises(ValueError):
        proof.verify(m,[],0.,cert)
    with pytest.raises(ValueError):
        review.split_check(m,[],0.,cert)


def test_checker_covers_every_column_and_budget(fixture):
    pooled, daily = fixture
    for sel in ["X","price","use","W"]:
        bad = getattr(daily,sel).copy()
        bad.flat[-1] += 1
        with pytest.raises(ValueError):
            review.coefficients(tiny(),np.array([1,17,2,24]),pooled,
                                replace(daily,**{sel:bad}))
    with pytest.raises(ValueError,match="Group"):
        daily.score((0,6))
    with pytest.raises(ValueError,match="Resource"):
        daily.score((8,17,26,35))
    with pytest.raises(ValueError,match="Key type"):
        daily.columns([dict(group=False,months=3,bp=10)])


def test_audit_without_solving_and_rejects_forged_forecast(monkeypatch):
    assert tuple(inspect.signature(batch.fit).parameters)==("m","old_plan")
    assert tuple(inspect.signature(model.build).parameters)==("q","due")
    row = batch.inputs()[0]
    actual = batch.measure(row)
    def stop(*args):
        raise RuntimeError("Must not use solver")
    monkeypatch.setattr(model,"relaxation",stop)
    monkeypatch.setattr(proof,"solve",stop)
    assert actual == batch.measure(row,actual["plans"])
    bad = deepcopy(actual["plans"])
    bad["bucket"]["objective"] += .01
    with pytest.raises(ValueError,match="Wrong forecast"):
        batch.measure(row,bad)


def test_labels_cannot_change_the_proposal(monkeypatch):
    row = batch.inputs()[0]
    before = batch.measure(row)
    monkeypatch.setattr(batch, "evaluate", object())  # only the separate fit interface is run
    prior = batch.original(row)
    _,q,due,hidden = prepare(row["seed"])
    hidden["demand"][:] = 0
    hidden["sensitivity"][:] = 0
    for k,m in zip(batch.NAMES,model.build(q,due)):
        assert batch.fit(m,prior[k]) == before["plans"][k]

