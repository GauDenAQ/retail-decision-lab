"""Independent cross-check of one synthetic dispatch trial, without any optimization."""

from __future__ import annotations

import json
from hashlib import sha256

from dispatch.audit import audit, validate

from .rules import CONTROLS, NAMES, replay
from .source import check_source, dong, fields, make_world, same


def _apply(book, change):
    if type(change) is not dict or change.keys() - {"absent", "blocked", "pct", "penalties"}:
        raise ValueError("change")
    pct = change.get("pct", 100)
    if type(pct) is not int or not 0 <= pct <= 100:
        raise ValueError("change.pct")
    p = book["original"]
    absent = change.get("absent", ())
    blocked = change.get("blocked", ())
    for seq, count in ((absent, len(p["staff"])), (blocked, p["n"])):
        if (
            type(seq) not in (list, tuple)
            or any(type(i) is not int or not 0 <= i < count for i in seq)
            or len(set(seq)) != len(seq)
        ):
            raise ValueError("change identifiers")
    costs = change.get("penalties")
    d = dict(
        p,
        budget=p["budget"] * pct // 100,
        staff=[dict(s, minutes=0) if j in absent else s for j, s in enumerate(p["staff"])],
        blocked=sorted(blocked),
        prior=book["proposed"]["rows"],
        penalties=p["penalties"] if costs is None else costs,
    )
    validate(d)
    return d


def _upper(d, certificate):
    """Enumerate every eligible worker for each offer, including any special incumbent."""
    scale = 1_000_000
    proof = certificate["proof"]
    price = proof["budget"] * d["budget"]
    price += sum(a * b for a, b in zip(proof["capacity"], d["capacity"], strict=True))
    price += sum(a * b["minutes"] for a, b in zip(proof["staff"], d["staff"], strict=True))
    banned = set(d["blocked"])
    drop, change, move = d["penalties"]
    prior = {d["offers"][j]["client"]: (j, a) for j, a in d["prior"]}
    # Start with the contribution from skipping each client, then compare actual
    # booked contributions. No construction of one-pair gains relative to a base.
    best = [-scale * drop if i in prior and i not in banned else 0 for i in range(d["n"])]
    for j, o in enumerate(d["offers"]):
        i, c = o["client"], o["channel"]
        if i in banned or d["capacity"][c] == 0 or o["reserve"] > d["budget"]:
            continue
        base = o["gain"] * scale - o["reserve"] * proof["budget"] - proof["capacity"][c]
        if i in prior and prior[i][0] != j:
            base -= change * scale
        if c:
            best[i] = max(best[i], base)
        else:
            for a, s in enumerate(d["staff"]):
                if (
                    o["region"] != s["region"]
                    or o["product"] not in s["skills"]
                    or o["minutes"] > s["minutes"]
                ):
                    continue
                profit = base - proof["staff"][a] * o["minutes"]
                if i in prior and prior[i][0] == j and prior[i][1] != a:
                    profit -= move * scale
                best[i] = max(best[i], profit)
    same(certificate["ceiling"], (price + sum(best)) // scale, "price certificate")


def _forecast(d, rows):
    offers = d["offers"]

    def sets(plan):
        return (
            {tuple(pair) for pair in plan},
            {j for j, _ in plan},
            {offers[j]["client"] for j, _ in plan},
        )

    old_pairs, old_lines, old = sets(d["prior"])
    pairs, lines, new = sets(rows)
    overlap = len(lines & old_lines)
    kept = len(pairs & old_pairs)
    barred = set(d["blocked"])
    changes = dict(
        kept=kept,
        moved=overlap - kept,
        changed=len(new & old) - overlap,
        dropped=len(old - new - barred),
        added=len(new - old),
        withdrawn=len(old & barred),
    )
    friction = sum(
        n * changes[k] for n, k in zip(d["penalties"], ("dropped", "changed", "moved"), strict=True)
    )
    gain = sum(offers[j]["gain"] for j in lines)
    portions = [0] * len(d["staff"])
    for j, a in rows:
        if a is not None:
            portions[a] += offers[j]["minutes"]
    return dict(
        gain=gain,
        friction=friction,
        score=gain - friction,
        changes=changes,
        reserve=sum(offers[j]["reserve"] for j in lines),
        usage=[sum(offers[j]["channel"] == c for j in lines) for c in range(3)],
        contacts=len(rows),
        loads=portions,
    )


def _ex_ante(d, policy):
    fields(
        policy,
        ("plans", "reference", "recommendation", "ceiling", "proof", "strategy", "rebuild"),
        "policy",
    )
    plans = policy["plans"]
    fields(plans, NAMES, "policy.plans")
    reset = dict(d, prior=[])
    rebuilt = policy["rebuild"]
    fields(rebuilt, ("score", "proof", "strategy", "ceiling", "status"), "rebuild")
    audit(reset, dict(rebuilt, rows=plans["rebuild"]))
    _upper(reset, rebuilt)
    totals = {}
    for name in NAMES:
        rows = plans[name]
        summary = _forecast(d, rows)
        score = summary["score"]
        audit(
            d,
            dict(
                rows=rows,
                score=score,
                proof=policy["proof"],
                ceiling=policy["ceiling"],
                status="BOUND_MET" if score == policy["ceiling"] else "FEASIBLE",
                strategy=policy["strategy"] if name == "candidate" else name,
            ),
        )
        if name in CONTROLS:
            same(rows, replay(d, name), name)
        totals[name] = summary
    _upper(d, policy)
    reference = max(NAMES[:-1], key=lambda k: totals[k]["score"])
    choice = "candidate" if totals["candidate"]["score"] > totals[reference]["score"] else reference
    same(policy["reference"], reference, "reference")
    same(policy["recommendation"], choice, "recommendation")
    return totals


def _pay(origin, truth):
    client = origin["id"]
    gross = dong((origin["raw_net"] + origin["expected"]) * float(truth["demand"][client]))
    paid = origin["cost"]
    if origin["product"] != 2 and truth["u"][client] >= 0.60:
        paid = origin["fee"]
    return gross, dong(paid)


def _check(book, record):
    fields(record, ("input_hash", "change", "policy", "methods"), "record")
    check_source(book)
    p = book["original"]
    audit(p, book["proposed"])
    _upper(p, book["proposed"])
    d = _apply(book, record["change"])
    payload = json.dumps(
        d, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    )
    same(record["input_hash"], sha256(payload.encode("utf-8")).hexdigest(), "input_hash")
    forecasts = _ex_ante(d, record["policy"])
    # Only now read the outcome draws. The same proposal always has the same
    # realization in all six plans, and each amount is rounded before summation.
    truth = make_world(d["n"], book["seed"])[1]
    methods = record["methods"]
    fields(methods, NAMES, "methods")
    ledger = {}
    for name, totals in forecasts.items():
        gross = spend = 0
        for j, _ in record["policy"]["plans"][name]:
            if j not in ledger:
                ledger[j] = _pay(book["source"]["offers"][j], truth)
            income, paid = ledger[j]
            if not 0 <= paid <= d["offers"][j]["reserve"]:
                raise ValueError("Line reservation")
            gross += income
            spend += paid
        if not 0 <= spend <= totals["reserve"] <= d["budget"]:
            raise ValueError("Campaign reservation")
        realized = gross - spend - totals["friction"]
        same(methods[name], dict(totals, gross=gross, spend=spend, realized=realized), name)


def inspect(book, record) -> None:
    """Return None on agreement, raise ValueError on malformed data or discrepancy."""
    try:
        _check(book, record)
    except ValueError:
        raise
    except (
        KeyError,
        IndexError,
        AttributeError,
        TypeError,
        ArithmeticError,
        AssertionError,
        RecursionError,
    ) as exc:
        raise ValueError(f"Malformed trial ({type(exc).__name__})") from exc
