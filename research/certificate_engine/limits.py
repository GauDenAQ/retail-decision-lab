"""Search budgets. Hard combinatorial caps apply to proof replay too."""

from __future__ import annotations

from dataclasses import dataclass, fields
from time import monotonic

DEPTH = 24
PRICES = 10**22
SCALE = 10**9
PACK_BITS = 256
MAX_DOMAINS = 500_000
MAX_GROUP_VISITS = 1_000_000


@dataclass(frozen=True)
class Limits:
    actions: int = 120_000
    nodes: int = 127
    dp_states: int = 4096
    half_states: int = 450_000
    operations: int = 40_000_000
    mip_nodes: int = 4096
    seconds: int = 30

    def validate(self):
        for f in fields(self):
            n = getattr(self, f.name)
            if type(n) is not int or not 0 <= n <= f.default:
                raise ValueError("Invalid limit: " + f.name)


DEFAULT = Limits()


class Stop(Exception):
    """No claim is made for unfinished work."""


class Meter:
    def __init__(self, limits=DEFAULT, replay=False):
        if type(limits) is not Limits:
            raise ValueError("Expected Limits")
        limits.validate()
        self.limits = limits
        self.end = None if replay else monotonic() + limits.seconds
        self.ops = 0

        self.nodes = 0
        self.visits = 0
        self.expanded = 0
        self.dp_peak = 0
        self.half_peak = 0

    def tick(self):
        if self.end is not None and self.end <= monotonic():
            raise Stop("time")

    def remaining(self):
        self.tick()
        return max(0.001, self.end - monotonic())

    def spend(self, count):
        if self.ops + count > self.limits.operations:
            raise Stop("operations")
        self.ops += count
        self.tick()

    def visit(self, length):
        if self.nodes >= self.limits.nodes:
            raise Stop("nodes")
        if self.visits + length > MAX_GROUP_VISITS:
            raise Stop("visits")
        self.tick()
        self.visits += length
        self.nodes += 1
