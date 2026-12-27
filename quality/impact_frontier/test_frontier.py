"""Small hand-built fixtures. These do not read the research outcomes."""

from itertools import product

import numpy as np
import pytest

from .frontier import envelope, exact_spending, heuristics, projected


def brute(values, cap):
    # Sort by objective first, then lexicographically by descending UID.
    plans = []
    for proposal in product((0, 1, 2), repeat=len(values)):
        cost = sum((0, 1, 3)[j] for j in proposal)
        value = sum(pair[j - 1] for pair, j in zip(values, proposal, strict=True) if j)
        plans.append((cost, -value, proposal[::-1]))
    scores, choices = [], []
    for b in range(cap + 1):
        score, plan = min((v, a) for c, v, a in plans if c <= b)
        scores.append(-score)
        choices.append(plan[::-1])
    return scores, choices


def test_all_pairs_two_people_and_tie_preference():
    # 3^4 integer tables, including ties, negative gains and slack capacity.
    for flat in product((-1, 0, 1), repeat=4):
        table = np.reshape(flat, (2, 2))
        expected, actions = brute(table, 7)
        best, paths = projected(table, 7)
        assert np.array_equal(best, expected)
        assert np.array_equal(paths, actions)


@pytest.mark.parametrize(
    "values",
    [
        [[-1, 2], [2, 2], [0, 2], [1, -3], [2, 6]],
        [[1, 1], [1, 1], [1, 1], [1, 1]],
        [[0, 30], [0, 20], [0, 10]],
        [[1, 2], [1, 2], [1, 2], [1, 2], [2, 5]],
        [[1, 6], [2, 5], [3, 3], [4, 4], [0, 1]],
    ],
)
def test_oracle_and_rounding(values):
    a = np.asarray(values)
    result, paths = projected(a, 15)
    expected, actions = brute(a, 15)
    assert np.array_equal(result, expected)
    assert np.array_equal(paths, actions)
    fractional = (a - 0.375) * 0.5
    truth, _ = brute(fractional, 15)
    assert np.array_equal(envelope(fractional, 15), truth)
    assert np.array_equal(exact_spending(fractional, 15), truth)


def test_higher_limit_fewer_contacts_and_lower_external_score():
    table = np.array([[5000, 11000], [5000, 0]])
    best, choices = projected(table, 3)
    assert best.tolist() == [0, 5000, 10000, 11000]
    assert choices.tolist() == [[0, 0], [1, 0], [1, 1], [2, 0]]
    outside = np.array([[0, 5000, -3000], [0, 5000, 0]])
    assert np.array_equal(
        outside[np.arange(2), choices].sum(axis=1), [0, 5000, 10000, -3000]
    )


def test_ratio_can_be_suboptimal_and_skip_expensive_choice():
    table = np.asarray([[5, 14], [2, -1]])
    options = heuristics(table, [0.3, 0.3], cap=3)
    assert options["risk"][1].tolist() == [1, 0]
    assert options["ratio"][3].tolist() == [1, 1]
    assert projected(table, 3)[1][3].tolist() == [2, 0]
    fallback = heuristics(np.array([[2, 12]]), [0.3], cap=3)
    assert fallback["ratio"][:, 0].tolist() == [0, 1, 1, 2]


def test_ratio_projection_never_decreases_even_if_count_drops():
    """Check 729 tables, including unit price ties, one slot short and replacement."""
    seen_drop = False
    for flat in product((-1, 1, 3), repeat=6):
        table = np.reshape(flat, (3, 2))
        plans = heuristics(table, [0.4] * 3, cap=9)["ratio"]
        values = np.column_stack((np.zeros(len(table)), table))
        projection = values[np.arange(len(table)), plans].sum(axis=1)
        spent = np.take([0, 1, 3], plans).sum(axis=1)
        contacts = np.count_nonzero(plans, axis=1)
        assert (np.diff(projection) >= 0).all() and (np.diff(spent) >= 0).all()
        assert (spent <= np.arange(10)).all()
        seen_drop = seen_drop or (np.diff(contacts) < 0).any()
    assert seen_drop


def test_exact_at_software_limit_and_empty_instance():
    cap = 1536
    a = np.full((4096, 2), 266000, dtype=np.int32)
    result, plans = projected(a, cap)
    assert result[-1] == cap * 266000
    assert (plans[-1, :cap] == 1).all() and not plans[-1, cap:].any()
    optimum, actions = projected(np.zeros((0, 2), dtype=int), 0)
    assert optimum[0] == 0 and actions.shape == (1, 0)


@pytest.mark.parametrize(
    "values, cap",
    [
        ([[0, 1]], -1),
        ([[1, 1]], True),
        ([[1, 2]], 1537),
        ([[1]], 1),
        ([[np.nan, 2.0]], 1),
        ([[0, np.inf]], 1),
        ([[300001, 1]], 2),
    ],
)
def test_invalid_inputs(values, cap):
    with pytest.raises(ValueError):
        envelope(values, cap)
