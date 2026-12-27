"""Independent invalid-submission tests. All mutations are to fresh in-memory fixtures."""

from copy import deepcopy
from itertools import product
import json
from random import Random

import pytest

from .audit import force_overlap, main_claim
from .contract import Book, PUBLIC
from .metrics import additional, original
from .panel import FOLLOW, HOME, cases, pinned
from .proof import excludes, screen, validate
from .residual import covers, cover_check, slots


def example():
    return tuple(json.loads((HOME / "example" / (name + ".json")).read_bytes())
                 for name in ("problem", "schedule", "certificate"))


def first(n):
    table = pinned(HOME / "results.json")
    return next(item for i, item in enumerate(cases(table)) if i == n)


def check_both_reject(p, original, forged):
    from research.certificate_engine.verify import verify
    with pytest.raises(ValueError):
        validate(Book(p), original, forged, {})
    with pytest.raises(ValueError):
        verify(p, original, forged)


def test_original_example_hand_calculation():
    p, rows, c = example()
    book = Book(p)
    result = validate(book, rows, c, {})
    assert result["before"]["score"] == 4800
    assert result["upper"] == result["best_score"] == 3100 + 5000 - 200
    assert result["original_upper"] == 9800 and result["after"]["reserve"] == 3700
    assert result["affected"] == 2 and result["row_edits"] == 3
    assert book.ledger([])["score"] == -600


@pytest.mark.parametrize("kind", ["original", "proposal", "fingerprint", "strategy", "movement", "actions",
                                  "price", "price_limit", "type", "fee", "score", "incomplete", "floor"])
def test_forged_example(kind):
    p, x, c = example()
    if kind == "original":
        c["original"] = []
    elif kind == "proposal":
        c["proposal"]["rows"][0][1] = 0
    elif kind == "fingerprint":
        p["budget"] += 1
    elif kind == "strategy":
        c["proposal"]["strategy"] = "silent"
    elif kind == "movement":
        c["summary"]["affected"] = 1
    elif kind == "actions":
        c["actions"].pop()
    elif kind == "price":
        c["proof"]["prices"]["budget"] = -1
    elif kind == "price_limit":
        c["proposal"]["proof"]["staff"][0] = 10**18 + 1
    elif kind == "type":
        c["proposal"]["proof"]["capacity"][0] = False
    elif kind == "fee":
        c["summary"]["after"]["events"] = [0, 0, 1]
    elif kind == "score":
        c["summary"]["upper"] += 1
    elif kind == "incomplete":
        c.pop("disclaimer")
    else:
        c["proof"]["floor"] = 7901
    check_both_reject(p, x, c)


@pytest.mark.parametrize("kind", ["missing_branch", "swap_price", "branch_index", "false_infeasible",
                                  "false_exclusion", "negative", "bool", "extra_axis", "dropped_axis"])
def test_mutated_branch_and_local_prices(kind):
    _, p, pair = first(1)
    c = pair["v3"]
    branch = c["proof"]["tree"]
    assert "key" in branch
    if kind == "missing_branch":
        del branch["no"]
    elif kind == "branch_index":
        branch["key"] = -1
    elif kind == "false_infeasible":
        branch["yes"] = {"infeasible": True}
    elif kind == "swap_price":
        branch["yes"]["prices"] = [0] * len(branch["yes"]["prices"])
    elif kind == "false_exclusion":
        branch["yes"]["exclude_above"] = c["summary"]["best_score"] - 1
    elif kind == "negative":
        branch["prices"][0] = -1
    elif kind == "bool":
        branch["prices"][1] = True
    elif kind == "extra_axis":
        branch["prices"].append(0)
    else:
        branch["prices"].pop()
    check_both_reject(p, c["original"], c)


def test_false_screen_cannot_hide_a_better_schedule():
    from research.certificate_engine.followup.quick import verify
    p, x, c = example()
    book = Book(p)
    initial = book.plan(x)
    c["summary"], c["actions"] = book.report(initial, initial, 4800)
    c.update(proposal=None, proof={"method": "screen"})
    with pytest.raises(ValueError, match="unproved screen"):
        validate(book, x, c, {}, allow_screen=True)
    with pytest.raises(ValueError):
        verify(p, x, c)


def test_wrong_schedule_even_if_both_legal():
    row, p, pair = first(0)
    c = pair["v0"]
    check_both_reject(p, pair["v3"]["original"], c)
    row["v0"]["search"]["residual_actions"] += 1
    with pytest.raises(ValueError):
        main_claim(Book(p), c["original"], c, row["v0"])


@pytest.mark.parametrize("kind", ["blocked", "region", "hours", "capacity", "reserve", "remote",
                                  "withdrawn", "duplicate", "order", "staff_skill", "bool", "duration"])
def test_ownership_and_legality(kind):
    p, _, _ = example()
    rows = [[1, None], [2, 0]]
    if kind == "blocked":
        p["blocked"] = [1]
    elif kind == "region":
        p["offers"][2]["region"] = 1
    elif kind == "hours":
        p["staff"][0]["minutes"] = 19
    elif kind == "capacity":
        p["capacity"][1] = 0
    elif kind == "reserve":
        p["budget"] = 3699
    elif kind == "remote":
        rows[0][1] = 0
    elif kind == "withdrawn":
        p["blocked"] = [0]
    elif kind == "duplicate":
        rows = [[0, 0], [1, None]]
    elif kind == "order":
        rows.reverse()
    elif kind == "staff_skill":
        p["staff"][0]["skills"] = [0]
    elif kind == "bool":
        rows[1][1] = False
    else:
        p["offers"][2]["minutes"] = 12
    with pytest.raises(ValueError):
        Book(p).ledger(rows)



def test_charges_blocked_or_moved():
    p, _, _ = example()
    p["staff"].append(deepcopy(p["staff"][0]))
    p["staff"][0]["minutes"] = 0  # Former worker unavailable.
    book = Book(p)
    assert book.ledger([[0, 1]])["score"] == 4800 - 50
    assert book.ledger([[1, None]])["score"] == 3100 - 200
    p["blocked"] = [0]
    assert Book(p).ledger([])["score"] == 0


def test_integer_floor_for_negative_objective():
    p, _, _ = example()
    p.update(capacity=[0, 0, 0], budget=1)
    book = Book(p)
    q = (1, 0, 0, 0, 0)
    assert book.root(q) == -600 * PUBLIC + 1
    assert book.root(q) // PUBLIC == -600


def tiny(rng):
    p = dict(n=3, capacity=[rng.randrange(4) for _ in range(3)],
             budget=rng.randrange(20), penalties=[rng.randrange(16) for _ in range(3)],
             offers=[], staff=[], prior=[], blocked=[])
    for _ in range(2):
        p["staff"].append(dict(region=rng.randrange(2), minutes=rng.randrange(61),
                               skills=sorted(rng.sample(range(3), rng.randint(1, 3)))))
    for i in range(3):
        region = rng.randrange(2)
        if rng.random() < .15:
            p["blocked"].append(i)
        choices = []
        for k, c in ((0, 1), (0, 0), (1, 2), (1, 0), (2, 0)):
            if rng.random() < .30:
                continue
            j = len(p["offers"])
            p["offers"].append(dict(client=i, product=k, region=region, channel=c,
                                    minutes=12+4*k if c == 0 else 0,
                                    reserve=rng.randrange(12), gain=rng.randrange(-20, 31)))
            if c:
                choices.append([j, None])
            else:
                choices.extend([j, a] for a, w in enumerate(p["staff"])
                               if w["region"] == region and k in w["skills"])
        if choices and rng.random() < .7:
            p["prior"].append(rng.choice(choices))
    return p


def exhaust(p):
    """Brute force all assignments per customer, without any dominance or price filter."""
    choices = [[None] for _ in range(p["n"])]
    for j, o in enumerate(p["offers"]):
        if o["client"] in p["blocked"]:
            continue
        workers = [a for a, w in enumerate(p["staff"])
                   if w["region"] == o["region"] and o["product"] in w["skills"]]
        if o["channel"]:
            workers = [None]
        choices[o["client"]].extend((j, a) for a in workers)
    outcomes = []
    for plan in product(*choices):
        rows = [x for x in plan if x is not None]
        acts = [p["offers"][j] for j, _ in rows]
        if sum(o["reserve"] for o in acts) > p["budget"]:
            continue
        if any(sum(o["channel"] == c for o in acts) > h for c, h in enumerate(p["capacity"])):
            continue
        if any(sum(p["offers"][j]["minutes"] for j, a in rows if a == w) > person["minutes"]
               for w, person in enumerate(p["staff"])):
            continue
        value = sum(o["gain"] for o in acts)
        for j, a in p["prior"]:
            i = p["offers"][j]["client"]
            if i in p["blocked"] or plan[i] == (j, a):
                continue
            fee = 0 if plan[i] is None else 1 if plan[i][0] != j else 2
            value -= p["penalties"][fee]
        outcomes.append((value, [list(x) for x in rows]))
    return outcomes


def test_180_tiny_complete_enumerations():
    from .proof import dynamic
    from .residual import compact

    rng = Random(568020)
    improvements = 0
    for _ in range(180):
        p = tiny(rng)
        values = exhaust(p)
        optimum = max(v for v, _ in values)
        book = Book(p)
        for value, plan in values:
            assert book.ledger(plan)["score"] == value
        floor, old = rng.choice(values)
        if floor < optimum:
            improvements += 1
        for q in ((0,)*6, tuple(rng.randrange(5*PUBLIC) for _ in range(6))):
            assert book.root(q) // PUBLIC >= optimum
            if floor < optimum:
                assert not screen(book, q, floor, {})
            if floor >= book.root(q) // PUBLIC:
                assert floor == optimum
                continue
            residual = compact(book, old, q, floor)
            value = dynamic(residual) if residual is not None else None
            assert (floor if value is None else max(value, floor)) == optimum
    assert improvements >= 25


def test_cover_cuts_and_slot_rows_all_minute_limits():
    from research.certificate_engine.reduction import slot_bound
    for cap in range(61):
        lengths = [12, 16, 20]
        rhs, factors = slots(cap, lengths)
        assert (rhs, factors) == slot_bound(cap, [0, 1, 2])
        calls = {j: d for j, d in enumerate([12, 12, 12, 16, 16, 20]) if d <= cap}
        for ceiling, row in covers(cap, calls):
            cover_check(cap, calls, row, ceiling)
            for flags in product((0, 1), repeat=len(calls)):
                subset = [j for j, flag in zip(calls, flags) if flag]
                if sum(calls[j] for j in subset) <= cap:
                    assert sum(row.get(j, 0) for j in subset) <= ceiling


def test_projection_keeps_loss_boundary_and_zero_price_axes():
    # The integer root bound is 11. The unused option in group 2 loses exactly 1.
    # A profitable feasible value of 10 must never be excluded when testing target 10.
    menus = [{(1, 0): 10}, {(0, 1): 1, (0, 0): 0}]
    assert not excludes(menus, [1, 0], [1, 0], 0, 10, 11, {})
    assert excludes(menus, [1, 0], [1, 0], 0, 11, 11, {})
    with pytest.raises(ValueError):
        force_overlap([dict(best_score=1, upper=2), dict(best_score=3, upper=4)])


def test_timing_interpretation_and_tamper():
    main = pinned(HOME / "results.json")
    assert original(main)["all"]["v0"]["certified"] == 28
    main["rows"][0]["v0"]["time"]["proof_s"] += 1.0
    with pytest.raises(ValueError):
        original(main)
    timed = pinned(FOLLOW / "timings.json")
    totals, effects = additional(timed)
    assert totals["all"]["screen30"]["certified"] == 60
    assert effects["open"]["n"] == 4
    assert effects["previously_closed"]["faster"] == 28
    assert effects["previously_closed"]["saved_s"] < 0 < effects["all"]["saved_s"]
    timed["summary"]["all"]["screen30"]["faster"] += 1
    with pytest.raises(ValueError):
        additional(timed)



def test_fake_staff_count_and_order_are_rejected():
    from .audit import quick_claim
    from .panel import QUICK, decode
    main = pinned(HOME / "results.json")
    main["rows"][0]["staff"] = 99
    with pytest.raises(ValueError, match="pair identity"):
        next(cases(main))
    tag = pinned(FOLLOW / "timings.json")["rows"][0]
    tag["order"] = []
    reports = next(decode(FOLLOW / "quick.jsonl.gz", QUICK))
    row, problem, pair = first(0)
    claim = pair["v0"]
    with pytest.raises(ValueError, match="identity and order"):
        quick_claim(Book(problem), claim["original"], claim, row, "v0", tag, reports, 0)


def test_large_but_valid_price_and_bad_local_price():
    from .proof import LOCAL
    row, p, pair = first(0)
    book = Book(p)
    q = book.prices(dict(budget=10**18, capacity=[0, 0, 0], staff=[0]*len(p["staff"])))
    assert book.root(q) >= p["budget"] * 10**18
    assert LOCAL > PUBLIC
    pair["v0"]["proof"]["tree"]["prices"][0] = 10**22 + 1
    check_both_reject(p, pair["v0"]["original"], pair["v0"])


def test_negative_or_deceptively_closed_integer_bounds():
    row, p, pair = first(0)
    c = pair["v3"]
    c["summary"]["upper"] = c["summary"]["best_score"] - 1
    c["summary"]["open_gap"] = -1
    check_both_reject(p, c["original"], c)


def test_250_full_projection_products():
    # Compare the published packing algorithm AND the independent explicit tuple join
    # to a full Cartesian product. Include zero capacities and zero slack.
    from research.certificate_engine.kernels import _cover
    from research.certificate_engine.limits import Meter
    rng = Random(568021)
    true_count = false_count = 0
    for _ in range(250):
        d = rng.randrange(1, 5)
        q = [rng.randrange(1, 6) for _ in range(d)]
        cap = [rng.randrange(16) for _ in range(d)]
        burn = rng.randrange(9)
        raw = sum(a * b for a, b in zip(q, cap))
        menus, packed = [], []
        for _ in range(rng.randrange(1, 6)):
            use = {}
            while len(use) < 3:
                point = tuple(rng.randrange(5) for _ in range(d))
                use.setdefault(point, 0 if not use else rng.randrange(burn + 1))
            packed.append(sorted((loss, u) for u, loss in use.items()))
            menus.append({u: sum(v * a for v, a in zip(u, q)) - loss for u, loss in use.items()})
        impossible = True
        for selection in product(*(list(menu.items()) for menu in menus)):
            used = [sum(u[j] for u, _ in selection) for j in range(d)]
            if all(v <= c for v, c in zip(used, cap)) and sum(v for _, v in selection) >= raw - burn:
                impossible = False
                break
        assert excludes(menus, cap, q, 0, raw-burn, raw, {}) == impossible
        assert _cover(packed, cap[:], q[:], burn, Meter(replay=True)) == impossible
        true_count += int(impossible)
        false_count += int(not impossible)
    assert true_count and false_count

