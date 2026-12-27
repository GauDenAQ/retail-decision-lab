"""Replay after planning. Never consume a hidden duration when deciding to start."""

from .plan import Board, require

FIELDS = ("id region skill minutes due value owner booked appointment appointment_end phase "
          "scheduled start_planned end_planned worker start end reason outcome wait "
          "gross late_fee owner_fee change_fee queue_fee net").split()


def quantile(values, pct):
    if not values:
        return 0.0
    ranked = sorted(values)
    k, r = divmod((len(ranked) - 1) * pct, 100)
    return (ranked[k] * (100 - r) + ranked[min(k + 1, len(values) - 1)] * r) / 100


def simulate(b: Board, dec, durations):
    p = b.p
    require(len(durations) == b.n, "Missing durations")
    horizon = p["horizon"]
    booked = {}
    for j, r in enumerate(p["prior"]):
        clock = 0
        for i in r:
            finish = clock + b.jobs[i]["minutes"]
            booked[i] = j, clock, finish
            clock = finish
    phase, scheduled, actual = {}, {}, {}
    can_start = [p["cut"]] * b.m

    def complete(i, start, estimate):
        # Called only after the observation or a successful admission check.
        duration = durations[i]
        require(type(duration) is int and duration - estimate in (-5, 0, 5),
                "Duration outside declared support")
        return start + duration

    for i, j, start, known_end in p["locked"]:
        finish = complete(i, start, b.jobs[i]["minutes"])
        actual[i] = j, start, finish
        if known_end is None:
            require(finish > p["cut"], "Unfinished prefix ended too soon")
            phase[i] = "active"
            scheduled[i] = j, start, b.ready[j]
            can_start[j] = finish
        else:
            require(finish == known_end, "Completed job changed")
            phase[i] = "done"
            scheduled[i] = j, start, known_end
    for j, r in enumerate(dec["routes"]):
        plan = b.ready[j]
        clock = can_start[j]
        for i in r:
            scheduled[i] = j, plan, plan + b.period[i]
            plan += b.period[i]
            if clock + b.period[i] + 5 <= horizon:
                finish = complete(i, clock, b.period[i])
                actual[i] = j, clock, finish
                clock = finish
    items, loads = [], [0] * b.m
    empty = (None, None, None)
    for i, q in enumerate(b.jobs):
        old, app, until = booked.get(i, empty)
        new, plan, target = scheduled.get(i, empty)
        worker, start, end = actual.get(i, empty)
        base = phase.get(i, "pending")
        done = worker is not None
        if base != "pending":
            why = base
        elif new is None:
            why = ("no_skill" if not b.matches[i] else "no_room"
                   if not any((i, j) in b.gain for j in b.matches[i]) else "deferred")
        elif not done:
            why = "guard"
        elif old is None:
            why = "new"
        elif old == worker:
            why = "kept"
        else:
            why = "absence" if old in p["absent"] else "transfer"
        if done:
            loads[worker] += end - start
            require(end <= horizon, "Shift overrun")
        outcome = "queued" if not done else ("late" if end > q["due"] else "on_time")
        gross = q["value"] if done else 0
        late_fee = b.loss[i] if outcome == "late" else 0
        owner_fee = q["switch"] if done and q["previous"] not in (None, worker) else 0
        change_fee = p["change_fee"] if old is not None and old != worker else 0
        queue_fee = 0 if done else p["queue_fee"]
        items.append(dict(id=i, region=q["region"], skill=q["skill"], minutes=q["minutes"],
                          due=q["due"], value=q["value"], owner=q["previous"],
                          booked=old, appointment=app, appointment_end=until, phase=base,
                          scheduled=new, start_planned=plan, end_planned=target,
                          worker=worker, start=start, end=end, reason=why, outcome=outcome,
                          wait=start if done else horizon, gross=gross, late_fee=late_fee,
                          owner_fee=owner_fee, change_fee=change_fee, queue_fee=queue_fee,
                          net=gross - late_fee - owner_fee - change_fee - queue_fee))
    owners = [(q["booked"], q["worker"]) for q in items]
    waits = [q["wait"] for q in items]
    fees = {f: sum(q[f] for q in items) for f in
            ("gross", "late_fee", "owner_fee", "change_fee", "queue_fee")}
    return dict(score=sum(q["net"] for q in items), **fees,
                on_time=sum(q["outcome"] == "on_time" for q in items),
                late=sum(q["outcome"] == "late" for q in items),
                queued=b.n - len(actual), guarded=sum(q["reason"] == "guard" for q in items),
                moves=sum(a is not None and c is not None and a != c for a, c in owners),
                cancelled=sum(a is not None and c is None for a, c in owners),
                retained=sum(a is not None and a == c for a, c in owners),
                added=sum(a is None and c is not None for a, c in owners),
                switches=sum(q["worker"] is not None and q["owner"] not in (None, q["worker"])
                             for q in items),
                wait_p50=quantile(waits, 50), wait_p95=quantile(waits, 95),
                peak_load_bp=round(10000 * max(loads, default=0) / horizon),
                minutes=sum(loads), overtime=sum(max(0, x - horizon) for x in loads),
                violations=0, loads=loads, items=items)
