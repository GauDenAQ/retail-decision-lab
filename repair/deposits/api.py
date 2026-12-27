"""Keep the original data, eligibility, contract, timing boundaries, ledger and verifier."""

from retail_lab.world import make_world
from pilots.deposits import cash, population as p
from pilots.deposits.api import audit
from .solver import choose

__all__ = ["run", "audit"]


def run(seed: int, scenario: str) -> dict:
    p.validate(seed, scenario)
    world, truth = make_world(p.N, seed)
    idx, q = p.prepare(world)
    key = p.inputs_hash(idx, q)
    decisions = choose(q)
    if p.inputs_hash(idx, q) != key:
        raise RuntimeError("Input changed while planning")
    future = p.future(truth, idx, q)
    return dict(
        seed=seed,
        scenario=scenario,
        n=p.N,
        eligible=len(idx),
        paths=p.DRAWS,
        input_hash=key,
        decisions_hash=p.digest(decisions),
        outcome_hash=p.outcomes_hash(scenario, future),
        unit=p.UNIT,
        explanation=p.EXPLANATION,
        decisions=decisions,
        methods=cash.settle(q, future, decisions, *p.SCENARIOS[scenario]),
    )
