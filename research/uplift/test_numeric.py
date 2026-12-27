"""RDL-96 regressions. Keep reviewer counterexamples and add adjacent boundaries."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from .allocate import best_value, gains, optimize, ratio, to_vnd
from .learn import decide, fit
from .off_policy import evaluate
from .score import assess, check_allocation
from .simulate import generate, history, reveal


@pytest.mark.parametrize(
    "dtype", [np.int8, np.int16, np.uint16, np.float16, np.float32, np.float64]
)
def test_promote_before_monetary_arithmetic(dtype):
    uid = np.array([1])
    x = SimpleNamespace(uid=uid, budget=12, count=1)
    scores = np.array([[40, 50]], dtype=dtype)
    actions, value = optimize(uid, scores, 12)
    assert actions.tolist() == [2] and value == 50_000
    assert ratio(x, scores).tolist() == [1]
    assert to_vnd(scores, 1).tolist() == [[40_000, 50_000]]


@pytest.mark.parametrize(
    "scores",
    [
        np.array([[-32768, 1]], np.int16),
        np.array([[0, 12345]], np.uint16),
        np.array([[-(2**63), 1]], np.int64),
        np.array([[1, 2**64 - 1]], np.uint64),
        np.array([[np.inf, 3]]),
        np.array([[1, np.nan]]),
        np.array([[1 + 0j, 0j]]),
        np.array([[True, False]]),
        np.array([[1, 2]], object),
        np.array([[np.nextafter(300.0, np.inf), 1.0]]),
    ],
)
def test_real_finite_money_in_pilot_range(scores):
    x = SimpleNamespace(uid=np.array([1]), budget=12, count=1)
    with pytest.raises(ValueError):
        optimize(x.uid, scores, 12)
    with pytest.raises(ValueError):
        ratio(x, scores)


def test_large_identifiers_no_truncation():
    both = np.array([[1.0, 1.0], [1.0, 1.0]])
    ids = np.array([2**63 - 1, 2**63 - 2], dtype=np.uint64)
    assert optimize(ids, both, 4)[0].tolist() == [0, 1]
    with pytest.raises(ValueError):
        optimize(np.array([2**63, 0], np.uint64), both, 4)
    assert best_value(np.array([[300000, 0]], np.int32), 4) == 300000
    with pytest.raises(ValueError):
        best_value(np.array([[300001.0, 0]]), 4)


@pytest.fixture(scope="module")
def panel():
    x, hidden = generate(8804, 0)
    log, p = reveal(x, hidden, "future")
    return x, hidden, log, p, decide(x, fit(*history(8804)))


@pytest.mark.parametrize("cutoff", [False, True, float("nan"), float("inf"), 95.0, None, "95"])
def test_dates_must_be_integer_calendar_days(panel, cutoff):
    log = panel[2]
    with pytest.raises(ValueError):
        log.check(0, cutoff)
    with pytest.raises(ValueError):
        log.check(cutoff, 95)


def test_unsigned_probabilities_do_not_wrap(panel):
    x, _, log, _, _ = panel
    q = np.tile(np.array([1, 0, 0], np.uint8), (x.count, 1))
    assert np.allclose(gains(x, q)[:, 0], -x.margin - 4)
    choice = np.zeros(x.count, np.uint64)
    choice[0] = 1
    a = evaluate(log, choice, q)
    b = evaluate(log, choice.astype(int), q.astype(float))
    assert a == b
    assert a["direct_k"] == pytest.approx(-x.margin[0] - 4)


def test_matching_count_does_not_establish_identity(panel):
    x, hidden, log, p, plan = panel
    swapped = replace(x, uid=x.uid[::-1])
    swapped.check(0)
    with pytest.raises(ValueError, match="panel"):
        check_allocation(swapped, plan)
    with pytest.raises(ValueError, match="match"):
        reveal(swapped, hidden, "future")
    with pytest.raises(ValueError, match="panel"):
        assess(plan, replace(log, x=swapped), p, hidden.shared_u)
    for name in ("risk", "ratio"):
        with pytest.raises(ValueError, match="comparator"):
            check_allocation(x, replace(plan, actions={**plan.actions, name: plan.actions["none"]}))


def test_altered_uniform_and_delayed_label(panel):
    x, hidden, log, p, _ = panel
    for name in ("draw", "shared_u"):
        bad = getattr(hidden, name).copy()
        bad[0] = 1.0
        with pytest.raises(ValueError):
            reveal(x, replace(hidden, **{name: bad}), "future")
    late = log.observed.copy()
    late[0] = 96
    with pytest.raises(ValueError):
        replace(log, observed=late).check(0, 95)
