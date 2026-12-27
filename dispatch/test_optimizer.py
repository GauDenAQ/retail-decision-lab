"""The audit module belongs to the independent review team, never the optimizing path."""
from __future__ import annotations

from copy import deepcopy
import json
from random import Random

import pytest

from . import opt_flow
from .audit import audit, oracle
from .opt_model import Campaign, D, Prices
from .optimizer import _run, _screen, solve


def call(i, k, gain, reserve=0, channel=0):
    return dict(client=i, product=k, region=0, channel=channel,
                minutes=0 if channel else 12 + 4 * k, gain=gain, reserve=reserve)


def agent(t, *skills):
    return dict(region=0, skills=list(skills), minutes=t)


def gold():
    return dict(n=2, budget=5000, capacity=[1, 1, 0], staff=[agent(60, 0, 1, 2)],
                offers=[call(0, 0, 4800, 3000), call(0, 0, 3100, 700, 1), call(1, 2, 5000, 3000)],
                prior=[[0, 0]], blocked=[], penalties=[600, 200, 50])


def check_small(p):
    initial = deepcopy(p)
    result = solve(p)
    assert p == initial
    audit(p, json.loads(json.dumps(result, allow_nan=False)))
    assert oracle(p) == result["score"] <= result["ceiling"]
    return result


def test_reassignment_gold_and_exact_status():
    x = check_small(gold())
    assert x["score"] == x["ceiling"] == 7900
    assert x["rows"] == [[1, None], [2, 0]]
    assert x["status"] == "BOUND_MET"


def test_lp_gap_does_not_certify_a_fractional_knapsack():
    p = gold()
    p.update(offers=[call(i, 0, 4, 2, 1) for i in range(3)],
             n=3, capacity=[0, 3, 0], budget=3, prior=[], staff=[])
    x = check_small(p)
    assert x["score"] == 4
    assert x["ceiling"] == 6
    assert x["status"] == "FEASIBLE"


def test_keeping_a_negative_offer_can_dominate_dropping_it():
    p = gold()
    p.update(offers=[call(0, 0, -55)], budget=0)
    x = check_small(p)
    assert x["score"] == -55
    p["staff"][0]["minutes"] = 0
    assert check_small(p)["score"] == -600
    p["blocked"] = [0]
    assert check_small(p)["score"] == 0


def test_paid_transfer_opens_the_only_multiskilled_worker():
    p = gold()
    p.update(offers=[call(0, 0, 100), call(1, 2, 300)],
             staff=[agent(20, 0, 2), agent(12, 0)], capacity=[2, 0, 0])
    x = check_small(p)
    assert x["score"] == 350
    assert x["rows"] == [[0, 1], [1, 0]]
    p["penalties"][2] = 999
    assert check_small(p)["rows"] == [[0, 0]]


def test_slot_change_does_not_stack_with_a_product_change():
    p = gold()
    p.update(offers=[call(0, 0, 15), call(0, 1, 500)],
             staff=[agent(0, 0), agent(16, 1)], penalties=[3, 17, 999999])
    x = check_small(p)
    assert x["score"] == 483
    assert x["rows"] == [[1, 1]]


def test_empty_and_no_calls_and_free_reservations():
    p = gold()
    p.update(offers=[], prior=[], budget=0, staff=[])
    assert check_small(p)["rows"] == []
    p.update(offers=[call(0, 2, 9), call(1, 1, 5, 0, 1), call(0, 0, 100, 1, 1)])
    assert check_small(p)["rows"] == [[1, None]]


def test_budget_is_exact_even_around_one_part_per_billion():
    p = gold()
    p.update(offers=[call(0, 0, 10**9, 500_000_000, 1),
                     call(1, 0, 10**9 - 1, 500_000_001, 1)],
             budget=10**9, capacity=[0, 2, 0], staff=[], prior=[])
    assert check_small(p)["rows"] == [[0, None]]
    p["budget"] += 1
    assert check_small(p)["score"] == 2 * 10**9 - 1


def test_price_products_do_not_wrap_or_lose_integer_precision():
    p = gold()
    p.update(budget=10**11, penalties=[10**6, 0, 0], staff=[agent(0, 0, 1, 2)],
             offers=[call(0, 0, 10**9, 10**9)])
    model = Campaign(p)
    v = Prices(model, [10**18, 999999, 0, 0, 0])
    assert v.ceiling == 10**23 - 10**6
    audit(p, dict(rows=[], score=model.base, ceiling=v.ceiling, status="FEASIBLE",
                  proof=v.proof, strategy="control"))


def test_filter_keeps_zero_loss_and_removes_loss_over_the_integer_gap():
    p = gold()
    p.update(offers=[call(0, 0, 10), call(0, 0, 8, channel=1), call(0, 0, 7, channel=2)],
             prior=[], capacity=[1, 1, 1])
    model = Campaign(p)
    costs = Prices(model, [0] * len(model.limits))
    slack, columns = _screen(model, costs, 7)
    assert slack == 2 * D and columns[0] == [0, 1]


def test_tied_identical_staff_results_repeat_and_keep_paid_assignments():
    p = gold()
    p.update(n=4, budget=0, capacity=[3, 3, 3],
             offers=[call(i, 0, 7, 0, c) for i in range(4) for c in (0, 1)],
             prior=[[0, 1], [2, 0], [4, 2]], staff=[agent(12, 0)] * 3)
    x = check_small(p)
    assert x["rows"] == [[0, 1], [2, 0], [4, 2], [7, None]]
    assert all(solve(deepcopy(p)) == x for _ in range(3))


@pytest.mark.parametrize("failure", [RuntimeError, ValueError, ArithmeticError, MemoryError])
def test_solver_outage_retains_a_feasible_schedule_and_a_price_bound(monkeypatch, failure):
    def stop(*args, **kwargs):
        raise failure("simulated solver unavailable")

    p = gold()
    monkeypatch.setattr(opt_flow, "milp", stop)
    monkeypatch.setattr(opt_flow, "linprog", stop)
    x = solve(p)
    audit(p, x)
    assert x["score"] <= oracle(p) <= x["ceiling"]
    assert x["rows"] and not any(x["proof"]["capacity"])


def test_no_solver_return_is_trusted_blindly(monkeypatch):
    def invalid(*args):
        return ({j: 1.0 for j in range(3)}, {(0, 0): 5.0}), "limit"

    p = gold()
    monkeypatch.setattr(opt_flow, "relaxation", lambda _: None)
    monkeypatch.setattr(opt_flow, "integral", invalid)
    x = solve(p)
    audit(p, x)
    assert x["score"] <= oracle(p) <= x["ceiling"]


def test_fully_preserving_prior_via_pool_reordering():
    from .optimizer import _stabilize

    p = gold()
    p.update(n=3, offers=[call(i, 0, 50) for i in range(3)], capacity=[3, 0, 0],
             staff=[agent(12, 0) for _ in range(3)], prior=[[0, 2], [1, 0], [2, 1]])
    model = Campaign(p)
    before = [[0, 1], [1, 2], [2, 0]]
    fixed = _stabilize(model, before)
    assert fixed == p["prior"]
    assert model.score(fixed) - model.score(before) == 3 * p["penalties"][2]


@pytest.mark.parametrize("status,nodes,message,expected", [
    (0, 1, "ok", "done"),
    (1, 1, "limited", "limit"),
    (4, 32, "unknown", "limit"),
    (4, None, "HiGHS Status 16: Solution limit reached", "limit"),
    (4, None, "unknown", "fail"),
])
def test_strategy_separates_solver_termination_and_winning_plan(monkeypatch, status, nodes, message, expected):
    from types import SimpleNamespace

    def interrupted(*args, **kwargs):
        return SimpleNamespace(status=status, mip_node_count=nodes, message=message,
                               x=opt_flow.np.zeros(len(args[0])))

    p = gold()
    p.update(offers=[call(i, 0, 4, 2, 1) for i in range(2)], capacity=[0, 2, 0],
             budget=3, prior=[], staff=[])
    monkeypatch.setattr(opt_flow, "milp", interrupted)
    x = check_small(p)
    assert x["strategy"] == "greedy__lp_ok_mip_" + expected
    assert x["status"] == "FEASIBLE"


@pytest.mark.parametrize("bad", [None, 1, [1.0], float("nan"), [[1.0]]])
def test_solver_success_with_bad_vector_does_not_become_done(monkeypatch, bad):
    from types import SimpleNamespace

    monkeypatch.setattr(opt_flow, "milp", lambda *a, **kw: SimpleNamespace(status=0, x=bad))
    p = gold()
    p.update(offers=[call(i, 0, 4, 2, 1) for i in range(2)], capacity=[0, 2, 0],
             budget=3, prior=[], staff=[])
    x = check_small(p)
    assert x["strategy"] == "greedy__lp_ok_mip_fail"
    assert x["status"] == "FEASIBLE"


def test_lp_outage_with_missing_or_invalid_dual(monkeypatch):
    from types import SimpleNamespace

    def broken_lp(*args, **kwargs):
        return SimpleNamespace(success=True, ineqlin=SimpleNamespace(marginals=[float("nan")] * 5))

    monkeypatch.setattr(opt_flow, "linprog", broken_lp)
    x = check_small(gold())
    assert x["strategy"] == "greedy_mip__lp_fail_mip_done"
    assert x["ceiling"] == 9800 and x["status"] == "FEASIBLE"


def test_tiny_neighbourhood_cannot_tighten_the_announced_bound():
    for seed in range(50):
        p = random_campaign(seed)
        x = _run(p, width=1, max_clients=1, node_limit=1)
        audit(p, x)
        assert x["score"] <= oracle(p) <= x["ceiling"]


def random_campaign(seed, scale=1):
    rng = Random(seed)
    n = rng.randint(1, 6)
    staff = [
        dict(region=rng.randrange(2), skills=sorted(rng.sample(range(3), rng.randint(1, 3))),
             minutes=rng.choice([0, 12, 16, 20, 24, 30, 40, 60]))
        for _ in range(rng.randint(0, 4))
    ]
    offers, prior = [], []
    channels = [(k, c) for c in range(3) for k in range(3 if not c else 2)]
    for i in range(n):
        region = rng.randrange(2)
        old = []
        for k, c in sorted(rng.sample(channels, rng.randint(1, 4))):
            j = len(offers)
            o = dict(client=i, region=region, product=k, channel=c, minutes=0 if c else 12 + 4 * k,
                     gain=rng.randint(-4, 12) * scale + rng.randint(0, 2),
                     reserve=rng.randint(0, 8) * scale + rng.randint(0, 2))
            offers.append(o)
            if c:
                old.append([j, None])
            for a, s in enumerate(staff):
                if not c and region == s["region"] and k in s["skills"]:
                    old.append([j, a])
        if old and rng.random() < 0.7:
            prior.append(rng.choice(old))
    return dict(n=n, budget=rng.randint(0, 12) * scale + rng.randrange(4), staff=staff,
                offers=offers, capacity=[rng.randint(0, n) for _ in range(3)], prior=prior,
                blocked=sorted(rng.sample(range(n), rng.randint(0, n // 2))),
                penalties=[rng.randint(0, 10) for _ in range(3)])


@pytest.mark.parametrize("scale", [1, 80_000_000])
def test_sparse_model_matches_tiny_exhaustive_reference(scale):
    for seed in range(96):
        p = random_campaign(seed, scale)
        x = check_small(p)
        if seed % 8 == 0:
            limited = _run(p, node_limit=0)
            audit(p, limited)
            assert limited["score"] <= x["score"] <= limited["ceiling"]
