"""Independent day reconciliation using occupied minute sets and elapsed-time identities."""
from collections import defaultdict
from statistics import quantiles


class Mismatch(Exception):
    """The safe public CLI never includes payload contents in its errors."""


def require(ok):
    if not ok:
        raise Mismatch()


def audit(jobs, people, visits, flags, stats, method, calendar):
    require(method in ("baseline", "reference", "adaptive_edf", "candidate"))
    require(calendar in ("night", "studio"))
    require(type(people) is list and type(visits) is list and type(stats) is dict)
    require(len(jobs) == 750 and len(people) == 68 and len(flags) == 750)
    require(750 <= len(visits) <= 1500)
    for p in people:
        require(type(p) is dict and set(p) == {"id", "start", "end", "skill", "pause", "resume"})
        require(all(type(p[k]) is int for k in ("id", "start", "end", "skill")))
        require(all(p[k] is None or type(p[k]) is int for k in ("pause", "resume")))
    assignments, work = defaultdict(list), defaultdict(set)
    moved = sum(p["start"] == 60 for p in people)
    require(moved in range(0, 25, 4))
    if method == "reference" or method == "baseline":
        require(moved == 0)
    if method in ("candidate", "adaptive_edf"):
        count = sum(q["release"] < 30 for q in jobs)
        expected = sum(z for boundary, z in ((20, 4), (21, 8), (24, 4), (42, 4), (43, 4))
                       if count >= boundary)
        require(moved == expected)
    for j, p in enumerate(people):
        skill = (3, 0, 1, 2)[j % 4]
        start = (240*((skill+j//4) % 2) if method == "baseline" else
                 0 if j < 17 else 60 if j < 17+moved else 240)
        pause = start+(150, 165, 180, 195)[(j % 16)//4]
        require((j, skill, start, start+360) == (p["id"], p["skill"], p["start"], p["end"]))
        breaks = (pause, pause+15) if calendar == "night" else (None, None)
        require((p["pause"], p["resume"]) == breaks)
        if calendar == "night":
            work[j].update(range(pause, pause+15))
    for v in visits:
        require(type(v) is dict and set(v) == {
            "id", "attempt", "ready", "worker", "start", "end", "returned"})
        require(type(v["id"]) is int and v["id"] in range(750))
        require(type(v["attempt"]) is int and v["attempt"] in (0, 1))
        require(type(v["ready"]) is int)
        require(all(v[k] is None or type(v[k]) is int for k in ("worker", "start", "end")))
        require(v["returned"] is None or type(v["returned"]) is bool)
        assignments[v["id"]].append(v)
    counters = defaultdict(int, backlog=0, late_completed=0, on_time=0,
                           completed_denominator=0, strict=0, paused=0, repeat_min=0)
    waits = []
    for i, q in enumerate(jobs):
        rows = sorted(assignments[i], key=lambda r: r["attempt"])
        require(q["id"] == i and len(rows) in (1, 2))
        first = rows[0]
        needs = first["end"] is not None and flags[i]
        require(len(rows) == 1 + needs)
        minutes = 0
        for step, v in enumerate(rows):
            require(v["attempt"] == step and v["ready"] == (
                first["end"]+12 if step else q["release"]))
            if v["worker"] is None:
                require(v["start"] is v["end"] is v["returned"] is None)
                continue
            s, end, j = v["start"], v["end"], v["worker"]
            require(type(j) is int and 0 <= j < len(people))
            p = people[j]
            length = q["minutes"] if not step else -(-q["minutes"]//2)
            require(v["returned"] is bool(needs and step == 0))
            require(p["skill"] in (3, (q["skill"]+step) % 3))
            require(v["ready"] <= s and p["start"] <= s < end <= p["end"])
            require(end-s == length and work[j].isdisjoint(range(s, end)))
            work[j].update(range(s, end))
            minutes += length
            counters["repeat_min"] += step*length
        counters["service_min"] += minutes
        end = rows[-1]["end"]
        # Wall time minus service and the part of preparation before closing.
        prep = min(12, 600-first["end"]) if needs else 0
        waits.append((600 if end is None else end)-q["release"]-minutes-prep)
        require(waits[-1] >= 0)
        counters["repeat_required"] += needs
        counters["repeat_done"] += needs and end is not None
        counters["repeat_pending"] += needs and end is None
        counters["first_only"] += first["end"] is not None and first["end"] <= q["due"]
        if end is None:
            counters["backlog"] += 1
        else:
            counters["completed_denominator"] += 1
            gap = end-q["due"]
            counters["on_time"] += gap <= 0
            counters["strict"] += gap < 0
            counters["paused"] += gap <= 12*needs
            counters["late_completed"] += gap > 0
    counters["wait_min"] = sum(waits)
    counters["max_wait_min"] = max(waits)
    counters["p95_wait_min"] = round(quantiles(waits, n=100, method="inclusive")[94], 3)
    counters["long_wait_count"] = sum(w >= 121 for w in waits)
    counters["n"] = 750
    for key in ("on_time", "strict", "paused", "first_only", "completed_only"):
        numerator = counters[key if key != "completed_only" else "on_time"]
        den = counters["completed_denominator"] if key == "completed_only" else 750
        counters[key+"_pct"] = round(100*numerator/den, 6) if den else None
    require(set(counters) == set(stats))
    for k, v in counters.items():
        require(type(v) is type(stats[k]) and stats[k] == v)
    require(stats["on_time"] + stats["late_completed"] + stats["backlog"] == 750)


def check_actions(jobs, people, visits, actions, method):
    """Certify a feasible ledger against every available dispatch opportunity.

    audit() has already checked durations, returns, shifts and breaks. Between two
    releases, completions or window openings, available windows can only shrink.
    A legal dispatcher therefore cannot start a task at an intermediate time.
    """
    require(type(actions) is list and len(actions) <= len(visits))
    for row in actions:
        require(type(row) is list and len(row) == 3 and all(type(x) is int for x in row))
    arrivals, openings = defaultdict(list), defaultdict(list)
    first = {v["id"]: v for v in visits if v["attempt"] == 0}
    serviced = 0
    for v in visits:
        arrivals[v["ready"]].append(v)
        if v["worker"] is not None:
            serviced += 1
    require(len(actions) == serviced)
    for p in people:
        j = p["id"]
        if p["pause"] is None:
            openings[p["start"]].append((j, p["end"]))
        else:
            openings[p["start"]].append((j, p["pause"]))
            openings[p["resume"]].append((j, p["end"]))
    # Each entry describes one unassigned visit, with waiting carried over from
    # the first attempt. The priority key does not inspect the recorded worker.
    waiting, free = {}, {}
    cursor = 0
    for t in range(600):
        if t not in arrivals and t not in openings:
            continue
        free.update(openings[t])
        for v in arrivals[t]:
            i, step = v["id"], v["attempt"]
            q = jobs[i]
            length = (q["minutes"]+1)//2 if step else q["minutes"]
            prior = first[i]["start"]-q["release"] if step else 0
            require(i not in waiting)
            waiting[i] = (v, length, (q["skill"]+step) % 3, prior)
        if not waiting:
            continue

        def rank(i):
            v, length, _, prior = waiting[i]
            due, ready = jobs[i]["due"], v["ready"]
            if method != "candidate":
                return due, ready, i
            age = prior + t-ready
            if age >= 90:
                return 0, -age, due, ready, i
            if due-t < length:
                return 2, -age, due, ready, i
            return 1, due, length, ready, i

        ranked = sorted(waiting, key=rank)
        order = sorted((j for j in free if free[j] > t),
                       key=lambda j: (people[j]["skill"] == 3, people[j]["end"], j))
        for j in order:
            if not ranked:
                break
            for k, i in enumerate(ranked):
                v, length, skill, _ = waiting[i]
                if people[j]["skill"] not in (3, skill) or t+length > free[j]:
                    continue
                require(cursor < len(actions) and actions[cursor] == [t, j, i])
                require((v["start"], v["worker"], v["end"]) == (t, j, t+length))
                cursor += 1
                openings[t+length].append((j, free.pop(j)))
                ranked.pop(k)
                del waiting[i]
                break
    require(cursor == len(actions))


def studio_match(data, flags, method, actions, people, metrics):
    from studies.queueing.events import simulate
    from studies.queueing.policy import METHODS

    decision, expected = simulate(data, flags.__getitem__, METHODS[method])
    require(decision["actions"] == actions)
    require(decision["starts"] == [p["start"] for p in people])
    for key in ("on_time", "on_time_pct", "late_completed", "backlog", "p95_wait_min",
                "max_wait_min", "long_wait_count", "service_min", "repeat_required", "repeat_done"):
        require(expected[key] == metrics[key])
