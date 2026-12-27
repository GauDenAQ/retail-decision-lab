"""Convert eligible P02–04 proposals into a campaign. Never expose outcome draws to a planner."""

from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_EVEN
from hashlib import sha256
from json import dumps

import lab  # noqa: F401 - register the source tree without editing the frozen core
from retail_lab.integrated import build, check
from retail_lab.world import make_world

SCENARIO = {
    "absence": (100, 1, 0),
    "withdrawals": (100, 0, 10),
    "contraction": (75, 0, 0),
    "combined": (80, 1, 6),
}
COSTS = [600, 200, 50]
SIZE = {"smoke": (80, 4), "small": (1000, 8), "standard": (10000, 80)}


def canonical(obj):
    return dumps(
        obj, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False
    ).encode()


def stamp(obj):
    return sha256(canonical(obj)).hexdigest()


def money(v, *, up=False):
    return int(
        (Decimal(str(v)) * 1000).to_integral_value(
            rounding=ROUND_CEILING if up else ROUND_HALF_EVEN
        )
    )


def eligible(seed, profile="small"):
    """Only return planning inputs, plus a private map used for display and replay."""
    if type(seed) is not int or not 0 <= seed < 2**31 or profile not in SIZE:
        raise ValueError("Invalid campaign parameters")
    n, k = SIZE[profile]
    source = build(profile, seed, dict(staff_pct=100 * k / n))
    if len(source["staff"]) != k or source["n"] != n:
        raise ValueError("Upstream population differs")
    offers = []
    for a in source["offers"]:
        i = a["id"]
        if (
            not source["consent"][i]
            or source["recent"][i] >= 2
            or a["source"] != f"P0{2 + a['product']}"
            or a["channel"] not in a["allowed"]
            or not 0 <= a["day"] < a["expires"] <= 30
            or a["reason"] is not None
            or (a["product"] == 2 and (a["channel"] or "rà soát" not in a["label"]))
        ):
            raise ValueError("Upstream policy violation")
        offers.append(
            dict(
                client=i,
                product=a["product"],
                region=a["region"],
                channel=a["channel"],
                minutes=a["minutes"],
                gain=money(a["value"]),
                reserve=money(a["cost"], up=True),
            )
        )
    problem = dict(
        n=n,
        budget=money(source["budget"]),
        capacity=source["capacities"][:],
        staff=deepcopy(source["staff"]),
        offers=offers,
        prior=[],
        blocked=[],
        penalties=COSTS[:],
    )
    return problem, source


def ordering(size, seed, stream):
    # Domain-separated deterministic priorities. Independent of assignments, prices and outcomes.
    def key(i):
        return sha256(f"redispatch/{stream}/{seed}/{i}".encode("ascii")).digest()

    return sorted(range(size), key=key)


def revise(original, prior, *, pct=100, absent=(), blocked=(), penalties=None):
    """Apply an operational change to an immutable original book."""
    if type(pct) is not int or not 0 <= pct <= 100:
        raise ValueError("Budget must be a whole share of the original envelope")
    for data, limit in ((absent, len(original["staff"])), (blocked, original["n"])):
        if (
            type(data) not in (list, tuple)
            or any(type(i) is not int or not 0 <= i < limit for i in data)
            or len(set(data)) != len(data)
        ):
            raise ValueError("Invalid or duplicate staff or case code")
    if original["prior"] or original["blocked"]:
        raise ValueError("Apply each revision to the same original book")
    d = deepcopy(original)
    d["budget"] = d["budget"] * pct // 100
    d["prior"] = deepcopy(prior)
    d["blocked"] = sorted(blocked)
    if penalties is not None:
        d["penalties"] = deepcopy(penalties)
    for i in absent:
        d["staff"][i]["minutes"] = 0
    return d


def change_set(scenario, n, seed):
    if scenario not in SCENARIO:
        raise ValueError("Unexpected scenario")
    pct, absent, withdraw = SCENARIO[scenario]
    k = next(staff for size, staff in SIZE.values() if size == n)
    return dict(
        pct=pct,
        absent=sorted(ordering(k, seed, "staff")[:absent]),
        blocked=sorted(ordering(n, seed, "withdraw")[: n * withdraw // 100]),
    )


def movements(d, rows):
    """Classify each client exactly once, including compulsory removals and new assignments."""
    offers = d["offers"]
    old = {offers[j]["client"]: (j, a) for j, a in d["prior"]}
    new = {offers[j]["client"]: (j, a) for j, a in rows}
    stopped = set(d["blocked"])
    delta = {}
    for i in sorted(old.keys() | new.keys()):
        if i in stopped:
            if i in new:
                raise ValueError("Blocked customer in plan")
            event = "withdrawn"
        elif i not in old:
            event = "added"
        elif i not in new:
            event = "dropped"
        elif old[i][0] != new[i][0]:
            event = "changed"
        elif old[i][1] != new[i][1]:
            event = "moved"
        else:
            event = "kept"
        delta[i] = event
    return delta


def overview(d, rows):
    charges = dict(zip(("dropped", "changed", "moved"), d["penalties"]))
    counts = Counter(movements(d, rows).values())
    friction = sum(counts[k] * v for k, v in charges.items())
    gain = reserve = 0
    usage = [0, 0, 0]
    loads = [0] * len(d["staff"])
    for j, a in rows:
        o = d["offers"][j]
        gain += o["gain"]
        reserve += o["reserve"]
        usage[o["channel"]] += 1
        if a is not None:
            loads[a] += o["minutes"]
    return dict(
        changes={
            k: counts[k] for k in ("kept", "moved", "changed", "dropped", "added", "withdrawn")
        },
        friction=friction,
        gain=gain,
        score=gain - friction,
        reserve=reserve,
        contacts=len(rows),
        usage=usage,
        loads=loads,
    )


def source_check(problem, source, rows):
    """Send a nominal ledger back through the original integrated campaign controls."""
    from math import fsum

    data = dict(
        source,
        budget=problem["budget"] / 1000,
        capacities=problem["capacity"],
        staff=problem["staff"],
        consent=source["consent"][:],
    )
    for i in problem["blocked"]:
        data["consent"][i] = False
    offers = [source["offers"][j] for j, _ in rows]
    ledger = [
        dict(id=o["id"], offer=j, staff=a, value=o["value"], fee=o["fee"])
        for (j, a), o in zip(rows, offers)
    ]
    totals = overview(problem, rows)
    rejected = check(
        data,
        dict(
            rows=ledger,
            minutes=totals["loads"],
            channel_load=totals["usage"],
            contacts=len(rows),
            reserve=fsum(o["cost"] for o in offers),
            expected_cost=fsum(o["expected"] + o["fee"] for o in offers),
            net=fsum(o["value"] for o in offers),
        ),
    )
    if rejected:
        raise ValueError(f"Upstream ledger failed: {rejected[:3]}")


def settle_plans(seed, problem, source, plans):
    """Called once, after finalizing all alternatives. Match 30-day settlement, rounded per row."""
    for rows in plans.values():
        source_check(problem, source, rows)
    _, truth = make_world(problem["n"], seed)
    scores = {}
    for name, rows in plans.items():
        spend = gross = 0
        for j, _ in rows:
            o = source["offers"][j]
            i = o["id"]
            full = o["product"] == 2 or truth["u"][i] < 0.6
            spend += money(o["cost"] if full else o["fee"])
            gross += money((o["raw_net"] + o["expected"]) * truth["demand"][i])
        totals = overview(problem, rows)
        if spend > totals["reserve"] or totals["reserve"] > problem["budget"]:
            raise ValueError("Reservation inconsistent with settlement")
        scores[name] = dict(
            **totals, gross=gross, spend=spend, realized=gross - spend - totals["friction"]
        )
    return scores
