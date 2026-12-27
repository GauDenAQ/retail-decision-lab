"""Guard rails for the independent evaluator and development-only decision review."""

from copy import deepcopy
from math import exp, log1p

import numpy as np
import pytest

from pilots.pricing import api, policy
from pilots.pricing.design import Future, NOMINAL, population
from pilots.pricing.score import score
from src.retail_lab.world import make_world

from .oracle import BASE, Book, CASES, GRID, GUARDED, PLAN, make_future, rows, solutions
from .review import check_record, plan_check


def isolated(balance=15_000.0, income=5_000.0):
    return dict(
        id=np.array([0]),
        segment=np.array([0]),
        income=np.array([income]),
        balance=np.array([balance]),
        spend=np.array([0.0]),
        activity=np.array([0.0]),
        digital=np.array([0.0]),
    )


@pytest.mark.parametrize("balance,paid", [(15_000.0, 0), (14_999.99, 25)])
def test_one_person_by_hand(balance, paid):
    # No base spend, twelve months at 0.08 mean use and no seasonal saturation.
    x = isolated(balance)
    menus, cert = policy.plan(x)
    actual = score(x, NOMINAL, None, menus, cert)["baseline"]
    assert cert["indices"]["baseline"] == 676
    old = exp(0.2)
    single = exp(0.05)
    z = old + single + 1
    current = (60 * old + 12 * single) / z
    affinity = 0.30 * log1p(5 / 16)
    a = exp(affinity + 0.0576 - 0.063 * paid)
    b = exp(affinity - 0.68 + 0.104 - 4.095)
    first = a / (z + a + b)
    second = b / (z + a + b)
    margin = first * (12 * paid - 24 - 9.6 - current) + second * (720 - current) - 20.4
    for m in [actual, Book(x, BASE).detail(676)]:
        assert m["overhead_k"] == pytest.approx(20.4)
        assert m["benefits_k"] == pytest.approx(9.6 * first + 24 * second)
        assert m["fees_k"] == pytest.approx(12 * (paid * first + 65 * second))
        assert m["score"] == pytest.approx(margin, abs=1e-11, rel=0)
        assert m["watch_high_fee"] == pytest.approx(second)  # fee 25 is exactly 0.5%
        assert m["waived"] == pytest.approx(first if paid == 0 else 0)
        assert m["new_customers"] == pytest.approx(first + second)
        assert m["tier3"] == 0
        assert m["other_uptake_pct"] is None


def test_lost_waiver_at_income_group_boundary():
    x = isolated(income=9_000.0)
    menus, cert = policy.plan(x)
    future = Future(np.ones(1), np.ones(1), np.array([0.9]))
    after = score(x, NOMINAL, future, menus, cert)["baseline"]
    assert after["watch_mass"] == 0 and after["watch_high_fee_pct"] is None
    assert after["waived"] == 0 and after["other_lost_waiver"] > 0
    assert after["other_lost_waiver"] == pytest.approx(after["tier1"])
    assert after["fees_k"] == pytest.approx(300 * after["tier1"] + 780 * after["tier2"])


def test_catalogue_bijection_and_guard():
    assert len(GRID) == len(set(GRID)) == 1872
    assert len(GUARDED) == 208
    assert sum(not c for _, _, c in GRID) == 144
    assert all(rows(i) == policy.rows(i) for i in range(len(GRID)))
    assert GUARDED == [i for i in range(len(GRID)) if policy.accessible(i)]


def test_full_grid_unequal_groups_and_monthly_saturation():
    x = {
        "id": np.arange(4),
        "segment": np.array([2, 1, 0, 2]),
        "income": np.array([120_000.0, 30_000.0, 8_000.0, 22_000.0]),
        "balance": np.array([120_000.0, 45_000.0, 11_000.0, 85_000.0]),
        "activity": np.array([1.0, 0.0, 0.75, 0.8]),
        "digital": np.array([1.0, 0.1, 0.25, 0.95]),
        "spend": np.array([90_000.0, 1_000.0, 7_000.0, 19_000.0]),
    }
    sheet = np.stack([Book(x, state).surface() for state in PLAN])
    for j, state in enumerate(policy.PLAN):
        amounts = policy.grid(*policy.market(x, state))
        np.testing.assert_allclose(amounts, sheet[j], atol=1e-9, rtol=0)
    proof, menus, _ = plan_check(sheet)
    actual, cert = policy.plan(x)
    assert actual == menus
    assert cert["indices"] == proof["indices"]
    assert np.allclose(cert["ceilings"], proof["ceilings"], atol=1e-9, rtol=0)
    assert policy.plan({k: v[::-1] for k, v in x.items()}) == (actual, cert)


def test_defer_changes_the_regret_ceiling_even_without_selecting_defer():
    sheet = np.full((2, len(GRID)), -50.0)
    sheet[:, 0] = [10, -6]
    sheet[:, 1] = [7, -4]
    forced, peaks, loss, _ = solutions(sheet)
    flexible, higher, new_loss, _ = solutions(sheet, include_defer=True)
    assert peaks.tolist() == [10, -4] and loss[:2].tolist() == [2, 3]
    assert higher.tolist() == [10, 0] and new_loss[[0, 1, -1]].tolist() == [6, 4, 10]
    assert forced["candidate"] == 0 and flexible["candidate"] == 1
    assert forced["worst"] == 1 and flexible["worst"] == len(GRID)


def test_guard_uses_global_ceiling_even_when_peak_is_infeasible():
    sheet = np.full((2, len(GRID)), -50.0)
    outside = next(i for i in range(len(GRID)) if i not in GUARDED)
    sheet[:, 0] = [100, 0]
    sheet[:, 1] = [80, 40]
    sheet[:, outside] = [170, 10]
    selected, _, loss, _ = solutions(sheet)
    assert loss[:2].tolist() == [70, 90] and selected["guard"] == 0
    local = sheet[:, GUARDED]
    assert np.argmin((local.max(axis=1, keepdims=True) - local).max(axis=0)) == 1


def test_all_products_waived_ties_and_no_launch():
    x = isolated(balance=1e6)
    sheet = np.stack([Book(x, state).surface() for state in PLAN])
    assert sheet.max() < 0
    chosen = solutions(sheet)[0]
    actual = policy.plan(x)[1]["indices"]
    assert actual == chosen
    optional = solutions(sheet, include_defer=True)[0]
    for name in ("candidate", "reference", "worst", "guard"):
        assert optional[name] == len(GRID)
        assert all(r["fee"] == price for r, price in zip(rows(chosen[name]), [15, 49, 95]))


def test_future_must_be_sealed_until_menu_selection(monkeypatch):
    visible, hidden = population(4616)
    standard = api.run(4616, "base")
    counter = 0

    class Locked:
        def __getitem__(self, key):
            assert counter == 1
            if key == "demand":
                return np.full(1000, 0.3)
            return hidden[key]

    def traced(x):
        nonlocal counter
        assert set(x) == {"id", "segment", "income", "balance", "activity", "spend", "digital"}
        assert all(np.array_equal(x[k], visible[k]) for k in x)
        menu = policy.plan(x)
        counter += 1
        return menu

    monkeypatch.setattr(api, "population", lambda seed: (visible, Locked()))
    monkeypatch.setattr(api, "plan", traced)
    changed = api.run(4616, "base")
    assert counter == 1
    for key in ("decisions", "certificate", "input_hash"):
        assert standard[key] == changed[key]
    assert standard["methods"]["candidate"]["score"] != changed["methods"]["candidate"]["score"]


@pytest.fixture(scope="module")
def market():
    seed = 4601
    x, _ = make_world(1000, seed)
    expected = plan_check(np.stack([Book(x, state).surface() for state in PLAN]))
    book = Book(x, CASES["shift"], make_future(seed, 1000))
    record = api.run(seed, "shift")
    assert not api.audit(record)
    assert check_record(record, expected, book, seed, "shift") < 1e-7
    return record, expected, book


@pytest.mark.parametrize("target", ["reference", "guard", "worst"])
def test_swap_policy_values_menus_and_scores_together(market, target):
    original, expected, book = market
    record = deepcopy(original)
    for group in (
        record["methods"],
        record["decisions"],
        record["certificate"]["values"],
        record["certificate"]["indices"],
    ):
        group["candidate"], group[target] = group[target], group["candidate"]
    assert api.audit(record)
    with pytest.raises(ValueError):
        check_record(record, expected, book, 4601, "shift")


@pytest.mark.parametrize(
    "key",
    [
        "score",
        "forecast",
        "plan_regret",
        "plan_floor",
        "fees_k",
        "benefits_k",
        "watch_high_fee_pct",
        "overhead_k",
        "lost_waiver",
    ],
)
def test_changed_ledger(market, key):
    original, expected, book = market
    record = deepcopy(original)
    record["methods"]["candidate"][key] += 1e-4
    assert api.audit(record)
    with pytest.raises(ValueError, match="methods.candidate"):
        check_record(record, expected, book, 4601, "shift")


def test_defer_is_not_a_legal_mandatory_choice(market):
    original, expected, book = market
    record = deepcopy(original)
    record["certificate"]["indices"]["candidate"] = 1872
    record["certificate"]["values"]["candidate"] = [0.0] * 6
    record["decisions"]["candidate"] = []
    record["methods"]["candidate"]["score"] = 0.0
    assert api.audit(record)
    with pytest.raises(ValueError):
        check_record(record, expected, book, 4601, "shift")


def test_forged_ceiling_preserves_relative_regret(market):
    original, expected, book = market
    record = deepcopy(original)
    proof = record["certificate"]
    proof["ceilings"][5] += 10
    for name in proof["values"]:
        proof["values"][name][5] += 10
    assert api.audit(record)
    with pytest.raises(ValueError, match="certificate"):
        check_record(record, expected, book, 4601, "shift")
