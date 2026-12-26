import itertools
import json
import math

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model


def _small():
    w, truth = make_world(3, 119)
    w["recent"][:] = 0
    w["consent"][:] = True
    w["digital"][:] = 0.7
    d = model.generate(w, {})
    d["budget"] = 8
    for i, (q, minutes, lift) in enumerate(zip(d["cases"], [5, 4, 4], [0.36, 0.26, 0.26])):
        q.update(
            stage=3,
            prefix=[0, 1, 2],
            age=50 - i,
            p=[0.8, 0.9, 0.75, 0.3],
            actions=[dict(channel="call", wait=0, minutes=minutes, cost=5.0, after=0.3 + lift)],
        )
    return d, truth


def test_greedy_wastes_residual_minutes():
    d, _ = _small()
    assert model.baseline(d, {})["objective"] == pytest.approx(0.36)
    assert model.per_minute(d, {})["objective"] == pytest.approx(0.36)
    assert model.solve(d, {})["objective"] == pytest.approx(0.52)
    clipped = model.solve(d, {"max_dp_cells": 1})
    assert clipped["status"] == "FEASIBLE" and clipped["bound"] >= 0.52
    assert not audit.check(d, clipped, {})


def test_exhaustive_probability_tree_and_monotonicity():
    w, _ = make_world(4, 518)
    w["recent"][:] = 0
    w["consent"][:] = True
    d = model.generate(w, {})
    policies = []
    for choices in itertools.product(*[[None, *q["actions"]] for q in d["cases"]]):
        minutes, gain = 0, 0.0
        for q, a in zip(d["cases"], choices):
            if a is not None:
                k = q["stage"]
                before = q["p"][k:]
                after = [a["after"]] + before[1:]
                gain += math.prod(after) - math.prod(before)
                minutes += a["minutes"]
        policies.append((minutes, gain))
    prev = 0.0
    for budget in range(30):
        d["budget"] = budget
        answer = model.solve(d, {})
        assert not audit.check(d, answer, {})
        assert answer["objective"] == pytest.approx(max(v for t, v in policies if t <= budget))
        assert prev <= answer["objective"] + 1e-10
        prev = answer["objective"]


def test_persisted_invalid_step_and_expired(tmp_path):
    d, _ = _small()
    answer = model.solve(d, {})
    answer["rows"][0]["stage"] = 1
    path = tmp_path / "action.json"
    path.write_text(json.dumps(answer), encoding="utf8")
    assert "mandatory step skipped" in audit.check(
        d, json.loads(path.read_text(encoding="utf8")), {}
    )
    answer = model.solve(d, {})
    d["expiry"] = 48
    assert "outside support window" in audit.check(d, answer, {})


@pytest.mark.parametrize("n,cfg", [(0, {}), (10, {"minutes_per_100": 0}), (50, {"help_scale": 0})])
def test_no_support(n, cfg):
    w, t = make_world(n, 79)
    d = model.generate(w, cfg)
    answer = model.solve(d, {})
    assert answer["rows"] == [] and model.evaluate(d, answer, t, cfg)["kpi"] == 0


def test_scrambled_input_and_no_peeking():
    w, _ = make_world(85, 10)
    other, _ = make_world(85, 10)
    d = model.generate(w, {})
    order = np.arange(84, -1, -1)
    assert model.generate({k: v[order] if k != "rng" else v for k, v in other.items()}, {}) == d
    d["budget"] = -1
    with pytest.raises(ValueError):
        model.solve(d, {})
