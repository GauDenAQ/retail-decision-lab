"""Minute-replay reference for P09 synthetic traces. No production scheduler imports."""

from __future__ import annotations

from collections import defaultdict
from math import ceil


def dispatch(data: dict, shifts: list, rule: str, needs: set) -> dict:
    if rule not in {"slack", "fifo", "edf"}:
        raise ValueError("invalid rule")
    people = data["staff"]
    open_at = [240 * shift for shift in shifts]
    available = open_at.copy()
    ends = [start + 360 for start in open_at]
    # A worker with a narrow skill has priority, then earlier shift, then lower employee id.
    order = sorted(range(len(people)), key=lambda j: (people[j] == 3, ends[j], j))
    jobs = {row["id"]: row for row in data["jobs"]}
    arrivals = defaultdict(list)
    for i, job in jobs.items():
        arrivals[job["release"]].append((i, 0))
    completions = defaultdict(list)
    waiting = {}
    scheduled = []
    done = {}
    repeat = []
    for t in range(601):
        for i, step in completions.pop(t, []):
            if step == 0 and i in needs:
                # The outcome is read at the first completion, even if the repeat starts later.
                repeat.append(i)
                arrivals[t + data["rework_delay"]].append((i, 1))
            else:
                done[i] = t
        for i, step in arrivals.pop(t, []):
            job = jobs[i]
            skill = (job["skill"] + step) % 3
            duration = ceil(job["minutes"] / 2) if step else job["minutes"]
            score = t if rule == "fifo" else job["due"] - (duration if rule == "slack" else 0)
            waiting[i] = ((score, t, i), skill, step, duration)
        for j in order:
            if not available[j] <= t < ends[j]:
                continue
            options = [
                entry
                for entry in waiting.values()
                if people[j] in (3, entry[1]) and t + entry[3] <= ends[j]
            ]
            if not options:
                continue
            (_, release, i), _, step, duration = min(options)
            del waiting[i]
            available[j] = t + duration
            completions[t + duration].append((i, step))
            scheduled.append(
                dict(id=i, staff=j, attempt=step, start=t, end=t + duration, ready=release)
            )
    return dict(
        rows=scheduled,
        queue=sorted(set(jobs) - set(done)),
        rework=sorted(repeat),
        on_time=sum(at <= jobs[i]["due"] for i, at in done.items()),
    )
