"""Stable JSON contract. Solver inputs never include the hidden path or its seed."""

from __future__ import annotations

import csv
from copy import deepcopy
from io import StringIO
from math import isfinite

from . import market, nominal, search
from .plan import Board, keep_and_fill, original, require
from .scoring import FIELDS, simulate


def decide(problem: dict, *, seconds=2.0, passes=search.PASSES):
    """Return decisions and their common nominal proof. Limits are per solver call."""
    require(type(seconds) in (float, int) and isfinite(seconds) and 0 <= seconds <= 5, "Seconds")
    require(type(passes) is int and 0 <= passes <= search.PASSES, "Passes")
    b = Board(deepcopy(problem))
    try:
        base = keep_and_fill(b)
        try:
            legacy, legacy_status = original(b, seconds)
        except (RuntimeError, ValueError, OverflowError):
            legacy, legacy_status = base, "error"
        ref, proof, diag = nominal.solve(b, [("baseline", base), ("p07", legacy)], seconds)
        plans = dict(baseline=base, p07=legacy, reference=ref)
        best, warm, local = search.choose(b, list(reversed(tuple(plans.items()))), passes)
        plans["candidate"] = best
        decisions = {k: b.emit(routes, proof["ceiling"]) for k, routes in plans.items()}
        notes = dict(p07=legacy_status, nominal=diag, search=local,
                     screen=b.emit(warm, proof["ceiling"]), seconds=float(seconds), passes=passes)
        return decisions, proof, notes
    finally:
        b.prefix.cache_clear()


def score(problem, times, decisions):
    b = Board(problem)
    for d in decisions.values():
        pending = b.check(d["routes"])
        if "queue" in d:
            require(market.encode(d["queue"]) == market.encode(pending), "Wrong pending queue")
    return {k: simulate(b, d, times) for k, d in decisions.items()}


def assemble(seed, scenario, profile, problem, times, result):
    decisions, proof, diagnostics = result
    return dict(schema=market.SCHEMA, notice=market.NOTICE, seed=seed, scenario=scenario,
                profile=profile, unit=market.UNIT, n=len(problem["jobs"]),
                input_hash=market.digest(problem), decisions_hash=market.digest(decisions),
                problem=problem, decisions=decisions, methods=score(problem, times, decisions),
                proof=proof, diagnostics=diagnostics)


def run(seed: int, scenario: str = "base", profile: str = "small") -> dict:
    problem, durations = market.prepare(seed, scenario, profile)
    return assemble(seed, scenario, profile, problem, durations, decide(problem))


def example(name: str) -> dict:
    problem, durations = market.golden(name)
    return assemble(None, name, "gold", problem, durations, decide(problem))


def audit(record: dict) -> list[str]:
    from .audit import audit as validate
    return validate(record)


def export_csv(record: dict) -> str:
    errors = audit(record)
    if errors:
        raise ValueError(errors[0])
    out = StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["seed", "scenario", "profile", "method", *FIELDS])
    for k in market.METHODS:
        for q in record["methods"][k]["items"]:
            writer.writerow([record["seed"], record["scenario"], record["profile"], k,
                             *(q[f] for f in FIELDS)])
    return out.getvalue()
