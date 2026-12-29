"""Dispatch when only presence and completion notifications are observable.

Do not edit the frozen arrival trial. Its planning variants remain available
for paired replay under this different information contract.
"""

from research.shift_assignment.plan import Board, require

from . import idle, policy


def windows(booked, n, cut, radius):
    """Public support, never a realised arrival vector."""
    require(type(radius) is int and radius in (0, 15), "Unknown arrival domain")
    return [tuple(sorted({max(cut, booked[i] + d) for d in range(-radius, radius+1, 5)}))
            if i in booked else (cut,) for i in range(n)]


class Line(idle.Line):
    """An unserved job can still consume time while waiting for its owner."""

    def end(self, t, i, noise, arrival):
        opening = self.start(t, i, arrival)
        if opening is not None:
            return opening + self.b.period[i] + noise
        # If already out of time, or no feasible epoch is left, move on now.
        possible = (u for u in self.release[i] if t < u <= self.latest[i])
        return max(possible, default=t)


def decide(problem, anchor, radius=15):
    """Use identical moves, bounds and tie rules with corrected skip transitions."""
    b = Board(problem)
    try:
        b.check(anchor)
        booked = policy._openings(b)
        support = windows(booked, b.n, b.p["cut"], radius)
        result = [Line(b, j, support, booked).schedule(row) for j, row in enumerate(anchor)]
        b.check(result)
        return result
    finally:
        b.prefix.cache_clear()


def dispatch(book, routes, present, finished, radius=15):
    """Run a global minute clock. Callbacks answer yes/no about the current minute.

    The controller has no access to actual timestamps, durations or seeds. A job
    still running at the cut occupies the worker until its completion notification.
    """
    unplanned = book.valid(routes)
    cut, horizon = book.p["cut"], book.p["horizon"]
    schedule = {i: value[1] for i, value in book.original.items()}
    support = windows(schedule, len(book.jobs), cut, radius)
    latest = [horizon - m - 5 for m in book.minutes]
    epochs = [tuple(t for t in grid if t <= limit)
              for grid, limit in zip(support, latest, strict=True)]
    indices = [0] * len(routes)
    busy = {j: (i, start) for i, (j, start, end) in book.frozen.items() if end is None}
    log = [(cut, -1, i, "unplanned") for i in unplanned]
    for t in range(cut, horizon + 1):
        for j, row in enumerate(routes):
            if j in busy:
                i, start = busy[j]
                if not finished(i, start, t):
                    continue
                log.append((t, j, i, "end"))
                del busy[j]
            while indices[j] < len(row):
                i = row[indices[j]]
                if t > latest[i] or not epochs[i]:
                    action = "no_slot"
                elif present(i, t):
                    action = "start"
                    busy[j] = i, t
                elif t >= epochs[i][-1]:
                    # Arrivals at the last admissible instant count as present.
                    action = "not_seen"
                else:
                    break
                log.append((t, j, i, action))
                indices[j] += 1
                if action == "start":
                    break
    require(not busy and indices == list(map(len, routes)), "Unresolved schedule")
    return log


def settle(book, routes, durations, leads, radius=15):
    """Simulation environment. Private values stay outside dispatch()."""
    require(len(leads) == len(durations) == len(book.jobs), "Invalid world size")
    require(all(type(x) is int and x in range(-radius, radius+1, 5) for x in leads),
            "Arrival outside support")
    for i in book.pending:
        require(durations[i] - book.minutes[i] in (-5, 0, 5), "Duration outside support")
    for i, (_, start, end) in book.frozen.items():
        require(durations[i] - book.jobs[i]["minutes"] in (-5, 0, 5), "Locked duration")
        require(start + durations[i] > book.p["cut"] if end is None else start + durations[i] == end,
                "Inconsistent observation at the cut")

    def present(i, t):
        return i not in book.original or book.original[i][1] - leads[i] <= t

    def finished(i, start, t):
        return start + durations[i] <= t

    log = dispatch(book, routes, present, finished, radius)
    starts = {i: (j, t) for t, j, i, flag in log if flag == "start"}
    ends = {i: t for t, _, i, flag in log if flag == "end"}
    items = []
    for i in book.pending:
        j, start = starts.get(i, (None, None))
        appointment = book.original[i][1] if i in book.original else None
        items.append(dict(id=i, worker=j, start=start, appointment=appointment,
                          phase="pending", net=book.net(i, j, ends.get(i))))
    result = dict(items=items, score=sum(q["net"] for q in items),
                  cancelled=sum(q["start"] is None and q["appointment"] is not None for q in items))
    return result, log
