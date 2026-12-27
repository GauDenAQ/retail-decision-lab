"""Check the public dry panel, with inference disabled even on perfect results."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from io import StringIO
from math import fsum
from re import fullmatch

from threadpoolctl import threadpool_limits

from . import NOTICE, gates, review
from .book import C, DEV, METHODS, PAIRS, WORLDS, canonical, digest, same
from .gates import require
from .noise import DIAG

OUTPUT = review.HERE / "checked_dry.json"


def _avg(a):
    return fsum(a)/len(a)


def flatten(body, name):
    """Recompute all numeric summary fields from the verified methods."""
    result = body["methods"][name]
    metrics = result["worlds"]
    planning = metrics["base"]
    head = name.split("_", 1)
    suffix = head[1] if len(head) > 1 else "05"
    fallback = int(head[0] in PAIRS and
                   body["calibration"][suffix][head[0]]["selected"] == "saturation")
    line = dict(event=result["event"], fallback=fallback,
                plan_capital_k=planning["plan_capital_k"], plan_el_k=planning["plan_el_k"],
                reserve_pct=100*(1-planning["plan_capital_k"]/C), fee_k=planning["fee_k"],
                reviews_count=planning["reviews_count"], increases_count=planning["increases_count"])
    for key in WORLDS:
        line[key] = metrics[key]["score"]
        for val in ("net_k", "shortfall_k", "el_k"):
            line[key+"_"+val] = metrics[key][val]
        line[key+"_wide"] = result["wide"][key]["score"]
    gross = fsum(v["net_k"] for v in metrics.values()) / 3
    risk = fsum(v["shortfall_k"] for v in metrics.values()) / 3
    fee = planning["fee_k"]
    low, high, reversed_ = (metrics[key]["score"] for key in WORLDS)
    line.update(score=gross-fee-risk, wide_score=fsum(v["score"] for v in result["wide"].values())/3,
                avg_net_k=gross, avg_shortfall_k=risk, penalty0=gross-fee, penalty2=gross-fee-2*risk,
                weight0=(low+reversed_)/2, weight50=(low + 2*high + reversed_)/4)
    extra = {}
    for key, amount in result["diagnostic"].items():
        if key == "regions":
            extra.update({f"aux_region{j}": val/DIAG for j, val in enumerate(amount)})
        else:
            extra["aux_"+key] = amount if key.endswith("_k") else amount/DIAG
    return {**line, **dict(sorted(extra.items()))}


def expected(panel, manifest, tail):
    """Re-aggregate by the independent unit, with every inferential gate disabled."""
    n = len(panel)
    require(manifest["mode"] == "dry" and n == manifest["n"], "dry only")
    fields = list(panel[0]["scalar"])
    average = {name: {k: _avg([p[name][k] for p in panel]) for k in fields} for name in METHODS}
    comparisons = {}
    for item in fields:
        values = [p["conditional"][item] - p["scalar"][item] for p in panel]
        c = gates.paired(values, inference=False)
        comparisons[item] = dict(mean=c["mean"], se=c["se"])
    shortage = comparisons["avg_shortfall_k"]
    comparisons["avoided_shortfall_k"] = dict(mean=-shortage["mean"], se=shortage["se"])
    contrasts = [fsum(p["conditional"][k]-p["scalar"][k] for k in WORLDS)/3 for p in panel]
    result = gates.paired(contrasts, inference=False)
    # The dry sample contains only 10 to 30 cases. No 1% tail is removed.
    primary = {k: v for k, v in result.items() if k not in ("lower95", "p")}
    primary.update(wins=sum(x > 1e-8 for x in contrasts), losses=sum(x < -1e-8 for x in contrasts),
                   removed_positions=[], trimmed_mean=result["mean"])
    return dict(version=review.VERSION, disclaimer=NOTICE, manifest=manifest, tail_sha256=tail,
                gates={step: dict(status="DISABLED") for step in ("risk", "economic")},
                methods=average, paired=comparisons, primary=primary,
                fallback_counts={k: sum(p[k]["fallback"] for p in panel) for k in PAIRS},
                warning="Paired t is approximate. Secondary outcomes are descriptive only.")


def check_csv(content, panel):
    reader = csv.reader(StringIO(content))
    fields = list(panel[0]["scalar"])
    require(next(reader) == ["index", "seed", "method", *fields, "disclaimer"], "CSV header")
    pos = 0
    for i, methods in enumerate(panel):
        for name in METHODS:
            cells = next(reader, [])
            require(len(cells) == len(fields)+4 and cells[-1] == NOTICE and
                    cells[:3] == [str(i+1), str(DEV[i]), name], "CSV identity")
            for k, raw in zip(fields, cells[3:-1], strict=True):
                wanted = methods[name][k]
                got = int(raw) if type(wanted) is int else float(raw)
                same(got, wanted, "CSV " + k)
            pos += 1
    require(next(reader, None) is None, "CSV suffix")
    return pos


def run():
    spec = review.dry_manifest()
    n = spec["n"]
    order = list(DEV[:n])
    require(sha256(canonical(order) + b"\n").hexdigest() == spec["plan_sha256"], "dry sequence")
    require(fullmatch("[0-9a-f]{64}", spec["lock_sha256"]) is not None, "dry lock format")
    filenames = {f"{i:04}.json.gz" for i in range(1, n+1)}
    require({f.name for f in (review.DRY / "records").iterdir()} == filenames, "dry completeness")
    previous = digest(spec)
    panel, checks = [], []
    with threadpool_limits(limits=1):
        for index in range(1, n+1):
            row = review.load_row(index)
            note = review.inspect(row, index, previous)
            checks.append(note)
            panel.append({k: flatten(row["body"], k) for k in METHODS})
            previous = row["sha256"]
    report = expected(panel, spec, previous)
    witness = review.parse((review.DRY / "summary.json").read_bytes())
    same(witness, report, "summary", tolerance=1e-9)
    table = (review.DRY / "scores.csv").read_bytes()
    csv_rows = check_csv(table.decode("utf-8"), panel)
    return dict(disclaimer=NOTICE, mode="dry", inference=False, n=n,
                manifest=digest(spec), tail=previous, rows=checks,
                plans=n*43, calibration_paths=n*8, methods=n*len(METHODS),
                ledgers=n*len(METHODS)*6, csv_rows=csv_rows,
                csv_sha256=sha256(table).hexdigest(), summary_sha256=digest(witness))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--write", action="store_true")
    options = args.parse_args()
    print(NOTICE)
    data = run()
    if options.write:
        with OUTPUT.open("xb") as stream:
            stream.write(canonical(data) + b"\n")
    else:
        require(review.parse(OUTPUT.read_bytes()) == data, "dry reference mismatch")
    print("Dry verified", data["plans"], "plans", data["ledgers"], "ledgers. Inference OFF.")
