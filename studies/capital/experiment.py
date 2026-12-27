"""Replay only the prescribed development pairs. No network or external data."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import statistics as stats
import sys
from time import perf_counter, process_time

import lab  # noqa: F401  # configure src and thread limits before NumPy
import numpy as np
import psutil
import scipy
from scipy.stats import t
from threadpoolctl import threadpool_limits

from . import api, verify
from .contract import NOTICE, UNIT, N, NAMES, stamp
from .policy import Portfolio

HERE = Path(__file__).resolve().parent
SEEDS = range(3301, 3331)
CASES = ("base", "shift")
CONTROLS = ("baseline", "reference", "tier")
# Equal mean and variance of the common factor, different grids.
COARSE = ((.84, .12), (1.04, .76), (1.24, .12))
DENSE = tuple((.84 + i*.05, p) for i, p in enumerate(
    (.035, .08, .12, .16, .21, .16, .12, .08, .035)))
VARIANTS = {"grid3": {"common": COARSE}, "grid9": {"common": DENSE},
            "no_private": {"private": ((1., 1.),)}, "no_common": {"common": ((1.04, 1.),)}}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sources():
    paths = [*HERE.glob("*.py"), HERE / "PROTOCOL.md"]
    root = HERE.parents[1]
    paths += [root / p for p in ("projects/P04/model.py", "src/retail_lab/world.py",
                                "research/p04_audit/audit.py", "requirements.lock")]
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in sorted(paths)}


def paired(xs):
    mean, sd = stats.mean(xs), stats.stdev(xs)
    interval = None
    if sd:
        radius = float(t.ppf(.975, len(xs)-1)) * sd / len(xs)**.5
        interval = [mean-radius, mean+radius]

    def counts(eps):
        return [sum(x > eps for x in xs), sum(abs(x) <= eps for x in xs),
                sum(x < -eps for x in xs)]

    return dict(mean=mean, sd=sd, ci95=interval, median=stats.median(xs),
                p10=float(np.quantile(xs, .1)), worst=min(xs), best=max(xs),
                wtl=counts(1e-8), wtl_protocol=counts(1e-7),
                worst_seed=SEEDS[xs.index(min(xs))], best_seed=SEEDS[xs.index(max(xs))])


def describe(rows):
    def column(key):
        return [r[key] for r in rows]

    return dict(mean={k: stats.mean(column(k)) for k in (
                    "score", "net_k", "fee_k", "excess_k", "region_excess_k", "shortfall_k",
                    "net_delta_k", "plan_capital_k", "plan_score_k", "reserve_pct",
                    "reviews_count", "increases_count", "el_k", "el_excess_k")},
                total_over=sum(column("over_count")),
                any_region_over=sum(x > 0 for x in column("regions_over_count")),
                any_shortfall=sum(x > 1e-7 for x in column("shortfall_k")),
                el_over=sum(x > 1e-7 for x in column("el_excess_k")),
                max_excess_k=max(column("excess_k")), max_shortfall_k=max(column("shortfall_k")),
                min_reserve_pct=min(column("reserve_pct")), max_reserve_pct=max(column("reserve_pct")))


def compare(results):
    candidate = results["candidate"]
    def differences(name, rate):
        return [(a["score"]-b["score"]) + (1-rate)*(a["shortfall_k"]-b["shortfall_k"])
                for a, b in zip(candidate, results[name])]

    return dict(outputs={name: describe(rows) for name, rows in results.items()},
                paired={name: paired(differences(name, 1)) for name in results if name != "candidate"},
                penalty_sensitivity={str(rate): {name: stats.mean(differences(name, rate))
                                     for name in CONTROLS} for rate in (0, .5, 1, 2)})


def _peak_mib():
    if os.name == "nt":
        return psutil.Process().memory_info().peak_wset / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 1024)


def benchmark(n):
    start = perf_counter()
    w, truth = api.make_world(n, 3301)
    data = api.model.generate(w, {})
    generated = perf_counter()
    controls = [api.model.solve(data, {}), api.fixed(data, .05), api.model.baseline(data, {})]
    choices = [[r["offer"] for r in d["rows"]] for d in controls]
    compared = perf_counter()
    p = Portfolio(data)
    sol = p.solve(choices)
    solved = perf_counter()
    api.evaluate(data, truth, "base", p, sol.picks, sol.status)
    return dict(n=n, offers=p.m, variables=p.m + 5*p.s, generate_s=generated-start,
                controls_s=compared-generated, candidate_s=solved-compared,
                candidate_score_s=perf_counter()-solved, cumulative_peak_mib=_peak_mib())


def _alternatives(data, base):
    controls = [base["decisions"][k] for k in CONTROLS]
    out = {}
    for pct in (2.5, 7.5, 10):
        decision = api.fixed(data, pct/100)
        js = [r["offer"] for r in decision["rows"]]
        check(decision["status"] == "FEASIBLE", "fixed timeout")
        out[f"fixed_{pct}"] = js
    variants = {}
    for name, kwargs in {"main": {}, **VARIANTS}.items():
        p = Portfolio(data, **kwargs)
        sol = p.solve(controls)
        check(sol.status == "FEASIBLE", "scenario LP timeout")
        if name == "main":
            check(sol.picks == base["decisions"]["candidate"], "unstable decisions")
        else:
            out[name] = sol.picks
        variants[name] = dict(frac=sol.fractional, floor_gain=sol.value-sol.floor_value,
                              safeguard_gain=sol.value-sol.repaired_value, gap=sol.bound-sol.value,
                              gap_pct=100*(sol.bound-sol.value)/abs(sol.value),
                              swaps=len(set(sol.picks) ^ set(base["decisions"]["candidate"])))
    return out, variants


def development():
    start, cpu = perf_counter(), process_time()
    hashes = sources()
    times = defaultdict(list)
    groups = {s: defaultdict(list) for s in CASES}
    trace, diagnostics = [], defaultdict(list)
    max_bytes, audits = 0, 0
    fields = ("score", "net_k", "fee_k", "excess_k", "region_excess_k", "reserve_pct")
    for seed in SEEDS:
        records = {}
        for sc in CASES:
            before = perf_counter()
            rec = api.run(seed, sc)
            after = perf_counter()
            times["run_s"].append(after-before)
            payload = json.dumps(rec, allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode()
            max_bytes = max(max_bytes, len(payload))
            records[sc] = json.loads(payload)
            serialized = perf_counter()
            times["roundtrip_s"].append(serialized-after)
            issues = api.audit(records[sc])
            times["audit_s"].append(perf_counter()-serialized)
            check(not issues, (seed, sc, issues))
            audits += 1
            for name in NAMES:
                row = rec["methods"][name]
                check(row["status"] == "FEASIBLE" and row["violations"] == 0, (seed, sc, name))
                groups[sc][name].append(row)
        base, shift = records.values()
        for field in ("decisions", "input_hash", "certificate"):
            check(base[field] == shift[field], ("scenario leak", seed, field))
        world, _ = api.make_world(N, seed)
        data = api.model.generate(world, {})
        alt, diag = _alternatives(data, base)
        for key, values in diag.items():
            diagnostics[key].append(values)
        raw = verify._profiles(seed, N)
        hidden = verify._hidden(seed, N)
        for sc in CASES:
            # Independently score all sensitivity decisions on the same reconstructed ledger.
            offers = verify._offers(raw, hidden, 1.1 if sc == "shift" else 1.)
            for name, js in alt.items():
                kpi = verify._calculate(name, js, offers)
                if name.startswith("fixed"):
                    alloc = 1 - float(name.split("_")[1])/100
                    check(kpi["plan_capital_k"] <= 55*N*alloc + 1e-7 and
                          kpi["plan_region_max_k"] <= 55*N*.31*alloc + 1e-7, "reserve limit")
                kpi["net_delta_k"] = kpi["net_k"] - groups[sc]["baseline"][-1]["net_k"]
                groups[sc][name].append(kpi)
        trace.append(dict(seed=seed, input_hash=base["input_hash"],
                          decisions_hash=stamp(base["decisions"]),
                          **{s: {name: [round(groups[s][name][-1][f], 8) for f in fields]
                                 for name in NAMES} for s in CASES}))
    summary = {sc: compare(groups[sc]) for sc in CASES}
    quality = {k: {field: dict(mean=stats.mean(v[field] for v in vs),
                               maximum=max(v[field] for v in vs))
                   for field in vs[0]} for k, vs in diagnostics.items()}
    loads = [benchmark(n) for n in (1000, 2000, 3000)]
    check(sources() == hashes, "sources changed during replay")
    return dict(disclaimer=NOTICE, unit=UNIT, n=N, source_hashes=hashes, seeds=[SEEDS.start, SEEDS.stop-1],
                version=dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__),
                verified_records=audits, violations=0, scenarios=summary, quality=quality,
                performance=dict(threads=1, peak_mib=_peak_mib(), max_json_bytes=max_bytes,
                                 loads=loads, elapsed_s=perf_counter()-start, cpu_s=process_time()-cpu,
                                 **{name: dict(first=vs[0], mean=stats.mean(vs), maximum=max(vs))
                                    for name, vs in times.items()}),
                paired_fields=fields, trace=trace)


def main():
    if sys.argv[1:] not in ([], ["--save"]):
        raise SystemExit("usage: python -m studies.capital.experiment [--save]")
    with threadpool_limits(limits=1):
        evidence = development()
    if "--save" in sys.argv:
        with (HERE / "development.json").open("x", encoding="utf8", newline="\n") as f:
            json.dump(evidence, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")
    print(json.dumps({k: v for k, v in evidence.items() if k not in ("trace", "source_hashes")},
                     ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
