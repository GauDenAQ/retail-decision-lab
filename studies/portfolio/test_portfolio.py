"""Numerical certificates, data separation and mutation tests for the portfolio study."""

import copy
import json
import warnings

import numpy as np
import pytest
from scipy.optimize import linprog
from threadpoolctl import threadpool_limits

from projects.P08 import model
from retail_lab.world import make_world

from . import api, factors, inputs, optimize, validator


@pytest.fixture(scope="module", autouse=True)
def one_thread():
    with threadpool_limits(limits=1):
        yield


@pytest.fixture(scope="module")
def record():
    return json.loads(json.dumps(api.run(3201, "base"), allow_nan=False))


def test_paired_decisions_and_original_reference(record):
    shifted = api.run(3201, "shift")
    assert api.audit(record) == api.audit(shifted) == []
    assert shifted["decisions"] == record["decisions"]
    assert shifted["input_hash"] == record["input_hash"]
    assert shifted["outcome_hash"] != record["outcome_hash"]
    for method in inputs.NAMES:
        assert (
            shifted["methods"][method]["historical_score"]
            == record["methods"][method]["historical_score"]
        )
    world, truth = make_world(800, 3201)
    original = model.generate(world, {})
    reference = model.solve(original, {})
    assert record["decisions"]["reference"]["weights"] == [v["weight"] for v in reference["rows"]]
    expected = model.evaluate(original, reference, truth, {})
    metrics = record["methods"]["reference"]
    assert metrics["score"] == pytest.approx(expected["kpi"])
    assert metrics["profit"] == pytest.approx(expected["profit"])
    assert metrics["cvar"] == pytest.approx(expected["cvar"])
    assert metrics["score"] == pytest.approx(metrics["profit"] - metrics["penalty"])


def test_no_future_access(monkeypatch):
    observed = []
    allocate = api.allocate
    future = inputs.future

    def fit(data):
        assert set(data) == {"pre", "keys", "old", "loss", "settings"}
        assert set(data["settings"]) == {
            "fee",
            "alpha",
            "seconds",
            "penalty",
            "fund",
            "loss_limit",
            "cell_max",
            "product_max",
            "region_max",
            "min_short",
        }
        assert not data["loss"].flags.writeable
        decision, regimes = allocate(data)
        observed.append(inputs.fingerprint(decision))
        return decision, regimes

    def score(*args):
        assert len(observed) == 1
        return future(*args)

    monkeypatch.setattr(api, "allocate", fit)
    monkeypatch.setattr(inputs, "future", score)
    rec = api.run(3202, "shift")
    assert observed == [rec["decisions_hash"]]


def test_audit_never_calls_solver(record, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("solver called")

    for module, keys in [
        (model, ("solve", "baseline", "performance", "cvar", "linprog")),
        (api, ("run", "allocate", "measure")),
        (optimize, ("reference", "baseline", "candidate", "linprog")),
    ]:
        for key in keys:
            monkeypatch.setattr(module, key, forbidden)
    assert api.audit(record) == []


@pytest.mark.parametrize(
    "field",
    [
        "seed",
        "n",
        "test_n",
        "raw_equal_breaches",
        "scenario",
        "input_hash",
        "outcome_hash",
        "explanation",
        "unit",
        "repaired",
        "methods",
        "decisions_hash",
    ],
)
def test_missing_field_rejected(field, record):
    bad = dict(record)
    del bad[field]
    assert api.audit(bad)


@pytest.mark.parametrize("name", inputs.NAMES)
def test_reject_changed_values_even_after_refreshing_hash(name, record):
    for key in record["methods"][name]:
        bad = copy.deepcopy(record)
        bad["methods"][name][key] += 1
        assert api.audit(bad)
    for value in (True, float("nan"), "0.1", 0.8):
        bad = copy.deepcopy(record)
        bad["decisions"][name]["weights"][0] = value
        if value == value:
            bad["decisions_hash"] = inputs.fingerprint(bad["decisions"])
        assert api.audit(bad)
    bad = copy.deepcopy(record)
    if name == "baseline":
        bad["decisions"][name]["policy"] = "l1_repair"
    else:
        bad["decisions"][name]["proof"]["upper"] += 0.1
    bad["decisions_hash"] = inputs.fingerprint(bad["decisions"])
    assert api.audit(bad)


def test_reject_invalid_duals(record):
    for method in ("candidate", "reference"):
        bad = copy.deepcopy(record)
        proof = bad["decisions"][method]["proof"]
        if method == "candidate":
            proof["cuts"][0][1] += 0.02
        else:
            proof["tail"][0][1] += 0.02
        bad["decisions_hash"] = inputs.fingerprint(bad["decisions"])
        assert api.audit(bad)


def _fixture():
    data = inputs.training(3201)
    data["loss"] = np.full((10, 24), 0.03)
    return data


def test_minimum_repair_and_empty_set():
    data = _fixture()
    data["loss"][0, :12] = 0.16
    data["loss"][0, 12:] = 0.08
    decisions, regimes = api.allocate(data)
    fixed = np.asarray(decisions["baseline"]["weights"])
    assert decisions["baseline"]["policy"] == "l1_repair"
    # Reducing average loss from .120 to .115 saves .08 per unit moved.
    assert abs(fixed - data["old"]).sum() / 2 == pytest.approx(0.0625)
    for name in inputs.NAMES:
        validator.verify_proof(name, data, decisions[name], fixed, regimes)
    data["loss"][0, :] = 0.12
    with pytest.raises(RuntimeError, match="LP failed"):
        api.allocate(data)


def test_one_tight_liquidity_constraint():
    data = _fixture()
    data["settings"]["min_short"] = 0.71
    fixed = optimize.baseline(data)
    w = np.array(fixed["weights"])
    assert sum(v for v, (_, t, _) in zip(w, data["keys"]) if t == 0) == pytest.approx(0.71)
    assert abs(w - data["old"]).sum() / 2 == pytest.approx(0.21)
    validator.verify_proof("baseline", data, fixed, w, [])
    fixed["weights"] = data["old"].tolist()
    with pytest.raises(ValueError, match="liquidity"):
        validator.verify_proof("baseline", data, fixed, w, [])


def test_factors_match_orthogonal_known_shocks():
    from scipy.linalg import hadamard

    data = _fixture()
    p, t, g = np.asarray(data["keys"]).T
    mu = 0.01 + 0.005 * p + 0.002 * t + 0.001 * g
    z = hadamard(64)[:, 1:33] * np.sqrt(63 / 64)
    variance = np.array([0.10, 0.04, 0.06, 0.02])
    data["loss"] = mu * np.exp(
        np.sqrt(0.10) * z[:, :1]
        + np.sqrt(0.04) * z[:, 1 + p]
        + np.sqrt(0.06) * z[:, 4 + g]
        + np.sqrt(0.02) * z[:, 8:]
        - variance.sum() / 2
    )
    estimated, var = factors.estimate(data)
    np.testing.assert_allclose(estimated, mu, atol=1e-12)
    np.testing.assert_allclose(var, variance, atol=1e-12)
    one, two = factors.regimes(data)
    assert np.log(two).var(axis=0).mean() == pytest.approx(
        np.log(one).var(axis=0).mean(), abs=0.001
    )
    assert np.corrcoef(np.log(two).T)[0, -1] > np.corrcoef(np.log(one).T)[0, -1]
    data["loss"][1, 0] = np.nan
    with pytest.raises(ValueError):
        factors.estimate(data)


def test_tied_fractional_tail_and_score():
    data = _fixture()
    data["settings"]["alpha"] = 0.625
    losses = np.repeat(np.asarray([0.01, 0.02, 0.04, 0.10])[:, None], 24, axis=1)
    x = data["old"]
    assert validator._value(data, x, losses)["cvar"] == pytest.approx(800)
    np.testing.assert_allclose(optimize._tail_vector(losses, x, 1.5), 0.08)
    losses[2, 0:2] = (0.06, 0.02)
    losses[1] = 0.04
    a = validator._tail_cut(data, losses, x)
    gain = data["settings"]["fund"] * (
        data["pre"] - losses.mean(axis=0) - 0.45 * optimize._tail_vector(losses, x, 1.5)
    )
    np.testing.assert_allclose(a, gain)


@pytest.mark.parametrize("seed,scenario", [(True, "base"), (-1, "base"), (12.5, "base"), (11, "x")])
def test_validate_input(seed, scenario):
    with pytest.raises(ValueError):
        api.run(seed, scenario)


def _full_epigraph(data, regimes):
    """Small direct LP with auxiliary loss variables, no cutting-plane/dual code."""
    c = data["settings"]
    m = len(data["old"])
    s = len(regimes[0])
    size = 2 * m + 1 + len(regimes) * (s + 1)
    # w, abs deviations, guaranteed gain, (VaR, excess losses) per regime
    objective = np.zeros(size)
    objective[2 * m] = -1
    A, b = [], []

    def add(row, right):
        A.append(np.pad(np.asarray(row, float), (0, size - len(row))))
        b.append(float(right))

    for j in range(m):
        for sign in (-1, 1):
            row = np.zeros(2 * m)
            row[j] = sign
            row[m + j] = -1
            add(row, sign * data["old"][j])
    for p in range(3):
        add([k[0] == p for k in data["keys"]], c["product_max"])
    for g in range(4):
        add([k[2] == g for k in data["keys"]], c["region_max"])
    add([int(k[1] == 1) for k in data["keys"]], 1 - c["min_short"])
    for loss in data["loss"]:
        add(loss, c["loss_limit"])
    for i, L in enumerate(regimes):
        start = 2 * m + 1 + i * (s + 1)
        for j, loss in enumerate(L):
            row = np.zeros(size)
            row[:m] = loss
            row[start] = row[start + 1 + j] = -1
            add(row, 0)
        row = np.zeros(size)
        row[:m] = c["fund"] * (L.mean(axis=0) - data["pre"])
        row[m : 2 * m] = c["fee"] * 0.005 * c["fund"]
        row[2 * m] = 1
        row[start] = c["fund"] * c["penalty"]
        row[start + 1 : start + 1 + s] = row[start] / (s * (1 - c["alpha"]))
        add(row, -model.performance(data, data["old"], L)["kpi"])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*threads")
        res = linprog(
            objective,
            A_ub=A,
            b_ub=b,
            A_eq=[np.r_[np.ones(m), np.zeros(size - m)]],
            b_eq=[1],
            bounds=[(0, c["cell_max"])] * m + [(0, None)] * (size - m),
            options={"threads": 1},
        )
    assert res.success
    return -res.fun


@pytest.mark.parametrize("seed", [3201, 3202, 3203])
def test_bounds_bracket_full_lp(seed):
    data = _fixture()
    data["settings"]["alpha"] = 0.78
    rng = np.random.default_rng(seed)
    regimes = [rng.uniform(0.003, 0.04, size=(19, 24)) for _ in range(2)]
    sol = optimize.candidate(data, regimes, data["old"])
    gap = validator.verify_proof("candidate", data, sol, data["old"], regimes)
    optimal = _full_epigraph(data, regimes)
    upper = sol["proof"]["upper"]
    assert upper - gap - 1e-6 <= optimal <= upper + 1e-6
    assert gap <= 0.025 + 1e-6
