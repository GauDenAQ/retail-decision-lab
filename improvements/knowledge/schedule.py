"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

from bisect import bisect_right
from dataclasses import replace
from heapq import heappop, heappush

from . import PROFILES
from .search import pick, prepare, show


def finish(start, minutes):
    # Paid minutes. Work pauses at minute 165 and resumes at 180 in each shift.
    while minutes:
        slot = start % 360
        if 165 <= slot < 180:
            start += 180 - slot
            continue
        usable = (165 if slot < 165 else 360) - slot
        used = min(usable, minutes)
        start += used
        minutes -= used
    return start


def dispatch(waiting, free, now):
    """Earliest due first within eligible skill. No service times or outcomes."""
    if 165 <= now % 360 < 180:
        return []
    starts = []
    for pool, queue in enumerate(waiting):
        for worker in sorted(free[pool]):
            if not queue:
                break
            _, release, i, job, replied = heappop(queue)
            starts.append((i, job, replied, release, worker))
            free[pool].remove(worker)
    return starts


def simulate(shift, method, threshold, profile, checker, cache=None):
    review, repair = PROFILES[profile]
    waiting = [[] for _ in range(4)]
    free = [{0, 1}, {2, 3}, {4, 5}, {6}]
    timeline = []
    trace = []
    # Cache by current visible query and publication snapshot, scoped to this shift.
    cache = {} if cache is None else cache
    published = sorted(d.publish for d in shift.docs)
    for i, ticket in enumerate(shift.tickets):
        heappush(timeline, (ticket.arrival, i, "lookup", False, -1, -1, -1))
    while timeline:
        now = timeline[0][0]
        while timeline and timeline[0][0] == now:
            _, i, job, replied, release, worker, start = heappop(timeline)
            if job == "resume":
                continue
            ticket = shift.tickets[i]
            pool = 3 if job == "review" else ticket.skill
            if worker < 0:
                heappush(waiting[pool], (ticket.due, now, i, job, replied))
                continue
            free[pool].add(worker)
            query, truth = ticket.question, shift.hidden[i]
            if replied:
                query = replace(query, channel=truth.channel, event=truth.event)
            if now >= 210:
                query = replace(query, group=truth.after)
            which = method if job == "lookup" else ("review" if job == "review" else "catalog")
            key = (query, bisect_right(published, now))
            if key not in cache:
                cache[key] = prepare(shift.docs, query, now)
            action, doc, why, seen = pick(cache[key], query, which, threshold)
            answer = show(action, doc, query)
            trace.append((i, job, release, worker, start, now, *answer, why, seen))
            if action == "ask" and not replied:
                heappush(timeline, (now + 20, i, "lookup", True, -1, -1, -1))
            elif action in ("review", "deep"):
                heappush(timeline, (now, i, action, replied, -1, -1, -1))
            elif answer not in checker(i, now, replied):
                # The simulated verifier intervenes *after* the exposure.
                if job in ("repair", "deep"):
                    raise ValueError("Không khép được hồ sơ sau đối chiếu")
                heappush(timeline, (now, i, "repair", replied, -1, -1, -1))
        if 165 <= now % 360 < 180 and any(waiting):
            resume = now + 180 - now % 360
            if not timeline or timeline[0][0] > resume:
                heappush(timeline, (resume, -1, "resume", False, -1, -1, -1))
        for i, job, replied, release, worker in dispatch(waiting, free, now):
            base = {"lookup": 1, "review": 4 * review,
                    "repair": 8 * repair, "deep": 8}[job]
            done = finish(now, shift.hidden[i].cost * base)
            heappush(timeline, (done, i, job, replied, release, worker, now))
    if any(waiting):
        raise ValueError("Còn việc chưa ghi nhận")
    return trace
