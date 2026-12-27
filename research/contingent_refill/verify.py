"""Read-only checks of settled calendars and what was observable at each decision epoch."""

from __future__ import annotations

import gzip
from hashlib import sha256
import json

import numpy as np

from pilots.refill import engine, spec
from research.early_service import review as old_review, study
from studies.inventory.forecast import fit

from . import SCENES, STAGES, policy, runner
from .ledger import check, score


DIGEST = "2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9"
RULES = {r.name:r for r in runner.RULES}


def read():
    raw = gzip.decompress(runner.ARCHIVE.read_bytes())
    check(sha256(raw).hexdigest() == DIGEST, "Unexpected development archive")
    batch = json.loads(raw)
    rows = batch["records"]
    check(batch == runner.payload(rows) and len(rows) == 32 and
          tuple(r["seed"] for r in rows) == study.dataset()[0], "Development identity")
    return rows


def _grid(mark, group, start, active, left, rule):
    fields = {"day", "remaining", "observed", "proposal", "committed", "group", "signals",
              "quota", "shadow", "before_micro_k", "projected_micro_k", "expected", "probes"}
    check(set(mark) == fields and all(type(mark[k]) is int
          for k in ("day","remaining","quota","projected_micro_k","before_micro_k"))
          and type(mark["shadow"]) is float and type(mark["expected"]) is list
          and type(mark["signals"]) is list and all(type(x) is float for x in mark["signals"])
          and type(mark["probes"]) is list, "Malformed stage record")
    check(0 <= active <= mark["quota"] <= left
          and 0 <= mark["projected_micro_k"] <= mark["before_micro_k"] < 10**16,
          "Calendar or cost envelope")
    check(len(mark["expected"]) == len(group) and
          all(type(x) is float and np.isfinite(x) and
              active-1e-8 <= x <= active+(14-STAGES[STAGES.index(start)+1])*180+1e-8
              for x in mark["expected"]), "Forecast scope")
    if start == 10 or (start == 0 and not rule.carry):
        check(all(abs(x-active) < 1e-8 for x in mark["expected"]), "Unexpected continuation")
    probes = mark["probes"]
    if start == 10:
        check(not probes and mark["quota"] == left and mark["shadow"] == 0, "End window")
        return
    cursor = 0

    def take(wanted):
        nonlocal cursor
        check(cursor < len(probes), "Scarcity search incomplete")
        line = probes[cursor]
        check(type(line) is list and len(line) == 3 and type(line[0]) is float
              and type(line[1]) is int and type(line[2]) is float, "Scarcity search format")
        x, now, pressure = line
        check(x == wanted and 0 <= now <= (STAGES[STAGES.index(start)+1]-start)*180
              and now-1e-8 <= pressure <= (14-start)*180+1e-8, "Scarcity search drift")
        cursor += 1
        return pressure > left

    if take(0.):
        low, high = 0., rule.price/4
        while take(high):
            if high >= 4*rule.price:
                break
            low, high = high, 2*high
        for _ in range(3):
            middle = (low+high)/2
            if take(middle):
                low = middle
            else:
                high = middle
    check(cursor == len(probes), "Scarcity search has extra probes")
    price, current, total = min(probes, key=lambda p:(abs(p[2]-left), p[2] > left, p[0]))
    budget = current if total <= left else int(current*left/total+.5)
    check(mark["quota"] == min(left,budget) and mark["shadow"] == price, "Quota calculation")


def check_case(data, row, name, path, marks, triples, mean):
    visits = [dict(id=i, day=t, target=y) for i,t,y in triples]
    check(spec.digest(marks) == row["trace"] and len(marks) == 4, "Broken stage link")
    card = score(data, visits, path, name != "reference")
    check(runner.canonical(row) == runner.canonical(dict(card, trace=row["trace"])), "Accounting differs")
    windows = []
    stock = np.asarray(data["initial"])
    left = 604
    matrix = study.targets(data, visits)
    for t,end,mark in zip(STAGES[:-1], STAGES[1:], marks, strict=True):
        active = [v for v in visits if t <= v["day"] < end]
        check(mark["day"] == t and mark["remaining"] == left and mark["committed"] == spec.digest(active),
              "Inconsistent commitment")
        if name in RULES:
            rule = RULES[name]
            check(mark["observed"] == runner.observed(windows) and mark["proposal"] == mark["committed"],
                  "Changed information set")
            seen = policy.observations_at(data, t, left, windows)
            check(np.array_equal(seen, stock), "Wrong stock")
            hypotheses, signals = policy.branches(t, mean, windows, rule.share)
            _grid(mark, hypotheses, t, len(active), left, rule)
            check(hypotheses == mark["group"] and len(signals) == len(mark["signals"]) and
                  np.allclose(mark["signals"], signals, rtol=0, atol=1e-12), "Observation-dependent choice")
        windows.append(engine.observe(stock, matrix[:,t:end], path[:,t:end]))
        left -= len(active)
        stock = windows[-1].available[:,-1] - windows[-1].served[:,-1]
    return matrix


def verify(row, old):
    seed = row["seed"]
    check(type(seed) is int and seed in study.dataset()[0] and seed == old["seed"], "Development seed")
    data, rng = spec.public(seed)
    check(spec.digest(data,ordered=True) == row["data"] == old["data"], "Public identity")
    requests = {s:study.make_path(data, rng, s) for s in SCENES}
    check(row["path_hash"] == old["path_hash"] == {s:spec.digest(v.tolist()) for s,v in requests.items()},
          "Request identity")
    check(np.array_equal(requests["reversal"][:,:7], requests["shift"][:,:7]), "Non-shared week")
    mean = fit(data["history"]).mean
    check(set(row["panels"]) == set(runner.NAMES), "Policy missing")
    booked, used = set(), set()
    logs = {}
    for name, panel in row["panels"].items():
        check(set(panel) == set(SCENES), "Scene missing")
        calendars = {}
        for scene, card in panel.items():
            tag, sig = card["decision_hash"], card["trace"]
            booked.add(tag)
            used.add(sig)
            triples, marks = row["schedules"][tag], row["traces"][sig]
            logs[name,scene] = marks
            calendars[scene] = check_case(data, card, name, requests[scene], marks, triples, mean)
            if name in runner.CONTROLS:
                _, previous = runner.archived(old, name, scene)
                check(old["panels"][name][scene]["decision_hash"] == tag and previous == marks,
                      "Control calendar or stages changed")
        check(all(np.array_equal(x[:,:4], calendars["base"][:,:4]) for x in calendars.values()) and
              all(logs[name,s][0] == logs[name,"base"][0] for s in SCENES), "Different initial actions")
        check(np.array_equal(calendars["shift"][:,:10], calendars["reversal"][:,:10]) and
              logs[name,"shift"][:3] == logs[name,"reversal"][:3], "Anticipation")
    check(booked == row["schedules"].keys() and used == row["traces"].keys(), "Unused schedule or trace")
    a, b, c, d = [rule.name for rule in runner.CORE]
    for scene in SCENES:
        check(logs[a,scene][:2] == logs[b,scene][:2] and logs[c,scene][:2] == logs[d,scene][:2],
              "The day-seven intervention changed an earlier action")
        check(all(logs[x,scene][0]["quota"] == logs[a,scene][0]["quota"] and
                  logs[x,scene][0]["shadow"] == logs[a,scene][0]["shadow"] for x in (b,c,d)),
              "Opening ablation changed resource forecast")


def audit():
    old = old_review.read()
    records = read()
    for record, prior in zip(records, old, strict=True):
        verify(record, prior)
    return records


def dispatch(position, scene, name, start):
    """Replay one real decision from archived observations. Never return later appointments."""
    check(type(position) is int and 1 <= position <= 32 and scene in SCENES and name in RULES
          and type(start) is int and start in STAGES[:-1], "Invalid decision request")
    row = read()[position-1]
    data, rng = spec.public(row["seed"])
    panel = row["panels"][name][scene]
    actions = row["schedules"][panel["decision_hash"]]
    history = []
    left = 604
    available = np.asarray(data["initial"])
    if start:
        requests = study.make_path(data, rng, scene)
        for t, end in zip(STAGES, STAGES[1:]):
            if t >= start:
                break
            done = [dict(id=i,day=d,target=y) for i,d,y in actions if t <= d < end]
            targets = study.targets(data,done)[:,t:end]
            state = engine.observe(available, targets, requests[:,t:end])
            left -= len(done)
            available = state.available[:,-1]-state.served[:,-1]
            history.append(state)
    fresh, detail = policy.select(data, RULES[name], start, left, history)
    prior = row["traces"][panel["trace"]][STAGES.index(start)]
    check(prior["observed"] == runner.observed(history) and prior["remaining"] == left and
          prior["committed"] == spec.digest(fresh), "Replay differs")
    check(all(prior[k] == detail[k] for k in ("quota","before_micro_k","projected_micro_k","group","shadow")),
          "Different forecast objective")
    return dict(position=position, method=name, day=start, through=STAGES[STAGES.index(start)+1]-1,
                remaining=left, trips=len(fresh), planned=fresh, diagnostic=detail)
