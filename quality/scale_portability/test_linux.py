"""The transported checks are additional checks, not a generic failure list."""
import json
from pathlib import Path
import pytest
from .linux import B, D, S, failures, parse, reconcile


def sample():
    r = json.loads((Path(__file__).parents[1]/"scale_equivalence/windows-report.json").read_bytes())
    r["system"] = "Linux"
    return r


def equivalent_sample():
    """Use the observed 1k, seed 17 transport difference inside the float budget."""
    report = sample()
    cases = parse(Path(__file__).with_name("linux-cases.json").read_bytes())
    index, = (i for i, c in enumerate(cases) if (c["seed"],c["n"]) == (17,1000))
    changed = cases[index]
    assert changed["ok"] and not changed["exact_record"]
    report["cases"][index] = changed
    report.update(status="EQUIVALENT_DECISIONS", exact_records=14)
    return report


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
    report = equivalent_sample()
    first, = (c for c in report["cases"] if (c["seed"],c["n"]) == (17,1000))
    reconcile("research",[D],report)
    for failure in ([],[D,"new"],["new"]):
        with pytest.raises(ValueError):
            reconcile("research",failure,report)
    first["issues"].append("changed ticks")
    with pytest.raises(ValueError):
        reconcile("research",[D],report)


@pytest.mark.parametrize("source,expected", [(sample, []), (equivalent_sample, [D])])
@pytest.mark.parametrize("fault", [
    "duplicate", "missing case", "missing ticks", "null ticks", "wrong tick",
    "float tick", "missing winner", "price instead of bound", "extra tick",
    "changed independent", "missing observation", "duplicate block",
    "float block", "bad trace", "wrong aggregate", "false exact",
])
def test_all_success_paths_recheck_case_panel(source,expected,fault):
    data = source()
    cases = data["cases"]
    row = cases[0]
    if fault == "duplicate":
        cases[0] = cases[1]
    elif fault == "missing case":
        cases.pop()
    elif fault == "missing ticks":
        del row["ticks"]
    elif fault == "null ticks":
        row["ticks"] = None
    elif fault == "wrong tick":
        row["ticks"]["pooled"] += 1
    elif fault == "float tick":
        row["ticks"]["pooled"] = float(row["ticks"]["pooled"])
    elif fault == "missing winner":
        del row["prefix"]["winner"]
    elif fault == "price instead of bound":
        row["bounds"]["nested"] = row["ticks"]["pooled"]
    elif fault == "extra tick":
        row["ticks"]["other"] = 0
    elif fault == "changed independent":
        row["independent_sha256"] = "0"*64
    elif fault == "missing observation":
        row["observations"].pop()
    elif fault == "duplicate block":
        row["observations"][1] = row["observations"][0]
    elif fault == "float block":
        row["observations"][0]["start"] = 0.0
    elif fault == "bad trace":
        row["trace"]["head"] = "0"*64
    elif fault == "wrong aggregate":
        data["exact_records"] -= 1
    elif fault == "false exact":
        row["exact_record"] = False
    else:
        raise AssertionError(fault)
    with pytest.raises(ValueError):
        reconcile("research",expected,data)


def test_duplicate_keys_or_nonfinite_are_not_json_evidence():
    for raw in (b'{"cases":[{"ticks":null,"ticks":{}}]}',
                b'{"ticks":{"v0":1,"v0":1}}', b'{"bad":NaN}', b'[Infinity]', b'[1e400]'):
        with pytest.raises(ValueError):
            parse(raw)


def test_approximate_status_requires_actual_drift():
    with pytest.raises(ValueError):
        reconcile("research",[],dict(sample(),status="EQUIVALENT_DECISIONS"))
    with pytest.raises(ValueError):
        reconcile("research",[D],dict(equivalent_sample(),status="EXACT"))


def test_registered_within_budget_differences_remain_usable():
    # Exercise the branch on a synthetic combination of the per-case receipts,
    # not a new numerical result. Only use Linux rows with no rejected changes.
    data = sample()
    linux = parse(Path(__file__).with_name("linux-cases.json").read_bytes())
    data["cases"] = [new if new["ok"] else old
                     for new, old in zip(linux, data["cases"], strict=True)]
    data.update(status="EQUIVALENT_DECISIONS", exact_records=9, exact_observations=72)
    reconcile("research",[D],data)
    changed = next(r for r in data["cases"] if r["float_changes"])
    changed["float_changes"][0]["live"] += 1
    with pytest.raises(ValueError):
        reconcile("research",[D],data)


@pytest.mark.parametrize("key,message", [
    (B+"test_full_independent_scan", "ValueError: v0 replay price"),
    (S+"test_all_archived_streams", "ValueError: rebuilt observations"),
    (S+"test_original_and_extended_runs", "ValueError: RDL-126 compatibility"),
])
def test_require_named_exception_line(tmp_path,key,message):
    xml = tmp_path/"status.xml"
    module,name = key.rsplit(".",1)
    for entry in (message,message+" not applicable"):
        xml.write_text(f'<testsuite><testcase classname="{module}" name="{name}">'
                       f'<failure>details\nE      {entry}\n</failure></testcase></testsuite>')
        if entry == message:
            assert failures(xml,"quality") == [key]
        else:
            with pytest.raises(ValueError):
                failures(xml,"quality")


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


def test_same_platform_exact_or_fail():
    from .linux import linux_snapshot
    cases = json.loads(Path(__file__).with_name("linux-cases.json").read_bytes())
    r = dict(system="Linux",blocks=78,cases=cases,ok=False,status="DIFFERENT")
    assert linux_snapshot(r,1) == "LINUX_SNAPSHOT_EXACT"
    with pytest.raises(ValueError):
        linux_snapshot(dict(r, exact_records=15, exact_observations=78),1)
    reconcile("research",[D],r,1)
    with pytest.raises(ValueError):
        reconcile("research",[],r,1)
    for k in ("live_sha256","independent_sha256","ticks","issues","bounds","final","observations"):
        row = {**cases[0],k:None}
        with pytest.raises(ValueError):
            linux_snapshot({**r,"cases":[row]+cases[1:]},1)
    with pytest.raises(ValueError):
        linux_snapshot(r,0)
