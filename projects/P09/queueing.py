"""Discrete-event engine. The dispatcher only sees released work and idle workers."""

from __future__ import annotations

from collections import defaultdict
from heapq import heapify, heappop, heappush
from typing import Callable

SHIFT = ((0, 360), (240, 600))
HORIZON = 600


def dispatch(ready: dict, skill: int, remaining: int):
    """Pop the most urgent eligible job with enough time left in this shift."""
    candidates = (
        bucket
        for (required, duration), bucket in ready.items()
        if bucket and duration <= remaining and (skill == required or skill == 3)
    )
    bucket = min(candidates, key=lambda h: h[0], default=None)
    return heappop(bucket) if bucket else None


def simulate(
    data: dict, shifts: list[int], strategy: str, needs_rework: Callable[[int], bool] | None = None
) -> dict:
    """Return a full trace. Reveal any rework only upon first completion."""
    if (
        strategy not in {"fifo", "edf", "slack"}
        or len(shifts) != len(data["staff"])
        or any(type(s) is not int or s not in (0, 1) for s in shifts)
        or any(type(k) is not int or k not in range(4) for k in data["staff"])
        or type(data["rework_delay"]) is not int
        or data["rework_delay"] < 0
    ):
        raise ValueError("Invalid staffing plan")
    if any(
        any(type(q.get(key)) is not int for key in ("id", "release", "due", "minutes", "skill"))
        or q["id"] < 0
        for q in data["jobs"]
    ):
        raise ValueError("Invalid job field")
    jobs = {q["id"]: q for q in data["jobs"]}
    if len(jobs) != len(data["jobs"]):
        raise ValueError("Repeated id")
    if any(
        q["minutes"] <= 0
        or q["release"] < 0
        or q["release"] >= HORIZON
        or q["due"] < q["release"]
        or q["skill"] not in range(3)
        for q in data["jobs"]
    ):
        raise ValueError("Invalid service request")
    # Events are never supplied to the dispatch function. These arrivals form an
    # exogenous input stream, indistinguishable from live arrivals to the policy.
    events = [(q["release"], "arrival", q["id"], 0, -1) for q in data["jobs"]]
    events.extend((SHIFT[s][0], "open", -1, 0, j) for j, s in enumerate(shifts))
    heapify(events)
    idle, completed, rework = set(), {}, set()
    ready = defaultdict(list)
    rows = []
    while events:
        now = events[0][0]
        if now > HORIZON:
            break
        while events and events[0][0] == now:
            _, kind, i, attempt, j = heappop(events)
            if kind == "open":
                idle.add(j)
            elif kind == "done":
                idle.add(j)
                if attempt == 0 and needs_rework is not None and needs_rework(i):
                    rework.add(i)
                    heappush(events, (now + data["rework_delay"], "arrival", i, 1, -1))
                else:
                    completed[i] = now
            else:
                q = jobs[i]
                skill = (q["skill"] + attempt) % 3
                duration = (q["minutes"] + 1) // 2 if attempt else q["minutes"]
                due = q["due"]
                rank = {"fifo": now, "edf": due, "slack": due - duration}[strategy]
                heappush(ready[(skill, duration)], (rank, now, i, attempt, duration))
        # Prefer specialists to avoid consuming a flexible employee unnecessarily.
        for j in sorted(idle, key=lambda j: (data["staff"][j] == 3, SHIFT[shifts[j]][1], j)):
            left = SHIFT[shifts[j]][1] - now
            if left <= 0:
                idle.remove(j)
                continue
            accepted = dispatch(ready, data["staff"][j], left)
            if accepted is None:
                continue
            _, release, i, attempt, duration = accepted
            idle.remove(j)
            end = now + duration
            rows.append(dict(id=i, attempt=attempt, staff=j, ready=release, start=now, end=end))
            heappush(events, (end, "done", i, attempt, j))
    return dict(
        rows=rows,
        queue=sorted(set(jobs) - set(completed)),
        rework=sorted(rework),
        on_time=sum(end <= jobs[i]["due"] for i, end in completed.items()),
    )
