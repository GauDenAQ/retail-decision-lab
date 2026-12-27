"""Read-only checks of adaptive pilot statistics and score clustering."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import re

from .reference import paired, contrasts, holm

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
CASES = ("base", "shift", "reversal")
FIELDS = ("study", "seed", "scenario", "method", "role", "score", "violations", "sha256")
COMMON = ("candidate", "reference", "baseline")
DEVELOPMENT = {
    v
    for i in (31, 32, 33, 34, 35, 36, 37, 41, 42, 43, 44, 45, 46)
    for v in range(i * 100 + 1, i * 100 + (21 if i == 36 else 31))
}
METHODS = {
    "pricing": (*COMMON, "guard", "worst"),
    "deposits": (*COMMON, "uniform", "balance", "marginal"),
    "reserves": (*COMMON, "scenario_v2", "fixed_10"),
    "shifts": (*COMMON, "threshold", "old_candidate", "staged", "delayed"),
    "refill": (*COMMON, "simple", "state", "naive"),
}
DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(items):
    out = dict(items)
    need(len(items) == len(out), "Duplicate JSON key")
    return out


def finite(v):
    x = float(v)
    need(math.isfinite(x), "Non-finite number")
    return x


def read_table(raw):
    records = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    need(tuple(next(records, ())) == FIELDS, "Unexpected CSV header")
    scores = {k: {} for k in METHODS}
    owners = {}
    hashes = {}
    records_by_hash = {}
    count = 0
    for pos, fields in enumerate(records, 2):
        tag = f"observations.csv line {pos}"
        need(len(fields) == len(FIELDS), tag + " width")
        name, text, case, method, role, score, violations, digest = fields
        need(name in METHODS and case in CASES, tag + " study or scenario")
        need(method in METHODS[name], tag + " method")
        target = method if method in ("candidate", "reference") else "alternative"
        need(role == target, tag + " role")
        need(violations == "0", tag + " violations")
        need(re.fullmatch("0|[1-9][0-9]*", text), tag + " seed format")
        seed = int(text)
        need(seed not in DEVELOPMENT, tag + " development seed")
        if name in ("pricing", "refill"):
            need(seed < 2 ** (64 if name == "pricing" else 63), tag + " seed domain")
        need(owners.setdefault(seed, name) == name, tag + " cross-study seed reuse")
        need(re.fullmatch("[a-fA-F0-9]{64}", digest), tag + " hash format")
        digest = digest.lower()
        key = (name, seed, case)
        need(hashes.setdefault(key, digest) == digest, tag + " mixed record hashes")
        need(records_by_hash.setdefault(digest, key) == key, tag + " reused record hash")
        need(DECIMAL.fullmatch(score), tag + " score format")
        sample = scores[name].setdefault(seed, {}).setdefault(case, {})
        need(method not in sample, tag + " duplicate method")
        sample[method] = finite(score)
        count += 1
    for name, group in scores.items():
        need(len(group) == 100, name + " expected 100 distinct seeds")
        for cases in group.values():
            need(set(cases) == set(CASES), name + " incomplete three-scenario cluster")
            for record in cases.values():
                need(set(record) == set(METHODS[name]), name + " method roster")
    return scores, count, len(hashes)


def compare(value, expected, label, *, unit=None, distribution=False):
    if expected is None:
        need(value is None, label + " must be null")
        return
    need(type(value) in (int, float) and math.isfinite(value), label + " missing finite number")
    reference = abs(expected) if unit is None else unit
    scale = 32 * math.ulp(float(reference))
    if distribution:
        scale = max(scale, 5e-10 * reference)
    need(
        value == expected if reference == 0 else abs(value - expected) <= scale, label + " mismatch"
    )


def probability(value, expected, label):
    compare(value, expected, label, distribution=True)
    if value is not None:
        need(0 <= value <= 1, label + " probability")
        need(bool(value) == bool(expected), label + " underflow or rounded probability")


def check_stats(series, supplied, label):
    expected = paired(series)
    for k in ("n", "wins", "ties", "losses"):
        need(type(supplied[k]) is int and supplied[k] == expected[k], label + "." + k)
    for k in ("mean", "min", "max", "sd", "median"):
        compare(supplied[k], expected[k], label + "." + k)
    s = sorted(series)
    j = (len(s) - 1) // 10
    compare(supplied["p10"], expected["p10"], label + ".p10", unit=max(abs(s[j]), abs(s[j + 1])))
    ci = expected["ci95"]
    if ci is None:
        need(supplied["ci95"] is None, label + ".ci95 must be null for constant data")
    else:
        bounds = supplied["ci95"]
        need(
            type(bounds) is list and len(bounds) == 2 and bounds[0] <= bounds[1],
            label + ".ci95 order",
        )
        for actual, target in zip(bounds, ci, strict=True):
            compare(actual, target, label + ".ci95", unit=max(map(abs, ci)), distribution=True)
    probability(supplied["p_two_sided"], expected["p_two_sided"], label + ".p_two_sided")
    return expected


def verify_bytes(table, report):
    groups, count, clusters = read_table(table)
    doc = json.loads(report, object_pairs_hook=unique, parse_float=finite, parse_constant=finite)
    need(doc["disclaimer"] == NOTICE, "Disclaimer")
    if "rows" in doc:
        need(type(doc["rows"]) is int and doc["rows"] == count, "Row count")
    checksum = sha256(table.replace(b"\r\n", b"\n")).hexdigest()
    if "observations_sha256" in doc:
        need(doc["observations_sha256"] == checksum, "CSV checksum")
    studies = doc["studies"]
    need(set(studies) == set(METHODS), "Summary study roster")
    primary = {}
    results = {}
    for name, methods in METHODS.items():
        by_seed = groups[name]
        pub = studies[name]
        need(set(pub["scenarios"]) == set(CASES), name + " scenario roster")
        average, worst = contrasts(by_seed)
        a = check_stats(average, pub["primary"], name + ".primary")
        w = check_stats(worst, pub["worst"], name + ".worst")
        primary[name] = a["p_two_sided"]
        results[name] = {"primary": a["mean"], "worst": w["mean"]}
        for case in CASES:
            one = pub["scenarios"][case]
            prefix = f"{name}.{case}"
            need(set(one["means"]) == set(methods), prefix + " score roster")
            need(set(one["paired"]) == set(methods) - {"candidate"}, prefix + " comparator roster")
            sample = [group[case] for group in by_seed.values()]
            for method in methods:
                mean = math.fsum(x[method] for x in sample) / len(sample)
                compare(one["means"][method], mean, prefix + "." + method + ".mean_score")
                if method != "candidate":
                    gains = [x["candidate"] - x[method] for x in sample]
                    check_stats(gains, one["paired"][method], prefix + "." + method)
    adjusted = holm(primary)
    for name, p in adjusted.items():
        probability(studies[name]["holm_p"], p, name + ".holm_p")
        results[name]["holm_p"] = p
    return dict(
        disclaimer=NOTICE,
        verified=True,
        studies=results,
        seed_clusters=clusters // 3,
        scenarios=clusters,
        rows=count,
        comparisons=2 * len(groups) + sum(3 * (len(m) - 1) for m in METHODS.values()),
        observations_sha256=checksum,
        scope="Table and summary only, without verification of decision ledgers or the seed commitment.",
    )


def verify_folder(folder):
    path = Path(folder)
    return verify_bytes(
        (path / "observations.csv").read_bytes(), (path / "summary.json").read_bytes()
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = verify_folder(args.folder)
    except (
        TypeError,
        KeyError,
        AttributeError,
        ValueError,
        ArithmeticError,
        OSError,
        csv.Error,
        IndexError,
    ) as exc:
        print(json.dumps(dict(disclaimer=NOTICE, verified=False, error=str(exc))))
        return 1
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
