"""Heap clock. Policies see only already released tasks and aggregate prefix counts."""

from __future__ import annotations

from heapq import heapify, heappop, heappush

from studies.queueing.policy import Task, priority

from .planning import review


def pause(j: int, start: int) -> int:
    return start + 150 + 15 * ((j // 4) % 4)


def remaining(now, start, j):
    at = pause(j, start)
    if now < at:
        return at - now
    if now < at + 15:
        return 0
    return start + 360 - now


def simulate(data: dict, reveal, name: str, *, frozen: tuple | None = None):
    """Evaluate an online method or a fixed, non-adaptive calendar for diagnostics."""
    staff = data["staff"]
    jobs = {q["id"]: q for q in data["jobs"]}
    if staff != [3, 0, 1, 2] * 17 or len(jobs) != len(data["jobs"]) or len(jobs) > 750:
        raise ValueError("Invalid or duplicate inputs")
    if data["rework_delay"] != 12 or "history" not in data:
        raise ValueError("Unexpected world configuration")
    if any(any(type(q.get(k)) is not int for k in ("id", "release", "due", "skill", "minutes"))
           or not 0 <= q["release"] < 600 or not q["release"] <= q["due"] <= 600
           or q["minutes"] <= 0 or q["skill"] not in range(3) for q in data["jobs"]):
        raise ValueError("Invalid service data")
    if frozen is not None and (name != "grid" or len(frozen) != 2
                               or any(type(x) is not int or x not in range(0, 25, 4) for x in frozen)
                               or sum(frozen) > 24):
        raise ValueError("Invalid diagnostic plan")
    starts = [0] * 17 + [240] * 51
    # (minute, kind, worker, case, attempt). Reviews precede same-minute arrivals.
    events = [(q["release"], 3, -1, i, 0) for i, q in jobs.items()]
    events.extend((s, 1, j, -1, 0) for j, s in enumerate(starts))
    events.extend([(30, 0, -1, -1, 0), (90, 0, -1, -1, 0)])
    heapify(events)
    decisions, actions, counts = [], [], [0, 0, 0]
    idle, redo = set(), set()
    ready, waits, closed = [], {}, {}
    service = rework_minutes = reworked = 0
    rule = "rescue" if name == "old_candidate" else "edf"
    while events and events[0][0] <= 600:
        now = events[0][0]
        while events and events[0][0] == now:
            _, kind, worker, i, step = heappop(events)
            if kind == 0:
                prefix = tuple(counts[:1 if now == 30 else 3])
                prior = decisions[0]["moved"] if decisions else None
                move = (review(name, prefix, data["history"], prior)
                        if frozen is None else frozen[len(decisions)])
                left = 17 + (prior or 0)
                if move not in range(0, 25, 4) or left + move > 41:
                    raise ValueError("Unauthorized move")
                for j in range(left, left + move):
                    starts[j] = now + 30
                    heappush(events, (now + 30, 1, j, -1, 0))
                decisions.append(dict(at=now, observed=list(prefix), moved=move))
            elif kind == 1:
                if starts[worker] == now:  # discard superseded openings
                    idle.add(worker)
                    heappush(events, (pause(worker, now) + 15, 2, worker, -1, 0))
            elif kind == 2:
                idle.add(worker)
            elif kind == 3:
                q = jobs[i]
                duration = q["minutes"]
                if step:
                    duration = (duration + 1) // 2
                else:
                    waits[i] = 0
                    if now < 90:
                        counts[now // 30] += 1
                ready.append(Task(i, now, (q["skill"] + step) % 3, duration,
                                  q["due"], waits[i], step))
            else:
                idle.add(worker)
                if not step and reveal(i):
                    redo.add(i)
                    heappush(events, (now + 12, 3, -1, i, 1))
                else:
                    closed[i] = now
        if not ready:
            continue
        # No active interval grows while time advances. A break-end event wakes staff.
        ready.sort(key=lambda q: priority(q, now, rule, 90))
        for j in sorted(idle, key=lambda k: (staff[k] == 3, starts[k], k)):
            if not ready:
                break
            left = remaining(now, starts[j], j)
            if left <= 0:
                idle.remove(j)
                continue
            for k, q in enumerate(ready):
                if staff[j] not in (3, q.skill) or q.minutes > left:
                    continue
                ready.pop(k)
                idle.remove(j)
                actions.append([now, j, q.case])
                waits[q.case] += now - q.ready
                service += q.minutes
                rework_minutes += q.minutes * q.attempt
                reworked += q.attempt
                heappush(events, (now + q.minutes, 4, j, q.case, q.attempt))
                break
    for q in ready:
        waits[q.case] += 600 - q.ready
    queue = sorted(jobs.keys() - closed.keys())
    ok = sum(t <= jobs[i]["due"] for i, t in closed.items())
    tail = sum(t > 120 for t in waits.values())
    x, y = [r["moved"] for r in decisions]
    waiting_redo = len(redo) - reworked
    # Hundredths of an on-time equivalent. Explicitly price both option and exercise.
    option = 0 if name == "baseline" else 240
    move = 50 * x + 30 * y
    cost_wait = 50 * tail
    cost_left = 25 * len(queue)
    cost_redo = rework_minutes + 50 * waiting_redo
    total_cost = option + move + cost_wait + cost_left + cost_redo
    samples = sorted(waits.values()) or [0]
    lo, rem = divmod((len(samples) - 1) * 95, 100)
    upper = min(len(samples) - 1, lo + 1)
    p95 = ((100 - rem) * samples[lo] + rem * samples[upper]) / 100
    actions_out = dict(starts=starts, reviews=decisions, actions=actions,
                       queue=queue, rework=sorted(redo))
    metrics = dict(
        score=(100 * ok - total_cost) / 100, violations=0, status="FEASIBLE",
        on_time=ok, sla_pct=round(100 * ok / max(1, len(jobs)), 6),
        late_completed=len(closed) - ok, backlog=len(queue),
        long_wait_count=tail, p95_wait_min=p95, max_wait_min=max(samples),
        repeat_required=len(redo), repeat_done=reworked, repeat_pending=waiting_redo,
        repeat_min=rework_minutes, moved_60=x, moved_120=y, moved_staff=x + y,
        option_cost=option / 100, move_cost=move / 100, wait_cost=cost_wait / 100,
        backlog_cost=cost_left / 100, repeat_cost=cost_redo / 100, total_cost=total_cost / 100,
        paid_min=68 * 360, break_min=68 * 15, service_min=service,
        utilization_pct=round(100 * service / (68 * 345), 6),
    )
    return actions_out, metrics
