"""Chronological dispatch of the development-only cohort."""

from __future__ import annotations

import gzip
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np

from pilots.refill import engine, spec
from research.early_service import review as old_review, study

from . import NOTICE, SCENES, STAGES, UNIT, policy
from .ledger import check, score


HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "development.json.gz"
SENSITIVITY = ((72, 50), (180, 25), (180, 50), (360, 50), (600, 70))
CORE = tuple(policy.Rule(180,c,s,75) for c in (False,True) for s in (False,True))
RULES = CORE + tuple(policy.Rule(p,True,True,w) for p,w in SENSITIVITY)
CONTROLS = ("reference", "premium", "shield", "reserve") + tuple(
    f"{name}-{price}-150" for price in (72,180) for name in ("locked","full","joint","block","menu"))
NAMES = CONTROLS + tuple(rule.name for rule in RULES)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def observed(windows):
    return spec.digest([[w.available.tolist(), w.served.tolist()] for w in windows])


def stage(planner, rule, start, remaining, windows, memo):
    sig = observed(windows)
    # Same profile, same active settings and exactly the same completed windows.
    key = (rule.price, rule.high_pct, start, remaining, sig,
           rule.carry if start == 0 else None, rule.share if start == 7 else None)
    if key not in memo:
        visits, detail = planner.select(rule, start, remaining, tuple(windows))
        tag = spec.digest(visits)
        mark = dict(day=start, remaining=remaining, observed=sig, proposal=tag, committed=tag, **detail)
        memo[key] = visits, mark
    return memo[key]


def play(data, first, planner, rule, path, memo):
    history, rows, marks = [], [], []
    stock = np.array(data["initial"])
    for start, end in zip(STAGES, STAGES[1:]):
        left = 604-len(rows)
        active, info = first if not start else stage(planner, rule, start, left, history, memo)
        check(all(start <= v["day"] < end for v in active) and len(active) <= info["quota"] <= left
              and info["remaining"] == left and info["committed"] == spec.digest(active), "Calendar drift")
        segment = study.targets(data, active)[:, start:end]
        # Freeze active appointments before the first request of this block is presented.
        marks.append(info)
        rows.extend(active)
        obs = engine.observe(stock, segment, path[:, start:end])
        history.append(obs)
        stock = obs.available[:, -1]-obs.served[:, -1]
    return rows, marks


def archived(old, name, scene):
    source = old["panels"][name][scene]
    triples = old["schedules"][source["decision_hash"]]
    marks = old["traces"][source["trace"]]
    rows = [dict(id=i, day=t, target=q) for i,t,q in triples]
    if not marks:
        marks = []
        for start, end in zip(STAGES, STAGES[1:]):
            left = 604-sum(v["day"] < start for v in rows)
            active = [v for v in rows if start <= v["day"] < end]
            marks.append(dict(day=start, remaining=left, committed=spec.digest(active), proposal=None))
    return rows, marks


def capture(old):
    seed = old["seed"]
    check(type(seed) is int and seed in study.dataset()[0], "Development sample only")
    data, rng = spec.public(seed)
    stamp = spec.digest(data, ordered=True)
    check(stamp == old["data"], "Public profile mismatch")
    schedules, traces, panels = {}, {}, {}
    planners, cache, committed, laws = {}, {}, {}, {}
    for rule in RULES:
        key = rule.price, rule.high_pct
        if key not in planners:
            planner = policy.Planner(data, *key)
            planner.edges = laws
            planners[key] = planner
        committed[rule.name] = stage(planners[key], rule, 0, 604, [], cache)
    before = spec.digest(committed)
    requests = {s:study.make_path(data, rng, s) for s in SCENES}
    hashes = {k:spec.digest(v.tolist()) for k,v in requests.items()}
    check(hashes == old["path_hash"], "Request drift")
    check(np.array_equal(requests["shift"][:, :7], requests["reversal"][:, :7]), "Different low weeks")
    for name in NAMES:
        panels[name] = {}
        for scene, demand in requests.items():
            if name in CONTROLS:
                rows, marks = archived(old, name, scene)
            else:
                rule = next(r for r in RULES if r.name == name)
                planner = planners[rule.price, rule.high_pct]
                rows, marks = play(data, committed[name], planner, rule, demand, cache)
            card = score(data, rows, demand, adaptive=name != "reference")
            if name in CONTROLS:
                prior = old["panels"][name][scene]
                check(all(v == card[k] for k,v in prior.items() if k != "trace"), "Historical mismatch")
            triples = [[v["id"],v["day"],v["target"]] for v in rows]
            tag, signature = card["decision_hash"], spec.digest(marks)
            check(spec.digest(triples) == tag, "Booking signature")
            schedules[tag] = triples
            traces[signature] = marks
            panels[name][scene] = dict(trace=signature, **card)
        logs = [traces[panels[name][s]["trace"]] for s in SCENES]
        check(all(log[0] == logs[0][0] for log in logs), "Different initial decisions")
        check(logs[1][:3] == logs[2][:3], "Early reaction")
    check(spec.digest(committed) == before and spec.digest(data, ordered=True) == stamp, "Mutation")
    return dict(seed=seed, data=stamp, path_hash=hashes, schedules=schedules, traces=traces, panels=panels)


def payload(records):
    return dict(n=len(records), unit=UNIT, disclaimer=NOTICE, phase="development", controls=list(CONTROLS),
                rules=[r.name for r in RULES], records=records)


def run(write=False):
    print(NOTICE, flush=True)
    if write and ARCHIVE.exists():
        raise FileExistsError("Preserve the original pilot")
    t0 = time.process_time()
    old = old_review.read()
    generated = []
    for i, previous in enumerate(old, 1):
        generated.append(capture(previous))
        print(f"{i}/32 · {time.process_time()-t0:.2f} s CPU", flush=True)
    raw = canonical(payload(generated))+b"\n"
    if write:
        with ARCHIVE.open("xb") as file:
            file.write(gzip.compress(raw, compresslevel=6, mtime=0))
    check(gzip.decompress(ARCHIVE.read_bytes()) == raw, "Decision replay differs")
    return dict(sha256_lf=sha256(raw).hexdigest(), cpu_s=time.process_time()-t0,
                bytes=ARCHIVE.stat().st_size)
