"""Planning inputs, controls and precise money semantics for the synthetic dispatch workflow."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from .audit import oracle, validate
from .market import change_set, eligible, money, movements, overview, revise, settle_plans, stamp
from .policies import alternatives, preferred, schedule


@pytest.fixture
def golden():
    return json.loads(
        Path(__file__)
        .with_name("CONTRACT.md")
        .read_text(encoding="utf8")
        .split("```json")[1]
        .split("```")[0]
    )


def test_documented_controls(golden):
    validate(golden)
    assert oracle(golden) == 7900
    assert overview(golden, [])["score"] == -600
    assert overview(golden, [[0, 0]])["score"] == 4800
    assert overview(golden, [[1, None], [2, 0]])["score"] == 7900
    trial = alternatives(golden)
    assert trial["protect"] == [[0, 0]]
    assert trial["value"] == [[1, None], [2, 0]]
    assert preferred(golden, trial) == "value"
    assert max(overview(golden, rows)["score"] for rows in trial.values()) == 7900


def test_blocked_not_charged(golden):
    golden["blocked"] = [0]
    for rows in alternatives(golden).values():
        assert rows == [[2, 0]]
        assert overview(golden, rows)["friction"] == 0
    with pytest.raises(ValueError):
        movements(golden, [[1, None]])


def test_moves_exclusive(golden):
    p = deepcopy(golden)
    p["staff"].append(deepcopy(p["staff"][0]))
    p["staff"][0]["minutes"] = 0
    x = schedule(p, "protect")
    assert x == [[0, 1]]
    assert overview(p, x)["score"] == 4750
    assert overview(p, [[1, None], [2, 1]])["score"] == 7900


def test_reserve_rounding():
    assert money(0.0005) == 0
    assert money(0.0005, up=True) == 1
    assert money(0.0015) == 2
    assert money(8.9000001, up=True) == 8901


@pytest.mark.parametrize("scenario", ("absence", "contraction", "withdrawals", "combined"))
@pytest.mark.parametrize("seed", (0, 42, 3701))
def test_full_campaign(seed, scenario):
    book, source = eligible(seed)
    validate(book)
    initial = stamp(book)
    prev = alternatives(book)
    base = prev[preferred(book, prev)]
    delta = change_set(scenario, book["n"], seed)
    after = revise(book, base, **delta)
    validate(after)
    assert after["prior"] == base
    frozen = stamp(after)
    plans = alternatives(after)
    rerun = alternatives(deepcopy(after))
    assert rerun == plans
    assert stamp(book) == initial
    results = settle_plans(seed, after, source, plans)
    assert stamp(after) == frozen
    assert max(x["score"] for x in results.values()) == results[preferred(after, plans)]["score"]
    for name, r in results.items():
        changes = r["changes"]
        n_withdrawn = len({book["offers"][j]["client"] for j, _ in base} & set(delta["blocked"]))
        assert changes["withdrawn"] == n_withdrawn
        assert sum(changes.values()) - changes["added"] == len(base)
        assert sum(changes.values()) - n_withdrawn - changes["dropped"] == len(plans[name])
        assert r["spend"] <= r["reserve"] <= after["budget"]
        assert r["realized"] == r["gross"] - r["spend"] - r["friction"]


@pytest.mark.parametrize(
    "changes",
    [
        dict(absent=[True]),
        dict(pct=True),
        dict(absent=[0, 0]),
        dict(blocked=[80]),
        dict(pct=101),
        dict(blocked=[0, 0]),
        dict(absent=[-1]),
    ],
)
def test_bad_change_does_not_modify_source(changes):
    d, _ = eligible(1, "smoke")
    identity = stamp(d)
    with pytest.raises(ValueError):
        revise(d, [], **changes)
    assert stamp(d) == identity


def test_no_new_consent_on_zero_budget():
    p, s = eligible(8, "smoke")
    before = schedule(p)
    after = revise(p, before, pct=0)
    for x in alternatives(after).values():
        assert x == []
    with pytest.raises(ValueError):
        settle_plans(8, after, s, {"invalid": before})
