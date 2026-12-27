"""Pre-contact planning. The simulator is deliberately called at the very end."""

from copy import deepcopy

from .audit import audit, validate
from .market import eligible, change_set, overview, revise, settle_plans, source_check, stamp
from .optimizer import solve
from .policies import alternatives, preferred


def checked(problem):
    validate(problem)
    before = stamp(problem)
    payload = deepcopy(problem)
    sol = deepcopy(solve(payload))
    if stamp(payload) != before:
        raise ValueError("Planner edited its input")
    audit(problem, sol)
    if overview(problem, sol["rows"])["score"] != sol["score"]:
        raise ValueError("Objective reconstruction failed")
    return sol


def prepare(seed, profile="small"):
    initial, source = eligible(seed, profile)
    sol = checked(initial)
    source_check(initial, source, sol["rows"])
    return dict(profile=profile, seed=seed, original=initial, source=source, proposed=sol)


def _certify(d, sol, plans):
    for label, rows in plans.items():
        score = overview(d, rows)["score"]
        candidate = dict(
            rows=rows,
            score=score,
            ceiling=sol["ceiling"],
            proof=sol["proof"],
            strategy=label,
            status="BOUND_MET" if score == sol["ceiling"] else "FEASIBLE",
        )
        audit(d, candidate)


def compete(d):
    """Compare full replanning with repair rules and the same solver without knowledge of prior work."""
    new = checked(d)
    other = deepcopy(d)
    other["prior"] = []
    reset = checked(other)
    plans = alternatives(d)
    plans["rebuild"] = reset["rows"]
    reference = preferred(d, plans)
    plans["candidate"] = new["rows"]
    _certify(d, new, plans)
    action = max((reference, "candidate"), key=lambda k: overview(d, plans[k])["score"])
    return dict(
        plans=plans,
        reference=reference,
        recommendation=action,
        strategy=new["strategy"],
        ceiling=new["ceiling"],
        proof=new["proof"],
        rebuild={k: v for k, v in reset.items() if k != "rows"},
    )


def check_round(d, c):
    """Validate alternatives and pre-outcome selection without rerunning the optimizer."""
    validate(d)
    names = ("protect", "value", "incremental", "density", "rebuild", "candidate")
    if set(c) != {
        "plans",
        "reference",
        "recommendation",
        "strategy",
        "ceiling",
        "proof",
        "rebuild",
    } or set(c["plans"]) != set(names):
        raise ValueError("Unexpected method list")
    plans = c["plans"]
    _certify(d, c, plans)
    ceiling = c["ceiling"]
    score = overview(d, plans["candidate"])["score"]
    audit(
        d,
        dict(
            rows=plans["candidate"],
            strategy=c["strategy"],
            proof=c["proof"],
            score=score,
            ceiling=ceiling,
            status="BOUND_MET" if score == ceiling else "FEASIBLE",
        ),
    )
    same = deepcopy(d)
    same["prior"] = []
    if set(c["rebuild"]) != {"score", "proof", "strategy", "status", "ceiling"}:
        raise ValueError("Unexpected comparator metadata")
    audit(same, dict(rows=plans["rebuild"], **c["rebuild"]))
    simple = alternatives(d)
    if any(stamp(rows) != stamp(plans[k]) for k, rows in simple.items()):
        raise ValueError("Heuristic comparator differs")
    simple["rebuild"] = plans["rebuild"]
    reference = preferred(d, simple)
    intended = preferred(d, {k: plans[k] for k in (reference, "candidate")})
    if c["reference"] != reference or c["recommendation"] != intended:
        raise ValueError("Wrong ex ante method choice")


def run(book, change):
    """Persist a shareable recipe and ledgers but no raw input files or external actions."""
    p = book["original"]
    prior = book["proposed"]
    audit(p, prior)
    d = revise(p, prior["rows"], **change)
    identity = stamp(d)
    record = compete(d)
    check_round(d, record)
    if stamp(d) != identity:
        raise ValueError("Plan input mutated")
    scores = settle_plans(book["seed"], d, book["source"], record["plans"])
    return dict(input_hash=identity, change=deepcopy(change), policy=record, methods=scores)


def verify(book, record, *, resolve=False):
    if set(record) != {"input_hash", "change", "policy", "methods"}:
        raise ValueError("Unexpected trial format")
    old = book["proposed"]
    audit(book["original"], old)
    d = revise(book["original"], old["rows"], **record["change"])
    if record["input_hash"] != stamp(d):
        raise ValueError("Wrong trial input")
    c = record["policy"]
    check_round(d, c)
    original = settle_plans(book["seed"], d, book["source"], c["plans"])
    if stamp(original) != stamp(record["methods"]):
        raise ValueError("Settlement differs")
    if resolve and stamp(compete(d)) != stamp(c):
        raise ValueError("Optimization replay did not match")


def trial(seed, profile, scenario):
    book = prepare(seed, profile)
    change = change_set(scenario, book["original"]["n"], seed)
    return run(book, change)
