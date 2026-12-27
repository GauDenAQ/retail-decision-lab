"""Recreate the two design-stage tables and save only replay fingerprints, no microdata."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import fsum, sqrt
from pathlib import Path

from threadpoolctl import threadpool_limits

from . import NOTICE, capture, gates
from .book import (C, DEV, EL, EPS, OLD, PAIRS, R, STEPS, WORLDS, book, canonical,
                   digest, same, scenarios, validate_grid)
from .gates import require
from .noise import CAL, DIAG, choose, events, exposures, sample, tail, worst

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[1] / "research" / "reserve_design"
REPLAY = HERE / "archive.json"


def average(values):
    return fsum(values) / len(values)


def contrast(changes):
    d = gates.paired(changes)
    x, sd = d["mean"], d["sd"]
    margin = gates.critical(len(changes)-1, .975)*sd / sqrt(len(changes))
    return dict(mean=x, sd=sd, lo=min(changes), hi=max(changes),
                ci95=[x-margin, x+margin] if sd else None,
                wins=sum(z > 1e-8 for z in changes),
                losses=sum(z < -1e-8 for z in changes))


def _ledger(row):
    keep = ("score", "net_k", "fee_k", "shortfall_k", "increases_count", "reviews_count")
    return dict(**{k: row[k] for k in keep}, el_excess_k=max(0., row["el_k"]-EL),
                reserve_pct=5000*row["fee_k"]/C, over_count=int(row["capital_k"] > C+EPS),
                regions_over_count=sum(z > R+EPS for z in row["regions_k"]))


def _select(plans, counts, quality):
    trace, picked = choose(plans, counts)
    for details in trace.values():
        details["bound_gap"] = quality[STEPS.index(details["selected"])]["gap"]
        del details["cutoff"]
    return trace, picked


def replay(seed):
    plans, controls = capture.capture(seed)
    b = book(seed)
    quality = validate_grid(b, plans)
    require(set(controls) == set(OLD), "five archive controls")
    noise = sample(seed, 100, 1)
    menus = [row["picks"] for row in plans]
    original = events(b, menus, noise, "low")
    raised = events(b, menus, noise)
    require(all(l <= h for l, h in zip(original, raised)), "envelope inversion")
    primary, first = _select(plans, original, quality)
    secondary, second = _select(plans, raised, quality)
    del noise
    titles = [*OLD, *PAIRS, *PAIRS]
    all_menus = [controls[name] for name in OLD] + [d[name] for d in (first, second) for name in PAIRS]
    noise = sample(seed, 100, 2)
    shortage, _, one = worst(exposures(b, all_menus, noise, scenario="low"), position=noise[2])
    wider = events(b, all_menus, noise, "wide")
    envelope = events(b, all_menus, noise)
    rows = [dict(seed=seed, methods={}, paths=tr) for tr in (primary, secondary)]
    for i, (name, picks) in enumerate(zip(titles, all_menus)):
        b.check(picks, name)
        old = i < 7
        risk = dict(union=int((shortage[:, i] > EPS).sum()), one=int((one[:, i] > EPS).sum()),
                    wider=wider[i], mean_shortfall=float(shortage[:, i].mean()),
                    es95=tail(shortage[:, i]))
        require(risk["one"] <= risk["union"] <= envelope[i] and wider[i] <= envelope[i],
                "risk nesting")
        if not old:
            risk["envelope"] = envelope[i]
        ph = sha256(json.dumps(picks).encode()).hexdigest()
        worlds = {sc: _ledger(row) for sc, row in scenarios(seed, b, picks).items()}
        rows[int(not old)]["methods"][name] = dict(plan_hash=ph, risk=risk, worlds=worlds)
    stamp = dict(seed=seed, input_hash=b.input_hash, candidate_sha256=[digest(x["picks"]) for x in plans],
                 controls={name: digest(controls[name]) for name in OLD},
                 upper_gap_k=round(max(x["gap"] for x in quality), 7))
    return rows, stamp


def aggregate(rows):
    results, scores = {}, {}
    for name in rows[0]["methods"]:
        records = [r["methods"][name] for r in rows]
        scores[name] = [average([v["worlds"][scene]["score"] for scene in WORLDS]) for v in records]
        risk = {}
        for k in records[0]["risk"]:
            divisor = 1 if k in ("mean_shortfall", "es95") else DIAG
            risk[k] = average([v["risk"][k]/divisor for v in records])
        union = [v["risk"]["union"] for v in records]
        risk.update(max_union=max(union)/DIAG, above_5pct_estimate=sum(20*k > DIAG for k in union))
        scenes = {}
        for scene in WORLDS:
            values = [x["worlds"][scene] for x in records]
            metrics = {k: average([v[k] for v in values]) for k in values[0]}
            scenes[scene] = dict(**metrics, any_over=sum(v["shortfall_k"] > EPS for v in values),
                                 el_over=sum(v["el_excess_k"] > EPS for v in values))
        results[name] = dict(risk=risk, scenes=scenes, score=average(scores[name]))
        if name in PAIRS:
            results[name]["fallback"] = sum(v["paths"][name]["selected"] == "saturation" for v in rows)
    estimates = {key: contrast([a-b for a, b in zip(scores["conditional"], values)])
                 for key, values in scores.items() if key != "conditional"}
    return dict(conditional_minus=estimates, methods=results), scores


def execute():
    files = [DESIGN / name for name in ("development.json", "followup.json")]
    stored = [json.loads(f.read_bytes()) for f in files]
    refs, initial, extension = [], [], []
    with threadpool_limits(limits=1):
        for i, seed in enumerate(DEV):
            pair, ref = replay(seed)
            for obj, fresh in zip(stored, pair):
                same(obj["rows"][i], fresh, f"RDL-100.{seed}")
            refs.append(ref)
            initial.append(pair[0])
            extension.append(pair[1])
            print(seed, "43 plans and both archived rows checked", flush=True)
    first, scores0 = aggregate(initial)
    second, scores1 = aggregate(extension)
    difference = {k: contrast([x-y for x, y in zip(scores1[k], scores0[k])]) for k in PAIRS}
    same(stored[0], dict(calibration=CAL, evaluation=DIAG, cutoff=gates.cutoff(CAL), rows=initial,
                         summary=first, disclaimer=NOTICE, purpose="development only"), "original")
    same(stored[1], dict(change=difference, summary=second, rows=extension, disclaimer=NOTICE,
                         purpose="post hoc development, same draws"), "post hoc")
    return dict(disclaimer=NOTICE, stage="development", seeds=len(DEV), checked_plans=43*len(DEV),
                checked_methods=9*len(DEV), score_ledgers=27*len(DEV), gate_arithmetic=gates.analytical(),
                primary_contrast=first["conditional_minus"]["scalar"],
                extension_contrast=second["conditional_minus"]["scalar"],
                input_tables={f.name: digest(obj) for f, obj in zip(files, stored)}, references=refs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    options = parser.parse_args()
    print(NOTICE)
    if options.write and REPLAY.exists():
        raise FileExistsError("Reference table already exists")
    result = execute()
    if options.write:
        with REPLAY.open("xb") as stream:
            stream.write(canonical(result) + b"\n")
    else:
        same(json.loads(REPLAY.read_bytes()), result)
    print("RDL-100 checked", result["checked_plans"], result["score_ledgers"])
