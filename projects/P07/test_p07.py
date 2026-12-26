"""Small instances with independent enumeration, queue and overload mutations."""

import itertools
import json

import numpy as np
import pytest

from retail_lab.world import make_world

from . import audit, model


def _jobs():
    return [
        dict(id=11, region=1, skill="A", minutes=30, value=90),
        dict(id=19, region=1, skill="B", minutes=30, value=80),
    ]


def _staff():
    return [dict(region=1, skills=["A", "B"], minutes=30), dict(region=1, skills=["A"], minutes=30)]


def test_rare_skill():
    d = model.from_jobs(_jobs(), _staff())
    assert model.baseline(d, {})["objective"] == model.greedy(d, {})["objective"] == 90
    plan = model.solve(d, {})
    assert plan["objective"] == 170 and plan["status"] == "OPTIMAL"
    assert plan["rows"] == [{"id": 11, "staff": 1}, {"id": 19, "staff": 0}]
    assert not plan["queue"]
    assert not audit.check(d, plan, {})


def test_matching_by_enumeration():
    r = np.random.default_rng(514)
    for _ in range(10):
        jobs = [
            dict(
                id=i,
                region=int(r.integers(2)),
                skill=int(r.integers(2)),
                minutes=int(r.integers(1, 6)),
                value=int(r.integers(-2, 10)),
                previous=0,
                switch=2,
            )
            for i in range(5)
        ]
        staff = [dict(region=i % 2, minutes=6, skills=[0, 1] if i else [1]) for i in range(3)]
        best = 0
        for assign in itertools.product(range(-1, 3), repeat=5):
            if any(sum(q["minutes"] for q, j in zip(jobs, assign) if j == k) > 6 for k in range(3)):
                continue
            if any(
                q["region"] != staff[j]["region"] or q["skill"] not in staff[j]["skills"]
                for q, j in zip(jobs, assign)
                if j != -1
            ):
                continue
            best = max(
                best, sum(q["value"] - 2 * int(j != 0) for q, j in zip(jobs, assign) if j >= 0)
            )
        d = model.from_jobs(jobs, staff)
        assert model.solve(d, {})["objective"] == best
        approximate = model.solve(d, {"integer_edges": 0})
        assert approximate["objective"] <= best <= approximate["bound"] + 1e-8
        assert not audit.check(d, approximate, {})
        staff[0]["minutes"] += 1
        assert model.solve(model.from_jobs(jobs, staff), {})["objective"] >= best


def test_overload_queue_and_duplicates(tmp_path):
    d = model.from_jobs(_jobs(), _staff())
    answer = model.solve(d, {})
    answer["rows"][0]["staff"] = 0
    path = tmp_path / "answer.json"
    path.write_text(json.dumps(answer), encoding="utf-8")
    assert "staff overload" in audit.check(d, json.loads(path.read_text(encoding="utf-8")), {})
    with pytest.raises(ValueError):
        model.from_jobs(_jobs() * 2, _staff())
    with pytest.raises(ValueError):
        model.from_jobs([dict(_jobs()[0], minutes=-1)], _staff())
    no_staff = model.from_jobs(_jobs(), [])
    plan = model.solve(no_staff, {})
    assert plan["queue"] == [11, 19]
    plan["queue"].pop()
    assert audit.check(no_staff, plan, {})


def test_out_of_time_can_still_serve():
    d = model.from_jobs(_jobs(), _staff())
    plan = model.solve(d, dict(seconds=0))
    assert plan["status"] == "TIME_LIMIT_FEASIBLE"
    assert plan["rows"] and not audit.check(d, plan, {})


def test_early_deadline_and_reassignment():
    jobs = [dict(_jobs()[0], previous=1, switch=25, due=29)]
    d = model.from_jobs(jobs, _staff()[:1])
    answer = model.solve(d, {})
    stats = model.evaluate(d, answer, {}, {})
    assert stats["kpi"] == 65 and stats["switches"] == 1
    assert stats["late_count"] == 1 and stats["peak_load_pct"] == 100


def test_permutation_and_remaining_capacity():
    w, truth = make_world(165, 402)
    other, _ = make_world(165, 402)
    permuted = {k: v[::-1] if k != "rng" else v for k, v in other.items()}
    d = model.generate(w, {})
    assert model.generate(permuted, {}) == d
    answer = model.solve(d, {})
    metrics = model.evaluate(d, answer, truth, {})
    assert metrics["served"] + metrics["queued"] == 165
    assert metrics["peak_load_pct"] <= 100
    for n in (0, 90):
        w, _ = make_world(n, 10)
        d = model.generate(w, {"shift_minutes": 0})
        assert len(model.solve(d, {})["queue"]) == n
