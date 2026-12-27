"""Contract, independence, parity, information barriers and saved-file mutations."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import orjson
import pytest

from projects.P13 import model
from . import api, policy
from .api import audit, run
from .forecast import fit
from .policy import reprice
from .spec import CONFIG, DISCLAIMER, LEVELS, METHODS, N, digest, instance


@pytest.fixture(scope="module")
def pair():
    return {scenario: run(3501, scenario) for scenario in LEVELS}


def test_saved_json_and_scenario_blindness(pair):
    cache = Path(__file__).resolve().parents[2] / ".cache" / "inventory"
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as folder:
        f = Path(folder) / "record.json"
        for item in pair.values():
            f.write_text(json.dumps(item, allow_nan=False, ensure_ascii=False), encoding="utf-8")
            decoded = json.loads(f.read_text(encoding="utf-8"))
            assert audit(decoded) == []
            assert decoded["disclaimer"] == DISCLAIMER
            assert decoded["n"] == N
            assert set(decoded["methods"]) == set(METHODS)
            assert f.stat().st_size < 100_000
        corrupted = deepcopy(pair["base"])
        corrupted["decisions"]["candidate"][0]["target"] = 0
        f.write_text(json.dumps(corrupted), encoding="utf-8")
        assert any("capacity" in e for e in audit(json.loads(f.read_text(encoding="utf-8"))))
    a, b = pair["base"], pair["shift"]
    assert a == run(3501, "base")
    assert a["input_hash"] == b["input_hash"] and a["decisions"] == b["decisions"]
    assert a["methods"]["candidate"]["score"] != b["methods"]["candidate"]["score"]


def test_v110_parity_and_accounting(pair):
    d, truth = instance(3501)
    for scenario, record in pair.items():
        assert record["input_hash"] == sha256(orjson.dumps(d)).hexdigest()
        for name, solve in [("baseline", model.solve), ("reference", model.buffered)]:
            ref = solve(d, CONFIG)
            assert record["decisions"][name] == ref["rows"]
            evaluated = model.evaluate(d, ref, deepcopy(truth), dict(CONFIG, stress_pct=LEVELS[scenario]))
            assert record["methods"][name]["score"] == evaluated["kpi"]
        for card in record["methods"].values():
            assert card["violations"] == 0 and card["trips"] <= 604
            assert card["score"] == -sum(card[k] for k in (
                "transport_k", "holding_k", "shortage_cost_k", "terminal_cost_k"))
            assert card["fill_rate"] == (
                card["demand_bundles"] - card["shortage_bundles"]) / card["demand_bundles"]
            assert (sum(d["initial"]) + card["delivered_bundles"]
                    == card["demand_bundles"] - card["shortage_bundles"] + card["final_bundles"])
        a, b = record["methods"]["baseline"], record["methods"]["reference"]
        assert a["trips"] == b["trips"]
        assert a["shortage_bundles"] >= b["shortage_bundles"]
        assert a["terminal_shortfall_bundles"] >= b["terminal_shortfall_bundles"]
        assert a["holding_k"] <= b["holding_k"]


def test_menu_protects_only_its_own_planning_objective(pair):
    d, _ = instance(3501)
    paths = fit(d["history"]).paths
    plans = pair["base"]["decisions"]
    calendars = np.stack([model._book(d, plans[k]) for k in METHODS], axis=1)
    estimated = reprice(d, paths, calendars).sum(axis=0)
    assert estimated[2] <= min(estimated[:2])
    actual = pair["shift"]["methods"]
    assert actual["candidate"]["score"] < actual["reference"]["score"]


def test_advance_one_slot_example(pair):
    d, _ = instance(3501)
    paths = fit(d["history"]).paths
    plans = pair["base"]["decisions"]
    chosen = model._book(d, plans["candidate"])
    incumbent = model._book(d, plans["reference"])
    assert chosen[0].tolist() == [0]*12 + [11, 0]
    assert incumbent[0].tolist() == [0]*13 + [7]
    dropped = chosen.copy()
    dropped[0, 12] = 0
    values = reprice(d, paths, np.stack([chosen, incumbent, dropped], axis=1))[0] / 128
    assert np.allclose(values, [255.0390625, 260.2578125, 270.8984375])
    for calendar, expected in zip([chosen, incumbent, dropped], values):
        total = 0
        for path in paths[0]:
            stock = d["initial"][0]
            for target, demand in zip(calendar[0].tolist(), path.tolist()):
                if target:
                    total += 25
                    stock = max(target, stock)
                total += max(stock - demand, 0) + 12 * max(demand - stock, 0)
                stock = max(0, stock - demand)
            total += 12 * max(d["terminal"][0] - stock, 0)
        assert total == 128 * expected


def test_audit_never_solves_or_calls_the_scorer(pair, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("audit used planning or scoring code")
    for m, names in [(api, ("run", "plan", "_score")), (policy, ("plan", "select", "fit")),
                     (model, ("solve", "buffered", "evaluate", "replay", "_replay", "_book",
                              "_allocate", "baseline"))]:
        for name in names:
            monkeypatch.setattr(m, name, forbidden)
    for record in pair.values():
        assert audit(record) == []


@pytest.mark.parametrize("seed,scenario", [(True, "base"), (-1, "base"), (3501.0, "base"),
                                            (3501, "high"), (3501, []), (None, "shift")])
def test_invalid_requests(seed, scenario):
    with pytest.raises(ValueError):
        run(seed, scenario)
    assert audit(dict(seed=seed, scenario=scenario))


def test_removed_and_corrupted_metadata(pair):
    good = pair["base"]
    for key in good:
        assert audit({k: v for k, v in good.items() if k != key})
    for bad in (None, [], {}, dict(good, n=True), dict(good, unit=""), dict(good, seed=3502),
                dict(good, input_hash="0"*64), dict(good, scenario="shift"),
                dict(good, methods={}), dict(good, decisions=None)):
        assert audit(bad)


@pytest.mark.parametrize("field,value", [
    ("score", 1), ("score", float("nan")), ("score", float("inf")),
    ("violations", False), ("status", "OPTIMAL"), ("forecast_score_k", 0),
    ("empty_trips", 500), ("trips", 0), ("transport_k", 0), ("holding_k", 0),
    ("shortage_cost_k", 0), ("terminal_cost_k", 0), ("fill_rate", 1),
    ("terminal_shortfall_bundles", 0), ("delivered_bundles", 0), ("demand_bundles", 1),
    ("idle_bundle_days", 0), ("machine_days_short", 0), ("shortage_bundles", 0),
    ("final_bundles", 0), ("decision_hash", "a")
])
def test_mutated_kpis(pair, field, value):
    item = deepcopy(pair["base"])
    card = item["methods"]["candidate"]
    card[field] = value
    assert f"candidate.{field}" in audit(item)
    del card[field]
    assert audit(item)


@pytest.mark.parametrize("field,value", [
    ("id", -1), ("id", N), ("day", 14), ("day", False), ("day", -1),
    ("target", 0), ("target", 40), ("target", 1.0), ("target", True), ("other", 0)
])
def test_altered_appointments_with_recomputed_digest(pair, field, value):
    item = deepcopy(pair["base"])
    rows = item["decisions"]["candidate"]
    rows[0][field] = value
    item["methods"]["candidate"]["decision_hash"] = digest(rows)
    assert audit(item)


def test_subtle_changes_and_invalid_sets(pair):
    good = pair["base"]
    original = good["decisions"]["candidate"]
    for rows in ([original[0]] + original, [original[0]] + original[:-1], original[::-1],
                 original[1:], [], [None], [dict(id=0, day=0)], None):
        item = deepcopy(good)
        item["decisions"]["candidate"] = rows
        item["methods"]["candidate"]["decision_hash"] = digest(rows)
        assert audit(item)
    item = deepcopy(good)
    row = next(x for x in item["decisions"]["candidate"] if x["target"] > 1)
    row["target"] -= 1
    assert "candidate.decision_hash" in audit(item)
    item = deepcopy(good)
    item["decisions"]["reference"] = item["decisions"]["baseline"]
    item["methods"]["reference"] = item["methods"]["baseline"]
    assert any("two-bundle" in msg for msg in audit(item))
