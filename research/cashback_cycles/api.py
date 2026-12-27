"""JSON interface. Import lab before this module."""

from .ledger import prepare, replay
from .policy import design
from .spec import (DISCLAIMER, H, METHODS, N, UNIT, check_request, digest, instance,
                   observed, path)
from .audit import audit

__all__ = ("run", "audit")


def actions(tree, signals):
    history = ""
    chosen = []
    if len(signals) != H:
        raise ValueError("Missing statement")
    for signal in signals:
        # Lock the promise before the signal for this cycle can be seen.
        chosen.append(tree[history])
        history += str(signal)
    return chosen


def score(seed, scenario, d, truth, solution):
    anchors, rules, trees = solution
    hidden = path(truth, scenario)
    tapes = [prepare(d, z, tape) for z, tape in zip(hidden.states, hidden.noise)]
    r = dict(disclaimer=DISCLAIMER, seed=seed, scenario=scenario, n=N, unit=UNIT,
             input_hash=digest(observed(d)), budget_vnd=H*d["budget"],
             anchors={name: list(a) for name, a in anchors.items()},
             menu=list(map(list, rules)), signals=hidden.signals, methods={}, decisions={},
             policies=trees, statements={}, recoveries={}, policy_hashes={},
             explanation="Lợi nhuận VND sau hoàn đơn muộn và mọi chi phí mô phỏng. "
                         "Chỉ chuyển ví còn hiệu lực sinh biên thu, loại dồn giữa kỳ.")
    for name in METHODS:
        tree = trees[name]
        chosen = actions(tree, hidden.signals)
        r["policy_hashes"][name] = digest([r["input_hash"], name, r["menu"], tree])
        r["decisions"][name] = chosen
        metrics, statements, postings = replay(d, tapes, [rules[i] for i in chosen])
        r["methods"][name] = metrics
        r["statements"][name] = statements
        r["recoveries"][name] = postings
    return r


def run(seed: int, scenario: str) -> dict:
    check_request(seed, scenario)
    d, truth = instance(seed)
    chosen = design(d)
    return score(seed, scenario, d, truth, chosen)

