"""Separate exploratory review of RDL-29 from the assignment ledger and proposed contacts."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from math import fsum, sqrt, log, exp

from .replay import HERE, ROOT, NOTICE, digest, same, require
import numpy as np
from scipy.special import ndtri
from pilots.retention import api, population
from quality.paired.reference import paired

PILOT = ROOT / "pilots/retention"
POLICIES = ("none", "immediate", "point", "lower95", "bounded95", "group")
REGIMES = ("stable", "decline", "reversal", "uneven")
SEEDS = range(4101, 4131)


def model_version():
    files = [
        PILOT / x
        for x in (
            "__init__.py",
            "api.py",
            "population.py",
            "gates.py",
            "experiment.py",
            "validator.py",
            "development.py",
            "PROTOCOL.md",
        )
    ]
    files += [ROOT / "studies/retention" / x for x in ("cohort.py", "learner.py", "audit.py")]
    files += [ROOT / "projects/P10" / x for x in ("learning.py", "model.py")]
    files.append(ROOT / "src/retail_lab/world.py")
    h = sha256()
    for p in files:
        h.update(p.relative_to(ROOT).as_posix().encode())
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def bounds(data, money, alpha):
    adjustments, widths = defaultdict(list), defaultdict(list)
    direct = []
    for r in data:
        base, active, y, t = r["q0"], r["qa"], r["response"], r["treated"]
        a = r["margin"] if money else 1.0
        direct.append(a * (active - base) - (5 if money else 0))
        adjustments[r["block"]].append((2 * t - 1) * 2 * a * (y - (active if t else base)))
        possible = [-2 * a * (1 - base), 2 * a * base, -2 * a * active, 2 * a * (1 - active)]
        widths[r["block"]].append(max(possible) - min(possible))
    require(
        len(adjustments) >= 12 and {r["treated"] for r in data} == {0, 1}, "Insufficient groups"
    )
    corrections = [fsum(v) for v in adjustments.values()]
    center = fsum([*direct, *corrections]) / len(data)
    se = sqrt(fsum(x * x for x in corrections)) / len(data)
    radius = sqrt(-0.5 * log(alpha) * fsum(fsum(v) ** 2 for v in widths.values())) / len(data)
    return center, center - float(ndtri(1 - alpha)) * se, center - radius


def gates(data):
    require(
        all(90 <= r["observed"] <= 95 and r["response"] in (0, 1) for r in data),
        "Late or unavailable trial outcomes",
    )
    baseline = bounds(data, True, 0.05)
    groups = []
    for g in (0, 1):
        targeted = [r for r in data if r["group"] == g]
        groups.append(all(bounds(targeted, money, 0.0125)[1] > 0 for money in (True, False)))
    return {
        "none": [False, False],
        "immediate": [True, True],
        "point": [baseline[0] > 0] * 2,
        "lower95": [baseline[1] > 0] * 2,
        "bounded95": [baseline[2] > 0] * 2,
        "group": groups,
    }


def calibration(data, seed):
    blocks = {r["block"] for r in data}
    require(blocks == set(range(len(blocks))), "Randomization index")
    rng = np.random.default_rng(np.random.SeedSequence([seed, 29]))
    totals = Counter()
    for _ in range(64):
        assignment = rng.integers(0, 2, len(blocks))
        noise = rng.random(len(data))
        trial = []
        for u, row in zip(noise, data, strict=True):
            b = row["block"]
            treated = int(assignment[b])
            assignment[b] = 1 - treated
            response = int(u < 0.4 + 5 * treated / row["margin"])
            trial.append({**row, "treated": treated, "response": response})
        for name, opened in gates(trial).items():
            totals[name] += int(any(opened))
    return totals


def outcomes(pop, truth, decisions, scenario, later):
    output = {}
    for d in decisions:
        i = d["id"]
        arm = d["arm"]
        a = pop["activity"][i] - 0.4
        b = pop["digital"][i] - 0.5
        r = pop["previous"][i] - pop["activity"][i] - 0.25
        g = pop["segment"][i] - 1
        h = pop["recent"][i]
        require(
            pop["consent"][i] and h < 2 and a <= 0.25 and r >= -0.17 and arm in (1, 2),
            "Ineligible contact",
        )
        z = -0.45 + 3.66 * a + 0.60 * b - 2.56 * r - 0.18 * h + 0.12 * g
        effect = (
            0.34 + 1.94 * b + 0.66 * a - 0.43 * h - 0.60 * r + 0.48 * b * a
            if arm == 1
            else 0.19 - 1.40 * b + 0.96 * r - 0.36 * h + 0.17 * g
        )
        shock = -0.8 if scenario == "decline" or (scenario == "reversal" and later) else 0
        if scenario == "uneven" and b < 0:
            shock = -1.2
        p = 1 / (1 + exp(-z))
        q = 1 / (1 + exp(-(z + effect * truth.demand[i] + shock)))
        margin = 70 + min(200, pop["spend"][i] * 0.009)
        active = int(truth.u[i] < q)
        control = int(truth.u[i] < p)
        output[i] = (
            int(b >= 0),
            float(margin * (q - p) - 5),
            float(margin * (active - control) - 5),
            int(q < p),
            int(active < control),
            control,
            active,
        )
    require(len(output) == len(decisions), "Duplicate policy action")
    return output


def check_row(record, draw, scenario, table, logs):
    part = record["scenarios"][scenario]
    ledger = part["ledger"]
    require(len(ledger) == 260 and len(record["later"]) == 1300, "Cohort size")
    first = outcomes(draw.pre.profiles, draw.early_truth, record["initial"], scenario, False)
    last = outcomes(draw.later, draw.late_truth, record["later"], scenario, True)
    arm = {r["id"]: r["arm"] for r in record["initial"]}
    used, selected = set(), set()
    for row in ledger:
        i = row["id"]
        require(row["intended"] == arm[i] and row["group"] == first[i][0], "Assignment mismatch")
        require(
            row["response"] == first[i][5 + row["treated"]]
            and row["observed"] == draw.available[i],
            "Trial outcome or date",
        )
        require((row["block"], row["treated"]) not in used, "Duplicate block arm")
        used.add((row["block"], row["treated"]))
        if row["treated"]:
            selected.add(i)
    require({r["id"] for r in ledger} == set(first), "Incomplete trial")
    flags = gates(ledger)
    require(flags == part["gate"]["open"], "Gate differs from independent rule")
    for name in POLICIES:
        r = table[record["seed"], scenario, name]
        require(
            r["notice"] == NOTICE and r["input_hash"] == record["input_hash"], "Pilot provenance"
        )
        require([int(r["low_open"]), int(r["high_open"])] == flags[name], "Published gate")
        initial = first.keys() if name == "immediate" else [] if name == "none" else selected
        overhead = 0 if name in ("immediate", "none") else 120 + 0.5 * len(ledger)
        start = [first[i] for i in initial]
        end = [v for v in last.values() if flags[name][v[0]]]
        require(5 * len(start) + overhead <= 1300 and 5 * len(end) <= 6500, "Stage budget")

        def near(tag, x):
            same(float(r[tag]), x, tag, tolerance=5.01e-7)

        for label, stage, fee in (("pilot", start, overhead), ("later", end, 0)):
            near(label + "_score", fsum(v[1] for v in stage) - fee)
            near(label + "_total_cost", 5 * len(stage) + fee)
            near(label + "_contacts", len(stage))
            near(label + "_overhead", fee)
            near(label + "_unprofitable", sum(v[1] <= 0 for v in stage))
            near(label + "_harmful", sum(v[3] for v in stage))
            near(label + "_realized_backfire", sum(v[4] for v in stage))
        combined = start + end
        amount = fsum(v[1] for v in combined) - overhead
        near("score", amount)
        near("realized", fsum(v[2] for v in combined) - overhead)
        near("harmful", sum(v[3] for v in combined))
        near("observed_backfire", sum(v[4] for v in combined))
        logs[scenario, name].append(
            (
                amount,
                any(flags[name]),
                fsum(v[1] for v in end),
                sum(v[3] for v in start),
                sum(v[3] for v in end),
            )
        )


def verify():
    saved = json.loads((PILOT / "summary.json").read_bytes())
    require(
        saved["notice"] == NOTICE
        and saved["seeds"] == list(SEEDS)
        and saved["code"] == model_version(),
        "Pilot code or seeds",
    )
    paths = [
        PILOT / "summary.json",
        PILOT / "by_seed.csv",
        HERE / "pilot.py",
        HERE / "replay.py",
        ROOT / "quality/paired/reference.py",
    ]
    source = {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
        for p in paths
    }
    with (PILOT / "by_seed.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    table = {(int(r["seed"]), r["scenario"], r["policy"]): r for r in rows}
    require(len(table) == len(rows) == 720, "Duplicate or missing pilot rows")
    logs = defaultdict(list)
    null = defaultdict(list)
    for seed in SEEDS:
        record = api.run(seed)
        draw = population.generate(seed)
        cases = record["scenarios"]
        for field in ("ledger", "gate"):
            require(cases["stable"][field] == cases["reversal"][field], "Future treatment leaked")
        for scenario in REGIMES:
            check_row(record, draw, scenario, table, logs)
        counts = calibration(cases["stable"]["ledger"], seed)
        for name in POLICIES[2:]:
            null[name].append(counts[name])
    result = {}
    for scenario in REGIMES:
        published = saved["scenarios"][scenario]["methods"]
        for tag in POLICIES:
            tests = logs[scenario, tag]
            expected = published[tag]
            same(fsum(x[0] for x in tests) / 30, expected["total"], "Pilot total")
            same(sum(x[1] for x in tests), expected["any_open"], "Pilot opening")
            same(sum(x[2] < 0 for x in tests), expected["opened_negative"], "Loss after rollout")
            same(
                sum(x[3] for x in tests) / 30, expected["pilot"]["harmful"], "Pilot adverse effect"
            )
            same(
                sum(x[4] for x in tests) / 30,
                expected["later"]["harmful"],
                "Rollout adverse effect",
            )
        selected = logs[scenario, "lower95"]
        change = paired(
            [x[0] - y[0] for x, y in zip(selected, logs[scenario, "immediate"], strict=True)]
        )
        main = published["lower95"]["vs_immediate"]
        for k in ("mean", "sd", "median", "wins", "losses", "ties", "p10"):
            same(change[k], main[k], "Contrast vs immediate rollout")
        for actual, expected in zip(change["ci95"], main["ci95"], strict=True):
            same(actual, expected, "Interval vs immediate rollout")
        result[scenario] = dict(
            opened=sum(x[1] for x in selected),
            losses_after_expansion=sum(x[2] < 0 for x in selected),
            losses_total=sum(x[0] < 0 for x in selected),
            mean_score=fsum(x[0] for x in selected) / 30,
            vs_immediate=change["mean"],
            average_harmful_trial=sum(x[3] for x in selected) / 30,
        )
    for tag, counts in null.items():
        saved_counts = saved["posthoc_break_even"]["results"][tag]
        require(
            counts == saved_counts["by_seed"] and sum(counts) == saved_counts["opened"],
            "Post hoc break-even",
        )
        interval = paired([x / 64 for x in counts])["ci95"]
        if interval is None:
            require(saved_counts["by_seed_ci95"] is None, "Degenerate sample")
        else:
            for x, y in zip(interval, saved_counts["by_seed_ci95"], strict=True):
                same(x, y, "Break-even interval")
    require(model_version() == saved["code"], "Pilot source changed")
    return dict(
        disclaimer=NOTICE,
        source_sha256=source,
        model_version=saved["code"],
        records=len(table),
        lower95=result,
        posthoc_trials=64 * 30,
        posthoc_openings={k: sum(v) for k, v in null.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    options = parser.parse_args()
    report = verify()
    dest = HERE / "pilot.json"
    text = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False, sort_keys=True)
    if options.write:
        dest.write_text(text + "\n", encoding="utf8")
    require(json.loads(dest.read_bytes()) == report, "Saved pilot replay differs")
    print(text)
