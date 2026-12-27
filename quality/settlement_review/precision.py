"""Proof of the tiny P03 fixture and repricing of the two committed actions.

This code never changes the linked files and never calls a project optimizer.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date
from decimal import Decimal, localcontext
import math
import struct

from .inputs import need, same
from .ledger import PLANS, compare


def bits(value):
    return int.from_bytes(struct.pack(">d",value), "big")


def restore(values, steps):
    need(len(values) == len(steps) == 117 and set(steps) <= set("01234"), "step sequence")
    def moved(value, step):
        code = bits(float.fromhex(value))+int(step)-2
        return struct.unpack(">d",code.to_bytes(8,"big"))[0].hex()
    return {x:moved(y,s) for (x,y),s in zip(values.items(),steps)}


def exp_error(values):
    """Independent decimal diagnostic, not an admission criterion for a new bit pattern."""
    with localcontext() as ctx:
        ctx.prec = 90
        distances = []
        for x,y in values.items():
            exact = Decimal.from_float(float.fromhex(x)).exp()-1
            distances.append(abs(bits(float(exact))-bits(float.fromhex(y))))
    return max(distances)


def repriced(data, values):
    """Rebuild all choices independently, including the actual day count in this fixture."""
    groups = {}
    for c in data["clients"]:
        groups.setdefault(c["group"],[]).append(c)
    quotes, choices, seen = {}, [], set()
    for g,clients in sorted(groups.items()):
        for term in data["terms"]:
            m = term["months"]
            for bp in data["levels"]:
                values_k, costs, reserves = [], [], []
                for c in clients:
                    key = (-bp*(c["elasticity"]*term["fit"])).hex()
                    seen.add(key)
                    response = float.fromhex(values[key])
                    p = c["p0"]
                    after = p-(1.-p)*response
                    first = date.fromisoformat(c["maturity"])
                    years, month = divmod(first.month+m-1,12)
                    # The dates in this fixture all admit the original day of month.
                    days = (date(first.year+years,month+1,first.day)-first).days
                    factor = days/(10000*data["basis"])
                    extra = c["principal"]*(after-p)
                    displaced = min(c["balance"],max(0.,extra)*c["shift"])
                    reserve = c["principal"]*bp*factor
                    cost = reserve*after
                    value = (extra-displaced)*term["spread_bp"]*factor-cost
                    reserves.append(reserve)
                    costs.append(cost)
                    values_k.append(value)
                    quotes[c["id"],m,bp] = (value,cost,days)
                choices.append(dict(group=g,months=m,bp=bp,
                                    principal=math.fsum(c["principal"] for c in clients),
                                    value=math.fsum(values_k),cost=math.fsum(costs),
                                    reserve=math.fsum(reserves)))
    need(seen == set(values) and len(seen)==117 and len(choices)==72,"quote domain")
    return dict(data,choices=choices),quotes


def certify(data, policy):
    """Exact dyadic sums of the archived binary64 data. Keep the two best feasible menus.

    Suppress infeasible individual terms. Upper-bound each remaining branch by a sum
    of group maxima, temporarily dropping every budget constraint. No numeric tolerance.
    """
    fields = ("value","reserve","principal")
    caps = {t["months"]:t["cap"] for t in data["terms"]}
    limits = [data["budget"],*caps.values()]
    values = limits + [q[k] for q in data["choices"] for k in fields]
    denominator = max(x.as_integer_ratio()[1] for x in values)
    def money(x):
        n,d = x.as_integer_ratio()
        return n*(denominator//d)
    limit = money(data["budget"])
    caps = {k:money(v) for k,v in caps.items()}
    groups = {}
    for q in data["choices"]:
        term, g = q["months"], q["group"]
        values = groups.setdefault(g,[])
        val, reserve, amount = (money(q[k]) for k in fields)
        need(val > 0 and reserve > 0 and amount > 0, "fixture sign")
        if amount <= caps[term] and reserve <= limit:
            values.append((val,reserve,amount,(g,term,q["bp"])))
    stacks = [sorted(bucket,reverse=True) for bucket in groups.values() if bucket]
    stacks.sort(key=lambda stack:-stack[0][0])
    bound = [sum(layer[0][0] for layer in stacks[i:]) for i in range(len(stacks)+1)]
    winners = []
    examined = 0

    def visit(i, gain, spend, room, chosen):
        nonlocal examined
        examined += 1
        if len(winners)==2 and gain+bound[i] <= winners[1][0]:
            return
        if i==len(stacks):
            winners.append((gain,sorted(chosen)))
            winners.sort(reverse=True)
            del winners[2:]
            return
        for value, cost, principal, identity in stacks[i]:
            term = identity[1]
            if cost+spend > limit or principal > room[term]:
                continue
            room[term] -= principal
            visit(i+1,gain+value,spend+cost,room,chosen+[identity])
            room[term] += principal
        visit(i+1,gain,spend,room,chosen)

    visit(0,0,0,caps,[])
    (best,rows),(second,_) = winners
    need(best > second,"not uniquely separated")
    same(policy["rows"],[dict(group=g,months=m,bp=b) for g,m,b in rows],"P03 action")
    return dict(objective=best/denominator,runner_up=second/denominator,
                separation=(best-second)/denominator,nodes=examined)


def proposals(base, world, data, quotes):
    """Construct the P03 portion from individual cash flows and channel primitives."""
    selected = {a["group"]:a for a in base["upstream"]["P03"]["policy"]["rows"]}
    expected = {}
    for c in data["clients"]:
        if c["group"] not in selected:
            continue
        r = selected[c["group"]]
        i = c["id"]
        gross, payment,days = quotes[i,r["months"],r["bp"]]
        factor = min(days,30)/days
        need(gross > 0 and c["consent"] and c["recent"]<2 and c["day"] > 0,
             "nonpositive or excluded P03 quote")
        digital = float(world["digital"][i])
        for ch in range(3 if digital >= .35 else 2):
            weight = [1.,.67,.45+digital/2][ch]
            fee = [3.,.7,.18][ch]
            raw = gross*factor*weight
            paid = payment*factor*weight
            expected[i,ch] = dict(raw_net=raw,value=raw-fee,cost=paid/.6+fee,expected=paid)
    result = deepcopy(base)
    for row in result["offers"]:
        if row["source"] == "P03":
            row.update(expected.pop((row["id"],row["channel"])))
    need(not expected,"unlisted proposal")
    return result


def fixed_actions(data, truth, frozen):
    """Do not change any IDs, order, contact channel, assignment or iteration."""
    copy = deepcopy(frozen)
    need(len(copy["joint"]["attempts"])==1 and copy["joint"]["iteration"]==1,
         "fixture iteration")
    for name in PLANS:
        plan = copy[name]
        chosen = [data["offers"][r["offer"]] for r in plan["rows"]]
        for row,o in zip(plan["rows"],chosen):
            row["value"] = o["value"]
        plan["net"] = math.fsum(o["value"] for o in chosen)
        plan["reserve"] = math.fsum(o["cost"] for o in chosen)
        plan["expected_cost"] = math.fsum(o["expected"]+o["fee"] for o in chosen)
    copy["joint"]["attempts"][0]["net"] = copy["joint"]["net"]
    totals = compare(data,truth,copy,public=True)
    for name in PLANS:
        items = [data["offers"][r["offer"]] for r in frozen[name]["rows"]]
        actual = math.fsum(o["cost"] if o["source"]=="P04" or truth["u"][o["id"]] < .6
                           else o["fee"] for o in items)
        gross = math.fsum((o["raw_net"]+o["expected"])*float(truth["demand"][o["id"]])
                          for o in items)
        same([actual,gross-actual],[totals[name]["simulated_spend"],totals[name]["simulated_net"]],
             name+".independent_cash")
        need(actual <= totals[name]["reserve"] <= data["budget"], "strict budget")
    return totals
