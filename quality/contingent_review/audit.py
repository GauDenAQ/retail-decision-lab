"""Check released calendars, day-level ledgers, information sets, and optional full reconstruction."""
import gzip
import hashlib
import json
import math
import time

import numpy as np

from quality.early_review import review as prior

from . import (COMPARE, CONTROL, FACTOR, NEW, NOTICE, PATHS, SOURCE, TIMES, digest, require,
               cash, replica, signal)

PIN = "2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9"
EXTRA = {"group", "signals", "quota", "shadow", "before_micro_k", "projected_micro_k",
         "expected", "probes"}
TRACE = {"day", "committed", "proposal", "observed", "remaining"} | EXTRA


def equal(saved, rebuilt, key="", tol=2e-11):
    if type(rebuilt) is float:
        require(type(saved) is float and math.isfinite(saved) and
                abs(saved-rebuilt) <= tol, f"{key} {saved} vs {rebuilt}")
    elif isinstance(rebuilt, dict):
        require(type(saved) is dict and saved.keys() == rebuilt.keys(), f"{key} fields")
        for name, value in rebuilt.items():
            equal(saved[name], value, f"{key}.{name}", tol)
    elif isinstance(rebuilt, list):
        require(type(saved) is list and len(saved) == len(rebuilt), f"{key} length")
        for i, (a, b) in enumerate(zip(saved, rebuilt, strict=True)):
            equal(a, b, f"{key}[{i}]", tol)
    else:
        require(type(saved) is type(rebuilt) and saved == rebuilt, f"{key} {saved} vs {rebuilt}")


def load():
    raw = gzip.decompress((SOURCE / "development.json.gz").read_bytes())
    require(hashlib.sha256(raw).hexdigest() == PIN, "development artifact")
    batch = json.loads(raw)
    cases = batch.pop("records")
    equal(batch, dict(n=32, disclaimer=NOTICE, unit="nghìn đồng / 14 ngày",
                      phase="development", rules=list(NEW), controls=list(CONTROL)))
    require([r["seed"] for r in cases] == list(prior.existing()[0]), "development positions")
    return cases


def grid(mark, rule, count, left):
    day = mark["day"]
    quota = mark["quota"]
    require(type(quota) is int and count <= quota <= left and mark["remaining"] == left,
            "unfunded quota")
    a, b = mark["before_micro_k"], mark["projected_micro_k"]
    require(type(a) is int and type(b) is int and 0 <= b <= a, "forecast price")
    check = mark["expected"]
    stop = TIMES[TIMES.index(day)+1]
    require(len(check) == len(mark["group"]) and all(type(x) is float and
            count-1e-8 <= x <= count+(14-stop)*180+1e-8 for x in check), "forecast visits")
    probes = mark["probes"]
    if day == 10:
        require(quota == left and mark["shadow"] == 0. and probes == [], "final block")
        return
    it = iter(probes)

    def query(price):
        point = next(it, None)
        require(type(point) is list and len(point) == 3, "price trace missing")
        x, now, pressure = point
        require(type(x) is float and x == price and type(now) is int and 0 <= now <= 180*(stop-day)
                and type(pressure) is float and now-1e-8 <= pressure <= 180*(14-day)+1e-8,
                "price trace")
        return pressure > left

    if query(0.):
        lo, hi = 0., rule[0]/4.
        while query(hi) and hi < rule[0]*4:
            lo, hi = hi, hi*2
        for _ in range(3):
            middle = (lo+hi)/2
            if query(middle):
                lo = middle
            else:
                hi = middle
    require(next(it, None) is None and len(probes) == len({x[0] for x in probes}),
            "unexpected probe")
    price, slots, projected = min(probes, key=lambda x: (abs(x[2]-left), x[2] > left, x[0]))
    if projected > left:
        slots = math.floor(slots*left/projected+.5)
    require(quota == min(left, slots) and price == mark["shadow"], "scarcity rule")


def inspect_stage(data, mean, name, rows, observations, marks, planner):
    left = 604
    for day, mark in zip(TIMES[:-1], marks, strict=True):
        require(mark.keys() == TRACE, "trace fields")
        rule = NEW[name]
        segment = cash.wave(rows, day)
        # Pass copies of the completed prefix only. No view into future columns.
        known = tuple(x[:, :day].copy() for x in observations)
        group, signals, sig = signal.identify(mean, day, known, bool(rule[3]))
        equal(mark["group"], group, "branch")
        equal(mark["signals"], signals, "signal")
        require(mark["observed"] == sig and mark["proposal"] == digest(segment),
                "invalid observations or proposal")
        grid(mark, rule, len(segment), left)
        if planner is not None:
            stock = known[0][:, -1]-known[1][:, -1] if day else np.asarray(data["initial"])
            made, detail = planner.solve(stock, day, left, group, rule)
            equal(segment, made, f"day {day} bookings")
            equal({k: mark[k] for k in detail}, detail, f"day {day} solve", tol=2e-8)
        left -= len(segment)


def check_old(method, scene, old, tag, rows, marks):
    card = old["panels"][method][scene]
    require(tag == card["decision_hash"] and rows == old["schedules"][tag], "changed comparator")
    history = old["traces"][card["trace"]]
    if not history:
        history = [dict(day=day, remaining=604-sum(v[1] < day for v in rows), proposal=None,
                        committed=digest(cash.wave(rows, day))) for day in TIMES[:-1]]
    equal(marks, history, "archived receipts")


def period(saved, old, solve=False):
    require(set(saved) == {"seed", "data", "path_hash", "panels", "schedules", "traces"} and
            old["seed"] == saved["seed"] and old["data"] == saved["data"], "case identity")
    data, paths = prior.requests(old["seed"], old["data"])
    require(old["path_hash"] == saved["path_hash"] ==
            {s: digest(p.tolist()) for s, p in paths.items()}, "demand reconstruction")
    require(np.array_equal(paths["shift"][:, :7], paths["reversal"][:, :7]), "low prefix")
    mean = signal.public_mean(data["history"])
    planner = replica.Planner(data, mean) if solve else None
    used, signed = set(), set()
    require(saved["panels"].keys() == set(CONTROL).union(NEW), "case methods")
    cards, marks = {}, {}
    for name in (*CONTROL, *NEW):
        panel = saved["panels"][name]
        require(panel.keys() == set(PATHS), "case paths")
        events, agendas = {}, {}
        for scene in PATHS:
            item = panel[scene]
            tag, trace = item["decision_hash"], item["trace"]
            used.add(tag)
            signed.add(trace)
            rows = saved["schedules"][tag]
            log = saved["traces"][trace]
            require(tag == digest(rows) and trace == digest(log), "signature mismatch")
            cash.receipt(rows, log)
            card, observations = cash.execute(data, rows, paths[scene], fixed=name == "reference")
            equal(item, dict(card, decision_hash=tag, trace=trace), name+"."+scene)
            if name in CONTROL:
                check_old(name, scene, old, tag, rows, log)
            else:
                try:
                    inspect_stage(data, mean, name, rows, observations, log, planner)
                except ValueError as err:
                    raise ValueError(f"{name} {scene} {err}") from err
            cards[name, scene] = card
            marks[name, scene] = events[scene] = log
            agendas[scene] = [[v for v in rows if v[1] == day] for day in range(14)]
        cash.prefix(events, agendas)
    require(used == saved["schedules"].keys() and signed == saved["traces"].keys(), "unused entries")
    for scene in PATHS:
        for name in FACTOR:
            left = marks[COMPARE, scene][0]
            require(all(marks[name, scene][0][k] == left[k] for k in ("probes", "quota", "shadow")),
                    "confounding budget")
            require(marks[name, scene][:2] == marks[name[:-1]+"0", scene][:2],
                    "day 7 effect before day 7")
    return cards, len(planner.memo) if planner else 0


def review(solve=False, progress=None):
    saved, older = load(), prior.load()
    t = time.perf_counter()
    results, count = [], 0
    for index, (record, old) in enumerate(zip(saved, older, strict=True), 1):
        try:
            cards, n = period(record, old, solve)
        except Exception as err:
            raise ValueError(f"position {index}: {err}") from err
        results.append(cards)
        count += n
        if progress:
            progress(index, count, time.perf_counter()-t)
    return results, count
