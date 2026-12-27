"""Post-hoc KPI definitions. Never used for scheduling."""
from math import floor
from collections import defaultdict


def pct(n, d):
    return round(100*n/d, 6) if d else None


def measure(jobs, visits):
    by_case = defaultdict(dict)
    for row in visits:
        by_case[row["id"]][row["attempt"]] = row
    waits = []
    timely = strict = suspended = initial_only = complete = repeat = done = 0
    service = retry_min = 0
    for q in jobs:
        case = by_case[q["id"]]
        first = case[0]
        last = case.get(1, first)
        due = q["due"]
        repeat += int(1 in case)
        done += int(1 in case and last["end"] is not None)
        initial_only += int(first["end"] is not None and first["end"] <= due)
        if last["end"] is not None:
            complete += 1
            timely += int(last["end"] <= due)
            strict += int(last["end"] < due)
            suspended += int(last["end"] <= due + 12*(1 in case))
        elapsed = 0
        for step, visit in case.items():
            stop = 600 if visit["start"] is None else visit["start"]
            elapsed += max(0, stop-visit["ready"])
            if visit["end"] is not None:
                duration = visit["end"]-visit["start"]
                service += duration
                retry_min += duration*step
        waits.append(elapsed)
    n = len(jobs)
    waits.sort()
    index = .95 * (n-1)
    i = floor(index)
    p95 = waits[i] + (index-i)*(waits[min(i+1, n-1)]-waits[i])
    return dict(n=n, on_time=timely, on_time_pct=pct(timely, n),
                late_completed=complete-timely, backlog=n-complete,
                strict=strict, strict_pct=pct(strict, n), paused=suspended,
                paused_pct=pct(suspended, n), first_only=initial_only,
                first_only_pct=pct(initial_only, n), completed_only_pct=pct(timely, complete),
                completed_denominator=complete, repeat_required=repeat, repeat_done=done,
                repeat_pending=repeat-done, repeat_min=retry_min, service_min=service,
                p95_wait_min=round(p95, 3), max_wait_min=max(waits),
                long_wait_count=sum(t > 120 for t in waits), wait_min=sum(waits))
