"""Scalar P02 reference, separate from the vectorized utility and optimization code."""
from itertools import product
from math import exp, fsum, log1p

import numpy as np
import pytest

from .checks import config, persisted, plain


def profiles():
    return {key: np.array(items) for key, items in dict(
        id=[0, 1, 2], segment=[0, 1, 2], balance=[14999., 45000., 120000.],
        income=[17000., 16000., 62000.], spend=[4500., 10000., 39000.],
        digital=[.55, .8, 1.], activity=[.25, .65, .99]).items()}


def menus(pars):
    prices = [[15., 25., 39.], [49., 65., 79.], [95., 119., 149.]]
    thresholds = [[15000, 30000], [45000, 70000], [85000, 120000]]
    by_tier = []
    for i in range(pars["max_tiers"]):
        by_tier.append([
            {"tier": i + 1, "fee": f * pars["fee_scale"],
             "waiver": t * pars["waiver_scale"], "benefit": b}
            for f, t, b in product(prices[i], thresholds[i], [1, 2])
        ])
    if len(by_tier) == 3:
        by_tier[2].append(None)
    for candidate in product(*by_tier):
        yield [row for row in candidate if row is not None]


def score(table, rows, pars, *, demand=(1., 1., 1.), sensitivity=(1., 1., 1.)):
    """Aggregate annual changes as choice probabilities × cash delta from outside mean."""
    season = (1., 1., 1.12, 1.24, 1.13, .94, .88, .91, .96, .9, .94, .98)
    profit = 0.
    for i in range(3):
        active, digital = table["activity"][i], table["digital"][i]
        spend, segment = table["spend"][i], table["segment"][i]
        existing = exp(.2 + active - .2 * digital)
        unbundled = exp(.05 + .5 * digital)
        outside = existing + unbundled + 1
        old = (existing * (.0015 * spend + 5.) + unbundled * (.0012 * spend + 1.)) * 12 / outside
        baseline = .48 * digital + .3 * active + .3 * log1p(table["income"][i] / 16000)
        redemptions = [min(1., m * pars["usage"] * demand[i] * (.08 + .42 * active + .28 * digital))
                       for m in season]
        effects = []
        for plan in rows:
            index, bonus = plan["tier"] - 1, plan["benefit"] - 1
            fee = plan["fee"] if table["balance"][i] < plan["waiver"] else 0.
            penalty = (.063 - .017 * segment - .004 * digital) * pars["elasticity"] * sensitivity[i]
            appeal = (.36 + .29 * index + .34 * bonus) * sum(redemptions) / 6.
            attractiveness = demand[i] * exp(baseline - .68 * abs(segment - index) + appeal - fee * penalty)
            margin = .009 * spend * (.05 + .025 * index + .025 * bonus)
            cost = (10., 25., 48.)[index] * (1. + .5 * bonus)
            change = fsum(.0015 * spend + fee - 2. - index + use * (month * margin - cost)
                          for use, month in zip(redemptions, season)) - old
            effects.append((attractiveness, change))
        new_denominator = outside + sum(w for w, _ in effects)
        assert 0 <= sum(w for w, _ in effects) / new_denominator <= 1
        profit += fsum(w * change / new_denominator for w, change in effects)
        profit -= 12 * pars["overhead"] * len(rows)
    return profit


@pytest.mark.parametrize("changes", [
    {}, {"max_tiers": 2, "elasticity": 2.4, "usage": 1.9},
    {"waiver_scale": 0., "elasticity": 0., "usage": 0.},
])
def test_exhaustive_menus(changes):
    from projects.P02 import model, audit
    cfg = {**config(model, "tiny"), **changes, "n": 3}
    x = profiles()
    data = model.generate(x, cfg)
    best = model.solve(data, cfg)
    candidates = list(menus(cfg))
    assert len(candidates) == (1872 if cfg["max_tiers"] == 3 else 144)
    reference = max(score(x, rows, cfg) for rows in candidates)
    assert best["rows"] in candidates
    assert best["objective"] == pytest.approx(score(x, best["rows"], cfg), abs=1e-6)
    assert best["status"] == "OPTIMAL"
    assert best["objective"] == pytest.approx(reference, abs=1e-6)
    assert audit.check(plain(data), plain(best), cfg) == []


def test_independent_hidden_replay_and_malformed_bundle(tmp_path):
    from projects.P02 import audit, model
    x, cfg = profiles(), {**config(model, "tiny"), "n": 3}
    data = model.generate(x, cfg)
    selected = model.solve(data, cfg)
    latent = {"demand": np.array([.4, .6, 1.9]), "sensitivity": np.array([2., 1.5, .7])}
    expected = score(x, selected["rows"], cfg, **latent)
    output = model.evaluate(data, selected, latent, cfg)
    assert output["kpi"] == pytest.approx(expected)
    assert sum(output[k] for k in ("new_customers", "retained_legacy", "unbundled",
                                   "inactive")) == pytest.approx(3)
    for index, changed in enumerate([
            selected["rows"][:1],
            [selected["rows"][0], selected["rows"][0]],
            [dict(selected["rows"][0], fee=999), *selected["rows"][1:]]]):
        # Do not leave a telltale objective mismatch for the validator to rely on.
        altered = dict(selected, rows=changed, objective=score(x, changed, cfg))
        altered["bound"] = altered["objective"]
        saved = persisted(tmp_path, f"forged_bundle_{index}.json", altered)
        assert audit.check(plain(data), saved, cfg)
    # Inject a future label, scramble record order and require the same menu.
    permuted = {k: v[[2, 0, 1]] for k, v in x.items()}
    permuted["future_outcome"] = np.array([1, 0, 1])
    second = model.generate(permuted, cfg)
    assert "future_outcome" not in second
    assert model.solve(second, cfg)["rows"] == selected["rows"]


def test_candidates_exclude_rollout_and_normalize_one_month():
    """Offering a plan to an individual is not a second catalog launch."""
    from projects.P02 import model
    x, cfg = profiles(), {**config(model, "tiny"), "n": 3}
    data = model.generate(x, cfg)
    plans = model.solve(data, cfg)
    observed = model.candidates(data, plans, cfg)
    assert len({c["id"] for c in observed}) == len(observed)
    by_id = {c["id"]: c for c in observed}
    for i in range(3):
        triplicate = {k: np.repeat(value[i], 3) for k, value in x.items()}
        prepriced = {**cfg, "overhead": 0.}
        annual_value = max(score(triplicate, [plan], prepriced) for plan in plans["rows"]) / 3.
        if annual_value <= 0:
            assert i not in by_id
        else:
            assert by_id[i]["value"] == pytest.approx(annual_value / 12)
            assert by_id[i]["expires"] == 30 and by_id[i]["cost"] >= 0
