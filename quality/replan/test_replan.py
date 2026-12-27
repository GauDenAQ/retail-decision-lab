"""Regression tests. The engine supplies positives only. No confirmation seeds."""

from copy import deepcopy
import json

import pytest

from dispatch import engine, market, policies
from quality.replan import inspect, review, source
from quality.replan.rules import NAMES, replay
from quality.replan.source import dong


@pytest.fixture(scope="module")
def batch():
    b = engine.prepare(3701, "smoke")
    return b, {
        name: engine.run(b, market.change_set(name, b["original"]["n"], b["seed"]))
        for name in ("combined", "absence", "withdrawals", "contraction")
    }


@pytest.fixture()
def trial(batch):
    b, records = batch
    return deepcopy((b, records["combined"]))


def test_round_trip_and_immutability(batch):
    b, records = batch
    for r in records.values():
        prior = json.dumps([b, r], sort_keys=True)
        assert inspect(b, r) is None
        assert prior == json.dumps([b, r], sort_keys=True)
        assert inspect(*json.loads(prior)) is None


def test_no_decision_routines_or_adapters(trial, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Production planner, adapter or settlement called")

    for model in (source.packages, source.renewals, source.reviews):
        monkeypatch.setattr(model, "candidates", forbidden)
        monkeypatch.setattr(model, "solve", forbidden)
    for module in (engine, policies, market):
        for name in (
            "overview",
            "money",
            "schedule",
            "solve",
            "compete",
            "verify",
            "build",
            "settle_plans",
            "preferred",
            "revise",
            "eligible",
            "alternatives",
        ):
            if hasattr(module, name):
                monkeypatch.setattr(module, name, forbidden)
    assert inspect(*trial) is None


@pytest.mark.parametrize(
    "k,nearest,up",
    [
        ("0.0005", 0, 1),
        ("0.0015", 2, 2),
        ("0.0025", 2, 3),
        ("-0.0015", -2, -1),
        ("-0.0025", -2, -2),
        ("-0.00350000000001", -4, -3),
        ("99999.9999999", 100000000, 100000000),
    ],
)
def test_integer_rounding(k, nearest, up):
    assert dong(k) == nearest
    assert dong(k, reserve=True) == up


def test_settlement_uses_each_line_not_total(trial):
    b, r = trial
    truth = source.make_world(80, 3701)[1]
    for name, rows in r["policy"]["plans"].items():
        lines = [b["source"]["offers"][j] for j, _ in rows]
        gross = [(o["raw_net"] + o["expected"]) * truth["demand"][o["id"]] for o in lines]
        rounded_sum = dong(sum(gross))
        reported = r["methods"][name]
        assert reported["gross"] == sum(map(dong, gross))
        if rounded_sum != reported["gross"]:
            reported["gross"] = rounded_sum
            reported["realized"] = rounded_sum - reported["spend"] - reported["friction"]
            with pytest.raises(ValueError, match="gross"):
                inspect(b, r)
            return
    pytest.fail("Need a non-commuting rounding example")


def test_full_or_fee_boundary_and_review():
    line = dict(id=0, raw_net=1.125, expected=1.5, cost=3.2, fee=0.7, product=1)
    truth = dict(u=[0.60], demand=[1.0])
    assert review._pay(line, truth) == (2625, 700)
    assert review._pay(dict(line, product=2), truth) == (2625, 3200)
    assert review._pay(line, dict(truth, u=[0.5999999])) == (2625, 3200)


def test_zero_funds_waive_only_withdrawals(batch):
    b, _ = batch
    rows = b["proposed"]["rows"]
    withdrawn = b["original"]["offers"][rows[0][0]]["client"]
    change = dict(pct=0, absent=(0, 1, 2, 3), blocked=(withdrawn,), penalties=[71, 20, 3])
    r = engine.run(b, change)
    assert inspect(b, r) is None
    assert inspect(*json.loads(json.dumps([b, r]))) is None
    for ledger in r["methods"].values():
        assert ledger["contacts"] == 0
        assert ledger["changes"]["withdrawn"] == 1
        assert ledger["changes"]["dropped"] == len(rows) - 1
        assert ledger["realized"] == ledger["score"] == -71 * (len(rows) - 1)
    assert r["policy"]["rebuild"]["score"] == 0
    assert r["policy"]["reference"] == r["policy"]["recommendation"] == "protect"
    r["policy"]["recommendation"] = "candidate"
    with pytest.raises(ValueError, match="recommendation"):
        inspect(b, r)


def test_hindsight_rejected_before_truth(batch, monkeypatch):
    b, records = batch
    r = deepcopy(records["contraction"])
    name = r["policy"]["recommendation"]
    best = max(NAMES, key=lambda k: r["methods"][k]["realized"])
    assert r["methods"][best]["realized"] > r["methods"][name]["realized"]
    r["policy"]["recommendation"] = best
    monkeypatch.setattr(review, "make_world", lambda *args: pytest.fail("outcomes requested"))
    with pytest.raises(ValueError, match="recommendation"):
        inspect(b, r)


def test_mislabelled_controls_with_consistent_ledgers(trial):
    b, r = trial
    assert r["policy"]["plans"]["density"] != r["policy"]["plans"]["protect"]
    for data in (r["policy"]["plans"], r["methods"]):
        data["protect"], data["density"] = data["density"], data["protect"]
    with pytest.raises(ValueError, match="protect"):
        inspect(b, r)


@pytest.mark.parametrize("method", NAMES)
@pytest.mark.parametrize(
    "field", ("gross", "spend", "realized", "reserve", "gain", "friction", "score", "contacts")
)
def test_one_dong_or_contact(trial, method, field):
    b, r = trial
    r["methods"][method][field] += 1
    with pytest.raises(ValueError):
        inspect(b, r)


@pytest.mark.parametrize(
    "path, bad",
    [
        (("seed",), 3703),
        (("profile",), "small"),
        (("proposed", "ceiling"), -1),
        (("source", "excluded", 0, "reason"), "unavailable"),
        (("source", "recent", 0), False),
        (("source", "consent", 0), 0),
        (("source", "offers", 0, "day"), -1),
        (("source", "offers", 0, "expires"), 31),
        (("source", "offers", 0, "group"), "client-99999"),
        (("source", "offers", 0, "raw_net"), float("nan")),
        (("source", "offers", 0, "expected"), float("inf")),
        (("source", "offers", 0, "risk"), False),
        (("source", "rounds"), 2),
        (("original", "offers", 0, "reserve"), 0),
        (("original", "offers", 0, "gain"), 0),
        (("source", "upstream", "P02", "policy", "examined"), 0),
        (("source", "upstream", "P02", "policy", "truth"), {"future": True}),
        (("source", "upstream", "P02", "proposed"), 0),
        (("source", "upstream", "P03", "config", "n"), 10000),
        (("source", "upstream", "P03", "policy", "rows", 0, "months"), 5),
        (("source", "upstream", "P03", "policy", "bound"), -1),
        (("source", "upstream", "P03", "policy", "gap"), 1.0),
        (("source", "upstream", "P04", "input_sha256"), "0" * 64),
        (("source", "upstream", "P04", "policy", "objective"), 0.0),
        (("source", "upstream", "P04", "policy", "rows", 0, "offer"), -1),
        (("source", "upstream", "P04", "policy", "relaxation"), True),
    ],
)
def test_provenance_including_unused_offers(trial, path, bad):
    b, r = trial
    target = b
    for k in path[:-1]:
        target = target[k]
    target[path[-1]] = bad
    with pytest.raises(ValueError):
        inspect(b, r)


def test_review_cannot_turn_into_credit_offer(trial):
    b, r = trial
    source_line = next(x for x in b["source"]["offers"] if x["product"] == 2)
    source_line["label"] = "Automatic credit"
    with pytest.raises(ValueError, match="label"):
        inspect(b, r)


@pytest.mark.parametrize(
    "path, bad",
    [
        (("change", "blocked"), [1, 1]),
        (("change", "absent"), [-1]),
        (("change", "absent"), [False]),
        (("change", "pct"), 80.0),
        (("change", "pct"), 81),
        (("change", "penalties"), [600, 200, False]),
        (("change", "new"), True),
        (("input_hash",), "f" * 64),
        (("methods", "protect", "loads", 0), False),
        (("methods", "protect", "changes", "withdrawn"), 99),
        (("methods", "candidate", "changes", "added"), 99),
        (("methods", "extra"), {}),
        (("methods", "protect", "usage", 0), 999),
        (("policy", "reference"), "candidate"),
        (("policy", "ceiling"), 0),
        (("policy", "proof", "budget"), -1),
        (("policy", "proof", "staff", 0), -1),
        (("policy", "proof", "capacity", 0), False),
        (("policy", "rebuild", "score"), 0),
        (("policy", "rebuild", "status"), "OPTIMAL"),
        (("policy", "rebuild", "proof", "budget"), -1),
        (("policy", "rebuild", "ceiling"), 0),
        (("policy", "plans", "candidate", 0, 1), 999),
        (("policy", "plans", "candidate", 0, 0), False),
        (("policy", "plans", "candidate", 0), []),
        (("policy", "plans", "protect"), None),
    ],
)
def test_trial_corruption(trial, path, bad):
    b, r = trial
    target = r
    for k in path[:-1]:
        target = target[k]
    target[path[-1]] = bad
    with pytest.raises(ValueError):
        inspect(b, r)


def test_exclusive_event_partition_and_priority_replay():
    people = [dict(region=0, skills=[0, 1, 2], minutes=m) for m in [0, 60]]
    offers = [
        dict(client=i, channel=0, product=0, region=0, minutes=12, reserve=1, gain=2)
        for i in (0, 1, 2, 2, 3, 4, 5)
    ]
    offers[5]["gain"] = -100
    d = dict(
        n=6,
        offers=offers,
        staff=people,
        blocked=[3],
        budget=7,
        capacity=[7, 1, 1],
        prior=[[0, 1], [1, 0], [2, 0], [4, 0], [5, 0]],
        penalties=[13, 7, 3],
    )
    rows = [[0, 1], [1, 1], [3, 1], [6, 1]]
    summary = review._forecast(d, rows)
    assert summary["changes"] == dict(kept=1, moved=1, changed=1, dropped=1, added=1, withdrawn=1)
    assert summary["friction"] == 23
    assert summary["score"] == 8 - 23
    assert summary["loads"] == [0, 48]
    assert replay(d, "protect") == [[0, 1], [1, 1], [2, 1], [6, 1]]
    # At the scarcity margin, a new booking costs less than moving a frozen call.
    d["penalties"] = [1, 7, 5]
    assert replay(d, "incremental") == [[0, 1], [6, 1]]
