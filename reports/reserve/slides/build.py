"""Verify P04 aggregate evidence and stage a native PowerPoint. No solver or trial execution."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
from statistics import fmean, stdev
import subprocess

for env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
            "VIPS_CONCURRENCY", "RAYON_NUM_THREADS", "UV_THREADPOOL_SIZE"):
    os.environ[env] = "1"

from scipy.stats import beta, binom, t

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = HERE.parent / "evidence"
TRIAL = ROOT / "research" / "reserve_trial"
SUMMARY = "8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f"
SCORES = "0c6ffc988470507cb1d8f599c0c6a903d2b2c750b67d17ad79d5714915fb05af"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ARMS = ("scalar", "conditional")
WORLDS = ("base", "shift", "reversal")


def require(ok, name):
    if not ok:
        raise ValueError(name)


def same(a, b):
    require(math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-8), (a, b))


def checked(path, target):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == target, path.name)
    return raw


def read():
    summary = json.loads(checked(EVIDENCE / "summary.json", SUMMARY))
    require(summary["disclaimer"] == NOTICE, "notice")
    manifest = summary["manifest"]
    require(json.loads((EVIDENCE / "manifest.json").read_bytes()) == manifest, "manifest")
    require(manifest["n"] == 1000 and manifest["mode"] == "trial", "trial only")
    locked = json.loads(checked(TRIAL / "FREEZE.json", manifest["lock_sha256"]))
    checked(TRIAL / "PROTOCOL.md", "6bb68e1b1aeb588a846377da14d26659ad51cea08ad39bab9687a37ead05b456")
    require(locked["runtime"] == manifest["runtime"] and locked["plan_sha256"] == manifest["plan_sha256"], "freeze")
    plan = json.loads(checked(EVIDENCE / "reserve-plan.json", manifest["plan_sha256"]))
    require(len(set(plan)) == len(plan) == 1000 and all(type(x) is int and 10**8 <= x < 2100000000 for x in plan), "plan")
    batches = [json.loads(x) for x in (EVIDENCE / "reserve-execution.jsonl").read_bytes().splitlines()]
    require(len(batches) == 40 and all(b["before"] == 25*i and b["committed"] == 25*(i+1)
            and b["complete"] == (i == 39) for i, b in enumerate(batches)), "batch order")
    require(batches[-1]["tail_sha256"] == summary["tail_sha256"] and batches[-1]["summary_sha256"] == SUMMARY, "tail")

    by = {key: [] for key in summary["methods"]}
    reader = csv.DictReader(io.StringIO(checked(EVIDENCE / "scores.csv", SCORES).decode("utf8")))
    for row in reader:
        records = by[row.pop("method")]
        require(row.pop("disclaimer") == NOTICE, "CSV notice")
        require(int(row.pop("index")) == len(records)+1 and int(row.pop("seed")) == plan[len(records)], "row order")
        x = {k: float(v) for k, v in row.items()}
        require(all(map(math.isfinite, x.values())), "non-finite")
        require(x["event"] in (0, 1) and x["fallback"] in (0, 1), "flags")
        require(x["plan_capital_k"] <= 165000+1e-7 and x["plan_el_k"] <= 15000+1e-7
                and 0 <= x["reviews_count"] <= 60, "limits available in CSV")
        same(x["fee_k"], .02*(165000-x["plan_capital_k"]))
        for world in WORLDS:
            same(x[world], x[world+"_net_k"] - x["fee_k"] - x[world+"_shortfall_k"])
        same(x["score"], fmean(x[w] for w in WORLDS))
        same(x["score"], x["avg_net_k"]-x["fee_k"]-x["avg_shortfall_k"])
        records.append(x)
    require(len(by) == 15 and all(len(rows) == 1000 for rows in by.values()), "matrix")
    for key, rows in by.items():
        for name, value in summary["methods"][key].items():
            same(fmean(r[name] for r in rows), value)
    pairs = list(zip(*(by[k] for k in ARMS)))
    for name, values in summary["paired"].items():
        differences = [(a["avg_shortfall_k"]-b["avg_shortfall_k"]) if name == "avoided_shortfall_k"
                       else (b[name]-a[name]) for a, b in pairs]
        same(fmean(differences), values["mean"])
        same(stdev(differences)/math.sqrt(1000), values["se"])
    delta = [fmean(b[k]-a[k] for k in WORLDS) for a, b in pairs]
    mu = fmean(delta)
    se = stdev(delta) / math.sqrt(1000)
    sorted_delta = sorted(delta)
    removed = sorted(range(1000), key=lambda i: -abs(delta[i]))[:10]
    primary = summary["primary"]
    require([i+1 for i in removed] == primary["removed_positions"], "extremes")
    for key, observed in dict(mean=mu, sd=stdev(delta), se=se,
                             median=fmean(sorted_delta[499:501]), p10=.1*sorted_delta[99]+.9*sorted_delta[100],
                             wins=sum(x > 1e-8 for x in delta), losses=sum(x < -1e-8 for x in delta),
                             ties=sum(abs(x) <= 1e-8 for x in delta),
                             trimmed_mean=fmean(x for i,x in enumerate(delta) if i not in removed)).items():
        same(primary[key], observed)
    gates = summary["gates"]
    for key in ARMS:
        record = gates["risk"]["arms"][key]
        count = int(sum(x["event"] for x in by[key]))
        require(count == record["events"] and count <= 38, "risk")
        same(record["p"], float(binom.cdf(count, 1000, .05)))
        same(record["upper95"], float(beta.ppf(.95, count+1, 1000-count)))
        same(sum(x["fallback"] for x in by[key]), summary["fallback_counts"][key])
    for n, threshold, budget in ((1024,37,.025),(1000,38,.05)):
        require(binom.cdf(threshold,n,.05) <= budget < binom.cdf(threshold+1,n,.05), "cutoff")
    lower = mu - t.ppf(.95,999)*se
    require(se > 0 and lower > 0 and gates["passed"], "economic")
    same(gates["economic"]["lower95"], lower)
    require(math.isclose(gates["economic"]["p"], t.sf(mu/se,999), rel_tol=1e-10, abs_tol=0), "t")
    finite = json.loads(checked(ROOT/"quality/reserve_finite/evidence.json",
                        "7bdd78482e3c88bb25990b23a5a967b3ade9666619695819ac547dbc1a957f07"))
    require([(r["hypothetical_count"], r["finite_hypergeometric"]["at_most_alpha"]) for r in finite["examples"]]
            == [(38,True),(39,False)], "finite control")
    portable = json.loads(checked(ROOT/"quality/reserve_portability/observed.json",
                          "5904c6805cf2f32ca22946a75f0e42fefc517128b24f621ca8db49df20fd0d5f"))
    testing = {}
    for system, job in portable["jobs"].items():
        records = job["records"]
        require([r["seed"] for r in records] == list(range(4201,4211)), "dry set")
        testing[system] = [sum(r["fixed_max_k"]<=1e-8 for r in records),
                           sum(r["solver_match"] for r in records),
                           sum(not r["detail"]["selected"] for r in records),
                           sum(not r["detail"]["events"] for r in records)]
    ubuntu = portable["jobs"]["Ubuntu"]["records"][8]["detail"]
    require(ubuntu["selected"] == ["conditional"] and "36 vs 37" in ubuntu["first_mismatch"], "dry 4209")
    for code in ("52081182508", "52081801232", "Haswell"):
        require(code in (ROOT/"quality/reserve_portability/README.md").read_text(encoding="utf8"), code)
    cases = {}
    for i in [19,757,934]:
        a,b = pairs[i-1]
        cases[str(i)] = dict(delta=delta[i-1], events=[int(a["event"]),int(b["event"])],
                             tail=[a["aux_es95_k"],b["aux_es95_k"]], fallback=int(b["fallback"]),
                             union=b["aux_union"])
    require(cases["757"]["delta"] == min(delta), "worst case")
    only = [sum(a["event"] == 1 and b["event"] == 0 for a,b in pairs),
            sum(a["event"] == 0 and b["event"] == 1 for a,b in pairs)]
    high = [sum(r["aux_union"] > .05 for r in by[k]) for k in ARMS]
    return dict(summary=summary, cases=cases, only=only, high=high, dry=testing,
                max_change=ubuntu["max_score_diff_k"], finite=finite["examples"],
                captured=[batches[i]["captured"] for i in [0,-1]])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("revision", nargs="?", default="review01")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    require(re.fullmatch(r"[a-z0-9_-]{1,24}", args.revision), "revision")
    data = read()
    print(NOTICE, flush=True)
    print(json.dumps({k:v for k,v in data.items() if k not in ("summary","finite")}), flush=True)
    if args.check:
        return
    cache = HERE / ".cache" / "qa184"
    out = cache / args.revision
    out.mkdir(exist_ok=False, parents=True)
    (out/"recomputed.json").write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf8")
    env = dict(os.environ, TMP_DIR=str(cache))
    subprocess.run([env["RUNTIME_NODE"], str(HERE/"build.mjs"), args.revision], env=env, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
