"""Fast checks using development data and independent enumeration."""
from itertools import product
import json
import numpy as np
import pytest

from .market import market, features, COST, MODES, N, audit, boundary, Totals
from .policy import optimal, randomize, allocate
from .__main__ import parameters, assignment, DEV, TEST, ROOT, develop


@pytest.mark.parametrize("seed", range(8))
def test_enumerate(seed):
    g = np.random.default_rng(8592+seed)
    values = g.integers(-4, 30, (6, 2))
    ok = g.random(6) < .85
    cap, sessions = [(7, 1), (0, 0), (30, 6), (4, 1), (10, 2), (6, 0), (9, 2), (5, 1)][seed]
    labels = optimal(values, ok, cap, sessions)
    def score(plan):
        return sum(int(values[i, a-1]) for i, a in enumerate(plan) if a)
    brute = [p for p in product(range(3), repeat=6)
             if all(ok[i] or a == 0 for i, a in enumerate(p))
             and p.count(2) <= sessions and p.count(1)+5*p.count(2) <= cap]
    assert tuple(labels) in brute
    assert score(labels) == max(map(score, brute))


def test_caps():
    ones = np.ones((N, 2))
    ok = np.ones(N, bool)
    a = optimal(ones*np.array([1, 8]), ok)
    assert (a == 1).sum() == 100 and (a == 2).sum() == 20
    assert not optimal(-ones, ok).any()
    assert not optimal(ones, ~ok).any()
    for b, s in ((-1, 1), (7, 21), (201, 20), (True, 2), (1, .5)):
        with pytest.raises(ValueError):
            optimal(ones, ok, b, s)
    with pytest.raises(ValueError):
        optimal(ones*np.nan, ok)


def test_lottery_and_failure_modes():
    x, _ = market(DEV[0])
    eligible = np.ones(N, bool)
    a = randomize(DEV[0], eligible)
    assert np.bincount(a).tolist() == [155, 75, 20]
    b = randomize(DEV[0], x.eligible)
    assert np.array_equal(b, a*x.eligible)
    assert COST[b].sum() <= 1750000
    assignment(x, b)
    for invalid in (b.astype(float), b-3, b+3, np.full(N, 2), np.zeros(N+1, int)):
        with pytest.raises(ValueError):
            assignment(x, invalid)


def test_as_of_and_accounts():
    x, z, b, books, reserve = market(DEV[1], keep=True)
    draw, released = boundary(b, reserve)
    assert (b.current[:, -1]+released-draw+b.term[:, -1]-released == reserve).all()
    late = b.seen > 0
    assert late.any()
    for k in ("orders", "deposits", "returns", "current", "term", "internal"):
        getattr(b, k)[late] += 100000000
    y = features(b, x.eligible, x.region, x.digital)
    assert all(np.array_equal(u, v) for u, v in zip(x, y))
    with pytest.raises(ValueError):
        audit(b, reserve)
    assert (z.active == z.active[:, :1]).all()
    assert np.any((z.balances[:, 1] == z.balances[:, 0]) &
                  (z.demand_balance[:, 1] != z.demand_balance[:, 0]))
    assert round(50000*365/(.02*90)) == 10138889


def test_regimes():
    model, base = parameters()
    assert base == "simple"
    x, z = market(DEV[-1])
    plans = allocate(x, model)
    for a in plans.values():
        assignment(x, a)
    for mode in MODES:
        y, v = market(DEV[-1], mode)
        assert all(np.array_equal(u, w) for u, w in zip(x, y))
        if mode == "expire":
            assert (v.post_balance == v.post_balance[:, :1]).all()
        if mode == "reverse":
            pair = z.value(.02)+v.value(.02)
            assert np.max(pair[:, 1:]-pair[:, :1]) < 0
        _, fake = market(DEV[-1], mode, null=True)
        for r in [0, .01, .02]:
            gross = fake.value(r)+COST
            assert np.allclose(gross, gross[:, :1], atol=1e-6, rtol=0)


def test_training_rebuild():
    lock = json.loads((ROOT/"lock.json").read_bytes())
    fitted, _ = develop()
    assert not set(DEV) & set(TEST)
    for k in ("response", "retention"):
        assert np.allclose(fitted[k], lock[k], rtol=1e-5, atol=1e-3)
    assert fitted["dev"] == lock["dev"]
    assert fitted["control"] == max(("simple", "sales", "p11", "retain"),
                                     key=lock["dev"].get)
