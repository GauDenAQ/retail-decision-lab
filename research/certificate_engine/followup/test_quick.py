"""Do not confuse an invocation of the workforce relaxation with a proof."""

from random import Random

import pytest

from dispatch.test_audit_oracle import tiny
from research.portfolio_solver.cases import remote
from ..limits import Limits
from ..test_certificate import all_plans
from ..verify import _plan, assemble, normalize
from . import quick


def test_quick_vs_exhaustive_with_worker_prices():
    rng = Random(18_700)
    for seed in range(43_001, 43_701):
        p = tiny(seed)
        universe = list(all_plans(p))
        optimum = max(v for v, _ in universe)
        _, rows = rng.choice(universe)
        prices = dict(budget=rng.randint(0, 7) * 10**6 + 11,
                      capacity=[rng.randint(0, 6) * 10**6 for _ in range(3)],
                      staff=[rng.randint(0, 5) * 10**6 for _ in p["staff"]])
        x = _plan(p, rows, prices)
        r = quick.prove(p, x, limits=Limits(seconds=0))
        summary = quick.verify(p, x, r)
        assert summary["best_score"] <= optimum <= summary["upper"]
        known = quick.first_opinion(p, x, limit=quick.PAGE)
        assert quick.obstruction(p, x) == known["proved"]


def test_independent_rejection(monkeypatch):
    p = remote([(2, 5), (3, 4)], 4)
    x = []
    initial = normalize(p, x)
    r = assemble(p, x, initial, None, dict(method="screen"), 0)

    def forbid(*a, **kw):
        raise AssertionError("Checker must not ask the screen for an answer")

    monkeypatch.setattr(quick, "first_opinion", forbid)
    with pytest.raises(ValueError, match="Unproved workforce"):
        quick.verify(p, x, r)
    x = [[0, None]]
    r = assemble(p, x, normalize(p, x), None, dict(method="screen"), 5)
    assert quick.verify(p, x, r)["upper"] == 5
