import numpy as np
import pytest

from .__main__ import DEV, TEST, parameters
from .market import COST, N, market
from .policy import optimal, basis
from .pilot import SEEDS, draw, learn, batch


def test_pair_protocol():
    model, _ = parameters()
    seed = DEV[0]
    x, z = market(seed)
    full = optimal(basis(x)@model.response, x.eligible)
    a, pos, neg, pre = draw(x, full, seed)
    assert len(set(pos) | set(neg)) == 2*len(pos)
    assert np.array_equal(full[pos], full[neg])
    assert (a[pos] > 0).all() and not a[neg].any()
    assert (a == 2).sum() <= 10 and COST[a].sum() <= 1000000
    # The estimator cannot see control outcomes of treated individuals.
    with pytest.raises(ValueError):
        learn(z.value(.02), pre, pos, neg)
    observed = z.value(.02)[np.arange(N), a]
    diff = (observed-pre)[pos] - (observed-pre)[neg]
    sig = learn(observed, pre, pos, neg)
    assert sig["adjusted"] == pytest.approx(diff.mean())
    assert sig["cautious"] <= sig["adjusted"]
    assert not (set(SEEDS) & (set(TEST) | set(DEV)))


def test_unobserved_future_cannot_change_expansion():
    model, _ = parameters()
    rows = {(r["case"], r["rule"]): r for r in batch(DEV[0], model)}
    for c, m in rows:
        row = rows[c, m]
        if m == "never":
            assert row["net"] == row["hurt"] == row["cost"] == 0
        if m not in ("never", "immediate"):
            assert row["trial_net"] == rows[c, "trial_only"]["net"]
            assert row["trial_hurt"] == rows[c, "trial_only"]["hurt"]
            if row["expand"] == 0:
                assert row["net"] == row["trial_net"]
                assert row["hurt"] == row["trial_hurt"]
        if c in ("stable", "adverse"):
            other = "loss" if c == "stable" else "rebound"
            for k in ("signal", "expand", "trial_net", "trial_hurt"):
                assert row[k] == rows[other, m][k]
