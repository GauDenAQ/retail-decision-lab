"""Independent temporal, numerical, calibration and allocation checks for retention."""
from copy import deepcopy
from itertools import product
from math import fsum

import numpy as np
import pytest

from .checks import config, plain, persisted


def test_future_and_delayed_outcomes_do_not_move_coefficients():
    from projects.P10 import learning
    history = learning.randomized_history(np.random.default_rng(9921), 900, 1.2)
    # One late training record, one late validation record. Both must be masked
    # even though their event timestamps remain in the relevant date range.
    history["observed"][4] = -150
    history["observed"][-1] = 5
    model = learning.train(history)
    altered = deepcopy(history)
    altered["x"][[4, -1]] *= -200.
    altered["y"][[4, -1]] = 1. - altered["y"][[4, -1]]
    second = learning.train(altered)
    assert plain(second) == plain(model)
    for arm, d in enumerate(model["diagnostics"]):
        assert d["last_training_label"] < d["first_valid_event"]
        assert d["last_valid_label"] <= 0
        index = ((history["event"] >= -420) & (history["event"] <= -300) &
                 (history["observed"] < -190) & (history["arm"] == arm))
        x, y = history["x"][index], history["y"][index]
        coefficients = model["weights"][arm]
        # First-order optimality, without importing the fitting helper.
        residual = 1. / (1. + np.exp(-x @ coefficients)) - y
        gradient = x.T @ residual + np.array([.01] + [d["ridge"]] * 6) * coefficients
        assert np.max(np.abs(gradient)) < 1e-6
    invalid = deepcopy(history)
    invalid["observed"][2] = invalid["event"][2] + 89
    with pytest.raises(ValueError):
        learning.train(invalid)


def test_brier_and_ece_match_hand_calculation():
    from projects.P10.learning import calibration
    p = np.array([.1, .1, .5, .8, 1.])
    y = np.array([1, 0, 1, 0, 1])
    checked = calibration(p, y)
    assert checked["brier"] == pytest.approx((.81 + .01 + .25 + .64) / 5.)
    assert checked["ece"] == pytest.approx((.8 + .5 + .8) / 5.)
    assert sum(r["n"] for r in checked["bins"]) == 5


def test_policy_enum_and_no_effect_penalty(tmp_path):
    from projects.P10 import model, audit
    from retail_lab.world import make_world
    cfg = {**config(model), "n": 6, "min_decline": 0., "budget_per_profile": 1.9,
           "history_size": 750, "unit_cost": 5}
    w, truth = make_world(6, 3333)
    w.update(consent=np.array([True] * 5 + [False]), activity=np.full(6, .42),
             recent=np.array([0, 0, 1, 0, 2, 0]), digital=np.array([.1, .9, .3, .8, .2, .9]))
    data = model.generate(w, cfg)
    result = model.solve(data, cfg)
    feasible = []
    for choice in product((0, 1, 2), repeat=6):
        chosen = [(i, a) for i, a in enumerate(choice) if a]
        if len(chosen) > 2:
            continue
        if any(not data["consent"][i] or data["recent"][i] > 1 or
               data["previous"][i] < .42 for i, _ in chosen):
            continue
        value = fsum((data["prediction"][i, a] - data["prediction"][i, 0]) *
                     (70. + min(200., data["spend"][i] * .009)) - 5 for i, a in chosen)
        feasible.append(value)
    assert result["objective"] == pytest.approx(max(feasible))
    assert 0 < len(result["rows"]) <= 2
    assert not audit.check(plain(data), plain(result), cfg)
    fake = deepcopy(result)
    fake["rows"][0]["day"] = 3
    assert audit.check(plain(data), persisted(tmp_path, "retention_wrong_day.json", fake), cfg)
    null = model.evaluate(data, result, deepcopy(truth), {**cfg, "effect": 0.})
    assert null["kpi"] == -result["spent"]
    assert null["incremental_realized"] == null["expected_sustained_gain"] == 0.
    assert null["unnecessary"] == len(result["rows"])
    worse = {**cfg, "shock": -2.}
    assert model.solve(data, worse)["rows"] == result["rows"]
    bad = model.evaluate(data, result, deepcopy(truth), worse)
    assert bad["kpi"] < 0 and bad["harmful"] > 0
