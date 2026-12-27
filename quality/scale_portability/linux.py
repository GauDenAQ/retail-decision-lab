"""Separate platform identity of the old P01 records from correctness.

All original tests execute. A failure is reconciled only with an independent
numerical report for that same Linux job. The XML still records each failure.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


D = "research.stream_bound.test_stream_bound.test_two_pass_no_latents_no_score"
B = "quality.stream_bound_review.test_review_r132."
S = "quality.stream_scale_review.test_review_r139."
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
        require(all(m in (failure.text or "") for m in MARKS[key]), "new failure in "+key)
        require(key not in found, "duplicate "+key)
        found.append(key)
    return found


def linux_snapshot(report, exitcode):
    """Compare *exactly* with the fixed Linux reference, including its four failed diagnostics."""
    from fractions import Fraction
    import hashlib
    import math

    require(report["system"] == "Linux" and report["blocks"] == 78, "wrong matrix")
    require((exitcode, report["ok"], report["status"]) == (1, False, "DIFFERENT"),
            "diagnostic changed, review history")
    baseline = Path(__file__).with_name("linux-cases.json").read_bytes().replace(b"\r\n", b"\n")
    pin = "aa964da27dbf7f0f9c82cc3e427f225f8232c5fe77167d9e8f9bba4980a3adf2"
    require(hashlib.sha256(baseline).hexdigest() == pin, "Linux pin")
    actual = json.dumps(report["cases"], ensure_ascii=False, sort_keys=True,
                        separators=(",", ":"), allow_nan=False).encode()+b"\n"
    require(actual == baseline, "Linux record or observation changed")
    base = Path(__file__).parents[1]/"scale_equivalence"/"windows-report.json"
    windows = json.loads(base.read_bytes())
    require(windows["ok"] is True and windows["status"] == "EXACT", "Windows archive")
    require(len(report["cases"]) == len(windows["cases"]) == 15, "missing case")
    mismatches = []
    for new,old in zip(report["cases"], windows["cases"], strict=True):
        for key in ("seed","n","block","independent_sha256","edges","ticks",
                    "bounds","prefix","final","saved_sha256"):
            require(new[key] == old[key], "decision or certificate changed at "+key)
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
        require(exitcode == 0, "numerical validation failed")
        require(report.get("ok") is True and report["system"] == "Linux" and
            report["blocks"] == 78 and len(report["cases"]) == 15 and
            all(c["ok"] and not c["issues"] for c in report["cases"]), "failed equivalence")
        require(report["status"] in ("EXACT", "EQUIVALENT_DECISIONS"), "unknown evidence state")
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
        tests = subprocess.run([sys.executable, "-m", "pytest", "-q", suite,
                                "--junitxml", str(path)])
        require(tests.returncode in (0,1), "test runner failed")
        # Rebuild independently on this host, even if all archived identities match.
        evidence = subprocess.run([sys.executable, "-B", "-m", "quality.scale_equivalence"],
                                  stdout=subprocess.PIPE)
        report = json.loads(evidence.stdout)
        for case in report.get("cases", []):
            print("P01-equivalence", json.dumps(case, separators=(",", ":")), flush=True)
        summary = {k:v for k,v in report.items() if k!="cases"}
        print("P01-summary", json.dumps(summary), flush=True)
        found = failures(path, suite)
        require(tests.returncode == int(bool(found)), "exit status contradicts report")
        reconcile(suite, found, report, evidence.returncode)
        if evidence.returncode:
            print("::warning::Four P01 cash ratios exceed the Windows ULP limit. Linux fixture identical.")
        text = (f"### P01 on Linux · {suite}\n\n"
                f"Actual pytest exit code **{tests.returncode}**, archived identity failures **{len(found)}**. "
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
