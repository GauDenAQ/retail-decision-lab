"""RDL-54. Independent event replay and KPI arithmetic on in-memory synthetic records."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from heapq import heapify, heappop, heappush
from math import exp, log
from fractions import Fraction

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
POLICIES = ("baseline", "reference", "adaptive_edf", "candidate")
ORIGIN = datetime(2026, 9, 30, 13, tzinfo=timezone.utc)


def minutes(text):
    if text is None:
        return None
    assert text.endswith(("Z", "+07:00"))
    dt = datetime.strptime(text, "%Y-%m-%dT%H:%M:00%z")
    diff = dt - ORIGIN
    return diff.days * 1440 + diff.seconds // 60


def normalize(batch):
    assert minutes(batch["opened"]) == 0 and minutes(batch["closed"]) == 600
    def rows(table, times):
        return [dict(row, **{k: minutes(row[k]) for k in times}) for row in batch[table]]
    jobs = rows("jobs", ("release", "due"))
    staff = rows("staff", ("start", "end", "pause", "resume"))
    ledger = rows("visits", ("ready", "start", "end"))
    assert sorted(q["id"] for q in jobs) == list(range(750))
    assert len({(v["id"], v["attempt"]) for v in ledger}) == len(ledger)
    return jobs, staff, ledger


def supply(jobs, staff):
    """Intersect intervals algebraically rather than counting occupied minutes."""
    def overlap(start, end, a, b):
        return max(0, min(end, b) - max(start, a)) if start is not None else 0
    def duration(p, left, right):
        return (overlap(p["start"], p["end"], left, right)
                - overlap(p["pause"], p["resume"], left, right))

    hourly, subsets = [], []
    for hour in range(10):
        a, b = hour*60, hour*60+60
        arrived = sum(q["minutes"] for q in jobs if a <= q["release"] < b)
        available = sum(duration(p, a, b) for p in staff)
        hourly.append(dict(hour=hour, demand_min=arrived, capacity_min=available,
                           excess_min=max(0, arrived-available)))
    for group in ([0], [1], [0, 1], [2], [0, 2], [1, 2], [0, 1, 2]):
        need = sum(q["minutes"] for q in jobs if q["skill"] in group)
        have = sum(duration(p, 0, 600) for p in staff if p["skill"] == 3 or p["skill"] in group)
        subsets.append(dict(skills=group, demand_min=need, capacity_min=have,
                            deficit_min=max(0, need-have)))
    return dict(subsets=subsets, hourly=hourly, peak_hours=sum(h["excess_min"] > 0 for h in hourly),
                insufficient=any(s["demand_min"] > s["capacity_min"] for s in subsets))


def moved_staff(history, count):
    """Posterior mixture and cumulative work minus cumulative service with reflection."""
    forecast = list(map(sum, zip(*history)))
    unit = sum(forecast)/750
    weights, paths = [], []
    for h, prior in enumerate((55, 20, 15, 10)):
        mean = sum(forecast[:h+1]) / (2*unit)
        weights.append(log(prior) + (count*log(mean)-mean)/2)
        paths.append([(count+mean)*unit, *forecast[h+1:], *[0]*h])
    weights = [exp(v-max(weights)) for v in weights]

    def loss(n):
        starts = [0]*17 + [1]*n + [4]*(51-n)
        cap = [sum(a <= h < a+6 for a in starts) * 55.2 for h in range(10)]
        costs = []
        for profile in paths:
            net, bottom, area = 0., 0., 0.
            for demand, amount in zip(profile, cap):
                net += demand - amount
                bottom = min(bottom, net)
                area += net-bottom
            costs.append(area + 4*(net-bottom))
        avg = sum(w*x for w, x in zip(weights, costs))/sum(weights)
        return round((9*avg+max(costs))/10 + 15*n, 6)
    return min(range(0, 25, 4), key=loss)


def schedule(jobs, skills, history, flags, calendar, method):
    """Event queue. Visits become observable at arrival or at completion of their parent."""
    assert method in POLICIES
    if method == "baseline":
        # The alternating pattern repeats every eight employees.
        starts = [(240, 0, 240, 0, 0, 240, 0, 240)[i % 8] for i in range(len(skills))]
    else:
        count = sum(q["release"] < 30 for q in jobs)
        n = 0 if method == "reference" else moved_staff(history, count)
        starts = [0]*17 + [60]*n + [240]*(51-n)
    persons, slots = [], []
    times = {q["release"] for q in jobs}
    for j, s in enumerate(starts):
        pause = s+150+(j % 16 // 4)*15 if calendar == "night" else None
        resume = None if pause is None else pause+15
        persons.append(dict(id=j, skill=skills[j], start=s, end=s+360, pause=pause, resume=resume))
        segments = [(s, s+360)] if pause is None else [(s, pause), (resume, s+360)]
        for a, b in segments:
            slots.append((skills[j] == 3, s, j, a, b))
            times.add(a)
    slots.sort()
    queue = list(times)
    heapify(queue)
    book = {q["id"]: q for q in jobs}
    released, finished = defaultdict(list), defaultdict(list)
    waiting, free_after, ledger, actions = {}, defaultdict(int), {}, []

    def publish(i, step, ready):
        released[ready].append((i, step))
        ledger[i, step] = dict(id=i, attempt=step, ready=ready, worker=None, start=None,
                              end=None, returned=None)

    def wake(t):
        if t <= 600 and t not in times:
            times.add(t)
            heappush(queue, t)

    for i, q in book.items():
        publish(i, 0, q["release"])
    while queue:
        t = heappop(queue)
        for i, step in finished[t]:
            returned = bool(step == 0 and flags[i])
            ledger[i, step]["returned"] = returned
            if returned:
                publish(i, 1, t+12)
                wake(t+12)
        for key in released[t]:
            i, step = key
            q = book[i]
            duration = q["minutes"] if step == 0 else (q["minutes"]+1)//2
            previous = 0 if step == 0 else ledger[i, 0]["start"]-q["release"]
            waiting[key] = (q["due"], t, i, duration, (q["skill"]+step) % 3, previous)

        def rank(key):
            due, ready, i, duration, _, previous = waiting[key]
            if method != "candidate":
                return due, ready, i
            age = t-ready+previous
            if age < 90 and due-t >= duration:
                return 1, due, duration, ready, i
            return (0 if age >= 90 else 2), -age, due, ready, i

        for _, _, j, a, b in slots:
            if not waiting:
                break
            if not a <= t < b or free_after[j] > t:
                continue
            can_do = (k for k, v in waiting.items()
                      if v[3] <= b-t and skills[j] in (3, v[4]))
            key = min(can_do, key=rank, default=None)
            if key is None:
                continue
            end = t+waiting.pop(key)[3]
            ledger[key].update(worker=j, start=t, end=end)
            actions.append([t, j, key[0]])
            free_after[j] = end
            finished[end].append(key)
            wake(end)
    return persons, [ledger[key] for key in sorted(ledger)], actions


def percent(n, d):
    return round(float(Fraction(100*n, d)), 6) if d else None


def score(jobs, ledger):
    """Use case-id sets, occupancy by minute and a discrete wait histogram."""
    book = {q["id"]: q for q in jobs}
    assert len(book) == len(jobs) == 750
    first, retry = {}, {}
    wait = dict.fromkeys(book, 0)
    service = [0, 0]
    for v in ledger:
        i, step = v["id"], v["attempt"]
        assert type(step) is int and step in (0, 1) and i in book
        table = (first, retry)[step]
        assert i not in table
        table[i] = v
        start, end = v["start"], v["end"]
        if start is None:
            assert v["worker"] is end is v["returned"] is None
        else:
            assert v["ready"] <= start < end <= 600
            service[step] += len(range(start, end))
        wait[i] += len(range(v["ready"], 600 if start is None else start))
    assert set(first) == set(book)
    assert set(retry) == {i for i in first if first[i]["returned"] is True}
    for i, q in book.items():
        assert first[i]["ready"] == q["release"]
        if i in retry:
            assert retry[i]["ready"] == first[i]["end"]+12
    complete = {i: v["end"] for i, v in {**first, **retry}.items() if v["end"] is not None}
    slack = {i: book[i]["due"]-end for i, end in complete.items()}
    exact = {i for i in complete if slack[i] == 0}
    late = {i for i in complete if slack[i] < 0}
    timely = len(complete)-len(late)
    strict = timely-len(exact)
    paused = timely+sum(slack[i] >= -12 for i in late.intersection(retry))
    initial = sum(v["end"] is not None and v["end"] <= book[i]["due"] for i, v in first.items())
    histogram = [0]*601
    for minutes_waiting in wait.values():
        histogram[minutes_waiting] += 1

    def order(k):
        for x, freq in enumerate(histogram):
            if k < freq:
                return x
            k -= freq
        raise AssertionError("invalid rank")

    # Position 19/20 of 749 = 711 + 11/20 in zero-based indices.
    p95 = (9*order(711)+11*order(712))/20
    return dict(n=750, on_time=timely, on_time_pct=percent(timely, 750),
                late_completed=len(late), backlog=len(book.keys()-complete.keys()),
                strict=strict, strict_pct=percent(strict, 750), paused=paused,
                paused_pct=percent(paused, 750), first_only=initial,
                first_only_pct=percent(initial, 750), completed_only_pct=percent(timely, len(complete)),
                completed_denominator=len(complete), repeat_required=len(retry),
                repeat_done=len(retry.keys() & complete.keys()),
                repeat_pending=len(retry.keys()-complete.keys()), repeat_min=service[1],
                service_min=sum(service), p95_wait_min=p95, max_wait_min=order(749),
                long_wait_count=sum(histogram[121:]), wait_min=sum(k*n for k, n in enumerate(histogram)))

