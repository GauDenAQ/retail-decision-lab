"""Validate both 2.1 score sources and reconstruct the paired estimates."""

import csv
from hashlib import sha256
from io import StringIO
import math
from statistics import fmean, median, stdev

from layout import DISCLAIMER, ROOT, read, require

LOCK = {
    "adaptive/summary.json": "20400443b1e3b2fb456a647449a868ca4a4e0dd83f2a7e2cf5e4fcff2ab42b9b",
    "adaptive/observations.csv": "005b50e456dbaa75ed14d23b07611a8075ad1afdb71295f1d725dd3018356441",
    "quality/crosscheck/verified.json": "cd9c4fe99272d6ad68bbb67f212937d39908f8d55aad7b8dacb850723e49351a",
    "pilots/round1/diagnostic.json": "fbc6d0852a515b628e444cb1c85aa19c8ffcdfad265e946f2736a8212a5dcbb1",
    "pilots/pricing/by_seed.csv": "e729fd48a56c5d4cc87abb1ac5e2fc0d370764e7814f1ec882b023e8116a07a1",
    "research/menu_option/summary.json": "9e9eedcb71b79bc138b553f17325e057f726edbf248108a422c37547c75f5267",
    "research/menu_option/sensitivity.csv": "ff6220f0fd4c1b1ff283b7b57389220fa18bd15cc00faf12487b7afbb9d40385",
    "pilots/round1/pilot-plan.json": "60894db97b22a923e66f3b77a5d16826fe4d0e2e1864ce263c9b6085e4d15274",
}
KEYS = dict(pricing="P02", deposits="P03", reserves="P04", shifts="P09", refill="P13")
SCENES = ("base", "shift", "reversal")
QA = read("quality/crosscheck/verified.json")
STUDIES = QA["studies"]
DEMO = read("research/menu_option/summary.json")["split"]
FAIL = read("pilots/round1/failure.json")
TRIALS = read("pilots/round1/diagnostic.json")["trials"]


def raw(path):
    return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")


def observations(path):
    return list(csv.DictReader(StringIO(raw(path).decode("utf-8-sig"))))


DEV = next(r for r in observations("pilots/pricing/by_seed.csv")
           if r["seed"] == "4601" and r["scenario"] == "shift")
NOISY = next(r for r in observations("research/menu_option/sensitivity.csv")
             if r["setting"] == "unknown15" and r["scene"] == "equal")


def close(x, y):
    require(type(x) in (int, float) and type(y) in (int, float) and math.isfinite(x)
            and math.isfinite(y) and math.isclose(x, y, abs_tol=1e-7, rel_tol=2e-11), (x, y))


def compare(a, b):
    if isinstance(a, dict):
        for k, v in a.items():
            compare(v, b[k])
    elif isinstance(a, list):
        for x, y in zip(a, b, strict=True):
            compare(x, y)
    elif type(a) in (int, float):
        close(a, b)
    else:
        require(a == b, (a, b))


def stats(values):
    require(len(values) == 100, "Cluster count")
    seq = sorted(values)
    mu, sd = fmean(seq), stdev(seq)
    margin = 1.9842169515086827 * sd/10
    w = sum(x > 1e-8 for x in seq)
    l = sum(x < -1e-8 for x in seq)
    return dict(n=100, mean=mu, median=median(seq), sd=sd, min=seq[0], max=seq[-1],
                p10=.1*seq[9] + .9*seq[10], wins=w, ties=100-w-l, losses=l,
                ci95=[mu-margin, mu+margin] if sd else None)


def verify():
    for path, h in LOCK.items():
        require(sha256(raw(path)).hexdigest() == h, "Review evidence before updating " + path)
    summary = read("adaptive/summary.json")
    current = read("adaptive/pilot-plan.json")
    old = read("pilots/round1/pilot-plan.json")
    require(QA["complete"] is True and QA["disclaimer"] == summary["disclaimer"] == DISCLAIMER,
            "Incomplete check or missing disclaimer")
    require(QA["clusters"] == 500 and QA["records"] == 1500 and QA["scores"] == summary["rows"]
            == 8700 and set(summary["studies"]) == set(KEYS) == set(current) == set(STUDIES),
            "Coverage")
    require(summary["observations_sha256"] == sha256(raw("adaptive/observations.csv")).hexdigest(),
            "Score file digest")
    require(QA["plan_sha256"] == sha256(raw("adaptive/pilot-plan.json")).hexdigest(), "Plan")
    require(len({s for batch in current.values() for s in batch}) == 500, "Duplicate seeds")
    require(not set(current["deposits"]).intersection(s for batch in old.values() for s in batch)
            and all(current[k] == old[k] for k in KEYS if k != "deposits"), "Replacement cohort")
    require(FAIL["checked"] == 62*3 and FAIL["reused"] == 0 and FAIL["state"] == "STOPPED"
            and old["deposits"][62] == FAIL["seed"], "P03 stopping point")
    rejected = QA["excluded_initial_deposits"]
    require(rejected["rejected"] and rejected["difference"] > 0, "P03 challenger")
    close(rejected["reference"], TRIALS[0]["evaluated_objective"])
    table = observations("adaptive/observations.csv")
    require(len(table) == 8700, "Expected 8,700 score rows")
    scores, receipts = {}, {}
    for line in table:
        k, i, c = line["study"], int(line["seed"]), line["scenario"]
        m = line["method"]
        require(i in current[k] and c in SCENES and line["violations"] == "0"
                and m in STUDIES[k]["scenarios"][c]["means"], "Unexpected score")
        signature = line["sha256"]
        require(receipts.setdefault((k, i, c), signature) == signature
                and len(signature) == 64 and (k, i, c, m) not in scores, "Record identity")
        scores[k, i, c, m] = float(line["score"])
    require(len(receipts) == 1500, "Case count")

    correction = []
    for name, study in STUDIES.items():
        public = summary["studies"][name]
        require(study["clusters"] == 100 and study["records"] == 300, name)
        compare({k: study[k] for k in ("source", "unit", "n", "primary", "worst", "holm_p")},
                public)
        require(study["max_abs_score_error"] < 1e-7, "Independent score mismatch")
        diff, worst = [], []
        for i in current[name]:
            new, old = ([scores[name, i, c, m] for c in SCENES] for m in ("candidate", "reference"))
            diff.append(fmean(x-y for x, y in zip(new, old)))
            worst.append(min(new) - min(old))
        compare(stats(diff), public["primary"])
        compare(stats(worst), public["worst"])
        p = t_probability(fmean(diff)*10/stdev(diff))
        for source in (study, public):
            require(math.isclose(source["primary"]["p_two_sided"], p, rel_tol=1e-8), "Raw p")
        correction.append((p, name))
        for c in SCENES:
            orig = study["scenarios"][c]
            pub = public["scenarios"][c]
            compare(orig["paired"], pub["paired"])
            compare(orig["means"], pub["means"])
            for method, values in orig["indicators"].items():
                results = [scores[name, i, c, method] for i in current[name]]
                close(fmean(results), orig["means"][method])
                obs = pub["indicators"][method]
                require(sum(x < 0 for x in results) == obs["negative_scores"] ==
                        orig["negative_scores"][method], "Negative scores")
                compare(values, obs["mean"])
                if method != "candidate":
                    differences = [scores[name, i, c, "candidate"] - scores[name, i, c, method]
                                   for i in current[name]]
                    compare(stats(differences), pub["paired"][method])
    high = 0.
    for i, (p, k) in enumerate(sorted(correction)):
        high = max(high, min(1., (5-i)*p))
        for src in (STUDIES, summary["studies"]):
            require(math.isclose(high, src[k]["holm_p"], rel_tol=1e-8), "Holm correction")
    require(QA["max_abs_score_error"] < 1e-7 and QA["software"] == summary["versions"],
            "Cross-check version or accuracy")
    close(float(DEV["candidate"])-float(DEV["reference"]), float(DEV["delta"]))
    return len(table)


def t_probability(t):
    """Two-sided Student t with 99 df. Positive-term beta series at the observed points."""
    x, a = 99/(99+t*t), 49.5
    require(0 < x < .99, "Check series convergence for new data")
    term = 1/a
    total = term
    for j in range(1, 10001):
        term *= x * (j-.5)/j * (a+j-1)/(a+j)
        total += term
        if term < 1e-16*total:
            return total * math.exp(a*math.log(x) - math.lgamma(a) - math.lgamma(.5)
                                    + math.lgamma(a+.5))
    raise ArithmeticError("p-value series not converged")
