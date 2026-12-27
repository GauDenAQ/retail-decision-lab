"""Read-only provenance checks. Only the published 20 cases at one commit are in scope."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from io import StringIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMIT = "15849839de755358d8cf63e4adfa9b82614b163a"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
AS_OF = "2026-09-30T23:59:00+07:00"
PROJECTS = {
    "P01": ("20261226T190136Z_holdout_P01_79c1bdaf", 10000, "khách đầu vào", "nghìn đồng / kỳ", "greedy",
           "8b32b7e869985dadb416c8a9cf5946463d088dd36f74e0269257f6b789e63537"),
    "P07": ("20261226T190202Z_holdout_P07_a253d7d6", 1800, "việc cần giao", "nghìn đồng / ca", "greedy",
           "fd4f9ac539c710497d4392b2b1c2bc14faabdba3d71e4c4ff851bb6af12c7dcb"),
    "P13": ("20261226T192836Z_holdout_P13_b73b1024", 180, "máy", "nghìn đồng / kỳ", "buffered",
           "54269bae1cdad1085a5cbbf59a394765ec906b9ce37ce6a2091cea9c45bece7f"),
}
SEEDS = (3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661)
EVALUATION = "reports/evaluation.json"
EXTRA = "reports/extended/P13.json"
INDEX = "publication/evidence/index.json"
SUMMARY = "runs/summary.csv"
EXT_CSV = "reports/extended/summary.csv"
ANCHORS = {
    EVALUATION: "cbfa004f9fb1d0c1e5865893d62739d301b78c4695c7556f88561940ae283352",
    EXTRA: "2e101a38f4c8b96341b0a8aa42e243256b3f4df90cfece0afd61389e4b176b68",
    INDEX: "7321935648a9fb7c985d43b4be5b488f517afedba021b752ff20daf7a025f4a5",
    SUMMARY: "a0f093947002220f4aa9ecdeec9743017e75285064ba20693a4bcd3a4d46e470",
    EXT_CSV: "aa3e6ed17a2c304f25dba7328e52d206b0cde940519c263200b6e23d64a201a5",
}


class Invalid(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def integer(v, a=0, b=10**12):
    return type(v) is int and a <= v <= b


def finite(v):
    return type(v) in (float, int) and math.isfinite(v)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def same(a, b, reason):
    """All JSON fields, types and floating signs must coincide for stored comparisons."""
    if type(b) in (list, dict):
        require(type(a) is type(b) and len(a) == len(b), reason)
        if isinstance(b, dict):
            require(a.keys() == b.keys(), reason)
            for k in b:
                same(a[k], b[k], reason)
        else:
            for x, y in zip(a, b):
                same(x, y, reason)
        return
    require(type(a) == type(b) and a == b, reason)
    if isinstance(a, float):
        require(a.hex() == b.hex(), reason)


def decode(b):
    def distinct(kv):
        d = dict(kv)
        require(len(kv) == len(d), "duplicate JSON key")
        return d
    def real(s):
        v = float(s)
        require(math.isfinite(v), "non-finite JSON value")
        return v
    return json.loads(b, object_pairs_hook=distinct, parse_constant=real, parse_float=real)


def validate_publication(raw, versions):
    pre, extra, idx = map(lambda key: decode(raw[key]), (EVALUATION, EXTRA, INDEX))
    same(pre["plan"]["holdout_seeds"], list(SEEDS), "published seeds")
    same(pre["plan"]["as_of"], AS_OF, "cutoff")
    same(pre["notice"], NOTICE, "notice")
    same(idx["notice"], NOTICE, "index disclaimer")
    same(idx["summary"]["pairs"], 100, "published total")
    out = {}
    for p, (run, n, cohort, unit, reference, config_sha) in PROJECTS.items():
        methods = ["baseline", reference, "solve"]
        seeds = list(SEEDS if p == "P01" else SEEDS[:5])
        archive = extra if p == "P13" else pre["projects"][p]
        entry, = [r for r in idx["projects"] if r["project"] == p]
        for k, v in dict(project=p, state="VERIFIED", profile="standard", seeds=seeds, disclaimer=NOTICE,
                        evidence=run, params={}, code_hash=versions[p]).items():
            same(archive[k], v, p + " archive " + k)
        for k, v in dict(n=n, run=run, n_unit=cohort, unit=unit, version=versions[p], seeds=seeds,
                        comparator=reference, pairs=len(seeds), paired=archive["paired"]).items():
            same(entry[k], v, p + " index " + k)
        require(len(archive["runs"]) == len(seeds) == len(entry["runs"]), p + " count")
        tables = []
        for key in ([SUMMARY, EXT_CSV] if p == "P13" else [SUMMARY]):
            r, = [x for x in csv.DictReader(StringIO(raw[key].decode("utf-8-sig"))) if x["project"] == p]
            for k, v in dict(notice=NOTICE, run=run, comparator=reference, unit=unit, n=str(n),
                            seeds=" ".join(map(str, seeds)), version=versions[p]).items():
                same(r[k], v, "summary " + p + " " + k)
            tables.append(r)
        out[p] = dict(spec=archive, entry=entry, tables=tables, methods=methods, config_sha=config_sha)
    return out


def read_member(root, tokens):
    return root.read(tokens)


def series(root, p, record):
    orig = decode(read_member(root, [PROJECTS[p][0], "series.json"]))
    ref = record["spec"]
    if p == "P13":
        same(orig, ref, "P13 series")
    else:
        base = {k: v for k, v in ref.items() if k != "evidence"}
        base["runs"] = [{k: v for k, v in r.items() if k not in ("details", "decision_hashes")}
                      for r in ref["runs"]]
        same(orig, base, p + " series")


def load_case(root, p, record, j):
    require(p in PROJECTS and integer(j, 0, 9 if p == "P01" else 4), "scope")
    seed = SEEDS[j]
    prefix = [PROJECTS[p][0], str(seed), p]
    methods = record["methods"]
    archived = record["spec"]["runs"][j]
    indexed = record["entry"]["runs"][j]
    same(indexed["seed"], seed, "index seed")
    names = ["config", "input", "metrics", "validator", "run_manifest", "test_report", *methods]
    raw = {name: read_member(root, prefix + [name + ".json"]) for name in names}
    log = read_member(root, prefix + ["command.log"])
    marker = read_member(root, prefix + ["integrity.sha256"])
    same(sha(raw["run_manifest"] + b"\n" + log), marker.decode("ascii"), "integrity marker")
    batch = decode(raw["run_manifest"])
    command = ["python", "extended.py" if p == "P13" else "lab.py", "run", p, "--profile",
             "standard", "--seed", str(seed)]
    same(log.replace(b"\r\n", b"\n"), (" ".join(command) + "\nexit=0").encode(), "command log")
    fingerprints = {k: sha(v) for k, v in raw.items()}
    actions = {k: fingerprints[k] for k in methods}
    same(indexed["input_hash"], fingerprints["input"], "public input hash")
    same(indexed["decision_hashes"], actions, "public action hashes")
    same(fingerprints["config"], record["config_sha"], "configuration signature")
    for k, v in dict(project=p, run_id=str(seed), seed=seed, n=PROJECTS[p][1], profile="standard",
                    state="VERIFIED", mode="holdout", as_of=AS_OF, command=command, disclaimer=NOTICE,
                    code_hash=record["spec"]["code_hash"], exit_code=0, decisions=actions,
                    data_hash=fingerprints["input"], config_hash=fingerprints["config"],
                    metrics_hash=fingerprints["metrics"], test_report_hash=fingerprints["test_report"],
                    validator_hash=fingerprints["validator"]).items():
        same(batch[k], v, "manifest " + k)
    if p != "P13":
        same(batch["methods"], methods, "method names")
    else:
        same(batch["params"], {}, "P13 no overrides")
    same(batch["resources"]["threads_requested"], 1, "source threads")
    same(batch["resources"]["numpy"], "2.2.6", "source RNG")
    same(decode(raw["validator"]), dict(issues={k: [] for k in methods}, violations=0), "validator")
    same(decode(raw["test_report"])["passed"], True, "past tests")
    dataset, config, ledger = (decode(raw[k]) for k in ("input", "config", "metrics"))
    same(config["n"], batch["n"], "n")
    same(dataset["source"], "simulation", "synthetic")
    same(ledger["unit"], PROJECTS[p][3], "unit")
    same(ledger["disclaimer"], NOTICE, "notice")
    same(ledger["violations"], 0, "ledger violations")
    same(set(ledger["methods"]), set(methods), "methods")
    plan = {k: decode(raw[k]) for k in methods}
    scores = {k: ledger["methods"][k]["kpi"] for k in methods}
    for m in methods:
        for field in ("objective", "status", "bound", "gap"):
            same(plan[m][field], ledger["methods"][m][field], "decision " + field)
        same(ledger["methods"][m]["runtime_s"], batch["timing_s"][m], "runtime")
    same(ledger["delta"], scores["solve"] - scores["baseline"], "baseline delta")
    common = dict(seed=seed, scores=scores, input_hash=fingerprints["input"], decision_hashes=actions,
                status=plan["solve"]["status"], wall_s=batch["wall_s"], violations=0)
    for k, v in common.items():
        same(indexed[k], v, "index " + k)
    same(indexed["delta"], scores["solve"] - scores[PROJECTS[p][4]], "reference delta")
    same(indexed["delta_baseline"], ledger["delta"], "index delta")
    if p == "P13":
        same(archived, dict(ledger, meta=batch), "archive P13")
    else:
        record_values = dict(common, details=ledger["methods"], peak_MiB=batch["resources"]["process_peak_MiB"],
                           gap=plan["solve"]["gap"], timing=batch["timing_s"])
        same(archived, record_values, "archived case")
        same(ledger["delta_pct"], 100 * ledger["delta"] / scores["baseline"], "baseline percent")
    return dict(seed=seed, data=dataset, config=config, decisions=plan, ledger=ledger,
                input_sha256=fingerprints["input"], decision_sha256=actions, ledger_sha256=fingerprints["metrics"])
