"""Predeclared descriptive tables for this development-only study."""

from __future__ import annotations

import csv
from io import StringIO
from statistics import mean, median

from . import NOTICE, SCENES
from .review import LOCKED, MAIN, NAMES, all_rows, read
from .runner import HERE, canonical
from .study import need

MAIN_FIELDS = ("trips", "trips4", "trips7", "demand_bundles", "shortage_bundles", "served_bundles",
               "lost4", "lost7", "lost7to9", "below90", "worst_decile", "fill_rate", "holding_k",
               "transport_k", "shortage_cost_k", "terminal_cost_k", "revision_k", "direct_k",
               "operating_k", "full_k")
WINDOWS = ("first4", "rest28", "all32")


def points(rows):
    n = len(rows)
    return dict(n=n, successes=sum(int(row["met"]) for row in rows),
                **{k: mean(row[k] for row in rows) for k in MAIN_FIELDS},
                pooled_fill=sum(row["served_bundles"] for row in rows)/sum(row["demand_bundles"] for row in rows),
                worst_fill=min(row["fill_rate"] for row in rows),
                median_fill=median(row["fill_rate"] for row in rows))


def pair(new, other):
    """How much incremental cost of the proposed opening can the 14-day period support?"""
    need(len(new) == len(other) > 0, "Wrong pairing")
    def change(k):
        return [a[k]-b[k] for a, b in zip(new, other)]
    direct = mean(change("direct_k"))
    extra = mean(change("operating_k"))
    avoided = -mean(change("shortage_bundles"))
    need(abs(direct-12*avoided-extra) < 1e-9, "Penalty decomposition")
    return dict(cost_delta_k=extra, direct_delta_k=direct, avoided=avoided, full_delta_k=mean(change("full_k")),
                opening_avoided=-mean(change("lost4")), more_met=sum(change("met")),
                cheaper=sum(x < 0 for x in change("operating_k")), equal=change("operating_k").count(0),
                costlier=sum(x > 0 for x in change("operating_k")), max_added_fee_k=-extra,
                recovered=sum(a["met"] and not b["met"] for a,b in zip(new, other)),
                reversed=sum(not a["met"] and b["met"] for a,b in zip(new, other)),
                fill_delta_pp=100*mean(change("fill_rate")), below90_delta=mean(change("below90")),
                threshold_k_per_bundle=direct/avoided if avoided else None,
                relation="above" if avoided > 0 else "below" if avoided < 0 else "constant")


def frontier(stats, service):
    """Non-dominated for expected operating cost and either fill rate or 98% pass count."""
    def dominates(better, current):
        cheap = better["operating_k"] <= current["operating_k"]
        serves = better[service] >= current[service]
        strict = better["operating_k"] < current["operating_k"] or better[service] > current[service]
        return cheap and serves and strict
    return sorted((name for name, x in stats.items() if not any(dominates(y, x) for y in stats.values())),
                  key=lambda k: (stats[k]["operating_k"], k))


def compare(records, diagnostics):
    evidence = {}
    for scene in SCENES:
        rows = {name: [r["panels"][name][scene] for r in records] for name in NAMES}
        stats = {name: points(group) for name, group in rows.items()}
        against = {k: pair(rows[MAIN], v) for k, v in rows.items() if k != MAIN}
        panels = {}
        for stage in diagnostics[0]["hindsight"][scene]:
            limits = [r["hindsight"][scene][stage] for r in diagnostics]
            least = [x["least_total_visits"] for x in limits if x["least_total_visits"] is not None]
            panels[stage] = dict(at_604=sum(x["attainable"] for x in limits), physical=len(least),
                                 mean_lost=mean(x["best_lost"] for x in limits),
                                 visits_min=min(least, default=None), visits_max=max(least, default=None),
                                 visits_mean=mean(least) if least else None)
        evidence[scene] = dict(means=stats, focus_vs=against, hindsight=panels,
                               efficient_by_fill=frontier(stats,"fill_rate"),
                               efficient_by_pass=frontier(stats,"successes"))
    # This is a sensitivity between two artificial low-first-week paths, not an inferred probability.
    price = {}
    for style in ("locked", "joint", "menu"):
        effects = {}
        for scene in ("reversal", "shift"):
            estimates = evidence[scene]["means"]
            effects[scene] = (estimates[style+"-72-150"]["operating_k"]
                              - estimates[style+"-72-0"]["operating_k"])
        a, b = effects["shift"], effects["reversal"]
        price[style] = dict(**effects, break_even_reversal=a/(a-b) if a != b else None)
    lower = [r["common"]["min_idle_if_met"] for r in diagnostics if r["common"]["physical_ok"]]
    return dict(scenarios=evidence, n=len(records), service_price=price,
                shared_lower=dict(n=len(lower), min=min(lower, default=None), max=max(lower, default=None),
                                  mean=mean(lower) if lower else None),
                quiet_idle={name: mean(r["details"][name]["quiet_idle"] for r in diagnostics)
                            for name in NAMES})


def csv_data(records):
    buf = StringIO(newline="")
    columns = ("seed","position","scene","method",*MAIN_FIELDS,"met","decision_hash","trace","notice")
    output = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    output.writeheader()
    for i, r in enumerate(records, 1):
        for scene in SCENES:
            for name in NAMES:
                card = r["panels"][name][scene]
                output.writerow(dict(seed=r["seed"], position=i, scene=scene, method=name, **card, notice=NOTICE))
    return buf.getvalue().encode("utf-8")


def results(records, diagnostics):
    windows = {"first4": slice(0,4), "rest28": slice(4,None), "all32": slice(None)}
    summary = {name: compare(records[ix], diagnostics[ix]) for name, ix in windows.items()}
    return {"summary.json":canonical(dict(notice=NOTICE, focus=MAIN, comparator=LOCKED, **summary))+b"\n",
            "limits.json":canonical(dict(notice=NOTICE, rows=[dict(seed=r["seed"], **d)
                                  for r, d in zip(records, diagnostics, strict=True)]))+b"\n",
            "observations.csv":csv_data(records)}


def verify(write=False):
    records = read()
    diagnostics = all_rows(records)
    outputs = results(records, diagnostics)
    if write:
        need(not any((HERE/key).exists() for key in outputs), "An existing result must be preserved")
        for key, raw in outputs.items():
            with (HERE/key).open("xb") as f:
                f.write(raw)
    for key, raw in outputs.items():
        need((HERE/key).read_bytes().replace(b"\r\n", b"\n") == raw, "Incorrect output: "+key)
    return dict(notice=NOTICE, seeds=len(records), methods=len(NAMES), ledger_rows=len(records)*len(NAMES)*3,
                retrospective_bounds=len(records)*len(SCENES)*8)
