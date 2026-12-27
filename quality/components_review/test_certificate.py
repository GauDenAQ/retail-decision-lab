"""Deliberately altered certificates from the secondary proof generator."""

from copy import deepcopy
from itertools import product

import pytest

from . import certificate as c, fixtures as f, mixed, oracle


@pytest.mark.parametrize("problem", [f.overlap, f.bridge, f.disjoint])
def test_prices_and_primal_match_cartesian_oracle(problem):
    p = problem()
    best = oracle.exact(p)[1]
    r = mixed.build(p)
    assert c.verify(p, r)["exact"]
    assert r["score"] == best
    for bad in (
        dict(r, score=False),
        dict(r, score=r["score"] - 1),
        dict(r, rows=[]),
        dict(r, rows=r["rows"] + r["rows"][:1]),
        dict(r, upper=r["upper"] - 1),
        dict(r, problem="0" * 64),
        dict(r, tree={}),
        dict(r, nodes=1),
    ):
        with pytest.raises(ValueError):
            c.verify(p, bad)
    with pytest.raises(ValueError):
        c.verify(dict(p, budget=p["budget"] + 1), r)


def test_nonuniform_costs_and_unavailable_workers():
    assert c.patterns(f.worker(11)) == (0, {})
    cap, w = c.patterns(f.worker(29))
    assert (cap, w) == (3, {12: 1, 16: 2, 20: 2})
    for minutes in range(61):
        cap, w = c.patterns(f.worker(minutes))
        assert (
            max(
                a * w.get(12, 0) + b * w.get(16, 0) + d * w.get(20, 0)
                for a in range(6)
                for b in range(4)
                for d in range(4)
                if a * 12 + b * 16 + d * 20 <= minutes
            )
            == cap
        )


def test_branch_coverage_and_independent_prices():
    # Two incompatible options, each costing the full budget.
    p = f.sms([(7, 3), (7, 5)], 7)
    skip = [0] * 4
    model = c.matrix(p)
    leaf = {"prices": skip}
    _, k = model.options[0]
    _, j = model.options[1]
    subtree = dict(k=j, include={}, exclude=leaf)
    tree = dict(k=k, include=subtree, exclude=leaf)
    record = dict(problem=c.stamp(p), rows=[[1, None]], score=5, upper=5, tree=tree)
    assert c.verify(p, record) == dict(score=5, upper=5, nodes=5, exact=True)
    for bad in (
        dict(tree, k=True),
        dict(tree, k=0),
        dict(tree, k=-1),
        dict(tree, exclude={}),
        dict(tree, include=dict(subtree, k=k)),
        dict(k=k, include=subtree),
        dict(tree, exclude={"prices": [0, -1, 0, 0]}),
        dict(tree, exclude={"prices": [False] * 4}),
        dict(tree, exclude={"prices": [0] * 3}),
    ):
        with pytest.raises(ValueError):
            c.verify(p, dict(record, tree=bad))
    # Valid but weaker proof from a zero-price relaxation.
    bigger = deepcopy(record)
    bigger.update(tree=leaf, upper=8)
    assert not c.verify(p, bigger)["exact"]


@pytest.mark.parametrize("minutes,job,ncuts", [(29, 2, 4), (37, 1, 10), (30, 2, 0), (40, 1, 0)])
def test_named_cuts_preserve_every_feasible_schedule(minutes, job, ncuts):
    p = f.sms([(0, 1)] * 8, 0)
    p.update(
        capacity=[8, 0, 0],
        staff=[f.worker(minutes)],
        offers=[f.offer(i, 0, 3 + i, 0, job if i >= 4 else 0) for i in range(8)],
    )
    z = c.matrix(p)
    cuts = list(c.individual_cuts(p, z.pair))
    assert len(cuts) == ncuts
    for opts in product(*z.options):
        used = sum(p["offers"][z.pair[k][0]]["minutes"] for k in opts if z.pair[k])
        if used <= minutes:
            assert all(sum(row.get(k, 0) for k in opts) <= cap for cap, row in cuts)


def test_named_worker_limits_forbid_fractional_long_call():
    p = f.sms([(0, 1)] * 3, 0)
    p.update(
        capacity=[3, 0, 0],
        staff=[f.worker(29)],
        offers=[f.offer(i, 0, 5, 0, 2 if i == 0 else 0) for i in range(3)],
    )
    z = c.matrix(p)
    half_weight = [0] * len(z.pair)
    for (skip, take), weight in zip(z.options, (1, 2, 0), strict=True):
        half_weight[take] = weight
        half_weight[skip] = 2 - weight

    # All standard constraints pass when a 12-minute call and half a 20-minute
    # call are booked on that day. Only the named cover rules out this pattern.
    def used(j):
        return sum(w * req[j] for req, w in zip(z.requirements, half_weight, strict=True))

    assert all(used(j) <= 2 * z.capacity[j] for j in range(6))
    assert any(used(j) > 2 * z.capacity[j] for j in range(6, len(z.capacity)))
