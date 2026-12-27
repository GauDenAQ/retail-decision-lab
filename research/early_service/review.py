"""Recompute ledgers, observation boundaries and retrospective constraints after capture."""

from __future__ import annotations

import gzip
from hashlib import sha256
import json

import numpy as np

from . import EPOCHS, NOTICE, OPENINGS, SCENES, oracle, policy, runner, study
from .study import METHODS, engine, legacy, need, spec

MAIN = "menu-72-150"
LOCKED = "locked-72-150"
NAMES = (*METHODS, *(rule.name for rule in runner.RULES))
RULEBOOK = {rule.name: rule for rule in runner.RULES}
DIGEST = "83c03c39204d8c10f8a012e1ea8d1516b084d294ffd03789602bb591ea26a677"


def read():
    raw = gzip.decompress(runner.ARCHIVE.read_bytes())
    need(sha256(raw).hexdigest() == DIGEST, "Unknown development archive")
    payload = json.loads(raw)
    seeds = study.dataset()[0]
    need(payload["disclaimer"] == NOTICE and payload["n"] == 32 and payload["phase"] == "development" and
         payload["rules"] == list(RULEBOOK) and tuple(x["seed"] for x in payload["records"]) == seeds,
         "Wrong cohort, policy or phase")
    return payload["records"]


def check_path(data, forecast, method, case, archive, path):
    triples = archive["schedules"][case["decision_hash"]]
    trace = archive["traces"][case["trace"]]
    need(spec.digest(trace) == case["trace"], "Stage binding")
    rows = [dict(id=i, day=t, target=y) for i, t, y in triples]
    card = study.matched(data, rows, path, method if method in METHODS else "shield")
    need(case == dict(trace=case["trace"], **card), "Different score or movement")
    actual = study.targets(data, rows)
    if method in METHODS:
        need(trace == [], "Unexpected old schedule trace")
        return actual

    stock = np.array(data["initial"])
    prior = None
    need(len(trace) == 4, "Commitment count")
    for stage, (start, end) in enumerate(zip(EPOCHS, EPOCHS[1:])):
        mark = trace[stage]
        pending = data["visits"]-int(np.count_nonzero(actual[:, :start]))
        active = [r for r in rows if start <= r["day"] < end]
        need(mark["day"] == start and mark["remaining"] == pending and
             mark["committed"] == spec.digest(active), "Commitment drift")
        if start:
            factor = legacy.estimate(forecast.mean[:, EPOCHS[stage-1]:start], prior, censored=True)
            rates = policy.pressure(start, factor, RULEBOOK[method].surge)
            need(abs(mark["factor"]-factor) < 1e-12 and
                 np.allclose(mark["rates"], rates, rtol=0, atol=1e-12) and
                 mark["projected_sum_k"] <= mark["empty_sum_k"], "Inconsistent public observation")
        prior = engine.observe(stock, actual[:, start:end], path[:, start:end])
        stock = prior.available[:, -1]-prior.served[:, -1]
    return actual


def verify(record, original, previous):
    seed = record["seed"]
    need(seed in previous and set(record["panels"]) == set(NAMES), "Unregistered seed or method")
    data, rng = spec.public(seed)
    policy.validate(data)
    need(record["data"] == spec.digest(data, ordered=True), "Public input changed")
    forecast = legacy.fit(data["history"])
    paths = {scene: study.make_path(data, rng, scene) for scene in SCENES}
    need(record["path_hash"] == {s: spec.digest(x.tolist()) for s, x in paths.items()}, "Demand changed")
    lower = oracle.common_prefix(paths["shift"], paths["reversal"], data["capacities"])
    agenda = {}
    opening = {}
    details = {}
    available = set()
    traces = set()
    for method in NAMES:
        cases = record["panels"][method]
        need(cases.keys() == set(SCENES), "Missing scenario")
        matrices = {}
        for scene in SCENES:
            case = cases[scene]
            available.add(case["decision_hash"])
            traces.add(case["trace"])
            matrices[scene] = check_path(data, forecast, method, case, record, paths[scene])
            if method in METHODS:
                previous_row = original[seed, scene, method]
                for k in ("decision_hash", "operating_k", "full_k", "shortage_bundles", "met", "below90"):
                    need(str(case[k]) == previous_row[k], "Historical comparison drift")
        need(all(np.array_equal(matrices[scene][:, :4], matrices["base"][:, :4]) for scene in SCENES) and
             np.array_equal(matrices["shift"][:, :10], matrices["reversal"][:, :10]),
             "The policy reacted before observing a change")
        if method in RULEBOOK:
            rule = RULEBOOK[method]
            records = [record["traces"][cases[s]["trace"]] for s in SCENES]
            need(records[1][:3] == records[2][:3] and all(v[0] == records[0][0] for v in records),
                 "Changed proposal before observation")
            key = rule.opening, rule.price
            opening.setdefault(key, records[0][0]["proposal"])
            need(opening[key] == records[0][0]["proposal"], "Opening depended on future policy branch")
            ref = agenda["reference"]["base"][:, :4]
            actual = matrices["base"][:, :4]
            if rule.opening == "locked":
                need(np.array_equal(actual, ref), "Not the locked prefix")
            if rule.opening == "full":
                cap = np.asarray(data["capacities"])[:, None]
                need(np.array_equal(actual, np.where(ref, cap, 0)), "Not the full-target comparator")
            if rule.opening in ("menu", "block"):
                need(np.count_nonzero(actual) <= np.count_nonzero(ref), "Early quota exceeded")
        h, _ = oracle.segment(data, matrices["shift"], paths["shift"])
        _, u = oracle.segment(data, matrices["reversal"], paths["reversal"])
        need(h+u >= lower["inventory_plus_lost"], "Shared-day inventory inequality")
        if cases["reversal"]["met"]:
            need(lower["physical_ok"] and h >= lower["min_idle_if_met"], "Shared-day target bound")
        details[method] = dict(quiet_idle=h, reversal_lost=u)
        agenda[method] = matrices
    need(set(record["schedules"]) == available and set(record["traces"]) == traces, "Stray record")
    diagnostics = {}
    for scene, path in paths.items():
        cases = {}
        for style, days in [("free", 0), *((k, 4) for k in OPENINGS), ("menu", 7), ("menu", 10)]:
            method = "reference" if style == "free" else style+"-72-150"
            fixed = agenda[method][scene][:, :days]
            case = oracle.evaluate(data, path, fixed)
            need(case["best_lost"] <= record["panels"][method][scene]["shortage_bundles"],
                 "Retrospective bound is not admissible")
            cases[style+str(days)] = case
        ref = previous[seed][scene]
        need(int(ref["demand"]) == int(path.sum()) and int(ref["min_lost_free"]) == cases["free0"]["best_lost"]
             and int(ref["min_lost_fixed4"]) == cases["locked4"]["best_lost"]
             and int(ref["locked4_lost"]) == cases["locked4"]["lost"], "Historical bound mismatch")
        need(cases["free0"]["best_lost"] <= cases["menu4"]["best_lost"] <=
             cases["menu7"]["best_lost"] <= cases["menu10"]["best_lost"], "Shrinking feasible set")
        diagnostics[scene] = cases
    return dict(common=lower, details=details, hindsight=diagnostics)


def all_rows(records):
    seeds, prefix, old = study.dataset()
    need(tuple(r["seed"] for r in records) == seeds, "Unexpected order or seed")
    prior = {s: {w: prefix[s, w] for w in SCENES} for s in seeds}
    return [verify(r, old, prior) for r in records]
