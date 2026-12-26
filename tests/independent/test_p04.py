"""Tiny portfolio reference with independent enumeration of exclusive limit choices."""
from collections import defaultdict
from itertools import product
from math import fsum

import pytest


def feasible(data, indices):
    selected = [data["offers"][j] for j in indices]
    if len({o["id"] for o in selected}) != len(indices):
        return False
    if sum(o["action"] == "review" for o in selected) > data["reviews"]:
        return False
    if fsum(o["capital"] for o in selected) > data["capital_cap"] + 1e-9:
        return False
    if fsum(o["loss"] for o in selected) > data["loss_cap"] + 1e-9:
        return False
    regions = {o["region"] for o in selected}
    return all(fsum(o["capital"] for o in selected if o["region"] == r)
               <= data["region_cap"] + 1e-9 for r in regions)


def best_portfolio(data):
    options = defaultdict(lambda: [None])
    for j, offer in enumerate(data["offers"]):
        options[offer["id"]].append(j)
    assert len(options) <= 7
    gains = []
    for plan in product(*options.values()):
        selected = [j for j in plan if j is not None]
        if feasible(data, selected):
            gains.append(fsum(data["offers"][j]["net"] for j in selected))
    return max(gains)


def hand_example():
    # A high-return loan cedes scarce regional capital to a complementary pair.
    options = [(0, "high", 0, 10, 1, 16), (0, "low", 0, 4, .2, 8),
               (1, "low", 0, 6, .5, 9), (2, "high", 1, 5, .3, 6),
               (3, "review", 1, 0, 0, 1), (4, "review", 2, 0, 0, 2)]
    return {"offers": [dict(id=i, action=a, region=r, capital=c, loss=l, net=p)
                        for i, a, r, c, l, p in options],
            "capital_cap": 15, "region_cap": 10, "loss_cap": 1.3, "reviews": 1}


def test_manual_portfolio():
    data = hand_example()
    assert best_portfolio(data) == 25
    assert best_portfolio({**data, "reviews": 0}) == 23
    assert best_portfolio({**data, "region_cap": 9}) == 17
    assert best_portfolio({**data, "loss_cap": .7}) == 19
    assert best_portfolio({**data, "capital_cap": 0}) == 2
    assert not feasible(data, [0, 1])
    assert not feasible(data, [0, 2])
    assert not feasible(data, [4, 5])


def test_exact_witness_and_generated_portfolios():
    import random
    from projects.P04 import model
    rng = random.Random(600314)
    samples = [hand_example()]
    for _ in range(18):
        offers = []
        for i in range(5):
            region = rng.randint(0, 2)
            for action in ("low", "high", "review"):
                review = action == "review"
                offers.append(dict(id=i, action=action, region=region,
                                   capital=0 if review else rng.randint(3, 17),
                                   loss=0 if review else rng.randint(1, 8),
                                   net=rng.randint(-5, 8 if review else 30)))
        rng.shuffle(offers)
        samples.append(dict(offers=offers, capital_cap=30, loss_cap=rng.randint(5, 15),
                            region_cap=rng.randint(10, 21), reviews=rng.randint(0, 2)))
    for data in samples:
        expected = best_portfolio(data)
        for cfg in ({}, {"exact_limit": 0}, {"seconds": 0}):
            found = model.solve(data, cfg)
            indices = [row["offer"] for row in found["rows"]]
            assert feasible(data, indices)
            assert found["objective"] == pytest.approx(fsum(data["offers"][j]["net"] for j in indices))
            assert found["objective"] <= expected + 1e-7
            if found["bound"] is not None:
                assert found["bound"] >= expected - 1e-7
            if cfg == {}:
                assert found["status"] == "OPTIMAL"
            if found["status"] == "OPTIMAL":
                assert found["objective"] == pytest.approx(expected)
        for key in ("region_cap", "reviews", "loss_cap", "capital_cap"):
            relaxed = {**data, key: data[key] + 1}
            assert model.solve(relaxed, {})["objective"] >= expected - 1e-7


def test_credit_eligibility_loss_charged_once_and_counterfactuals(tmp_path):
    import numpy as np
    from projects.P04 import audit, model
    from retail_lab.world import make_world
    from .checks import config, persisted, plain
    w, truth = make_world(8, seed=14512)
    w.update(limit=np.array([0., 20000., 20000., 20000., 20000., 20000., 20000., 20000.]),
             income=np.full(8, 26000.), spend=np.array([9000, 23900, 4000, 23800, 8000, 8000, 9000, 9000]),
             risk=np.array([.01, .03, .0661, .066, .001, .001, .002, .004]),
             activity=np.full(8, .8), region=np.array([0, 0, 1, 1, 2, 3, 3, 2]))
    cfg = {**config(model), "n": 8, "review_pct": 50, "capital_each": 800., "loss_each": 60.}
    data = model.generate(w, cfg)
    assert {o["id"] for o in data["offers"]} == {3, 4, 5, 6, 7}
    changed = model.generate({**w, "segment": (w["segment"] + 1) % 3}, cfg)
    assert changed["offers"] == data["offers"]
    approved = model.solve(data, cfg)
    chosen = [data["offers"][r["offer"]] for r in approved["rows"]]
    assert any(o["action"] != "review" for o in chosen)
    assert any(o["action"] == "review" for o in chosen)
    for o in data["offers"]:
        if o["action"] == "review":
            assert o["limit"] == w["limit"][o["id"]]
            assert o["capital"] == o["loss"] == 0.
            assert o["net"] == pytest.approx(o["info"] - cfg["review_cost"])
            continue
        i = o["id"]
        delta = o["limit"] - w["limit"][i]
        assert delta <= 1.5 * (w["income"][i] - w["spend"][i])
        assert o["limit"] <= w["income"][i] * cfg["max_ratio"]
        drawn = o["u"] * o["q"] * delta
        ead = delta * cfg["conversion"] + (1. - cfg["conversion"]) * drawn
        loss = ead * o["pd"] * o["lgd"]
        assert o["loss"] == pytest.approx(loss)
        assert o["net"] == pytest.approx(
            drawn * cfg["margin"] - ead * cfg["capital_rate"] * cfg["cost_equity"]
            - cfg["processing"] - loss)
    saved = persisted(tmp_path, "funding_cross_check.json", approved)
    assert not audit.check(plain(data), saved, cfg)
    double_loss = dict(saved, objective=saved["objective"] - fsum(o["loss"] for o in chosen))
    forged = persisted(tmp_path, "loss_twice.json", double_loss)
    assert audit.check(plain(data), forged, cfg)
    worse = {**cfg, "pd_shock": 4.}
    assert model.solve(model.generate(w, worse), worse)["rows"] == approved["rows"]
    assert model.evaluate(data, approved, truth, worse)["kpi"] < model.evaluate(data, approved, truth, cfg)["kpi"]


def test_adapter_never_releases_credit_increases():
    from projects.P04 import model
    from retail_lab.world import make_world
    from .checks import config
    w, _ = make_world(150, 7068)
    cfg = {**config(model), "n": 150, "review_pct": 12}
    data = model.generate(w, cfg)
    approved = model.solve(data, cfg)
    picked = [data["offers"][r["offer"]] for r in approved["rows"]]
    reviews = {o["id"] for o in picked if o["action"] == "review"}
    increases = {o["id"] for o in picked if o["action"] in ("low", "high")}
    assert reviews and increases
    actual = list(model.candidates(data, approved, cfg))
    assert {c["id"] for c in actual} == reviews
    assert not increases.intersection({c["id"] for c in actual})
    assert all(c["cost"] == cfg["review_cost"] for c in actual)
