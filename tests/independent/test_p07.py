"""Independent Pareto search over residual minutes for small staff assignment cases."""
from functools import lru_cache
from math import fsum
import random

import pytest

from .checks import persisted, plain


def remaining_minutes_value(jobs, people):
    """Dynamic program handles idle capacity and elective waiting explicitly."""
    @lru_cache(maxsize=None)
    def best(i, remaining):
        if i == len(jobs):
            return 0
        answer = best(i + 1, remaining)
        job = jobs[i]
        for s, worker in enumerate(people):
            if worker["region"] != job["region"] or job["skill"] not in worker["skills"]:
                continue
            if remaining[s] < job["minutes"]:
                continue
            cost = job.get("switch", 0.) if job.get("previous") not in (None, s) else 0.
            after = list(remaining)
            after[s] -= job["minutes"]
            answer = max(answer, job["value"] - cost + best(i + 1, tuple(after)))
        return answer

    return best(0, tuple(worker["minutes"] for worker in people))


def validate_schedule(jobs, staff, plan):
    known = {job["id"]: job for job in jobs}
    assert len(known) == len(jobs)
    accounted = [row["id"] for row in plan["rows"]] + list(plan["queue"])
    assert sorted(accounted) == sorted(known)
    mins = [0 for _ in staff]
    money = []
    for row in plan["rows"]:
        job, s = known[row["id"]], row["staff"]
        assert 0 <= s < len(staff)
        person = staff[s]
        assert person["region"] == job["region"] and job["skill"] in person["skills"]
        mins[s] += job["minutes"]
        assert mins[s] <= person["minutes"]
        charge = 0 if job.get("previous") in (None, s) else job.get("switch", 0.)
        money.append(job["value"] - charge)
    assert plan["objective"] == pytest.approx(fsum(money))


def witness():
    people = [dict(region="N", minutes=30, skills=["A", "B"]),
              dict(region="N", minutes=30, skills=["A"]),
              dict(region="S", minutes=90, skills=["C"])]
    jobs = [
        dict(id=90, region="N", skill="A", minutes=30, value=80., previous=0, switch=6.),
        dict(id=92, region="N", skill="B", minutes=20, value=42.),
        dict(id=93, region="N", skill="B", minutes=10, value=24.),
        dict(id=94, region="N", skill="C", minutes=5, value=999.),
        dict(id=95, region="S", skill="C", minutes=30, value=-1.),
    ]
    return jobs, people


def test_staff_rare_skills_reassignment_and_queue(tmp_path):
    from projects.P07 import audit, model
    jobs, people = witness()
    assert remaining_minutes_value(jobs, people) == 140
    data = model.from_jobs(jobs, people)
    result = model.solve(data, {})
    assert result["status"] == "OPTIMAL"
    assert result["objective"] == 140
    assert set(result["queue"]) == {94, 95}
    assert model.greedy(data, {})["objective"] == 80
    assert model.baseline(data, {})["objective"] == 80
    validate_schedule(jobs, people, result)
    saved = persisted(tmp_path, "staff_valid.json", result)
    data_json = persisted(tmp_path, "staff_in.json", data)
    assert audit.check(data_json, saved, {}) == []
    alterations = [
        dict(saved, queue=[94]),  # dropped from all decisions
        dict(saved, queue=[94, 95, 90]),  # double count
        dict(saved, rows=[{**r, "staff": 0} for r in saved["rows"]], objective=146.),
        dict(saved, rows=saved["rows"] + [{"id": 94, "staff": 2}], queue=[95],
             objective=1139.),  # wrong region despite matching skill and free time
        dict(saved, rows=[{"id": 92, "staff": 1}], queue=[90, 93, 94, 95], objective=42.),
    ]
    for index, fake in enumerate(alterations):
        corrupted = persisted(tmp_path, f"staff_forged_{index}.json", fake)
        assert audit.check(data_json, corrupted, {})


def test_random_staffing_exhaustive_reference():
    from projects.P07 import audit, model
    rng = random.Random(42109)
    for _ in range(23):
        people = [dict(region=rng.choice([0, 1]), minutes=rng.randrange(5, 41, 5),
                       skills=rng.choice([[0], [1], [0, 1]])) for _ in range(3)]
        jobs = [dict(id=10 * i, region=rng.choice([0, 1]), skill=rng.choice([0, 1]),
                     minutes=rng.randrange(5, 31, 5), value=rng.randint(-10, 80),
                     previous=rng.choice([None, 0, 1, 2]), switch=rng.randint(0, 45))
                for i in range(7)]
        expected = remaining_minutes_value(jobs, people)
        rng.shuffle(jobs)
        data = model.from_jobs(jobs, people)
        exact = model.solve(data, {})
        validate_schedule(jobs, people, exact)
        assert exact["status"] == "OPTIMAL"
        assert exact["objective"] == pytest.approx(expected)
        assert not audit.check(plain(data), plain(exact), {})
        for setting in ({"integer_edges": 0}, {"seconds": 0}):
            other = model.solve(data, setting)
            validate_schedule(jobs, people, other)
            assert other["objective"] <= expected + 1e-7
            if other.get("bound") is not None:
                assert other["bound"] >= expected - 1e-7
        people[0]["minutes"] += 5
        assert model.solve(model.from_jobs(jobs, people), {})["objective"] >= expected - 1e-7


def test_discontinuity_at_last_minute():
    from projects.P07 import model
    jobs, people = witness()
    for minutes, answer in [(29, 116.), (30, 140.)]:
        people[0]["minutes"] = minutes
        plan = model.solve(model.from_jobs(jobs, people), {})
        assert plan["objective"] == answer
    no_staff = model.solve(model.from_jobs(jobs, []), {})
    validate_schedule(jobs, [], no_staff)
    assert no_staff["objective"] == 0 and len(no_staff["queue"]) == len(jobs)
