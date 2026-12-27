"""Development portfolio for synthetic rescheduling. No production imports depend on it."""


def solve(problem, *, mode="guard", strict=False):
    from .solver import solve as choose
    return choose(problem, mode=mode, strict=strict)
