"""Pre-commit schedule choices before reading follow-up outcomes."""
from dataclasses import dataclass
from fractions import Fraction

from quality.shift_review import digest, require

from . import DELAYS, FEES, LAWS, ORDER, RULES
from .choice import choose, curves, envelope, forecast, locate


@dataclass(frozen=True)
class Commitment:
    visible_hash: str
    cohort: int
    prefix: Fraction
    estimates: dict
    boundaries: dict
    choices: dict


def _tie_break(estimates, delay, rule, fee):
    """Independent checks from raw scores and delays, with a fixed reference."""
    values = []
    for name in ORDER:
        effects = []
        for model in LAWS:
            own, ref = estimates[name][model], estimates["reference"][model]
            own_cost = own.cancelled + own.delayed[DELAYS.index(delay)]
            ref_cost = ref.cancelled + ref.delayed[DELAYS.index(delay)]
            effects.append(own.score - fee * own_cost - ref.score + fee * ref_cost)
        value = min(effects) if rule == "R" else effects[LAWS.index(rule)]
        values.append(value)
    best = max(values)
    require(best >= 0, "loss against included reference")
    return tuple(k for k, v in zip(ORDER, values) if v == best)


def prepare(problem, routes):
    """Takes a public problem and four route lists only. No execution ledger."""
    size, locked, estimates = forecast(problem, routes)
    choices, boundaries = {}, {}
    for delay in DELAYS:
        for rule in RULES:
            lines = curves(estimates, delay, rule)
            parts = envelope(lines)
            boundaries[delay, rule] = parts
            for fee in FEES:
                pick = locate(parts, fee)
                require(pick == choose(lines, fee), "discrete choice versus envelope")
                choices[delay, fee, rule] = pick.selected
    public = digest(dict(problem=problem, routes=routes))
    return Commitment(public, size, locked, estimates, boundaries, choices)


def verify_curves(plan):
    """Check both sides and every knot, especially exact ties with the baseline."""
    for (delay, rule), parts in plan.boundaries.items():
        require(parts and parts[0][0] == 0, "missing origin")
        for index, (left, at, after) in enumerate(parts):
            if index:
                prior = parts[index - 1][2]
                require(prior.line.at(left) == at.line.at(left), "left discontinuity")
            require(after.line.at(left) == at.line.at(left), "right discontinuity")
            probe = left + 10**9 if index == len(parts)-1 else (left + parts[index+1][0]) / 2
            for fee, selection in ((left, at), (probe, after)):
                require(selection.tied == _tie_break(plan.estimates, delay, rule, fee),
                        "tie break and value mismatch")
                if rule == "R":
                    require(selection.line.at(fee) >= 0, "robust envelope below zero")
            if rule == "R" and index == len(parts) - 1:
                require(after.line.cost <= 0, "unsafe fee tail")
    for (delay, fee, rule), label in plan.choices.items():
        require(label == _tie_break(plan.estimates, delay, rule, fee)[0], "reported choice")


def observed(items):
    pending = [q for q in items if q["phase"] == "pending" and q["booked"] is not None]
    cancelled = sum(q["start"] is None for q in pending)
    late = [sum(q["start"] is not None and q["start"] > q["appointment"] + h for q in pending)
            for h in DELAYS]
    return dict(score=sum(q["net"] for q in items), cancelled=cancelled, delayed=late,
                bad=[cancelled + q for q in late])


def exact(x):
    return str(Fraction(x))


def law_json(summary):
    return dict(score=exact(summary.score), cancelled=exact(summary.cancelled),
                delayed=[exact(x) for x in summary.delayed],
                bad=[exact(summary.bad(h)) for h in DELAYS])


def segment_json(parts):
    return [dict(at=exact(c), point=at.selected, tied=list(at.tied), active=at.law,
                 after=after.selected, after_tied=list(after.tied), after_active=after.law)
            for c, at, after in parts]


def export(plan, realized, seed, scenario):
    """Rational strings keep every threshold and switch auditable in the data product."""
    rules = {}
    for rule in RULES:
        intervals = [segment_json(plan.boundaries[h, rule]) for h in DELAYS]
        selected = [[plan.choices[h, fee, rule] for fee in FEES] for h in DELAYS]
        rules[rule] = dict(segments=intervals, selected=selected)
    return dict(seed=seed, scenario=scenario, visible_hash=plan.visible_hash, cohort=plan.cohort,
                expected_locked=exact(plan.prefix), rules=rules,
                plans={k:{m:law_json(plan.estimates[k][m]) for m in LAWS} for k in ORDER},
                realized=realized)

