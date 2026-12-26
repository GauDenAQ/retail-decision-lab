"""Closed-form and piecewise linear references for empirical portfolio CVaR."""
import copy
from math import fsum

import numpy as np
import pytest

from .checks import plain, persisted


def binary_market(penalty=.3, fee=0., loss_limit=.11):
    return dict(keys=[(0, 0, 0), (1, 0, 1)], pre=[.08, .10],
                loss=np.array([[.10, .01], [.01, .10]]), old=[.5, .5],
                settings=dict(product_max=1., cell_max=1., region_max=1., min_short=1.,
                              loss_limit=loss_limit, fee=fee, alpha=.5, fund=1000.,
                              penalty=penalty, seconds=2.))


@pytest.mark.parametrize("penalty,fee,expected_first", [(.3, 0., .5), (.1, 0., 0.), (.1, 4., .5)])
def test_analytic_two_assets(penalty, fee, expected_first):
    from projects.P08 import model, audit
    data = binary_market(penalty, fee)
    # For x in [0, .5], normalized objective has slope -.02 + .09*penalty + .01*fee.
    # On the right side every term has negative slope. Hence x=0 or x=.5.
    answer = model.solve(data, {})
    assert answer["status"] == "OPTIMAL"
    x = answer["rows"][0]["weight"]
    assert x == pytest.approx(expected_first)
    expected = (45 - 20*x - penalty * (55 + 90 * abs(x - .5)) - fee * 10 * abs(x - .5))
    assert answer["objective"] == pytest.approx(expected)
    assert not audit.check(plain(data), plain(answer), {})


def test_scenario_cap_infeasibility_and_fractional_tail():
    from projects.P08 import model
    assert model.cvar(np.array([4., 1., 9., 9., 14.]), .5) == pytest.approx((14 + 9 + 4.5)/2.5)
    assert model.cvar([.11, .11, .11], .99) == pytest.approx(.11)
    impossible = binary_market(loss_limit=.054)
    result = model.solve(impossible, {})
    assert result["status"] == "INFEASIBLE"
    assert result["rows"] == []
    with pytest.raises(ValueError):
        model.baseline(impossible, {})
    borderline = binary_market(loss_limit=.055)
    assert model.solve(borderline, {})["rows"][0]["weight"] == pytest.approx(.5)


def test_full_allocation_manual_score_and_tampering(tmp_path):
    from projects.P08 import model, audit
    from retail_lab.world import make_world
    w, truth = make_world(21, seed=1183)
    cfg = dict(alpha=.9, fee=1.2, correlation=.87)
    data = model.generate(w, cfg)
    answer = model.solve(data, cfg)
    rows = answer["rows"]
    weights = [row["weight"] for row in rows]
    assert sum(weights) == pytest.approx(1.)
    assert all(-1e-9 <= var <= .10 + 1e-9 for var in weights)
    losses = sorted((fsum(wi * x for wi, x in zip(weights, line)) for line in data["loss"]),
                    reverse=True)
    worst = (losses[0] + losses[1] + .1*losses[2]) / 2.1
    fee = fsum(max(0., wi - 1/24) for wi in weights) * .012
    spread = fsum(wi * p for wi, p in zip(weights, data["pre"])) - sum(losses)/21
    assert answer["objective"] == pytest.approx(10000. * (spread - fee - .45 * worst))
    altered = copy.deepcopy(answer)
    altered["rows"][0]["asset"] = 1
    assert audit.check(plain(data), persisted(tmp_path, "forged_asset.json", altered), cfg)
    # Forecast scenario generation must not depend on a held-out correlation shock.
    w2, _ = make_world(21, seed=1183)
    changed = model.generate(w2, {**cfg, "correlation": .01})
    assert plain(model.solve(changed, cfg)["rows"]) == plain(rows)
    first = model.evaluate(data, answer, copy.deepcopy(truth), cfg)
    second = model.evaluate(changed, answer, copy.deepcopy(truth), cfg)
    assert first["cvar"] != pytest.approx(second["cvar"])
