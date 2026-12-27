"""First take the archived portfolio, then look for a provable integer improvement."""

from __future__ import annotations

from copy import deepcopy
from json import dumps
from time import perf_counter

from dispatch import audit
from research.portfolio_solver import review as replay, solver as incumbent

from . import frontier, review
from .limits import Budget, DEFAULT, Interrupted

_ERRORS = (ValueError, ArithmeticError, RuntimeError, MemoryError, TimeoutError, TypeError,
           LookupError, AttributeError)


def _canon(obj):
    return dumps(obj, allow_nan=False, separators=(",", ":"), sort_keys=True)


def _stage(problem, plan, fn, limits, stats, label):
    start = perf_counter()
    meter = None
    try:
        copy, proto = deepcopy(problem), deepcopy(plan)
        meter = Budget(limits)
        proposal = fn(copy, proto, meter)
        meter.tick()
        if _canon(copy) != _canon(problem) or _canon(proto) != _canon(plan):
            raise ValueError("Supplementary procedure modified its inputs")
    except Interrupted as exc:
        stats[label] = str(exc)
        return False, None
    except _ERRORS:
        stats[label] = "error"
        return False, None
    else:
        stats[label] = "complete"
        return True, proposal
    finally:
        stats[label + "_s"] = perf_counter() - start
        stats[label + "_counts"] = meter.stats.copy() if meter is not None else {}


def run(problem, *, strict=True, limits=DEFAULT, stats=None):
    """Return a six-field result and JSON evidence. Pass a fresh dict for telemetry."""
    if type(strict) is not bool or (stats is not None and (type(stats) is not dict or stats)):
        raise ValueError("Expect a Boolean and an optional empty stats dict")
    Budget(limits, clock=False)  # fail early on invalid budgets
    log = {} if stats is None else stats
    for label in ("search", "repair", "check"):
        log.update({label: "skip", label + "_s": 0.0, label + "_counts": {}})
    audit.validate(problem)
    private = deepcopy(problem)
    start = perf_counter()
    previous, portfolio = incumbent.run(private, mode="guard", strict=strict)
    log["v2_s"] = perf_counter() - start
    start = perf_counter()
    if _canon(private) != _canon(problem):
        raise ValueError("Portfolio changed its private input")
    history = replay.verify(problem, previous, portfolio)
    log["history_s"] = perf_counter() - start
    if portfolio["mode"] != "guard" or (strict and history["basis"] == "degraded"):
        raise ValueError("Unverified portfolio in strict mode")
    upper = history["upper"]
    best = previous
    if previous["score"] < upper:
        done, answer = _stage(problem, previous, frontier.improve, limits, log, "search")
        label = "search"
        if not done and log[label] in ("states", "links", "transitions"):
            label = "repair"
            done, answer = _stage(problem, previous, frontier.recover, limits, log, label)
        if done and answer is not None:
            try:
                rows, value = answer
                trial = dict(previous, rows=rows, score=value, strategy="dp",
                             status="BOUND_MET" if value == previous["ceiling"] else "FEASIBLE")
                audit.audit(problem, trial)
                if not previous["score"] < value <= upper:
                    raise ArithmeticError("Proposed result violates known bounds")
            except _ERRORS:
                done = False
                log[label] = "error"
            else:
                best = trial
        if done and (label == "search" or answer is not None) and best["score"] < upper:
            verified, closed = _stage(problem, best, review.proves, limits, log, "check")
            if verified and closed is True:
                upper = best["score"]
            elif verified:
                log["check"] = "open" if label == "repair" else "disagreed"
    basis = "optimal" if best["score"] == upper else history["basis"]
    source = ("portfolio" if best["score"] == history["upper"]
              else "separation" if best["score"] == upper else "open")
    winner = "dp" if best["score"] > previous["score"] else "v2"
    summary = dict(winner=winner, certificate=source, upper=upper, basis=basis)
    result = deepcopy(best)
    result["strategy"] = f"components_{winner}_{basis}"
    audit.audit(problem, result)
    return result, dict(plan=previous, portfolio=portfolio, summary=summary)


def solve(problem, *, strict=True, limits=DEFAULT):
    return run(problem, strict=strict, limits=limits)[0]
