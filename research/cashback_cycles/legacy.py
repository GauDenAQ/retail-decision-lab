"""Check the original single-cycle grid by its separate scalar ledger."""

from functools import lru_cache
from itertools import product

from projects.P06.audit import settlement

from .spec import OFF, Rule, digest, instance, observed


def _legacy_choices(d):
    flat = d["flat"]
    ceiling = d["budget"]//len(d["base"])
    actions = {OFF}
    for t, r, cap in product(d["thresholds"], d["rates"], d["caps"]):
        if cap <= ceiling:
            actions.add(Rule(t, r, cap))
    for cap in range(1000, 1 + min(flat["cap"], ceiling), 1000):
        actions.add(Rule(0, flat["rate_bp"], cap))
    return sorted(actions, key=lambda a: (a.cap, a.threshold, a.rate_bp))


@lru_cache(maxsize=32)
def certificate(seed, input_hash):
    d, _ = instance(seed)
    if input_hash != digest(observed(d)):
        raise ValueError("Changed input")
    table = {a: settlement(d, a._asdict() if a != OFF else None) for a in _legacy_choices(d)}
    def score(a):
        return table[a]["net_vnd"]
    best = max(table, key=score)
    flat = max((a for a in table if not a.threshold), key=score)
    positive = max((a for a in table if a.threshold), key=score)
    paired = [a for a in table if a.threshold and a.rate_bp == flat.rate_bp and a.cap == flat.cap]
    same = max(paired, key=score) if paired else None
    baseline = Rule(**d["flat"])
    return dict(anchors={"baseline": baseline, "reference": flat, "v1": best},
                best_positive=positive, same=same, count=len(table),
                ledgers={a: table[a] for a in (baseline, flat, best, positive, same) if a is not None})


def compare_v1(seed):
    # A separate diagnostic. This function is not called from audit().
    from projects.P06 import model
    from projects.P06.audit import check
    from .spec import from_rows
    d, truth = instance(seed)
    cert = certificate(seed, digest(observed(d)))
    out = dict(count=cert["count"])
    for k, fn in (("baseline", model.baseline), ("reference", model.best_flat), ("v1", model.solve)):
        plan = fn(d, {})
        policy = from_rows(plan["rows"])
        if (check(d, plan, {}) or cert["anchors"][k] != policy
                or cert["ledgers"][policy] != plan["ledger"]):
            raise ValueError("V1 scalar check failed")
        actual = model.evaluate(d, plan, truth, {})
        realized = dict(d)
        for field, noise in (("base", "demand"), ("wallet", "demand"), ("interest", "sensitivity")):
            realized[field] = [round(int(v)*float(f)) for v, f in zip(d[field], truth[noise])]
        replay = settlement(realized, policy._asdict() if policy != OFF else None)
        if (round(1000*actual["kpi"]) != replay["net_vnd"]
                or round(1000*actual["actual_cost_k"]) != replay["returned_vnd"]):
            raise ArithmeticError("V1 actual differs from independent ledger")
        out[k] = dict(rule=list(policy), forecast_vnd=plan["ledger"]["net_vnd"],
                      score_vnd=round(1000*actual["kpi"]))
    original = cert["ledgers"][cert["anchors"]["reference"]]
    for k in ("best_positive", "same"):
        a = cert[k]
        if a is None:
            out[k] = None
            continue
        other = cert["ledgers"][a]
        change = other["net_vnd"] - original["net_vnd"]
        savings = original["returned_vnd"] - other["returned_vnd"]
        out[k] = dict(rule=list(a), delta_vnd=change, saved_reward_vnd=savings,
                      margin_change_vnd=change-savings,
                      switched_change_vnd=other["stimulated_vnd"]-original["stimulated_vnd"])
    return out

