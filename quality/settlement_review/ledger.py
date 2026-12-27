"""Reconcile decisions without calling the campaign code, solvers or settlement."""
from __future__ import annotations

from collections import Counter
from math import fsum

from .inputs import SOURCES, keys, need, number, same

VALID = ("OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE")
EPS = 1e-8
PLANS = ("repaired", "joint")


def seconds(value, path):
    need(type(value) is float and value >= 0 and number(value), path)
    return value


def selection(d, indices, path, calls=False):
    """Check a pre-staffing allocation, including proposals later put on hold."""
    offers = d["offers"]
    need(type(indices) is list and len(indices) <= d["n"], path)
    need(all(type(j) is int and 0 <= j < len(offers) for j in indices), path + ".index")
    picked = [offers[j] for j in indices]
    need(all(o["value"] > 0 and (not calls or o["channel"] == 0) for o in picked),
         path + ".eligible")
    counts = Counter(o["id"] for o in picked)
    conflicts = sum(v >= 2 for v in counts.values())
    need(conflicts == 0, path + ".duplicate_client")
    channels = Counter(o["channel"] for o in picked)
    need(all(channels[c] <= limit for c, limit in enumerate(d["capacities"])),
         path + ".capacity")
    need(fsum(o["cost"] for o in picked) <= d["budget"] + EPS, path + ".budget")
    return picked, conflicts


def initial(d, raw):
    """Per-source allocations can collide with one another. Replay the repair."""
    keys(raw, ("proposals", "distinct", "duplicates", "conflict_rate", "indices",
               "wall_s", "status", "feasible_comparator"), "independent")
    keys(raw["status"], SOURCES, "independent.status")
    ids = raw["indices"]
    offers = d["offers"]
    need(type(ids) is list and len(ids) <= 3 * d["n"] and
         all(type(j) is int and 0 <= j < len(offers) for j in ids), "independent.indices")
    by_source = []
    for pid in SOURCES:
        need(raw["status"][pid] in VALID, "independent.status." + pid)
        subset = [j for j in ids if offers[j]["source"] == pid]
        selection(d, subset, "independent." + pid)
        by_source.extend(subset)
    same(ids, by_source, "independent.order")
    frequencies = Counter(offers[j]["id"] for j in ids)
    conflicts = sum(count > 1 for count in frequencies.values())
    totals = dict(proposals=len(ids), distinct=len(frequencies), duplicates=conflicts,
                  conflict_rate=conflicts / max(1, len(frequencies)), feasible_comparator=False,
                  status=raw["status"], wall_s=seconds(raw["wall_s"], "independent.wall_s"))
    same(raw, dict(totals, indices=ids), "independent")
    chosen = []
    used = set()
    cash = d["budget"]
    slots = d["capacities"].copy()
    for j in sorted(ids, key=lambda k: (-offers[k]["value"], k)):
        o = offers[j]
        i, ch = o["id"], o["channel"]
        if i not in used and slots[ch] and o["cost"] <= cash:
            chosen.append(j)
            used.add(i)
            slots[ch] -= 1
            cash -= o["cost"]
    return totals, chosen


def rounds(d, plan, scheduled, pending, forecast):
    history = plan["attempts"]
    need(type(history) is list and 1 <= len(history) <= d["rounds"], "joint.attempts")
    blocked = set()
    best = None
    for k, trial in enumerate(history, 1):
        path = f"joint.attempts[{k-1}]"
        keys(trial, ("iteration", "status", "selected", "unassigned", "net", "reason"), path)
        same(trial["iteration"], k, path + ".iteration")
        need(trial["status"] in VALID, path + ".status")
        left = trial["unassigned"]
        selection(d, left, path + ".unassigned", calls=True)
        need(not blocked.intersection(left), path + ".blocked")
        count = trial["selected"]
        need(type(count) is int and len(left) <= count <= min(d["n"], sum(d["capacities"]),
             len(d["offers"]) - len(blocked)), path + ".selected")
        value = trial["net"]
        need(type(value) is float and number(value) and value >= 0
             and (value == 0) == (count == len(left)), path + ".net")
        same(trial["reason"], "staff capacity or skill" if left else "scheduled", path + ".reason")
        need((k < len(history)) == (bool(left) and k < d["rounds"]), path + ".stop")
        if best is None or value > best["net"]:
            best = trial
        if k == plan["iteration"]:
            need(not blocked.intersection(scheduled), path + ".reused")
            same(left, pending, path + ".unassigned")
            same(count, len(scheduled) + len(pending), path + ".selected")
            same(value, forecast, path + ".net")
        blocked.update(left)
    same(plan["iteration"], best["iteration"], "joint.iteration")


def cash(offer, demand, draw):
    """Gross contribution and paid amount, both in thousand VND."""
    fee, expected = offer["fee"], offer["expected"]
    if offer["source"] == "P04":
        paid = expected
    else:
        paid = expected / .6 if draw < .6 else 0.
    return (offer["raw_net"] + expected) * demand, fee + paid


def ledger(d, truth, name, plan, *, repaired_order=None, public=False):
    fields = ["rows", "contacts", "net", "reserve", "expected_cost", "channel_load", "minutes",
              "peak_load", "remaining_conflicts", "unscheduled", "wall_s", "violations"]
    if name == "joint":
        fields.extend(("iteration", "attempts"))
    if not public:
        fields.extend(("simulated_spend", "simulated_net"))
    keys(plan, fields, name)
    rows, pending = plan["rows"], plan["unscheduled"]
    need(type(rows) is list and len(rows) <= d["n"], name + ".rows")
    for i, row in enumerate(rows):
        keys(row, ("id", "offer", "staff", "value", "fee"), f"{name}.rows[{i}]")
    indices = [r["offer"] for r in rows]
    selected, conflicts = selection(d, indices, name + ".rows")
    selection(d, pending, name + ".unscheduled", calls=True)
    selection(d, indices + pending, name + ".before_staff")
    if repaired_order is not None:
        skipped = set(pending)
        same(pending, [j for j in repaired_order if j in skipped], name + ".unscheduled")
        same(indices, [j for j in repaired_order if j not in skipped], name + ".repair")
    minutes = [0] * len(d["staff"])
    load = [0, 0, 0]
    gross, spent = [], []
    for i, (row, o) in enumerate(zip(rows, selected)):
        path = f"{name}.rows[{i}]"
        client, ch, person = o["id"], o["channel"], row["staff"]
        same(row["id"], client, path + ".id")
        same(row["value"], o["raw_net"] - o["fee"], path + ".value")
        same(row["fee"], o["fee"], path + ".fee")
        if ch == 0:
            need(type(person) is int and 0 <= person < len(minutes), path + ".staff")
            worker = d["staff"][person]
            minutes[person] += o["minutes"]
            need(worker["region"] == o["region"] and o["product"] in worker["skills"]
                 and minutes[person] <= worker["minutes"], path + ".assignment")
        else:
            need(person is None, path + ".staff")
        load[ch] += 1
        g, s = cash(o, float(truth["demand"][client]), float(truth["u"][client]))
        gross.append(g)
        spent.append(s)
    actual = fsum(spent)
    reserve = fsum(o["cost"] for o in selected)
    expected = fsum(o["expected"] + o["fee"] for o in selected)
    need(0 <= actual <= reserve + EPS and 0 <= expected <= reserve + EPS, name + ".cash")
    forecast = fsum(o["raw_net"] - o["fee"] for o in selected)
    totals = dict(contacts=len(indices), net=forecast, reserve=reserve, expected_cost=expected,
                  channel_load=load, remaining_conflicts=conflicts, violations=0,
                  peak_load=max(minutes, default=0) / 60,
                  wall_s=seconds(plan["wall_s"], name + ".wall_s"))
    same(plan["minutes"], minutes, name + ".minutes")
    if name == "joint":
        rounds(d, plan, indices, pending, forecast)
        totals["iteration"] = plan["iteration"]
    totals.update(simulated_spend=actual, simulated_net=fsum(gross) - actual)
    for field, value in totals.items():
        if not (public and field.startswith("simulated_")):
            same(plan[field], value, f"{name}.{field}")
    return totals


def compare(d, truth, decisions, *, public=False):
    keys(decisions, PLANS if public else (*PLANS, "independent", "preferred"), "decisions")
    totals, order = {}, None
    if not public:
        totals["independent"], order = initial(d, decisions["independent"])
    for name in PLANS:
        totals[name] = ledger(d, truth, name, decisions[name], public=public,
                              repaired_order=order if name == "repaired" else None)
    delta = totals["joint"]["net"] - totals["repaired"]["net"]
    preferred = "joint" if delta >= 0 else "repaired"
    if not public:
        same(decisions["preferred"], preferred, "decisions.preferred")
    totals.update(delta=delta, preferred=preferred, preferred_net=totals[preferred]["net"])
    return totals
