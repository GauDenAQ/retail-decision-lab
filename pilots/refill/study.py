"""Reproduce the preregistered development experiment. No holdout inputs."""

import hashlib
import json
import math
import platform
import statistics as st
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter, process_time

import lab
import numpy as np
import psutil
import scipy
from threadpoolctl import threadpool_info

from . import api, engine, policy
from .audit import check_factor, draws, ledger, means
from .spec import DISCLAIMER, METHODS, SCENARIOS, STAGES, UNIT, digest, public

ROOT = Path(__file__).resolve().parents[2]
DEVELOPMENT = range(4401, 4431)
CASES = SCENARIOS + ("moderate",)
EPS = 1e-8


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"


def save(folder, name, obj, *, pretty=False):
    with (folder / name).open("x", encoding="utf-8", newline="\n") as f:
        if pretty:
            json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")
        else:
            f.write(encode(obj))


def fingerprints():
    files = list(Path(__file__).parent.glob("*.py")) + [Path(__file__).with_name("PROTOCOL.md")]
    files += [ROOT / p for p in (
        "pilots/CONTRACT.md", "lab.py", "requirements.lock", "projects/P13/model.py", "src/retail_lab/world.py",
        "src/retail_lab/__init__.py", "studies/inventory/spec.py", "studies/inventory/policy.py",
        "studies/inventory/forecast.py")]
    return {f.relative_to(ROOT).as_posix(): hashlib.sha256(
        f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in sorted(files)}


def require(ok, why):
    if not ok:
        raise ArithmeticError(why)


def percentile(values, p):
    x = sorted(values)
    j, frac = divmod((len(values)-1) * p, 1)
    i = int(j)
    return x[i] + frac * (x[min(i+1, len(x)-1)] - x[i])


def paired(diffs):
    require(len(diffs) == 30, "Wrong number of independent pairs")
    avg, sd = st.mean(diffs), st.stdev(diffs)
    radius = 2.045229642132703 * sd / math.sqrt(len(diffs))
    return dict(mean=avg, sd=sd, median=st.median(diffs), p10=percentile(diffs, .10),
                minimum=min(diffs), maximum=max(diffs),
                ci95=[avg-radius, avg+radius] if sd else None,
                wins=sum(x > EPS for x in diffs), ties=sum(abs(x) <= EPS for x in diffs),
                losses=sum(x < -EPS for x in diffs))


def diagnostic(data, demand):
    # Use the SAME original demand. These artificial supplies are never scored as schedules.
    actual = np.asarray(demand)[:, :4]
    mu = np.asarray(means(data["history"]))[:, :4]
    result = {}
    for label, a in (("uncapped", 1 + actual), ("two", np.full_like(actual, 2)),
                     ("zero", np.zeros_like(actual))):
        window = policy.Window(a, np.minimum(actual, a))
        values = {}
        for method in ("naive", "candidate"):
            value = policy.estimate(mu, window, censored=method == "candidate")
            require(check_factor(value, method, mu.tolist(), 4, [a.tolist(), window.served.tolist()]),
                    "Signal disagrees with independent likelihood check")
            values[method] = value
        result[label] = values
    return result


def extra(data, rng):
    pred, locked = policy.initial(data)
    binding = engine.commit(data, locked)
    record = engine.evaluate(data, pred, locked, engine.future(data, rng, 60))
    for k in METHODS:
        record["methods"][k]["initial_hash"] = binding[k]
    return record


def experiment(seed, folder, timings):
    pair = dict(seed=seed)
    fixed = prefix = None
    for name in CASES:
        data, rng = public(seed)
        begin = perf_counter()
        record = extra(data, rng) if name == "moderate" else api.run(seed, name)
        runtime = perf_counter()-begin
        filename = f"{seed}_{name}.json"
        if name == "moderate":
            record.update(seed=seed, scenario=name, disclaimer=DISCLAIMER,
                          input_hash=digest(data, ordered=True))
        save(folder, filename, record)
        raw = (folder / filename).read_bytes()
        r = json.loads(raw)
        if name != "moderate":
            begin = perf_counter()
            errors = api.audit(r)
            timings.append((runtime, perf_counter()-begin, len(raw)))
            require(not errors, (seed, name, errors))
        if name == "base":
            pair["input_hash"] = r["input_hash"]
            fixed = [r["decisions"][k] for k in ("baseline", "reference")]
        require(pair["input_hash"] == r["input_hash"], "Different initial observations")
        require(fixed == [r["decisions"][k] for k in ("baseline", "reference")],
                "Fixed calendars changed")
        for k in METHODS[2:]:
            require(r["updates"][k][0] == r["updates"]["reference"][0], "Different opening")
        if name == "shift":
            prefix = {k: r["updates"][k][:3] for k in METHODS}
        if name == "reversal":
            require(prefix == {k: r["updates"][k][:3] for k in METHODS},
                    "Reaction before shock was observable")
        data, rng = public(seed)
        demand = draws(data, rng, name)
        if name == "base":
            pair["diagnostic"] = diagnostic(data, demand)
        score, phases, factors = {}, {}, {}
        for k in METHODS:
            metrics, _, phase = ledger(data, r["decisions"][k], demand)
            source = "baseline" if k == "baseline" else "reference"
            metrics["initial_hash"] = digest(["P13/opening/v1", pair["input_hash"], k,
                                              source, r["decisions"][source]])
            require(metrics == r["methods"][k], (name, seed, k, "ledger disagreement"))
            score[k] = metrics["score"]
            phases[k] = phase
            factors[k] = [u["factor"] for u in r["updates"][k][1:]]
        pair[name] = dict(scores=score, phases=phases, factors=factors,
                          record_sha256=hashlib.sha256(raw).hexdigest())
    return pair


def cluster_effect(pair, comparator):
    # Each method may attain its worst score in a different scenario.
    candidate = [pair[s]["scores"]["candidate"] for s in SCENARIOS]
    control = [pair[s]["scores"][comparator] for s in SCENARIOS]
    return (st.mean(a - b for a, b in zip(candidate, control)),
            min(candidate) - min(control))


def summarize(pairs, folder):
    report = dict(disclaimer=DISCLAIMER, unit=UNIT, n_pairs=len(pairs),
                  dev=[DEVELOPMENT.start, DEVELOPMENT.stop-1], boundaries=list(STAGES))
    for case in CASES:
        rows = [p[case] for p in pairs]
        cards = [json.loads((folder / f"{p['seed']}_{case}.json").read_bytes())["methods"]
                 for p in pairs]
        deltas = {}
        for k in METHODS[:-1]:
            diffs = [row["scores"]["candidate"] - row["scores"][k] for row in rows]
            table = paired(diffs)
            table["min_seed"] = pairs[diffs.index(min(diffs))]["seed"]
            table["max_seed"] = pairs[diffs.index(max(diffs))]["seed"]
            table["phase_gain"] = [st.mean(row["phases"][k][i] - row["phases"]["candidate"][i]
                                           for row in rows) for i in range(4)]
            table["fill_rate_delta_pp"] = st.mean(
                100*(c["candidate"]["fill_rate"] - c[k]["fill_rate"]) for c in cards)
            deltas[k] = table
        averages = {}
        for k in METHODS:
            out = {field: st.mean(c[k][field] for c in cards)
                   for field, value in cards[0][k].items() if type(value) in (float, int)}
            out["phase_cost_k"] = [st.mean(row["phases"][k][i] for row in rows) for i in range(4)]
            out["multipliers"] = [st.mean(row["factors"][k][i] for row in rows) for i in range(3)]
            averages[k] = out
        report[case] = dict(mean_metrics=averages, candidate_minus=deltas)
    report["clusters"] = {}
    for key in METHODS[:-1]:
        avg, worst = zip(*(cluster_effect(pair, key) for pair in pairs))
        report["clusters"][key] = dict(mean_of_deltas=paired(avg), difference_of_minima=paired(worst))
    report["diagnostic"] = {}
    for label in ("uncapped", "two", "zero"):
        report["diagnostic"][label] = {}
        for k in ("naive", "candidate"):
            values = [p["diagnostic"][label][k] for p in pairs]
            clean = [p["diagnostic"]["uncapped"][k] for p in pairs]
            report["diagnostic"][label][k] = dict(
                mean=st.mean(values), below_08=sum(v < .8 for v in values),
                new_below_08=sum(a >= .8 > b for a, b in zip(clean, values)),
                mean_abs_change=st.mean(abs(a-b) for a, b in zip(clean, values)),
                minimum=min(values), maximum=max(values))
    return report


def main():
    start = datetime.now(timezone.utc)
    folder = ROOT / ".cache" / "refill" / start.strftime("%Y%m%dT%H%M%S_%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    source = fingerprints()
    threads = [pool["num_threads"] for pool in threadpool_info()]
    require(all(x == 1 for x in threads), "Only single-thread numerical libraries allowed")
    save(folder, "before.json", dict(disclaimer=DISCLAIMER, source=source))
    print(DISCLAIMER, folder.relative_to(ROOT), flush=True)
    begin, cpu = perf_counter(), process_time()
    timings, rows = [], []
    for seed in DEVELOPMENT:
        rows.append(experiment(seed, folder, timings))
        if len(rows) % 5 == 0:
            print(len(rows), "pairs audited", flush=True)
    require(source == fingerprints(), "Source drift during experiment")
    pairs = {"disclaimer": DISCLAIMER, "method_order": METHODS, "unit": UNIT, "pairs": rows}
    summary = summarize(rows, folder)
    save(folder, "pairs.json", pairs)
    save(folder, "summary.json", summary, pretty=True)
    rss = psutil.Process().memory_info()
    if hasattr(rss, "peak_wset"):
        peak = rss.peak_wset
    else:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if platform.system() != "Darwin":
            peak *= 1024
    times, checks, lengths = zip(*timings)
    stats = dict(api_calls=len(times), mean_s=st.mean(times), p95_s=percentile(times, .95),
                 max_s=max(times), audit_mean_s=st.mean(checks), max_record_bytes=max(lengths),
                 wall_s=perf_counter()-begin, cpu_s=process_time()-cpu, peak_rss_mib=peak/2**20)
    output = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
              for name in ["summary.json", "pairs.json"]}
    save(folder, "manifest.json", dict(disclaimer=DISCLAIMER, start_utc=start.isoformat(),
         python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
         threads=threads, source=source, output=output, stats=stats), pretty=True)
    print(encode(stats))


if __name__ == "__main__":
    main()
