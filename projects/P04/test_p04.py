from copy import deepcopy
from itertools import product

import pytest

from retail_lab.world import make_world

from . import audit, model


def test_enumeration_and_relaxation():
    for seed in range(24):
        w, t = make_world(5, seed)
        d = model.generate(w, dict(review_pct=20, capital_each=330, loss_each=80, region_share=70))
        choices = [
            [None] + [j for j, o in enumerate(d["offers"]) if o["id"] == i] for i in range(5)
        ]

        def value(js):
            rows = [d["offers"][j] for j in js if j is not None]
            if (
                sum(o["capital"] for o in rows) > d["capital_cap"]
                or sum(o["loss"] for o in rows) > d["loss_cap"]
                or sum(o["action"] == "review" for o in rows) > d["reviews"]
                or any(
                    sum(o["capital"] for o in rows if o["region"] == r) > d["region_cap"]
                    for r in range(4)
                )
            ):
                return -1
            return sum(o["net"] for o in rows)

        best = max(map(value, product(*choices)))
        assert model.solve(d, {})["objective"] == pytest.approx(best)
        lp = model.solve(d, {"exact_limit": 0})
        assert lp["objective"] <= best + 1e-7 <= lp["bound"] + 1e-6
        assert model.solve(dict(d, loss_cap=2 * d["loss_cap"]), {})["objective"] >= best - 1e-6


def test_eligibility_and_limits():
    w, t = make_world(80, 67)
    w["limit"][:] = 0
    assert not model.generate(w, {})["offers"]
    w, t = make_world(800, 72)
    d = model.generate(w, dict(capital_each=0, review_pct=0))
    assert not model.solve(d, {})["rows"]
    with pytest.raises(ValueError):
        model.generate(w, dict(low=-0.4))
    with pytest.raises(ValueError):
        model.solve({**d, "reviews": -1}, {})
    assert model.solve(model.generate(make_world(0, 0)[0], {}), {})["objective"] == 0


def test_double_loss_and_bad_limits():
    w, t = make_world(240, 432)
    d = model.generate(w, {})
    choice = model.solve(d, {})
    assert not audit.check(d, choice, {})
    bad = deepcopy(d)
    j = next(r["offer"] for r in choice["rows"] if bad["offers"][r["offer"]]["loss"] > 0)
    bad["offers"][j]["net"] -= bad["offers"][j]["loss"]
    assert "credit arithmetic" in audit.check(bad, choice, {})
    assert audit.check(dict(d, reviews=0), choice, {})
    bad = deepcopy(choice)
    bad["rows"] *= 2
    assert audit.check(d, bad, {})


def test_shock_and_timeout():
    w, t = make_world(680, 478)
    d = model.generate(w, {})
    plan = model.solve(d, dict(seconds=0))
    assert plan["status"] == "TIME_LIMIT_FEASIBLE" and not audit.check(d, plan, {})
    base = model.evaluate(d, plan, t, {})
    shock = model.evaluate(d, plan, t, dict(pd_shock=3, funding_shock=0.04))
    assert shock["realized_loss"] > base["realized_loss"]
    assert shock["kpi"] < base["kpi"]
    assert all(row["label"].startswith("Mời rà soát") for row in model.candidates(d, plan, {}))


def test_order_and_groups():
    w, t = make_world(124, 66)
    d = model.generate(w, {})
    flipped = {k: v[::-1] if k != "rng" else v for k, v in w.items()}
    assert model.generate(flipped, {}) == d
    w["segment"][:] = 0
    assert model.generate(w, {})["offers"] == d["offers"]
