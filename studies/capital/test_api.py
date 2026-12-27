"""Checks on JSON records, information boundaries, and deliberate corruption."""
from copy import deepcopy
import inspect
import json

import numpy as np
import pytest

from . import api, verify
from .contract import N, NOTICE, stamp


@pytest.fixture(scope="module")
def record():
    return json.loads(json.dumps(api.run(3301, "base"), allow_nan=False))


def test_replay_without_solving(record, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("replay must not call solver or evaluator")

    for obj, names in [(api, ("plan", "run", "evaluate", "make_world")),
                       (api.model, ("solve", "evaluate", "generate", "baseline")),
                       (api.Portfolio, ("score", "solve", "certificate"))]:
        for k in names:
            monkeypatch.setattr(obj, k, forbidden)
    before = deepcopy(record)
    assert api.audit(record) == []
    assert record == before


def test_shift_repeat_and_identity(record):
    again = api.run(3301, "base")
    shifted = api.run(3301, "shift")
    assert again == record and api.audit(shifted) == []
    assert shifted["input_hash"] == record["input_hash"]
    assert shifted["decisions"] == record["decisions"]
    assert shifted["certificate"] == record["certificate"]
    assert record["disclaimer"] == NOTICE
    assert len(json.dumps(record).encode()) < 50000
    for key, original in record["methods"].items():
        shock = shifted["methods"][key]
        assert shock["capital_k"] >= original["capital_k"]
        assert shock["el_k"] >= original["el_k"]
        assert shock["plan_score_k"] == original["plan_score_k"]
        assert shock["fee_k"] == original["fee_k"]
        assert shock["violations"] == original["violations"] == 0
    assert shifted["methods"]["candidate"]["over_count"] == 1
    assert record["methods"]["candidate"]["over_count"] == 0


def test_exact_p04_comparators_and_no_seed_or_truth(record):
    w, truth = api.make_world(N, 3301)
    d = api.model.generate(w, {})
    assert list(inspect.signature(api.plan).parameters) == ["data"]
    assert set(d) == {"offers", "profiles", "region_cap", "capital_cap", "reviews", "loss_cap"}
    for key, proc, cfg in (("tier", api.model.baseline, {}),
                           ("baseline", api.model.solve, {}),
                           ("reference", api.model.solve, {"capital_each": 52.25})):
        data = api.model.generate(w, cfg)
        decision = proc(data, cfg)
        assert data["offers"] == d["offers"] and data["profiles"] == d["profiles"]
        assert [row["offer"] for row in decision["rows"]] == record["decisions"][key]
        assert api.model.evaluate(data, decision, truth, cfg)["kpi"] == record["methods"][key]["net_k"]
    truth["demand"][:] = 0
    truth["sensitivity"][:] = 2
    truth["default"][:] = 1
    flip = {k: x[::-1] if isinstance(x, np.ndarray) else x for k, x in w.items()}
    flip["segment"] = np.zeros(N, dtype=int)
    alt = api.model.generate(flip, {})
    copy = deepcopy(alt)
    assert api.plan(alt)[1] == record["decisions"]
    assert alt == copy


def resigned(r):
    r["checksum"] = stamp({k: v for k, v in r.items() if k != "checksum"})
    return r


@pytest.mark.parametrize("field", ["score", "el_k", "fee_k", "net_delta_k", "penalty_k",
                                   "plan_score_k", "plan_region_max_k", "violations"])
def test_changed_kpi_even_after_rehash(record, field):
    r = deepcopy(record)
    r["methods"]["candidate"][field] += 1
    assert field in api.audit(resigned(r))[0]


def test_invalid_assignment_rehashed(record):
    r = deepcopy(record)
    js = r["decisions"]["candidate"]
    js.insert(0, js[0])
    assert "duplicate" in api.audit(resigned(r))[0]
    for bad in (True, -1, 10**9, 1.25):
        js[0] = bad
        assert "invalid offer" in api.audit(resigned(r))[0]
    r = deepcopy(record)
    r["decisions"]["reference"] = r["decisions"]["baseline"]
    assert "capital limit" in api.audit(resigned(r))[0]
    r = deepcopy(record)
    r["decisions"]["candidate"].pop()
    assert api.audit(resigned(r))


def test_replay_checks_every_resource(record):
    raw = verify._profiles(3301, N)
    rows = verify._offers(raw, verify._hidden(3301, N), 1.)
    review = [j for j, row in enumerate(rows) if row.review]
    with pytest.raises(ValueError, match="review capacity"):
        verify._calculate("candidate", review[:61], rows)
    # Synthetic ledger at a known boundary, exercising each cap in isolation.
    first = rows[0]._replace(review=False, capital=0., el=0.)
    for args, label in [({"el": 15001.}, "EL limit"), ({"capital": 51151.}, "regional limit"),
                        ({"capital": 165001.}, "capital limit")]:
        with pytest.raises(ValueError, match=label):
            verify._calculate("candidate", [0], [first._replace(**args)])


def test_corrupt_certificate(record):
    for i, price in ((0, -1.), (7, 1.), (8, .9)):
        r = deepcopy(record)
        r["certificate"]["prices"][i] = price
        assert api.audit(resigned(r))
    r = deepcopy(record)
    r["certificate"]["plan_bound_k"] -= 1
    assert "dual bound" in api.audit(resigned(r))[0]


def test_malformed_metadata_and_inputs(record):
    for invalid in [None, [], {}, {"n": N}, dict(record, n=True), dict(record, seed=False),
                    dict(record, checksum="bad"), dict(record, decisions={}),
                    dict(record, version="old"), dict(record, methods={}),
                    dict(record, input_hash="0"*64), dict(record, scenario="shift")]:
        assert api.audit(invalid)
    for seed, sc in [(-1, "base"), (True, "shift"), (3301., "base"), (3301, ""),
                     (3301, None), (None, "shift")]:
        with pytest.raises(ValueError):
            api.run(seed, sc)
    r = deepcopy(record)
    r["methods"]["baseline"]["score"] = float("nan")
    assert api.audit(r)
    r = deepcopy(record)
    r["methods"]["baseline"]["violations"] = False
    assert api.audit(r)


def test_independent_double_count_and_zero_gap():
    # C=165000, R=51150. Total excess=1000. One region exceeds by 2000.
    # Four selected offers, all plans meet caps, ex-post funding cost counted once.
    rows = [verify.Row(i, i, False, 40000., 1., 100., (40000.,)*5,
                       actual, 1., 100.) for i, actual in enumerate([53150., 40000., 40000., 32850.])]
    kpi = verify._calculate("candidate", [0, 1, 2, 3], rows)
    assert kpi["penalty_k"] == 2000.
    assert kpi["score"] == 400. - 100. - 2000.
    assert kpi["violations"] == 0
    assert verify._calculate("candidate", [], [])["score"] == -3300.
