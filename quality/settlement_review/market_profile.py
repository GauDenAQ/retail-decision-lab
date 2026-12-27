"""Replay each P02 vector operation locally, never replace process-wide NumPy functions."""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, localcontext
from pathlib import Path
from types import FunctionType, SimpleNamespace

import numpy as np

from .inputs import DISCLAIMER, decode, load, need, proposals, same
from .precision import bits
from .profiles import HIDDEN, LINUX_HIDDEN, LINUX_AVX2, avx2, digest
from .review import public_file

MARKET_SHA = "d8ceec582cc302a0412b1ab66108d5d1be9c03cb894371923879f731d4073573"


def profile(name):
    if name == "Linux AVX2":
        return avx2()["market"]
    obj = decode(public_file(Path(__file__).with_name("market_values.json"),MARKET_SHA),
                 "P02 measurements")
    same(obj["disclaimer"],DISCLAIMER,"P02 notice")
    need(name in ("Windows","Linux"),"P02 profile")
    return obj["profiles"][name]


def kind(truth):
    stamp = digest({k:v for k,v in truth.items() if k!="rng"})
    if stamp == LINUX_AVX2:
        return "Linux AVX2"
    need(stamp in (LINUX_HIDDEN,HIDDEN),"P02 unknown joint profile")
    return "Linux" if stamp==LINUX_HIDDEN else "Windows"


class Vectors:
    def __init__(self,expected=None):
        self.expected = expected
        self.calls = []

    def __getattr__(self,key):
        return getattr(np,key)

    def _op(self,name,x):
        inputs = [float(a).hex() for a in x]
        if self.expected is None:
            y = getattr(np,name)(x)
        else:
            idx = len(self.calls)
            need(idx < len(self.expected), "P02 extra operation")
            op,keys,values = self.expected[idx]
            same([name,inputs],[op,keys],"P02 arguments")
            same(len(values),len(inputs),"P02 length")
            y = np.array([float.fromhex(b) for b in values])
        self.calls.append([name,inputs,[float(b).hex() for b in y]])
        return y

    def exp(self,x):
        return self._op("exp",x)

    def log1p(self,x):
        return self._op("log1p",x)


def isolated_model(vectors):
    model,_ = load("P02")

    def clone(fn):
        # Separate globals for just the two market methods. Everything else is shared.
        new = FunctionType(fn.__code__,dict(fn.__globals__,np=vectors),fn.__name__,
                           fn.__defaults__,fn.__closure__)
        new.__kwdefaults__ = fn.__kwdefaults__
        return new

    class Market(model.Market):
        __init__ = clone(model.Market.__init__)
        offer = clone(model.Market.offer)

    return SimpleNamespace(Market=Market,NAMES=model.NAMES)


def measured(data,spec,expected=None):
    vectors = Vectors(expected)
    shadow = isolated_model(vectors)
    rows = list(proposals("P02",shadow,data,spec["policy"]["rows"],spec["config"]))
    return rows,dict(calls=vectors.calls,proposed=digest(rows))


def checked_score(data,spec,calls=None):
    vectors = Vectors(calls)
    market = isolated_model(vectors).Market(data,spec["config"])
    policy = spec["policy"]
    score = market.forecast(policy["rows"])
    same([score,score],[policy["objective"],policy["bound"]],"P02 fixed menu score")
    if calls is not None:
        same(vectors.calls,calls,"P02 scoring operations")
    return score


def report(data,spec,name):
    rows,actual = measured(data,spec)
    same(actual,profile(name),"unregistered P02 pricing")
    old = profile("Windows")
    counts = dict(arguments_changed=0,results_changed=0,max_steps=0,decimal_steps=0)
    with localcontext() as ctx:
        ctx.prec = 90
        for (op,xs,ys),(_,orig_x,orig_y) in zip(actual["calls"],old["calls"]):
            for x,y,a,b in zip(xs,ys,orig_x,orig_y):
                counts["arguments_changed"] += int(x!=a)
                counts["results_changed"] += int(y!=b)
                delta = abs(bits(float.fromhex(y))-bits(float.fromhex(b)))
                counts["max_steps"] = max(counts["max_steps"],delta)
                arg = Decimal.from_float(float.fromhex(x))
                target = arg.exp() if op=="exp" else (1+arg).ln()
                offset = abs(bits(float.fromhex(y))-bits(float(target)))
                counts["decimal_steps"] = max(counts["decimal_steps"],offset)
    return dict(counts,proposal_sha256=actual["proposed"],offers=len(rows),
                fixed_menu_objective=checked_score(data,spec))


def project(data,linked,world,name):
    """Reprice the complete frozen P02 menu under one registered measurement table."""
    obj = deepcopy(linked)
    spec = obj["upstream"]["P02"]
    snapshot = profile(name)
    rows,actual = measured(data,spec,snapshot["calls"])
    same(actual,snapshot,"P02 replay")
    checked_score(data,spec,snapshot["calls"])
    same(len(rows),spec["proposed"],"P02 count")
    offers = {(o["id"],o["channel"]):o for o in obj["offers"] if o["source"]=="P02"}
    for i,value,cost,label,expiry in rows:
        if not obj["consent"][i] or obj["recent"][i]>=2 or value<=0 or expiry<1:
            continue
        d = float(world["digital"][i])
        for ch in range(3 if d>=.35 else 2):
            o = offers.pop((i,ch),None)
            need(o is not None and o["label"]==label and o["expires"]==expiry,"P02 contact")
            weight = (1.,.67,.45+d/2)[ch]
            fee = (3.,.7,.18)[ch]
            expected,raw = cost*weight,value*weight
            o.update(expected=expected,cost=fee+expected/.6,raw_net=raw,value=raw-fee)
    need(not offers,"P02 dropped contact")
    return obj
