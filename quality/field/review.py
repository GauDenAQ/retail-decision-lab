"""Additional offline checks. No confirmation data, worker replay, solver or policy imports."""

from collections import defaultdict
from copy import deepcopy
from itertools import groupby
import hashlib
import json
from math import isclose
from pathlib import Path
from random import Random
from statistics import fmean

import lab  # noqa: F401
import numpy as np

from retail_lab import DISCLAIMER
from retail_lab.world import make_world

MODES = ("base", "shift", "reversal")
BANDS = {"shifts": range(4301, 4331), "refill": range(4401, 4431)}
ROOT = Path(__file__).resolve().parent
MOVES = (
    "baseline",
    "reference",
    "candidate",
    "threshold",
    "old_candidate",
    "staged",
    "delayed",
)
LOADS = ("baseline", "reference", "candidate", "state", "naive", "simple")


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def check_values(actual, **expected):
    for key, v in expected.items():
        raw = actual[key]
        require(type(raw) is type(v), f"Wrong type for {key}")
        if type(v) is float:
            require(
                isclose(raw, v, rel_tol=0, abs_tol=1e-8), f"{key} differs from replay"
            )
        else:
            require(raw == v, f"{key} differs from replay")


def fingerprint(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def queue_day(seed):
    """Regenerate each arrival vector, service need and latent repeat from raw streams."""
    require(seed in BANDS["shifts"], "development seeds only")
    world, future = make_world(750, seed)
    rng = world["rng"]
    hour = rng.choice(
        10, 750, p=[0.03, 0.05, 0.07, 0.11, 0.10, 0.08, 0.17, 0.19, 0.14, 0.06]
    )
    minute = rng.integers(0, 60, 750)
    original = 60 * hour + minute
    sooner = 60 * np.maximum(hour - 2, 0) + minute
    stop = Random(f"RDL40-{seed}").choice(range(30, 121, 30))
    revert = np.where(sooner < stop, sooner, original + (600 - original) // 12)
    skills = rng.choice(3, 750, p=[0.48, 0.32, 0.20])
    duration = 10 * (skills + 2) + rng.choice([-10, -5, 0, 5, 10], 750)
    allowance = rng.choice([60, 90, 120, 180], 750, p=[0.12, 0.22, 0.46, 0.2])
    flags = future["u"] < 0.16
    days = {}
    for mode, arrivals in zip(MODES, (original, sooner, revert)):
        days[mode] = list(
            zip(
                arrivals.tolist(),
                np.minimum(arrivals + allowance, 600).tolist(),
                skills.tolist(),
                duration.tolist(),
                flags.tolist(),
                strict=True,
            )
        )
    return days, stop


def check_shifts(name, day, d, m):
    """Per-person intervals, followed by a distinct per-job reconciliation."""
    reviews = d["reviews"]
    require(len(reviews) == 2, "Two reviews required")
    head = [sum(30 * b <= j[0] < 30 * (b + 1) for j in day) for b in range(3)]
    for r, t, prefix in zip(reviews, (30, 90), (head[:1], head)):
        require(
            r["at"] == t and r["observed"] == prefix,
            "Used arrivals at/after review or counted rework",
        )
    x, y = [r["moved"] for r in reviews]
    require(
        all(type(c) is int and 0 <= c <= 24 and c % 4 == 0 for c in (x, y))
        and x + y <= 24,
        "Transfer exceeds reserve",
    )
    if name == "baseline":
        require(x + y == 0, "Baseline cannot exercise a free option")
    for j, start in enumerate(d["starts"]):
        expected = 0 if j < 17 else 60 if j < 17 + x else 120 if j < 17 + x + y else 240
        require(type(start) is int and start == expected, "Unapproved roster")
    require(len(d["starts"]) == 68, "Roster size")
    jobs = defaultdict(list)
    by_worker = defaultdict(list)
    when = -1
    for t, j, i in d["actions"]:
        require(
            all(type(a) is int for a in (t, j, i))
            and 0 <= j < 68
            and 0 <= i < 750
            and 0 <= t < 600
            and when <= t,
            "Invalid service event",
        )
        when = t
        jobs[i].append((t, j))
    ok = late = worked = retry_min = retry_done = 0
    queued = set()
    revealed = set()
    waited = []
    for i, (arrival, due, skill, minutes, flag) in enumerate(day):
        visits = jobs[i]
        require(len(visits) <= 1 + int(flag), "Unexpected extra service")
        ready = arrival
        wait = 0
        for step, (t, j) in enumerate(visits):
            require(t >= ready, "Arrived late or reworked before ready")
            match = (j + 3) % 4
            require(match in (3, (skill + step) % 3), "Wrong skill")
            wait += t - ready
            cost = (minutes + 1) // 2 if step else minutes
            end = t + cost
            by_worker[j].append((t, end))
            worked += cost
            if step:
                retry_min += cost
                retry_done += 1
            elif flag:
                revealed.add(i)
            ready = end + (12 if flag and not step else 0)
        if len(visits) < 1 + int(flag):
            queued.add(i)
            wait += max(0, 600 - ready)
        elif ready <= due:
            ok += 1
        else:
            late += 1
        waited.append(wait)
    for j, intervals in by_worker.items():
        start = d["starts"][j]
        pause = start + 150 + 15 * (j // 4 % 4)
        free = start
        for t, end in sorted(intervals):
            require(
                free <= t < end <= start + 360 and (end <= pause or t >= pause + 15),
                "Duplicate time, shift boundary or break",
            )
            free = end
    require(
        sorted(queued) == d["queue"] and sorted(revealed) == d["rework"],
        "Queue or repeat set",
    )
    require(ok + late + len(queued) == 750, "Missing cases")
    tail = sum(w >= 121 for w in waited)
    pending = len(revealed) - retry_done
    fees = 0 if name == "baseline" else 240
    transfer = 50 * x + 30 * y
    costs = fees + transfer + 50 * tail + 25 * len(queued) + retry_min + 50 * pending
    check_values(
        m,
        score=(100 * ok - costs) / 100,
        total_cost=costs / 100,
        violations=0,
        on_time=ok,
        late_completed=late,
        backlog=len(queued),
        sla_pct=round(100 * ok / 750, 6),
        service_min=worked,
        paid_min=24480,
        break_min=1020,
        utilization_pct=round(100 * worked / 23460, 6),
        long_wait_count=tail,
        p95_wait_min=float(np.percentile(waited, 95)),
        max_wait_min=max(waited),
        repeat_required=len(revealed),
        repeat_done=retry_done,
        repeat_pending=pending,
        repeat_min=retry_min,
        option_cost=fees / 100,
        move_cost=transfer / 100,
        wait_cost=tail / 2,
        backlog_cost=len(queued) / 4,
        repeat_cost=(retry_min + 50 * pending) / 100,
        moved_60=x,
        moved_120=y,
        moved_staff=x + y,
    )


def refill_day(seed):
    """Reconstruct the visible table, terminal levels and common demand innovations."""
    require(seed in BANDS["refill"], "development seeds only")
    world, future = make_world(180, seed)
    rng = world["rng"]
    today = np.array([1.0, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74] * 2)
    today[3] *= 1.45
    past = np.tile(today, 3)
    rate = rng.uniform(2.2, 7.4, 180)
    capacities = rng.integers(15, 40, 180)
    initial = rng.integers(0, capacities + 1)
    history = rng.poisson(rate[:, None] * past)
    latency = rng.choice([0, 1, 3], size=history.shape, p=[0.8, 0.15, 0.05])
    valid = (np.arange(-42, 0) + latency < 0) & (rng.random(history.shape) >= 0.03)
    known = history * valid
    days = np.maximum(1, valid.sum(axis=1))
    terminal = np.minimum(
        capacities, np.floor((known / past).sum(axis=1) / days + 0.5)
    ).astype(int)
    raw = 0.75 * known.sum(axis=1) / days + 0.25 * known[:, -7:].sum(
        axis=1
    ) / np.maximum(1, valid[:, -7:].sum(axis=1))
    requests = {}
    for mode in MODES:
        stream = deepcopy(future["rng"])
        common = stream.lognormal(-(0.19**2) / 2, 0.19, 14)
        local = stream.lognormal(-(0.14**2) / 2, 0.14, 180)
        means = raw[:, None] * (today / today.mean()) * common * local[:, None]
        qty = stream.poisson(means * (100 if mode == "base" else 40) / 100)
        if mode == "reversal":
            qty[:, 7:] = stream.poisson(means[:, 7:] * 160 / 100)
        requests[mode] = qty
    return initial, capacities, terminal, requests


def check_refill(name, setting, mode, d, marks, m):
    initial, capacities, terminal, outcomes = setting
    demand = outcomes[mode]
    levels = np.zeros((180, 14), np.int64)
    prev = (-1, -1)
    for i, t, k in d:
        require(
            all(type(a) is int for a in (i, t, k))
            and 0 <= i < 180
            and 0 <= t < 14
            and 0 < k <= capacities[i]
            and (t, i) > prev,
            "Unordered, repeated or impossible visit",
        )
        levels[i, t] = k
        prev = t, i
    require(len(d) <= 604 and len(marks) == 4, "Budget or checkpoints")
    start = initial
    supply = np.zeros_like(levels)
    issued = np.zeros_like(levels)
    loaded = np.zeros_like(levels)
    for t in range(14):
        supply[:, t] = np.maximum(start, levels[:, t])
        loaded[:, t] = supply[:, t] - start
        issued[:, t] = np.minimum(supply[:, t], demand[:, t])
        start = supply[:, t] - issued[:, t]
    end = supply - issued
    require(
        np.array_equal(initial[:, None] + (loaded - issued).cumsum(axis=1), end),
        "Broken mass balance",
    )
    require(np.all((0 <= end) & (end <= capacities[:, None])), "Stock outside capacity")
    for mark, t, prev, next_t in zip(
        marks, [0, 4, 7, 10], [None, 0, 4, 7], [4, 7, 10, 14], strict=True
    ):
        observed = (
            initial.tolist()
            if t == 0
            else [x[:, prev:t].tolist() for x in (supply, issued)]
        )
        group = [r for r in d if t <= r[1] < next_t]
        require(
            mark["day"] == t
            and mark["remaining"] == 604 - np.count_nonzero(levels[:, :t]),
            "Quota at checkpoint not carried forward",
        )
        require(
            mark["observed"] == fingerprint(observed)
            and mark["committed"] == fingerprint(group),
            "Incorrect feedback or commitment digest",
        )
        if t == 0 or name in ("state", "baseline", "reference"):
            require(mark["factor"] == 1.0, "Spurious feedback")
        else:
            require(0.2 <= mark["factor"] <= 2.0, "Forecast update outside bounds")
    idle = int(end.sum())
    gap = int(np.maximum(0, terminal - end[:, -1]).sum())
    lost = int((demand - issued).sum())
    check_values(
        m,
        score=float(-(25 * len(d) + idle + 12 * (lost + gap))),
        violations=0,
        trips=len(d),
        terminal_cost_k=12 * gap,
        terminal_shortfall_bundles=gap,
        transport_k=25 * len(d),
        holding_k=idle,
        idle_bundle_days=idle,
        shortage_cost_k=12 * lost,
        shortage_bundles=lost,
        demand_bundles=int(demand.sum()),
        delivered_bundles=int(loaded.sum()),
        machine_days_short=int((issued < demand).sum()),
        depleted_days=int((end == 0).sum()),
        zero_supply_days=int((supply == 0).sum()),
        final_bundles=int(end[:, -1].sum()),
        empty_trips=int(((levels > 0) & (loaded == 0)).sum()),
        fill_rate=float(issued.sum() / demand.sum()),
    )


def verify_bundle(study, batch):
    """A triplet can reveal differences that single-record validation cannot see."""
    seed = batch["base"]["seed"]
    require(set(batch) == set(MODES) and seed in BANDS[study], "Invalid bundle")
    policies = MOVES if study == "shifts" else LOADS
    if study == "shifts":
        days, cut = queue_day(seed)
    else:
        setting = refill_day(seed)
    for mode, r in batch.items():
        require(
            r["seed"] == seed
            and r["scenario"] == mode
            and set(r["methods"]) == set(policies)
            and set(r["decisions"]) == set(policies),
            "Study or scenario mismatch",
        )
        require(
            all(m["status"] == "FEASIBLE" for m in r["methods"].values()),
            "Unsupported status",
        )
        for k in policies:
            d = r["decisions"][k]
            m = r["methods"][k]
            if study == "shifts":
                check_shifts(k, days[mode], d, m)
            else:
                source = "baseline" if k == "baseline" else "reference"
                require(
                    m["initial_hash"]
                    == fingerprint(
                        [
                            "P13/opening/v1",
                            r["input_hash"],
                            k,
                            source,
                            r["decisions"][source],
                        ]
                    ),
                    "Unbound opening",
                )
                check_refill(k, setting, mode, d, r["updates"][k], m)
    for k in policies:
        orig, early, changed = (batch[s]["decisions"][k] for s in MODES)
        if study == "shifts":
            # Same original stream strictly before reversal. Reviews exclude exact-time arrivals.
            for field, pred in [
                ("reviews", lambda r: r["at"] <= cut),
                ("actions", lambda r: r[0] < cut),
            ]:
                require(
                    list(filter(pred, early[field]))
                    == list(filter(pred, changed[field])),
                    "Future switch affected earlier service",
                )
        elif k in ("baseline", "reference"):
            require(orig == early == changed, "A fixed schedule reacts to demand")
        else:
            require(
                [r for r in early if r[1] < 10] == [r for r in changed if r[1] < 10],
                "Updated the day-7 block before observing the reversal",
            )
            require(
                batch["shift"]["updates"][k][:3] == batch["reversal"]["updates"][k][:3],
                "Feedback differs before the first observation of the reversal",
            )
            for mode, b in batch.items():
                require(
                    [r for r in b["decisions"][k] if r[1] < 4]
                    == [r for r in b["decisions"]["reference"] if r[1] < 4],
                    "An adaptive schedule changes before its first observation",
                )


def review(study, run):
    rows = []
    for seed in BANDS[study]:
        batch = {
            s: json.loads(json.dumps(run(seed, s), allow_nan=False)) for s in MODES
        }
        verify_bundle(study, batch)
        for mode, r in batch.items():
            scores = {k: v["score"] for k, v in r["methods"].items()}
            rows.append(
                dict(
                    study=study,
                    seed=seed,
                    scenario=mode,
                    **scores,
                    delta=scores["candidate"] - scores["reference"],
                    notice=DISCLAIMER,
                )
            )
        print(study, seed, "checked", flush=True)
    return rows


def summarize(rows):
    result = {}
    for key, batch in groupby(rows, lambda r: r["study"]):
        sample = list(batch)
        methods = MOVES if key == "shifts" else LOADS
        result[key] = {}
        for mode in MODES:
            subset = [r for r in sample if r["scenario"] == mode]
            result[key][mode] = dict(
                means={m: fmean(r[m] for r in subset) for m in methods},
                mean_delta=fmean(r["delta"] for r in subset),
                losses=sum(r["delta"] < -1e-8 for r in subset),
                ties=sum(abs(r["delta"]) <= 1e-8 for r in subset),
                worst=min(subset, key=lambda r: r["delta"]),
            )
        cluster = []
        worst = []
        for seed, chunk in groupby(sample, lambda r: r["seed"]):
            sub = list(chunk)
            require(
                len(sub) == 3 and {r["scenario"] for r in sub} == set(MODES),
                "Triplet missing",
            )
            cluster.append(fmean(r["delta"] for r in sub))
            worst.append(
                min(r["candidate"] for r in sub) - min(r["reference"] for r in sub)
            )
        result[key]["grouped"] = dict(
            mean_delta=fmean(cluster),
            mean_worst_change=fmean(worst),
            losses=sum(c < -1e-8 for c in cluster),
            min_delta=min(cluster),
        )
    return result


def main():
    # The worker API is used solely to obtain the records to be checked.
    from pilots.shifts.api import run as shifts
    from pilots.refill.api import run as refill

    print(DISCLAIMER, flush=True)
    rows = review("shifts", shifts) + review("refill", refill)
    report = dict(
        disclaimer=DISCLAIMER,
        stage="development",
        records=len(rows),
        summary=summarize(rows),
    )
    (ROOT / "reviewed.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(len(rows), "development records checked")


if __name__ == "__main__":
    main()
