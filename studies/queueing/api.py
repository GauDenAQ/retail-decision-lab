"""RDL-22 public JSON interface."""

from .check import audit
from .events import simulate
from .inputs import EXPLANATION, N, NOTICE, UNIT, day
from .policy import METHODS

__all__ = ["audit", "run"]


def run(seed: int, scenario: str) -> dict:
    data, repeat, input_hash = day(seed, scenario)
    methods, decisions = {}, {}
    for name, spec in METHODS.items():
        decisions[name], methods[name] = simulate(data, repeat.__getitem__, spec)
    return dict(methods=methods, unit=UNIT, scenario=scenario, seed=seed, decisions=decisions,
                input_hash=input_hash, n=N, explanation=EXPLANATION, disclaimer=NOTICE)
