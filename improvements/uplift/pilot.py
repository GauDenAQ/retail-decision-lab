"""Can a small prior trial reveal a sign that is invisible before assignment?"""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

from .__main__ import ROOT, INDEX, canonical, save, parameters, assignment
from .market import COST, N, MODES, NOTICE, market
from .policy import basis, optimal

CASES = dict(stable=("sustain", "sustain"), short=("expire", "expire"),
             adverse=("reverse", "reverse"), loss=("sustain", "reverse"),
             rebound=("reverse", "sustain"))
SEEDS = range(2950000, 2951280, 5)
RULES = ("never", "immediate", "trial_only", "raw", "adjusted", "cautious")


def draw(x, full, seed):
    """Randomize within pairs with same package and similar prior cash flows."""
    assignment(x, full)
    idx = np.arange(N)
    previous = (.0015*x.sales+.02*x.balance/365)*90
    rng = np.random.default_rng([643, seed])
    groups = []
    for k in (1, 2):
        pool = idx[full == k]
        ordered = pool[np.argsort(previous[pool], kind="stable")]
        groups.extend(ordered[:2*(len(pool)//2)].reshape(-1, 2))
    if len(groups) < 2:
        raise ValueError("too few matched pairs")
    groups = np.asarray(groups)
    which = rng.integers(0, 2, len(groups))
    pos = groups[np.arange(len(groups)), which]
    neg = groups[np.arange(len(groups)), 1-which]
    offered = np.zeros_like(full)
    offered[pos] = full[pos]
    assignment(x, offered)
    if COST[offered].sum() > 1000000 or (offered == 2).sum() > 10:
        raise ValueError("pilot overrun")
    return offered, pos, neg, previous


def learn(observed, previous, pos, neg):
    """Consume only the observed outcome under actual randomized assignment."""
    if observed.shape != (N,) or not np.isfinite(observed).all():
        raise ValueError("observed assignment required")
    raw = observed[pos]-observed[neg]
    diff = raw-(previous[pos]-previous[neg])
    return dict(raw=float(raw.mean()), adjusted=float(diff.mean()),
                cautious=float(diff.mean()-2*diff.std(ddof=1)/np.sqrt(len(pos))))


def score(z, choice):
    v = z.value(.02)
    net = v[INDEX, choice]-v[:, 0]
    fall = z.post_balance[INDEX, choice] < z.post_balance[:, 0]
    return (float(net.sum()), int(fall.sum()), int(COST[choice].sum()))


def batch(seed, model):
    # Enrollment in four new markets only after all 90 days of pilot
    # transactions have been reported. No time discount or spillovers.
    first = {}
    following = {mode: [] for mode in MODES}
    for j in range(5):
        for mode in MODES:
            x, z = market(seed+j, mode)
            if mode == MODES[0]:
                context = x
                plan = optimal(basis(x)@model.response, x.eligible)
                assignment(x, plan)
                if not j:
                    offered, pos, neg, pre = draw(x, plan, seed)
            elif not all(np.array_equal(u, w) for u, w in zip(context, x)):
                raise ValueError("sign visible before decision")
            if j:
                following[mode].append(score(z, plan))
            else:
                signals = learn(z.value(.02)[INDEX, offered], pre, pos, neg)
                first[mode] = signals, score(z, offered), score(z, plan)
    empty = (0., 0, 0)
    for case, (earlier, later) in CASES.items():
        signals, pilot, full = first[earlier]
        future = following[later]
        for rule in RULES:
            expand = rule == "immediate" or signals.get(rule, -1) > 0
            start = full if rule == "immediate" else empty if rule == "never" else pilot
            total = [start[k]+(sum(row[k] for row in future) if expand else 0)
                     for k in range(3)]
            yield dict(seed=seed, case=case, rule=rule, expand=int(expand),
                       signal=round(signals[rule], 4) if rule in signals else "",
                       trial_net=round(start[0], 4), trial_hurt=start[1],
                       net=round(total[0], 4), hurt=total[1], cost=total[2])


def summarize(rows):
    results = {}
    for case in CASES:
        panel = results[case] = {}
        for rule in RULES:
            data = [r for r in rows if r["case"] == case and r["rule"] == rule]
            if [r["seed"] for r in data] != list(SEEDS):
                raise ValueError("incomplete study")
            panel[rule] = dict(owners=5*N*len(data), expansions=sum(r["expand"] for r in data),
                        negatives=sum(r["net"] < 0 for r in data),
                        value=sum(r["net"] for r in data)/(len(data)*5*N),
                        hurt=sum(r["hurt"] for r in data)/(len(data)*5*N),
                        worst=min(r["net"] for r in data)/(5*N),
                        trial_hurt=sum(r["trial_hurt"] for r in data)/(N*len(data)),
                        trial=sum(r["trial_net"] for r in data)/(N*len(data)),
                        cost=sum(r["cost"] for r in data)/(5*N*len(data)))
        for rule in RULES[2:]:
            m = panel[rule]
            m["gate"] = m["value"] >= 0 and m["hurt"] <= .02
    return dict(notice=NOTICE, cases=results,
                cautious_pass=all(p["cautious"]["gate"] for p in results.values()))


def main():
    p = argparse.ArgumentParser(description=NOTICE)
    p.add_argument("operation", choices=("run", "verify"))
    p.add_argument("--out", type=Path, default=ROOT/"followup")
    a = p.parse_args()
    print(NOTICE, flush=True)
    model, _ = parameters()
    if a.operation == "run":
        a.out.mkdir(parents=True, exist_ok=False)
    rows = [r for seed in SEEDS for r in batch(seed, model)]
    result = summarize(rows)
    if a.operation == "run":
        save(a.out, "batches.csv", rows)
        (a.out/"summary.json").write_bytes(canonical(result))
    else:
        with (a.out/"batches.csv").open(encoding="utf8", newline="") as f:
            actual = list(csv.DictReader(f))
        if len(actual) != len(rows):
            raise ValueError("row count")
        for r, s in zip(rows, actual):
            for k, v in r.items():
                if k in ("net", "trial_net", "signal") and v != "":
                    if not abs(float(s[k])-v) <= .00011:
                        raise ValueError((k, v, s[k]))
                elif str(v) != s[k]:
                    raise ValueError((k, v, s[k]))
        original = json.loads((a.out/"summary.json").read_bytes())
        for c, d in result["cases"].items():
            for m, panel in d.items():
                for k, v in panel.items():
                    if not abs(original["cases"][c][m][k]-v) < 1e-6:
                        raise ValueError((c, m, k))
        if original["cautious_pass"] != result["cautious_pass"] or original["notice"] != NOTICE:
            raise ValueError("gate")
    print("all five scenarios", result["cautious_pass"])


if __name__ == "__main__":
    main()
