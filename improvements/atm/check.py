"""Run python -m pytest -q improvements/atm/check.py from the repository root."""

from itertools import product
import json
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import poisson

from pilots.refill import engine, spec
from pilots.refill.policy import Window
from research.contingent_refill import kernel, verify
from research.early_service import study as early

from . import NOTICE, STAGES
from . import ambiguity, dispatch, reserve
from .bounds import PRICES, paired_value
from .extra_lock import day_ten, revise
from .observation import seeds, stats
from .policy import Block, Planner, Settings, expectation, update
from .study import (CONTROL, GUARD, METHODS, SCENARIOS, SELECTED, cohort, paths, period,
                    summarize)

HERE = Path(__file__).resolve().parent


def test_expected_demand_includes_censoring_and_zero_stock():
    lam = np.array([[0.3, 2.1, 14., 0.01, 1.3]])
    supplied = np.array([[1, 0, 4, 39, 10]])
    paid = np.array([[1, 0, 4, 39, 3]])
    result = expectation(lam, supplied, paid)
    for j, x in enumerate(lam[0]):
        a = supplied[0, j]
        if a > paid[0, j]:
            target = paid[0, j]
        else:
            target = x * poisson.sf(a - 2, x) / poisson.sf(a - 1, x)
        assert result[0, j] == pytest.approx(target, abs=1e-10)


def test_no_supply_does_not_make_an_atm_look_unpopular():
    baseline = np.full((3, 14), 6.)
    available = np.array([[0]*4, [20]*4, [20]*4])
    paid = np.array([[0]*4, [3]*4, [9]*4])
    corrected = update(baseline, [Window(available, paid)], 55)
    np.testing.assert_equal(corrected[0], baseline[0])
    assert np.all(corrected[1] < baseline[1]) and np.all(corrected[2] > baseline[2])


@pytest.mark.parametrize("days", (1, 2, 3, 4))
def test_full_refill_relaxation_matches_enumerating_all_calendars(days):
    # Independent forward propagation. The optimizer uses backward segment costs.
    cap = np.array([3, 5])
    mean = np.array([[1.17, 1.5, 2.4, .3], [.7, 1.8, .7, 2.2]])[:, :days]
    block = Block(cap, mean, 12, 39)
    rng = np.random.default_rng(320)
    tail = kernel.Tail(rng.uniform(0, 20, (2, 6)), rng.uniform(0, 2, (2, 6)))
    trip = 37.25
    answer = block.price(tail, trip)
    for i, capacity in enumerate(cap):
        for opening in range(capacity + 1):
            alternatives = []
            for dates in product((False, True), repeat=days):
                distribution = np.eye(6)[opening]
                cost = sum(dates) * trip
                for booked, law in zip(dates, block.laws):
                    if booked:
                        distribution = np.eye(6)[capacity]
                    cost += distribution @ (law.held[i] + 39 * law.lost[i])
                    distribution = distribution @ law.mass[i]
                alternatives.append((cost + distribution @ tail.value[i],
                                     sum(dates) + distribution @ tail.count[i]))
            optimum, count = min(alternatives)
            assert answer.value[i, opening] == pytest.approx(optimum)
            assert answer.count[i, opening] == pytest.approx(count)


@pytest.mark.parametrize("settings", [
    {"opening": False}, {"opening": 605}, {"shrink": -1}, {"late": 1.01},
    {"urgency": float("nan")}, {"weight": True}, {"price": 1}, {"shape": 0},
])
def test_reject_invalid_settings(settings):
    with pytest.raises(ValueError):
        Settings(**settings)


def test_planner_does_not_accept_a_future_field_or_wrong_windows():
    public, _ = spec.public(cohort("development")[0])
    with pytest.raises(ValueError):
        Planner(dict(public, requests=[]), SELECTED)
    planner = Planner(public, SELECTED)
    with pytest.raises(ValueError):
        planner.select(4, 604, ())
    with pytest.raises(ValueError):
        planner.select(0, 603, ())
    with pytest.raises(ValueError):
        planner.select(3, 604, ())
    with pytest.raises(ValueError):
        planner.select(4, 604, (Window(np.ones((180, 4), dtype=int),
                                       np.full((180, 4), 2, dtype=int)),))


def audit(data, rows, demand):
    # No vectorized production ledger or target-conversion routine is used here.
    calendar = {(r["id"], r["day"]): r["target"] for r in rows}
    assert len(rows) == len(calendar) <= 604
    assert all(0 <= i < 180 and 0 <= t < 14 and 1 <= q <= data["capacities"][i]
               for (i,t),q in calendar.items())
    paid, carries, insufficient, vacant, unmet = 0, 0, 0, 0, 0
    for i, opening in enumerate(data["initial"]):
        stock, delivered = opening, 0
        for day, volume in enumerate(demand[i]):
            target = calendar.get((i, day), 0)
            if target:
                vacant += int(target <= stock)
                stock = max(target, stock)
            use = min(stock, int(volume))
            delivered += use
            stock -= use
            carries += stock
        paid += delivered
        unmet += max(0, data["terminal"][i] - stock)
        insufficient += int(10 * delivered < 9 * sum(demand[i]))
    loss = int(demand.sum()) - paid
    cash = 25 * len(rows) + carries + 12 * loss + 300
    return dict(met=50 * loss <= int(demand.sum()), full_k=cash + 12 * unmet, operating_k=cash,
                below90=insufficient, shortage_bundles=loss, empty_trips=vacant)


def test_fresh_replay_against_archive_and_independent_cash_ledger():
    saved = verify.read()[0]
    seed = saved["seed"]
    public, rng = spec.public(seed)
    series = paths(public, rng)
    comparison = period(seed, detail=True)
    for method, scenes in comparison["panels"].items():
        for scene, card in scenes.items():
            if method == CONTROL and scene in ("base", "shift", "reversal"):
                known = saved["panels"][CONTROL][scene]
                assert card["decision_hash"] == known["decision_hash"]
            for k,v in audit(public, card["rows"], series[scene]).items():
                assert card[k] == v
            for start, stop, mark in zip(STAGES, STAGES[1:], card["marks"]):
                decided = [v for v in card["rows"] if start <= v["day"] < stop]
                assert spec.digest(decided) == mark["committed"]
                assert mark["left"] == 604 - sum(v["day"] < start for v in card["rows"])
                assert len(decided) <= mark["quota"] <= mark["left"]


def test_distinct_periods():
    assert not set(cohort("development")) & set(cohort("holdout"))
    assert len(set(cohort("holdout"))) == 32


def test_five_lock_inspector():
    data = json.loads((HERE / "reserve_stock.json").read_text(encoding="utf-8"))
    record = data["records"][0]
    quiet = dispatch.replay(record, "shift")
    hidden = dispatch.replay(record, "unseen")
    assert hidden["decisions"] == quiet["decisions"]
    assert [s["day"] for s in quiet["decisions"]] == [0, 4, 7, 10, 11]
    assert sum(s["trips"] for s in quiet["decisions"]) <= 604


def test_dual_against_all_joint_targets_including_crossed_stocks():
    cap = np.array([3, 4])
    quiet = np.array([[1, 2, 0, 3], [2, 0, 4, 1]])
    surge = np.array([[3, 0, 2, 4], [0, 3, 2, 3]])
    opening = np.array([1, 3])
    for penalty in (0, 8, 128):
        expected = 0
        for i in range(2):
            scores = []
            for plan in product(range(cap[i] + 1), repeat=4):
                x = y = int(opening[i])
                cost = 0
                for t,target in enumerate(plan):
                    a = max(target, x) - quiet[i, t]
                    b = max(target, y) - surge[i, t]
                    x, y = max(0, a), max(0, b)
                    cost += x + 12 * max(0, -a) + penalty * max(0, -b) + 25 * int(target > 0)
                scores.append(cost)
            expected += min(scores)
        assert expected == paired_value(cap, opening, quiet, surge, penalty)


def test_dual_matches_registered_schedules():
    bounds = json.loads((HERE / "bounds.json").read_text(encoding="utf-8"))
    batch = json.loads((HERE / "holdout.json").read_text(encoding="utf-8"))
    assert bounds["disclaimer"] == NOTICE and bounds["penalties"] == list(PRICES)
    for bound, record in zip(bounds["records"], batch["records"], strict=True):
        assert bound["seed"] == record["seed"]
        assert bound["floor_k"] == bound["prefix_k"] + max(
            v - penalty * bound["allowance"]
            for v,penalty in zip(bound["values"], PRICES, strict=True))
        assert bound["quiet_k"] == record["panels"]["rebalanced"]["shift"]["operating_k"]
        assert bound["guarded_k"] == record["panels"]["guarded"]["shift"]["operating_k"]
        assert bound["guarded_passed"] == record["panels"]["guarded"]["late"]["met"]
        if bound["guarded_passed"]:
            assert bound["guarded_k"] >= bound["floor_k"]


def test_rebuild_new_observation_from_visible_balances_only():
    record = json.loads((HERE / "observation_challenge.json").read_text(encoding="utf-8"))["records"][0]
    public, rng = spec.public(record["seed"])
    series = paths(public, rng)
    planner = Planner(public, GUARD)
    stock = np.asarray(public["initial"])
    orders, past = [], []
    for t,u in ((0,4), (4,7), (7,10)):
        rows, _ = planner.select(t, 604 - len(orders), past)
        observed = engine.observe(stock, early.targets(public, rows)[:, t:u], series["shift"][:, t:u])
        orders.extend(rows)
        past.append(observed)
        stock = observed.available[:, -1] - observed.served[:, -1]
    left = 604 - len(orders)
    planned, _ = planner.select(10, left, past)
    kept, _ = day_ten(planner, left, past, strategy="prefix")
    assert kept == [v for v in planned if v["day"] == 10]
    locked, _ = day_ten(planner, left, past, strategy="bridge")
    active = early.targets(public, locked)[:, 10:11]
    assert all(v["day"] == 10 for v in locked)
    for scene in ("shift", "late"):
        demand = series[scene]
        receipt = engine.observe(stock, active, demand[:, 10:11])
        wrong = Window(receipt.available + 1, receipt.served)
        with pytest.raises(ValueError):
            revise(planner, left, past, locked, wrong, use_signal=True)
        extra = Window(np.repeat(receipt.available, 2, axis=1), np.repeat(receipt.served, 2, axis=1))
        with pytest.raises(ValueError):
            revise(planner, left, past, locked, extra, use_signal=True)
        for arm, use, price in (("price_36", True, 36), ("bridge", True, 360),
                                ("bridge_stock", False, 360)):
            refreshed, _ = revise(planner, left, past, locked, receipt,
                                   use_signal=use, high_price=price)
            assert all(11 <= r["day"] < 14 for r in refreshed)
            card = record["panels"][arm][scene]
            assert card["through10"] == spec.digest(orders + locked)
            for k,v in audit(public, orders + locked + refreshed, demand).items():
                assert card[k] == v


@pytest.mark.parametrize("split", ("development", "challenge"))
def test_revision_uses_a_common_day_ten_and_charges_the_extra_revision(split):
    batch = json.loads((HERE / f"observation_{split}.json").read_text(encoding="utf-8"))
    assert batch["disclaimer"] == NOTICE and batch["split"] == split
    rows = batch["records"]
    assert tuple(r["seed"] for r in rows) == seeds(split)
    for record in rows:
        comparisons = record["panels"]
        for name, pair in comparisons.items():
            quiet, sudden = pair["shift"], pair["late"]
            if name in (CONTROL, "rebalanced", "guarded"):
                assert quiet["decision_hash"] == sudden["decision_hash"]
                surcharge = 0
            else:
                assert quiet["through10"] == sudden["through10"]
                reference = "prefix" if name.startswith("prefix") else "bridge"
                assert quiet["through10"] == comparisons[reference]["shift"]["through10"]
                for card in pair.values():
                    if name.endswith("_stock"):
                        assert card["signal"] is None
                    else:
                        assert card["high"] == (card["signal"] >= 1)
                surcharge = 100
            for card in (quiet, sudden):
                assert 0 <= card["trips"] <= 604
                assert card["revised_k"] == card["operating_k"] + surcharge
                assert card["met"] == (50 * card["shortage_bundles"] <= card["demand_bundles"])
    summary = stats(rows)
    for scene, panels in summary.items():
        for method, card in panels.items():
            saved = batch["summary"][scene][method]
            assert saved["passed"] == card["passed"]
            assert saved["means"] == pytest.approx(card["means"], abs=1e-8)
            assert saved["paired_ci95"] == pytest.approx(card["paired_ci95"], abs=1e-8)


def test_ambiguous_signal_chooses_one_of_the_two_predefined_actions():
    evidence = json.loads((HERE / "ambiguity.json").read_text(encoding="utf-8"))
    assert tuple(r["seed"] for r in evidence["records"]) == ambiguity.periods()
    assert evidence["disclaimer"] == NOTICE
    for row in evidence["records"]:
        panels = row["panels"]
        for panel in panels.values():
            assert panel["unseen"]["decision_hash"] == panel["shift"]["decision_hash"]
        for scene, card in panels["cautious"].items():
            assert card["uncertain"] == (.75 <= card["signal"] < 1 and card["prior"] == "Q")
            follow = "bridge_stock" if card["uncertain"] else "price_36"
            assert card["decision_hash"] == panels[follow][scene]["decision_hash"]
            assert card["through10"] == panels["bridge_stock"][scene]["through10"]
    independent = ambiguity.summarize(evidence["records"])
    for scene, methods in independent.items():
        for method, card in methods.items():
            stored = evidence["summary"][scene][method]
            assert stored["passed"] == card["passed"]
            assert stored["means"] == pytest.approx(card["means"], abs=1e-8)
            assert stored["break_even_extra_k"] == card["break_even_extra_k"]


@pytest.mark.parametrize("split", ("development", "stock"))
def test_fixed_weight_comparison_and_decision_rules(split):
    data = json.loads((HERE / f"reserve_{split}.json").read_text(encoding="utf-8"))
    pilot = json.loads((HERE / "reserve_development.json").read_text(encoding="utf-8"))
    assert data["split"] == split and data["disclaimer"] == NOTICE
    assert tuple(r["seed"] for r in data["records"]) == reserve.registered(split)
    grid = reserve.GRID if split == "development" else (reserve.comparison(pilot["summary"]), 100)
    assert data["weights_per_thousand"] == list(grid)
    for record in data["records"]:
        seen = set()
        for method, scenes in record["panels"].items():
            assert scenes["unseen"]["decision_hash"] == scenes["shift"]["decision_hash"]
            for card in scenes.values():
                if method != "guarded":
                    seen.add(card["through10"])
                assert card["revised_k"] == card["operating_k"] + (100 if method != "guarded" else 0)
                assert card["met"] == (50 * card["shortage_bundles"] <= card["demand_bundles"])
                assert card["trips"] <= 604
        assert len(seen) == 1
    for scene in reserve.NAMES:
        expensive = [r["panels"]["stock_100"][scene] for r in data["records"]]
        for method, scenarios in data["summary"].items():
            observed = scenarios[scene]
            rows = [r["panels"][method][scene] for r in data["records"]]
            passed = sum(v["met"] for v in rows)
            previous = sum(v["met"] for v in expensive)
            diff = sum(v["worst_decile"] - b["worst_decile"] for v,b in zip(rows, expensive)) / 32
            saved = sum(b["revised_k"] - v["revised_k"] for v,b in zip(rows, expensive)) / 32
            assert passed == observed["passed"]
            assert passed - previous == observed["delta_passed"]
            assert saved == observed["saved_k"]
            assert diff == pytest.approx(observed["delta_decile"], abs=1e-8)
            assert observed["acceptable"] == (passed >= max(29, previous-1) and diff >= -.01 and saved >= 0)
            assert observed["weak_passes"] == sum(v["met"] and v["below90"] > 0 for v in rows)
    replayed = reserve.simulate(data["records"][0]["seed"], grid)
    for method, scenes in replayed["panels"].items():
        for scene, card in scenes.items():
            previous = data["records"][0]["panels"][method][scene]
            assert card["decision_hash"] == previous["decision_hash"]
            assert card["revised_k"] == previous["revised_k"]


@pytest.mark.parametrize("split", ("development", "holdout"))
def test_published_evidence(split):
    batch = json.loads((HERE / f"{split}.json").read_text(encoding="utf-8"))
    assert batch["split"] == split and batch["disclaimer"] == NOTICE
    records = batch["records"]
    assert tuple(r["seed"] for r in records) == cohort(split)
    archived = verify.read() if split == "development" else None
    for pos, row in enumerate(records):
        if archived:
            for scene, original in archived[pos]["panels"][CONTROL].items():
                card = row["panels"][CONTROL][scene]
                assert card["decision_hash"] == original["decision_hash"]
                assert card["operating_k"] == original["operating_k"]
        assert set(row["panels"]) == set(METHODS)
        for panel in row["panels"].values():
            assert set(panel) == set(SCENARIOS)
            assert panel["late"]["decision_hash"] == panel["shift"]["decision_hash"]
            assert panel["reversal"]["locks"][:3] == panel["shift"]["locks"][:3]
            assert len({card["locks"][0] for card in panel.values()}) == 1
            for card in panel.values():
                q = card["demand_bundles"]
                assert card["met"] == (50 * card["shortage_bundles"] <= q)
                assert abs(1 - card["shortage_bundles"]/q - card["fill_rate"]) < 1e-9
                assert 0 <= card["trips4"] <= card["trips7"] <= card["trips"] <= 604
        for scenario in SCENARIOS:
            main = row["panels"]["rebalanced"][scenario]
            guard = row["panels"]["guarded"][scenario]
            assert main["locks"][:3] == guard["locks"][:3]
            assert len({panel[scenario]["demand_bundles"] for panel in row["panels"].values()}) == 1
    recomputed = summarize(records)

    def compare(left, right):
        if isinstance(left, dict):
            assert left.keys() == right.keys()
            for key in left:
                compare(left[key], right[key])
        else:
            assert left == pytest.approx(right, abs=1e-8)
    compare(recomputed, batch["summary"])
