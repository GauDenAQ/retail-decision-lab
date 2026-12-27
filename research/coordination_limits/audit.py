"""Post-decision verification. No LP, integer solver or upstream policy is run."""

from math import isfinite

from retail_lab import DISCLAIMER
from studies.coordination.audit import (
    _ledger, _need, _prices, _read_market, _same, audit as legacy_audit, fingerprint,
)


def _price(d, proof):
    _need(set(proof) == {"prices", "slots"}, "price fields")
    return _prices(d, proof)


def _branch(snapshot, price, split, forced):
    offers = snapshot["offers"]
    # Other customers keep the best of an offer and no contact. A forced
    # customer's residual enters at its signed value even if it is negative.
    if forced is None:
        remaining = [a for j, a in enumerate(offers) if j not in split]
        extra = 0.
    else:
        i, k, c, r, gross, expense, _, _ = offers[forced]
        remaining = [a for a in offers if a[0] != i]
        fee = (3., .7, .18)[c]
        cash = fee + (expense if k == 2 else expense/.6)
        cost = price["prices"][0]*cash + price["prices"][1+c]
        if not c:
            cost += sum(v for area, skill, v in price["slots"] if (area, skill) == (r, k))
        extra = gross - fee - cost
    return _price(dict(snapshot, offers=remaining), price) + extra


def _singleton(snapshot, j):
    """A feasible one-offer plan disproves infeasibility even without a saved winner."""
    if j is None:
        return [0.]  # The empty schedule always belongs to the unrestricted leaf.
    _, k, c, region, gain, expense, _, _ = snapshot["offers"][j]
    fee = (3., .7, .18)[c]
    cash = fee + expense / (1. if k == 2 else .6)
    if cash > snapshot["budget"] or snapshot["capacities"][c] < 1:
        return []
    if c or any(w["region"] == region and k in w["skills"] and
                w["minutes"] >= 12 + 4*k for w in snapshot["staff"]):
        return [gain - fee]
    return []


def verify_tree(snapshot, proof, forecast, incumbents=()):
    _need(set(proof) == {"root", "split", "branches", "reason", "upper"}, "tree fields")
    root = _price(snapshot, proof["root"])
    split, leaves, reason = proof["split"], proof["branches"], proof["reason"]
    _need(isinstance(split, list) and isinstance(leaves, list), "branch table")
    _need(all(type(j) is int and 0 <= j < len(snapshot["offers"]) for j in split)
          and split == sorted(set(split)), "invalid disjunction")
    _need(len({snapshot["offers"][j][0] for j in split}) <= 1, "different clients")
    _need(all(snapshot["offers"][j][4] > (3., .7, .18)[snapshot["offers"][j][2]]
              for j in split), "nonpositive forced option")
    if reason in ("solved", "empty"):
        _need(all(value <= forecast + 1e-6 for _, value in incumbents),
              "candidate solved below feasible schedule")
    if not leaves:
        _need(reason in ("safety_stop", "empty") and not split, "missing branches")
        _need(reason != "empty" or not any(a[4] > (3., .7, .18)[a[2]]
                                           for a in snapshot["offers"]), "not empty")
        upper = root
    else:
        _need(len(leaves) == len(split)+1, "incomplete partition")
        bounds = []
        for j, leaf in zip([None, *split], leaves, strict=True):
            _need(set(leaf) == {"forced", "price", "upper", "status", "passes"}
                  and type(leaf["forced"]) is type(j) and leaf["forced"] == j, "leaf identity")
            upper = _branch(snapshot, leaf["price"], split, j)
            _need(_same(leaf["upper"], upper), "branch bound")
            known = _singleton(snapshot, j)
            known.extend(value for offers, value in incumbents
                         if (offers.isdisjoint(split) if j is None else j in offers))
            _need(all(value <= upper + 1e-6 for value in known), "branch below feasible schedule")
            if reason == "solved":
                _need(all(value <= forecast + 1e-6 for value in known), "better feasible branch")
            bounds.append(upper)
            passes = leaf["passes"]
            _need(type(passes) is list and len(passes) <= 2, "pass count")
            for k, run in enumerate(passes):
                _need(set(run) == {"width", "cap", "nodes", "status", "packed"}, "run fields")
                _need(type(run["cap"]) is int and run["cap"] == (16, 128)[k], "wrong cutoff")
                _need(run["nodes"] is None or (type(run["nodes"]) is int
                      and 0 <= run["nodes"] <= run["cap"]), "node count")
                _need(type(run["packed"]) is bool and run["status"] in
                      ("optimal", "infeasible", "node_limit"), "termination")
                width = run["width"]
                _need(type(width) in (float, int) and isfinite(width)
                      and width >= 0 and (k or width <= .10), "reduction radius")
                # A witness close enough to the Lagrangian bound survives screening.
                if run["status"] == "infeasible":
                    _need(all(upper - value + 1e-7 > width for value in known),
                          "infeasible reduced model contains feasible schedule")
            status = leaf["status"]
            if status == "covered":
                _need(passes and passes[-1]["status"] in ("optimal", "infeasible")
                      and upper - forecast <= passes[-1]["width"] + 1e-7, "coverage")
            elif status == "price_pruned":
                _need(not passes and upper <= forecast + 1.1e-7, "unsafe price pruning")
            elif status == "open":
                _need(len(passes) == 2 and passes[-1]["status"] == "node_limit", "missing stop")
            else:
                _need(status == "infeasible_lp" and not passes, "unknown leaf")
                _need(not known, "infeasible LP contains feasible schedule")
        expected = "node_limit" if any(a["status"] == "open" for a in leaves) else "solved"
        _need(reason == expected, "incorrect status")
        upper = min(root, max(bounds))
    _need(_same(proof["upper"], upper) and forecast <= upper + 1e-6, "upper")
    return upper


def _audit(r, expected_input):
    _need(set(r) == {"disclaimer", "n", "unit", "seed", "scenario", "market", "input_hash",
                     "explanation", "methods", "decisions", "proofs", "decision_hashes"}, "schema")
    _need(r["disclaimer"] == DISCLAIMER and type(r["n"]) is int, "header")
    if expected_input is not None:
        _need(r["input_hash"] == expected_input, "input anchor")
    all_methods = {"baseline", "feedback", "reference", "original", "candidate"}
    for key in ("methods", "decisions", "decision_hashes"):
        _need(set(r[key]) == all_methods, "methods")
    _need(set(r["proofs"]) == {"original", "candidate"}, "missing proof")
    decisions = r["decisions"]
    for k, rows in decisions.items():
        _need(type(rows) is list and all(type(x) is list and len(x) == 2 for x in rows), "rows")
        _need(fingerprint([r["input_hash"], k, rows]) == r["decision_hashes"][k], "decision hash")
        for f in ("violations", "conflicts", "contacts", "calls", "minutes", "unfilled_capacity"):
            _need(type(r["methods"][k][f]) is int, "count type")
    # Send the original comparison unchanged to its independent ledger under its old keys.
    old = dict(r, comparator_hash=fingerprint([decisions["baseline"], decisions["feedback"]]),
               certificate=r["proofs"]["original"])
    for name in ("methods", "decisions"):
        old[name] = {("candidate" if k == "original" else k): v
                     for k, v in r[name].items() if k != "candidate"}
    _need(not legacy_audit(old), "original audit")
    snapshot, truth = _read_market(r)
    card = _ledger(snapshot, decisions["candidate"], truth)
    value = card["forecast"]
    new = r["proofs"]["candidate"]
    # The legacy ledger has checked all peers. Reprice the schedules directly
    # so that branch membership and dominance do not rely on submitted metrics.
    known = [({j for j, _ in plan}, _ledger(snapshot, plan, truth)["forecast"])
             for plan in decisions.values()]
    upper = verify_tree(snapshot, new, value, known)
    original = r["proofs"]["original"]
    if original["reason"] == "solved":
        _need(all(v <= r["methods"]["original"]["forecast"] + 1e-6 for _, v in known),
              "original solved below feasible schedule")
    _need(value <= r["methods"]["original"]["ceiling"] + 1e-6, "original bound")
    if new["reason"] == "safety_stop":
        _need(decisions["candidate"] == decisions["reference"], "wrong fallback")
    _need(value + 1e-7 >= r["methods"]["reference"]["forecast"], "forecast fallback")
    _need(all(m["forecast"] <= upper + 1e-6 for m in r["methods"].values()), "incumbent over bound")
    card.update(ceiling=upper, absolute_gap=max(0., upper-value))
    submitted = r["methods"]["candidate"]
    _need(set(submitted) == set(card), "metrics")
    for k, v in card.items():
        _need(_same(submitted[k], v), f"candidate {k}")


def audit(record: dict, *, expected_input=None) -> list[str]:
    try:
        _audit(record, expected_input)
        return []
    except (TypeError, ValueError, ArithmeticError, KeyError, IndexError,
            AttributeError, RecursionError) as exc:
        return [str(exc)[:160] or "invalid evidence"]

