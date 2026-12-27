"""RDL-40. One paired simulation record per seed and arrival stream."""

from .check import audit
from .events import simulate
from .planning import METHODS
from .world import EXPLANATION, N, NOTICE, UNIT, generate

__all__ = ["run", "audit"]


def run(seed: int, scenario: str) -> dict:
    data, hidden, prior, signature = generate(seed, scenario)
    methods, decisions = {}, {}
    for name in METHODS:
        decisions[name], methods[name] = simulate(data, hidden.__getitem__, name)
    return dict(seed=seed, scenario=scenario, n=N, unit=UNIT, disclaimer=NOTICE,
                explanation=EXPLANATION, input_hash=signature, world_hash=prior,
                methods=methods, decisions=decisions)
