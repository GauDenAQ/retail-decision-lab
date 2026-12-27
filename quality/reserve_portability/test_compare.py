from copy import deepcopy
from math import inf, nan

import pytest

from . import compare as audit


@pytest.mark.parametrize("seed",range(4201,4211))
def test_population(seed):
    saved = audit.archived()[seed]["body"]
    proof = audit.check_inputs(seed,audit.generator.prepare(seed)[1],saved["input_hash"])
    assert set(proof) == set(audit.FIELDS)


@pytest.mark.parametrize("seed",[True,4201.,4200,4211,None])
def test_dev_only(seed):
    with pytest.raises(ValueError,match="Development"):
        audit.run(seed)


@pytest.mark.parametrize("field",["risk","activity","income","segment","old"])
def test_changed_profile(monkeypatch,field):
    w = audit.values(4201)
    w[field][0] += 1
    tag = audit.archived()[4201]["body"]["input_hash"]
    monkeypatch.setattr(audit,"values",lambda seed:w)
    with pytest.raises(ValueError):
        audit.check_inputs(4201,audit.fingerprint(w),tag)


@pytest.mark.parametrize("change",[
    ("count",2.),("count",True),("count",3),("x",inf),("x",nan),("x",.01),
    ("x",1),("other",1.),("x",[0]),("x",1. + 2*audit.LIMIT)
])
def test_tolerance_is_narrow(change):
    ref = {"methods":{"count":2,"x":1.}}
    case = deepcopy(ref)
    case["methods"].update([change])
    with pytest.raises(ValueError):
        audit.compare(case,ref)
    case = deepcopy(ref)
    case["methods"]["x"] += audit.LIMIT/10
    assert audit.compare(case,ref)[0] == 1


@pytest.mark.parametrize("field",["methods","plans","calibration","selected"])
def test_discrete_or_bounds(field):
    ref = audit.archived()[4201]["body"]
    changed = deepcopy(ref)
    if field=="methods":
        changed[field]["keep"]["event"] = 1
    if field=="plans":
        changed[field][1]["upper_k"] += 1e-10
    if field=="calibration":
        changed[field]["05"]["scalar"]["counts"][0] += 1
    if field=="selected":
        changed[field]["baseline"] = []
    with pytest.raises(ValueError):
        audit.compare(changed,ref)

def test_discrete_diagnostics_preserve_all_warnings():
    original = audit.archived()[4201]["body"]
    native = deepcopy(original)
    native["plans"][2]["picks"].pop()
    native["selected"]["conditional"] = []
    native["methods"]["conditional"]["event"] ^= 1
    native["calibration"]["05"]["conditional"]["counts"][0] += 1
    diff = audit.diagnose(original, native)
    assert diff["picks"] == [original["plans"][2]["key"]]
    assert diff["events"] == diff["selected"] == ["conditional"]
    assert not diff["same_calibration"]
    with pytest.raises(ValueError):
        audit.compare(native, original)


@pytest.mark.parametrize("change", ["money", "action", "event", "price", "calibration"])
def test_fixed_replay_rejects(change):
    saved = audit.archived()[4201]["body"]
    data, _ = audit.generator.prepare(4201)
    if change == "money":
        saved["methods"]["keep"]["worlds"]["base"]["score"] += 1
    if change == "action":
        saved["selected"]["conditional"] = []
    if change == "event":
        saved["methods"]["conditional"]["event"] ^= 1
    if change == "price":
        saved["plans"][0]["prices"][0] += 0.1
    if change == "calibration":
        saved["calibration"]["05"]["conditional"]["counts"][0] += 1
    saved["plans_hash"] = audit.seal.stamp(saved["plans"])
    saved["selected_hash"] = audit.seal.stamp(saved["selected"])
    with pytest.raises(ValueError):
        audit.certify_fixed(saved, data)
