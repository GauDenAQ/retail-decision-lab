"""Independent enumeration of all reservations on small, synthetic square grids."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import combinations, product
from math import ceil
from random import Random

import pytest

from tests.extended.review import check_contract, persist, plain


def test_blind_smoke_p14(tmp_path):
    check_contract("P14", tmp_path)


def grid(points, sites):
    return dict(
        people=[dict(id=i, x=x, y=y, remote=remote, prob=prob)
                for i, (x, y, remote, prob) in enumerate(points)],
        sites=[dict(id=j, x=x, y=y, capacity=cap)
               for j, (x, y, cap) in enumerate(sites)],
    )


def reference(data, cfg):
    people, sites = data["people"], data["sites"]
    n = len(people)
    radius = cfg["radius_m"]
    minimum = ceil(Fraction(sum(p["remote"] for p in people) * cfg["remote_pct"], 100))
    best = None
    for opened in combinations(range(len(sites)), min(len(sites), cfg["open_count"])):
        menu = []
        for person in people:
            choices = [(None, 0)]
            for j in opened:
                distance = sum(abs(person[k] - sites[j][k]) for k in ("x", "y"))
                if distance <= radius:
                    choices.append((j, distance))
            menu.append(choices)
        for assignment in product(*menu):
            loads = Counter(j for j, distance in assignment)
            if any(loads[j] > sites[j]["capacity"] for j in opened):
                continue
            served = sum(p["remote"] for p, (j, _) in zip(people, assignment) if j is not None)
            if served < minimum:
                continue
            score = n - loads[None] - Fraction(sum(x[1] for x in assignment), n * radius + 1)
            best = score if best is None else max(best, score)
    return None if best is None else float(best)


def assert_solution(data, cfg):
    from projects.P14 import audit, model

    target = reference(data, cfg)
    actual = model.solve(data, cfg)
    if target is None:
        assert actual["status"] == "INFEASIBLE"
        return actual
    assert actual["status"] == "OPTIMAL"
    assert actual["objective"] == pytest.approx(target)
    assert len(set(actual["opened"])) == min(cfg["open_count"], len(data["sites"]))
    assert not audit.check(plain(data), plain(actual), cfg)
    return actual


def test_cartesian_oracle_and_seats_monotone():
    rng = Random(731451)
    for _ in range(28):
        points = [(rng.randrange(7), rng.randrange(7), bool(rng.getrandbits(1)), rng.random())
                  for i in range(5)]
        sites = [(rng.randrange(7), rng.randrange(7), rng.randrange(4)) for j in range(3)]
        case = grid(points, sites)
        cfg = dict(open_count=rng.randrange(4), radius_m=rng.randrange(1, 7),
                   remote_pct=rng.choice([0, 34, 50, 67, 100]))
        before = assert_solution(case, cfg)
        relaxed = deepcopy(case)
        relaxed["sites"][0]["capacity"] += 1
        after = assert_solution(relaxed, cfg)
        if before["status"] == "OPTIMAL":
            assert after["status"] == "OPTIMAL"
            assert after["objective"] >= before["objective"] - 1e-9


def test_opening_two_nearby_sites_wastes_the_second():
    from projects.P14 import model

    case = grid([(1, 1, False, .5)] * 4 + [(20, 1, True, .8)] * 3,
                [(0, 1, 4), (1, 1, 4), (20, 1, 3)])
    cfg = dict(open_count=2, radius_m=2, remote_pct=0)
    answer = assert_solution(case, cfg)
    assert set(answer["opened"]) == {1, 2} and len(answer["rows"]) == 7
    density = model.baseline(case, cfg)
    assert len(density["rows"]) == 4
    assert density["objective"] < answer["objective"]


def test_remote_rounding_radius_and_slot_collision(tmp_path):
    from projects.P14 import audit

    case = grid([(0, 0, True, .1), (3, 4, True, .7), (0, 0, False, .9)], [(0, 0, 2)])
    cfg = dict(open_count=1, radius_m=7, remote_pct=51)
    plan = assert_solution(case, cfg)
    assert {row["id"] for row in plan["rows"]} == {0, 1}
    assert_solution(case, dict(cfg, radius_m=6))
    assert_solution(case, dict(cfg, remote_pct=50, radius_m=0))
    for changed, name in ((2, "underquota.json"), (0, "duplicate.json")):
        bad = deepcopy(plan)
        for row in bad["rows"]:
            if row["id"] == 1:
                row["id"] = changed
        bad.update(objective=2, bound=2, metres=0)
        assert audit.check(case, persist(tmp_path, name, bad), cfg)


def test_shorter_walk_can_serve_fewer_actual_visitors(tmp_path):
    from projects.P14 import model

    data = grid([(1, 1, False, .90)] * 2 + [(9, 1, False, .25)] * 2,
                [(0, 1, 2), (9, 1, 2)])
    cfg = dict(open_count=1, radius_m=2, remote_pct=100)
    density = model.baseline(data, cfg)
    best = assert_solution(data, cfg)
    assert density["opened"] == [0] and best["opened"] == [1]
    assert density["objective"] < best["objective"]
    # Tie with the arrival probability is a no-show under the specified strict threshold.
    hidden = dict(u=[.05, .89, .25, .40])
    a = model.evaluate(data, density, hidden, cfg)
    b = model.evaluate(data, best, hidden, cfg)
    assert (a["demand"], a["kpi"], a["km"], a["unserved"]) == (2, 2, .002, 0)
    assert (b["demand"], b["kpi"], b["no_shows"], b["unserved"]) == (2, 0, 2, 2)
    assert b["mean_km"] is None
    assert model.evaluate(data, best, dict(u=[1., 1., 0., 0.]), cfg)["kpi"] == 2
    assert best == model.solve(data, cfg)
    persist(tmp_path, "arrival_reversal.json", dict(density=density, solve=best, scores=[a, b]))


@pytest.mark.parametrize("n_people,n_sites", [(0, 0), (3, 0), (0, 2)])
def test_empty_market(n_people, n_sites):
    data = grid([(1, 0, False, 0.)] * n_people, [(0, 0, 3)] * n_sites)
    answer = assert_solution(data, dict(open_count=2, radius_m=1, remote_pct=0))
    assert answer["rows"] == []


def test_application_rejects_altered_files_p14(tmp_path):
    from tests.extended.review import check_runner
    check_runner("P14", tmp_path)
