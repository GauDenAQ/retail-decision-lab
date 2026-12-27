"""Reconcile decisions with source, archive and paired table without extracting ZIP members."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
import json
from math import fsum, isclose, isfinite
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

import lab  # noqa: F401 - set up local imports and one numerical thread
from quality.paired.verify import NOTICE, SCENARIOS, STUDIES, verify_folder
from quality.review87.exact import exact_check, require
from studies.verification import cross_scores, legacy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVIDENCE = ROOT / "evidence"
LIMIT = 8 * 1024 * 1024


def digest(blob):
    return sha256(blob).hexdigest()


def object_hash(obj):
    return digest(
        json.dumps(
            obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
        ).encode()
    )


def same(left, right, msg, *, tolerance=1e-7):
    require(
        type(left) in (int, float)
        and isfinite(left)
        and isclose(left, right, rel_tol=1e-11, abs_tol=tolerance),
        msg,
    )


def fingerprints():
    source = [HERE / "__init__.py", HERE / "replay.py"] + list(
        (ROOT / "quality/paired").glob("*.py")
    )
    source += [
        ROOT / "quality/review87/exact.py",
        ROOT / "research/p04_audit/audit.py",
        ROOT / "studies/verification/cross_scores.py",
        ROOT / "studies/verification/minute_ref.py",
        ROOT / "studies/verification/legacy.py",
    ]
    source += [
        EVIDENCE / p
        for p in (
            "paired.csv",
            "summary.json",
            "freeze.json",
            "confirmation-plan.json",
            "round1/confirmation-plan.json",
        )
    ]
    source += [ROOT / "studies/plan.sha256", ROOT / "studies/plan-v2.sha256"]
    return {
        p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
        for p in source
    }


def take(archive, path, maximum):
    meta = archive.getinfo(path)
    require(meta.compress_type == ZIP_STORED and meta.file_size <= maximum, "Archive member limits")
    return archive.read(meta)


def read_record(z, csv_row):
    name, scenario = csv_row["study"], csv_row["scenario"]
    seed = int(csv_row["seed"])
    prefix = f"{name}/records/{seed}/{scenario}/"
    data = take(z, prefix + "record.json.gz", LIMIT)
    manifest = json.loads(take(z, prefix + "run_manifest.json", 32768))
    require(digest(data) == manifest["file_hash"] == csv_row["file_hash"], "Compressed record")
    with GzipFile(fileobj=BytesIO(data)) as stream:
        raw = stream.read(LIMIT + 1)
    require(
        len(raw) <= LIMIT and digest(raw) == manifest["record_hash"] == csv_row["record_hash"],
        "Record checksum",
    )
    envelope = json.loads(raw)
    require(object_hash(envelope) == digest(raw), "Noncanonical payload")
    require(manifest["study"] == envelope["study"] == name, "Study mismatch")
    require(manifest["disclaimer"] == envelope["disclaimer"] == NOTICE, "Missing notice")
    require(manifest["code_hash"] == envelope["code_hash"] == csv_row["code_hash"], "Code hash")
    row = envelope["record"]
    require(
        row["scenario"] == manifest["scenario"] == scenario
        and row["seed"] == manifest["seed"] == seed,
        "Misplaced scenario or seed",
    )
    require(row["n"] == int(csv_row["n"]) and row["unit"] == STUDIES[name][1], "Scale")
    require(row["input_hash"] == csv_row["input_hash"], "Input mismatch")
    require(manifest["status"] == "VERIFIED" and manifest["exit_code"] == 0, "Unverified record")
    for field in ("solve_s", "audit_s", "peak_mib"):
        require(manifest["timing"][field] == float(csv_row[field]), "Timing mismatch")
    require(row["decisions"].keys() == row["methods"].keys(), "Missing policy")
    for k, v in row["methods"].items():
        require(v["violations"] == 0, "Reported violation")
        if k in ("baseline", "reference", "candidate"):
            require(v["score"] == float(csv_row[k]), "CSV score differs")
    return row


def staff_bound(market, proof):
    """Enumerate every mix of three service durations for each worker."""
    money, *channels = proof["prices"]
    slots = {(r, k): p for r, k, p in proof["slots"]}
    require(len(slots) == len(proof["slots"]) and len(channels) == 3, "Dual dimension")
    require(
        all(v >= 0 and isfinite(v) for v in [money, *channels, *slots.values()]), "Negative price"
    )
    values = defaultdict(float)
    for i, k, c, r, gross, expense, _, _ in market["offers"]:
        fee = (3, 0.7, 0.18)[c]
        amount = fee + expense / (1 if k == 2 else 0.6)
        worker = slots.get((r, k), 0) if c == 0 else 0
        values[i] = max(values[i], gross - fee - money * amount - channels[c] - worker)
    prices = []
    for person in market["staff"]:
        rate = [
            slots.get((person["region"], k), 0) if k in person["skills"] else 0 for k in range(3)
        ]
        require(person["minutes"] == 60, "Staff minutes")
        prices.append(
            max(
                a * rate[0] + b * rate[1] + c * rate[2]
                for a in range(6)
                for b in range(4)
                for c in range(4)
                if 3 * a + 4 * b + 5 * c <= 15
            )
        )
    return fsum(
        [
            money * market["budget"],
            *[a * b for a, b in zip(channels, market["capacities"], strict=True)],
            *prices,
            *values.values(),
        ]
    )


def proof_check(row, status):
    book = row["methods"]
    plans, proof, market = row["decisions"], row["certificate"], row["market"]
    require(object_hash(market) == row["input_hash"], "Market changed")
    require(
        object_hash([plans["baseline"], plans["feedback"]]) == row["comparator_hash"],
        "Comparator changed",
    )
    prefer = max(("feedback", "baseline"), key=lambda k: book[k]["forecast"])
    require(plans["reference"] == plans[prefer], "Selected reference")
    bound = staff_bound(market, proof)
    item = book["candidate"]
    same(item["ceiling"], bound, "Dual ceiling")
    best = item["forecast"]
    require(bound + 1e-7 >= best >= book["reference"]["forecast"] - 1e-7, "Dominated forecast")
    same(item["absolute_gap"], max(0, bound - best), "Dual gap")
    require(type(proof["fallback"]) is bool, "Fallback flag")
    if proof["fallback"]:
        require(plans["candidate"] == plans["reference"], "Incorrect fallback")
    passes = proof["passes"]
    require(proof["reason"] in ("limit", "solved") and 1 <= len(passes) <= 2, "Termination state")
    require(all(p["exit"] in (0, 1, 2) for p in passes), "Integer termination code")
    require(passes[-1]["exit"] == int(proof["reason"] == "limit"), "Final status mismatch")
    if proof["reported_bound"] is not None:
        require(proof["reported_bound"] + 1e-7 >= best, "Reported bound below incumbent")
    status["records"] += 1
    status[proof["reason"]] += 1
    status["fallback"] += int(proof["fallback"])
    status["passes"] += len(passes)
    status["passes_limited"] += sum(p["exit"] == 1 for p in passes)
    status["same_decision_as_reference"] += int(plans["candidate"] == plans["reference"])
    status["two_pass_records"] += int(len(passes) == 2)
    status["same_score_as_reference"] += int(book["reference"]["score"] == item["score"])
    if proof["reason"] == "solved":
        same(proof["reported_bound"], best, "Incompatible optimality claim")
        err = abs(proof["reported_bound"] - best)
        status["max_solved_discrepancy"] = max(status["max_solved_discrepancy"], err)
    if row["scenario"] == "shift" and item["absolute_gap"] < 0.01:
        oracle = exact_check(row)
        require(
            oracle["matches"] and oracle["evaluated_forecast"] == best, "Exact integer mismatch"
        )
        status["exact_integer_checks"] += 1


def paths(name, seed, case):
    for suffix in ("record.json.gz", "run_manifest.json"):
        yield f"{name}/records/{seed}/{case}/{suffix}"


def measure(data, summary, category):
    """Every score used here already passed a separate decision-based reconstruction."""
    scores = {}
    for case in SCENARIOS:
        methods = data[case]
        published = summary["summary"][case]
        require(methods.keys() == published["means"].keys(), "Missing reported comparator")
        score = {}
        for name, series in methods.items():
            mean = fsum(v["score"] for v in series) / len(series)
            same(published["means"][name]["score"], mean, "Policy mean")
            score[name] = mean
            if name != "candidate":
                diffs = [
                    a["score"] - b["score"]
                    for a, b in zip(methods["candidate"], series, strict=True)
                ]
                diff = fsum(diffs) / len(diffs)
                same(published["paired"][name]["mean"], diff, "Contrast mismatch")
        reference = methods["reference"]
        candidate = methods["candidate"]
        diagnostics = dict(
            means=score,
            delta_vs_reference=score["candidate"] - score["reference"],
            candidate_negative=sum(row["score"] < 0 for row in candidate),
        )
        tags = {
            "retention": ("harmful", "incremental_realized"),
            "coordination": ("forecast", "spend"),
            "inventory": ("shortage_bundles", "idle_bundle_days", "empty_trips"),
            "portfolio": ("cvar", "fee"),
            "capital": ("net_k", "fee_k", "penalty_k"),
            "queueing": ("long_wait_count", "backlog", "service_min"),
        }
        for label, policy in (("candidate", candidate), ("reference", reference)):
            diagnostics[label] = {}
            for field in tags[category]:
                result = fsum(v[field] for v in policy) / len(policy)
                same(published["means"][label][field], result, "Secondary outcome mismatch")
                diagnostics[label][field] = result
        scores[case] = diagnostics
    return scores


def verify(archive):
    inputs = fingerprints()
    statistics = verify_folder(EVIDENCE)
    require(
        statistics["checked_replacement"] and statistics["checked_versioned_metadata"],
        "Missing revision or versioned data",
    )
    summary = json.loads((EVIDENCE / "summary.json").read_bytes())
    manifest = summary["archive"]
    require(
        archive.stat().st_size == manifest["bytes"]
        and digest(archive.read_bytes()) == manifest["sha256"],
        "Archive binding",
    )
    with (EVIDENCE / "paired.csv").open(encoding="utf-8-sig", newline="") as f:
        table = {(r["study"], int(r["seed"]), r["scenario"]): r for r in csv.DictReader(f)}
    plan = json.loads((EVIDENCE / "confirmation-plan.json").read_bytes())
    studies = {}
    staff = {s: Counter(solved=0, limit=0, fallback=0, exact_integer_checks=0) for s in SCENARIOS}
    with ZipFile(archive) as z:
        expected = {p for k in table for p in paths(*k)}
        require(len(z.namelist()) == len(expected) and set(z.namelist()) == expected, "ZIP roster")
        for name, seeds in plan.items():
            by_case = {s: defaultdict(list) for s in SCENARIOS}
            methods = comparator = 0
            for position, seed in enumerate(seeds, 1):
                pair = {s: read_record(z, table[name, seed, s]) for s in SCENARIOS}
                if name not in ("queueing", "coordination"):
                    require(
                        pair["base"]["decisions"] == pair["shift"]["decisions"],
                        "Information changed a fixed plan",
                    )
                recomputed = getattr(cross_scores, name)(pair)
                count = sum(len(x["decisions"]) for x in pair.values())
                require(recomputed["policy_scenarios"] == count, "Count of recomputed policies")
                methods += count
                if position in (1, 25, 50, 75, 100):
                    comparator += legacy.verify(name, pair)
                for case, row in pair.items():
                    if name == "coordination":
                        proof_check(row, staff[case])
                    for method, report in row["methods"].items():
                        by_case[case][method].append(report)
            studies[name] = dict(
                scores_recomputed=methods,
                legacy_controls_reproduced=comparator,
                unit=STUDIES[name][1],
                metrics=measure(by_case, summary["studies"][name], name),
            )
    require(inputs == fingerprints(), "Source or evidence changed during replay")
    require(statistics == verify_folder(EVIDENCE), "Changed source version or summary")
    return dict(
        disclaimer=NOTICE,
        archive_sha256=manifest["sha256"],
        records=len(table),
        scores_recomputed=sum(v["scores_recomputed"] for v in studies.values()),
        studies=studies,
        coordination_certificates=staff,
        source_sha256=inputs,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    options = parser.parse_args()
    report = verify(options.archive)
    dest = HERE / "replay.json"
    text = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
    if options.write:
        dest.write_text(text + "\n", encoding="utf8")
    require(json.loads(dest.read_bytes()) == report, "Saved replay differs")
    print(json.dumps({k: v for k, v in report.items() if k not in ("source_sha256", "studies")}))


if __name__ == "__main__":
    main()
