"""Verify compact evidence, exact exception and reproducibility counters. No optimizer."""

import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import lab
from retail_lab import DISCLAIMER
from studies.coordination.audit import fingerprint
from .audit import audit
from .oracle import prove
from .study import EXCEPTION, source_hashes, summary

HERE = Path(__file__).resolve().parent
CODE = HERE
EPS = 1e-7


def require(test, why):
    if not test:
        raise ValueError(why)


def digest(payload):
    return hashlib.sha256(payload.replace(b"\r\n", b"\n")).hexdigest()


def check_version(meta, report_bytes, sensitivity_bytes):
    lock = json.loads((CODE / "review_lock.json").read_bytes())
    source = source_hashes()
    key = "research/coordination_limits/audit.py"
    # The measured source manifest remains unchanged. Verify its archived
    # auditor and separately bind the revision actually imported for review.
    live = source[key]
    source[key] = digest((CODE / "measurement_audit.py.txt").read_bytes())
    require(source == meta["source"], "measurement source changed")
    require(lock.get("sensitivity.json") == digest(sensitivity_bytes), "sensitivity.json digest")
    require(lock == {"version": "RDL-64", "disclaimer": DISCLAIMER,
                     "development/report.json": digest(report_bytes),
                     "sensitivity.json": digest(sensitivity_bytes),
                     "audit.py": live, **{path: digest((CODE / path).read_bytes())
                     for path in ("verify.py", "cutoffs.py", "oracle.py", "SENSITIVITY.md")}},
            "review version")


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def check_sensitivity(extra, primary):
    require(type(extra) is dict and set(extra) == {"disclaimer", "scenario", "rows"}
            and extra["disclaimer"] == DISCLAIMER and extra["scenario"] == "base"
            and type(extra["rows"]) is list, "sensitivity schema")
    grid = [(x, None) for x in (.25, 1., 4., 5.)] + [
        (5., p) for p in ([1,1], [4,16], [16,128], [16,512])]
    sequence = [(s,t,x,p) for s,count in [(3706,2),(3718,2),(EXCEPTION,3)]
                for t in range(count) for x,p in (grid[::-1] if t % 2 else grid)]
    fields = set("seed rep seconds input_hash method caps cutoff_s decision_hash offers_hash "
                 "reason upper forecast score violations".split())
    require(len(extra["rows"]) == len(sequence), "cutoff grid")
    anchors = {}
    offers, decisions = {}, {}

    def identify(seed, row):
        pair = row["forecast"], row["score"]
        key = row["offers_hash"]
        require(decisions.setdefault((seed, row["decision_hash"]), key) == key,
                "decision identity")
        previous = offers.setdefault((seed, key), pair)
        require(all(abs(x-y) <= EPS for x,y in zip(previous, pair, strict=True)),
                "inconsistent offer settlement")

    for v in primary:
        if v["scenario"] == "base":
            anchors[v["seed"],v["rep"]] = v
            for method in ("original", "candidate"):
                identify(v["seed"], v[method])

    for r, (seed, rep, cutoff, caps) in zip(extra["rows"], sequence, strict=True):
        require(type(r) is dict and set(r) == fields, "sensitivity fields")
        require(all(type(r[k]) is int for k in ("seed","rep","violations"))
                and all(number(r[k]) for k in ("cutoff_s","seconds","upper","forecast","score"))
                and r["seconds"] > 0 and r["violations"] == 0, "sensitivity numbers")
        require(all(type(r[k]) is str and re.fullmatch("[a-f0-9]{64}", r[k])
                    for k in ("input_hash","decision_hash","offers_hash")), "sensitivity hash")
        require((r["seed"],r["rep"],r["cutoff_s"],r["caps"]) == (seed,rep,cutoff,caps)
                and (caps is None or (type(r["caps"]) is list and
                     all(type(x) is int for x in r["caps"]))), "cutoff order or limits")
        method, stop = ("original","limit") if caps is None else ("candidate","node_limit")
        require(r["method"] == method and r["reason"] in ("solved",stop), "method or reason")
        anchor = anchors[seed,rep]
        best = anchor["original"]["forecast"]
        require(anchor["original"]["status"] == "solved" and r["input_hash"] == anchor["input_hash"],
                "sensitivity anchor")
        require(anchor["reference_forecast"] - EPS <= r["forecast"] <= best + EPS
                and best <= r["upper"] + EPS, "sensitivity forecast")
        require(r["reason"] != "solved" or abs(best-r["forecast"]) <= EPS, "dominated solved")
        # Demand <= 2 and actual payout <= total commitments <= 1650.
        require(-1650-EPS <= r["score"] <= 2*(r["forecast"]+1650)+EPS, "score interval")
        identify(seed, r)
    return len(sequence)


def verify():
    folder = HERE / "development"
    report_bytes = (folder / "report.json").read_bytes()
    sensitivity_bytes = (HERE / "sensitivity.json").read_bytes()
    report = json.loads(report_bytes)
    meta = json.loads((folder / "setup.json").read_bytes())
    require(report["disclaimer"] == meta["disclaimer"] == DISCLAIMER, "disclaimer")
    check_version(meta, report_bytes, sensitivity_bytes)
    require(set(report["hashes"]) == {"exception.json.gz", "pairs.jsonl", "setup.json"}, "files")
    for name, key in report["hashes"].items():
        payload = (folder / name).read_bytes()
        if name != "exception.json.gz":
            payload = payload.replace(b"\r\n", b"\n")
        require(hashlib.sha256(payload).hexdigest() == key, name)
    rows = [json.loads(v) for v in (folder / "pairs.jsonl").read_bytes().splitlines()]
    actual = [(r["seed"], r["scenario"], r["rep"]) for r in rows]
    expected = [(i, k, t) for i in range(3701,3731) for k in ("base","shift") for t in range(2)]
    expected.extend((EXCEPTION, "base", t) for t in range(3))
    require(actual == expected, "pair coverage or order")
    stable = True
    for case in ("base", "shift", "exception"):
        subset = [v for v in rows if ("exception" if v["seed"] == EXCEPTION else v["scenario"]) == case]
        require(summary(subset) == report[case], "report statistics")
        for seed in set(v["seed"] for v in subset):
            group = [v for v in subset if v["seed"] == seed]
            require(len({r["input_hash"] for r in group}) == 1, "input drift")
            stable &= len({(r["reference_hash"],r["candidate"]["decision_hash"],
                            r["candidate"]["status"]) for r in group}) == 1
            stable &= all(r["candidate"]["status"] != "safety_stop" for r in group)
        for r in subset:
            best = max(r[name]["forecast"] for name in ("original", "candidate"))
            for label, stop in (("original", "limit"), ("candidate", "node_limit")):
                v = r[label]
                require(v["status"] in ("solved",stop) and v["violations"] == 0
                        and v["seconds"] > 0 and best <= v["ceiling"] + 1e-6
                        and v["forecast"] + EPS >= r["reference_forecast"]
                        and (v["status"] != "solved" or best <= v["forecast"] + 1e-6),
                        "status, feasibility or upper bound")
    require(stable == report["stable"], "stability label")
    raw = json.loads(gzip.decompress((folder/"exception.json.gz").read_bytes()))
    require(fingerprint(raw) == rows[-3]["record_hash"], "exception identity")
    require(not audit(raw, expected_input=rows[-3]["input_hash"]), "exception audit")
    certificate = prove(raw)
    saved = json.loads((HERE/"certificate.json").read_bytes())
    require(saved == certificate, "exception enumeration")
    total = check_sensitivity(json.loads(sensitivity_bytes), rows)
    return {"disclaimer": DISCLAIMER, "primary":len(rows), "sensitivity": total,
            "enumerated": certificate["visited"], "stable":stable}


def main():
    try:
        result = verify()
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["stable"] else 2
    except (OSError, KeyError, TypeError, ArithmeticError, RuntimeError, ValueError) as exc:
        print(DISCLAIMER, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

