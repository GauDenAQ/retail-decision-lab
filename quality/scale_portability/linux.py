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


def reconcile(suite, found, report):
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
        require(report["status"] == "EQUIVALENT_DECISIONS", "exact history contradicted")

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
        evidence.check_returncode()
        found = failures(path, suite)
        require(tests.returncode == int(bool(found)), "exit status contradicts report")
        reconcile(suite, found, report)
        text = (f"### P01 on Linux · {suite}\n\n"
                f"Actual pytest exit code **{tests.returncode}**, archived identity failures **{len(found)}**. "
                f"Independent comparison **{report['status']}**. "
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
