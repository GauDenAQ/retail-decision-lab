"""Reconcile P13 evidence and stage an editable local PowerPoint in a new QA folder."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
            "VIPS_CONCURRENCY", "RAYON_NUM_THREADS", "UV_THREADPOOL_SIZE"):
    os.environ[var] = "1"

M = "p180-w75-c1-s1"
B = "p180-w75-c0-s0"
C = "p180-w75-c1-s0"
S = "p180-w75-c0-s1"
J = "joint-180-150"
SCENES = ["base", "reversal", "shift"]
A = "research/contingent_refill/"
Q = "quality/contingent_review/"
E = "research/early_service/"
F = "quality/early_review/"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(name):
    return json.loads((ROOT/name).read_bytes())


def rows(name):
    with (ROOT/name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def evidence():
    for name, pin in read(HERE/"manifest.json")["sha256_lf"].items():
        raw = (ROOT/name).read_bytes()
        if not name.endswith(".gz"):
            raw = raw.replace(b"\r\n", b"\n")
        check(hashlib.sha256(raw).hexdigest() == pin, name)
    from quality.contingent_review.case import explain
    case = explain()
    s, d, f = read(A+"summary.json"), read(A+"diagnostics.json"), read(Q+"findings.json")
    old, review = read(E+"summary.json"), read(F+"findings.json")
    check(all(x["notice"] == NOTICE for x in (case, s, d, f, old, review)), "notice")
    check(s["source_sha256"] == d["source_sha256"] == f["archive_sha256"], "wrong archive")
    check(s["phase"] == "development" and s["primary"] == f["method"] == M and f["comparator"] == B, "scope")
    daily = rows(Q+"days.csv")
    raw = rows(A+"observations.csv")
    check(len(raw) == f["schedules"] == 32*23*3 and len(daily) == 42, "panel size")
    check(all(r["notice"] == NOTICE for r in raw+daily), "rows")
    summary = s["all32"]
    check(len(summary["ranking"]) == f["methods"] == 23 and summary["ranking"][2] == M, "ranking")
    check([m for m in summary["ranking"] if min(
        summary["scenes"][t]["scores"][m]["attained"] for t in SCENES) >= 29]
        == f["at_least_29_everywhere"] == [], "gate")
    panel = {}
    for scene in SCENES:
        prev = review["across_periods"][scene]
        info = f["panel_totals"][scene]
        agg = {}
        for method, block in summary["scenes"][scene]["scores"].items():
            x = [r for r in raw if r["method"] == method and r["scene"] == scene]
            check([int(r["position"]) for r in x] == list(range(1,33)), method)
            for r in x:
                lost = int(r["demand_bundles"]) - int(r["served_bundles"])
                check(int(r["trips"]) <= 604 and lost == int(r["shortage_bundles"]), "quantity")
                check(int(r["operating_k"]) == 25*int(r["trips"]) + int(r["holding_k"]) +
                      lost*12 + int(r["revision_k"]), "cost identity")
                check((50*lost <= int(r["demand_bundles"])) == (r["met"] == "True"), "threshold")
            passed = [r for r in x if r["met"] == "True"]
            check(len(passed) == block["attained"], method)
            for key in ("operating_k","full_k","transport_k","shortage_cost_k","holding_k",
                        "shortage_bundles","trips","revision_k"):
                check(sum(int(r[key]) for r in x)/32 == block["metrics"][key], key)
            if method in prev:
                first = old["all32"]["scenarios"][scene]["means"][method]
                check(len(passed) == first["successes"] == prev[method]["achieved"], "prior counts")
                check(first["operating_k"] == prev[method]["cost_mean_k"] == block["metrics"]["operating_k"], "prior costs")
            if method == M:
                check(sum(int(r["below90"])>0 for r in passed) == info["pass_with_weak_machines"], "local")
                check(sum(int(r["machines_short3"])>0 for r in passed) == info["pass_with_repeated_shortages"], "duration")
            agg[method] = dict(n=len(passed), cost=block["metrics"]["operating_k"],
                               lost=block["metrics"]["shortage_bundles"],
                               rest=sum(int(r["position"])>4 for r in passed))
            check(agg[method]["rest"] == s["rest28"]["scenes"][scene]["scores"][method]["attained"], "rest")
        days = [r for r in daily if r["scene"] == scene]
        check([int(r["day"]) for r in days] == list(range(14)), "timeline")
        for r in days:
            check((r["new"],r["comparator"],r["n"]) == (M,B,"32"), "pair")
            check(25*int(r["visits"])+int(r["closing"])+12*int(r["lost"])+int(r["revision_k"])
                  == int(r["operating_k"]), "daily delta")
        sums = {k:sum(int(r[k]) for r in days) for k in
                ("visits","closing","lost","transport_k","holding_k","shortage_k","revision_k","operating_k","full_k")}
        check(sums["operating_k"] == info["cost_delta_k"] == 32*(agg[M]["cost"]-agg[B]["cost"]), "cost delta")
        check(sums["lost"] == info["lost_bundles_delta"] == 32*(agg[M]["lost"]-agg[B]["lost"]), "lost delta")
        check(sums["full_k"] == info["terminal_adjusted_delta_k"], "terminal delta")
        check((agg[M]["n"],agg[B]["n"]) == (info["passed"],info["prior_passed"]), "pair")
        panel[scene] = dict(scores=agg, totals=sums, info=info)
    diag = [x["observations"]["reversal"][M] for x in d["records"]]
    check([x["position"] for x in d["records"]] == list(range(1,33)), "positions")
    possible = [sum(x["minimum_lost"][i] <= x["required_loss_at_most"] for x in diag) for i in range(5)]
    check(possible == d["counts"]["reversal"][M]["remaining_possible"] == [32,31,31,31,23], "upper bound")
    check(sum(x["minimum_lost"][3] <= x["required_loss_at_most"] < x["minimum_lost"][4] for x in diag) == 8, "8/9")
    check(diag[22]["minimum_lost"][1] == 327 and diag[22]["required_loss_at_most"] == 268 and
          diag[22]["least_total_visits"][:2] == [578,617] and diag[22]["minimum_lost"][4] == 684, "period 23")
    check(diag[4]["minimum_lost"][3:] == [106,348] and diag[4]["required_loss_at_most"] == 234, "period 5")
    check((case["machine"], case["served"],case["requested"]) == (65,57,77), "machine")
    check((case["network"]["served_bundles"],case["network"]["demand_bundles"]) == (11453,11683), "network")
    check(case["history"][0]["opening"] == 28 and sum(x["loaded"] for x in case["history"]) == 29, "flow")
    check([x["day"] for x in case["decisions"]] == [0,4,7,10], "timing")
    return dict(case=case, panel=panel, possible=possible, disclosure=NOTICE)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("revision", nargs="?", default="review01")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    check(re.fullmatch(r"[a-z0-9_-]{1,24}", args.revision), "revision")
    data = evidence()
    print(NOTICE, flush=True)
    print("P13 OK", data["case"]["fill"], data["possible"], flush=True)
    if args.check:
        return
    cache = ROOT/".cache"/"refill200"
    out = cache/args.revision
    out.mkdir(exist_ok=False, parents=True)
    (out/"recomputed.json").write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding="utf8")
    subprocess.run([os.environ["RUNTIME_NODE"],str(HERE/"build.mjs"),args.revision],
                   cwd=ROOT,env=dict(os.environ,TMP_DIR=str(cache)),check=True)


if __name__ == "__main__":
    main()
