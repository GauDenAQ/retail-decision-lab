"""Recovery evidence. The quarantined case is used only as a single regression."""

from copy import deepcopy
import itertools
import json
from pathlib import Path

import numpy as np
import pytest

from pilots.deposits import api as original, validator, planner, population as p
from . import api, solver
from .diagnose import INCIDENT


@pytest.mark.parametrize("robust", [False, True])
def test_matches_independent_customer_domain_oracle(robust):
    for seed in range(4501, 4510):
        r = np.random.default_rng(seed)
        q = p.Known(
            np.array([0, 1, 1, 8], np.int64),
            np.array([6500000, 2300000, 3800000, 5500000], np.int64),
            r.integers(300000, 3000000, 4, dtype=np.int64),
            r.uniform(0.1, 0.7, 4),
            r.uniform(0.015, 0.038, 4),
            np.array(
                [[90, 182, 365], [91, 181, 365], [92, 183, 365], [91, 180, 366]],
                np.int64,
            ),
        )
        w = validator.Witness(q, robust)
        sets = [[None] + [k for k in w.use if k[0] == g] for g in (0, 1, 8)]
        candidates = ([k for k in row if k] for row in itertools.product(*sets))
        target = max(w.value(keys) for keys in candidates if w.fits(keys))
        prog = planner.build(q, curves=robust, common=robust)
        cols, cert, _ = solver.solve(prog)
        keys = [prog.labels[c] for c in cols]
        assert w.fits(keys)
        assert abs(w.value(keys) - target) < 1e-7
        assert abs(prog.score(cols) - target) < 1e-7
        assert w.verify_bound(cert, target)[1] >= 1


@pytest.mark.parametrize("regimes", [1, 4])
def test_random_cost_tables_including_positive_and_negative_columns(regimes):
    for seed in range(4501, 4531):
        r = np.random.default_rng(seed)
        groups = (1, 3, 5, 8)
        labels = tuple((g, m, 10) for g in groups for m in (3, 6, 12))
        n = len(labels)
        program = planner.Program(
            labels,
            r.integers(0, 7, (4, n), dtype=np.int64),
            np.array([10, 12, 14, 14]),
            r.uniform(-4, 25, (regimes, n)),
            r.uniform(0, 8, (3, n)),
            np.array([7.0, 9.0, 14.0]),
            r.uniform(0, 5, (regimes, 3)),
        )
        expected = 0.0
        for row in itertools.product(
            *[[-1, 3 * i, 3 * i + 1, 3 * i + 2] for i in range(4)]
        ):
            cols = [j for j in row if j >= 0]
            if not program.feasible(cols):
                continue
            amounts = program.volume[:, cols].sum(axis=1)
            value = min(
                sum(program.raw[k, j] for j in cols)
                - sum(
                    program.price[k, b] * max(0.0, amounts[b] - program.quota[b])
                    for b in range(3)
                )
                for k in range(regimes)
            )
            expected = max(expected, value)
        chosen, cert, _ = solver.solve(program)
        assert abs(program.score(chosen) - expected) < solver.GUARD
        assert program.feasible(chosen)
        assert cert["upper"] >= expected - solver.GUARD


def tiny(use):
    return planner.Program(
        ((0, 6, 10),),
        np.array([[use, 0, 0, 0]], np.int64).T,
        np.array([10, 1, 1, 1], np.int64),
        np.array([[25.0]]),
        np.zeros((3, 1)),
        np.ones(3),
        np.ones((1, 3)),
    )


def test_exact_capacity_one_unit_over_and_empty_population():
    assert solver.solve(tiny(10))[0] == [0]
    assert solver.solve(tiny(11))[0] == []
    z = np.empty(0, np.int64)
    q = p.Known(z, z, z, z.astype(float), z.astype(float), np.empty((0, 3), np.int64))
    for name, d in solver.choose(q).items():
        assert d["rows"] == [] and d["objective"] == 0
        if d["certificate"]:
            validator.Witness(q, name == "candidate").verify_bound(d["certificate"], 0)


def test_resource_limit_refuses_to_return_a_partial_incumbent(monkeypatch):
    monkeypatch.setattr(solver, "PAIR_LIMIT", 0)
    with pytest.raises(ArithmeticError, match="incomplete"):
        solver.solve(tiny(10))


def test_prices_are_only_hints(monkeypatch):
    # Zero prices are valid but weak. A wide LP gap must not be mistaken for optimality.
    program = tiny(11)
    loose = solver.Prices(
        np.ones(1), np.zeros(4), np.zeros(3), 25.0, np.r_[0.0, 25.0, np.zeros(11)]
    )
    monkeypatch.setattr(solver, "prices", lambda _: loose)
    chosen, _, work = solver.solve(program)
    assert chosen == [] and work["bands"] > 1


def test_no_use_of_integer_solver_or_optimizer_during_audit(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("forbidden solver call")

    for key in ("milp", "optimize", "choose", "linprog"):
        monkeypatch.setattr(planner, key, forbidden)
    records = [
        json.loads(json.dumps(api.run(4501, c), allow_nan=False)) for c in p.SCENARIOS
    ]
    assert len({r["decisions_hash"] for r in records}) == 1
    assert len({r["outcome_hash"] for r in records}) == 3
    assert api.audit is original.audit
    monkeypatch.setattr(solver, "linprog", forbidden)
    monkeypatch.setattr(solver, "solve", forbidden)
    for r in records:
        untouched = deepcopy(r)
        assert api.audit(r) == [] and r == untouched


def test_original_rejection_is_a_real_gap():
    corrected = api.run(INCIDENT, "base")
    assert original.audit(corrected) == []
    _, q, _ = validator._rebuild(INCIDENT)
    ref = planner.build(q, curves=False, common=False)
    w = validator.Witness(q, False)
    previous = [7, 21, 42, 51, 78, 87, 102]
    better = [7, 16, 18, 40, 51, 78, 87, 102]
    for cols in (previous, better):
        keys = [ref.labels[i] for i in cols]
        assert w.fits(keys) and ref.feasible(cols)
        assert abs(w.value(keys) - ref.score(cols)) < 1e-7
    assert abs(ref.score(better) - ref.score(previous) - 5666.699078903279) < 1e-7
    d = corrected["decisions"]["reference"]
    assert abs(d["objective"] - ref.score(better)) < 1e-7
    assert (
        abs(corrected["decisions"]["candidate"]["objective"] - 46481.173627895536)
        < 1e-7
    )
    with pytest.raises(ValueError, match="exceeds submitted"):
        w.verify_bound(d["certificate"], ref.score(previous))


@pytest.mark.parametrize(
    "dest,source", [("candidate", "reference"), ("reference", "candidate")]
)
def test_rehashed_substitution_still_rejected(dest, source):
    record = api.run(4501, "base")
    _, q, f = validator._rebuild(4501)
    d = record["decisions"][dest]
    d["rows"] = deepcopy(record["decisions"][source]["rows"])
    keys = [tuple(row[k] for k in ("group", "months", "bp")) for row in d["rows"]]
    d["objective"] = validator.Witness(q, dest == "candidate").value(keys)
    record["methods"][dest] = validator._ledger(q, f, "base", keys, d["objective"])
    record["decisions_hash"] = p.digest(record["decisions"])
    assert original.audit(record) == [
        "Feasible choice exceeds submitted integer objective"
    ]


def test_evidence_has_no_quarantined_case_in_development():
    folder = Path(__file__).resolve().parent
    dev = json.loads((folder / "development.json").read_text(encoding="utf8"))
    issue = json.loads((folder / "incident.json").read_text(encoding="utf8"))
    assert {r["seed"] for r in dev["decisions"]} == set(range(4501, 4531))
    assert dev["records"] == 90 and dev["scores_checked"] == 540
    assert (
        dev["scores_changed"]
        == dev["decision_rows_changed"]
        == dev["failed_original_audits"]
        == 0
    )
    assert issue["seed"] == INCIDENT and issue["stage"] == "quarantined_regression"
    assert issue["programs"]["reference"]["objective_change_k"] > 5600
    assert issue["programs"]["candidate"]["objective_change_k"] == 0
