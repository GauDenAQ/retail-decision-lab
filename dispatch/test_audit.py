"""Independent hand checks for the campaign input, feasible schedules and prices."""

from copy import deepcopy

import pytest

from .audit import audit, oracle, validate


def staff(region=0, skills=(0, 1, 2), minutes=60):
    return dict(region=region, skills=list(skills), minutes=minutes)


def offer(i=0, k=0, c=0, gain=4800, cost=3000, r=0):
    return dict(
        client=i,
        product=k,
        channel=c,
        region=r,
        minutes=(12, 16, 20)[k] if not c else 0,
        gain=gain,
        reserve=cost,
    )


def sample():
    return dict(
        n=2,
        budget=5000,
        capacity=[1, 1, 0],
        staff=[staff()],
        offers=[offer(), offer(c=1, gain=3100, cost=700), offer(i=1, k=2, gain=5000)],
        prior=[[0, 0]],
        blocked=[],
        penalties=[600, 200, 50],
    )


def card(rows=None, score=-600, ceiling=9800, workers=1):
    return dict(
        rows=[] if rows is None else rows,
        score=score,
        ceiling=ceiling,
        status="BOUND_MET" if score == ceiling else "FEASIBLE",
        strategy="hand_1",
        proof=dict(budget=0, capacity=[0, 0, 0], staff=[0] * workers),
    )


def test_contract_example_and_nonbinding_certificate():
    p = sample()
    assert validate(p) is None
    assert oracle(p) == 7900
    assert audit(p, card()) is None
    best = card([[1, None], [2, 0]], 7900)
    assert audit(p, best) is None
    with pytest.raises(ValueError):
        audit(p, dict(best, status="BOUND_MET"))
    # Multiplying the single available call by 1,900 VND makes either
    # the first or second channel equally good for client zero.
    best["proof"]["capacity"][0] = 1900 * 10**6
    best.update(ceiling=7900, status="BOUND_MET")
    assert audit(p, best) is None


@pytest.mark.parametrize(
    "path,value",
    [
        (("n",), True),
        (("n",), 0),
        (("n",), 10001),
        (("budget",), -1),
        (("budget",), 10**11 + 1),
        (("budget",), 3.5),
        (("capacity",), [1, 1]),
        (("capacity",), [0, 1, 3]),
        (("capacity",), (0, 1, 1)),
        (("capacity", 1), False),
        (("penalties",), [0, 0, -1]),
        (("penalties",), [0, 1, 10**6 + 1]),
        (("penalties", 0), False),
        (("staff",), [staff()] * 121),
        (("staff",), []),
        (("staff", 0, "minutes"), -1),
        (("staff", 0, "minutes"), 61),
        (("staff", 0, "region"), True),
        (("staff", 0, "skills"), []),
        (("staff", 0, "skills"), [0, 2, 1]),
        (("staff", 0, "skills"), [0, 0]),
        (("staff", 0, "skills"), [0, True]),
        (("staff", 0, "skills"), [0, 3]),
        (("staff", 0, "skills"), [1, 2]),
        (("staff", 0, "region"), 1),
        (("offers",), [offer()] * 19),
        (("offers", 0, "gain"), -(10**9) - 1),
        (("offers", 0, "gain"), 10**9 + 1),
        (("offers", 0, "gain"), float("nan")),
        (("offers", 0, "client"), 2),
        (("offers", 0, "channel"), -1),
        (("offers", 0, "product"), 3),
        (("offers", 0, "reserve"), -1),
        (("offers", 0, "reserve"), 10**9 + 1),
        (("offers", 0, "reserve"), False),
        (("offers", 0, "minutes"), 11),
        (("offers", 1, "minutes"), 1),
        (("offers", 1, "region"), 1),
        (("offers", 1), offer()),
        (("offers", 1), offer(k=2, c=1)),
        (("offers", 2, "region"), 4),
        (("offers", 2, "product"), False),
        (("offers", 2, "channel"), True),
        (("blocked",), [0, 0]),
        (("blocked",), [1, 0]),
        (("blocked",), [-1]),
        (("blocked",), [2]),
        (("prior",), [[0, True]]),
        (("prior",), [[0, None]]),
        (("prior",), [[1, 0]]),
        (("prior",), [[0, 0], [1, None]]),
        (("prior",), [[2, 0], [0, 0]]),
        (("prior",), [[3, 0]]),
        (("prior",), [[0, 1]]),
        (("prior",), [(0, 0)]),
        (("prior",), [[0]]),
    ],
)
def test_bad_problem(path, value):
    p = sample()
    parent = p
    for label in path[:-1]:
        parent = parent[label]
    parent[path[-1]] = value
    for checker in (validate, oracle, lambda x: audit(x, card())):
        with pytest.raises(ValueError):
            checker(p)


@pytest.mark.parametrize("target", ("problem", "staff", "offer", "result", "proof"))
@pytest.mark.parametrize("extra", (True, False))
def test_exact_fields(target, extra):
    p, r = sample(), card()
    inside = dict(problem=p, staff=p["staff"][0], offer=p["offers"][0], result=r, proof=r["proof"])[
        target
    ]
    if extra:
        inside["unobserved"] = True
    else:
        inside.pop(next(iter(inside)))
    with pytest.raises(ValueError):
        audit(p, r)


@pytest.mark.parametrize(
    "key,value",
    [
        ("score", True),
        ("score", -600.0),
        ("score", -599),
        ("ceiling", 9800.0),
        ("ceiling", 9799),
        ("status", "BOUND_MET"),
        ("status", "OPTIMAL"),
        ("strategy", "A"),
        ("strategy", ""),
        ("strategy", "can_thiep\n"),
        ("strategy", "số"),
        ("strategy", "a" * 49),
        ("strategy", "0-1"),
        ("rows", ()),
        ("rows", [[0, None]]),
        ("rows", [[0, False]]),
        ("rows", [[0, 0], [1, None]]),
        ("rows", [[1, 0]]),
        ("rows", [[2, 0], [1, None]]),
        ("rows", [[0, 0], [2, 0]]),
        ("rows", [[0, 0], [0, 0]]),
        ("rows", [[True, None]]),
        ("rows", [[3, 0]]),
        ("rows", [[0, 0, 0]]),
        ("rows", [[1, "null"]]),
        ("proof", []),
        ("proof.budget", -1),
        ("proof.budget", 10**18 + 1),
        ("proof.budget", False),
        ("proof.capacity", [0, 0, -1]),
        ("proof.capacity", [0, 0, True]),
        ("proof.capacity", [0, 0]),
        ("proof.staff", []),
        ("proof.staff", [0.0]),
        ("proof.staff", [0, 0]),
    ],
)
def test_bad_card(key, value):
    r = card()
    (r["proof"] if key.startswith("proof.") else r)[key.split(".")[-1]] = value
    with pytest.raises(ValueError):
        audit(sample(), r)


@pytest.mark.parametrize("field", ("budget", "capacity", "minutes", "worker", "blocked"))
def test_reject_actual_resource_violation_even_with_consistent_gain(field):
    p = sample()
    p.update(budget=6000, capacity=[2, 1, 0])
    if field == "budget":
        p["budget"] -= 1
    if field == "capacity":
        p["capacity"][0] = 1
    if field == "minutes":
        p["staff"][0]["minutes"] = 31
    if field == "blocked":
        p["blocked"] = [1]
    if field == "worker":
        p["staff"][0]["skills"] = [0]
    validate(p)
    with pytest.raises(ValueError, match="budget|channel|minutes|worker|blocked"):
        audit(p, card([[0, 0], [2, 0]], 9800))


def test_withdrawal_zero_minutes_prior_over_capacity_and_client_waiver():
    p = sample()
    p.update(
        prior=[[0, 0], [2, 0]],
        staff=[staff(minutes=0), staff(minutes=20)],
        blocked=[0],
        budget=3000,
    )
    before = deepcopy(p)
    # Client zero is blocked, so removing them is free. Client one can keep
    # the offer but must change employee. No 3,000 VND second deduction.
    result = card([[2, 1]], 4950, 4950, 2)
    result["proof"]["staff"][0] = 10**18
    saved = deepcopy(result)
    assert oracle(p) == 4950
    assert audit(p, result) is None
    assert p == before and result == saved
    p["staff"][1]["minutes"] = 19
    assert oracle(p) == -600
    assert audit(p, card([], -600, -600, 2)) is None
    with pytest.raises(ValueError, match="minutes"):
        audit(p, result)
    p.update(budget=0, capacity=[0, 0, 0], blocked=[0, 1])
    assert oracle(p) == 0
    assert audit(p, card([], 0, 0, 2)) is None


def test_switch_penalty_is_not_additive():
    p = sample()
    p.update(staff=[staff(minutes=0), staff()], offers=[offer(), offer(k=1, gain=6000)])
    assert oracle(p) == 5800
    assert audit(p, card([[1, 1]], 5800, 5800, 2)) is None
    with pytest.raises(ValueError, match="score"):
        audit(p, card([[1, 1]], 5750, 5800, 2))


def test_cheapest_worker_does_not_always_win_after_change_cost():
    p = sample()
    p.update(staff=[staff(minutes=12), staff(minutes=12)], offers=[offer()])
    r = card([[0, 0]], 4800, 4800, 2)
    # Employee zero costs 36 in prices vs a 50 change penalty.
    r["proof"]["staff"] = [3 * 10**6, 0]
    assert audit(p, r) is None
    # A price of five per minute flips the optimal reduced assignment.
    r["proof"]["staff"][0] = 5 * 10**6
    r.update(status="FEASIBLE", ceiling=4810)
    assert audit(p, r) is None


def test_negative_gain_can_be_better_than_cancelling():
    p = sample()
    p.update(offers=[offer(gain=-500)])
    assert oracle(p) == -500
    assert audit(p, card([[0, 0]], -500, -500)) is None
    assert audit(p, card([], -600, -500)) is None


def test_true_floor_for_negative_dual_and_integer_prices_above_float_precision():
    p = sample()
    p.update(offers=[offer()], capacity=[0, 0, 1])
    r = card([], -600, -600)
    r["proof"]["capacity"][2] = 999999
    assert audit(p, r) is None
    p.update(budget=10**11, penalties=[10**6] * 3)
    r.update(score=-(10**6), ceiling=10**23 - 10**6, status="FEASIBLE", strategy="_" * 48)
    r["proof"]["budget"] = 10**18
    assert audit(p, r) is None
    with pytest.raises(ValueError, match="ceiling"):
        audit(p, dict(r, ceiling=r["ceiling"] + 1))


def test_empty_roster_requires_remote_or_empty():
    p = sample()
    p.update(staff=[], prior=[], offers=[], budget=0)
    assert oracle(p) == 0
    assert audit(p, card([], 0, 0, 0)) is None
    p["offers"] = [offer(gain=10**9, cost=0), offer(c=1, gain=1, cost=0)]
    assert oracle(p) == 1
    assert audit(p, card([[1, None]], 1, 1, 0)) is None


def test_exclude_individually_impossible_actions_before_pricing():
    p = sample()
    p.update(
        prior=[],
        offers=[
            offer(cost=5001),
            offer(c=2, cost=0),
            offer(i=1, r=2),
            offer(i=1, r=2, c=1, cost=5000, gain=1),
        ],
    )
    assert oracle(p) == 1
    assert audit(p, card([[3, None]], 1, 1)) is None
