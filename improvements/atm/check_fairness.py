"""Independent verification of the exploratory per-machine service ceiling."""

from itertools import product
import json
from pathlib import Path

import numpy as np
import pytest

from pilots.refill import spec
from research.contingent_refill import kernel

from . import NOTICE, fairness
from .dispatch import replay
from .fair_policy import expected_loss
from .reserve import CONTROL
from .tail_bound import best_tail, profiles

HERE = Path(__file__).resolve().parent


def test_expected_shortage_by_forward_propagation():
    calendars = np.array([[[0, 1, 2], [4, 0, 0], [0, 0, 0]]])
    transitions = [kernel.transitions([mu], 5) for mu in (.3, 3., 2.)]
    predicted = expected_loss(calendars, transitions, np.array([2]))
    for j,row in enumerate(calendars[0]):
        current = np.eye(5)[2]
        value = 0.
        for target, law in zip(row, transitions):
            current[target] += current[:target].sum()
            current[:target] = 0.
            value += current @ law.lost[0]
            current = current @ law.mass[0]
        assert predicted[0,j] == pytest.approx(value)


@pytest.mark.parametrize("quota", (0, 1, 3, 6))
def test_bound_against_all_orders_and_quantities(quota):
    cap = np.array([2, 3, 2])
    stock = np.array([0, 1, 2])
    served = np.array([0, 3, 4])
    requests = np.array([[1, 2], [2, 2], [2, 1]])
    total = np.array([4, 7, 8])
    options = profiles(cap, stock, served, total, requests)
    result = best_tail(options, quota, 2)
    optimum = 0.
    for orders in product(range(3), range(3), range(4), range(4), range(3), range(3)):
        if sum(v > 0 for v in orders) > quota:
            continue
        values = []
        for i in range(3):
            remaining, paid = stock[i], served[i]
            for t in range(2):
                remaining = max(remaining, orders[2*i+t])
                consumed = min(remaining, requests[i,t])
                remaining -= consumed
                paid += consumed
            values.append(paid/total[i])
        optimum = max(optimum, sum(sorted(values)[:2])/2)
    assert result == pytest.approx(optimum)


def test_all_per_machine_allocations_for_small_random_profiles():
    rng = np.random.default_rng(774)
    for _ in range(25):
        choice = np.sort(rng.integers(0, 10, size=(5, 4)), axis=1) / 9
        k = int(rng.integers(1, 6))
        quota = int(rng.integers(0, 16))
        exact = max(sum(sorted(choice[i,v] for i,v in enumerate(a))[:k])/k
                    for a in product(range(4), repeat=5) if sum(a) <= quota)
        assert exact == pytest.approx(best_tail(choice, quota, k))


@pytest.mark.parametrize("split", ("development", "expanded", "linear", "fair"))
def test_saved_bound_uses_fixed_quota(split):
    evidence = json.loads((HERE / f"fairness_{split}.json").read_text(encoding="utf-8"))
    assert evidence["disclaimer"] == NOTICE and evidence["split"] == split
    assert tuple(r["seed"] for r in evidence["records"]) == fairness.selected(split)
    prior = None
    if split != "fair":
        prior = json.loads((HERE / "reserve_development.json").read_text(encoding="utf-8"))["records"]
    for i,record in enumerate(evidence["records"]):
        for scene, ceiling in record["ceiling"].items():
            assert 0 <= ceiling <= 1
            base = record["panels"][CONTROL][scene]
            if prior:
                assert record["prefix"] == prior[i]["panels"][CONTROL][scene]["through10"]
                assert base["decision_hash"] == prior[i]["panels"][CONTROL][scene]["decision_hash"]
            for panel in record["panels"].values():
                card = panel[scene]
                assert card["trips"] <= base["trips"] <= 604
                if split == "fair":
                    assert card["trips"] == base["trips"]
                assert card["worst_decile"] <= ceiling + 1e-9
                assert panel["shift"]["decision_hash"] == panel["unseen"]["decision_hash"]
                assert card["revised_k"] == card["operating_k"] + 100
    independent = fairness.summary(evidence["records"])
    for method, by_scene in independent.items():
        for scene, card in by_scene.items():
            stored = evidence["summary"][method][scene]
            assert stored["passed"] == card["passed"]
            assert stored["means"] == pytest.approx(card["means"], abs=1e-8)
            assert stored["mean_ceiling"] == pytest.approx(card["mean_ceiling"], abs=1e-8)
            assert stored["delta_tail"] == pytest.approx(card["delta_tail"], abs=1e-8)


def test_replay_fresh_period_and_fixed_early_schedule():
    stored = json.loads((HERE / "fairness_fair.json").read_text(encoding="utf-8"))["records"][0]
    computed = fairness.period(stored["seed"], (0, 500, 5000), expanded=True, threshold=0.)
    assert computed["prefix"] == stored["prefix"]
    for name, panel in computed["panels"].items():
        for scene, card in panel.items():
            fixed = stored["panels"][name][scene]
            assert card["decision_hash"] == fixed["decision_hash"]
            assert card["revised_k"] == fixed["revised_k"]
            assert computed["ceiling"][scene] == pytest.approx(stored["ceiling"][scene])
    independent = replay(stored, "unseen")
    locked = [v for m in independent["decisions"] if m["day"] < 11 for v in m["orders"]]
    assert spec.digest(locked) == stored["prefix"]


def test_fair_selection_rules_on_saved_cohort():
    data = json.loads((HERE / "fairness_fair.json").read_text(encoding="utf-8"))
    for scene, proposed in data["summary"]["fair_500"].items():
        baseline = data["summary"][CONTROL][scene]
        assert proposed["passed"] >= max(29, baseline["passed"])
        assert proposed["extra_k"] <= .005 * baseline["means"]["revised_k"]
        if scene == "shift":
            assert proposed["delta_tail"] >= 0
        else:
            assert proposed["tail_ci"][0] > 0
