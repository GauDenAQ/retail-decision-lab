"""Published rows only. Corrupt copies in memory. Never write a fixture."""
from copy import deepcopy
from io import BytesIO
import json
import subprocess
import sys

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from .. import NOTICE
from . import api
from .__main__ import run
from .contract import LIMIT, decode, published


@pytest.fixture(scope="module",autouse=True)
def threads():
    with threadpool_limits(limits=1):
        yield


@pytest.fixture(scope="module")
def original():
    return published(4501)


@pytest.mark.parametrize("path,value", [
    ("menu.base.dated.score_k", 1e8),
    ("bridge.methods.dated.score_k", 1e8),
    ("menu.plans.dated.price.unknown", 42),
    ("menu.plans.dated.rows.0.fee", -1),
    ("menu.plans.bucket.rows.0.group", False),
    ("menu.plans.bucket.price.charges.0", -1e-15),
    ("menu.plans.dated.price.fraction.0", float("nan")),
    ("main.decisions.bucket.rows.0.bp", 20.),
    ("main.seed", True),
    ("bridge.seed", 4502),
    ("extra", None),
])
def test_wrong_fields_never_reach_measure(original, path, value, monkeypatch):
    case = deepcopy(original)
    location = case
    *parts, field = path.split(".")
    for key in parts:
        location = location[int(key) if key.isdigit() else key]
    location[int(field) if field.isdigit() else field] = value
    monkeypatch.setattr(api, "_legacy_measure", lambda *_: pytest.fail("untrusted witness"))
    with pytest.raises(ValueError):
        api.verify_case(case)


def test_forgery_in_both_ledgers_or_missing_witness(original):
    case = deepcopy(original)
    case["bridge"]["methods"]["dated"]["score_k"] = 1e8
    case["menu"]["base"]["dated"]["score_k"] = 1e8
    with pytest.raises(ValueError):
        api.verify_case(case)
    case = deepcopy(original)
    case["menu"]["plans"]["dated"]["price"].pop("fraction")
    with pytest.raises(ValueError):
        api.verify_case(case)


def test_recompute_even_if_seals_and_two_ledgers_agree(original, monkeypatch):
    # Simulate corrupted upstream evidence and an untrustworthy first scorer.
    case = deepcopy(original)
    case["bridge"]["methods"]["dated"]["score_k"] = 1e8
    case["menu"]["base"]["dated"]["score_k"] = 1e8
    monkeypatch.setattr(api, "published", lambda _: case)
    monkeypatch.setattr(api, "_legacy_measure", lambda *_: case["menu"])
    with pytest.raises(ValueError, match="dated.score_k"):
        api.verify_case(case)


@pytest.mark.parametrize("bad",[True,-1e-300,float("inf"),float("-inf"),float("nan"),"2",None])
def test_reject_buffer(bad):
    with pytest.raises(ValueError):
        api.bridge(np.zeros((1,2)), np.array([1.,0.]), bad)


def test_ledger_domain_and_integer_underflow():
    valid = np.array([[5,0,0],[1,0,0]],dtype=np.uint32)
    need = np.array([3,1,0],dtype=np.uint32)
    result = api.bridge(valid,need,1)
    assert result == dict(bridge_k=1.5, gap_k=.5, tail90_k=1., days_short=.5,
                          breach_rate=.5, shortage_k_days=.5)
    for bad in (np.array([0.,-1.,0.]), np.array([1.,np.inf,0.]), np.array([np.nan,1.,0.]),
                np.array([0.,1.,1.]), np.array([False,True,False]), np.array([1.,0.])):
        with pytest.raises(ValueError):
            api.bridge(valid,bad,0.)
    for bad in (valid[:0],valid.astype(bool),-valid.astype(float),
                np.array([[1.,0.,1.]]),np.full((1,3),np.inf)):
        with pytest.raises(ValueError):
            api.bridge(bad,need,0.)


@pytest.mark.parametrize("text",[b'{"bp":1,"bp":2}',b'{"x":{"bp":1,"bp":1}}',b'NaN',
                                  b'Infinity',b'1e999',b'-1e-999',b'0.99999999999999999',
                                  b'\xff',b'{} {}',pytest.param(b' '*(LIMIT+1),id='oversize')])
def test_strict_input(text):
    with pytest.raises(ValueError):
        run(["verify","250"],BytesIO(text))


@pytest.mark.parametrize("args",[["verify","0","250"],["example","4501","0","0"],
                                 ["example","4501","-1"],["check","4501"],["export","-1"]])
def test_unexpected_arguments(args):
    with pytest.raises(ValueError):
        run(args,BytesIO())


def test_unchanged_and_no_cached_score(original):
    before = deepcopy(original)
    result = api.verify_case(original)
    assert original == before and result["notice"] == NOTICE
    for name, r in result["methods"].items():
        assert r["score_k"] == pytest.approx(original["menu"]["base"][name]["score_k"],abs=1e-7)
        assert r["score_vs_keep_k"] == r["score_k"]
    with pytest.raises(ValueError):
        api.verify_case(original,False)


def test_cli_round_trip():
    cmd = [sys.executable,"-B","-X","utf8","-m","research.funding_stress.verified"]
    def call(args,data=b"",code=0):
        r = subprocess.run(cmd+args,input=data,capture_output=True,timeout=45)
        assert r.returncode==code, (r.stderr,r.stdout[:256])
        return decode(r.stdout)
    case = call(["export","4501"])
    result = call(["verify","250"],json.dumps(case).encode())
    assert result==call(["example","4501","250"])
    assert result["dated_minus_bucket_k"]["fixed"]==pytest.approx(7737.30614482,abs=1e-6)
    assert result["dated_minus_bucket_k"]["full"]==pytest.approx(-4102.71132277,abs=1e-6)
    case["menu"]["base"]["dated"]["score_k"]=1e8
    failure=call(["verify","250"],json.dumps(case).encode(),1)
    assert failure["notice"]==NOTICE and "score_k" in failure["error"]



def test_drop_in_replacements(original):
    old, new = original["main"], original["menu"]
    assert api.measure(old,new["plans"]) == new
    good = api.one(old,new)
    for name, row in original["bridge"]["methods"].items():
        assert good["methods"][name] == pytest.approx(row,abs=1e-6)
    bad = deepcopy(new)
    bad["base"]["dated"]["score_k"] = 1e8
    with pytest.raises(ValueError,match="score_k"):
        api.one(old,bad)
    for which in ("row","price"):
        extra = deepcopy(new["plans"])
        if which=="row":
            extra["dated"]["rows"][0]["fee"] = -1
        else:
            extra["dated"]["price"]["unknown"] = 42
        with pytest.raises(ValueError,match="Sai trường"):
            api.measure(old,extra)
