"""Cash counterexamples, small exact oracles, timing boundaries and audit failures."""

import copy
from datetime import date
import itertools
import json
import math
from statistics import NormalDist
from types import SimpleNamespace

import lab  # noqa: F401
import numpy as np
import pytest

from projects.P03 import model
from projects.P03.funding import term_days
from retail_lab.world import make_world

from . import api, cash, planner, population as p, proof, validator


def known(group, amount, balance, p0, slope, days=None):
    if days is None:
        days = [[91, 182, 365]] * len(group)
    return p.Known(
        np.array(group, dtype=np.int64),
        np.rint(np.array(amount) * 100).astype(np.int64),
        np.rint(np.array(balance) * 100).astype(np.int64),
        np.array(p0, float),
        np.array(slope, float),
        np.array(days, np.int64).reshape((-1, 3)),
    )


def test_contract_eligibility_days_and_canonical_alignment():
    w, _ = make_world(220, 4501)
    w["deposit_due"] = (np.arange(220) * 7 + 5) % 30 + 1
    ix, q = p.prepare(w)
    original = model.generate(w, {})
    assert len(ix) == original["eligible"] > 0
    for j, (i, c) in enumerate(zip(ix, original["clients"], strict=True)):
        assert c["id"] == i
        assert c["group"] == q.group[j]
        assert c["p0"] == pytest.approx(q.p0[j])
        assert c["elasticity"] == pytest.approx(q.elasticity[j])
        assert [
            term_days(date.fromisoformat(c["maturity"]), m) for m in p.TERMS
        ] == list(q.days[j])
    perm = np.random.default_rng(4502).permutation(220)
    other = {k: (v[perm] if k != "rng" else v) for k, v in w.items()}
    assert p.inputs_hash(*p.prepare(other)) == p.inputs_hash(ix, q)
    w["deposit_due"][4] = 0
    with pytest.raises(ValueError):
        p.prepare(w)


def test_cash_contract_hand_example():
    # One eligible product, one draw, bypass approval to isolate money arithmetic.
    q = SimpleNamespace(limits=[10**15] * 4, quota=np.array([0.0, 0.0, 80000 / 10000]))

    def item(*args):
        return dict(
            product=np.array([100000.0]),
            transfer=np.array([12000.0]),
            volume=np.array([8.8]),
            switch_cost=np.array([72.0]),
            bonus=np.array([100.0]),
            organic=np.array([0.0]),
            contacts=1,
            principal=10_000_000,
            reserve=(10_000 + 40) * p.DEN,
        )

    d = dict(rows=[dict(group=0, months=12, bp=10)], objective=0)
    out = cash._settle_one(q, d, item, np.array([0, 0, 200]), 1)
    assert out["score"] == pytest.approx(1407.60)
    assert out["bank_k"] == 88000
    assert out["surplus_cost_k"] == pytest.approx(20)
    assert out["reserved_k"] == 100.4


def test_native_paths_pay_organic_and_cap_transfer():
    # A second, unoffered group makes the first group legal at the 40% contractual limit.
    q = known([0, 1], [100000, 150000], [12000, 0], [0.0, 1.0], [0.1, 0.1])
    d = dict(a=dict(rows=[dict(group=0, months=12, bp=10)], objective=0))

    def measure(base):
        f = p.Hidden(np.array([base, 1.0]), q.elasticity, np.zeros(1), np.zeros((1, 2)))
        return cash.settle(q, f, d, [165, 190, 200], 0.0)["a"]

    new = measure(0.0)
    assert (
        new["product_k"] == 100000
        and new["bank_k"] == 88000
        and new["internal_k"] == 12000
    )
    assert new["interest_k"] == pytest.approx(100)
    assert new["internal_cost_k"] == pytest.approx(72)
    assert new["value_k"] == pytest.approx(5500 * 0.02)
    assert new["score"] == pytest.approx(5500 * 0.02 - 82500 * 0.0025 - 72 - 100 - 0.4)
    auto = measure(1.0)
    assert auto["organic_interest_k"] == 100 and auto["product_k"] == 0
    assert auto["score"] == pytest.approx(-100.4)
    assert auto["negative_paths"] == 2


@pytest.mark.parametrize(
    "group,prob,elastic",
    [
        ([], [], []),
        ([0, 1], [1.0, 1.0], [0.02, 0.02]),
        ([0, 1], [0.35, 0.5], [0.0, 0.0]),
    ],
)
def test_wasteful_offers_can_be_refused(group, prob, elastic):
    q = known(group, [100000] * len(group), [60000] * len(group), prob, elastic)
    decision = planner.choose(q)
    for m in ("candidate", "reference", "baseline", "balance", "marginal"):
        assert decision[m]["rows"] == []
        assert decision[m]["objective"] == 0


def test_reserve_exact_boundary_and_one_cent_over():
    def make(other):
        q = known(
            [0, 1],
            [36500, other],
            [500, 0],
            [0.0, 0.0],
            [0.1, 0.0],
            [[90, 180, 365], [90, 180, 365]],
        )
        return planner.build(q)

    # 36500 * 30 * 180 / 3650000 + 0.40 = 54.4. Required total 108800.
    a = make(72300)
    j = a.labels.index((0, 6, 30))
    assert a.use[0, j] == a.limits[0] and a.feasible([j])
    assert not make(72299.99).feasible([j])
    assert not a.feasible([j, j])


def _small_oracle(q, robust):
    """Hand quadrature and exhaustive choices, independent of Program and scorer."""
    root = math.sqrt(10.0)
    outer, inner = math.sqrt(5 + root), math.sqrt(5 - root)
    w, v = (7 - 2 * root) / 60, (7 + 2 * root) / 60
    nodes = (
        [(-outer, w), (-inner, v), (0.0, 8 / 15), (inner, v), (outer, w)]
        if robust
        else [(0.0, 1.0)]
    )
    normal = NormalDist()

    def renew(x, z):
        if not robust or x == 1.0 or x == 0.0:
            return x
        return normal.cdf((normal.inv_cdf(x) - 0.4 * z) / math.sqrt(0.84))

    total = sum(int(c) for c in q.cents)
    caps = np.array([int(total * 365 * 5), 42 * total, 60 * total, 40 * total])
    demand = total / 100 * np.array([0.018 * 91, 0.030 * 182, 0.022 * 365])
    universe = []
    for g in sorted(set(q.group)):
        options = [(np.zeros(4), np.zeros((len(nodes), 3)), 0.0)]
        for t, bp in itertools.product(range(3), (10, 20, 30)):
            usage = np.zeros(4, np.int64)
            flows = np.zeros((len(nodes), 3))
            fee = 0.0
            for j in np.flatnonzero(q.group == g):
                a = q.cents[j] / 100
                days = int(q.days[j, t])
                usage[0] += int(q.cents[j]) * days * bp + 40 * 3650000
                usage[t + 1] += int(q.cents[j]) * 100
                fee += 0.4
                moved = min(q.balance[j] / 100, 0.21 * a)
                y = q.p0[j] + (1 - q.p0[j]) * (
                    1 - math.exp(-bp * q.elasticity[j] * (1.12, 1.0, 0.82)[t])
                )
                for h, (z, weight) in enumerate(nodes):
                    yes = renew(y, z)
                    change = yes - renew(q.p0[j], z)
                    flows[h, t] += (a - moved) * days * change
                    fee += (
                        weight * (moved * change * 60 + a * yes * bp) * days / 3650000
                    )
            options.append((usage, flows, fee))
        universe.append(options)
    best = 0.0
    for options in itertools.product(*universe):
        if np.any(sum(x[0] for x in options) > caps):
            continue
        flows = sum(x[1] for x in options)
        cost = sum(x[2] for x in options)
        goals = []
        for rates in (
            (165, 190, 215),
            (120, 145, 170),
            (205, 170, 125),
            (205, 230, 255),
        ):
            goals.append(
                sum(
                    wt
                    * (
                        np.minimum(y, demand) @ rates
                        - 25 * np.maximum(y - demand, 0).sum()
                    )
                    for y, (_, wt) in zip(flows, nodes)
                )
                / 3650000
                - cost
            )
        value = (
            0.8 * (0.4 * goals[0] + 0.2 * sum(goals[1:])) + 0.2 * min(goals)
            if robust
            else goals[0]
        )
        best = max(best, value)
    return best


@pytest.mark.parametrize("robust", [False, True])
def test_finite_optimization_and_bound_against_independent_oracle(robust):
    for seed in range(4501, 4508):
        rng = np.random.default_rng(seed)
        q = known(
            [0, 1, 1, 3],
            [65000, 23000, 38000, 55000],
            rng.integers(3000, 30000, 4),
            rng.uniform(0.1, 0.7, 4),
            rng.uniform(0.015, 0.038, 4),
            [[90, 182, 365], [91, 181, 365], [92, 183, 365], [91, 180, 366]],
        )
        target = _small_oracle(q, robust)
        prog = planner.build(q, curves=robust, common=robust)
        columns, cert = planner.optimize(prog)
        assert prog.score(columns) == pytest.approx(target, abs=1e-7)
        assert cert["upper"] + 1e-7 >= target
        assert prog.feasible(columns)
        verifier = validator.Witness(q, robust)
        nodes, leaves = verifier.verify_bound(cert, target)
        assert 0 < leaves <= nodes
        with pytest.raises(ValueError, match="exceeds submitted"):
            verifier.verify_bound(cert, target - 0.001)


@pytest.fixture(scope="module")
def actual():
    return json.loads(json.dumps(api.run(4501, "base"), allow_nan=False))


def test_identical_information_fresh_noise_and_accounting(actual):
    for scenario in ("base", "shift", "reversal"):
        result = api.run(4501, scenario)
        assert not api.audit(result)
        for key in ("decisions", "decisions_hash", "input_hash"):
            assert result[key] == actual[key]
        assert (result["outcome_hash"] == actual["outcome_hash"]) == (
            scenario == "base"
        )
        for stats in result["methods"].values():
            assert stats["score"] == pytest.approx(stats["value_k"] - stats["cost_k"])
            assert stats["bank_k"] == pytest.approx(
                stats["product_k"] - stats["internal_k"]
            )
            assert stats["organic_interest_k"] <= stats["interest_k"] + 1e-8
            assert (
                stats["interest_k"] + stats["contact_k"] <= stats["reserved_k"] + 1e-8
            )
    assert api.run(4501, "reversal")["methods"]["reference"]["score"] < 0


def test_mutating_outcomes_cannot_change_decision(monkeypatch, actual):
    original = api.make_world

    def patched(n, seed):
        w, t = original(n, seed)
        t["demand"][:] = 100
        t["sensitivity"][:] = 0
        return w, t

    monkeypatch.setattr(api, "make_world", patched)
    altered = api.run(4501, "base")
    assert altered["input_hash"] == actual["input_hash"]
    assert altered["decisions"] == actual["decisions"]
    assert altered["methods"]["candidate"]["bank_k"] == 0
    assert altered["methods"]["candidate"]["score"] < 0


def test_audit_independent_of_solver_and_measurement(actual, monkeypatch):
    def never(*args, **kwargs):
        raise AssertionError("called model during audit")

    for module, names in (
        (planner, ["optimize", "choose", "build", "linprog", "milp"]),
        (cash, ["settle"]),
        (p, ["prepare", "future"]),
        (api, ["run"]),
    ):
        for name in names:
            monkeypatch.setattr(module, name, never)
    assert api.audit(actual) == []


@pytest.mark.parametrize(
    "source,destination", [("reference", "candidate"), ("candidate", "reference")]
)
def test_substitute_rows_recompute_scores_and_digests(actual, source, destination):
    record = copy.deepcopy(actual)
    _, known, hidden = validator._rebuild(record["seed"])
    d = record["decisions"][destination]
    d["rows"] = record["decisions"][source]["rows"]
    keys = [tuple(row[k] for k in ("group", "months", "bp")) for row in d["rows"]]
    witness = validator.Witness(known, destination == "candidate")
    before = d["objective"]
    d["objective"] = witness.value(keys)
    assert witness.fits(keys) and d["objective"] < before - 4000
    record["methods"][destination] = validator._ledger(
        known, hidden, "base", keys, d["objective"]
    )
    record["decisions_hash"] = p.digest(record["decisions"])
    assert api.audit(record) == ["Feasible choice exceeds submitted integer objective"]


def test_exhausted_certificate_is_a_failure(actual, monkeypatch):
    monkeypatch.setattr(proof, "MAX_NODES", 1)
    assert api.audit(actual) == ["Proof budget exhausted, no certification"]


def test_optimum_proof_needs_neither_strong_prices_nor_nonempty_plan():
    q = known([1, 4, 9], [60000] * 3, [12000] * 3, [0.5, 0.4, 0.35], [0.01, 0.02, 0.03])
    for robust in (False, True):
        w = validator.Witness(q, robust)
        labels = list(w.use)
        all_keys = itertools.product(
            *[[None] + [k for k in labels if k[0] == g] for g in (1, 4, 9)]
        )
        options = [[k for k in row if k] for row in all_keys]
        feasible = [w.value(row) for row in options if w.fits(row)]
        marks = {k: float((w.w @ w.flows[k]) @ w.rates[0] - w.fees[k]) for k in labels}
        upper = sum(
            max([0.0] + [marks[k] for k in labels if k[0] == g]) for g in (1, 4, 9)
        )
        cert = dict(
            mixture=[1] + [0] * (len(w.rates) - 1),
            quota_prices=[0] * (len(w.w) * 3),
            resource_prices=[0] * 4,
            upper=upper,
        )
        w.verify_bound(cert, max(feasible))
        with pytest.raises(ValueError, match="exceeds submitted"):
            w.verify_bound(cert, min(feasible))
    empty = known([], [], [], [], [])
    for k, d in planner.choose(empty).items():
        if k in ("reference", "candidate"):
            assert validator.Witness(empty, k == "candidate").verify_bound(
                d["certificate"], 0
            ) == (0, 1)


@pytest.mark.parametrize(
    "mutation",
    [
        "repeat",
        "invalid",
        "bool",
        "bound",
        "mixture",
        "shadow",
        "spoof",
        "swap",
        "loss",
        "method",
        "missing",
        "hidden",
        "call",
        "same_group",
        "nan",
    ],
)
def test_tampering_after_rehash_rejected(actual, mutation):
    r = copy.deepcopy(actual)
    d = r["decisions"]["candidate"]
    metrics = r["methods"]["candidate"]
    if mutation == "repeat":
        d["rows"].append(d["rows"][0].copy())
    elif mutation == "invalid":
        d["rows"][0]["bp"] = 25
    elif mutation == "bool":
        d["rows"][0]["group"] = False
    elif mutation == "bound":
        d["certificate"]["upper"] = d["objective"]
    elif mutation == "mixture":
        d["certificate"]["mixture"][1] += 0.01
    elif mutation == "shadow":
        d["certificate"]["quota_prices"][0] = -1
    elif mutation == "spoof":
        r["decisions"]["baseline"] = copy.deepcopy(r["decisions"]["marginal"])
        r["methods"]["baseline"] = copy.deepcopy(r["methods"]["marginal"])
    elif mutation == "swap":
        r["decisions"]["candidate"], r["decisions"]["reference"] = (
            r["decisions"]["reference"],
            d,
        )
    elif mutation == "loss":
        metrics["score"] -= 1.0
    elif mutation == "method":
        del r["methods"]["balance"]
    elif mutation == "missing":
        del d["rows"]
    elif mutation == "hidden":
        r["scenario"] = "shift"
    elif mutation == "call":
        metrics["contacts"] = True
    elif mutation == "same_group":
        d["rows"][1]["group"] = d["rows"][0]["group"]
    elif mutation == "nan":
        metrics["bank_k"] = float("nan")
    r["decisions_hash"] = p.digest(r["decisions"])
    assert api.audit(r)


@pytest.mark.parametrize(
    "seed,mode", [(-1, "base"), (True, "base"), (4501.0, "base"), (4501, "unknown")]
)
def test_invalid_calls_rejected(seed, mode):
    with pytest.raises(ValueError):
        api.run(seed, mode)
    assert api.audit({"seed": seed, "scenario": mode})


def test_jensen_counterexample():
    # Two equiprobable totals on either side of one yearly quota invalidate
    # "payoff at average inflow = average payoff". Interest cancels in the contrast.
    def benefit(principal):
        return (200 * min(principal, 100000) - 25 * max(0, principal - 100000)) / 10000

    assert benefit(100000) == 2000
    assert (benefit(0) + benefit(200000)) / 2 == 875


def test_exact_contract_rejects_cap_exceeded_by_one_cent():
    # A 12m offer on the first group uses 40% of the principal, exactly at the limit.
    q = known([0, 1], [100000, 150000], [100, 100], [0.0, 0.0], [0.05, 0.05])
    plan = planner.build(q)
    j = plan.labels.index((0, 12, 10))
    assert plan.use[3, j] == plan.limits[3] and plan.feasible([j])
    q2 = known([0, 1], [100000.01, 149999.99], [100, 100], [0.0, 0.0], [0.05, 0.05])
    assert not planner.build(q2).feasible([j])


def test_solver_failure_kept_visible(monkeypatch):
    q = known([0, 1], [100000, 150000], [100, 100], [0.0, 0.0], [0.05, 0.05])
    monkeypatch.setattr(
        planner, "milp", lambda *a, **kw: SimpleNamespace(success=False, x=None)
    )
    with pytest.raises(RuntimeError, match="MILP"):
        planner.optimize(planner.build(q))


def test_shift_is_not_an_observed_feature(actual):
    result = api.run(4501, "shift")
    other = api.run(4501, "reversal")
    assert result["decisions"] == other["decisions"] == actual["decisions"]
    for name in p.POLICIES:
        # Same rho and latent noise in shift and reversal. Only spreads differ.
        a = result["methods"][name]
        b = other["methods"][name]
        assert a["cost_k"] == b["cost_k"] and a["bank_k"] == b["bank_k"]
    assert (
        result["methods"]["candidate"]["score"]
        != other["methods"]["candidate"]["score"]
    )


def test_development_consistency():
    import csv
    import hashlib
    from pathlib import Path
    from statistics import fmean

    root = Path(__file__).resolve().parent
    plan = (root / "PROTOCOL.md").read_bytes().replace(b"\r\n", b"\n")
    assert (
        hashlib.sha256(plan).hexdigest()
        == "a65932127f0611d84c4519be8d0788c99622f374807f724d9c25c12cd7a7d7e1"
    )
    with (root / "by_seed.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    summary = json.loads((root / "summary.json").read_text(encoding="utf8"))
    assert len(rows) == 90 and summary["seeds"] == list(range(4501, 4531))
    assert summary["stage"] == "development"
    for seed in summary["seeds"]:
        group = [r for r in rows if int(r["seed"]) == seed]
        assert {r["scenario"] for r in group} == set(p.SCENARIOS)
        assert len({(r["input_hash"], r["decisions_hash"]) for r in group}) == 1
    for key, stats in summary["scenarios"].items():
        local = [r for r in rows if r["scenario"] == key]
        for label, metrics in stats["means"].items():
            assert fmean(float(r[label]) for r in local) == pytest.approx(
                metrics["score"]
            )
            assert metrics["violations"] == 0
        for label, stats_pair in stats["paired"].items():
            delta = [float(r["candidate"]) - float(r[label]) for r in local]
            assert fmean(delta) == pytest.approx(stats_pair["mean"])
            assert sum(d > 1e-8 for d in delta) == stats_pair["wins"]
        assert stats["min_delta"]["delta"] == min(float(r["delta"]) for r in local)


def test_shared_contract_has_one_unit_per_seed_and_two_separate_minima():
    import csv
    from pathlib import Path
    from .paired import grouped

    root = Path(__file__).resolve().parent
    with (root / "by_seed.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    published = json.loads((root / "aggregate.json").read_text(encoding="utf8"))
    computed = grouped(rows)
    assert computed["effects"] == published["effects"]
    for key, stats in computed["paired"].items():
        for metric, value in stats.items():
            assert value == pytest.approx(published["paired"][key][metric])
    # Worst reference and candidate occur in different scenarios.
    for row, left, right in zip(rows[:3], [10, 5, 6], [3, 11, 6]):
        row.update(candidate=left, reference=right, delta=left - right)
    first = grouped(rows)["effects"][0]
    assert first["mean_delta"] == pytest.approx(1 / 3)
    assert first["worst_delta"] == 2
    rows[1]["decisions_hash"] = "mismatch"
    with pytest.raises(ValueError, match="plans"):
        grouped(rows)
