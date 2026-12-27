"""Policies consume only counts from closed bins and a fixed historical forecast."""

from studies.queueing.policy import revise

METHODS = ("baseline", "reference", "threshold", "old_candidate", "staged", "delayed", "candidate")
PATHS = (
    (15, 11, 11, 10, 10, 8, 8, 17, 17, 19, 19, 14, 14, 6, 6, 0, 0, 0, 0),
    (1, 3, 5, 5, 7, 7, 11, 11, 10, 10, 8, 8, 17, 17, 19, 19, 14, 14, 6),
)


def options(x=0):
    return range(0, 25 - x, 4)


def losses(prefix: tuple, profile: tuple, x: int, y: int) -> tuple[int, int]:
    """Scaled fluid objective with integer arithmetic, output numerator and denominator."""
    tail = profile[len(prefix) - 1:]
    mass = sum(tail)
    demand = [z * mass for z in prefix] + [(750 - sum(prefix)) * w for w in tail]
    backlog = area = 0
    for h, volume in enumerate(demand):
        active = (17 * (h < 12) + (51 - x - y) * (h >= 8)
                  + x * (2 <= h < 14) + y * (4 <= h < 16))
        backlog = max(0, backlog + 10 * volume - 9 * mass * active)
        area += backlog
    return area + 8 * backlog + (20 * x + 12 * y) * mass, 40 * mass


def min_regret(prefix: tuple, committed: int | None) -> int:
    """First review projects best recourse in each path. Second review fixes x."""
    initial = committed is None
    paths = PATHS
    if not initial:
        follow = sum(prefix[1:])
        if follow < 30:
            paths = PATHS[1:]
        elif follow >= 66:
            paths = PATHS[:1]
    feasible = options() if initial else options(committed)
    worst = {m: 0 for m in feasible}
    # For each path, the loss denominator is constant over decisions.
    # Use a common product even when a path is removed.
    common = 1
    for path in paths:
        common *= 40 * sum(path[len(prefix) - 1:])
    for path in paths:
        by_action = {}
        for m in feasible:
            if initial:
                v, den = min(losses(prefix, path, m, y) for y in options(m))
            else:
                v, den = losses(prefix, path, committed, m)
            by_action[m] = v * (common // den)
        lower = min(by_action.values())
        for m in feasible:
            worst[m] = max(worst[m], by_action[m] - lower)
    return min(feasible, key=lambda m: (worst[m], m))


def review(name: str, counts: tuple, history: list, committed: int | None = None) -> int:
    if name not in METHODS or len(counts) != (1 if committed is None else 3):
        raise ValueError("Invalid policy or observation window")
    if any(type(n) is not int or n < 0 for n in counts) or sum(counts) > 750:
        raise ValueError("Invalid counts")
    if committed is not None and (type(committed) is not int or committed not in options()):
        raise ValueError("Invalid commitment")
    first = committed is None
    if name in ("reference", "old_candidate"):
        return revise("adaptive", counts[0], history)["moved"] if first else 0
    if name == "baseline" or counts[0] < 23:
        return 0
    if name == "candidate":
        return min_regret(counts, committed)
    if name == "threshold":
        return 24 if first else 0
    if name == "staged":
        return 12 if first or sum(counts[1:]) >= 60 else 0
    return 24 if not first and sum(counts[1:]) >= 60 else 0
