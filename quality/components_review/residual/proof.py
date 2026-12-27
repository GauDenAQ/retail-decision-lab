"""Check a claimed strict-improvement obstruction without invoking any optimizer."""

from dispatch import audit

from .. import market
from ..certificate import split, stamp
from ..oracle import need
from .join import project
from .reduction import reduce


def verify(p, incumbent, proof, source=None):
    audit.validate(p)
    audit.audit(p, incumbent)
    baseline = market.evaluate(p, incumbent)
    need(type(proof) is dict and set(proof) == {"rows", "score", "tree"}, "Proof schema")
    old = incumbent["score"]
    score = proof["score"]
    need(type(score) is int and old <= score <= incumbent["ceiling"], "Score range")
    need((proof["rows"] is None) == (score == old), "Unexpected change")
    candidate = dict(
        incumbent,
        score=score,
        rows=proof["rows"] if score > old else incumbent["rows"],
        status="BOUND_MET" if score == incumbent["ceiling"] else "FEASIBLE",
        strategy="posthoc",
    )
    audit.audit(p, candidate)
    checked = market.evaluate(p, candidate)
    if source is not None:
        market.market.source_check(p, source, candidate["rows"])
    projection = reduce(p, incumbent)
    need(projection is not None and len(projection.model.options) > 0, "Outside the six-case scope")
    model = projection.model
    leaves = []

    def check(tree, domain, depth):
        need(type(tree) is dict and depth <= 1, "Unexpected depth or type")
        if set(tree) == {"prices"}:
            leaf = project(model, domain, tree["prices"], score + 1 - projection.constant)
            leaves.append(leaf)
            return leaf["bound"] + projection.constant
        need(set(tree) == {"k", "include", "exclude"}, "Both branch directions required")
        a, b = split(model, domain, tree["k"])
        return max(check(tree["include"], a, depth + 1), check(tree["exclude"], b, depth + 1))

    bound = max(old, check(proof["tree"], model.options, 0))
    need(bound == score, "Unable to prove exact optimum")
    before = {p["offers"][j]["client"]: (j, a) for j, a in incumbent["rows"]}
    after = {p["offers"][j]["client"]: (j, a) for j, a in candidate["rows"]}
    changed = sum(before.get(i) != after.get(i) for i in before.keys() | after.keys())
    changed_offer = sum(
        before.get(i, (None, None))[0] != after.get(i, (None, None))[0]
        for i in before.keys() | after.keys()
    )
    return dict(
        plan=stamp(candidate),
        score=score,
        upper=bound,
        delta=score - old,
        baseline=old,
        contacts=checked["contacts"],
        minutes=checked["minutes"],
        reserved=checked["spend"],
        changed=changed,
        different_offers=changed_offer,
        minutes_delta=checked["minutes"] - baseline["minutes"],
        reserved_delta=checked["spend"] - baseline["spend"],
        groups=len(model.options),
        actions=len(model.pair),
        leaves=leaves,
    )
