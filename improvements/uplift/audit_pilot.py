"""Read-only B2 replay and upper bound for any fixed-pilot expansion rule."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .__main__ import parameters
from .market import NOTICE, market
from .policy import allocate

FOLLOWUP = Path(__file__).resolve().parent / "followup"
SEEDS = range(2950000, 2951280, 5)
CASES = dict(stable=("sustain", "sustain"), short=("expire", "expire"),
             adverse=("reverse", "reverse"), loss=("sustain", "reverse"),
             rebound=("reverse", "sustain"))
RULES = ("never", "immediate", "trial_only", "raw", "adjusted", "cautious")
FEES = np.array([0, 10000, 50000])
N = 250
OWNERS = 5 * N * len(SEEDS)
# 0.15% = 219 / 146000 and 2% / 365 = 8 / 146000. Keep signs exact.
SCALE = 146000


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Outcome(NamedTuple):
    units: int
    hurt: int
    cost: int


def accounts(book, reserve):
    require(np.max(book.seen) <= 93 and np.all(book.seen >= book.day), "reporting dates")
    receipts = book.deposits - book.returns
    total = reserve[:, None] + (receipts - book.supplier - book.other).cumsum(axis=1)
    require(np.array_equal(total, book.term + book.current), "unbalanced owner account")
    return receipts.sum(1), total.sum(1), total[:, 30:].sum(1)


def settle(units, post, plan):
    delta = units[np.arange(N), plan] - units[:, 0]
    harm = post[np.arange(N), plan] < post[:, 0]
    return Outcome(sum(map(int, delta)), int(harm.sum()), int(FEES[plan].sum()))


def matched(seed, history, plan):
    known = (history.day <= 0) & (history.seen <= 0)
    sales = np.mean(history.deposits - history.returns, axis=1, where=known)
    balances = np.mean(history.term + history.current, axis=1, where=known)
    prior = 90 * (sales * 15/10000 + balances * 2/36500)
    pairs = []
    for kind in (1, 2):
        pool = sorted(np.flatnonzero(plan == kind), key=prior.__getitem__)
        pairs.extend(zip(pool[::2], pool[1::2]))
    require(len(pairs) >= 2, "too few pairs")
    flips = np.random.default_rng([643, seed]).integers(0, 2, len(pairs))
    treated = np.array([p[j] for p, j in zip(pairs, flips)])
    controls = np.array([p[1-j] for p, j in zip(pairs, flips)])
    offered = np.zeros_like(plan)
    offered[treated] = plan[treated]
    require(FEES[offered].sum() <= 1000000 and (offered == 2).sum() <= 10, "trial budget")
    return offered, prior, treated, controls


def signals(observed, prior, treated, controls):
    raw = observed[treated] - observed[controls]
    diff = (observed - prior)[treated] - (observed - prior)[controls]
    n = len(diff)
    se = np.sqrt(np.sum((diff - diff.mean())**2) / ((n-1) * n))
    return dict(raw=raw.mean(), adjusted=diff.mean(), cautious=diff.mean() - 2*se)


def replay_market(seed, model, *, first=False):
    results = {}
    for mode in ("sustain", "expire", "reverse"):
        x, _, history, books, reserve = market(seed, mode, keep=True)
        if mode == "sustain":
            context = x
            plan = allocate(x, model)["learned"]
            require(not plan[~x.eligible].any() and (plan == 2).sum() <= 20
                    and FEES[plan].sum() <= 2000000, "expansion budget")
            if first:
                offered, prior, treated, controls = matched(seed, history, plan)
        else:
            require(all(np.array_equal(u, v) for u, v in zip(context, x)), "history mismatch")
        receipts, days, post = np.array([accounts(b, reserve) for b in books]).transpose(1, 2, 0)
        units = receipts * 219 + days * 8 - FEES * SCALE
        if first:
            observed = units[np.arange(N), offered] / SCALE
            estimates = signals(observed, prior, treated, controls)
            results[mode] = estimates, settle(units, post, offered), settle(units, post, plan)
        else:
            results[mode] = settle(units, post, plan)
    return results


def decisions(first):
    for case, (mode, _) in CASES.items():
        estimates, trial, full = first[mode]
        for rule in RULES:
            signal = estimates.get(rule)
            go = rule == "immediate" or (signal is not None and signal > 0)
            start = full if rule == "immediate" else Outcome(0, 0, 0) if rule == "never" else trial
            yield (case, rule), (int(go), start, signal)


def check_row(row, go, start, signal, following):
    total = Outcome(*(base + go * sum(f[k] for f in following) for k, base in enumerate(start)))
    key = (row["seed"], row["case"], row["rule"])
    require((int(row["expand"]), int(row["trial_hurt"]), int(row["hurt"]), int(row["cost"]))
            == (go, start.hurt, total.hurt, total.cost), f"counts or fees {key}")
    require((signal is None) == (row["signal"] == ""), f"unexpected signal {key}")
    amounts = {"net": total.units / SCALE, "trial_net": start.units / SCALE}
    if signal is not None:
        amounts["signal"] = signal
    for field, value in amounts.items():
        require(abs(float(row[field]) - value) <= .000051, f"{field} {key}")
    return go, start.units / SCALE, start.hurt, total.units / SCALE, total.hurt, total.cost


def check_summary(summary, metrics):
    require(summary["notice"] == NOTICE and set(summary["cases"]) == set(CASES), "summary header")
    gates = []
    for (case, rule), values in metrics.items():
        go, trial, trial_hurt, net, hurt, cost = np.array(values).T
        require(set(summary["cases"][case]) == set(RULES), "rule set")
        saved = summary["cases"][case][rule]
        expected = dict(owners=OWNERS, expansions=go.sum(), trial=trial.mean()/N,
                        trial_hurt=trial_hurt.mean()/N, negatives=(net < 0).sum(),
                        value=net.sum()/OWNERS, hurt=hurt.sum()/OWNERS, cost=cost.sum()/OWNERS,
                        worst=net.min()/(5*N))
        if rule not in ("never", "immediate"):
            expected["gate"] = bool(net.sum() >= 0 and hurt.sum()*50 <= OWNERS)
        require(set(saved) == set(expected), f"fields {case} {rule}")
        for k, value in expected.items():
            require(abs(saved[k] - value) < 2.01e-7, f"summary {case} {rule} {k}")
        if rule == "cautious":
            gates.append(expected["gate"])
    require(summary["cautious_pass"] is all(gates), "overall gate")


def adverse_bound(trials, later):
    """Hold the pilot fixed. Even an oracle may only stop or use the full learned plan."""
    require(len(trials) == len(SEEDS) and len(later) == 4*len(SEEDS), "adverse panel")
    # Give the oracle a separate decision for each later market. This includes
    # every common threshold rule on the four markets within a batch.
    upper = sum(t.units for t in trials) + sum(max(v, 0) for v in later.values())
    harmed = sum(t.hurt for t in trials)
    best = max(later, key=later.get)
    return dict(later_markets=len(later), negative_later=sum(v < 0 for v in later.values()),
                best_later_seed=best, best_later_dong=later[best] / SCALE,
                value_upper_dong_per_owner=upper / (SCALE * OWNERS),
                minimum_harmed=harmed, harm_limit=OWNERS // 50,
                gate_impossible=upper < 0 or 50 * harmed > OWNERS)


def main():
    print(NOTICE, flush=True)
    model, _ = parameters()
    summary = json.loads((FOLLOWUP / "summary.json").read_bytes())
    with (FOLLOWUP / "batches.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    saved = {(int(r["seed"]), r["case"], r["rule"]): r for r in rows}
    require(len(rows) == len(saved) == len(SEEDS)*len(CASES)*len(RULES), "row count or duplicates")
    metrics = defaultdict(list)
    trials, later = [], {}
    for seed in SEEDS:
        first = replay_market(seed, model, first=True)
        # Freeze every expansion decision before generating any later outcome.
        choices = dict(decisions(first))
        rest = {s: replay_market(s, model) for s in range(seed+1, seed+5)}
        trials.append(first["reverse"][1])
        later.update({s: v["reverse"].units for s, v in rest.items()})
        for (case, rule), choice in choices.items():
            following = [v[CASES[case][1]] for v in rest.values()]
            record = check_row(saved[seed, case, rule], *choice, following)
            metrics[case, rule].append(record)
    check_summary(summary, metrics)
    print(json.dumps(dict(verified_rows=len(saved), adverse=adverse_bound(trials, later)), indent=2))


if __name__ == "__main__":
    main()
