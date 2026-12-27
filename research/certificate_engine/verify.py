"""Solver-free, independently callable verifier. No SciPy imports."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json

from dispatch import audit

from . import DISCLAIMER, VERSION
from .kernels import dynamic, envelope, halves, obstruction
from .limits import DEPTH, SCALE, Meter, Stop
from .reduction import branch, mandatory_excess, need, reduce


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def stamp(value):
    return sha256(canonical(value)).hexdigest()


def _json(value, depth=0):
    need(depth <= 90, "Certificate too deep")
    t = type(value)
    if t is list:
        for item in value:
            _json(item, depth + 1)
    elif t is dict:
        for key, item in value.items():
            need(type(key) is str, "Expected JSON object keys")
            _json(item, depth + 1)
    else:
        need(t in (int, bool, str, type(None)), "Only plain JSON integer data allowed")


def _plan(p, rows, prices):
    # These pure validators from the frozen dispatch contract also handle
    # a bare list of rows, for which the submitter supplied no certificate.
    customers = audit._schedule(p, rows, historical=False)
    history = audit._schedule(p, p["prior"], historical=True)
    score = audit._score(p, customers)
    bound = audit._ceiling(p, history, prices)
    need(score <= bound, "Schedule exceeds public certificate")
    return dict(rows=rows, proof=prices, ceiling=bound, score=score, strategy="offline",
                status="BOUND_MET" if score == bound else "FEASIBLE")


def normalize(p, original):
    if type(original) is list:
        audit.validate(p)
        return _plan(p, original, dict(budget=0, capacity=[0, 0, 0], staff=[0] * len(p["staff"])))
    audit.audit(p, original)
    return original


def ledger(p, rows):
    offers = p["offers"]
    previous = {offers[j]["client"]: (j, a) for j, a in p["prior"]}
    selected = {offers[j]["client"]: (j, a) for j, a in rows}
    blocked = set(p["blocked"])
    fees = [0] * 3
    for i, old in previous.items():
        if i in blocked:
            continue
        if i not in selected:
            fees[0] += 1
        elif old[0] != selected[i][0]:
            fees[1] += 1
        elif old[1] != selected[i][1]:
            fees[2] += 1
    gross = sum(offers[j]["gain"] for j, _ in rows)
    charge = sum(f * n for f, n in zip(p["penalties"], fees, strict=True))
    channels = [0] * 3
    loads = [0] * len(p["staff"])
    reserved = 0
    for j, a in rows:
        o = offers[j]
        channels[o["channel"]] += 1
        if a is not None:
            loads[a] += o["minutes"]
        reserved += o["reserve"]
    need(not blocked.intersection(selected) and len(selected) == len(rows)
         and reserved <= p["budget"] and all(v <= h for v, h in zip(channels, p["capacity"], strict=True))
         and all(v <= w["minutes"] for v, w in zip(loads, p["staff"], strict=True)),
         "Resource cross-check failed")
    return dict(gross=gross, penalty=charge, events=fees, score=gross - charge,
                contacts=len(rows), reserve=reserved, channels=channels, minutes=sum(loads))


def details(p, initial, chosen, bound):
    before, after = ledger(p, initial["rows"]), ledger(p, chosen["rows"])
    need(before["score"] == initial["score"] and after["score"] == chosen["score"],
         "Ledger disagreement")
    old, best = before["score"], after["score"]
    need(old <= best <= bound <= initial["ceiling"], "Impossible bounds")

    def by_client(rows):
        return {p["offers"][row[0]]["client"]: row for row in rows}

    former, current = by_client(initial["rows"]), by_client(chosen["rows"])
    changes = []
    breakdown = dict(added=0, dropped=0, changed=0, moved=0)
    for i in sorted(former.keys() | current.keys()):
        a, b = former.get(i), current.get(i)
        if a == b:
            continue
        kind = ("added" if a is None else "dropped" if b is None
                else "changed" if a[0] != b[0] else "moved")
        breakdown[kind] += 1
        changes.append(dict(client=i, kind=kind, before=a, after=b))
    return dict(original_score=old, best_score=best, original_upper=initial["ceiling"],
                upper=bound, open_gap=bound - best, gain=best - old,
                original_status="beaten" if old < best else "optimal" if best == bound else "open",
                certified_best=best == bound, before=before, after=after,
                affected=len(changes), row_edits=len(changes) + breakdown["changed"] + breakdown["moved"],
                breakdown=breakdown), changes


def assemble(p, original, initial, proposal, proof, upper):
    summary, actions = details(p, initial, proposal or initial, upper)
    return deepcopy(dict(version=VERSION, disclaimer=DISCLAIMER, problem_sha256=stamp(p),
                         original=original, proposal=proposal, proof=proof,
                         summary=summary, actions=actions))


def _tree(m, node, domains, inherited, floor, meter, depth=0):
    need(type(node) is dict and depth <= DEPTH, "Malformed or deep proof tree")
    meter.visit(len(domains))
    if set(node) == {"infeasible"}:
        need(node["infeasible"] is True and mandatory_excess(m, domains),
             "False or unsupported infeasibility claim")
        return floor
    need("prices" in node, "Missing local prices")
    price = node["prices"]
    raw = envelope(m, domains, price)
    bound = min(inherited, raw // SCALE)
    if set(node) == {"prices", "exclude_above"}:
        claim = node["exclude_above"]
        need(type(claim) is int and floor <= claim < bound, "Invalid projected threshold")
        need(obstruction(m, domains, price, raw, claim + 1, meter), "Unproved projected exclusion")
        return claim
    if set(node) == {"prices", "key", "yes", "no"}:
        k = node["key"]
        return max(_tree(m, node[side], branch(m, domains, k, side == "yes"),
                         bound, floor, meter, depth + 1) for side in ("yes", "no"))
    need(set(node) == {"prices"}, "Unrecognized or incomplete branch")
    return max(floor, bound)


def _bound(p, initial, best, proof, meter):
    need(type(proof) is dict and "method" in proof, "Missing proof")
    method = proof["method"]
    need(method in ("price", "forced", "dp", "halves", "tree"), "Unknown proof method")
    expected = {"prices", "floor", "method"}
    need(set(proof) == (expected | {"tree"} if method == "tree" else expected), "Wrong proof fields")
    priced = _plan(p, initial["rows"], proof["prices"])
    floor, bound = proof["floor"], priced["ceiling"]
    need(type(floor) is int and initial["score"] <= floor <= best <= bound <= initial["ceiling"],
         "Invalid filtering threshold or root price")
    if method == "price":
        return bound
    need(floor < bound, "No filtering needed")
    model = reduce(p, initial, priced, floor, meter)
    if method == "forced":
        need(model is None or not model.groups, "Not forced")
        return floor if model is None else max(floor, min(model.constant, bound))
    need(model is not None and model.groups, "Expected a residual system")
    if method in ("dp", "halves"):
        opt = (dynamic if method == "dp" else halves)(model, meter)
        return floor if opt is None else max(floor, min(opt[0], bound))
    return _tree(model, proof["tree"], model.groups, bound, floor, meter)


def verify(problem, schedule, record):
    """Verify an offline claim about the exact submitted schedule or raise ValueError."""
    _json(record)
    initial = normalize(problem, schedule)
    need(type(record) is dict and set(record) == {
        "version", "disclaimer", "problem_sha256", "original", "proposal", "proof", "summary", "actions"
    }, "Wrong record fields")
    need(record["problem_sha256"] == stamp(problem)
         and canonical(record["original"]) == canonical(schedule), "Changed problem or schedule")
    proposal = record["proposal"]
    best = initial["score"]
    if proposal is not None:
        audit.audit(problem, proposal)
        need(proposal["score"] > best and proposal["strategy"] == "offline",
             "Only strict improvements can be proposed")
        best = proposal["score"]
    proof = record["proof"]
    try:
        upper = _bound(problem, initial, best, proof, Meter(replay=True))
    except Stop as exc:
        raise ValueError("Replay exceeds limit: " + str(exc)) from exc
    if proposal is not None:
        need(canonical(proposal["proof"]) == canonical(proof["prices"]), "Proposal prices differ")
    expected = assemble(problem, schedule, initial, proposal, proof, upper)
    need(canonical(expected) == canonical(record), "Incorrect report or action list")
    return expected["summary"]
