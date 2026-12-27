"""Rebuild every feasible client choice and independently audit a submitted schedule."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import re

PUBLIC = 10**6


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def stamp(obj):
    return sha256(canonical(obj)).hexdigest()


def same(left, right, why):
    check(canonical(left) == canonical(right), why)


def keys(obj, names):
    check(type(obj) is dict and obj.keys() == set(names.split()), "unexpected object shape")


def integer(x, lo, hi):
    check(type(x) is int and lo <= x <= hi, "invalid integer")


def array(seq, lo, hi):
    check(type(seq) is list and lo <= len(seq) <= hi, "invalid array")


def vector(seq, size, hi):
    array(seq, size, size)
    for x in seq:
        integer(x, 0, hi)


def sorted_indices(seq, minimum, count):
    array(seq, minimum, count)
    vector(seq, len(seq), count - 1)
    check(sorted(set(seq)) == seq, "expected increasing indices")


class Book:
    """Public contract. Resource coordinates are budget, three channels, then each worker."""

    def __init__(self, p):
        keys(p, "n budget capacity staff offers prior blocked penalties")
        n = p["n"]
        integer(n, 1, 10000)
        integer(p["budget"], 0, 10**11)
        vector(p["capacity"], 3, n)
        vector(p["penalties"], 3, 10**6)
        sorted_indices(p["blocked"], 0, n)
        self.blocked = set(p["blocked"])
        self.people = p["staff"]
        self.offers = p["offers"]
        self.p = p
        array(self.people, 0, 120)
        for person in self.people:
            keys(person, "region skills minutes")
            integer(person["region"], 0, 3)
            integer(person["minutes"], 0, 60)
            sorted_indices(person["skills"], 1, 3)
        self.limits = [p["budget"]] + p["capacity"] + [a["minutes"] for a in self.people]
        self.by_customer = [[] for _ in range(n)]
        array(self.offers, 0, n * 9)
        seen, regions = set(), {}
        for j, o in enumerate(self.offers):
            keys(o, "client product region minutes channel reserve gain")
            i, k, c = o["client"], o["product"], o["channel"]
            integer(i, 0, n - 1)
            integer(k, 0, 2)
            integer(c, 0, 2)
            integer(o["region"], 0, 3)
            integer(o["gain"], -10**9, 10**9)
            integer(o["reserve"], 0, 10**9)
            duration = (12, 16, 20)[k] if c == 0 else 0
            integer(o["minutes"], duration, duration)
            check(k < 2 or c == 0, "review needs a call")
            check((i, k, c) not in seen, "duplicate customer/product/channel")
            seen.add((i, k, c))
            check(regions.setdefault(i, o["region"]) == o["region"], "customer region")
            self.by_customer[i].append(j)
        self.history = self.assignment(p["prior"], prior=True)[0]
        self.cache = {}

    def assignment(self, rows, prior=False):
        array(rows, 0, self.p["n"])
        who, usage = {}, [0] * len(self.limits)
        previous = -1
        for row in rows:
            array(row, 2, 2)
            j, worker = row
            integer(j, previous + 1, len(self.offers) - 1)
            previous = j
            o = self.offers[j]
            i = o["client"]
            check(i not in who and (prior or i not in self.blocked), "duplicate or withdrawn client")
            who[i] = row
            usage[0] += o["reserve"]
            usage[o["channel"] + 1] += 1
            if o["channel"] == 0:
                integer(worker, 0, len(self.people) - 1)
                w = self.people[worker]
                check(w["region"] == o["region"] and o["product"] in w["skills"], "unqualified worker")
                usage[4 + worker] += o["minutes"]
            else:
                check(worker is None, "unexpected worker")
        check(prior or all(x <= y for x, y in zip(usage, self.limits, strict=True)), "resource exceeded")
        return who, usage

    def ledger(self, rows):
        current, used = self.assignment(rows)
        gross = sum(self.offers[j]["gain"] for j, _ in rows)
        kept = self.history.keys() - self.blocked
        shared = kept & current.keys()
        different = {i for i in shared if current[i][0] != self.history[i][0]}
        moved = sum(current[i][1] != self.history[i][1] for i in shared - different)
        events = [len(kept - shared), len(different), moved]
        fee = sum(a * b for a, b in zip(events, self.p["penalties"], strict=True))
        return dict(gross=gross, contacts=len(rows), minutes=sum(used[4:]), reserve=used[0],
                    channels=used[1:4], score=gross-fee, events=events, penalty=fee)

    def prices(self, price):
        keys(price, "capacity budget staff")
        integer(price["budget"], 0, 10**18)
        vector(price["capacity"], 3, 10**18)
        vector(price["staff"], len(self.people), 10**18)
        return (price["budget"], *price["capacity"], *price["staff"])

    def menus(self):
        """Yield client -> (offer, worker, gain after penalty, sparse vector), including opt-out."""
        drop, replace, move = self.p["penalties"]
        roster = {(r, k): tuple(a for a, w in enumerate(self.people)
                                if w["region"] == r and k in w["skills"] and w["minutes"] >= (12, 16, 20)[k])
                  for r in range(4) for k in range(3)}
        for i, ids in enumerate(self.by_customer):
            if i in self.blocked:
                continue
            prior = self.history.get(i)
            base = -drop if prior is not None else 0
            choices = [(None, None, base, ())]
            for j in ids:
                o = self.offers[j]
                c = 1 + o["channel"]
                reserve = o["reserve"]
                if not self.limits[c] or reserve > self.limits[0]:
                    continue
                crew = roster[o["region"], o["product"]] if c == 1 else (None,)
                fixed = ((0, reserve), (c, 1)) if reserve else ((c, 1),)
                for a in crew:
                    gain = o["gain"]
                    if prior is not None:
                        if prior[0] != j:
                            gain -= replace
                        elif prior[1] != a:
                            gain -= move
                    if gain > base:
                        footprint = fixed + ((4+a, o["minutes"]),) if a is not None else fixed
                        choices.append((j, a, gain, footprint))
            yield i, choices

    def root(self, q):
        if q not in self.cache:
            amount = sum(x * y for x, y in zip(q, self.limits, strict=True))
            for _, menu in self.menus():
                amount += max(g * PUBLIC - sum(q[k] * v for k, v in use) for _, _, g, use in menu)
            self.cache[q] = amount
        return self.cache[q]


    def plan(self, result):
        if type(result) is list:
            ledger = self.ledger(result)
            q = (0,) * len(self.limits)
            return ledger, self.root(q) // PUBLIC, q, result
        keys(result, "proof rows strategy score status ceiling")
        check(type(result["strategy"]) is str and re.fullmatch("[a-z0-9_]{1,48}", result["strategy"]),
              "strategy")
        q = self.prices(result["proof"])
        upper = self.root(q) // PUBLIC
        ledger = self.ledger(result["rows"])
        score = ledger["score"]
        check(score <= upper, "bound below score")
        same([result["score"], result["ceiling"], result["status"]],
             [score, upper, "BOUND_MET" if score == upper else "FEASIBLE"], "public score or ceiling")
        return ledger, upper, q, result["rows"]

    def report(self, initial, proposal, bound):
        before, public, _, old = initial
        after, _, _, new = proposal
        a, b = self.assignment(old)[0], self.assignment(new)[0]
        actions = []
        for i in sorted(a.keys() | b.keys()):
            if a.get(i) == b.get(i):
                continue
            if i not in a:
                label = "added"
            elif i not in b:
                label = "dropped"
            else:
                label = "moved" if a[i][0] == b[i][0] else "changed"
            actions.append(dict(client=i, before=a.get(i), after=b.get(i), kind=label))
        counts = Counter(row["kind"] for row in actions)
        changes = {k: counts[k] for k in ("added", "dropped", "changed", "moved")}
        edits = len(set(map(tuple, old)) ^ set(map(tuple, new)))
        lo, best = before["score"], after["score"]
        check(lo <= best <= bound <= public, "incompatible bounds")
        label = "beaten" if lo < best else ("open" if bound > best else "optimal")
        return dict(before=before, after=after, affected=len(actions), row_edits=edits,
                    original_score=lo, original_upper=public, best_score=best, upper=bound,
                    gain=best-lo, open_gap=bound-best, certified_best=best == bound,
                    original_status=label, breakdown=changes), actions

