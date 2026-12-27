"""Reconstruct a small absence record and evaluate four immutable assignments."""
from fractions import Fraction
from functools import lru_cache

import numpy as np

from src.retail_lab.world import make_world
from quality.shift_review import bound, source
from quality.shift_review.audit import FIELDS, validate_choices
from quality.shift_review.ledger import Shift

from . import solver_log
from . import NOTICE, ORDER, REF, TERMS, UNIT, digest, identical, require


def restore(seed):
    """Rebuild the public snapshot and the hidden clock separately, for replay only."""
    # quality.shift_review.source.create is intentionally restricted to the development
    # panel. Reconstruct the small absence generator here without altering that contract.
    w, _ = make_world(144, seed)
    rng = w["rng"]
    staff = []
    for j in range(12):
        skill = int(rng.integers(3))
        specialist = rng.random() < .62
        staff.append(dict(region=j % 4, skills=[skill] if j >= 4 and specialist else [0, 1, 2]))
    jobs = []
    for i in range(144):
        region = int(w["region"][i])
        skill = 2 if w["deposit"][i] > 0 else int(w["limit"][i] > 0)
        minutes = int(rng.choice([15, 20, 30, 40])) + 5 * skill
        value = 20 + 48 * w["activity"][i] + 12 * w["segment"][i] + 20 * skill
        owner = int(rng.choice([region, region + 4, region + 8])) if rng.random() < .7 else None
        jobs.append(dict(id=i, region=region, skill=skill, minutes=minutes,
                         due=int(rng.choice([160, 300, 480])), value=round(1000 * float(value)),
                         previous=owner, switch=18000))
    prior = source.agenda(jobs, staff)
    hidden = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(3,)))
    noise = [(-5, 0, 0, 0, 5)[x] for x in hidden.integers(5, size=148)]
    p = dict(cut=125, horizon=360, extra=0, absent=[0, 1, 2, 3],
             change_fee=6000, queue_fee=8000, late_pct=40, jobs=jobs, staff=staff,
             prior=prior, locked=source.freeze(jobs, prior, noise))
    return p, [job["minutes"] + noise[i] for i, job in enumerate(jobs)]


def _protected(board, worker, route, common):
    """Expected number of old appointments served within each start threshold.

    Backward integer recursion. For C integrate over one regional shock outside the
    recursion. Additive expectations need no product across employees.
    """
    @lru_cache(None)
    def count(k, t, shock):
        if k == len(route):
            return 0, 0
        i = route[k]
        end = t + board.minutes[i]
        radix = 1 if common else 5
        if end + 5 > board.p["horizon"]:
            a, b = count(k + 1, t, shock)
            return radix * a, radix * b
        slot = board.original.get(i)
        mass = radix ** (len(route) - k)
        a = mass if slot and t <= slot[1] + 30 else 0
        b = mass if slot and t <= slot[1] + 60 else 0
        for offset, w in ([(shock, 1)] if common else [(-5, 1), (0, 3), (5, 1)]):
            x, y = count(k + 1, end + offset, shock)
            a += w * x
            b += w * y
        return a, b

    a = b = denominator = 0
    for clock, freq in board.distribution[worker]:
        for shock, weight in ([(-5, 1), (0, 3), (5, 1)] if common else [(None, 1)]):
            x, y = count(0, clock, shock)
            a += freq * weight * x
            b += freq * weight * y
            denominator += freq * weight * (1 if common else 5 ** len(route))
    count.cache_clear()
    return Fraction(a, denominator), Fraction(b, denominator)


def choose(problem, routes):
    """Only public information, no seed or truth. Ties use the declared order."""
    board = Shift(problem)
    require(set(routes) == set(ORDER), "four route sets")
    memo, values = {}, {}
    cohort = len(set(board.original).intersection(board.pending))
    for key in ORDER:
        lines = routes[key]
        board.valid(lines)
        for law in ("I", "C"):
            covered = {30: Fraction(), 60: Fraction()}
            for j, route in enumerate(lines):
                tag = (j, tuple(route), law)
                if tag not in memo:
                    memo[tag] = _protected(board, j, route, law == "C")
                for h, v in zip((30, 60), memo[tag]):
                    covered[h] += v
            require(0 <= covered[30] <= covered[60] <= cohort, "appointment expectation")
            # Both the locked work and the common cohort penalty cancel in differences.
            value = board.expected(lines, shared=law == "C")
            for config, (h, fee) in TERMS.items():
                values[key, law, config] = value + fee * covered[h]

    picks = {}
    for config in ("R30", "R0", "R60"):
        worst = {}
        for k in ORDER:
            a, b = (values[k, m, config] - values[REF, m, config] for m in ("I", "C"))
            worst[k] = (a, "I") if a <= b else (b, "C")
        top = max(v for v, _ in worst.values())
        tied = [k for k in ORDER if worst[k][0] == top]
        require(top >= 0, "reference fallback")
        picks[config] = dict(selected=tied[0], tied=tied, law=worst[tied[0]][1], gain=str(top))
    return picks


def outcome(items, h):
    """Count cancellations and strict start delays on the same frozen cohort."""
    cohort = cancelled = delayed = 0
    for item in items:
        if item["phase"] == "pending" and item["booked"] is not None:
            cohort += 1
            start = item["start"]
            if start is None:
                cancelled += 1
            elif start - item["appointment"] > h:
                delayed += 1
    return cohort, cancelled, delayed


def rows_for(index, seed, actual, picks, timeout):
    rows = []
    for policy, (delay, fee) in TERMS.items():
        selected = policy if policy == "candidate" else picks[policy]["selected"]
        row = dict(index=index, seed=seed, policy=policy, selected=selected, delay=delay, fee=fee)
        for prefix, method in [("", selected), ("ref_", REF)]:
            m = actual[method]
            size, cancelled, delayed = outcome(m["items"], delay)
            require(row.setdefault("cohort", size) == size, "appointment cohort")
            bad = cancelled + delayed
            score = m["score"]
            row.update({prefix + "score": score, prefix + "cancelled": cancelled,
                        prefix + "delayed": delayed, prefix + "bad": bad,
                        prefix + "utility": score - fee * bad})
        for field in ("score", "bad", "utility"):
            row["d_" + field] = row[field] - row["ref_" + field]
        row.update(timeout=timeout, notice=NOTICE)
        rows.append(row)
    return rows


def legacy_check(board, plans, status):
    """Test two necessary conditions for the old P07 label, not global optimality."""
    # P07 uses only realized assignment-independent values minus handover.
    offers = {}
    for i in board.pending:
        task = board.jobs[i]
        for j in board.can[i]:
            value = task["value"] - (task["switch"] if task["previous"] not in (None, j) else 0)
            if board.minutes[i] <= board.room[j] and value > 0:
                offers[i, j] = value
    free, taken = board.room.copy(), set()
    floor = 0
    for i, j in sorted(offers, key=lambda ij: (-Fraction(offers[ij], board.minutes[ij[0]]),
                                                -offers[ij], *ij)):
        if i not in taken and board.minutes[i] <= free[j]:
            taken.add(i)
            free[j] -= board.minutes[i]
            floor += offers[i, j]
    scores = {k: sum(offers[i, j] for j, row in enumerate(p["routes"]) for i in row)
              for k, p in plans.items()}
    require(scores["p07"] >= floor, "P07 below greedy fallback")
    if status == "OPTIMAL":
        require(len(offers) <= 140 and scores["p07"] == max(scores.values()),
                "inconsistent P07 OPTIMAL label")


def replay(record, seed, index, claimed, solver):
    """No author solver, choice, audit, scoring or trial statistics imported."""
    require(set(record) == FIELDS, "record keys")
    metadata = dict(schema="shift-assignment/1", scenario="absence", n=144, profile="small",
                    seed=seed, unit=UNIT, notice=NOTICE)
    identical({k: record[k] for k in metadata}, metadata, "case metadata")
    p, durations = restore(seed)
    identical(p, record["problem"], "problem, roster, prior or locks")
    plans, log = record["decisions"], record["diagnostics"]
    require(set(record["methods"]) == set(plans) == set(ORDER), "record policies")
    require(digest(p) == record["input_hash"] and digest(plans) == record["decisions_hash"],
            "record hashes")
    identical([log["seconds"], log["passes"]], [2.0, 4], "solver budgets")
    nominal = log["nominal"]
    require("error" not in (log["p07"], nominal["lp"], nominal["mip"]), "solver error")
    timeout = int(log["p07"] == "TIME_LIMIT_FEASIBLE" or "limit" in (nominal["lp"], nominal["mip"]))
    b = Shift(p)
    bound_value, edges = bound.verify(b, record["proof"])
    all_plans = dict(plans, screen=log["screen"])
    for decision in all_plans.values():
        b.decision(decision, bound_value)
    solver_log.validate(b, plans, record["proof"], nominal, solver)
    legacy_check(b, all_plans, log["p07"])
    validate_choices(b, all_plans, record["proof"], log, edges)
    routes = {k: plans[k]["routes"] for k in ORDER}
    picked = choose(p, routes)
    identical(picked, claimed, "selection, ties, laws or exact gains")
    actual = {}
    for k in ORDER:
        actual[k] = b.settle(routes[k], durations)
        identical(actual[k], record["methods"][k], "ledger " + k)
    return rows_for(index, seed, actual, picked, timeout)
