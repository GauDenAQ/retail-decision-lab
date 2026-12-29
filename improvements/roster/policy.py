"""The roster decision sees only closed half-hour counts. The rank sees one ready task."""

from studies.queueing.policy import Task, priority


def transfer(prefix: tuple[int, ...], prior: int | None) -> int:
    """Keep the reserve intact at 30. Confirm demand from the most recent bin at 90."""
    if (len(prefix) not in (1, 3)
            or any(type(n) is not int or n < 0 for n in prefix)
            or sum(prefix) > 750
            or (len(prefix) == 1 and prior is not None)
            or (len(prefix) == 3 and (type(prior) is not int or prior != 0))):
        raise ValueError("Expected the first review or its zero commitment")
    return 24 if len(prefix) == 3 and prefix[0] >= 23 and prefix[2] >= 20 else 0


def proposed(q: Task, now: int) -> tuple[int, int]:
    """Compare the service deadline and the accumulated-wait budget in quarter minutes."""
    age = now - q.ready + q.waited
    clock = 12 * (120 - age)
    if now + q.minutes > q.due:
        return clock, 0
    if q.due == 600:
        return min(clock, 4 * (600 - now)), 5 * q.minutes - age
    return min(clock, 4 * (q.due - now) - q.minutes), 0


def urgency(q: Task, now: int, *, retry_credit: int = 60) -> int:
    """Smaller is earlier. Twice the minute score keeps half-minutes exact."""
    wait_left = 120 - q.waited - (now - q.ready)
    if now + q.minutes > q.due or q.due == 600:
        deadline = 2 * (600 - now)
    else:
        deadline = 2 * (q.due - now) - q.minutes
    bonus = retry_credit if q.attempt and now >= 540 else 0
    return min(deadline, 4 * wait_left) - 2 * bonus


def rescue(q, now):
    return priority(q, now, "rescue", 90)


def rescue110(q, now):
    return priority(q, now, "rescue", 110)


def rescue115(q, now):
    return priority(q, now, "rescue", 115)


def rescue120(q, now):
    return priority(q, now, "rescue", 120)


def edf(q, now):
    return q.due


def no_credit(q, now):
    return urgency(q, now, retry_credit=0)


def earlier(prefix, prior):
    if prefix[0] < 23:
        return 0
    return 4 if prior is None else 20 if prefix[2] >= 20 else 0
