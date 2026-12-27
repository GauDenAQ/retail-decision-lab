"""Fail-closed replay of the sealed P02 development edition. Never writes evidence."""
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
import math
from statistics import fmean
import sys

import numpy as np

from . import CASES, METHODS, NOTICE, PROTOCOL_LF, SCENES, TEST, TRAIN, audit, witness
from .audit import HERE, LEGACY, require
from .sources import hashes

# Independent pins for this edition only. New experiments need a new review.
PINS = {
    "sources.json": "709b11e958b8d05a0e2a4c594d578412850653c8e68fb7d918191d725a24f2cd",
    "decisions.json": "4b2b304ead5c4dc10f3394edcab2a68a045207230117748124ababbc4106278c",
    "scores.csv": "9469c796a32ee085f19958d970c4379d9581de63b6d4a94c231ee312d69bd2ad",
    "summary.json": "ef123669afc57f9c2c020b32a108cd3166e330fc474a7342a2306245383e6c32",
    "witnesses.json": "d007c23be9e17551ac528db25a4c55bbda62fb1165d8494c8bd9c432e2a333c6",
}
METRICS = ("score", "opened", "loss", "fee", "ceiling", "gap")
FIELDS = ("q", "p", *METRICS)
PROBABILITIES = ("q", "p", "opened", "loss")


def number(token):
    """A number in the sealed writer's format must round-trip, including at 0 and 1."""
    try:
        exact = Decimal(token)
        value = float(exact)
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError("Invalid number") from exc
    require(math.isfinite(value) and Decimal(repr(value)) == exact,
            "Non-finite or lossy number")
    return value


def document(text):
    return json.loads(text, object_pairs_hook=audit.unique, parse_float=number,
                      parse_constant=number)


def bounded(x, field, lo=0, hi=1):
    require(type(x) in (int, float) and lo <= x <= hi and math.isfinite(x),
            f"Out of domain {field}")


def metrics(data, method, expected_fee):
    for key in METRICS:
        if key in PROBABILITIES:
            bounded(data[key], key)
        elif key == "fee":
            bounded(data[key], key, 0, 1120)
            require(data[key] == expected_fee, "Wrong trial fee")
        else:
            bounded(data[key], key, -math.inf if key == "score" else 0, math.inf)
    require(data["score"] <= data["ceiling"], "Score above ceiling")
    if method == "none":
        require(all(data[k] == 0 for k in ("score", "opened", "loss", "fee"))
                and data["gap"] == data["ceiling"], "Nonzero no-launch baseline")


def trial_fee(name, rules):
    """One share is exactly one. A second share is the writer's binary64 complement."""
    require(name in METHODS and len(rules) == 1 + int(name == "robust"), "Plan count")
    for part in rules:
        bounded(part["share"], "share")
    w = rules[0]["share"]
    if name == "robust":
        require(rules[1]["share"] == 1. - w, "Lottery complement")
    else:
        require(w == 1., "Single-plan share")
    parts = audit.expand(rules, name)
    prices = []
    for _, actions in parts:
        n = sum(actions.shape) - 2
        prices.append(400 + 5*n if n else 0)
    if len(set(prices)) == 1:
        return prices[0]
    return round(w*prices[0] + (1.-w)*prices[1], 11)


def certificate(record):
    proof = record["proof"]
    for key in ("lower", "upper"):
        bounded(proof[key], key, 0, math.inf)
    for x in proof["ceilings"]:
        bounded(x, "ceiling", 0, math.inf)
    for row in proof["risks"]:
        for x in row:
            bounded(x, "risk", 0, math.inf)
    a, b = proof["weights"]
    for x in (a, b):
        bounded(x, "bracket")
    # These are two support points for a bisection, not a pair of shares.
    l, r = (row[1] - row[0] for row in proof["risks"])
    if a == b:
        require((a == 0 and l <= 0) or (b == 1 and r >= 0), "Endpoint")
        mix = 1.
    else:
        require((a*2**48) % 1 == 0 and (b-a)*2**48 == 1 and l > 0 > r,
                "Invalid final bracket")
        mix = -r/(l-r)
    require(record["plans"]["robust"][0]["share"] == mix, "Lottery intersection")
    upper = max(mix*x + (1-mix)*y for x, y in zip(*proof["risks"], strict=True))
    lower = max(row[0] + w*(row[1]-row[0])
                for w, row in zip((a,b), proof["risks"], strict=True))
    require(upper == proof["upper"] and lower == proof["lower"]
            and abs(upper-lower) <= 1e-6, "Certificate arithmetic")


def ledger(text, fees):
    rows = {}
    table = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    require(table.fieldnames == ["seed","scene","case","method",*FIELDS,"notice"], "Columns")
    for raw in table:
        seed, scene, case, method = int(raw["seed"]), raw["scene"], raw["case"], raw["method"]
        key = seed, scene, case, method
        require(key not in rows and seed in TEST and scene in SCENES and case in CASES
                and method in METHODS and raw["notice"] == NOTICE and None not in raw, "Row key")
        row = {k:number(raw[k]) for k in FIELDS}
        bounded(row["p"], "p")
        bounded(row["q"], "q")
        require(row["q"] == CASES[case], "Wrong coverage")
        metrics(row, method, fees[seed,method])
        require(all(x == round(x, 11) for x in row.values()), "CSV precision")
        rows[key] = row
    require(len(rows) == len(TEST)*len(SCENES)*len(CASES)*len(METHODS), "Incomplete ledger")
    return rows


def aggregates(summary, rows):
    bounded(summary["option_break_even"], "break-even")
    for case in CASES:
        for name in METHODS:
            values = summary["cases"][case][name]
            def mean(key):
                return fmean(fmean(rows[i,s,case,name][key] for s in SCENES) for i in TEST)
            metrics(values, name, mean("fee"))
            for field in METRICS:
                require(values[field] == mean(field), f"Aggregate mismatch {field}")
    for series in summary["grid_risk_by_seed"].values():
        for x in series:
            bounded(x, "grid risk", 0, math.inf)
    for key in ("primary", "mid", "pure", "price", "probe"):
        bounded(summary[key]["sd"], "standard deviation", 0, math.inf)


def check_witness(record):
    for key in ("uniform_limit", "selective_limit"):
        bounded(record[key], key)
    for key in ("limit", "stress"):
        for _, x in record[key]["fractional"]:
            bounded(x, "fractional exclusion")
            require(0 < x < 1, "Non-fractional exclusion")
    require(record["scores"]["none"] == 0, "Witness no-launch baseline")


def snapshot():
    """Read once. Test the domains before testing the saved hashes or numerical residuals."""
    raw = {}
    for name in PINS:
        with (HERE/name).open("r", encoding="utf8", newline="") as f:
            raw[name] = f.read().replace("\r\n","\n")
    decisions, summary, lp, manifest = (document(raw[k]) for k in
        ("decisions.json", "summary.json", "witnesses.json", "sources.json"))
    require(decisions["train"] == list(TRAIN) and decisions["protocol"] == PROTOCOL_LF
            and all(obj["notice"] == NOTICE for obj in (decisions, summary, lp, manifest)),
            "Header")
    fees = {}
    for seed, rec, proof in zip(TEST, decisions["records"], lp["records"], strict=True):
        require(rec["seed"] == proof["seed"] == seed, "Split")
        for name in METHODS:
            fees[seed,name] = trial_fee(name, rec["plans"][name])
        certificate(rec)
        check_witness(proof)
    rows = ledger(raw["scores.csv"], fees)
    aggregates(summary, rows)
    for name, digest in PINS.items():
        require(sha256(raw[name].encode("utf8")).hexdigest() == digest, f"Edition mismatch {name}")
    require(manifest["sha256_lf"] == hashes() and lp["lock"] == witness.lock(), "Source mismatch")
    return decisions["records"], rows, summary, lp["records"]


def payment(p):
    # The pre-rounding Surface used for the log odds has open support.
    bounded(p, "paid")
    require(0 < p < 1, "Paid rate has no finite log odds")
    return p


def historical():
    """Check both inputs before taking odds, including in the learning split."""
    effects, odds = [], []
    for seed in TRAIN:
        (v0,p0), actual = audit.books(seed)
        payment(p0)
        for v,p in actual:
            payment(p)
            denominator = p0*(1-p)
            require(denominator > 0, "Odds denominator underflow")
            ratio = p*(1-p0)/denominator
            require(0 < ratio < math.inf, "Unrepresentable odds")
            effects.append(v-v0)
            odds.append(ratio)
    return np.array(effects), np.array(odds)


def check_support(p, ratios):
    payment(p)
    with np.errstate(over="ignore", invalid="ignore"):
        odds = ratios*p/(1-p)
        rates = odds/(1+odds)
    require(np.all((0 < rates) & (rates < 1)), "Posterior rounded to boundary")


def verify():
    decisions, rows, summary, witnesses = snapshot()
    old = {rec["seed"]:rec for rec in audit.read(LEGACY/"tables.json")["records"]
           if rec["fold"] == "split"}
    with (LEGACY/"scores.csv").open(encoding="utf8",newline="") as f:
        base = {(int(r["seed"]),r["scene"],r["method"]):number(r["score"])
                for r in csv.DictReader(f) if r["fold"] == "split"}
    history = historical()
    results, gaps, duals = {}, [], []
    for record, proof in zip(decisions, witnesses, strict=True):
        i = record["seed"]
        known, scenes = audit.books(i)
        check_support(known[1], history[1])
        plans, residual = audit.certify(record, history, known, old[i])
        gaps.append(float(residual))
        duals.append(witness.verify_record(record, proof))
        for scene, truth in zip(SCENES, scenes, strict=True):
            payment(truth[1])
            for case in CASES:
                for method in METHODS:
                    key = i, scene, case, method
                    actual = audit.replay(plans[method], truth, case)
                    for field in FIELDS:
                        tol = 1e-10 if field in PROBABILITIES else 1e-6
                        audit.near(rows[key][field], actual[field], tol)
                    if case == "1.0" and method in audit.BASELINES:
                        audit.near(base[i,scene,method], actual["score"])
                    results[key] = actual
    audit.inspect_summary(summary,results)
    return dict(notice=NOTICE, verified=True, rows=len(results), markets=len(TEST),
                legacy_scores=len(TEST)*len(SCENES)*len(audit.BASELINES), programs=2*len(duals),
                max_gap=max(gaps), max_fraction_gap=max(x for x,_ in duals),
                max_money_gap=max(y for _,y in duals), sha256_lf=PINS)


def main(args=()):
    try:
        require(not args, "This command only checks the sealed edition")
        result = verify()
    except (ArithmeticError, ValueError, OSError, KeyError, IndexError, TypeError, csv.Error) as exc:
        message = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        print(json.dumps(dict(notice=NOTICE, verified=False, error=message), ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
