"""RDL-41. Start with public inputs, then reveal only observable completed blocks."""

from .audit import audit
from .engine import commit, evaluate, future
from .policy import initial
from .spec import check, digest, header, public

__all__ = ["run", "audit"]


def run(seed: int, scenario: str) -> dict:
    check(seed, scenario)
    data, rng = public(seed)
    start = header(data, seed, scenario)
    forecast, locked = initial(data)
    opening = commit(data, locked)
    pct = 100 if scenario == "base" else 40
    hidden = future(data, rng, pct, 160 if scenario == "reversal" else None)
    record = evaluate(data, forecast, locked, hidden)
    for key, card in record["methods"].items():
        card["initial_hash"] = opening[key]
    if digest(data, ordered=True) != start["input_hash"]:
        raise ArithmeticError("Changed public inputs")
    return {**start, **record}
