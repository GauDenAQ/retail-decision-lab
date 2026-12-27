import copy
import itertools
import json
from math import isclose
from pathlib import Path
import random

import pytest
from retail_lab.integrated import check, coordinate
from .api import audit, run
from .solver import solve, patterns, bound_from_prices

EXAMPLE = Path(__file__).resolve().parents[2] / "reports/reviews/integrated/staff_bottleneck.json"


def small(seed):
    rng = random.Random(seed)
    d = dict(
        n=5,
        budget=rng.randrange(20),
        capacities=[rng.randrange(6) for _ in range(3)],
        staff=[
            dict(
                region=rng.randrange(2),
                skills=rng.sample([0, 1, 2], rng.randrange(4)),
                minutes=rng.choice([0, 12, 16, 20, 31, 45, 60]),
            )
            for _ in range(3)
        ],
        consent=[True, True, True, False, True],
        recent=[0, 0, 0, 0, 2],
        offers=[],
    )
    for i in range(5):
        for ch in range(3):
            k = rng.randrange(2) if ch else rng.randrange(3)
            f = (3.0, 0.7, 0.18)[ch]
            exp = rng.randrange(4)
            val = rng.randrange(-6, 18)
            d["offers"].append(
                dict(
                    id=i,
                    source=f"P0{k + 2}",
                    product=k,
                    region=rng.randrange(2),
                    channel=ch,
                    value=val,
                    fee=f,
                    raw_net=val + f,
                    cost=f + exp / (1.0 if k == 2 else 0.6),
                    expected=exp,
                    reason=None,
                    day=0,
                    expires=7,
                    label="rà soát",
                    allowed=[ch],
                    minutes=12 + 4 * k if ch == 0 else 0,
                )
            )
    return d


def brute(d):
    """Enumerate offer and individual assignment, without patterns, LP or MILP."""
    best = 0.0
    choices = [[None] for _ in range(d["n"])]
    for a in d["offers"]:
        i = a["id"]
        if d["recent"][i] >= 2 or not d["consent"][i]:
            continue
        if a["channel"]:
            choices[i].append((a, None))
        else:
            for j, s in enumerate(d["staff"]):
                if a["product"] in s["skills"] and a["region"] == s["region"]:
                    choices[i].append((a, j))
    for assignment in itertools.product(*choices):
        cap = d["capacities"].copy()
        time = [s["minutes"] for s in d["staff"]]
        budget = d["budget"]
        score = 0.0
        for choice in assignment:
            if choice is None:
                continue
            a, j = choice
            cap[a["channel"]] -= 1
            budget -= a["cost"]
            if j is not None:
                time[j] -= a["minutes"]
            score += a["value"]
        if min(cap + time) >= 0 and budget >= -1e-8:
            best = max(best, score)
    return best


def test_patterns_cover_every_feasible_mix():
    for minutes in [0, 11, 12, 20, 30, 45, 59, 60]:
        for skills in [[], [0], [1, 2], [0, 1, 2]]:
            options = patterns(minutes, skills)
            for p in itertools.product(range(6), range(4), range(4)):
                fits = sum(t * n for t, n in zip([12, 16, 20], p)) <= minutes and all(
                    k in skills for k, n in enumerate(p) if n
                )
                assert fits == (
                    not any(p) or any(all(a <= b for a, b in zip(p, q)) for q in options)
                )


def test_tiny_oracle_and_capacity_monotonicity():
    for seed in range(75):
        d = small(seed)
        result, cert = solve(d)
        assert result["net"] == pytest.approx(brute(d))
        assert not check(d, result)
        assert bound_from_prices(d, cert) + 1e-7 >= result["net"]
        d["budget"] += 2
        d["staff"][0]["minutes"] += 4
        assert solve(d)[0]["net"] + 1e-8 >= result["net"]


def test_feedback_counterexample():
    d = json.loads(EXAMPLE.read_text(encoding="utf-8"))["input"]
    old = coordinate(d)
    assert old["joint"]["net"] == 10
    result, cert = solve(d)
    assert result["net"] == brute(d) == 11
    assert cert["reason"] == "solved"
    assert bound_from_prices(d, cert) == pytest.approx(result["net"])
    assert check(d, result) == []


def test_disabled_fallback_and_dual():
    d = json.loads(EXAMPLE.read_text(encoding="utf-8"))["input"]
    old = coordinate(d)["repaired"]
    candidate, cert = solve(d, old, seconds=0)
    assert cert["reason"] == "disabled" and cert["fallback"] and candidate == old
    assert bound_from_prices(d, cert) >= candidate["net"]
    cert["prices"][1] = -1
    with pytest.raises(ValueError):
        bound_from_prices(d, cert)
    with pytest.raises(ValueError):
        solve(d, {**old, "net": 100}, seconds=0)


@pytest.fixture(scope="module")
def record():
    return json.loads(json.dumps(run(3704, "shift"), sort_keys=True, allow_nan=False))


def test_replay(record):
    assert not audit(record)
    assert record["methods"]["candidate"]["forecast"] >= record["methods"]["reference"]["forecast"]
    assert (
        record["methods"]["candidate"]["ceiling"]
        >= record["methods"]["candidate"]["forecast"] - 1e-7
    )


@pytest.mark.parametrize(
    "field",
    [
        "score",
        "reserve",
        "forecast",
        "contacts",
        "peak_load",
        "minutes",
        "spend",
        "conflicts",
        "ceiling",
        "absolute_gap",
    ],
)
def test_corrupted_kpi(record, field):
    bad = copy.deepcopy(record)
    bad["methods"]["candidate"][field] += 100
    assert audit(bad)


@pytest.mark.parametrize(
    "field",
    ["index", "duplicate", "staff", "slots", "hash", "market", "solver", "fallback", "fractional"],
)
def test_corrupted_record(record, field):
    bad = copy.deepcopy(record)
    rows = bad["decisions"]["candidate"]
    if field == "index":
        rows[0][0] = -1
    if field == "duplicate":
        rows.append(rows[0])
    if field == "staff":
        next(r for r in rows if r[1] is not None)[1] = None
    if field == "slots":
        bad["certificate"]["slots"].append([0, 1, -2.0])
    if field == "hash":
        bad["input_hash"] = "a" * 64
    if field == "market":
        bad["market"]["offers"][0][4] += 1
    if field == "solver":
        bad["certificate"]["reported_bound"] = 0
    if field == "fallback":
        bad["certificate"]["fallback"] = "yes"
    if field == "fractional":
        rows[0][0] = float(rows[0][0])
    assert audit(bad)


def test_open_core_instead_of_claiming_optimality():
    from retail_lab.integrated import build

    d = build("small", 3701, {"staff_pct": 0.4})
    new, cert = solve(d, seconds=8, radius=0.0)
    assert len(cert["passes"]) == 2
    assert not check(d, new)
    full, other = solve(d, seconds=8, prescreen=False)
    if cert["reason"] == other["reason"] == "solved":
        assert isclose(new["net"], full["net"], abs_tol=1e-6)
    assert bound_from_prices(d, cert) + 1e-6 >= full["net"]


@pytest.mark.parametrize(
    "seed,scenario", [(-1, "base"), (False, "base"), (10, "future"), (2**31, "shift")]
)
def test_invalid_case(seed, scenario):
    with pytest.raises(ValueError):
        run(seed, scenario)


@pytest.mark.parametrize("key", ["disclaimer", "explanation", "comparator_hash"])
def test_missing_provenance(record, key):
    invalid = copy.deepcopy(record)
    del invalid[key]
    assert audit(invalid)


def test_consistent_aggregate_but_changed_reference(record):
    bad = copy.deepcopy(record)
    bad["decisions"]["baseline"] = []
    bad["methods"]["baseline"] = {key: 0 for key in bad["methods"]["baseline"]}
    bad["methods"]["baseline"]["unfilled_capacity"] = 240
    assert "comparator identity" in audit(bad)


def test_absolute_gap_regression_round_one_pair_87():
    # A zero relative gap alone allowed an absolute gap above the audit tolerance.
    record = run(1905665684, "shift")
    assert audit(record) == []
    proof = record["certificate"]
    if proof["reason"] == "solved":
        assert abs(proof["reported_bound"] - record["methods"]["candidate"]["forecast"]) <= 1e-7
        proof["reported_bound"] += 7.013213689788245e-7
        assert "invalid termination" in audit(record)
    else:
        assert proof["reason"] == "limit"
