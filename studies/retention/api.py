"""Public interface. From the repository root, import lab before this module."""

from __future__ import annotations

from .audit import audit
from .cohort import EXPLANATION, N, UNIT, generate, reveal, validate_input
from .learner import estimate, plan
from .metrics import evaluate

__all__ = ("run", "audit")


def run(seed: int, scenario: str) -> dict:
    validate_input(seed, scenario)
    data, hidden = generate(seed)
    input_hash = data.digest()
    fits = estimate(data)
    decisions = plan(data.profiles, fits)
    future = reveal(data.profiles, hidden, scenario)
    methods, paired_ope = evaluate(data.profiles, fits, decisions, future)
    return dict(
        seed=seed,
        scenario=scenario,
        unit=UNIT,
        n=N,
        explanation=EXPLANATION,
        input_hash=input_hash,
        methods=methods,
        decisions=decisions,
        proof=fits.proof,
        paired_ope=paired_ope,
    )
