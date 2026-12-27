"""Public interface for RDL-43. Import lab first to constrain thread counts."""

from __future__ import annotations

from .audit import audit
from .design import (EXPLANATION, N, NOTICE, SHOCKS, UNIT, VERSION, digest,
                     population, reveal, validate)
from .policy import plan
from .score import score

__all__ = ("run","audit")


def run(seed: int, scenario: str) -> dict:
    validate(seed, scenario)
    x, sealed = population(seed)
    input_hash = digest(x)
    menus, certificate = plan(x)
    methods = score(x, SHOCKS[scenario], reveal(sealed), menus, certificate)
    return dict(seed=seed, scenario=scenario, n=N, unit=UNIT, version=VERSION,
                input_hash=input_hash, disclaimer=NOTICE, explanation=EXPLANATION,
                methods=methods, decisions=menus, certificate=certificate)

