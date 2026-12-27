"""Guarded strategy portfolio for validated synthetic dispatch inputs."""

from __future__ import annotations

from copy import deepcopy
from json import dumps

from dispatch import audit, optimizer
from dispatch.opt_model import Campaign, prices
from research.scheduling import certificate, solver as challenger

from . import exact, review

_ORDER = ("v0", "v1", "grid", "pair", "sparse", "empty")
_HANDLED = (ValueError, RuntimeError, ArithmeticError, MemoryError, TypeError, LookupError,
            TimeoutError, AttributeError)


def _canonical(problem):
    return dumps(problem, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _isolated(fn, problem, snapshot, **kwargs):
    """Protect the caller and every subsequent solver, including on exceptions."""
    private = deepcopy(problem)
    result = fn(private, **kwargs)
    # Plain equality alone would accept False in place of an integer zero.
    if private != problem or _canonical(private) != snapshot:
        raise ValueError("Planner changed its private input")
    return result


class ReferenceUnavailable(RuntimeError):
    """No valid reference and no independent optimality proof."""


def _root(problem):
    c = Campaign(problem)
    cost = prices(c)
    return dict(rows=[], score=c.base, ceiling=cost.ceiling,
                status="BOUND_MET" if c.base == cost.ceiling else "FEASIBLE",
                proof=cost.proof, strategy="empty")


def _leaders(record):
    plans = record["solutions"]
    names = [k for k in _ORDER if k in plans]
    winner = max(names, key=lambda k: plans[k]["score"])
    price = min(names, key=lambda k: plans[k]["ceiling"])
    lower = plans[winner]["score"]
    limits = [plans[price]["ceiling"], *(check["upper"] for check in record["checks"])]
    limits.extend(plans[name]["score"] for name in ("grid", "pair", "sparse") if name in plans)
    upper = min(limits)
    if lower > upper:
        raise ArithmeticError("Verified upper bound contradicts a feasible plan")
    return winner, price, lower, upper


def _proved(record):
    if not record["solutions"]:
        return False
    _, _, lower, upper = _leaders(record)
    return lower == upper


def _probe(problem, record, name, tree):
    """Try a bounded proof, escalating only a search that hit the enumeration cap."""
    result = record["solutions"][name]
    for limit in (8192, 32768):
        try:
            report = certificate.verify(problem, result, tree, limit=limit)
        except _HANDLED:
            record["errors"].append("tree")
            return
        record["checks"].append(dict(at=name, tree=tree, limit=limit,
                                     upper=report["secondary_ceiling"]))
        reasons = {leaf["reason"] for leaf in report["leaves"]}
        if (report["proved"] or "open" in reasons or "width_limit" in reasons
                or not reasons.intersection(("state_limit", "pair_limit"))):
            break


def _digital(problem, record, snapshot):
    """A specialist is eligible only after a separate integer value check."""
    plans = record["solutions"]
    try:
        trial = _isolated(exact.try_solve, problem, snapshot)
        if trial is None:
            return
        method, rows, score = trial
        prototype = plans.get("v1")
        if prototype is None:
            prototype = _root(problem)
        candidate = dict(prototype, rows=rows, score=score, strategy=method,
                         status="BOUND_MET" if score == prototype["ceiling"] else "FEASIBLE")
        audit.audit(problem, candidate)
        if review.exact_score(problem, method) != score:
            raise ValueError("Specialist disagrees with independent value computation")
    except _HANDLED:
        record["errors"].append("specialist")
        return
    plans[method] = candidate


def run(problem, *, mode="guard", strict=False):
    """Return (dispatch result, portable record). Both paths plan under identical costs."""
    if mode not in ("guard", "compare") or type(strict) is not bool:
        raise ValueError("Unknown decision mode")
    audit.validate(problem)
    snapshot = _canonical(problem)
    plans, errors = {}, []
    record = dict(mode=mode, solutions=plans, checks=[], errors=errors)
    trace = {}
    try:
        first = _isolated(challenger.run, problem, snapshot, stats=trace)
        audit.audit(problem, first)
        if "fallback" in trace or first["strategy"].startswith("v0_"):
            raise RuntimeError("v1 deferred internally to the baseline")
    except _HANDLED:
        errors.append("v1")
    else:
        plans["v1"] = first
        if first["score"] < first["ceiling"]:
            try:
                tree = challenger.witness(first, trace)
            except _HANDLED:
                errors.append("tree")
            else:
                _probe(problem, record, "v1", tree)
    if not _proved(record):
        _digital(problem, record, snapshot)
    if mode == "compare" or "v1" in errors or not _proved(record):
        try:
            reference = _isolated(optimizer.solve, problem, snapshot)
            audit.audit(problem, reference)
        except _HANDLED:
            errors.append("v0")
        else:
            plans["v0"] = reference
    if not plans:
        plans["empty"] = _root(problem)
    winner, price, lower, upper = _leaders(record)
    if lower < upper and "v0" in plans:
        # Tighter thresholds can turn an inconclusive earlier verification into
        # a proof. Retain all previous bounds even if this pass also hits a cap.
        earlier = record["checks"]
        if earlier and lower > plans["v1"]["score"]:
            _probe(problem, record, winner, earlier[0]["tree"])
        if not _proved(record):
            root = dict(proof=plans["v0"]["proof"], upper=plans["v0"]["ceiling"])
            if not any(c["tree"] == root and plans[c["at"]]["score"] == lower
                       for c in record["checks"]):
                _probe(problem, record, winner, root)
        winner, price, lower, upper = _leaders(record)
    if lower == upper:
        basis = "optimal"
    elif "v0" in plans:
        basis = "compared"
    elif strict:
        raise ReferenceUnavailable("No optimality proof and no valid v0 plan")
    else:
        basis = "degraded"
    record["summary"] = dict(winner=winner, price=price, basis=basis, upper=upper,
                             v0_called="v0" in plans or "v0" in errors)
    ceiling = plans[price]["ceiling"]
    result = dict(rows=deepcopy(plans[winner]["rows"]), score=lower, ceiling=ceiling,
                  proof=deepcopy(plans[price]["proof"]), strategy=f"{mode}_{winner}_{basis}",
                  status="BOUND_MET" if lower == ceiling else "FEASIBLE")
    audit.audit(problem, result)
    return result, record


def solve(problem, *, mode="guard", strict=False):
    """Default research interface preserving the six dispatch fields."""
    return run(problem, mode=mode, strict=strict)[0]
