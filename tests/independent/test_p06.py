"""Integer reference for cashback after refunds, excluding shifted spending."""
from itertools import product
from fractions import Fraction

import pytest

from .checks import config, plain, persisted


def statement(data, term):
    threshold, rate, cap = term
    total = 0
    for raw_card, wallet, affinity in zip(data["base"], data["wallet"], data["interest"]):
        base = raw_card - raw_card * data["refund_bp"] // 10000
        effective = min(rate, (10000 * cap) // max(1, raw_card, threshold))
        shift_per_mille = min(900, affinity * effective // (100 + effective))
        reach = min(1000, 1000 * (raw_card + wallet//2) // threshold) if threshold else 1000
        available = (wallet * shift_per_mille // 1000) * reach // 1000
        ceiling = max(threshold, 1 + (10000 * cap - 1) // rate)
        moved = max(0, min(ceiling - raw_card, available))
        gross = moved + raw_card
        settled = gross - gross * data["refund_bp"] // 10000
        advance = max(0, threshold - settled)
        if advance and (not available or advance > wallet or 1000 * advance > data["pull"] * threshold):
            continue
        reward = min(cap, int(Fraction(rate * (settled + advance), 10000)))
        total += (settled - base) * data["margin_bp"] // 10000 - reward
    return total


@pytest.mark.parametrize("budget,refund,shift", [(16, 0, 0), (30, 700, 90), (35, 10000, 0),
                                                (0, 0, 100), (55, 50, 150)])
def test_exhaustive_integer_grid(budget, refund, shift):
    from retail_lab.world import make_world
    from projects.P06 import model
    world, _ = make_world(9, 8468)
    cfg = {**config(model), "n": 9, "fund_per_card": budget, "refund_bp": refund, "pull_permille": shift}
    data = plain(model.generate(world, cfg))
    feasible = {row for row in product(data["thresholds"], data["rates"], data["caps"])
                if row[2] * 9 <= data["budget"]}
    if budget:
        feasible.add((0, 100, min(35000, 1000 * budget)))
    answer = model.solve(data, cfg)
    assert answer["status"] == "OPTIMAL"
    expected = max([0] + [statement(data, row) for row in feasible])
    assert answer["objective"] == pytest.approx(expected / 1000.)
    assert answer["ledger"]["returned_vnd"] <= answer["ledger"]["reserved_vnd"] <= data["budget"]
    if refund == 10000 or not budget:
        assert answer["rows"] == []


def test_refund_and_integer_cap_edges():
    from projects.P06.model import cashback_vnd
    for paid in [0, 1_000_000, 1_000_001, 11_000_000, 90_000_000_000_000]:
        for cancelled in [0, 1, paid, paid + 1]:
            after = max(0, paid - cancelled)
            expected = 0 if after < 1_000_000 else min(30000, int(Fraction(after * 73, 10000)))
            assert cashback_vnd(paid, cancelled, 1_000_000, 73, 30000) == expected


def test_large_existing_spend_forces_all_caps_and_no_gain(tmp_path):
    from retail_lab.world import make_world
    from projects.P06 import model, audit
    world, truth = make_world(11, 2687)
    world["spend"].fill(1_000_000)
    cfg = {**config(model), "n": 11, "conversion_scale": 0., "refund_bp": 0}
    data = model.generate(world, cfg)
    flat = model.baseline(data, cfg)
    assert flat["ledger"]["at_cap"] == 11
    assert flat["objective"] == -385.
    assert model.solve(data, cfg)["rows"] == []
    scored = model.evaluate(data, flat, truth, cfg)
    assert scored["actual_cost_k"] == scored["commitment_k"] == 385
    flat["ledger"]["returned_vnd"] -= 1
    changed = persisted(tmp_path, "forged_refund.json", flat)
    assert audit.check(plain(data), changed, cfg)
