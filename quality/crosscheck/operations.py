"""Construct the latent histories and check action logs without selecting any actions."""

from copy import deepcopy
from math import fsum
from random import Random
import json

import lab  # noqa: F401
import numpy as np
from scipy.stats import poisson

from quality.field.review import check_shifts, check_refill
from retail_lab.world import make_world
from .storage import CASES, METHODS, sha, canonical, require


def signature(value):
    return sha(canonical(value))


def queue_day(seed):
    n = 750
    world, h = make_world(n, seed)
    rng = world["rng"]
    density = [0.03, 0.05, 0.07, 0.11, 0.10, 0.08, 0.17, 0.19, 0.14, 0.06]
    share = [0.48, 0.32, 0.20]
    volume = np.array([20, 30, 40]) * share
    history = n * np.outer(volume + np.roll(volume, 1) * 16 / 200, density)
    slot = rng.choice(10, n, p=density)
    minute = rng.integers(0, 60, n)
    due0 = slot * 60 + minute
    due1 = np.maximum(slot - 2, 0) * 60 + minute
    cut = Random(f"RDL40-{seed}").choice((30, 60, 90, 120))
    due2 = np.where(due1 < cut, due1, due0 + (600 - due0) // 12)
    skill = rng.choice(3, n, p=share)
    duration = 10 * (skill + 2) + rng.choice([-10, -5, 0, 5, 10], n)
    offset = rng.choice([60, 90, 120, 180], n, p=[0.12, 0.22, 0.46, 0.20])
    retry = (h["u"] < 0.16).tolist()
    days = {}
    for case, arrival in zip(CASES, (due0, due1, due2), strict=True):
        fields = [a.tolist() for a in (arrival, np.minimum(600, arrival + offset), skill, duration)]
        items = list(zip(*fields, retry, strict=True))
        jobs = [
            dict(id=i, release=a, due=d, skill=k, minutes=m)
            for i, (a, d, k, m, _) in enumerate(items)
        ]
        public = dict(
            jobs=jobs,
            staff=[3, 0, 1, 2] * 17,
            history=history.tolist(),
            rework_pct=16,
            rework_delay=12,
            long_wait=120,
        )
        if case == "base":
            prior = signature([public, retry])
        days[case] = items, signature([public, retry, "RDL-40.1"])
    return days, prior, cut


def shifts(seed, bundle):
    days, prior, cut = queue_day(seed)
    out = {}
    for case, record in bundle.items():
        day, mark = days[case]
        require(record["input_hash"] == mark and record["world_hash"] == prior, "P09 input stream")
        scores = {}
        count = sum(j[0] < 30 for j in day)
        follow = sum(30 <= j[0] < 90 for j in day)
        moved = {}
        for name in METHODS["shifts"]:
            action = record["decisions"][name]
            row = record["methods"][name]
            require(row["status"] == "FEASIBLE", "P09 status")
            # Checks and recomputes each metric and the score in hundredths from the actions.
            check_shifts(name, day, action, row)
            x, y = (review["moved"] for review in action["reviews"])
            moved[name] = (x, y)
            if name in ("reference", "old_candidate"):
                require(y == 0, "P09 one review")
            if name == "candidate" and count < 23:
                require(x + y == 0, "P09 activation threshold")
            # Aggregate only confirmed integer event counts. Never feed the stored score to a mean.
            penalty = (
                (24 * 10 if name != "baseline" else 0)
                + 50 * x
                + 30 * y
                + 50 * row["long_wait_count"]
            )
            penalty += 25 * row["backlog"] + row["repeat_min"] + 50 * row["repeat_pending"]
            scores[name] = (100 * row["on_time"] - penalty) / 100
        enough = count >= 23
        later = enough and follow >= 60
        require(
            moved["threshold"] == (24 * enough, 0)
            and moved["staged"] == (12 * enough, 12 * later)
            and moved["delayed"] == (0, 24 * later)
            and moved["reference"] == moved["old_candidate"],
            "P09 preset rights",
        )
        out[case] = scores
    for name in METHODS["shifts"]:
        early, changed = (bundle[c]["decisions"][name] for c in ("shift", "reversal"))
        require(
            [r for r in early["reviews"] if r["at"] <= cut]
            == [r for r in changed["reviews"] if r["at"] <= cut],
            "P09 review leak",
        )
        require(
            [a for a in early["actions"] if a[0] < cut]
            == [a for a in changed["actions"] if a[0] < cut],
            "P09 assignment leak",
        )
    return out


def refill_day(seed):
    n = 180
    world, future = make_world(n, seed)
    rng = world["rng"]
    calendar = np.array([1.0, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74] * 2)
    calendar[3] *= 1.45
    past = np.tile(calendar, 3)
    rates = rng.uniform(2.2, 7.4, n)
    cap = rng.integers(15, 40, n)
    start = rng.integers(0, cap + 1)
    units = rng.poisson(np.outer(rates, past))
    lag = rng.choice([0, 1, 3], size=units.shape, p=[0.8, 0.15, 0.05])
    ok = (np.arange(-42, 0) + lag < 0) & (rng.random(units.shape) >= 0.03)
    seen = units * ok
    days = np.maximum(1, ok.sum(axis=1))
    level = np.array([fsum(row) for row in seen / past]) / days
    terminal = np.minimum(cap, np.floor(level + 0.5)).astype(int)
    old = seen.reshape(n, 3, 14).sum(axis=1)
    counts = ok.reshape(n, 3, 14).sum(axis=1)
    plan = np.floor((old + 2 * np.outer(level, calendar)) / (counts + 2) + 0.5).astype(int)
    data = dict(
        ids=list(range(n)),
        forecast=plan.tolist(),
        initial=start.tolist(),
        capacities=cap.tolist(),
        terminal=terminal.tolist(),
        visits=604,
        trip_cost=25,
        holding=1,
        penalty=12,
        source="simulation",
        history=np.where(ok, units, -1).tolist(),
        cutoff=-1,
        first_day=-42,
    )
    fingerprint = sha(json.dumps(data, separators=(",", ":")).encode())
    raw = 0.75 * (seen.sum(axis=1) / days) + 0.25 * (
        seen[:, -7:].sum(axis=1) / np.maximum(1, ok[:, -7:].sum(axis=1))
    )
    requests = {}
    for case in CASES:
        events = deepcopy(future["rng"])
        common = events.lognormal(-(0.19**2) / 2, 0.19, 14)
        local = events.lognormal(-(0.14**2) / 2, 0.14, n)
        rate = np.outer(raw, calendar / calendar.mean()) * common * local[:, None]
        qty = events.poisson(rate * (100 if case == "base" else 40) / 100)
        if case == "reversal":
            qty[:, 7:] = events.poisson(rate[:, 7:] * 160 / 100)
        requests[case] = qty
    return (start, cap, terminal, requests), fingerprint, feedback_mean(seen, ok)


def feedback_mean(seen, ok):
    def groups(x):
        return x.reshape(-1, 14).sum(axis=0)

    phase = groups(seen) / groups(ok)
    scale = phase / phase.mean()
    weights = np.tile(scale, 3)
    weights[-7:] *= 2
    exposure = (ok * weights).sum(axis=1)
    quantity = seen.sum(axis=1) + seen[:, -7:].sum(axis=1)
    return np.outer(quantity / exposure, scale)


def factor_condition(method, r, mu, stock, paid):
    # Check the slope at the submitted multiplier; do not refit or run the solver.
    require(type(r) is float and 0.2 <= r <= 2, "P13 feedback type")
    if method in ("baseline", "reference", "state"):
        require(r == 1.0, "P13 fixed feedback")
        return
    h = 0.5 * mu.sum() / mu.shape[1]
    derivative = h * (1 - r)
    if method in ("naive", "simple"):
        derivative += paid.sum() - r * mu.sum()
    else:
        exact = paid < stock
        censored = (~exact) & (stock > 0)
        derivative += (paid[exact] - r * mu[exact]).sum()
        a = stock[censored]
        x = r * mu[censored]
        derivative += np.sum(a * poisson.pmf(a, x) / poisson.sf(a - 1, x))
    tol = 1e-9 * max(1.0, mu.sum())
    require(
        (r == 0.2 and derivative <= tol)
        or (r == 2 and derivative >= -tol)
        or abs(derivative) <= tol,
        "P13 invalid feedback multiplier",
    )


def cashflows(name, decision, marks, day, mode, mu):
    first, _, terminal, requests = day
    stock = first.copy()
    available = np.zeros((180, 14), int)
    pay = np.zeros_like(available)
    targets = np.zeros_like(available)
    for i, t, q in decision:
        targets[i, t] = q
    amount = -25 * len(decision)
    for t in range(14):
        available[:, t] = np.maximum(stock, targets[:, t])
        pay[:, t] = np.minimum(available[:, t], requests[mode][:, t])
        stock = available[:, t] - pay[:, t]
        amount -= int(stock.sum()) + 12 * int((requests[mode][:, t] - pay[:, t]).sum())
    for mark, start, stop in zip(marks[1:], (0, 4, 7), (4, 7, 10), strict=True):
        sl = slice(start, stop)
        factor_condition(name, mark["factor"], mu[:, sl], available[:, sl], pay[:, sl])
    return float(amount - 12 * int(np.maximum(0, terminal - stock).sum()))


def refill(seed, bundle):
    day, mark, mu = refill_day(seed)
    out = {}
    for case, record in bundle.items():
        require(mark == record["input_hash"], "P13 input")
        scores = {}
        for kind in METHODS["refill"]:
            d = record["decisions"][kind]
            updates = record["updates"][kind]
            m = record["methods"][kind]
            require(
                m["status"] == "FEASIBLE" and m["decision_hash"] == signature(d),
                "P13 action digest",
            )
            source = kind if kind == "baseline" else "reference"
            initial = record["decisions"][source]
            opening = signature(["P13/opening/v1", mark, kind, source, initial])
            require(
                m["initial_hash"] == opening
                and [r for r in d if r[1] < 4] == [r for r in initial if r[1] < 4],
                "P13 opening",
            )
            check_refill(kind, day, case, d, updates, m)
            scores[kind] = cashflows(kind, d, updates, day, case, mu)
        out[case] = scores
    for k in METHODS["refill"]:
        a, b, c = (bundle[case]["decisions"][k] for case in CASES)
        if k in ("baseline", "reference"):
            require(a == b == c, "P13 fixed actions changed")
        else:
            require([r for r in b if r[1] < 10] == [r for r in c if r[1] < 10], "P13 lookahead")
            require(
                bundle["shift"]["updates"][k][:3] == bundle["reversal"]["updates"][k][:3],
                "P13 lookahead signal",
            )
    return out
