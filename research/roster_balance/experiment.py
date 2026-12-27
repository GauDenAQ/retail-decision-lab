"""Generate paired P09 days and reconcile each EDF decision against a minute clock."""
from __future__ import annotations

import sys
from math import floor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from retail_lab.engine import DISCLAIMER, config, digest, dump
from retail_lab.world import make_world
from projects.P09 import model, audit, queueing
from research.p09_followup.trace import reference as minute_replay
from .certificate import insist, same, verify
from .policy import DELTAS, SCALE, describe, integer_history, optimize

SEEDS = tuple(range(2201, 2221))
LABELS = ("fixed", "roster", "balanced")
METRICS = ("on_time", "late_completed", "backlog", "p50_wait_min", "p95_wait_min",
           "long_wait_count", "repeat_required", "repeat_done", "service_min")


def public_inputs():
    """The public standard P09 forecast, built before any daily random experiment."""
    employees = [3, 0, 1, 2] * 17
    fraction = np.array([.03, .05, .07, .11, .10, .08, .17, .19, .14, .06])
    raw = np.array([.48 * 20, .32 * 30, .20 * 40])
    expected = raw + np.roll(raw, 1) * 16 / 200.
    return (750 * np.outer(expected, fraction)).tolist(), employees


def plan():
    history, staff = public_inputs()
    robust = optimize(history, staff)
    prior, status, nominal = model.optimize_shifts(staff, history, 1.)
    insist(status == "OPTIMAL" and abs(nominal - robust["oracle_units"][2] / SCALE) < 1e-7,
           "Original forecast optimum not verified")
    shifts = dict(fixed=model.fixed_shifts(staff), roster=prior, balanced=robust.pop("shifts"))
    units = integer_history(history)
    result = dict(notice=DISCLAIMER, scale=SCALE, deltas=list(DELTAS), staff=staff,
                  history_units=units, vectors=robust["vectors"], oracle_units=robust["oracle_units"],
                  oracle_multiplicity=robust["oracle_multiplicity"], survivors=robust["survivors"],
                  policies={k: describe(units, staff, s, robust["oracle_units"]) for k, s in shifts.items()})
    verify(result, history, staff)
    return result


def day(seed, delta):
    insist(type(seed) is int and seed in SEEDS, "Development seeds only")
    insist(type(delta) is int and delta in DELTAS, "Invalid scenario")
    cfg = config(model, "standard", {"peak_shift": delta})
    insist(cfg["n"] == 750, "Changed P09 sample")
    world, truth = make_world(750, seed)
    data = model.generate(world, cfg)
    history, staff = public_inputs()
    same(data["history"], history, "changed history")
    same(data["staff"], staff, "changed staff")
    insist(len(data["jobs"]) == 750 and data["rework_pct"] == 16
           and data["long_wait"] == 120 and data["rework_delay"] == 12, "changed day")
    return data, truth["u"]


def paired_days(seed):
    """Assert common latent jobs and draws, allowing the two clipping operations."""
    days = {d: day(seed, d) for d in DELTAS}
    base, u = days[0]
    for d, (data, draws) in days.items():
        insist(np.array_equal(draws, u), "different potential rework")
        for original, shifted in zip(base["jobs"], data["jobs"]):
            hour, minute = divmod(original["release"], 60)
            insist(shifted["release"] == 60 * max(0, min(9, hour + d)) + minute and
                   all(shifted[k] == original[k] for k in ("skill", "minutes", "id")),
                   "different latent jobs")
    for i in range(750):
        insist(any(all(min(600, data["jobs"][i]["release"] + due) == data["jobs"][i]["due"]
                       for data, _ in days.values()) for due in (60, 90, 120, 180)),
               "deadline inconsistent with paired shifts")
    return days


def ledger(data, trace):
    """Compute wait using first and final actions, independently of P09.audit."""
    jobs = data["jobs"]
    first, second = {}, {}
    for row in trace["rows"]:
        (second if row["attempt"] else first)[row["id"]] = row
    repeats = set(trace["rework"])
    pending, on_time, waits = set(), set(), []
    for job in jobs:
        i, release = job["id"], job["release"]
        waiting = first[i]["start"] - release if i in first else 600 - release
        if i in repeats:
            ready = first[i]["end"] + data["rework_delay"]
            waiting += max(0, (second[i]["start"] if i in second else 600) - ready)
        final = (second if i in repeats else first).get(i)
        if final is None:
            pending.add(i)
        elif final["end"] <= job["due"]:
            on_time.add(i)
        waits.append(waiting)
    insist(sorted(pending) == trace["queue"], "queue")
    waits.sort()

    def quantile(q):
        point = (len(waits) - 1) * q
        lower = floor(point)
        high = min(lower + 1, len(waits) - 1)
        return waits[lower] + (point - lower) * (waits[high] - waits[lower])

    return dict(on_time=len(on_time), late_completed=len(jobs)-len(on_time)-len(pending),
                backlog=len(pending), p50_wait_min=quantile(.5), p95_wait_min=quantile(.95),
                long_wait_count=sum(w > data["long_wait"] for w in waits),
                repeat_required=len(repeats), repeat_done=len(second),
                service_min=sum(row["end"] - row["start"] for row in trace["rows"]))


def evaluate(data, draws, shifts, seed, delta, label, saved=None):
    """A frozen shifts array enters. No method chooses from the completed-day scores."""
    identity = digest(dump([data, draws]))

    def reveal(i):
        return bool(draws[i] < data["rework_pct"] / 100.)

    if saved is None:
        trace = queueing.simulate(data, shifts, "edf", reveal)
    else:
        trace = saved["trace"]
    envelope = dict(notice=DISCLAIMER, delta=delta, seed=seed, policy=label, shifts=shifts, trace=trace)
    if saved is not None:
        same(saved, envelope, "wrong trace identity or shifts")
        regenerated = queueing.simulate(data, shifts, "edf", reveal)
        insist(dump(regenerated) == dump(trace), "saved trace differs from P09 simulation")
    # Minute replay uses a sorted list, unlike the dispatcher's event and service heaps.
    expected = minute_replay(data, shifts, "edf", reveal)
    same(trace, expected, "wrong EDF order, timestamps or rework")
    errors, stats = audit.replay(data, shifts, trace["rows"], trace["queue"], trace["rework"])
    insist(not errors, "P09 ledger: " + str(errors))
    metrics = ledger(data, trace)
    same(metrics, {k: stats[k] for k in METRICS}, "unreconciled P09 KPIs")
    insist(trace["on_time"] == metrics["on_time"] and identity == digest(dump([data, draws])),
           "changed outcome or input")
    result = dict(delta=delta, seed=seed, policy=label, early=shifts.count(0), late=shifts.count(1),
                  **metrics, input_sha256=identity, trace_sha256=digest(dump(trace)), notice=DISCLAIMER)
    return result, envelope
