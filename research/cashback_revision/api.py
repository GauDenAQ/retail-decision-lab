"""P06 robust cycle simulation with dated adjustment flows."""

import lab
from research.cashback_cycles.ledger import prepare, replay
from research.cashback_cycles.spec import (DISCLAIMER, N, UNIT, check_request, digest, instance,
                                           observed, path)
from .policy import plan
from .audit import audit

__all__ = ("run", "audit")


def flows(rows):
    # Actual adjustment includes the recovery, lost margin and adjustment expense.
    provisional = [p["interim_profit_vnd"] for p in rows]
    corrections = [row["profit_vnd"] - x for row,x in zip(rows, provisional)]
    return [x+y for x,y in zip(provisional+[0], [0]+corrections)]


def score(seed, scenario, data, hidden, solution):
    rules, trees, cert = solution
    track = path(hidden, scenario)
    tapes = [prepare(data,z,noise) for z,noise in zip(track.states,track.noise)]
    fingerprint = digest(observed(data))
    terms = list(map(list, rules))
    record = dict(disclaimer=DISCLAIMER, n=N, unit=UNIT, seed=seed, scenario=scenario,
                  input_hash=fingerprint, budget_vnd=4*data["budget"], menu=terms,
                  signals=track.signals, policies=trees, safeguards=cert, policy_hashes={},
                  decisions={}, methods={}, statements={}, recoveries={}, flows_vnd={},
                  explanation="Lãi sau điều chỉnh trễ trong năm mốc. Cận thiệt chỉ trên bảng đại diện.")
    for key, tree in trees.items():
        chosen = []
        for t in range(4):
            history = "".join(map(str, track.signals[:t]))
            chosen.append(tree[history])
        stats, rows, credits = replay(data,tapes,[rules[j] for j in chosen])
        posted = flows(rows)
        if sum(posted) != stats["score"]:
            raise ArithmeticError("wrong settlement")
        record["policy_hashes"][key] = digest([fingerprint, key, terms, tree, cert.get(key)])
        record["decisions"][key] = chosen
        record["methods"][key] = stats
        record["statements"][key] = rows
        record["recoveries"][key] = credits
        record["flows_vnd"][key] = posted
    return record


def run(seed: int, scenario: str) -> dict:
    check_request(seed, scenario)
    data, hidden = instance(seed)
    solution = plan(data)
    return score(seed, scenario, data, hidden, solution)
