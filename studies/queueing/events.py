"""Environment, event clock and scoring. Online choices stay in policy.py."""

from __future__ import annotations

from collections.abc import Callable
from heapq import heapify, heappop, heappush
from math import floor

from .policy import Task, choose, initial, revise


def check_input(data: dict) -> None:
    if type(data) is not dict or not {"jobs", "staff", "rework_delay", "long_wait"} <= data.keys():
        raise ValueError("Missing input")
    if any(type(data[key]) is not int or data[key] < 0 for key in ("rework_delay", "long_wait")):
        raise ValueError("Delay or threshold")
    if type(data["staff"]) is not list or any(type(k) is not int or k not in range(4) for k in data["staff"]):
        raise ValueError("Skill")
    if type(data["jobs"]) is not list:
        raise ValueError("Jobs")
    seen = set()
    for job in data["jobs"]:
        if type(job) is not dict or any(
            type(job.get(k)) is not int for k in ("release", "id", "minutes", "due", "skill")
        ):
            raise ValueError("Job fields")
        if (not 0 <= job["release"] < 600 or not job["release"] <= job["due"] <= 600
                or job["id"] in seen or job["id"] < 0 or job["skill"] not in range(3)
                or job["minutes"] <= 0):
            raise ValueError("Job contents")
        seen.add(job["id"])


def quantile(values: list[int], p: float) -> float:
    if not values:
        return 0.0
    x = sorted(values)
    a = (len(x) - 1) * p
    k = floor(a)
    return round(x[k] + (a - k) * (x[min(k + 1, len(x) - 1)] - x[k]), 3)


def simulate(data: dict, reveal: Callable[[int], bool], spec: tuple,
             *, tiny_starts: list[int] | None = None) -> tuple[dict, dict]:
    """Only this environment sees arrivals and can reveal repeat flags at completion."""
    check_input(data)
    mode, rule, guard = spec
    staff = data["staff"]
    if tiny_starts is not None:
        if mode != "tiny" or len(tiny_starts) != len(staff) or any(
            type(s) is not int or s not in (0, 240) for s in tiny_starts
        ):
            raise ValueError("Invalid tiny roster")
        starts = tiny_starts[:]
    else:
        starts = initial(staff, mode)
    jobs = {q["id"]: q for q in data["jobs"]}
    # (time, kind, case, attempt, worker). Review precedes arrivals AT minute 30.
    events = [(q["release"], 2, i, 0, -1) for i, q in jobs.items()]
    events.extend((s, 1, -1, 0, j) for j, s in enumerate(starts))
    events.extend((t, 4, -1, 0, -1) for t in range(60, 601, 60))
    if mode in ("adaptive", "trigger", "trigger24"):
        if "history" not in data:
            raise ValueError("Missing history")
        events.append((30, 0, -1, 0, -1))
    heapify(events)
    ready: list[Task] = []
    actions, hourly, review = [], [], {}
    idle, repeats = set(), set()
    # Wait is charged on service start, unfinished intervals also enter snapshots.
    wait, completed = {}, {}
    used = repeat_done = on_time = 0
    while events:
        now = events[0][0]
        if now > 600:
            break
        snapshot = False
        while events and events[0][0] == now:
            _, kind, i, attempt, j = heappop(events)
            if kind == 0:
                review = revise(mode, len(wait), data["history"])
                for shifted in range(17, 17 + review["moved"]):
                    starts[shifted] = 60
                    heappush(events, (60, 1, -1, 0, shifted))
            elif kind == 1:
                if now == starts[j]:  # ignore superseded openings
                    idle.add(j)
            elif kind == 2:
                job = jobs[i]
                minutes = job["minutes"]
                if attempt == 0:
                    wait[i] = 0
                else:
                    minutes = (minutes + 1) // 2
                ready.append(Task(i, now, (job["skill"] + attempt) % 3, minutes,
                                  job["due"], wait[i], attempt))
            elif kind == 3:
                idle.add(j)
                if not attempt and reveal(i):
                    repeats.add(i)
                    heappush(events, (now + data["rework_delay"], 2, i, 1, -1))
                else:
                    completed[i] = now
                    on_time += int(now <= jobs[i]["due"])
            else:
                snapshot = True

        for j in sorted(idle, key=lambda j: (staff[j] == 3, starts[j], j)):
            left = starts[j] + 360 - now
            if left <= 0:
                idle.remove(j)
                continue
            if not ready:
                break
            task = choose(ready, now, staff[j], left, rule, guard)
            if task is None:
                continue
            idle.remove(j)
            ready.remove(task)
            wait[task.case] += now - task.ready
            used += task.minutes
            repeat_done += task.attempt
            actions.append([now, j, task.case])
            heappush(events, (now + task.minutes, 3, task.case, task.attempt, j))
        if snapshot:
            cumulative = wait.copy()
            for q in ready:
                cumulative[q.case] += now - q.ready
            hourly.append([now, len(wait), len(wait) - len(completed), len(ready),
                           len(completed) - on_time, on_time, quantile(list(cumulative.values()), .95)])

    queued = sorted(set(jobs) - completed.keys())
    waits = list(cumulative.values())
    long_cases = [i for i in jobs if jobs[i]["minutes"] > 30]
    long_ok = sum(completed.get(i, 601) <= jobs[i]["due"] for i in long_cases)
    paid = len(staff) * 360
    decision = dict(starts=starts, review=review, actions=actions, queue=queued,
                    rework=sorted(repeats), hourly=hourly)
    metrics = dict(
        score=float(on_time), status="FEASIBLE", violations=0,
        on_time=on_time, on_time_pct=round(100 * on_time / max(1, len(jobs)), 6),
        late_completed=len(completed) - on_time, backlog=len(queued),
        p50_wait_min=quantile(waits, .5), p95_wait_min=quantile(waits, .95),
        max_wait_min=max(waits, default=0),
        long_wait_count=sum(w > data["long_wait"] for w in waits),
        excess_wait_min=sum(max(0, w - data["long_wait"]) for w in waits),
        long_jobs=len(long_cases), long_jobs_on_time=long_ok,
        long_jobs_on_time_pct=round(100 * long_ok / max(1, len(long_cases)), 6),
        repeat_required=len(repeats), repeat_done=repeat_done, moved_staff=starts.count(60),
        service_min=used, paid_min=paid, utilization_pct=round(100 * used / max(1, paid), 6),
        on_time_per_100h=round(6000 * on_time / max(1, paid), 6),
    )
    if on_time + metrics["late_completed"] + len(queued) != len(jobs):
        raise RuntimeError("Lost case")
    return decision, metrics
