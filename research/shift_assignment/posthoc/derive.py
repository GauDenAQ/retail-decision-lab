"""Exact post-hoc comparison under correlated durations. No policy is optimized here."""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import mean
import zipfile

from .. import analysis, api, market, trial

FOLDER = Path(__file__).resolve().parent
DATA = FOLDER.parent / "development"
PAIRS = ("reference", "candidate")
MASS = ((-5, 1), (0, 3), (5, 1))


def _need(ok, what):
    if not ok:
        raise ValueError(what)


def _release(p):
    """Enumerate possible next-free times, with weights conditioned on current work."""
    start = [[(p["cut"], 1)] for _ in p["staff"]]
    for i, j, a, end in p["locked"]:
        if end is None:
            mid = a + p["jobs"][i]["minutes"]
            start[j] = [(mid + x, w) for x, w in MASS if mid + x > p["cut"]]
    return start


def _gross(p, jobs, old, owner, i, end):
    """Value increment over leaving an unfinished appointment in the queue."""
    q = jobs[i]
    gross = q["value"] + p["queue_fee"]
    if q["due"] < end:
        gross -= q["value"] * p["late_pct"] // 100
    if q["previous"] not in (None, owner):
        gross -= q["switch"]
    if old.get(i) == owner:
        gross += p["change_fee"]
    return gross


def expectation(p, routes):
    """Conditional mean with independent pending times. Exact, in VND."""
    frozen = {v[0] for v in p["locked"]}
    old = {i: j for j, r in enumerate(p["prior"]) for i in r}
    base = -p["queue_fee"] * (len(p["jobs"]) - len(frozen))
    result = Fraction(base - p["change_fee"] * len(old.keys() - frozen))
    for j, release in enumerate(_release(p)):
        now = Counter(dict(release))
        for i in routes[j]:
            mid = p["jobs"][i]["minutes"] + p["extra"]
            next_free = Counter()
            reward = 0
            for start, copies in now.items():
                if start + mid + 5 > p["horizon"]:
                    next_free[start] += 5 * copies
                else:
                    for offset, weight in MASS:
                        end = start + mid + offset
                        next_free[end] += weight * copies
                        reward += copies * weight * _gross(p, p["jobs"], old, j, i, end)
            result += Fraction(reward, sum(next_free.values()))
            now = next_free
    return result


def _path_value(p, old, j, route, t, shift):
    gain = 0
    for i in route:
        p0 = p["jobs"][i]["minutes"] + p["extra"]
        if t + p0 + 5 <= p["horizon"]:
            t += p0 + shift
            gain += _gross(p, p["jobs"], old, j, i, t)
    return gain


def contrasts(p, before, after):
    """Joint distribution, not a convolution of two independent policy marginals."""
    initial = _release(p)
    old = {i: j for j, r in enumerate(p["prior"]) for i in r}
    outcome = Counter({0: 1})
    enumerated = 0
    for region in sorted({s["region"] for s in p["staff"]}):
        team = [j for j, s in enumerate(p["staff"]) if s["region"] == region]
        _need(len(team) <= 3, "Only hand and small cases in this diagnostic")
        dist = Counter()
        for lead in product(*(initial[j] for j in team)):
            for noise, count in MASS:
                enumerated += 1
                delta = 0
                for j, (t, w) in zip(team, lead):
                    count *= w
                    delta += _path_value(p, old, j, after[j], t, noise)
                    delta -= _path_value(p, old, j, before[j], t, noise)
                dist[delta] += count
        total = Counter()
        for x, frequency in outcome.items():
            for y, w in dist.items():
                total[x + y] += frequency * w
        outcome = total
    weight = sum(outcome.values())
    return {delta: Fraction(cnt, weight) for delta, cnt in sorted(outcome.items())}, enumerated


def _mean(dist):
    return sum((delta * q for delta, q in dist.items()), Fraction())


def exposure(p, reference, candidate):
    old = expectation(p, reference["routes"])
    new = expectation(p, candidate["routes"])
    _need(round(old) == reference["expected"] and round(new) == candidate["expected"],
          "Independent expectation does not match the decision")
    freq, count = contrasts(p, reference["routes"], candidate["routes"])
    _need(sum(freq.values()) == 1, "Missing probability")
    return new - old, freq, count


def _entry(slow, cluster):
    trial._paired(cluster, slow, slow)
    independent, freq, count = exposure(cluster["problem"], *(cluster["decisions"][k] for k in PAIRS))
    common = _mean(freq)
    observed = cluster["methods"]["candidate"]["score"] - cluster["methods"]["reference"]["score"]
    _need(observed in freq, "Recorded pair is not in joint support")
    _need(independent >= 0, "Candidate should improve modeled mean or tie")
    win = sum((q for a, q in freq.items() if a > 0), Fraction())
    tie = freq.get(0, Fraction())
    flip = independent > 0 > common
    return dict(seed=cluster["seed"], independent=independent, common=common, realized=observed,
                win=win, tie=tie, loss=1 - win - tie, min=min(freq), max=max(freq),
                flip=int(flip), threshold=independent / (independent - common) if flip else "",
                paths=count, different_deltas=len(freq), notice=market.NOTICE)


def _pct95(times):
    times = sorted(times)
    idx, residual = divmod(95 * (len(times) - 1), 100)
    return Fraction((100 - residual) * times[idx] + residual * times[min(idx + 1, len(times) - 1)], 100)


def stability(rec, key):
    """Matched appointment cohort. Never drop a cancelled meeting from its denominator."""
    m = rec["methods"][key]
    at_risk = [r for r in m["items"] if r["phase"] == "pending" and r["booked"] is not None]
    _need(at_risk, "Expected prior appointments")
    moved = same_staff = delayed = cancelled = 0
    for q in at_risk:
        if q["worker"] is None:
            cancelled += 1
        else:
            moved += int(q["booked"] != q["worker"])
            same_staff += int(q["booked"] == q["worker"])
            delayed += int(q["start"] - q["appointment"] > 30)
    _need(moved == m["moves"] and cancelled == m["cancelled"], "Stability count mismatch")
    served = [r["start"] for r in m["items"] if r["worker"] is not None]
    return dict(seed=rec["seed"], scenario=rec["scenario"], policy=key,
                pending_booked=len(at_risk), same_staff=same_staff, moved=moved, cancelled=cancelled,
                delayed_over_30=delayed, later_or_cancelled=delayed + cancelled,
                fraction_later_or_cancelled=Fraction(delayed + cancelled, len(at_risk)),
                p95_served=_pct95(served), p95_all=m["wait_p95"], notice=market.NOTICE)


def _mean_field(rows, key):
    q = mean(r[key] for r in rows)
    return round(float(q), 6)


def _digest(p):
    return sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def build():
    source = trial._manifest(DATA, True)
    exposures, meetings = [], []
    with zipfile.ZipFile(DATA / "records.zip") as z:
        trial._inventory(z)
        for seed in market.DEVELOPMENT:
            recs = {}
            for scenario in ("absence", "slowdown", "cluster"):
                r = trial._read(z, ("small", seed, scenario))
                _need(api.audit(r) == [], "Rejected development record")
                recs[scenario] = r
            exposures.append(_entry(recs["slowdown"], recs["cluster"]))
            for k in market.METHODS:
                meetings.append(stability(recs["absence"], k))
    stats = {key: _mean_field(exposures, key)
             for key in ("independent", "common", "realized", "win", "tie", "loss")}
    stats["flip_seeds"] = [r["seed"] for r in exposures if r["flip"]]
    stats["negative"] = sum(r["common"] < 0 for r in exposures)
    stats["min_common_seed"] = min(exposures, key=lambda r: r["common"])["seed"]
    stats["n"] = len(exposures)
    stats["paths"] = sum(r["paths"] for r in exposures)
    stats["max_support"] = max(r["different_deltas"] for r in exposures)
    info = {}
    for policy in market.METHODS:
        matched = [r for r in meetings if r["policy"] == policy]
        info[policy] = {key: _mean_field(matched, key) for key in
                        ("pending_booked", "same_staff", "moved", "cancelled",
                         "delayed_over_30", "later_or_cancelled", "fraction_later_or_cancelled",
                         "p95_served", "p95_all")}
        info[policy]["sum_pending_booked"] = sum(r["pending_booked"] for r in matched)
        info[policy]["sum_later_or_cancelled"] = sum(r["later_or_cancelled"] for r in matched)
    materials = {path.name: _digest(path) for path in sorted(FOLDER.glob("*.py"))}
    report = dict(notice=market.NOTICE, type="posthoc", unit=market.UNIT, correlated=stats,
                  appointments=info, original=source["files"]["records.zip"], code=materials)
    return {"summary.json": market.encode(report) + b"\n",
            "correlation.csv": analysis.table(exposures),
            "appointments.csv": analysis.table(meetings)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    opts = parser.parse_args()
    result = build()
    files = {FOLDER / name: raw for name, raw in result.items()}
    if opts.write:
        _need(not any(p.exists() for p in files), "Keep the existing study")
        for p, raw in files.items():
            with p.open("xb") as f:
                f.write(raw)
    for p, raw in files.items():
        _need(p.read_bytes().replace(b"\r\n", b"\n") == raw, "Results differ")
    print(market.NOTICE)
    print("Đã đối chiếu 30 cặp lịch và 120 sổ giữ hẹn trên mẫu phát triển.")


if __name__ == "__main__":
    main()
