import copy

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit
from . import model as m


def test_hand():
    assert m.cvar([1, 2, 4, 10], 0.625) == pytest.approx(8)
    assert m.cvar([-1, -1, -1], 0.92) == pytest.approx(-1)
    assert m.cvar([0, 1, 2, 3], 0.5) == pytest.approx(2.5)


def test_frontier():
    w, _ = make_world(65, 122)
    d = m.generate(w, {})
    prior = 1e8
    for risk in [0, 0.4, 1, 2]:
        d["settings"]["penalty"] = risk
        opt = m.solve(d, {})
        assert opt["objective"] >= m.baseline(d, {})["objective"] - 1e-6
        assert audit.check(d, opt, {}) == []
        assert audit.check(d, {**opt, "objective": opt["objective"] + 1}, {})
        stats = m.performance(d, np.array([r["weight"] for r in opt["rows"]]), d["loss"])
        assert stats["cvar"] <= prior + 1e-6
        prior = stats["cvar"]


def test_no_arbitrage():
    w, _ = make_world(24, 303)
    d = m.generate(w, {})
    d["pre"][:] = 0.05
    d["loss"][:] = 0.02
    assert m.solve(d, {})["objective"] == pytest.approx(210.0)
    d["settings"]["cell_max"] = 0.01
    assert m.solve(d, {})["status"] == "INFEASIBLE"
    with pytest.raises(ValueError):
        m.baseline(d, {})


def test_rare_shock():
    w, t = make_world(400, 544)
    d = m.generate(w, {"correlation": 0.97})
    bad = copy.deepcopy(t)
    a = m.solve(d, {})
    high = m.evaluate(d, a, t, {})
    d["settings"]["correlation"] = 0.0
    low = m.evaluate(d, a, bad, {})
    assert high["cvar"] > low["cvar"]
