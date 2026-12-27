"""Evaluation sandbox. Select only registered development seeds from two pinned CSV files."""

from __future__ import annotations

from copy import deepcopy
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path

import numpy as np

from pilots.refill import engine, policy as legacy, spec
from projects.P13 import model
from research.service_level import ADAPTIVE, METHODS, planner, scoring

from . import EPOCHS, NOTICE, SCENES, policy

SOURCE = Path(planner.__file__).resolve().parent
DEV_HASH = {
    "development_prefix.csv": "1ab4c733e798769ceb55e31e030eb631d4f2f0e863b98fe317066a2244d3a00d",
    "development.csv": "814e1c62c3124e2362db647e457924262089408fcbb7b9f241d7cbbd28bce5a5",
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def dataset():
    def load(name):
        raw = (SOURCE/name).read_bytes().replace(b"\r\n", b"\n")
        need(sha256(raw).hexdigest() == DEV_HASH[name], "Development archive changed")
        return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))

    prefix = load("development_prefix.csv")
    original = load("development.csv")
    seeds = tuple(dict.fromkeys(int(r["seed"]) for r in prefix))
    old = {(int(r["seed"]), r["scene"], r["method"]): r for r in original}
    previous = {(int(r["seed"]), r["scene"]): r for r in prefix}
    need(len(seeds) == 32 and len(previous) == 96 and len(old) == 96*9, "Development grid")
    return seeds, previous, old


def prepare(seed):
    seeds, prefix, _ = dataset()
    need(type(seed) is int and seed in seeds, "Use an existing development seed")
    data, rng = spec.public(seed)
    policy.validate(data)
    digest = spec.digest(data, ordered=True)
    need(all(prefix[seed, scene]["input_hash"] == digest for scene in SCENES), "Input mismatch")
    forecast, initial = legacy.initial(data)
    return data, rng, forecast, initial["reference"]


def targets(data, rows):
    """Independent calendar validator for public proposals on this exact profile."""
    mat = np.zeros((180, 14), dtype=np.int64)
    need(type(rows) is list and len(rows) <= 604, "Quota exceeded")
    for r in rows:
        need(type(r) is dict and set(r) == {"id", "day", "target"} and
             all(type(x) is int for x in r.values()), "Malformed booking")
        i, d, q = r["id"], r["day"], r["target"]
        need(0 <= i < 180 and 0 <= d < 14 and 0 < q <= data["capacities"][i] and mat[i, d] == 0,
             "Invalid appointment")
        mat[i, d] = q
    return mat


def make_path(data, rng, scene):
    need(scene in SCENES, "Scenario")
    return engine.future(data, deepcopy(rng), 100 if scene == "base" else 40,
                         160 if scene == "reversal" else None)


def simulate(data, forecast, opening, rule, path, memo=None):
    stock = np.array(data["initial"])
    schedule, trace = [], []
    proposal = opening
    past = None
    for t, end in zip(EPOCHS, EPOCHS[1:]):
        budget = data["visits"]-len(schedule)
        detail = {}
        if t:
            key = (rule.price, rule.surge, t, budget, past.available.tobytes(), past.served.tobytes())
            if memo is not None and key in memo:
                proposal, detail = memo[key]
            else:
                proposal, detail = policy.revise(data, forecast, rule, t, past, budget)
                if memo is not None:
                    memo[key] = proposal, detail
        need(len(proposal) <= budget and all(r["day"] >= t for r in proposal), "Late or over quota")
        active = targets(data, proposal)[:, t:end]
        committed = [r for r in proposal if r["day"] < end]
        trace.append(dict(day=t, remaining=budget, proposal=spec.digest(proposal),
                          committed=spec.digest(committed), **detail))
        schedule.extend(committed)
        past = engine.observe(stock, active, path[:, t:end])
        stock = past.available[:, -1]-past.served[:, -1]
    return schedule, trace


def ledger(data, rows, demand, adaptive=True):
    calendar = targets(data, rows)
    current = np.asarray(data["initial"])
    idle = 0
    lost, bad = [], []
    for j, target in enumerate(calendar.T):
        delta = np.maximum(current, target) - demand[:, j]
        missed = np.maximum(-delta, 0)
        current = np.maximum(0, delta)
        idle += int(current.sum())
        lost.append(int(missed.sum()))
        bad.append(missed)
    terminal = int(np.maximum(0, np.array(data["terminal"])-current).sum())
    q, lost_total = int(demand.sum()), sum(lost)
    direct = 25*len(rows) + idle + 300*int(adaptive)
    cost = direct + 12*lost_total
    local_demand = demand.sum(axis=1)
    local_loss = np.sum(bad, axis=0)
    active = local_demand > 0
    weakest = np.sort(1-local_loss[active]/local_demand[active])
    n_low = (len(weakest)+9)//10
    return dict(trips=len(rows), trips4=int(np.count_nonzero(calendar[:, :4])), trips7=int(np.count_nonzero(calendar[:, :7])),
                demand_bundles=q, shortage_bundles=lost_total, served_bundles=q-lost_total,
                lost4=sum(lost[:4]), lost7=sum(lost[:7]), lost7to9=sum(lost[7:10]),
                below90=int(np.count_nonzero(10*local_loss > local_demand)),
                worst_decile=float(weakest[:n_low].mean()) if n_low else None,
                fill_rate=(q-lost_total)/q if q else None, met=50*lost_total <= q,
                holding_k=idle, transport_k=25*len(rows), shortage_cost_k=12*lost_total,
                terminal_cost_k=12*terminal, revision_k=300*int(adaptive), direct_k=direct,
                operating_k=cost, full_k=cost+12*terminal)


def matched(data, rows, path, name="shield"):
    own = ledger(data, rows, path, adaptive=name in ADAPTIVE)
    triples = [[r["id"], r["day"], r["target"]] for r in rows]
    reference, _ = scoring.score(data, name, triples, path, spec.digest(triples))
    for field in reference.keys() & own.keys():
        a, b = own[field], reference[field]
        need(a == b or (type(a) is float and abs(a-b) < 1e-12), "Accounting mismatch: "+field)
    return dict(**own, decision_hash=reference["decision_hash"])


def paired(seed, rules, *, shared=True, old_cards=None):
    data, rng, forecast, reference = prepare(seed)
    if old_cards is not None:
        _, historical = legacy.initial(data)
        historical["periodic"] = model.baseline(data, {})["rows"]
        need(historical["reference"] == reference, "Inconsistent reference")
    opening = {}
    for rule in rules:
        key = (rule.opening, rule.price)
        if key not in opening:
            opening[key] = policy.open_plan(data, forecast, reference, rule)
            targets(data, opening[key])
    committed = spec.digest([list(opening), list(opening.values())])
    scenarios = {s: make_path(data, rng, s) for s in SCENES}
    need(np.array_equal(scenarios["reversal"][:, :7], scenarios["shift"][:, :7]), "First week mismatch")
    results = {}
    memo = {} if shared else None
    for rule in rules:
        first = opening[rule.opening, rule.price]
        cases = {}
        for scene, path in scenarios.items():
            schedule, trace = simulate(data, forecast, first, rule, path, memo)
            card = matched(data, schedule, path)
            cases[scene] = dict(card=card, trace=trace, schedule=schedule)
        need(cases["shift"]["trace"][:3] == cases["reversal"]["trace"][:3], "Premature reaction")
        need(len({c["trace"][0]["proposal"] for c in cases.values()}) == 1, "Opening leak")
        results[rule.name] = cases
    need(committed == spec.digest([list(opening), list(opening.values())]), "Opening mutated")
    if old_cards is not None:
        results.update(prior(data, old_cards, seed, scenarios, forecast, historical))
    return data, reference, scenarios, results


def prior(data, old_cards, seed, scenarios, forecast, initial):
    """Replay the original comparator on the same paths. Compare every score and decision hash."""
    old = {}
    for method in METHODS:
        cases = {}
        for scene, path in scenarios.items():
            pending = initial["reference" if method in ADAPTIVE else method]
            stock = np.array(data["initial"])
            rows = []
            view = None
            for day, end in zip(EPOCHS, EPOCHS[1:]):
                if day and method in ADAPTIVE:
                    pending, _, _ = planner.revise(data, forecast, method, day, view, 604-len(rows), pending)
                active = [r for r in pending if r["day"] < end]
                pending = [r for r in pending if r["day"] >= end]
                rows.extend(active)
                view = engine.observe(stock, targets(data, active)[:, day:end], path[:, day:end])
                stock = view.available[:, -1]-view.served[:, -1]
            card = matched(data, rows, path, method)
            ref = old_cards[seed, scene, method]
            for key in ("decision_hash", "operating_k", "direct_k", "shortage_bundles", "demand_bundles",
                        "below90", "trips", "met", "full_k"):
                need(str(card[key]) == ref[key], "Old method mismatch: "+method+" "+key)
            cases[scene] = dict(card=card, schedule=rows, trace=[])
        old[method] = cases
    return old
