"""Strict ordering of information, plus validation without running the solver."""
from math import fsum, isfinite

import numpy as np

from pilots.reserves import verify as old
from . import (ARMS, EPS, HISTORY, FAMILIES, NOTICE, VERSION, STREAMS, SCENES, require)
from . import solver, generator, calibration, evaluate
from .seal import canonical, stamp, valid_hash


def score_after_commitment(seed, data, selected):
    regions = np.array([p["region"] for p in data["profiles"]])
    event = generator.draws(seed, "event")
    aux = generator.draws(seed, "diagnostic", regions)
    return evaluate.score(data, selected, event, aux, generator.economic(seed))


def create(seed, index, previous):
    data, fingerprint = generator.prepare(seed)
    initial = stamp(data)
    plans, old_picks = solver.solve(data)
    plan_hash = stamp(plans)
    history_hash = stamp(old_picks)
    cal, new_picks = calibration.calibrate(data, plans, generator.draws(seed, "calibration").demand)
    selected = dict(old_picks, **new_picks)
    selected_hash = stamp(selected)
    require(plan_hash == stamp(plans) and history_hash == stamp(old_picks)
            and initial == stamp(data), "precommitment drift")
    methods = score_after_commitment(seed, data, selected)
    body = dict(version=VERSION, disclaimer=NOTICE, index=index, seed=seed, previous=previous,
                input_hash=fingerprint, streams=STREAMS, plans=plans, plans_hash=plan_hash,
                calibration=cal, selected=selected, selected_hash=selected_hash, methods=methods)
    structure(body, seed, index, previous)
    require(initial == stamp(data), "population drift")
    reconcile(body)
    return body


def structure(body, seed, index, previous):
    require(type(body) is dict and set(body) == {"version", "disclaimer", "index", "seed",
            "previous", "input_hash", "streams", "plans", "plans_hash", "calibration",
            "selected", "selected_hash", "methods"}, "body fields")
    require((body["version"], body["disclaimer"], body["previous"]) == (VERSION, NOTICE, previous)
            and valid_hash(previous) and 1 <= index <= 1000
            and type(body["index"]) is int and body["index"] == index
            and type(body["seed"]) is int and body["seed"] == seed
            and (4201 <= seed <= 4230 or 100000000 <= seed < 2100000000)
            and canonical(body["streams"]) == canonical(STREAMS), "position or stream")
    plans, selected = body["plans"], body["selected"]
    require(type(plans) is list and len(plans) == len(solver.KEYS)
            and body["plans_hash"] == stamp(plans)
            and body["selected_hash"] == stamp(selected)
            and set(selected) == set(body["methods"]) == set(ARMS), "decision seals")
    for item, expected in zip(plans, solver.KEYS):
        require(item["key"] == expected and item["status"] == "FEASIBLE"
                and len(item["prices"]) == 15 and item["plan_value_k"] <= item["upper_k"]+EPS,
                "bad plan metadata")
    counts = {arm: body["calibration"]["05"][arm]["counts"] for arm in FAMILIES}
    schedule, decisions = calibration.decide(plans, counts)
    require(canonical(schedule) == canonical(body["calibration"])
            and canonical(decisions) == canonical({k: selected[k] for k in decisions}),
            "invalid stop, tie or selection")
    for name in ARMS:
        method = body["methods"][name]
        require(set(method) == {"worlds", "wide", "diagnostic", "event"}
                and type(method["event"]) is int and method["event"] in (0, 1)
                and set(method["worlds"]) == set(method["wide"]) == set(SCENES), "result schema")
        for frame in ("worlds", "wide"):
            for w in method[frame].values():
                require(abs(w["score"] - (w["net_k"]-w["fee_k"]-w["shortfall_k"])) <= EPS,
                        "cash reconciliation")
    require(body["methods"]["keep"]["event"] == body["methods"]["saturation"]["event"] == 0,
            "deterministic fallback event")


def reconcile(body):
    """Rebuild the original three economic worlds from the independent P04 audit ledger."""
    for sc in SCENES:
        tag, rows, stress = old.ledger(body["seed"], sc)
        require(tag == body["input_hash"], "population fingerprint")
        for name in ARMS:
            js = body["selected"][name]
            expected = old.compute(name, js, rows, stress)
            real = body["methods"][name]["worlds"][sc]
            by_region = [fsum(rows[j].realized for j in js if rows[j].region == r) for r in range(4)]
            require(len(real["regions_k"]) == 4 and
                    all(abs(x-y) <= EPS for x, y in zip(by_region, real["regions_k"])),
                    "regional cash")
            for k in ("score", "net_k", "fee_k", "shortfall_k", "capital_k", "el_k",
                      "plan_capital_k", "plan_el_k", "reviews_count", "increases_count"):
                val = real[k]
                if k.endswith("_count"):
                    require(type(val) is int and val == expected[k], "action count")
                else:
                    require(type(val) in (int, float) and isfinite(val)
                            and abs(val-expected[k]) <= EPS, "economic field " + k)


def check(body, seed, index, previous):
    """Recompute numeric certificates, stopping and scoring. Does not optimize."""
    structure(body, seed, index, previous)
    data, tag = generator.prepare(seed)
    require(body["input_hash"] == tag, "wrong world")
    resources = solver.Resources(data)
    for item, key in zip(body["plans"], solver.KEYS):
        actual = resources.check(item, key)
        require(actual == item["plan_value_k"], "plan value not canonical")
    for name in HISTORY:
        solver.check_picks(data, body["selected"][name])
    schedule, _ = calibration.calibrate(data, body["plans"], generator.draws(seed, "calibration").demand)
    require(canonical(schedule) == canonical(body["calibration"]), "recomputed counts")
    expected = score_after_commitment(seed, data, body["selected"])
    require(canonical(expected) == canonical(body["methods"]), "recomputed outcomes")
    reconcile(body)


def audit(record):
    """Check a single envelope. External identity and order still require the committed manifest."""
    try:
        require(type(record) is dict and set(record) == {"body", "sha256"}
                and record["sha256"] == stamp(record["body"]), "checksum")
        b = record["body"]
        check(b, b["seed"], b["index"], b["previous"])
        return []
    except (ArithmeticError, KeyError, TypeError, IndexError, ValueError, AttributeError) as exc:
        return [str(exc)]
