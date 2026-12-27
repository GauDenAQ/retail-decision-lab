"""Recompute first-draw quality and all-draw timing without the study aggregator."""

from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from math import isfinite
from statistics import fmean, median

from .common import ROOT, EXCEPTION, LIMITS, NOTICE, need, pairs, same
from .ledger import ledger

NAMES = ("original", "candidate")
EPS = 1e-7
GRID = [(x, ()) for x in (0.25, 1.0, 4.0, 5.0)] + [
    (5.0, p) for p in ((1, 1), (4, 16), (16, 128), (16, 512))
]


def diff(values):
    return dict(
        mean=fmean(values),
        median=median(values),
        minimum=min(values),
        maximum=max(values),
        wins=sum(d > EPS for d in values),
        ties=sum(-EPS <= d <= EPS for d in values),
        losses=sum(d < -EPS for d in values),
    )


def p95(values):
    x = sorted(values)
    i, r = divmod(19 * (len(x) - 1), 20)
    return x[i] + r * (x[min(i + 1, len(x) - 1)] - x[i]) / 20


def primary(records):
    wanted = [(i, s, k) for i in range(3701, 3731) for s in ("base", "shift") for k in range(2)]
    wanted.extend((EXCEPTION, "base", k) for k in range(3))
    need(wanted == [(r["seed"], r["scenario"], r["rep"]) for r in records], "pairs or order")
    blocks = defaultdict(list)
    for r in records:
        need(r["disclaimer"] == NOTICE, "notice")
        key = r["seed"], r["scenario"]
        if blocks[key]:
            first = blocks[key][0]
            same(
                r,
                {
                    k: first[k]
                    for k in (
                        "input_hash",
                        "record_hash",
                        "reference_hash",
                        "reference_score",
                        "reference_forecast",
                    )
                },
                "repeat",
            )
            for n in NAMES:
                same(r[n], {k: v for k, v in first[n].items() if k != "seconds"}, "repeated method")
        blocks[key].append(r)
        need(r["input_hash"] and isfinite(r["reference_score"]), "market")
        best = max(r[n]["forecast"] for n in NAMES)
        for n in NAMES:
            cell = r[n]
            allowed = {"solved", "node_limit"} if n == "candidate" else {"solved", "limit"}
            need(
                cell["status"] in allowed and cell["violations"] == 0 and cell["seconds"] > 0,
                "solver status",
            )
            need(0 <= cell["spend"] <= cell["reserve"] + 1e-8 <= 1650 + 2e-8, "reserve")
            limit = 40 if r["scenario"] == "base" else 4
            need(0 <= cell["calls"] <= min(100, 5 * limit), "calls")
            need(cell["forecast"] + EPS >= r["reference_forecast"], "fallback")
            need(best <= cell["ceiling"] + EPS and cell["absolute_gap"] >= 0, "ceiling")
            same(cell["absolute_gap"], cell["ceiling"] - cell["forecast"], "gap")
            if cell["status"] == "solved":
                need(best <= cell["forecast"] + EPS, "better feasible peer")
    return blocks


def summarize(blocks, scene, report):
    chosen = [v for (i, s), v in blocks.items() if scene == ("exception" if i == EXCEPTION else s)]
    first = [g[0] for g in chosen]
    all_rows = [r for g in chosen for r in g]
    result = {}
    same(report, dict(pairs=len(first), calls=len(all_rows)), scene)
    for n in NAMES:
        sec = [r[n]["seconds"] for r in all_rows]
        stats = dict(
            median_s=median(sec),
            p95_s=p95(sec),
            max_s=max(sec),
            violations=0,
            statuses=dict(Counter(r[n]["status"] for r in all_rows)),
            avg_score=fmean(r[n]["score"] for r in first),
            avg_forecast=fmean(r[n]["forecast"] for r in first),
            max_abs_gap=max(r[n]["absolute_gap"] for r in all_rows),
            avg_abs_gap=fmean(r[n]["absolute_gap"] for r in first),
        )
        same(report[n], stats, n)
        by_slot = [
            median(
                r[n]["seconds"]
                for r in all_rows
                if ((r["seed"] + r["rep"]) % 2 == (n == "candidate")) == first_slot
            )
            for first_slot in (True, False)
        ]
        result[n] = dict(**stats, median_first_second=by_slot)
    for peer in ("original", "reference"):
        values = {}
        for key in (
            ("forecast", "score", "ceiling") if peer == "original" else ("forecast", "score")
        ):
            delta = [
                r["candidate"][key]
                - (r[peer][key] if peer == "original" else r["reference_" + key])
                for r in first
            ]
            values[key] = diff(delta)
        same(report["candidate_minus_" + peer], values, peer)
        result["vs_" + peer] = values
    result["same_offers"] = sum(
        r["candidate"]["offers_hash"] == r["original"]["offers_hash"] for r in first
    )
    result["same_schedule"] = sum(
        r["candidate"]["decision_hash"] == r["original"]["decision_hash"] for r in first
    )
    result["max_reserve"] = max(r[n]["reserve"] for n in NAMES for r in first)
    return result


def sensitivity(rows, blocks):
    streak = []
    for seed in (3706, 3718, EXCEPTION):
        for rep in range(3 if seed == EXCEPTION else 2):
            streak.extend((seed, rep, t, n) for t, n in (GRID if rep % 2 == 0 else GRID[::-1]))
    observed = [(r["seed"], r["rep"], r["cutoff_s"], tuple(r["caps"] or ())) for r in rows]
    need(observed == streak, "sensitivity order or grid")
    results = defaultdict(list)
    identity = {}
    changed = defaultdict(set)
    for r in rows:
        seed = r["seed"]
        entry = blocks[seed, "base"][0]
        need(r["input_hash"] == entry["input_hash"], "sensitivity market")
        n = "candidate" if r["caps"] else "original"
        need(n == r["method"] and r["violations"] == 0, "sensitivity label")
        need(r["reason"] in ("solved", "node_limit" if n == "candidate" else "limit"), "status")
        need(0 < r["seconds"] < float("inf"), "duration")
        best = entry["original"]["forecast"]
        need(
            entry["reference_forecast"] - EPS <= r["forecast"] <= best + EPS
            and best <= r["upper"] + EPS,
            "forecast interval",
        )
        if r["reason"] == "solved":
            need(abs(r["forecast"] - best) <= EPS, "suboptimal solved")
        # With demand capped by 2 and reserve >= expected cost, realized gross <=
        # 2 * (forecast + reserve). Costs are nonnegative and <= 1,650.
        need(-1650 - EPS <= r["score"] <= 2 * (r["forecast"] + 1650) + EPS, "cash interval")
        anchor = (seed, r["offers_hash"])
        pair = [r["forecast"], r["score"]]
        same(pair, identity.setdefault(anchor, pair), "same offers")
        for solver in NAMES:
            if r["offers_hash"] == entry[solver]["offers_hash"]:
                same(
                    pair, [entry[solver]["forecast"], entry[solver]["score"]], "same primary offers"
                )
        results[n].append(r)
        if seed == EXCEPTION and n == "original":
            changed[r["cutoff_s"]].add(r["offers_hash"])
    return dict(
        offers_at_4s=len(changed[4.0]),
        **{
            name: dict(
                total=len(vals),
                stopped=sum(r["reason"] != "solved" for r in vals),
                elapsed_exceeds_parameter=sum(r["seconds"] > r["cutoff_s"] for r in vals),
                longest_ratio=max(r["seconds"] / r["cutoff_s"] for r in vals),
            )
            for name, vals in results.items()
        },
    )


def check():
    folder = LIMITS / "development"
    report = json.loads((folder / "report.json").read_bytes())
    need(report["unit"] == "nghìn đồng / 30 ngày" and report["disclaimer"] == NOTICE, "units")
    for name, expected in report["hashes"].items():
        payload = (folder / name).read_bytes()
        if not name.endswith(".gz"):
            payload = payload.replace(b"\r\n", b"\n")
        need(sha256(payload).hexdigest() == expected, "content hash")
    groups = primary(pairs())
    result = {s: summarize(groups, s, report[s]) for s in ("base", "shift", "exception")}
    extra = json.loads((LIMITS / "sensitivity.json").read_bytes())
    need(extra["disclaimer"] == NOTICE and extra["scenario"] == "base", "sensitivity")
    result["sensitivity"] = sensitivity(extra["rows"], groups)
    record = json.loads(gzip.decompress((folder / "exception.json.gz").read_bytes()))
    old = json.loads(
        gzip.decompress((ROOT / "quality/reproduction/limit/record.json.gz").read_bytes())
    )["record"]
    need(record["market"] == old["market"], "same exception")
    result["stored_decisions"] = ledger(record, groups[EXCEPTION, "base"][0]) + ledger(old)
    same(report["archive"], old["methods"]["candidate"], "archive")
    earlier, latest = map(dict, (old["decisions"]["candidate"], record["decisions"]["candidate"]))
    result["exception"]["offers_lost"] = len(earlier.keys() - latest.keys())
    result["exception"]["offers_gained"] = len(latest.keys() - earlier.keys())
    original = dict(record["decisions"]["original"])
    result["exception"]["workers_changed"] = sum(latest[j] != original[j] for j in latest)
    return result
