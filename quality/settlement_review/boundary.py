"""Independent archive and native proofs, limited to the published seed and two schedules."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json

from . import review, market_profile
from .inputs import (CORE, DISCLAIMER, ROOT, decode, dump, need, rebuild, same)
from .ledger import PLANS, compare
from .precision import bits, certify, exp_error, fixed_actions, proposals, repriced

PARAMS = dict(budget_each=7,staff_pct=10)


def proof_hash(obj):
    return sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),
                             allow_nan=False).encode()).hexdigest()


def pinned():
    review.public_file(ROOT/"tests/independent/test_integrated.py",review.RECIPE_SHA)
    record = decode(review.public_file(review.PUBLIC/"review.json",review.REVIEW_SHA),"review")
    same(record["code_hash"],CORE,"review.code_hash")
    def original(key):
        name = "linked_"+key+".json"
        return decode(review.public_file(review.PUBLIC/name,record["artifacts_sha256"][name]),name)
    return original("input"),{key:original(key) for key in PLANS}


def figures(data,truth,plans,ref=False):
    totals = compare(data,truth,plans,public=True) if ref else fixed_actions(data,truth,plans)
    return review.result("public_reconstruction","smoke",98001,PARAMS,data,totals)["figures"]


def diff_money(before, after, path=""):
    """Every non-money field is exact. Reject any change in VND rounding or economic sign."""
    same(type(after).__name__, type(before).__name__, path+".type")
    if isinstance(before,dict):
        same(sorted(before),sorted(after),path+".fields")
        for key,value in before.items():
            yield from diff_money(value,after[key],path+"."+key)
    elif isinstance(before,list):
        same(len(before),len(after),path+".count")
        for i,(a,b) in enumerate(zip(before,after)):
            yield from diff_money(a,b,f"{path}[{i}]")
    elif isinstance(before,float) and bits(before) != bits(after):
        field = path.rsplit(".",1)[-1]
        need(field in ("value","cost","raw_net","expected","net","preferred_net","reserve",
                       "expected_cost","simulated_spend","simulated_net","delta","objective",
                       "runner_up","separation","gross"),"nonmonetary change "+path)
        def rounded_vnd(x):
            return (Decimal.from_float(x)*1000).to_integral_value(rounding=ROUND_HALF_UP)
        need(before*after > 0 and rounded_vnd(before) == rounded_vnd(after), "VND or sign "+path)
        yield [path,before,after,abs(bits(after)-bits(before))]
    else:
        same(after,before,path)


def differences(before, after):
    fields = list(diff_money(before,after))
    return dict(count=len(fields),max_abs_k=max((abs(a-b) for _,a,b,u in fields),default=0.),
                max_bit_steps=max((u for _,a,b,u in fields),default=0),fields=fields)


def reference_proof(products,world,truth,archive,exp,expected):
    """Recover the exact historical P03 input without substituting it for the host calculation."""
    data,plans = archive
    old,quotes = repriced(products["P03"],exp)
    policy = data["upstream"]["P03"]["policy"]
    nominal = certify(old,policy)
    same(data["upstream"]["P03"]["input_sha256"],sha256(dump(old)).hexdigest(),"old P03")
    same([policy[k] for k in ("status","objective","bound","gap")],
         ["OPTIMAL",nominal["objective"],nominal["objective"],0.0],"old objective")
    same(proposals(data,world,old,quotes),data,"old proposals")
    same(market_profile.project(products["P02"],data,world,"Windows"),data,"old P02 offers")
    totals = figures(data,truth,plans,True)
    same(totals,expected["figures"],"old settlement")
    same(fixed_actions(data,truth,plans),compare(data,truth,plans,public=True),"old values")
    return old,nominal,totals


def native_proof(products,world,truth,archive,exp,prior):
    """Recompute all P03 choices and both schedules at local values, with their IDs held fixed."""
    old,nominal,archived_totals = prior
    saved,plans = archive
    fresh,quotes = repriced(products["P03"],exp)
    same(products["P03"],fresh,"recomputed P03")
    policy = saved["upstream"]["P03"]["policy"]
    best = certify(fresh,policy)
    local = proposals(saved,world,fresh,quotes)
    local = market_profile.project(products["P02"],local,world,market_profile.kind(truth))
    adjusted = local["upstream"]["P03"]
    adjusted["input_sha256"] = sha256(dump(fresh)).hexdigest()
    adjusted["policy"].update(objective=best["objective"],bound=best["objective"])
    # Directed, exact arithmetic using our independent channel prices. No epsilon on the hashes.
    local_totals = figures(local,truth,plans)
    need(archived_totals["preferred"] == local_totals["preferred"] == "joint"
         and local_totals["joint"]["simulated_net"] < local_totals["repaired"]["simulated_net"],
         "preference change")
    changes = dict(choices=differences(old["choices"],fresh["choices"]),
                   offers=differences(saved["offers"],local["offers"]),
                   certificate=differences(nominal,best),
                   ledger=differences(archived_totals,local_totals))
    impacted = [j for j,(a,b) in enumerate(zip(saved["offers"],local["offers"])) if a!=b]
    hit = {name:[r["offer"] for r in plans[name]["rows"] if r["offer"] in impacted] for name in PLANS}
    actions = {k:[[r["id"],r["offer"],r["staff"]] for r in plans[k]["rows"]] for k in PLANS}
    diagnostics = dict(changes=changes,affected_offers=impacted,affected_selected=hit,
                       action_sha256=proof_hash(actions),local_objective=best,
                       local_figures=local_totals,exp_decimal_steps=exp_error(exp))
    stamp = proof_hash([old,fresh,local,plans,diagnostics])
    return local,stamp,diagnostics


def validate_channels(local):
    """Apply the unmodified verifier to a separate, independently synthesized native projection."""
    data,truth = rebuild(local,"smoke",98001,PARAMS)
    same(data["offers"],local["offers"],"local channels")
    return truth


def per_contact(data, truth, plans):
    """Separate gross, payment and net; a sum can hide a changed term."""
    out = {}
    for name in PLANS:
        details = {}
        for row in plans[name]["rows"]:
            o = data["offers"][row["offer"]]
            i = row["id"]
            paid = o["cost"] if o["source"]=="P04" or truth["u"][i] < .6 else o["fee"]
            gross = (o["raw_net"]+o["expected"])*float(truth["demand"][i])
            details[str(row["offer"])] = dict(net=o["value"],reserve=o["cost"],
                                              expected_cost=o["fee"]+o["expected"],gross=gross,
                                              simulated_spend=paid,simulated_net=gross-paid)
        out[name] = details
    return out


def contact_changes(saved, local, original_truth, current_truth, plans):
    a = per_contact(saved,original_truth,plans)
    b = per_contact(local,current_truth,plans)
    changes = differences(a,b)
    return proof_hash([a,b]),changes
