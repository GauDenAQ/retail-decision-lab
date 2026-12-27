"""Regression and independent adversarial checks of locked synthetic P13 evidence."""

from fractions import Fraction
from itertools import product
import math

import numpy as np
import pytest

from .common import METHODS, NEW, inputs, locked, same
from .numbers import (
    ALPHA,
    allowed,
    confidence,
    critical,
    intervals,
    metrics,
    paired,
    pick,
    probability,
    run,
    trial,
)
from .physical import optimum, trace, targets


@pytest.fixture(scope="module")
def records():
    return inputs("evaluation", locked()["evaluation"])


def test_locked_cohorts_and_full_reports():
    doc = run()
    assert doc["maximum_misses"] == 4
    assert doc["selected"] == "premium"
    assert doc["outcome"] == "only_selected_meets"
    a = doc["scenes"]
    assert [
        sum(v["acceptance"] for v in a[s]["methods"].values())
        for s in ("shift", "base", "reversal")
    ] == [7, 0, 0]
    assert [
        a[s]["limits"]["min_lost_fixed4"]["impossible"] for s in ("shift", "base", "reversal")
    ] == [0, 39, 10]
    assert all(row["limits"]["min_lost_free"]["impossible"] == 0 for row in a.values())
    leg = a["shift"]["paired_other_cost_minus_selected"]["simple"]["operating_k"]
    assert leg["losses"] == 150 and round(leg["mean"], 2) == -1320.67
    assert [round(t, 2) for t in leg["ci95"]] == [-1374.90, -1266.45]
    assert round(a["shift"]["fees"]["operating_k"]["tie_per_revision_k"], 2) == 3917.82


def test_discrete_margin_and_selection_correction():
    assert probability(150, 4) < ALPHA < probability(150, 5)
    assert allowed(32) == -1
    assert confidence(150, 145) < 0.9 < confidence(150, 146)
    assert confidence(150, 0) == 0
    assert math.isclose(confidence(150, 150), float(ALPHA) ** (1 / 150), abs_tol=1e-14)
    # Conditional on development seeds, compare independent draws with draws
    # that never hit a development seed and never repeat. Union-bound denominator.
    excluded = Fraction(32 * 150 + math.comb(150, 2), 2**41)
    assert 27 * probability(150, 4) / (1 - excluded) < Fraction(1, 20)
    assert 27 * probability(150, 5) > Fraction(1, 20)


def test_t_critical_against_special_cases():
    assert math.isclose(critical(1), math.tan(0.475 * math.pi), rel_tol=1e-13)
    assert math.isclose(critical(2), math.sqrt(2) * 0.95 / math.sqrt(1 - 0.95**2), rel_tol=1e-13)
    assert math.isclose(critical(149), 1.9760131776892, abs_tol=1e-13)


def test_exact_rank_with_ties(records):
    rows, _, _ = records
    sample = [x for (idx, s, m), x in rows.items() if s == "shift" and m == "simple"]
    made = []
    for i, row in enumerate(sample):
        done = 97 if i < 4 else 98 if i < 6 else 100
        made.append(dict(row, demand_bundles=100, served_bundles=done, fill_rate=done / 100))
    at = metrics(made)
    assert at["acceptance"] and at["threshold_fraction"] == "49/50"
    made[4]["served_bundles"] = 97
    assert metrics(made)["acceptance"] is False


def test_zero_demands_are_compliant_but_omitted_from_rates(records):
    rows, _, _ = records
    made = [
        dict(r, demand_bundles=0, served_bundles=0, fill_rate=None, low_and_met=False)
        for (i, s, m), r in rows.items()
        if s == "shift" and m == "simple"
    ]
    result = metrics(made)
    assert result["acceptance"] and result["failures"] == 0
    assert result["average_fill"] is result["pooled_fill"] is result["minimum_fill"] is None


def test_paired_by_id_even_after_reorder():
    a = [dict(seed=i, c=100 + 10 * i) for i in range(10)]
    b = [dict(seed=i, c=110 + 10 * i) for i in reversed(range(10))]
    assert paired(a, b, "c")["ci95"] == [-10, -10]
    with pytest.raises(ValueError):
        paired(a, [b[0]] * 10, "c")


def test_development_tie_and_exact_ninety_five_gate():
    def samples(k, price):
        return [
            dict(demand_bundles=100, served_bundles=97 if j < k else 98, operating_k=price)
            for j in range(20)
        ]

    same_cost = {m: samples(1, 100) for m in NEW}
    assert pick(same_cost) == "premium"
    same_cost["premium"] = samples(2, 1)
    assert pick(same_cost) == "shield"
    same_cost["reserve"] = samples(0, 40)
    assert pick(same_cost) == "reserve"


def test_frontier_exactness_and_fixed_tie():
    stats = {m: dict(threshold_fraction="9/10", means={"operating_k": 100}) for m in METHODS}
    stats["premium"] = dict(threshold_fraction="91/100", means={"operating_k": 200})
    stats["shield"] = dict(threshold_fraction="92/100", means={"operating_k": 150})
    assert [(r["method"], r["exact"]) for r in intervals(stats, "operating_k")] == [
        ("periodic", "9/10"),
        ("shield", "23/25"),
    ]


@pytest.mark.parametrize(
    "name",
    [
        "transport_k",
        "holding_k",
        "revision_k",
        "direct_k",
        "full_k",
        "score",
        "terminal_cost_k",
        "shortage_cost_k",
        "gap_bundles",
        "served_bundles",
        "demand_bundles",
        "operating_k",
        "fill_rate",
        "miss_pp",
    ],
)
def test_no_single_line_ledger_change(records, name):
    rows, head, _ = records
    i = 2229289905959
    x = dict(rows[i, "shift", "premium"])
    assert x["trips"] == 322 and x["transport_k"] == 8050
    x[name] += 180_000 if name == "transport_k" else 1
    with pytest.raises(ValueError):
        trial(x, head[i, "shift"])


def test_terminal_penalty_and_fees_distinct(records):
    rows, head, _ = records
    i = 2229289905959
    base = rows[i, "shift", "premium"]
    altered = dict(
        base,
        revision_k=0,
        direct_k=base["direct_k"] - 300,
        operating_k=base["operating_k"] - 300,
        full_k=base["full_k"] - 300,
    )
    with pytest.raises(ValueError):
        trial(altered, head[i, "shift"])
    with pytest.raises(ValueError):
        trial(dict(base, operating_k=base["full_k"] + 1), head[i, "shift"])


def test_aggregate_mutation_rejected():
    with pytest.raises(ValueError):
        same(dict(ci95=[-100.01, 47.0]), dict(ci95=[-100.0, 47.0]), "paired")


def exhaustive(initial, cap, demand):
    """All 144 partial/full/no-visit combinations, independent of any DP."""
    best = [10**9] * 5
    for levels in product(
        range(cap[0] + 1), range(cap[0] + 1), range(cap[1] + 1), range(cap[1] + 1)
    ):
        used = sum(x > 0 for x in levels)
        lost = 0
        for machine in range(2):
            stock = initial[machine]
            for day in range(2):
                stock = max(stock, levels[2 * machine + day])
                lost += max(0, demand[machine, day] - stock)
                stock = max(0, stock - demand[machine, day])
        for k in range(used, 5):
            best[k] = min(best[k], lost)
    return best


def test_constructive_upper_bound_against_all_partial_refills():
    initial, cap = [1, 2], [2, 3]
    for loads in product((0, 2, 4), repeat=4):
        actual = np.array(loads).reshape(2, 2)
        for limit, expected in enumerate(exhaustive(initial, cap, actual)):
            achieved, witness = optimum(initial, cap, actual, limit)
            assert expected == achieved and np.count_nonzero(witness) <= limit
            assert (witness <= np.asarray(cap)[:, None]).all()


def test_earliest_refill_can_lose_service():
    demands = np.array([[2, 2]])
    lost, grid = optimum([1], [2], demands, 1)
    assert lost == 1 and grid.tolist() == [[0, 2]]
    _, paid, _ = trace([1], np.array([[2, 0]]), demands)
    assert int((demands - paid).sum()) == 2


def test_fixed_first_days_and_terminal_cash_have_different_purposes():
    # Full service is possible with foresight, but impossible after missing the
    # very first day. Unserved bundles may never be recovered from future stock.
    demands = np.array([[4, 0, 0, 0, 0]])
    assert optimum([0], [4], demands, 1)[0] == 0
    have, paid, _ = trace([0], np.zeros((1, 4), dtype=int), demands[:, :4])
    later, _ = optimum(have[:, 3] - paid[:, 3], [4], demands[:, 4:], 1)
    assert 4 - paid.sum() + later == 4


@pytest.mark.parametrize(
    "invalid",
    [
        [[0, 0, 1], [0, 0, 2]],
        [[False, 0, 1]],
        [[0, 14, 1]],
        [[0, 0, 0]],
        [[179, 2, 5]],
        [[180, 0, 1]],
        [[-1, 0, 1]],
        [[0, 0, 1]] * 605,
    ],
)
def test_infeasible_calendar(invalid):
    with pytest.raises(ValueError):
        targets(invalid, [4] * 180)
