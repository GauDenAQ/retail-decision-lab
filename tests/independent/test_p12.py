"""Independent product enumeration and operating characteristics of the planned looks."""
from copy import deepcopy
from itertools import product
from math import ceil, erfc, sqrt

import pytest
from scipy.special import ndtri

from .checks import config, plain, persisted


def menu(data, cfg, g):
    result = [({"segment": g, "pairs": 0, "days": 0, "looks": 0}, 0., 0)]
    for looks in (1, 2):
        for n in range(20, 1 + 240 // looks, 20):
            days = ceil(n / data["capacity"][g])
            cost = data["day_cost"][g] * days + n * data["unit_cost"][g]
            if days * looks > cfg["max_days"] or cost * looks > cfg["budget_k"]:
                continue
            alpha = cfg["alpha"] / (3 * looks)
            cutoff = -ndtri(alpha)
            difference = data["effect"][g]
            offset = difference / (data["sd"][g] * sqrt(2 / n))
            success = erfc((cutoff - offset) / sqrt(2)) / 2.
            harm = erfc((cutoff + offset) / sqrt(2)) / 2.
            sales = data["traffic"][g] * difference
            expected = 0.
            alive = 1.
            for visit in range(1, looks+1):
                expected += alive * (n * difference - cost)
                expected += alive * success * sales * (90 - days * visit)
                alive *= 1 - success - harm
            plan = {"segment": g, "pairs": n * looks, "days": days * looks, "looks": looks}
            result.append((plan, expected, cost * looks))
    return result


def test_null_tail_and_bonferroni():
    from projects.P12.design import power
    for looks in (1, 2):
        alpha = .05 / (3 * looks)
        cutoff = -ndtri(alpha)
        probability, continued = power(0., 3.5, 100, cutoff)
        assert probability == pytest.approx(alpha)
        assert continued == pytest.approx(1. - 2 * alpha)
        positive_release = probability * (1. + (looks-1) * continued)
        assert 1. - (1.-positive_release)**3 <= .05
        p, c = power(1., 3.5, 100, cutoff)
        negative, c2 = power(-1., 3.5, 100, cutoff)
        assert p + c + negative == pytest.approx(1.)
        assert c == pytest.approx(c2)


@pytest.mark.parametrize("patch", [
    {}, {"budget_k": 0}, {"budget_k": 99}, {"budget_k": 100}, {"max_days": 6},
    {"effect_scale": -1.}, {"effect_scale": 0.}, {"alpha": .001},
])
def test_portfolio_grid_and_guardrails(patch):
    from projects.P12 import model, audit
    from retail_lab.world import make_world
    w, truth = make_world(80, 17353)
    cfg = {**config(model), **patch}
    data = model.generate(w, cfg)
    menus = [menu(data, cfg, i) for i in range(3)]
    totals = [(sum(item[1] for item in items), sum(item[2] for item in items))
              for items in product(*menus)]
    value, negative_cost = max((v, -c) for v, c in totals if c <= cfg["budget_k"])
    plan = model.solve(data, cfg)
    assert plan["status"] == "OPTIMAL"
    assert plan["objective"] == pytest.approx(value, abs=1e-6)
    assert -negative_cost == plan["committed"]
    assert not audit.check(plain(data), plain(plan), cfg)
    result = model.evaluate(data, plan, truth, cfg)
    assert result["expected_spent_k"] <= result["max_spent_k"] <= plan["committed"]
    assert result["oracle_regret_k"] >= -1e-8
    if cfg["effect_scale"] <= 0. or not cfg["budget_k"]:
        assert plan["committed"] == result["kpi"] == result["null_fwer"] == 0


def test_second_block_and_later_outcomes_after_stopping(tmp_path):
    import numpy as np
    from projects.P12 import model, audit
    from retail_lab.world import make_world
    w, truth = make_world(80, 81736)
    cfg = {**config(model), "replications": 15000}
    data = model.generate(w, cfg)
    # Three paths: stop for gain, stop for harm, continue and succeed.
    period = ceil(20 / data["capacity"][0])
    rows = [dict(segment=0, pairs=40, days=2*period, looks=2)]
    normals = np.zeros((3, 3, 12))
    normals[:, 0, 0] = [10., -10., 0.]
    normals[:, 0, 1] = [-10., 10., 10.]
    first = model.simulate(data, rows, cfg, np.zeros(3), normals)
    assert first["release"][:, 0].tolist() == [True, False, True]
    assert first["stopped"][:, 0].tolist() == [True, True, False]
    assert first["days"][:, 0].tolist() == [period, period, 2*period]
    altered = normals.copy()
    altered[:2, 0, 1] *= -1
    second = model.simulate(data, rows, cfg, np.zeros(3), altered)
    assert plain(first) == plain(second)
    adaptive = model.interim(data, cfg)
    answer = model.evaluate(data, adaptive, truth, cfg)
    # Check the actual simulation against the exact probability of any launch
    # under the global null, with a 5-standard-error deterministic tolerance.
    release = cfg["alpha"] / 6.
    active = sum(r["looks"] == 2 for r in adaptive["rows"])
    expected = 1. - (1. - (release + (1. - 2*release)*release))**active
    sd = sqrt(expected*(1.-expected) / cfg["replications"])
    assert abs(answer["null_fwer"] - expected) <= 5*sd
    bad = deepcopy(adaptive)
    bad["rows"][0]["looks"] = 3
    assert audit.check(plain(data), persisted(tmp_path, "unauthorized_look.json", bad), cfg)
