"""Cross-check archived schedules and journals from public observations alone."""
from fractions import Fraction

from . import METHODS, NOTICE, UNIT, digest, identical, require
from . import bound, local, source
from .ledger import Shift

FIELDS = {"schema", "seed", "scenario", "profile", "unit", "notice", "n", "input_hash",
          "decisions_hash", "methods", "decisions", "diagnostics", "proof", "problem"}
FEES = ("late_fee", "owner_fee", "change_fee", "queue_fee")


def nominal_increment(board, j, route):
    value = 0
    free = board.ready[j]
    for i in route:
        free += board.minutes[i]
        value += board.net(i,j,free)-board.unscheduled[i]
    return value


def validate_choices(b, plans, proof, notes, edges):
    require(set(notes) == {"seconds","passes","p07","nominal","search","screen"}, "diagnostics")
    require(type(notes["seconds"]) is float and 0 <= notes["seconds"] <= 5, "time limit")
    require(type(notes["passes"]) is int and 0 <= notes["passes"] <= 4, "pass limit")
    lines = {k:d["routes"] for k,d in plans.items()}
    identical(lines["baseline"], b.baseline(), "baseline routes")
    if notes["p07"] == "error":
        identical(lines["p07"], lines["baseline"], "P07 fallback")
    else:
        require(notes["p07"] in ("OPTIMAL","FEASIBLE","TIME_LIMIT_FEASIBLE"), "P07 status")
        for route in lines["p07"]:
            identical(route, sorted(route, key=lambda i:(b.jobs[i]["due"],i)), "P07 deadlines")
    nom, log = notes["nominal"], notes["search"]
    require(set(nom) == {"edges","nodes","lp","mip","region_sources"}, "nominal fields")
    require(set(log) == {"checked","accepted","truncated","region_sources","rounds"}, "search fields")
    identical(nom["edges"], edges, "column count")
    require(type(nom["nodes"]) is int and nom["nodes"] >= 0, "node count")
    allowed = ("finished","limit","error") if edges else ("empty",)
    require(nom["lp"] in allowed and nom["mip"] in allowed, "solver status")
    if not notes["seconds"] or not edges:
        require(nom["nodes"] == 0 and nom["mip"] == nom["lp"] == ("limit" if edges else "empty"),
                "inactive nominal solver")
    if nom["lp"] != "finished":
        require(not any(proof["prices"]), "prices require LP")
    gains = {k:b.net_increments(routes) for k,routes in lines.items()}
    warm = [[] for _ in b.people]
    ref_source, selected = [], []
    for region in sorted(set(x["region"] for x in b.staff)):
        group = [j for j in b.people if b.staff[j]["region"] == region]
        gross = {k:sum(nominal_increment(b,j,lines[k][j]) for j in group)
                 for k in ("baseline","p07","reference")}
        fallback = dict(baseline=gross["baseline"], p07=gross["p07"], empty=0)
        top = max(fallback, key=fallback.get)
        require(gross["reference"] >= fallback[top], "reference below regional fallback")
        if gross["reference"] == fallback[top]:
            for j in group:
                row = [] if top == "empty" else lines[top][j]
                identical(lines["reference"][j], row, "regional tie break")
            ref_source.append(top)
        else:
            require(notes["seconds"] > 0 and edges > 0, "unexplained nominal improvement")
            ref_source.append("mip")
        best = max(("reference","p07","baseline"), key=lambda k:sum(gains[k][j] for j in group))
        for j in group:
            warm[j] = lines[best][j]
        selected.append(best)
        require(sum(gains["candidate"][j]-gains[best][j] for j in group) >= 0,
                "local search lost on modeled mean")
    identical(ref_source, nom["region_sources"], "nominal provenance")
    identical(selected, log["region_sources"], "regional expectation screen")
    identical(warm, lines["screen"], "screening decision")
    local.replay(b, warm, lines["candidate"], log, notes["passes"])


def check(record):
    """Reject inconsistent public development records. Return computed, not submitted, scores."""
    require(set(record)==FIELDS and record["schema"] == "shift-assignment/1"
            and record["notice"]==NOTICE and record["unit"]==UNIT, "contract")
    seed, scene, size = (record[k] for k in ("seed","scenario","profile"))
    problem, realized = source.create(seed,scene,size)
    identical(problem, record["problem"], "public state and prior")
    identical(len(problem["jobs"]), record["n"], "job count")
    require(digest(problem)==record["input_hash"] and digest(record["decisions"])==record["decisions_hash"],
            "SHA-256")
    require(set(record["methods"]) == set(record["decisions"]) == set(METHODS), "method set")
    board, proof, notes = Shift(problem), record["proof"], record["diagnostics"]
    upper, edges = bound.verify(board,proof)
    plans = dict(record["decisions"], screen=notes["screen"])
    means = {k:board.decision(doc,upper) for k,doc in plans.items()}
    validate_choices(board,plans,proof,notes,edges)
    common = {k:board.expected(doc["routes"],shared=True) for k,doc in plans.items()}
    require(all(isinstance(m, Fraction) for m in (*means.values(),*common.values())), "precision")
    # No unobserved duration is passed to the preceding schedule checks.
    actual = {k:board.settle(doc["routes"], realized) for k,doc in plans.items()}
    for method in METHODS:
        identical(actual[method], record["methods"][method], method+" end-of-shift items or scores")
    return dict(actual=actual, independent=means, common=common, edges=edges, ceiling=upper)


def audit(record):
    try:
        check(record)
    except (KeyError, ValueError, TypeError, IndexError, AttributeError, RecursionError, ArithmeticError) as e:
        return [f"{type(e).__name__} {e}"]
    return []

