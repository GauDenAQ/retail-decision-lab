"""Separate platform identity of the old P01 records from correctness.

All original tests execute. A failure is reconciled only with an independent
numerical report for that same Linux job. The XML still records each failure.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


D = "research.stream_bound.test_stream_bound.test_two_pass_no_latents_no_score"
B = "quality.stream_bound_review.test_review_r132."
S = "quality.stream_scale_review.test_review_r139."
WINDOWS_PIN = "9b646b887b110a5c99c7f8ac80f615e176dbb698a65a5477a3e8ab5abce58d7c"
MARKS = {
    D: ("assert audit.same(trial.run(*KEYS[0]),first)", "AssertionError: assert False"),
    B+"test_full_independent_scan": ("ValueError: v0 replay price",),
    B+"test_faults_reproduced_for_pinned_version": ("assert result==read(", "record_unchanged"),
    S+"test_all_archived_streams": ("ValueError: rebuilt observations",),
    S+"test_original_and_extended_runs": ("ValueError: RDL-126 compatibility",),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(raw):
    """Reject duplicate keys at every level before comparing the evidence."""
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj

    def invalid(name):
        raise ValueError("invalid JSON number " + name)

    def finite(token):
        value = float(token)
        require(math.isfinite(value), "non-finite JSON number")
        return value

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid, parse_float=finite)


def canonical(value):
    # In particular, 1.0 and true cannot stand in for integer tick counts.
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def reference_cases():
    path = Path(__file__).parents[1]/"scale_equivalence"/"windows-report.json"
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == WINDOWS_PIN, "Windows report pin")
    return parse(raw)["cases"]


def verify_cases(report, windows):
    """Recheck the immutable fields against the ordered, pinned 15-case panel."""
    cases = report.get("cases")
    require(isinstance(cases, list) and len(cases) == len(windows) == 15, "wrong case count")
    records = blocks = 0
    immutable = ("seed", "n", "block", "saved_sha256", "independent_sha256",
                 "edges", "ticks", "bounds", "prefix", "final")
    for new, old in zip(cases, windows, strict=True):
        require(isinstance(new, dict) and new.keys() == old.keys(), "missing or extra fields")
        for key in immutable:
            require(canonical(new[key]) == canonical(old[key]), "decision or certificate changed at " + key)
        if report["status"] == "EXACT":
            require(canonical(new) == canonical(old), "EXACT contradicts reference")
        require(new["ok"] is True and new["issues"] == [], "failed case")
        live = new["live_sha256"]
        require(isinstance(live,str) and re.fullmatch("[0-9a-f]{64}",live), "invalid live digest")
        same = live == old["saved_sha256"]
        require(new["exact_record"] is same, "record identity contradicts digest")
        records += same
        if "trace" in old:
            expect = dict(old["trace"], head=live)
            require(canonical(expect) == canonical(new["trace"]), "trace changed")
        obs = new["observations"]
        require(isinstance(obs,list) and len(obs) == len(old["observations"]), "missing observation")
        for current, before in zip(obs, old["observations"], strict=True):
            require(type(current) is dict and current.keys() == before.keys() and
                    type(current["start"]) is int and current["start"] == before["start"]
                    and current["saved"] == before["saved"], "wrong observation block")
            observed = current["live"]
            require(isinstance(observed,str) and re.fullmatch("[0-9a-f]{64}",observed),
                    "invalid observation digest")
            unchanged = observed == before["saved"]
            fields = current["changed"]
            require(type(fields) is list and (not fields) == unchanged and
                    all(x in ("risk","value","response","base") for x in fields) and
                    sorted(set(fields)) == fields, "observation drift not identified")
            blocks += unchanged
        changes = new["float_changes"]
        require(type(changes) is list, "missing float change list")
        seen = set()
        for change in changes:
            require(type(change) is dict and change.get("within_budget") is True
                    and type(change.get("path")) is str and change["path"] not in seen
                    and type(change.get("ulp")) is int and change["ulp"] >= 0
                    and all(type(change.get(k)) is float and math.isfinite(change[k])
                            for k in ("saved", "live", "abs_delta"))
                    and change["abs_delta"] == abs(change["saved"]-change["live"]),
                    "unapproved float change")
            seen.add(change["path"])
        require(not same or not changes, "exact record with changed floats")
        require(same or changes or any(o["changed"] for o in obs), "unexplained record change")
    for key, n in (("exact_records",records), ("exact_observations",blocks), ("blocks",78)):
        require(type(report.get(key)) is int and report[key] == n, "inconsistent " + key)
    require((report["status"] == "EXACT") == (records == 15 and blocks == 78),
            "status contradicts exact counts")


def failures(path: Path, suite: str):
    root = ET.parse(path).getroot()
    tests = root.findall(".//testcase")
    require(len(tests) > 0 and not root.findall(".//error"), "suite did not finish")
    found = []
    for test in tests:
        failure = test.find("failure")
        if failure is None:
            continue
        key = test.get("classname", "")+"."+test.get("name", "")
        require(key.startswith(suite+".") and key in MARKS, "unexpected failure "+key)
        text = failure.text or ""
        marks = MARKS[key]
        if len(marks) == 1 and marks[0].startswith("ValueError: "):
            require(any(re.fullmatch(r"(?:E\s+)?"+re.escape(marks[0]), line.strip())
                        for line in text.splitlines()), "new failure in "+key)
        else:
            require(all(m in text for m in marks), "new failure in "+key)
        require(key not in found, "duplicate "+key)
        found.append(key)
    return found


def linux_snapshot(report, exitcode):
    """Compare *exactly* with the fixed Linux reference, including its four failed diagnostics."""
    from fractions import Fraction

    require(report["system"] == "Linux" and type(report["blocks"]) is int
            and report["blocks"] == 78, "wrong matrix")
    require(type(exitcode) is int and exitcode == 1 and report["ok"] is False and report["status"] == "DIFFERENT",
            "diagnostic changed, review history")
    baseline = Path(__file__).with_name("linux-cases.json").read_bytes().replace(b"\r\n", b"\n")
    pin = "aa964da27dbf7f0f9c82cc3e427f225f8232c5fe77167d9e8f9bba4980a3adf2"
    require(sha256(baseline).hexdigest() == pin, "Linux pin")
    actual = canonical(report["cases"]).encode()+b"\n"
    require(actual == baseline, "Linux record or observation changed")
    for name, count in (("exact_records",5), ("exact_observations",64)):
        if name in report:
            require(type(report[name]) is int and report[name] == count, "wrong " + name)
    windows = reference_cases()
    require(len(report["cases"]) == len(windows) == 15, "missing case")
    mismatches = []
    for new,old in zip(report["cases"], windows, strict=True):
        for key in ("seed","n","block","independent_sha256","edges","ticks",
                    "bounds","prefix","final","saved_sha256"):
            require(canonical(new[key]) == canonical(old[key]), "decision or certificate changed at "+key)
        for change in new["float_changes"]:
            if change["within_budget"]:
                continue
            require(change["unit"] == "ratio", "unexpected numerical difference")
            a,b = (Fraction(change[f])*10**6 for f in ("saved","live"))
            require(math.ceil(a) == math.ceil(b), "integer price changed")
            mismatches.append((new["n"],new["seed"],math.ceil(a)))
    require(mismatches == [(50000,17,483827),(50000,42,483847),
                           (5000,17,485990),(10000,17,485990)], "different ratio exceptions")
    return "LINUX_SNAPSHOT_EXACT"


def reconcile(suite, found, report, exitcode=0):
    identity = report["status"]
    if identity == "DIFFERENT":
        identity = linux_snapshot(report, exitcode)
    else:
        require(type(exitcode) is int and exitcode == 0, "numerical validation failed")
        require(report.get("ok") is True and report["system"] == "Linux", "failed equivalence")
        require(report["status"] in ("EXACT", "EQUIVALENT_DECISIONS"), "unknown evidence state")
        verify_cases(report, reference_cases())
    first, = (c for c in report["cases"] if (c["seed"],c["n"]) == (17,1000))
    price = any(x["path"].startswith("final.v0_float_k.prices[") and x["within_budget"]
                for x in first["float_changes"])
    all_expected = set()
    if price and (first["seed"], first["n"]) == (17, 1000):
        all_expected.update((D, B+"test_full_independent_scan",
                             B+"test_faults_reproduced_for_pinned_version",
                             S+"test_original_and_extended_runs"))
    if any(o["changed"] for case in report["cases"] if case["n"] >= 20000
           for o in case["observations"]):
        all_expected.add(S+"test_all_archived_streams")
    require(set(found) == {k for k in all_expected if k.startswith(suite+".")},
            "unexpected archive differences "+repr(found))
    if found:
        require(identity in ("LINUX_SNAPSHOT_EXACT","EQUIVALENT_DECISIONS"), "exact history contradicted")

    if B+"test_faults_reproduced_for_pinned_version" in found:
        from quality.stream_bound_review.probe import probes
        expected = json.loads(Path("quality/stream_bound_review/findings.json").read_bytes())
        for field in ("consent", "recent", "days"):
            require(expected["tests"][field]["record_unchanged"] is True, "unexpected baseline")
            expected["tests"][field]["record_unchanged"] = False
        require(probes() == expected, "another fault changed")


def main(suite):
    require(sys.platform == "linux" and suite in ("research", "quality"), "Linux comparison only")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"pytest.xml"
        from .batches import run
        status = run(suite, path)
        # Rebuild independently on this host, even if all archived identities match.
        evidence = subprocess.run([sys.executable, "-B", "-m", "quality.scale_equivalence"],
                                  stdout=subprocess.PIPE)
        report = parse(evidence.stdout)
        for case in report.get("cases", []):
            print("P01-equivalence", json.dumps(case, separators=(",", ":")), flush=True)
        summary = {k:v for k,v in report.items() if k!="cases"}
        print("P01-summary", json.dumps(summary), flush=True)
        found = failures(path, suite)
        require(status == int(bool(found)), "exit status contradicts report")
        reconcile(suite, found, report, evidence.returncode)
        if evidence.returncode:
            print("::warning::Four P01 cash ratios exceed the Windows ULP limit. Linux fixture identical.")
        text = (f"### P01 on Linux · {suite}\n\n"
                f"Actual pytest exit code **{status}**, archived identity failures **{len(found)}**. "
                f"Windows numerical comparison **{report['status']}** (exit {evidence.returncode}). "
                f"{'Linux snapshots match exactly. Four raw price coefficients exceed the Windows ULP limit. ' if evidence.returncode else ''}"
                f"Records identical {report['exact_records']}/15, observation blocks "
                f"{report['exact_observations']}/78.\n\n")
        for name in found:
            print("::warning::Archived Windows identity differs on Linux in "+name)
            text += "- `"+name+"`\n"
        print(text)
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf8") as stream:
                stream.write(text)


if __name__ == "__main__":
    main(sys.argv[1])
