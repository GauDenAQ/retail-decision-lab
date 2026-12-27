"""The transported checks are additional checks, not a generic failure list."""
import json
from pathlib import Path
import pytest
from .linux import D, failures, reconcile


def sample():
    r = json.loads((Path(__file__).parents[1]/"scale_equivalence/windows-report.json").read_bytes())
    r["system"] = "Linux"
    return r


def test_exact_rejects_drift():
    report = sample()
    reconcile("research", [], report)
    reconcile("quality", [], report)
    with pytest.raises(ValueError):
        reconcile("research", [D], report)
    report["ok"] = False
    with pytest.raises(ValueError):
        reconcile("research", [], report)


def test_evidence_required():
    report = sample()
    report["status"] = "EQUIVALENT_DECISIONS"
    first, = (c for c in report["cases"] if (c["seed"],c["n"]) == (17,1000))
    first["float_changes"] = [dict(path="final.v0_float_k.prices[3]", within_budget=True)]
    reconcile("research",[D],report)
    for failure in ([],[D,"new"],["new"]):
        with pytest.raises(ValueError):
            reconcile("research",failure,report)
    first["issues"].append("changed ticks")
    with pytest.raises(ValueError):
        reconcile("research",[D],report)


def test_unnamed_failure_never_matches(tmp_path):
    xml = tmp_path/"status.xml"
    for bad in ("<error/>","<failure/>","<failure>ValueError: rebuilt observations</failure>"):
        xml.write_text('<testsuite><testcase name="x">'+bad+"</testcase></testsuite>")
        with pytest.raises(ValueError):
            failures(xml,"quality")


def test_actual_identity_must_be_the_failed_assertion(tmp_path):
    xml = tmp_path/"status.xml"
    mod,name = D.rsplit(".",1)
    for failure,ok in (("AssertionError: forbidden scorer",False),
                       ("assert audit.same(trial.run(*KEYS[0]),first)\nAssertionError: assert False",True)):
        xml.write_text(f'<testsuite><testcase classname="{mod}" name="{name}"><failure>{failure}'
                       '</failure></testcase></testsuite>')
        if ok:
            assert failures(xml,"research") == [D]
        else:
            with pytest.raises(ValueError):
                failures(xml,"research")
