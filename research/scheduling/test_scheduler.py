"""Oracle comparisons, adversarial ties, proof forgery and numerical guards."""

from __future__ import annotations

import itertools
import json
from copy import deepcopy
from random import Random

import pytest

from dispatch import audit, optimizer
from dispatch.opt_model import Campaign, D, Prices
from dispatch.test_optimizer import agent, call, gold, random_campaign

from . import certificate, digital, patterns, relaxation, solve, solver


def digital_problem(items, budget):
    return dict(n=len(items), staff=[], prior=[], blocked=[], capacity=[0, len(items), 0],
                budget=budget, penalties=[0, 0, 0],
                offers=[call(i, 0, g, b, 1) for i, (b, g) in enumerate(items)])


def outlier():
    return digital_problem([(5, 11)] * 4 + [(4, 3)] * 3 + [(61, 80)], 70)


def tied(n=510):
    return digital_problem([(100, 100)] * 480 + [(99, 99)] * 2 + [(100, 100)] * (n-482), 198)


def verified(p):
    before = deepcopy(p)
    tr = {}
    x = solver.run(p, stats=tr)
    assert before == p
    tree = solver.witness(x, tr)
    copied = json.loads(json.dumps([x, tree], allow_nan=False))
    assert copied == [x, tree]
    report = certificate.verify(p, *copied)
    assert x["score"] <= report["secondary_ceiling"] <= report["split_ceiling"] <= x["ceiling"]
    return x, tree, report


def test_tied_at_old_cutoff():
    p = tied()
    old = optimizer.solve(p)
    audit.audit(p, old)
    assert old["score"] <= 198
    result, _, report = verified(p)
    assert result["score"] == result["ceiling"] == 198
    assert result["rows"] == [[480, None], [481, None]]
    assert result["strategy"] == "menu_mip_done"
    assert report["proved"]
    assert result == solve(p)


def test_low_ranked_offer_can_still_fill_the_residual_budget():
    p = digital_problem([(2, 200000-i) for i in range(150)] + [(1, 99500)], 3)
    x, _, _ = verified(p)
    assert x["score"] == 299500
    assert x["rows"] == [[0, None], [150, None]]


def test_equal_remote_menus_can_span_distinct_client_regions():
    p = tied(1000)
    p["capacity"][2] = 100
    p["prior"] = [[0, None], [1, None]]
    p["blocked"] = [0, 1]
    p["penalties"] = [600, 200, 50]
    for i, o in enumerate(p["offers"]):
        o["region"] = i % 4
    p["offers"].extend(call(i, 0, 25, 50, 2) | {"region": i % 4} for i in range(1000))
    x, _, _ = verified(p)
    assert x["score"] == 198


def test_conditioning_preserves_waived_or_changed_costs():
    p = outlier()
    p.update(prior=[[7, None], [1, None]], penalties=[6, 2, 1])
    p["prior"].sort()
    p["blocked"] = [1]
    x, tree, report = verified(p)
    assert x["score"] == 94
    assert tree.get("split") == 7 and report["proved"]
    p["offers"].append(call(7, 1, 2, 2, 1))
    p["prior"] = [[1, None], [8, None]]
    x, _, _ = verified(p)
    assert x["score"] == 92


def test_auxiliary_ceiling_never_changes_public_status():
    p = outlier()
    x, tree, report = verified(p)
    assert x["score"] == 94 and x["ceiling"] == 109
    assert report["split_ceiling"] == 99 and report["secondary_ceiling"] == 94
    assert x["status"] == "FEASIBLE" and report["proved"]
    limited = certificate.verify(p, x, tree, limit=1)
    assert not limited["proved"]
    assert any(v["reason"] == "state_limit" for v in limited["leaves"])


@pytest.mark.parametrize("mistake", ["negative", "boolean", "bound", "missing", "repeat", "wrong"])
def test_forged_certificate_is_rejected(mistake):
    p = outlier()
    x, tree, _ = verified(p)
    if mistake == "negative":
        tree["take"]["proof"]["budget"] = -1
    if mistake == "boolean":
        tree["skip"]["proof"]["budget"] = True
    if mistake == "bound":
        tree["skip"]["upper"] -= 1
    if mistake == "missing":
        del tree["skip"]
    if mistake == "repeat":
        tree["skip"] = deepcopy(tree)
    if mistake == "wrong":
        tree["split"] = 0
    with pytest.raises(ValueError):
        certificate.verify(p, x, tree)


def test_gold_and_prior_negative_value():
    p = gold()
    x, _, _ = verified(p)
    assert x["score"] == 7900 and x["rows"] == [[1, None], [2, 0]]
    p.update(offers=[call(0, 1, -199)], prior=[[0, 0]], budget=0)
    assert verified(p)[0]["score"] == -199
    p["staff"][0]["minutes"] = 0
    assert verified(p)[0]["score"] == -600
    p["blocked"] = [0]
    assert verified(p)[0]["score"] == 0


def test_workforce_price_relaxation_can_be_inconclusive():
    p = gold()
    p.update(offers=[call(0, 0, 40), call(1, 0, 40)], capacity=[2, 0, 0],
             prior=[], staff=[agent(18, 0)])
    x, _, report = verified(p)
    assert x["score"] == 40 and x["ceiling"] == 60
    assert not report["proved"] and report["leaves"][0]["reason"] == "open"


def test_assignments_keep_the_most_old_calls():
    p = gold()
    p.update(n=4, staff=[agent(36, 0, 1, 2), agent(32, 0, 2)],
             offers=[call(0, 0, 4), call(1, 1, 3), call(2, 2, 5), call(3, 2, 9)],
             capacity=[4, 0, 0], prior=[[0, 0], [1, 0], [2, 0], [3, 1]])
    x = patterns.assign(Campaign(p), [0, 1, 2, 3])
    assert x == [[0, 1], [1, 0], [2, 0], [3, 1]]
    p["staff"][1]["minutes"] = 31
    assert patterns.assign(Campaign(p), [0, 1, 2, 3]) is False


def test_heap_enumerates_each_replacement_once_even_with_equal_costs():
    menus = [[(d, 0, 0, 0, 0, i, k) for k, d in enumerate(options)]
             for i, options in enumerate(([0, 0], [0, 4], [2, 2, 2], [8]))]
    paths = set()
    losses = []
    for loss, _, _, _, _, path in digital._stream(menus):
        items = []
        while path is not None:
            i, k, path = path
            items.append((i, k))
        losses.append(loss)
        paths.add(tuple(reversed(items)))
    expected = set()
    for config in itertools.product(*(range(-1, len(m)) for m in menus)):
        expected.add(tuple((i, j) for i, j in enumerate(config) if j >= 0))
    assert paths == expected and len(paths) == len(losses)
    assert losses == sorted(losses)


@pytest.mark.parametrize("seed", range(8))
def test_pairing_against_independent_oracle_even_with_unhelpful_prices(seed):
    rng = Random(seed)
    p = digital_problem([(rng.randint(0, 8), rng.randint(1, 12)) for _ in range(6)], 12)
    p["capacity"] = [0, rng.randint(0, 5), rng.randint(1, 5)]
    p["offers"] += [call(i, 0, rng.randint(1, 15), rng.randint(0, 9), 2) for i in range(6)]
    obj = Campaign(p)
    costs = Prices(obj, [rng.randint(0, 30) * D for _ in range(4)])
    tr = {}
    rows = digital.complete(obj, costs, [], obj.base, tr)
    assert tr["exhausted"]
    assert obj.score(rows or []) == audit.oracle(p)


def test_incorrect_price_initialization_reopens_clients():
    p = outlier()
    c = Campaign(p)
    pinned = {0: None, 7: 7, 1: 1}
    assert relaxation._open(c, range(8), pinned, [2, 0, 0, 0]) == {0, 7}


def test_fallback_is_still_auditable(monkeypatch):
    monkeypatch.setattr(relaxation, "relax", lambda *args, **kw: None)
    x, _, _ = verified(gold())
    assert x["strategy"].startswith("v0_")


def test_high_dynamic_range_and_presolve_retry():
    p = random_campaign(1949, 80_000_000)
    tr = {}
    x = solver.run(p, stats=tr)
    audit.audit(p, x)
    assert x["score"] == audit.oracle(p)
    assert "fallback" not in tr


@pytest.mark.parametrize("scale", [1, 80_000_000])
def test_random_oracle_and_no_fake_proof_for_deliberate_underperformance(scale):
    for n in range(100):
        p = random_campaign(n, scale)
        x, tree, report = verified(p)
        optimum = audit.oracle(p)
        assert x["score"] == optimum <= report["secondary_ceiling"]
        low = Campaign(p).base
        blank = dict(x, rows=[], score=low, status="BOUND_MET" if low == x["ceiling"] else "FEASIBLE")
        bad = certificate.verify(p, blank, tree)
        assert optimum <= bad["secondary_ceiling"]
        if optimum > low:
            assert not bad["proved"]
