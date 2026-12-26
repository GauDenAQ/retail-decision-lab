"""Full-path probabilities and explicit enumerations for interrupted journeys."""
from copy import deepcopy
from itertools import product
from math import fsum, prod

import numpy as np
import pytest

from .checks import config, persisted, plain


def reference(cases, minutes):
    # Baseline is the probability of crossing every remaining gate.
    best = 0.
    for actions in product(*[[None, *row["actions"]] for row in cases]):
        if sum(a["minutes"] for a in actions if a) > minutes:
            continue
        gains = []
        for row, choice in zip(cases, actions):
            if choice is None:
                continue
            pending = row["p"][row["stage"]:]
            gains.append(prod([choice["after"], *pending[1:]]) - prod(pending))
        best = max(best, fsum(gains))
    return best


def test_durable_completion_and_bound_against_enumeration():
    from retail_lab.world import make_world
    from projects.P05 import model
    cfg = {**config(model), "n": 5}
    for seed in [2992, 427, 2000, 958]:
        w, _ = make_world(5, seed)
        w.update(consent=np.ones(5, bool), recent=np.zeros(5, int))
        data = model.generate(w, cfg)
        prior = 0.
        for minutes in (2, 3, 7, 9, 10, 20, 50):
            case = {**data, "budget": minutes}
            expected = reference(case["cases"], minutes)
            exact = model.solve(case, {})
            assert exact["objective"] == pytest.approx(expected)
            assert exact["objective"] >= prior - 1e-9
            prior = expected
            fallback = model.solve(case, {"max_dp_cells": 0})
            assert fallback["objective"] <= expected + 1e-9
            assert fallback["bound"] >= expected - 1e-9
            unit = {"demand": np.ones(5), "sensitivity": np.ones(5)}
            scored = model.evaluate(case, exact, unit, {})
            assert scored["minutes"] <= minutes
            assert scored["kpi"] == pytest.approx(expected)
            assert scored["drop_before_pct"] - scored["drop_after_pct"] == pytest.approx(20*expected)


def test_missing_gate_expiry_minute_and_fee(tmp_path):
    from projects.P05 import model, audit
    sample = dict(id=0, stage=1, prefix=[0], age=48, p=[.7, .2, .5, .4], digital=.25,
                  consent=True, recent=1,
                  actions=[dict(channel="chat", wait=24, minutes=5, cost=6.3, after=.6)])
    data = {"cases": [sample], "budget": 5, "expiry": 72}
    plan = model.solve(data, {})
    assert plan["objective"] == pytest.approx(.08)
    assert model.solve({**data, "budget": 4}, {})["objective"] == 0.
    output = model.evaluate(data, plan, {"demand": [1.], "sensitivity": [1.]}, {})
    assert output["cost_k"] == 6.3 and output["expected_completed"] == pytest.approx(.12)
    assert not audit.check(data, plan, {})
    for k, bad in {"age": 49, "prefix": [], "digital": .249, "consent": False, "recent": 2}.items():
        snapshot = persisted(tmp_path, f"ineligible_{k}.json",
                             {**data, "cases": [{**sample, k: bad}]})
        assert audit.check(snapshot, plan, {})
    skipped = deepcopy(plan)
    skipped["rows"][0]["stage"] = 3
    assert audit.check(plain(data), skipped, {})
