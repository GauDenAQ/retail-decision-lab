"""A separate P09 clock. Only released tasks and closed counts reach a policy."""

from collections import defaultdict

from studies.queueing.policy import Task


def run(data, reveal, decide, priority):
    """Simulate a policy that reserves the same 24 consenting workers as RDL-40."""
    skills = data["staff"]
    if (skills != [3, 0, 1, 2] * 17 or data["rework_delay"] != 12
            or len(data["jobs"]) != 750):
        raise ValueError("Expected the standard P09 pilot")
    arrivals, completion, opening = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, job in enumerate(data["jobs"]):
        if (any(type(job[k]) is not int for k in ("id", "minutes", "skill", "release", "due"))
                or job["id"] != i or job["minutes"] <= 0 or job["skill"] not in range(3)
                or not 0 <= job["release"] < 600 or not job["release"] <= job["due"] <= 600):
            raise ValueError("Expected canonical P09 jobs")
        arrivals[job["release"]].append(Task(
            i, job["release"], job["skill"], job["minutes"], job["due"], 0, 0))
    starts, counts = [0] * 17 + [240] * 51, [0] * 3
    for j, t in enumerate(starts):
        opening[t].append(j)
    # Separate per-skill queues. Recompute dynamic ranks only at decision times.
    pools = [[], [], []]
    active, intervals = set(), {}
    reviews, actions, retries = [], [], set()
    done, waits = {}, [0] * 750
    effort = retry_min = retry_done = 0
    for t in range(601):
        if t in (30, 90):
            prefix = tuple(counts[:t // 30])
            first = None if t == 30 else reviews[0]["moved"]
            move = decide(prefix, first)
            offset = 17 + (first or 0)
            if type(move) is not int or move not in range(0, 25, 4) or offset + move > 41:
                raise ValueError("Invalid transfer")
            for j in range(offset, offset + move):
                starts[j] = t + 30
                opening[t + 30].append(j)
            reviews.append(dict(at=t, observed=list(prefix), moved=move))
        for j in opening[t]:
            start = starts[j]
            pause = start + 150 + (j // 4 % 4) * 15
            if t == start:
                intervals[j] = pause
                opening[pause + 15].append(j)
            elif t == pause + 15:
                intervals[j] = start + 360
            else:
                continue  # Cancelled opening at 240
            active.add(j)
        for j, q in completion[t]:
            active.add(j)
            if q.attempt or not reveal(q.case):
                done[q.case] = t
            else:
                retries.add(q.case)
                arrivals[t+12].append(Task(q.case, t+12, (q.skill+1) % 3, (q.minutes+1)//2,
                                           q.due, waits[q.case], 1))
        for q in arrivals[t]:
            if not q.attempt and t < 90:
                counts[t // 30] += 1
            pools[q.skill].append(q)
        if not (arrivals[t] or opening[t] or completion[t]) or not active or not any(pools):
            continue
        # A continuing interval only shrinks between events.
        active = {j for j in active if intervals[j] > t}
        if not active:
            continue
        ranked = set()
        for j in sorted(active, key=lambda j: (skills[j] == 3, starts[j], j)):
            left = intervals[j] - t
            best = None
            for s in range(3) if skills[j] == 3 else (skills[j],):
                if s not in ranked:
                    pools[s].sort(key=lambda task: (priority(task, t), task.ready, task.case))
                    ranked.add(s)
                for pos, item in enumerate(pools[s]):
                    if item.minutes <= left:
                        key = (priority(item, t), item.ready, item.case)
                        if best is None or key < best:
                            best, idx, q = key, pos, item
                        break
            if best is None:
                continue
            pools[q.skill].pop(idx)
            active.remove(j)
            actions.append([t, j, q.case])
            completion[t+q.minutes].append((j, q))
            waits[q.case] += t - q.ready
            effort += q.minutes
            retry_min += q.attempt * q.minutes
            retry_done += q.attempt
            if not any(pools):
                break
    for pool in pools:
        for q in pool:
            waits[q.case] += 600 - q.ready
    queue = sorted(set(range(750)) - done.keys())
    ok = sum(end <= data["jobs"][i]["due"] for i, end in done.items())
    late = len(done) - ok
    tail = sum(w > 120 for w in waits)
    delayed = len(retries) - retry_done
    x, y = [r["moved"] for r in reviews]
    move = 50 * x + 30 * y
    total = 240 + move + 50 * tail + 25 * len(queue) + 50 * delayed + retry_min
    waits.sort()
    # Linear interpolation at index 0.95 * (750 - 1) = 711.55.
    log = dict(starts=starts, reviews=reviews, actions=actions, queue=queue, rework=sorted(retries))
    metrics = dict(score=(100*ok-total)/100, status="FEASIBLE", violations=0,
                   on_time=ok, sla_pct=round(ok*100/750, 6), late_completed=late, backlog=len(queue),
                   long_wait_count=tail, p95_wait_min=(45*waits[711]+55*waits[712])/100,
                   max_wait_min=waits[-1], repeat_required=len(retries), repeat_done=retry_done,
                   repeat_pending=delayed, repeat_min=retry_min, moved_60=x, moved_120=y,
                   moved_staff=x+y, option_cost=2.4, move_cost=move/100, wait_cost=tail/2,
                   backlog_cost=len(queue)/4, repeat_cost=(50*delayed+retry_min)/100,
                   total_cost=total/100, paid_min=24480, break_min=1020, service_min=effort,
                   utilization_pct=round(100*effort/23460, 6))
    return log, metrics
