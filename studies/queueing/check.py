"""Validate plain JSON by a minute calendar. No policy, event engine or scoring imports."""

from __future__ import annotations

import math
from collections import defaultdict

from .inputs import EXPLANATION, N, NOTICE, UNIT, day

NAMES = {"fifo", "baseline", "reference", "p09", "trigger", "adaptive_edf",
         "static_guard", "unguarded", "candidate"}


def require(ok: bool, msg: str) -> None:
    if not ok:
        raise ValueError(msg)


def match(actual, expected, field: str) -> None:
    """Strict JSON shape. In particular True is not a worker ID or valid count."""
    require(type(actual) is type(expected), field + " type")
    if isinstance(expected, list):
        require(len(actual) == len(expected), field + " length")
        for i, v in enumerate(expected):
            match(actual[i], v, f"{field}[{i}]")
    elif isinstance(expected, dict):
        require(actual.keys() == expected.keys(), field + " keys")
        for k, v in expected.items():
            match(actual[k], v, field + "." + k)
    else:
        require(actual == expected, field + " mismatch")


def certificate(seen: int, review: dict) -> None:
    """Verify all seven losses via suffix sums instead of the fluid recursion."""
    percentages = [3, 5, 7, 11, 10, 8, 17, 19, 14, 6]
    means = [11.25, 30, 56.25, 97.5]
    # Full Poisson log mass, including the common factorial term.
    logs = [math.log(p) + (seen * math.log(m) - m - math.lgamma(seen + 1)) / 2
            for p, m in zip([55, 20, 15, 10], means)]
    rel = [math.exp(x - max(logs)) for x in logs]
    weights = [v / math.fsum(rel) for v in rel]
    match(review["seen"], seen, "seen")
    match(review["weights"], [round(v, 9) for v in weights], "weights")
    losses = review["loss"]
    require(type(losses) is list and len(losses) == 7, "loss vector")
    for b in range(7):
        changes = 4 * b
        capacities = [17] + [17 + changes] * 3 + [68, 68, 51] + [51 - changes] * 3
        costs = []
        for h in range(4):
            forecast = [29.376 * (seen + means[h])]
            forecast += [220.32 * x for x in percentages[h + 1:]] + [0] * h
            deviations = [x - 55.2 * y for x, y in zip(forecast, capacities)]
            pending = [max(sum(deviations[a:t]) for a in range(t + 1)) for t in range(1, 11)]
            costs.append(sum(pending) + 4 * pending[-1])
        value = sum(x * v * .9 for x, v in zip(costs, weights)) + .1 * max(costs) + 60 * b
        match(losses[b], round(value, 6), f"loss[{b}]")
    moved = review["moved"]
    require(type(moved) is int and moved in range(0, 25, 4), "block size")
    require(all((losses[moved // 4], moved) <= (x, j * 4)
                for j, x in enumerate(losses)), "suboptimal shift change")


def roster(name: str, decision: dict, data: dict) -> list[int]:
    require(set(decision) == {"starts", "review", "actions", "queue", "rework", "hourly"},
            "decision keys")
    staff = data["staff"]
    require(staff == [3, 0, 1, 2] * 17, "staff")
    review = decision["review"]
    seen = sum(q["release"] < 30 for q in data["jobs"])
    if name in {"candidate", "unguarded", "adaptive_edf", "guard60", "guard120"}:
        require(set(review) == {"seen", "moved", "weights", "loss"}, "review keys")
        certificate(seen, review)
        moved = review["moved"]
    elif name in {"trigger", "threshold24", "threshold24_guard"}:
        moved = (20 if name == "trigger" else 24) if seen > 22 else 0
        match(review, dict(seen=seen, moved=moved), "trigger")
    else:
        match(review, {}, "no recourse")
        moved = 0
    if name in ("baseline", "fifo"):
        plan = [240 * ((j // 4 + k) % 2) for j, k in enumerate(staff)]
    else:
        plan = [0 if j < 17 else (60 if j < 17 + moved else 240) for j in range(len(staff))]
    match(decision["starts"], plan, "shifts")
    return plan


def percentile(samples: dict, percent: int) -> float:
    x = sorted(samples.values())
    if not x:
        return 0.0
    a, rem = divmod(percent * (len(x) - 1), 100)
    return ((100 - rem) * x[a] + rem * x[min(a + 1, len(x) - 1)]) / 100


def replay(name: str, data: dict, repeat: tuple, decision: dict, metrics: dict,
           *, ledger: list | None = None) -> None:
    """Consume actions, detecting even a skipped assignment or an illegal tie break."""
    starts = roster(name, decision, data)
    staff = data["staff"]
    order = sorted(range(len(staff)), key=lambda j: (staff[j] == 3, starts[j], j))
    available = starts.copy()
    guard = {"candidate": 90, "static_guard": 90, "guard60": 60, "guard120": 120,
             "threshold24_guard": 90}.get(name)
    arrivals, completions = defaultdict(list), defaultdict(list)
    jobs = {q["id"]: q for q in data["jobs"]}
    for i, q in jobs.items():
        arrivals[q["release"]].append(i)
    waiting, wait, closed, redo = {}, {}, {}, set()
    actions = decision["actions"]
    require(type(actions) is list and len(actions) <= 2 * N, "action schema")
    pos = used = done_again = timely = 0
    hourly = []

    def key(i: int):
        ready, _, duration = waiting[i]
        due = jobs[i]["due"]
        if name == "fifo":
            return ready, i
        if name == "p09":
            return due - duration, ready, i
        if name in ("baseline", "reference", "adaptive_edf", "trigger", "threshold24"):
            return due, ready, i
        if guard is not None and wait[i] >= guard:
            return -1, -wait[i], due, ready, i
        if due - duration < t:
            return 1, -wait[i], due, ready, i
        return 0, due, duration, ready, i

    for t in range(601):
        first = pos
        for i in completions[t]:
            if i not in redo and repeat[i]:
                redo.add(i)
                arrivals[t + 12].append(i)
            else:
                closed[i] = t
                timely += int(t <= jobs[i]["due"])
        for i in arrivals[t]:
            wait.setdefault(i, 0)
            k, length = jobs[i]["skill"], jobs[i]["minutes"]
            if i in redo:
                k, length = [1, 2, 0][k], math.ceil(length / 2)
            waiting[i] = t, k, length
        if waiting and (arrivals[t] or completions[t] or t in (0, 60, 240)):
            ranked = sorted(waiting, key=key)
            for j in order:
                if not ranked:
                    break
                if available[j] > t or starts[j] + 360 <= t:
                    continue
                for index, i in enumerate(ranked):
                    _, k, minutes = waiting[i]
                    finish = t + minutes
                    if staff[j] not in (3, k) or finish > starts[j] + 360:
                        continue
                    require(pos < len(actions), f"missing action at {t}")
                    match(actions[pos], [t, j, i], f"action[{pos}] at {t}")
                    pos += 1
                    available[j] = finish
                    completions[finish].append(i)
                    ranked.pop(index)
                    del waiting[i]
                    done_again += int(i in redo)
                    used += minutes
                    break
        if t and t % 60 == 0:
            hourly.append([t, len(wait), len(wait) - len(closed), len(waiting),
                           len(closed) - timely, timely, percentile(wait, 95)])
        if ledger is not None:
            ledger.append(dict(minute=t, arrived=len(wait), open_count=len(wait) - len(closed),
                               waiting=len(waiting), late_completed=len(closed) - timely,
                               on_time=timely, p95_wait_min=percentile(wait, 95),
                               actions=actions[first:pos], review=decision["review"] if t == 30 else {}))
        if t < 600:
            for i in waiting:
                wait[i] += 1

    require(pos == len(actions), "extra action")
    match(decision["hourly"], hourly, "hourly")
    pending = sorted(jobs.keys() - closed.keys())
    match(decision["queue"], pending, "queue")
    match(decision["rework"], sorted(redo), "rework")
    ok = {i for i in closed if closed[i] <= jobs[i]["due"]}
    late = closed.keys() - ok
    require(len(ok) + len(late) + len(pending) == len(wait) == N and len(ok) == timely,
            "case balance")
    long_set = {i for i, q in jobs.items() if q["minutes"] > 30}
    paid = 68 * 360
    expected = dict(
        status="FEASIBLE", score=float(len(ok)), violations=0,
        on_time=len(ok), on_time_pct=round(len(ok) * 100 / N, 6),
        late_completed=len(late), backlog=len(pending),
        p50_wait_min=percentile(wait, 50), p95_wait_min=percentile(wait, 95),
        max_wait_min=max(wait.values()), long_wait_count=sum(w >= 121 for w in wait.values()),
        excess_wait_min=sum(w - 120 for w in wait.values() if w > 120),
        long_jobs=len(long_set), long_jobs_on_time=len(ok & long_set),
        long_jobs_on_time_pct=round(100 * len(ok & long_set) / max(1, len(long_set)), 6),
        repeat_required=len(redo), repeat_done=done_again, moved_staff=starts.count(60),
        service_min=used, paid_min=paid, utilization_pct=round(100 * used / paid, 6),
        on_time_per_100h=round(6000 * len(ok) / paid, 6),
    )
    match(metrics, expected, "metrics")


def audit(record: dict) -> list[str]:
    """Return errors rather than accepting missing, extra or non-finite JSON fields."""
    errors = []
    invalid = (ValueError, KeyError, TypeError, IndexError, OverflowError, AttributeError)
    try:
        require(type(record) is dict and set(record) == {
            "methods", "unit", "scenario", "seed", "decisions", "input_hash", "n",
            "explanation", "disclaimer",
        }, "record keys")
        data, repeat, digest = day(record["seed"], record["scenario"])
        for field, expected in (("unit", UNIT), ("n", N), ("disclaimer", NOTICE),
                                ("explanation", EXPLANATION), ("input_hash", digest)):
            match(record[field], expected, field)
        for field in ("methods", "decisions"):
            require(type(record[field]) is dict and set(record[field]) == NAMES, field + " keys")
        for name in sorted(NAMES):
            try:
                replay(name, data, repeat, record["decisions"][name], record["methods"][name])
            except invalid as exc:
                errors.append(f"{name}: {exc}")
    except invalid as exc:
        errors.append(f"record: {exc}")
    return errors
