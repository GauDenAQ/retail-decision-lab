"""Recompute settlements and resources without the P01/P07 or Studio ledgers."""

from collections import Counter
from math import fsum

import numpy as np

from .common import NOTICE, digest, need, same

FEES = (3.0, 0.70, 0.18)


def latent(seed):
    # Independent reconstruction of stream 2 in retail_lab.world.
    r = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(2,)))
    drift = r.normal(0, 0.095)
    demand = np.clip(np.exp(r.normal(drift - 0.27**2 / 2, 0.27, 1000)), 0.3, 2.0)
    r.standard_normal(2000)
    return demand, r.random(1000)


def settle(market, draw, selection):
    demand, u = draw
    channel = Counter()
    staff = Counter()
    clients = set()
    benefits, fees, costs, paid, reserved = [], [], [], [], []
    for j, agent in selection:
        need(type(j) is int and 0 <= j < len(market["offers"]), "offer")
        i, k, c, area, v, e, day, end = market["offers"][j]
        need(type(i) is int and i not in clients and 0 <= i < 1000, "client")
        need(market["consent"][i] is True and market["recent"][i] < 2, "contact")
        need(0 <= day < end <= 30 and k in range(3) and c in range(3), "window")
        need(k != 2 or c == 0, "review channel")
        need(e >= 0 and v >= 0, "cost")
        if c == 0:
            need(type(agent) is int and 0 <= agent < len(market["staff"]), "agent")
            need(agent % 4 == area and (k != 2 or agent % 3 != 1), "region or skill")
            staff[agent] += (12, 16, 20)[k]
        else:
            need(agent is None, "no agent")
        clients.add(i)
        channel[c] += 1
        cap = e if k == 2 else e * 5 / 3
        benefits.append((v + e) * demand[i])
        fees.append(FEES[c])
        costs.append(e)
        reserved.append(cap)
        paid.append(cap if k == 2 or u[i] < 0.6 else 0.0)
    contact = fsum(fees)
    actual = contact + fsum(paid)
    reserve = contact + fsum(reserved)
    peak = max(staff.values(), default=0)
    need(peak <= 60 and all(channel[k] <= b for k, b in enumerate((100, 150, 170))), "capacity")
    need(actual <= reserve + 1e-8 and reserve <= 1650 + 1e-8, "budget")
    forecast = fsum(market["offers"][j][4] for j, _ in selection) - contact
    return dict(
        score=fsum(benefits) - actual,
        spend=actual,
        forecast=forecast,
        reserve=reserve,
        expected_cost=contact + fsum(costs),
        contacts=len(clients),
        calls=channel[0],
        peak_load=peak / 60,
        minutes=sum(staff.values()),
        unfilled_capacity=60 * len(market["staff"]) - sum(staff.values()),
        violations=0,
        conflicts=0,
    )


def ledger(record, compact=None):
    need(record["disclaimer"] == NOTICE and record["unit"] == "nghìn đồng / 30 ngày", "units")
    market = record["market"]
    h = digest(market)
    need(h == record["input_hash"], "market")
    need(market["budget"] == 1650 and market["capacities"] == [100, 150, 170], "limits")
    people = [
        dict(region=j % 4, skills=[0, 1] if j % 3 == 1 else [0, 1, 2], minutes=60)
        for j in range(40 if record["scenario"] == "base" else 4)
    ]
    need(market["staff"] == people and record["n"] == 1000, "headcount")
    r = latent(record["seed"])
    values = {}
    for name, rows in record["decisions"].items():
        value = settle(market, r, rows)
        same(record["methods"][name], value, name)
        values[name] = value["forecast"]
        if compact is not None:
            need(digest([h, name, rows]) == record["decision_hashes"][name], "identity")
            if name in ("original", "candidate"):
                item = compact[name]
                fields = {k: value[k] for k in ("forecast", "score", "reserve", "spend", "calls")}
                same(item, fields, "compact:" + name)
                need(
                    digest(rows) == item["decision_hash"]
                    and digest(sorted(j for j, _ in rows)) == item["offers_hash"],
                    "selection",
                )
    need(abs(values["reference"] - max(values["baseline"], values["feedback"])) < 1e-7, "reference")
    if compact is not None:
        need(h == compact["input_hash"] and digest(record) == compact["record_hash"], "record hash")
        need(record["decision_hashes"]["reference"] == compact["reference_hash"], "fallback hash")
        for name in ("original", "candidate"):
            proof = record["proofs"][name]
            need(proof["reason"] == compact[name]["status"], "stop category")
            if proof["reason"] == "solved":
                need(values[name] + 1e-7 >= max(values.values()), "better feasible peer")
            if proof["reason"] == "safety_stop":
                need(record["decisions"][name] == record["decisions"]["reference"], "fallback")
    return len(values)
