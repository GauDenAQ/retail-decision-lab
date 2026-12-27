"""P13-style API. All decisions for a seed start from one set of commitments."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from hashlib import sha256
import time

import numpy as np
from pilots.refill import engine, policy, spec
from projects.P13 import model
from . import ADAPTIVE, COHORT, METHODS, NOTICE, SCENES, STAGES
from . import bound, planner, scoring

ROOT = Path(__file__).resolve().parent


def seeds(phase):
    text = (ROOT/"cohort.json").read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != COHORT or phase not in ("development","evaluation"):
        raise ValueError("Unregistered seed file or phase")
    return tuple(json.loads(text)[phase])


def group(seed):
    if type(seed) is int:
        for phase in ("development","evaluation"):
            if seed in seeds(phase):
                return phase
    raise ValueError("Only assigned synthetic seeds are supported")


def triples(rows):
    return [[r["id"],r["day"],r["target"]] for r in rows]


def commit(data):
    forecast, initial = policy.initial(data)
    initial["periodic"] = model.baseline(data,{})["rows"]
    digest = spec.digest(data,ordered=True)
    commitments = {}
    for key in METHODS:
        src = "reference" if key in ADAPTIVE else key
        commitments[key] = spec.digest(["P13/opening/v1",digest,key,src,triples(initial[src])])
    return forecast,initial,commitments


def follow(data,forecast,first,key,demand,memo=None):
    pending = first
    stock = np.array(data["initial"])
    ledger = []
    marks = []
    prior = None
    for t,u in zip(STAGES,STAGES[1:]):
        available = data["visits"]-len(ledger)
        factor, evidence = 1.,None
        view = data["initial"] if t==0 else [prior.available.tolist(),prior.served.tolist()]
        stamp = spec.digest(view)
        if t and key in ADAPTIVE:
            tag = (key,t,stamp,available,spec.digest(triples(pending)))
            if memo is not None and tag in memo:
                pending,factor,evidence = deepcopy(memo[tag])
            else:
                pending,factor,evidence = planner.revise(data,forecast,key,t,prior,available,pending)
                if memo is not None:
                    memo[tag] = pending,factor,evidence
        if len(pending)>available or any(r["day"]<t for r in pending):
            raise ValueError("Insufficient quota or late commitment")
        current = [r for r in pending if r["day"]<u]
        ledger.extend(current)
        pending = [r for r in pending if r["day"]>=u]
        # Store each entire proposed suffix, not just a forecast hash.
        marks.append(dict(day=t,remaining=available,observed=stamp,committed=spec.digest(triples(current)),
                          factor=factor,proposal=triples(current+pending),pricing=evidence))
        actual = model._book(data,current)[:,t:u]
        prior = engine.observe(stock,actual,demand[:,t:u])
        stock = prior.available[:,-1]-prior.served[:,-1]
    return triples(ledger),marks


def add(stats,key,start):
    if stats is not None:
        stats[key] = stats.get(key,0.) + time.perf_counter()-start


def _build(seed,names,stats=None):
    phase = group(seed)
    start = time.perf_counter()
    data,rng = spec.public(seed)
    forecast,initial,signatures = commit(data)
    add(stats,"opening_s",start)
    result = {}
    memo = {} # Seed-local. Only identical decisions with identical observable input share work.
    for name in names:
        spec.check(seed,name)
        meta = spec.header(data,seed,name)
        meta.update(phase=phase,explanation=(
            "Điểm gốc P13 bằng âm tổng chi phí trước phí sửa lịch, gồm phạt tồn cuối kỳ. "
            "Chi phí chính operating_k tính phí sửa, tách phạt tồn cuối. "
            "Mức phục vụ tính trên cầu đủ 14 ngày."))
        start = time.perf_counter()
        requests = engine.future(data,deepcopy(rng),100 if name=="base" else 40,
                                 160 if name=="reversal" else None)
        limits = bound.diagnostics(data,requests,initial["reference"])
        add(stats,"bound_s",start)
        decisions,updates,methods,local = {},{},{},{}
        for key in METHODS:
            start = time.perf_counter()
            source = "reference" if key in ADAPTIVE else key
            rows,epochs = follow(data,forecast,initial[source],key,requests,memo)
            add(stats,"adaptive_s",start)
            start = time.perf_counter()
            decisions[key],updates[key] = rows,epochs
            methods[key],local[key] = scoring.score(data,key,rows,requests,signatures[key])
            add(stats,"scoring_s",start)
        if spec.digest(data,ordered=True) != meta["input_hash"]:
            raise ValueError("Inputs changed after commitment")
        result[name] = dict(**meta,decisions=decisions,updates=updates,methods=methods,
                            machine=local,bounds=limits)
    return result


def audit(record):
    from .review import audit as verify
    return verify(record)


def run(seed:int,scenario:str):
    spec.check(seed,scenario)
    result = _build(seed,(scenario,))[scenario]
    errors = audit(result)
    if errors:
        raise ValueError(errors)
    return result


def paired(seed,stats=None):
    from .review import joint
    record = _build(seed,SCENES,stats)
    start = time.perf_counter()
    errors = joint(record)
    if errors:
        raise ValueError(errors)
    add(stats,"audit_s",start)
    return record
