"""Reproduce the complete development set locally. Never writes outside .cache/inventory."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import statistics as st
import sys
import time

import numpy as np
import psutil
from threadpoolctl import threadpool_limits, threadpool_info

from projects.P13 import model
from .api import _score, audit, run
from .audit import demand, ledger
from .forecast import ORIGINS, GAP, fit
from .policy import reprice, select
from .spec import CONFIG, DISCLAIMER, LEVELS, METHODS, UNIT, digest, instance

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEEDS = range(3501, 3531)
SCENARIOS = {**LEVELS, "high": 160}
COMPARATORS = ("baseline", "reference", "periodic", "mean_plus2", "pooled")
T_95_DF29 = 2.045229642132703
PROCESS = psutil.Process()


def fingerprints() -> dict:
    paths = [*sorted(HERE.glob("*.py")), HERE/"PROTOCOL.md", ROOT/"requirements.lock",
             ROOT/"projects/P13/model.py", ROOT/"src/retail_lab/world.py",
             ROOT/"src/retail_lab/__init__.py"]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(
        p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in paths}


def require(test, error):
    if not test:
        raise AssertionError(error)


def write(path, value, *, pretty=False):
    tmp = path.with_suffix(".tmp")
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False,
                     indent=2 if pretty else None, separators=(",", ": " if pretty else ":"))
    tmp.write_text(raw+"\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def extra(data, locked):
    forecasts = fit(data["history"])
    rounded = np.floor(forecasts.mean + 0.5).astype(int).tolist()
    estimated = fit(data["history"], individual=False)
    original = model.solve(data, CONFIG)["rows"]
    buffered = model.buffered(data, CONFIG)["rows"]
    require(locked["baseline"] == original and locked["reference"] == buffered, "P13 parity")
    return forecasts, dict(
        periodic=model.baseline(data, CONFIG)["rows"],
        mean_plus2=model.buffered(dict(data, forecast=rounded), CONFIG)["rows"],
        pooled=select(data, estimated.paths, [original, buffered]),
    )


def diagnostics(data, forecasts, requests):
    past = np.asarray(data["history"])
    comparison = []
    for r in ORIGINS:
        train = past[:, :r-GAP]
        pred = np.maximum(train, 0).sum(axis=1) / np.maximum(1, (train >= 0).sum(axis=1))
        comparison.append(np.repeat(pred[:, None], 7, axis=1))
    held = past[:, ORIGINS[0]:]
    valid = held >= 0
    q90 = np.quantile(forecasts.paths, 0.90, axis=1, method="inverted_cdf")
    return dict(
        cv_mae=float(np.abs(forecasts.validation - held)[valid].mean()),
        cv_constant_mae=float(np.abs(np.hstack(comparison) - held)[valid].mean()),
        future_mae=float(np.abs(forecasts.mean - requests).mean()),
        rounded_mae=float(np.abs(np.floor(forecasts.mean + 0.5) - requests).mean()),
        p13_mae=float(np.abs(np.array(data["forecast"]) - requests).mean()),
        upper90_coverage=float((requests <= q90).mean()),
        scale_sd=float(forecasts.scale.std()),
    )


def planning_evidence(data, forecasts, locked):
    """Measure decision changes and verify that both incumbents were attainable."""
    calendars = np.stack([model._book(data, locked[k]) for k in METHODS], axis=1)
    costs = reprice(data, forecasts.paths, calendars)
    require(costs[:, 2].sum() <= min(costs[:, 0].sum(), costs[:, 1].sum()), "missed incumbent")
    old, new = calendars[:, 1], calendars[:, 2]
    matched = (old > 0) & (new > 0)
    return dict(new_slots=int(((old == 0) & (new > 0)).sum()),
                raised=int(((new > old) & matched).sum()),
                lowered=int(((new < old) & matched).sum()),
                unchanged=int(((new == old) & matched).sum()))


def trial(folder, seed, times):
    data, truth = instance(seed)
    saved = {}
    for scenario in LEVELS:
        t = time.perf_counter()
        record = run(seed, scenario)
        times["api_ms"].append(1000 * (time.perf_counter() - t))
        f = folder / f"{seed}-{scenario}.json"
        t = time.perf_counter()
        write(f, record)
        decoded = read(f)
        times["json_roundtrip_ms"].append(1000 * (time.perf_counter() - t))
        times["record_bytes"].append(f.stat().st_size)
        t = time.perf_counter()
        errors = audit(decoded)
        times["audit_ms"].append(1000 * (time.perf_counter() - t))
        require(not errors, (seed, scenario, errors))
        require(decoded["input_hash"] == digest(data, ordered=True), "wrong input data")
        saved[scenario] = decoded
    locked = saved["base"]["decisions"]
    require(locked == saved["shift"]["decisions"], "future changed decision")
    forecasts, external = extra(data, locked)
    all_rows = {**locked, **external}
    write(folder / f"{seed}-extra.json", dict(disclaimer=DISCLAIMER, decisions=external))
    all_rows.update(read(folder / f"{seed}-extra.json")["decisions"])
    entry = dict(seed=seed, input_hash=saved["base"]["input_hash"],
                 changes=planning_evidence(data, forecasts, locked),
                 decision_hashes={k: digest(v) for k, v in all_rows.items()})
    for scenario, level in SCENARIOS.items():
        requests = demand(data, deepcopy(truth)["rng"], level)
        cards = {}
        for method, rows in all_rows.items():
            if scenario in saved and method in METHODS:
                card = saved[scenario]["methods"][method]
            else:
                card = _score(data, truth, rows, level)
            independent = ledger(data, rows, requests)
            require(all(card[k] == v for k, v in independent.items()), (seed, scenario, method))
            require(card["violations"] == 0 and card["decision_hash"] == digest(rows),
                    "decision or feasibility mismatch")
            cards[method] = independent
        diag = diagnostics(data, forecasts, np.array(requests))
        entry[scenario] = dict(cards=cards, diagnostics=diag)
    return entry


def contrast(values):
    n = len(values)
    sd = st.stdev(values)
    m = st.mean(values)
    half = T_95_DF29 * sd / n**0.5
    require(n == 30, "critical value valid only for 30 pairs")
    return dict(n=n, mean=m, sd=sd, ci95=[m-half, m+half] if sd else None,
                median=st.median(values), p10=float(np.quantile(values, .1)),
                worst=min(values), best=max(values),
                wins=sum(v > 1e-8 for v in values), ties=sum(abs(v) <= 1e-8 for v in values),
                losses=sum(v < -1e-8 for v in values))


def averages(items):
    return {k: st.mean(x[k] for x in items) for k in items[0]}


def summarize(rows):
    summary = {}
    for scenario in SCENARIOS:
        cards = [entry[scenario]["cards"] for entry in rows]
        marginal = {m: averages([c[m] for c in cards]) for m in cards[0]}
        paired = {m: contrast([c["candidate"]["score"] - c[m]["score"] for c in cards])
                  for m in COMPARATORS}
        forecast = averages([entry[scenario]["diagnostics"] for entry in rows])
        a, b = marginal["reference"], marginal["candidate"]
        avoided = (a["shortage_bundles"] + a["terminal_shortfall_bundles"]
                   - b["shortage_bundles"] - b["terminal_shortfall_bundles"])
        incremental = b["holding_k"] + b["transport_k"] - a["holding_k"] - a["transport_k"]
        require(abs(12 * avoided - incremental - paired["reference"]["mean"]) < 1e-8,
                "incremental cost mismatch")
        summary[scenario] = dict(
            means=marginal, candidate_minus=paired, forecast=forecast,
            break_even_penalty_k=incremental / avoided if avoided > 0 else None,
            fill_wins=sum(c["candidate"]["fill_rate"] > c["reference"]["fill_rate"] for c in cards),
        )
    return summary


def peak_mib():
    info = PROCESS.memory_info()
    if hasattr(info, "peak_wset"):
        return info.peak_wset / 2**20
    import resource
    divisor = 2**20 if platform.system() == "Darwin" else 1024
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / divisor


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    started = time.perf_counter()
    cpu = time.process_time()
    folder = ROOT / ".cache" / "inventory" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    print(DISCLAIMER, folder.relative_to(ROOT), flush=True)
    freeze = fingerprints()
    manifest = dict(disclaimer=DISCLAIMER, unit=UNIT, phase="development", code=freeze,
                    config=CONFIG, scenarios=SCENARIOS, seeds=[SEEDS.start, SEEDS.stop - 1],
                    command="python -m studies.inventory.study", state="running")
    write(folder / "manifest.json", manifest, pretty=True)
    times = {k: [] for k in ["api_ms", "audit_ms", "json_roundtrip_ms", "record_bytes"]}
    rows = []
    with threadpool_limits(limits=1):
        pools = [p["num_threads"] for p in threadpool_info()]
        require(all(v == 1 for v in pools), "thread limit")
        for seed in SEEDS:
            rows.append(trial(folder, seed, times))
            require(peak_mib() < 1500, "memory envelope")
            if len(rows) % 10 == 0:
                print("checked", len(rows), flush=True)
    require(fingerprints() == freeze, "code changed during development")
    write(folder / "summary.json", dict(disclaimer=DISCLAIMER, unit=UNIT,
                                        changes=averages([r["changes"] for r in rows]),
                                        scenarios=summarize(rows)), pretty=True)
    # Store only hashes and scores publicly. All full JSON records stay local.
    pairs = [dict(seed=r["seed"], input_hash=r["input_hash"], decision_hashes=r["decision_hashes"],
                  scores={s: {k: v["score"] for k, v in r[s]["cards"].items()} for s in SCENARIOS})
             for r in rows]
    write(folder / "pairs.json", dict(disclaimer=DISCLAIMER, unit=UNIT, pairs=pairs), pretty=True)
    write(folder / "details.json", dict(disclaimer=DISCLAIMER, unit=UNIT, details=rows))
    manifest.update(
        state="SELF_CHECKED", api_records=len(times["api_ms"]), hard_violations=0,
        ledger_checks=len(rows)*len(SCENARIOS)*(len(COMPARATORS)+1),
        timing={k: dict(first=v[0], median=st.median(v), mean=st.mean(v), maximum=max(v))
                for k, v in times.items()},
        wall_s=time.perf_counter()-started, cpu_s=time.process_time()-cpu,
        peak_mib=peak_mib(), numeric_threads=pools, os=platform.system(),
        python=platform.python_version(), numpy=np.__version__,
        files={name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
               for name in ("summary.json", "pairs.json")},
    )
    write(folder / "manifest.json", manifest, pretty=True)
    print(manifest["state"], "peak MiB", manifest["peak_mib"], flush=True)


if __name__ == "__main__":
    main()
