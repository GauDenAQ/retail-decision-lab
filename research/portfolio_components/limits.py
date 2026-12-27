"""Deterministic work budgets and an optional cooperative clock."""

from dataclasses import dataclass, fields
from time import perf_counter


@dataclass(frozen=True)
class Limits:
    # Limits apply to each supplementary pass, never to the prior portfolio.
    actions: int = 120_000
    states: int = 24_000
    transitions: int = 1_200_000
    links: int = 250_000
    seconds: int = 12

    def __post_init__(self):
        if any(type(getattr(self, f.name)) is not int or getattr(self, f.name) < 0
               for f in fields(self)):
            raise ValueError("Expect non-negative integer limits")


DEFAULT = Limits()


class Interrupted(RuntimeError):
    """No claim can be based on a truncated search."""


class Budget:
    def __init__(self, limits=DEFAULT, *, clock=True):
        if not isinstance(limits, Limits):
            raise ValueError("Expected a Limits instance")
        if any(getattr(limits, f.name) > getattr(DEFAULT, f.name) for f in fields(DEFAULT)):
            raise ValueError("The published limits may only be reduced")
        self.limits = limits
        self.deadline = perf_counter() + limits.seconds if clock else None
        self.stats = dict(actions=0, transitions=0, states=0, links=0)
        self.tick()

    def tick(self):
        if self.deadline is not None and perf_counter() >= self.deadline:
            raise Interrupted("clock")

    def allow(self, field, count=1):
        value = self.stats[field] + count
        if value > getattr(self.limits, field):
            raise Interrupted(field)
        self.stats[field] = value

    def state(self, n):
        if n > self.limits.states:
            raise Interrupted("states")
        self.stats["states"] = max(n, self.stats["states"])
