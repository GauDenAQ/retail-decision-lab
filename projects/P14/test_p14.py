"""Small direct search and checks for capacity, distance and fairness."""

from copy import deepcopy
from itertools import combinations, product
from math import isclose

import pytest
import numpy as np

from retail_lab.world import make_world

from . import audit, model


def sample(n=3, seed=42):
    w, t = make_world(n, seed)
    return model.generate(w, {}), t


def brute(data, k, radius, pct):
    """Try even assignments with overcapacity, then discard every violation."""
    sites, people = data["sites"], data["people"]
    n = len(people)
    best = None
    for opened in combinations(range(len(sites)), k):
        for choice in product([-1, *opened], repeat=n):
            if any(choice.count(j) > sites[j]["capacity"] for j in opened):
                continue
            served = [i for i, site in enumerate(choice) if site >= 0]
            if 100 * sum(people[i]["remote"] for i in served) < pct * sum(
                p["remote"] for p in people
            ):
                continue
            distances = [
                sum(abs(people[i][c] - sites[choice[i]][c]) for c in ("x", "y"))
                for i in served
            ]
            if max(distances, default=0) > radius:
                continue
            item = (len(served), -sum(distances))
            if best is None or best < item:
                best = item
    return best


@pytest.mark.parametrize("seed,radius,pct", [(8, 3500, 50), (42, 100, 100), (99, 2000, 0)])
def test_oracle(seed, radius, pct):
    data, _ = sample(seed=seed)
    cfg = {"open_count": 2, "radius_m": radius, "remote_pct": pct}
    target = brute(data, 2, radius, pct)
    result = model.solve(data, cfg)
    if target is None:
        assert result["status"] == "INFEASIBLE"
        return
    assert target == (len(result["rows"]), -result["metres"])
    assert not audit.check(data, result, cfg)
    assert isclose(result["objective"], target[0] + target[1] / (3 * radius + 1))


def test_density_overlap():
    data = {
        "people": [
            dict(id=i, x=x, y=0, remote=False, prob=1.0)
            for i, x in enumerate((0, 1, 20))
        ],
        "sites": [dict(id=j, x=x, y=0, capacity=2) for j, x in enumerate((0, 1, 20))],
    }
    cfg = dict(open_count=2, radius_m=1)
    base = model.baseline(data, cfg)
    answer = model.solve(data, cfg)
    assert base["opened"] == [0, 1] and len(base["rows"]) == 2
    assert answer["opened"] == [0, 2] and len(answer["rows"]) == 3
    assert answer["metres"] == 1
    data["people"][2]["remote"] = True
    assert model.baseline(data, cfg)["opened"] == [0, 2]


def test_boundary_remote_and_unserved():
    data = {
        "people": [
            dict(id=0, x=0, y=0, remote=False, prob=1.0),
            dict(id=1, x=3, y=4, remote=True, prob=0.6),
        ],
        "sites": [dict(id=0, x=0, y=0, capacity=1)],
    }
    cfg = {"radius_m": 7}
    result = model.solve(data, cfg)
    assert result["rows"] == [{"id": 1, "site": 0}]
    truth = {"u": np.array([0.1, 0.6])}
    m = model.evaluate(data, result, truth, cfg)
    assert m["kpi"] == 0 and m["unserved"] == 1 and m["mean_km"] is None
    assert m["no_shows"] == 1 and m["quota"] == 1
    assert model.evaluate(data, result, {"u": np.zeros(2)}, cfg)["km"] == 0.007
    for options in (dict(radius_m=6), dict(open_count=0)):
        d = model.solve(data, options)
        assert d["status"] == "INFEASIBLE" and d["objective"] is None
        with pytest.raises(ValueError):
            model.evaluate(data, d, truth, options)
    assert not model.solve(data, dict(open_count=0, remote_pct=0))["rows"]


def test_no_requests_or_sites():
    for d in (sample(0)[0], dict(people=[], sites=[])):
        r = model.solve(d, {})
        assert r["objective"] == 0 and not audit.check(d, r, {})
        assert model.evaluate(d, r, dict(u=[]), {})["kpi"] == 0
        assert model.explain(d, r, {})["selected"]


def test_changed_file():
    data, _ = sample(30)
    a = model.solve(data, {})
    assert not audit.check(data, a, {})
    for key, value in [
        ("metres", -1), ("objective", 99), ("rows", a["rows"] + [a["rows"][0]]),
        ("opened", [1, 1, 2]), ("gap", 0.25), ("rows", [{"id": True, "site": 0}]),
        ("status", "INFEASIBLE"), ("bound", float("nan")),
    ]:
        assert audit.check(data, {**a, key: value}, {})
    assert audit.check(data, a, {"open_count": 1})
    assert audit.check(data, a, {"capacity_pct": 12})
    with pytest.raises(ValueError, match="Regenerate"):
        model.solve(data, {"capacity_pct": 12})
    data["sites"][a["rows"][0]["site"]]["capacity"] = 0
    assert audit.check(data, a, {})


@pytest.mark.parametrize("field,bad", [("id", 1), ("prob", float("nan")), ("x", -1), ("remote", 0)])
def test_invalid_people(field, bad):
    d, _ = sample()
    a = model.solve(d, {})
    d["people"][0][field] = bad
    assert audit.check(d, a, {})
    with pytest.raises(ValueError):
        model.solve(d, {})
    del d["people"][0][field]
    assert audit.check(d, a, {})


def test_pruning_permutation_and_monotone_capacity():
    d, truth = sample(30)
    exact = model.solve(d, {})
    previous = model._choose(d, {}, "exact", prune=False)
    for k in ("opened", "rows", "objective", "bound"):
        assert previous[k] == exact[k]
    assert previous["checked"] > exact["checked"]
    original = deepcopy(d)
    d["people"].reverse()
    d["sites"].reverse()
    truth["u"].fill(0)
    assert exact == model.solve(d, {})
    assert model.evaluate(d, exact, truth, {})["kpi"] == len(exact["rows"])
    for site in original["sites"]:
        site["capacity"] += 1
    assert model.solve(original, {})["objective"] >= exact["objective"]
    assert model.solve(d, {"open_count": 4})["objective"] >= exact["objective"]
    report = model.explain(d, exact, {})
    assert "chỗ" in report["selected"] and "chỗ trống" in report["rejected"]
