"""Synthetic-only, independently tabulated test data. No source directories are consulted."""

from __future__ import annotations

import csv
from dataclasses import asdict
import gzip
from io import StringIO
from math import sqrt
from pathlib import Path
from statistics import fmean, median, stdev

from scipy.stats import beta, binom, t

from . import ARMS, NOTICE, VERSION, Pins, canonical, digest, filename, line


def header(n):
    seeds = list(range(1_950_000_000, 1_950_000_000+n))
    runtime = dict(python="3.10.7", implementation="CPython", machine="AMD64", platform="win32",
                   libraries=dict(numpy="2.2.6", scipy="1.15.3", psutil="7.0.0", threadpoolctl="3.6.0"))
    return seeds, dict(version=VERSION, disclaimer=NOTICE, mode="trial", n=n,
                       plan_sha256=digest(line(seeds)), lock_sha256=digest(b"fixture-only"), runtime=runtime)


def outcome(i, use):
    worlds = {}
    for j, name in enumerate(("base", "shift", "reversal")):
        net = float((i % 11 + j if use else 0))
        worlds[name] = dict(score=net-(3298 if use else 3300), net_k=net, fee_k=3298. if use else 3300.,
                            shortfall_k=0., capital_k=100.*use, el_k=1.*use, plan_capital_k=100.*use,
                            plan_el_k=1.*use, reviews_count=0, increases_count=use,
                            regions_k=[0., 0., 0., 100.*use])
    d = dict(union=0, total=0, regions=[0]*4, shortfall_k=0., es95_k=0., slack_k=165000.-100.*use,
             el_over=0, double_hot=0, correlated=0, lower_caps=0, more_use=0)
    return dict(worlds=worlds, wide=worlds, diagnostic=d, event=int(bool(use) and i <= 7))


def body(i, seed, previous):
    plans = [dict(key=name, plan_value_k=-3290. if name.startswith("d") else -3300.,
                  picks=[0] if name.startswith("d") else [], status="FEASIBLE", prices=[0.]*15,
                  upper_k=0.) for name in ("saturation", *(f"b=0.{180-5*k:03}" for k in range(21)),
                                            *(f"d=0.{30-k:02}" for k in range(21)))]
    trace = {}
    for level, k in zip(("02", "03", "04", "05"), (11, 19, 28, 37)):
        trace[level] = dict(scalar=dict(counts=[40], cutoff=k, passed=0, selected="saturation"),
                            conditional=dict(counts=[12] if k == 11 else [12, 38], cutoff=k,
                                             passed=int(k != 11), selected="saturation" if k == 11 else "d=0.30"))
    chosen = {arm: [0] if arm in ("conditional", "conditional_03", "conditional_04") else [] for arm in ARMS}
    rows = [outcome(i, j) for j in (0, 1)]
    return dict(version=VERSION, disclaimer=NOTICE, index=i, seed=seed, previous=previous,
                input_hash=digest(f"fixture-{i}".encode()), plans=plans, calibration=trace,
                plans_hash=digest(canonical(plans)), selected=chosen, selected_hash=digest(canonical(chosen)),
                streams=dict(public=[0], score=[2], calibration=[106, 1], event=[106, 2], diagnostic=[106, 3]),
                methods={arm: rows[len(v)] for arm, v in chosen.items()})


def compress(b):
    return gzip.compress(line(dict(body=b, sha256=digest(canonical(b)))), compresslevel=6, mtime=0)


def fixture_row(i, arm):
    # Closed-form fields for a zero-action portfolio or one fixed proposal.
    used = int(arm in ("conditional", "conditional_03", "conditional_04"))
    fee = 3300.-2*used
    row = dict(event=int(i <= 7 and used), fallback=int(arm.startswith("scalar") or arm == "conditional_02"),
               plan_capital_k=100.*used, plan_el_k=1.*used, reserve_pct=100*(165000-100*used)/165000,
               fee_k=fee, reviews_count=0, increases_count=used)
    for j, w in enumerate(("base", "shift", "reversal")):
        net = float((i % 11 + j)*used)
        row.update({w: net-fee, w+"_net_k": net, w+"_shortfall_k": 0., w+"_el_k": 1.*used, w+"_wide": net-fee})
    avg = float((i % 11 + 1)*used)
    s = avg-fee
    row.update(score=s, wide_score=s, avg_net_k=avg, avg_shortfall_k=0.,
               penalty0=s, penalty2=s, weight0=s, weight50=s)
    row.update(aux_correlated=0., aux_double_hot=0., aux_el_over=0., aux_es95_k=0., aux_lower_caps=0.,
               aux_more_use=0., aux_region0=0., aux_region1=0., aux_region2=0., aux_region3=0.,
               aux_shortfall_k=0., aux_slack_k=165000.-100*used, aux_total=0., aux_union=0.)
    return row


def expected(seeds, m, tail):
    n = len(seeds)
    rows = [{arm: fixture_row(i, arm) for arm in ARMS} for i in range(1, n+1)]
    fields = list(rows[0]["scalar"])
    buf = StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["index", "seed", "method", *fields, "disclaimer"])
    for i, row in enumerate(rows):
        for name, method in row.items():
            writer.writerow([i+1, seeds[i], name, *method.values(), NOTICE])
    avg = {arm: {k: fmean(r[arm][k] for r in rows) for k in fields} for arm in ARMS}
    pairs = {}
    for k in fields:
        values = [r["conditional"][k]-r["scalar"][k] for r in rows]
        pairs[k] = dict(mean=fmean(values), se=stdev(values)/sqrt(n))
    pairs["avoided_shortfall_k"] = dict(mean=0., se=0.)
    a = [3+i % 11 for i in range(1, n+1)]
    mean, sd, se = fmean(a), stdev(a), stdev(a)/sqrt(n)
    q, rem = divmod(n-1, 10)
    p10 = sorted(a)[q] + rem/10*(sorted(a)[q+1]-sorted(a)[q])
    excluded = sorted(range(n), key=lambda j: -a[j])[:n//100]
    primary = dict(n=n, mean=mean, sd=sd, se=se, median=median(a), p10=p10, wins=n, losses=0, ties=0,
                   trimmed_mean=fmean(x for j, x in enumerate(a) if j not in excluded),
                   removed_positions=[j+1 for j in excluded])
    risk = {}
    for arm, count in (("scalar", 0), ("conditional", min(7, n))):
        p = float(binom.cdf(count, n, .05))
        risk[arm] = dict(events=count, threshold_met=p <= .05, p=p,
                         upper95=1. if count == n else float(beta.ppf(.95, count+1, n-count)))
    opened = all(x["threshold_met"] for x in risk.values())
    econ = dict(status="NOT_OPENED", lower95=None, p=None)
    if opened:
        lower = mean-float(t.ppf(.95, n-1))*se
        econ = dict(status="PASS" if lower > 0 else "FAIL", lower95=lower, p=float(t.sf(mean/se, n-1)))
    gates = dict(risk=dict(status="PASS" if opened else "FAIL", arms=risk), economic=econ,
                 passed=econ["status"] == "PASS")
    return dict(version=VERSION, disclaimer=NOTICE, manifest=m, tail_sha256=tail,
                gates=gates, primary=primary, methods=avg, paired=pairs,
                fallback_counts=dict(scalar=n, conditional=0),
                warning="Paired t is approximate. Secondary outcomes are descriptive only."), buf.getvalue().encode()


def create(folder: Path, n: int):
    folder.mkdir()
    (folder / "records").mkdir()
    (folder / ".lease").write_bytes(b"1")
    seeds, m = header(n)
    (folder / "manifest.json").write_bytes(line(m))
    previous = digest(canonical(m))
    for i, seed in enumerate(seeds, 1):
        b = body(i, seed, previous)
        (folder / filename(i)).write_bytes(compress(b))
        previous = digest(canonical(b))
    summary, csv_bytes = expected(seeds, m, previous)
    (folder / "summary.json").write_bytes(line(summary))
    (folder / "scores.csv").write_bytes(csv_bytes)
    return Pins(m["plan_sha256"], m["lock_sha256"], previous, digest(line(summary)))


def arguments(pins):
    return [arg for k, v in asdict(pins).items() for arg in ("--"+k.replace("_", "-"), v)]
