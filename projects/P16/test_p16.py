from copy import deepcopy
from itertools import product

import pytest
from retail_lab.world import make_world
from . import model, audit


def example():
    return dict(
        horizon=6,
        caps=[[5, 2, 1]] * 2,
        projects=[
            dict(id=0, phases=[[5, 1, 1]], requires=[], benefit=0),
            dict(id=1, phases=[[5, 1, 1]], requires=[0], benefit=15),
            dict(id=2, phases=[[5, 1, 1]], requires=[], benefit=5),
        ],
    )


def test_enabling_loss():
    d = example()
    assert model.baseline(d, {})["objective"] == 20
    plan = model.solve(d, {})
    assert plan["objective"] == 50 and plan["status"] == "OPTIMAL"
    assert audit.check(d, plan, {}) == []
    assert model.evaluate(d, plan, {"demand": [1] * 3}, {})["delay_loss"] == 15
    altered = deepcopy(plan)
    altered["rows"][1]["start"] = 0
    assert len(audit.check(d, altered, {})) >= 3
    plan["rows"].append(plan["rows"][0])
    assert audit.check(d, plan, {})


@pytest.mark.parametrize("seed", [0, 1, 2, 11, 28, 91])
def test_exhaustive(seed):
    d = model.generate(make_world(4, seed)[0], {})
    optimum = 0
    for t in product(range(-1, 4), repeat=4):
        effort = [[0] * 3 for _ in range(4)]
        score = 0
        for i, p in enumerate(d["projects"]):
            q = t[i]
            if q < 0:
                continue
            if q + len(p["phases"]) > 4 or any(
                t[j] < 0 or t[j] + len(d["projects"][j]["phases"]) > q for j in p["requires"]
            ):
                break
            for k, loads in enumerate(p["phases"]):
                for a, v in enumerate(loads):
                    effort[q + k][a] += v
                score -= loads[0]
            score += p["benefit"] * (6 - q - len(p["phases"]))
        else:
            if all(x <= y for a, b in zip(effort, d["caps"]) for x, y in zip(a, b)):
                optimum = max(optimum, score)
    plan = model.solve(d, {})
    assert plan["objective"] == optimum
    assert not audit.check(d, plan, {})
    d["projects"].reverse()
    assert model.solve(d, {})["rows"] == plan["rows"]
    d["caps"][0][1] += 1
    assert model.solve(d, {})["objective"] >= optimum


def test_empty_timeout_and_cut():
    d = example()
    fallback = model.solve(d, {"seconds": 0})
    assert fallback["status"] == "TIME_LIMIT_FEASIBLE" and not audit.check(d, fallback, {})
    d["caps"][1] = [0, 0, 0]
    assert model.solve(d, {})["objective"] == 20
    d["caps"][0] = [0, 0, 0]
    assert model.solve(d, {})["rows"] == []
    d["projects"] = []
    assert model.solve(d, {})["objective"] == 0


@pytest.mark.parametrize("change", ["id", "start", "phase", "cycle", "bound", "score"])
def test_tamper(change):
    data = example()
    p = model.solve(data, {})
    if change == "id":
        p["rows"][1]["id"] = False
    if change == "start":
        p["rows"][1]["start"] = -1
    if change == "phase":
        data["projects"][0]["phases"][0][1] = -1
    if change == "cycle":
        data["projects"][0]["requires"] = [1]
    if change == "bound":
        p["bound"] = 1
    if change == "score":
        p["objective"] = float("nan")
    assert audit.check(data, p, {})
