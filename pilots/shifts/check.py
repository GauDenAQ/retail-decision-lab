"""Minute replay and independent optimality certificate for the two review decisions."""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from math import ceil, floor

from .world import EXPLANATION, N, NOTICE, UNIT, generate

LABELS = {"baseline", "reference", "threshold", "old_candidate", "staged", "delayed", "candidate"}


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def same(a, b, field):
    ensure(type(a) is type(b), field + " type")
    if type(b) is list:
        ensure(len(a) == len(b), field + " length")
        for j, x in enumerate(b):
            same(a[j], x, f"{field}[{j}]")
    elif type(b) is dict:
        ensure(a.keys() == b.keys(), field + " keys")
        for k, v in b.items():
            same(a[k], v, field + "." + k)
    else:
        ensure(a == b, field + " mismatch")


def proxy(prefix, early, x, y):
    """Calculate each endpoint backlog using cumulative net demand minus running low."""
    # Weight templates written in pairs of half-hours, separate from planning.py.
    if early:
        weights = [15] + [k for k in (11, 10, 8, 17, 19, 14, 6, 0, 0) for _ in range(2)]
    else:
        weights = [1, 3] + [k for k in (5, 7, 11, 10, 8, 17, 19, 14) for _ in range(2)] + [6]
    tail = weights[len(prefix) - 1:]
    den = 10 * sum(tail)
    scaled = [v * den for v in prefix] + [v * 10 * (750 - sum(prefix)) for v in tail]
    supply = [17]*2 + [17+x]*2 + [17+x+y]*4 + [68]*4 + [51]*2 + [51-x]*2 + [51-x-y]*4
    net = low = accum = 0
    for volume, staff in zip(scaled, supply, strict=True):
        net += volume - 9 * (den // 10) * staff
        low = min(low, net)
        accum += net - low
    return Fraction(accum + 8 * (net - low), 4 * den) + Fraction(5*x + 3*y, 10)


def certify(prefix, first, second=None):
    """Show that no alternative beats the declared action, including the tie rule."""
    early_count = prefix[0]
    if early_count < 23:
        ensure(first == 0 and second in (0, None), "false alarm below gate")
        return
    if second is None:
        choices = range(0, 25, 4)
        rows = [{x: min(proxy(prefix, early, x, y) for y in range(0, 25-x, 4))
                 for x in choices} for early in (True, False)]
        claimed = first
    else:
        choices = range(0, 25-first, 4)
        follow = prefix[1] + prefix[2]
        states = ([True] if follow >= 66 else [False] if follow < 30 else [True, False])
        rows = [{y: proxy(prefix, early, first, y) for y in choices} for early in states]
        claimed = second
    ensure(claimed in choices, "movement domain")
    for other in choices:
        for row in rows:
            ensure(row[other] >= 0, "negative proxy")
    gaps = {i: max(row[i] - min(row.values()) for row in rows) for i in choices}
    ensure(all((gaps[claimed], claimed) <= (gaps[i], i) for i in choices), "regret certificate")


def verify_plan(name, jobs, d, *, pair=None):
    ensure(type(d) is dict and set(d) == {"starts", "reviews", "actions", "queue", "rework"},
           "decision schema")
    observed = [sum(30*h <= q["release"] < 30*(h+1) for q in jobs) for h in range(3)]
    a, b, c = observed
    review = d["reviews"]
    ensure(type(review) is list and len(review) == 2, "reviews")
    x, y = (row["moved"] for row in review)
    ensure(all(type(n) is int and n in range(0, 25, 4) for n in (x, y)) and x+y <= 24,
           "consent limit")
    same(review, [dict(at=30, observed=[a], moved=x),
                  dict(at=90, observed=observed, moved=y)], "observations")
    if name == "candidate":
        certify([a], x)
        certify(observed, x, y)
    elif name == "grid":
        ensure(pair == (x, y), "grid witness")
    else:
        # Verified schedule table from the previous study over all counts 0..750.
        legacy = sum(weight * (a >= trigger)
                     for trigger, weight in [(20, 4), (21, 8), (24, 4), (42, 4), (43, 4)])
        burst = a > 22
        confirmed = burst and b+c > 59
        required = {
            "baseline": (0, 0), "reference": (legacy, 0), "old_candidate": (legacy, 0),
            "threshold": (24 * burst, 0), "staged": (12 * burst, 12 * confirmed),
            "delayed": (0, 24 * confirmed),
        }
        ensure(required[name] == (x, y), "wrong roster choice")
    starts = [0]*17 + [60]*x + [120]*y + [240]*(51-x-y)
    same(d["starts"], starts, "staff openings")
    return starts


def replay(name, data, flags, d, m, *, pair=None):
    jobs = {q["id"]: q for q in data["jobs"]}
    starts = verify_plan(name, data["jobs"], d, pair=pair)
    staff = data["staff"]
    ensure(staff == [3, 0, 1, 2]*17 and len(jobs) == N, "workforce or volume")
    windows = defaultdict(list)
    for j, start in enumerate(starts):
        pause = start + (150, 165, 180, 195)[(j % 16)//4]
        windows[start].append((j, pause))
        windows[pause+15].append((j, start+360))
    calendar, ends = defaultdict(list), defaultdict(list)
    for i, q in jobs.items():
        calendar[q["release"]].append(i)
    active, waiting, wait, closed, redo = {}, {}, {}, {}, set()
    actions = d["actions"]
    ensure(type(actions) is list and len(actions) <= 2*N, "actions")
    index = busy = repeat_minutes = repeats_done = 0

    def rank(i):
        ready, duration, _ = waiting[i]
        due = jobs[i]["due"]
        if name != "old_candidate":
            return due, ready, i
        if wait[i] >= 90:
            return -1, -wait[i], due, ready, i
        if due - duration < t:
            return 1, -wait[i], due, ready, i
        return 0, due, duration, ready, i

    for t in range(601):
        for j, stop in windows[t]:
            active[j] = stop
        for i, j, stop in ends[t]:
            active[j] = stop
            if i not in redo and flags[i]:
                redo.add(i)
                calendar[t+12].append(i)
            else:
                closed[i] = t
        for i in calendar[t]:
            wait.setdefault(i, 0)
            minutes, k = jobs[i]["minutes"], jobs[i]["skill"]
            if i in redo:
                minutes, k = ceil(minutes/2), [1, 2, 0][k]
            waiting[i] = (t, minutes, k)
        if waiting and (calendar[t] or ends[t] or windows[t]):
            ranked = sorted(waiting, key=rank)
            for j in sorted(active, key=lambda j: (staff[j] == 3, starts[j], j)):
                if not ranked:
                    break
                if active[j] <= t:
                    continue
                for pos, i in enumerate(ranked):
                    _, length, k = waiting[i]
                    if staff[j] not in (3, k) or t + length > active[j]:
                        continue
                    ensure(index < len(actions), f"missing at {t}")
                    same(actions[index], [t, j, i], f"action {index}")
                    index += 1
                    ends[t+length].append((i, j, active.pop(j)))
                    del waiting[i]
                    ranked.pop(pos)
                    busy += length
                    if i in redo:
                        repeats_done += 1
                        repeat_minutes += length
                    break
        if t < 600:
            for i in waiting:
                wait[i] += 1
    ensure(index == len(actions), "extra service")
    pending = jobs.keys() - closed.keys()
    same(d["queue"], sorted(pending), "pending")
    same(d["rework"], sorted(redo), "rework flags")
    timely = sum(jobs[i]["due"] >= t for i, t in closed.items())
    late = len(closed) - timely
    ensure(len(wait) == N == timely + late + len(pending), "balance")
    overdue = len(redo & pending)
    ensure(overdue + repeats_done == len(redo), "rework balance")
    w = sorted(wait.values())
    h = (N-1)*.95
    pct = round(w[floor(h)] + (h-floor(h))*(w[ceil(h)]-w[floor(h)]), 2)
    tail = sum(v >= 121 for v in w)
    x, y = starts.count(60), starts.count(120)
    # Independent decomposition in exact fractions of one score unit.
    reserve = Fraction(12, 5) if name != "baseline" else Fraction(0)
    transfer = Fraction(x, 2) + Fraction(3*y, 10)
    delay = Fraction(tail, 2)
    unfinished = Fraction(len(pending), 4)
    retry = Fraction(repeat_minutes, 100) + Fraction(overdue, 2)
    loss = reserve + transfer + delay + unfinished + retry
    expected = dict(score=float(timely - loss), violations=0, status="FEASIBLE",
                    on_time=timely, sla_pct=round(100 * timely / N, 6),
                    late_completed=late, backlog=len(pending), long_wait_count=tail,
                    p95_wait_min=pct, max_wait_min=w[-1], repeat_required=len(redo),
                    repeat_done=repeats_done, repeat_pending=overdue, repeat_min=repeat_minutes,
                    moved_60=x, moved_120=y, moved_staff=x+y,
                    option_cost=float(reserve), move_cost=float(transfer), wait_cost=float(delay),
                    backlog_cost=float(unfinished), repeat_cost=float(retry), total_cost=float(loss),
                    paid_min=24480, break_min=1020, service_min=busy,
                    utilization_pct=round(100 * busy / 23460, 6))
    same(m, expected, "metrics")


def audit(record: dict) -> list[str]:
    invalid = (ValueError, TypeError, KeyError, IndexError, ArithmeticError, AttributeError)
    errors = []
    try:
        ensure(type(record) is dict and set(record) == {
            "methods", "decisions", "explanation", "seed", "scenario", "n", "unit",
            "input_hash", "world_hash", "disclaimer"}, "record keys")
        data, flags, prior, signature = generate(record["seed"], record["scenario"])
        for key, value in (("n", N), ("input_hash", signature), ("world_hash", prior),
                           ("unit", UNIT), ("disclaimer", NOTICE), ("explanation", EXPLANATION)):
            same(record[key], value, key)
        for table in ("methods", "decisions"):
            ensure(type(record[table]) is dict and set(record[table]) == LABELS, table + " keys")
        for name in sorted(LABELS):
            try:
                replay(name, data, flags, record["decisions"][name], record["methods"][name])
            except invalid as exc:
                errors.append(f"{name}: {exc}")
    except invalid as exc:
        errors.append(f"record: {exc}")
    return errors
