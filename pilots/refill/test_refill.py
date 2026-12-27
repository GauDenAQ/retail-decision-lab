"""Independent checks using artificial microcases and development seeds only."""

import json
from copy import deepcopy
from itertools import product
from math import exp, log, log1p

import lab  # set numeric thread count before importing NumPy
import numpy as np
import pytest

from projects.P13 import model
from studies.inventory import policy as frozen
from studies.inventory.forecast import Forecast

from . import api, audit as verifier, engine, policy
from .policy import Window, estimate, revise
from .spec import ADAPTIVE, DISCLAIMER, METHODS, SCENARIOS, digest, public


@pytest.fixture(scope="module")
def records():
    return {name: json.loads(json.dumps(api.run(4401, name), allow_nan=False))
            for name in SCENARIOS}


def test_contract_and_causality(records):
    assert len({r["input_hash"] for r in records.values()}) == 1
    for name, r in records.items():
        assert r["scenario"] == name and r["disclaimer"] == DISCLAIMER
        assert r["n"] == 180 and len(r["input_hash"]) == 64
        assert not api.audit(r)
        assert set(r["methods"]) == set(r["decisions"]) == set(METHODS)
        for key, metrics in r["methods"].items():
            assert metrics["violations"] == 0 and metrics["status"] == "FEASIBLE"
            assert metrics["trips"] == len(r["decisions"][key]) <= 604
            assert metrics["score"] == -sum(metrics[k] for k in (
                "transport_k", "holding_k", "shortage_cost_k", "terminal_cost_k"))
            assert metrics["demand_bundles"] == r["methods"]["baseline"]["demand_bundles"]
            if key in ADAPTIVE:
                assert r["updates"][key][0] == records["base"]["updates"]["reference"][0]
            else:
                assert r["decisions"][key] == records["base"]["decisions"][key]
    # Shock starts on day 7, so it cannot change the day-7 commitments for days 7,8,9.
    for key in METHODS:
        low, flip = records["shift"], records["reversal"]
        assert low["updates"][key][:3] == flip["updates"][key][:3]
        assert [x for x in low["decisions"][key] if x[1] < 10] == [
            x for x in flip["decisions"][key] if x[1] < 10]


def test_frozen_controls_and_truth(records):
    data, _ = public(4401)
    locked = frozen.plan(data)
    for fixed, old in [("baseline", "baseline"), ("reference", "candidate")]:
        assert [[r["id"], r["day"], r["target"]] for r in locked[old]] == (
            records["base"]["decisions"][fixed])
        for name, pct in [("base", 100), ("shift", 40)]:
            _, rng = public(4401)
            old_card = model.evaluate(data, {"rows": locked[old]}, {"rng": rng},
                                      {"stress_pct": pct})
            assert old_card["kpi"] == records[name]["methods"][fixed]["score"]


def test_hidden_demand_and_future_do_not_reach_planner(monkeypatch):
    data, rng = public(4402)
    forecast, locked = policy.initial(data)
    hidden = engine.future(data, rng, 100)
    other = hidden.copy()
    # Change only demand unobservable on the first block. Same stock, more unmet units.
    targets = model._book(data, locked["reference"])[:, :4]
    first = engine.observe(np.array(data["initial"]), targets, hidden[:, :4])
    other[:, :4][first.available == first.served] += 100
    assert other.sum() > hidden.sum()
    assert first.available.base is first.served.base is None
    assert not np.shares_memory(first.served, hidden)
    calls = []

    def watch(arg, pred, kind, start, window, budget, continuation):
        assert arg == data and pred is forecast
        assert not np.shares_memory(window.served, other)
        assert not np.shares_memory(window.available, hidden)
        assert window.served.shape == (180, 4 if start == 4 else 3)
        calls.append(start)
        return revise(arg, pred, kind, start, window, budget, continuation)

    monkeypatch.setattr(engine, "revise", watch)
    for key in ADAPTIVE:
        def replay(demand):
            return engine.execute(data, forecast, locked["reference"], key, demand)

        actual, more = replay(hidden), replay(other)
        assert actual[:2] == more[:2] and more[2]["score"] < actual[2]["score"]
        # The entire last block is already locked before opening day 10.
        other_end = hidden.copy()
        other_end[:, 10:] += 50
        assert replay(other_end)[:2] == actual[:2]
    assert calls == [4, 7, 10] * (3 * len(ADAPTIVE))


@pytest.mark.parametrize("quota", [0, 1, 2])
@pytest.mark.parametrize("terminal", [[0, 0], [1, 2]])
def test_single_day_exhaustive(quota, terminal):
    # Up to 25 target pairs, three equiprobable joint draws, no opening stock.
    paths = np.zeros((2, 3, 14), dtype=int)
    paths[:, :, -1] = [[3, 4, 4], [0, 2, 4]]
    means = np.ones((2, 14))
    means[:, 13] = paths[:, :, 13].mean(axis=1)
    pred = Forecast(means, np.zeros(2), paths, np.zeros((2, 21)))
    data = model.from_forecast([[0] * 14] * 2, [0, 0], [4, 4], quota, terminal=terminal)
    zero = np.zeros((2, 3), dtype=int)
    rows, r = revise(data, pred, "candidate", 13, Window(zero, zero), quota, [])
    assert r == 1.0 and all(row["day"] == 13 for row in rows)
    chosen = [0, 0]
    for row in rows:
        chosen[row["id"]] = row["target"]

    def cost(y):
        total = 3 * 25 * sum(v > 0 for v in y)
        for i in (0, 1):
            for d in paths[i, :, 13]:
                left = max(0, y[i] - d)
                total += left + 12 * (max(0, d-y[i]) + max(0, terminal[i]-left))
        return total

    possible = [y for y in product(range(5), repeat=2) if sum(v > 0 for v in y) <= quota]
    assert tuple(chosen) in possible and cost(chosen) == min(map(cost, possible))


def test_equality_is_censored_likelihood_grid():
    # For a=1, mu=1, h=1/2 the likelihood term is log(1-exp(-r)).
    one = np.ones((1, 1), dtype=int)
    r = estimate(one, Window(one, one), censored=True)
    def objective(x):
        return log1p(-exp(-x)) - 0.5 * (x - log(x) - 1)
    grid = max((i / 10000 for i in range(2000, 20001)), key=objective)
    assert abs(r-grid) <= .00005 and objective(r) >= objective(grid) - 1e-12
    assert r > 1 == estimate(one, Window(one, one), censored=False)
    assert estimate(one, Window(1000*one, 1000*one), censored=True) == 2


def test_exact_and_no_exposure():
    mean = np.full((1, 4), 5.)
    zero = np.zeros_like(mean, dtype=int)
    known = Window(zero + 10, zero + 3)
    for censor in [True, False]:
        assert estimate(mean, known, censored=censor) == pytest.approx(14.5/22.5)
        assert estimate(zero, Window(zero, zero), censored=censor) == 1.
    assert estimate(mean, Window(zero, zero), censored=True) == 1.
    assert estimate(mean, Window(zero, zero), censored=False) == .2
    # Depletion with a positive lower bound is information, not the same as no stock.
    assert estimate(mean, Window(zero+2, zero+2), censored=True) > 1.


def test_tiny_realized_ledger():
    data = model.from_forecast([[0]*14], [3], [4], 2, terminal=[2])
    # Empty trip, two units left overnight. Next day one arrives, four requested.
    triples = [[0, 0, 2], [0, 1, 3]]
    requests = [[1, 4] + [0]*12]
    card, view, periods = verifier.ledger(data, triples, requests)
    assert periods == [64, 0, 0, 24] and card["score"] == -88
    assert card["trips"] == 2 and card["empty_trips"] == 1
    assert card["fill_rate"] == .8 and card["delivered_bundles"] == 1
    assert view[0][0][:3] == [3, 3, 0] and view[1][0][:3] == [1, 3, 0]
    assert card["depleted_days"] == 13 and card["machine_days_short"] == 1
    rows = [{"id": i, "day": d, "target": y} for i, d, y in triples]
    assert engine.execute(data, None, rows, "reference", np.array(requests))[2] == card
    assert verifier.ledger(data, [], [[0]*14])[0]["fill_rate"] is None


def test_auditor_does_not_plan(records, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Verifier invoked planning or simulation code")

    for mod, names in [(api, ["run", "evaluate", "initial", "future", "commit"]),
                       (model, ["solve", "buffered", "replay", "evaluate", "_book"]),
                       (engine, ["execute", "observe", "revise", "future", "commit"]),
                       (policy, ["fit", "plan", "select", "estimate", "revise"])]:
        for name in names:
            monkeypatch.setattr(mod, name, forbidden)
    assert api.audit(records["reversal"]) == []


def test_detect_corrupted_decision_even_with_refreshed_hash(records):
    record = deepcopy(records["base"])
    rows = record["decisions"]["candidate"]
    rows.pop(-1)
    record["methods"]["candidate"]["decision_hash"] = digest(rows)
    record["updates"]["candidate"][-1]["committed"] = digest([r for r in rows if r[1] >= 10])
    errors = api.audit(record)
    assert "candidate.trips" in errors and "candidate.transport_k" in errors


@pytest.mark.parametrize("where,value", [
    (("n",), 180.), (("input_hash",), "bad"), (("scenario",), "unknown"),
    (("methods", "simple", "score"), float("nan")), (("methods", "state", "violations"), False),
    (("methods", "candidate", "score"), 0.), (("methods", "reference", "trips"), 0),
    (("decisions", "baseline", 0, 2), 99), (("decisions", "candidate", 1, 1), -1),
    (("decisions", "candidate", 0, 0), False), (("decisions", "naive"), None),
    (("updates", "candidate", 1, "factor"), 2.), (("updates", "state", 2, "observed"), "x"),
    (("updates", "candidate", 3, "remaining"), 604), (("updates", "simple"), []),
])
def test_reject_bad_record(records, where, value):
    r = deepcopy(records["base"])
    field = r
    for key in where[:-1]:
        field = field[key]
    field[where[-1]] = value
    assert api.audit(r)


def test_incomplete_invalid_and_duplicated(records):
    assert api.audit({}) and api.audit(None)
    for table in ("decisions", "methods", "updates"):
        r = deepcopy(records["shift"])
        del r[table]["candidate"]
        assert api.audit(r)
    r = deepcopy(records["base"])
    rows = r["decisions"]["candidate"]
    rows[1] = rows[0]
    assert api.audit(r)
    rows.extend([[0, 0, 1]] * 605)
    assert api.audit(r)
    for args in [(True, "shift"), (-1, "base"), (4402, "moderate"), (4402, None)]:
        with pytest.raises(ValueError):
            api.run(*args)
    z = np.zeros((2, 3), dtype=int)
    for invalid in (Window(z, z+1), Window(z, z[:, 1:]), Window(z, z-1),
                    Window(z.astype(float), z)):
        with pytest.raises(ValueError):
            estimate(z, invalid, censored=True)
    with pytest.raises(ValueError):
        engine.observe(np.zeros(2), z, z[:, 1:])
    with pytest.raises(ValueError):
        policy.initial({})
    with pytest.raises(ValueError):
        revise({}, None, "candidate", 4, None, 0, [])


def test_cluster_mean_and_worst_distinguish_minima():
    from .study import cluster_effect
    pair = {s: {"scores": {"candidate": a, "reference": b}}
            for s, a, b in zip((*SCENARIOS, "moderate"),
                              (-4, -7, -1, -500), (-9, -2, -1, -200))}
    assert cluster_effect(pair, "reference") == (0, 2)


def test_f01_reject_full_policy_swaps_and_extra_keys(records):
    original = records["reversal"]
    # Include the reported reference/state and simple/naive pairs.
    for i, a in enumerate(METHODS):
        for b in METHODS[i+1:]:
            copied = deepcopy(original)
            for table in ("methods", "decisions", "updates"):
                copied[table][a], copied[table][b] = copied[table][b], copied[table][a]
            errors = api.audit(copied)
            assert a + ".initial_hash" in errors and b + ".initial_hash" in errors
    assert api.audit({**original, "extra": 0})
    for table in ("methods", "updates", "decisions"):
        assert api.audit({**original, table: {**original[table], "extra": []}})


def test_f01_full_initial_calendar_and_policy_binding(records):
    data, _ = public(4401)
    locked = frozen.plan(data)
    for k in METHODS:
        source = "baseline" if k == "baseline" else "reference"
        old = "baseline" if k == "baseline" else "candidate"
        triples = [[x["id"], x["day"], x["target"]] for x in locked[old]]
        expected = digest(["P13/opening/v1", digest(data, ordered=True), k, source, triples])
        for r in records.values():
            assert r["methods"][k]["initial_hash"] == expected
    original = records["reversal"]
    assert len({m["initial_hash"] for m in original["methods"].values()}) == len(METHODS)
    # Even if a submitted state schedule carries the original reference label,
    # independent cross-checks bind all five openings to the complete reference.
    copied = deepcopy(original)
    for table in ("methods", "decisions", "updates"):
        copied[table]["reference"] = deepcopy(copied[table]["state"])
    copied["methods"]["reference"]["initial_hash"] = original["methods"]["reference"]["initial_hash"]
    errors = api.audit(copied)
    for k in ("reference", *ADAPTIVE):
        assert k + ".initial_hash" in errors


def test_f01_opening_precedes_future(monkeypatch):
    events = []
    bind, sample = api.commit, api.future

    def watch_commit(data, locked):
        events.append("commit")
        return bind(data, locked)

    def watch_future(*args):
        events.append("draw")
        return sample(*args)

    monkeypatch.setattr(api, "commit", watch_commit)
    monkeypatch.setattr(api, "future", watch_future)
    assert not api.audit(api.run(4403, "shift"))
    assert events == ["commit", "draw"]

