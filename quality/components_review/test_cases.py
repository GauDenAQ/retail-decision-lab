"""Old portfolio fixtures are deliberately synthetic. No reference claims use them."""

from copy import deepcopy
from dataclasses import replace

import pytest

from research.portfolio_components import frontier, limits, review, solver
from . import fixtures as f, oracle


def _low(p, rows=None):
    """A weak but feasible portfolio so a phase cannot silently be skipped."""
    x = oracle.result(p, rows)
    assert x["score"] < x["ceiling"]
    prior = dict(x, strategy="guard_v0_compared")
    evidence = dict(
        mode="guard",
        solutions={"v0": deepcopy(x), "v1": deepcopy(x)},
        errors=[],
        checks=[],
        summary=dict(winner="v0", price="v0", basis="compared", upper=x["ceiling"], v0_called=True),
    )
    return prior, evidence


def _substitute(monkeypatch, p):
    prior = _low(p)
    monkeypatch.setattr(solver.incumbent, "run", lambda *a, **kw: deepcopy(prior))
    return prior


def test_negative_fee_or_illegal_duplicate_client():
    p = f.overlap()
    rows, opt = oracle.exact(p)
    assert opt == 34 and [7, 0] in rows  # retain a negative-gain call to avoid a larger fee
    assert oracle.ledger(p, []) == -33  # blocked client 3 does not incur a cancellation fee
    x = oracle.result(p, rows)
    assert review.proves(p, x)
    with pytest.raises(ValueError):
        review.proves(p, dict(x, rows=[[0, 1], [1, None]]))
    with pytest.raises(ValueError):
        review.proves(p, dict(x, rows=[[2, 3]]))
    with pytest.raises(ValueError):
        review.proves(p, dict(x, rows=[[6, 2]]))
    # Repetition of an offer for the same client, product and channel is invalid.
    dup = deepcopy(p)
    dup["offers"].append(deepcopy(p["offers"][0]))
    with pytest.raises(ValueError):
        review.proves(dup, x)
    invalid = deepcopy(x)
    invalid["proof"]["staff"][0] = -1
    with pytest.raises(ValueError):
        review.proves(p, invalid)


@pytest.mark.parametrize("currency", [0, 1, 999_999, 1_000_000, 1_000_001, 10**18])
def test_large_integer_prices_and_floor(currency):
    p = f.overlap()
    p["budget"] = 10**11
    p["offers"][0]["reserve"] = 10**9
    p["offers"][0]["gain"] = 10**9
    p["offers"][1]["gain"] = -(10**9)
    p["penalties"] = [10**6, 999_999, 10**6]
    prices = dict(budget=currency, capacity=[999_999, 0, 3], staff=[0, 2, 999_999, 10**18])
    rows, opt = oracle.exact(p)
    old = oracle.result(p, proof=prices)
    found = frontier.improve(p, old, limits.Budget(clock=False))
    assert found[1] == oracle.ledger(p, found[0]) == opt
    assert review.proves(p, oracle.result(p, rows, prices))
    assert not review.proves(p, old)


def test_zero_reserve_zero_budget_all_negative_and_forced_loss():
    p = f.sms([(0, -2), (0, -5), (0, 0), (3, 11)], 0)
    p.update(prior=[[0, None], [1, None], [3, None]], penalties=[4, 0, 0], blocked=[1])
    assert oracle.exact(p)[1] == -6
    found = frontier.improve(p, oracle.result(p), limits.Budget(clock=False))
    assert found == ([[0, None]], -6)
    assert review.proves(p, oracle.result(p, found[0]))


def test_overflow_and_deliberate_thinning_cannot_close_false_proof(monkeypatch):
    p = f.powers()
    snapshot = deepcopy(p)
    optimum = oracle.ledger(p, [[3, None], [25, None]])
    assert optimum == p["budget"]  # every item has gain == reserve
    prior = _substitute(monkeypatch, p)
    stats = {}
    x, record = solver.run(p, stats=stats)
    assert p == snapshot
    assert stats["search"] == "states" and stats["repair"] == "complete"
    assert stats["repair_counts"]["joins"] == 1
    assert stats["repair_counts"]["thinned"] > 0
    assert oracle.inspect(p, x) == optimum - 3
    assert not review.proves(p, x)
    checked = review.verify(p, x, record, prior=prior)
    assert x["status"] == "FEASIBLE" and checked["certificate"] == "open"
    assert checked["upper"] >= optimum
    fake = deepcopy(record)
    fake["summary"].update(certificate="separation", upper=x["score"], basis="optimal")
    with pytest.raises(ValueError, match="better"):
        review.verify(p, dict(x, strategy="components_dp_optimal"), fake, prior=prior)


def test_ties_keep_the_previous_plan_and_status(monkeypatch):
    p = f.sms([(2, 1), (2, 1)], 2)
    prior = _low(p, [[1, None]])
    monkeypatch.setattr(solver.incumbent, "run", lambda *a, **kw: deepcopy(prior))
    x, record = solver.run(p)
    assert x["rows"] == [[1, None]] and x["status"] == "FEASIBLE"
    assert x["ceiling"] == 2 and x["score"] == 1
    assert review.verify(p, x, record, prior=prior)["certificate"] == "separation"
    with pytest.raises(ValueError):
        review.verify(p, dict(x, status="BOUND_MET"), record)
    with pytest.raises(ValueError):
        review.verify(p, dict(x, rows=[[0, None]]), record)
    for name, new in (
        ("upper", True),
        ("certificate", "portfolio"),
        ("winner", "dp"),
        ("basis", "compared"),
    ):
        fake = deepcopy(record)
        fake["summary"][name] = new
        with pytest.raises(ValueError):
            review.verify(p, x, fake)


@pytest.mark.parametrize("field", ["seconds", "states", "transitions", "links", "actions"])
def test_exhaustion_preserves_feasible_base(monkeypatch, field):
    p = f.overlap()
    prior = _substitute(monkeypatch, p)
    stats = {}
    x, record = solver.run(p, stats=stats, limits=replace(limits.DEFAULT, **{field: 0}))
    assert x["rows"] == prior[0]["rows"] and x["score"] == prior[0]["score"]
    assert stats["search"] == ("clock" if field == "seconds" else field)
    assert review.verify(p, x, record, prior=prior)["certificate"] == "open"
    assert stats["repair"] == ("skip" if field in ("actions", "seconds") else field)


def test_supplement_cannot_change_client_or_base(monkeypatch):
    p = f.overlap()
    snapshot = deepcopy(p)
    old = _substitute(monkeypatch, p)

    def change(copy, before, meter):
        copy["offers"][0]["client"] = False
        before["proof"]["budget"] = False
        return oracle.exact(p)

    monkeypatch.setattr(frontier, "improve", change)
    stats = {}
    x, record = solver.run(p, stats=stats)
    assert stats["search"] == "error" and p == snapshot
    assert x["score"] == old[0]["score"] and review.verify(p, x, record)["certificate"] == "open"


def test_verifier_exhaustion_must_not_lose_checked_improvement(monkeypatch):
    p = f.disjoint()
    prior = _substitute(monkeypatch, p)

    def interrupt(*args, **kwargs):
        raise limits.Interrupted("states")

    monkeypatch.setattr(review, "proves", interrupt)
    stats = {}
    x, record = solver.run(p, stats=stats)
    assert x["score"] == oracle.exact(p)[1] > prior[0]["score"]
    assert stats["check"] == "states"
    assert review.verify(p, x, record)["certificate"] == "open"
    fake = deepcopy(record)
    fake["summary"].update(certificate="separation", basis="optimal", upper=x["score"])
    with pytest.raises(ValueError, match="limit"):
        review.verify(p, dict(x, strategy="components_dp_optimal"), fake)


def test_external_v2_exact_type_and_replay():
    """Regression for the reviewed version that admitted bool and float in prior."""
    p = f.sms([(1, 5)], 3)
    x, record = solver.run(p)
    good = record["plan"], record["portfolio"]
    assert review.verify(p, x, record, prior=good)["v2_checked"] is True
    for kind in ("float", "bool", "list", "nested"):
        prior = deepcopy(good)
        if kind == "float":
            prior[0]["score"] = float(prior[0]["score"])
        elif kind == "bool":
            prior[0]["rows"][0][0] = False
        elif kind == "nested":
            prior[1]["summary"]["v0_called"] = int(prior[1]["summary"]["v0_called"])
        else:
            prior = list(prior)
        with pytest.raises(ValueError):
            review.verify(p, x, record, prior=prior)
