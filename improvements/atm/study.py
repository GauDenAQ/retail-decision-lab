"""Paired replay. The simulator is deliberately separate from the planner."""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from statistics import fmean

import numpy as np
from scipy.stats import binomtest, t

from pilots.refill import engine, spec
from research.contingent_refill import SCENES, policy as old, runner as previous
from research.contingent_refill.ledger import check, score
from research.early_service import study

from . import NOTICE, STAGES, UNIT
from .policy import Planner, Settings

CONTROL = "p360-w50-c1-s1"
SCENARIOS = (*SCENES, "late", "transfer")
SELECTED = Settings(opening=148, weight=.5)
GUARD = replace(SELECTED, late=.10)
METHODS = (CONTROL, "rebalanced", "guarded", "pooled")
SUMMARY = ("fill_rate", "operating_k", "full_k", "below90", "worst_decile", "empty_trips",
           "trips", "trips4", "trips7", "lost4", "lost7", "lost7to9", "shortage_bundles")


def cohort(split):
    known = study.dataset()[0]
    if split == "development":
        return known
    check(split == "holdout", "Unknown split")
    result = tuple(int(sha256(f"RDL286/v1/holdout/{i}".encode()).hexdigest()[:15], 16)
                   for i in range(1, 33))
    check(len(set(result)) == 32 and not set(result) & set(known), "Repeated seed")
    return result


def paths(data, rng):
    ds = {s: study.make_path(data, rng, s) for s in SCENES}
    # Two additional model risks. A turn at the last lock and a persistent
    # spatial redistribution. Both come from the same paired period.
    ds["late"] = np.hstack([ds["shift"][:, :10], ds["reversal"][:, 10:]])
    ds["transfer"] = ds["base"].copy()
    moved = ds["base"][:36] // 3
    ds["transfer"][:36] -= moved
    ds["transfer"][36:72] += moved
    check(np.array_equal(ds["base"].sum(axis=0), ds["transfer"].sum(axis=0)), "Demand drift")
    check(np.array_equal(ds["shift"][:, :7], ds["reversal"][:, :7]), "Different prefixes")
    return ds


def selectors(data):
    benchmark = old.Planner(data, 360, 50)
    rule = old.Rule(360, True, True, 50)
    primary = Planner(data, SELECTED)
    guard = Planner(data, GUARD)
    without = Planner(data, replace(SELECTED, shrink=0))
    # The two new calendars differ only at the last lock. Reuse the same
    # selector through day nine, without giving it a scenario label.
    def control(day, left, windows):
        return benchmark.select(rule, day, left, windows)
    return {CONTROL: control, "rebalanced": primary.select, "pooled": without.select,
            "guarded": lambda day, left, obs: (guard if day == 10 else primary).select(day, left, obs)}


def dispatch(method, choose, day, left, history, memo):
    visible = previous.observed(history)
    key = ("rebalanced" if method == "guarded" and day < 10 else method, day, left, visible)
    if key not in memo:
        rows, info = choose(day, left, tuple(history))
        check(previous.observed(history) == visible, "Modified observation")
        stop = STAGES[STAGES.index(day) + 1]
        check(all(day <= v["day"] < stop for v in rows) and len(rows) <= info["quota"] <= left,
              "Broken lock or visit quota")
        memo[key] = rows, dict(day=day, left=left, quota=info["quota"], observed=visible,
                               committed=spec.digest(rows))
    return memo[key]


def simulate(data, method, choose, requested, memo):
    rows, marks, windows = [], [], []
    stock = np.array(data["initial"])
    for day, stop in zip(STAGES, STAGES[1:]):
        active, mark = dispatch(method, choose, day, 604-len(rows), windows, memo)
        check(mark["committed"] == spec.digest(active), "Revised after booking")
        targets = study.targets(data, active)[:, day:stop]
        rows.extend(active)
        marks.append(mark)
        closed = engine.observe(stock, targets, requested[:, day:stop])
        windows.append(closed)
        stock = closed.available[:, -1] - closed.served[:, -1]
    card = score(data, rows, requested)
    check(card["daily"]["closing"][-1] == int(stock.sum()), "Inventory mismatch")
    return rows, marks, card


def period(seed, detail=False):
    data, rng = spec.public(seed)
    stamp = spec.digest(data, ordered=True)
    policies = selectors(data)
    memo = {}
    for method, choose in policies.items():
        dispatch(method, choose, 0, 604, [], memo)
    requests = paths(data, rng)
    panels = {}
    for method, choose in policies.items():
        panel = {}
        for scene, demand in requests.items():
            rows, marks, card = simulate(data, method, choose, demand, memo)
            panel[scene] = dict(**{k: card[k] for k in (*SUMMARY, "met", "demand_bundles",
                                                      "decision_hash", "worst_machine")},
                                locks=[m["committed"] for m in marks])
            if detail:
                panel[scene].update(rows=rows, marks=marks, daily=card["daily"])
        check(len({c["locks"][0] for c in panel.values()}) == 1, "Opening sees a future")
        check(panel["reversal"]["locks"][:3] == panel["shift"]["locks"][:3], "Premature change")
        check(panel["shift"]["locks"] == panel["late"]["locks"], "Late surprise anticipated")
        panels[method] = panel
    check(spec.digest(data, ordered=True) == stamp, "Public data modified")
    return dict(seed=seed, profile=stamp, paths={s: spec.digest(v.tolist()) for s,v in requests.items()},
                panels=panels)


def interval(delta):
    mean = fmean(delta)
    margin = float(t.ppf(.975, len(delta)-1) * np.std(delta, ddof=1) / np.sqrt(len(delta)))
    return [mean - margin, mean + margin]


def summarize(records):
    out = {}
    for scene in SCENARIOS:
        by_method = {}
        base = [r["panels"][CONTROL][scene] for r in records]
        for name in METHODS:
            rows = [r["panels"][name][scene] for r in records]
            rescued = sum(v["met"] and not b["met"] for v,b in zip(rows, base))
            dropped = sum(b["met"] and not v["met"] for v,b in zip(rows, base))
            diffs = {k: [v[k]-b[k] for v,b in zip(rows, base)] for k in SUMMARY}
            by_method[name] = dict(passed=sum(v["met"] for v in rows), rescued=rescued, dropped=dropped,
                discordance_p=binomtest(rescued, rescued+dropped).pvalue if dropped+rescued else 1.,
                passed_with_weak=sum(v["met"] and v["below90"] > 0 for v in rows),
                means={k: fmean(v[k] for v in rows) for k in SUMMARY},
                delta={k: fmean(d) for k,d in diffs.items()},
                paired_ci95={k: interval(diffs[k]) for k in ("fill_rate", "operating_k", "below90")})
        out[scene] = by_method
    return out


def result(split):
    records = []
    for pos, seed in enumerate(cohort(split), 1):
        records.append(period(seed))
        print(f"{split} {pos}/32", flush=True)
    return dict(disclaimer=NOTICE, unit=UNIT, split=split, records=records, summary=summarize(records))
