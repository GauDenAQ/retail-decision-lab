"""Fast checks for pairing, CLI behavior, sensitivity calculations and audit logic."""

from copy import deepcopy
import io
import json
from statistics import mean
import zipfile

import pytest

from . import api, market, trial, analysis
from .__main__ import main, _unique


def test_live_and_saved_contract():
    r = api.example("spill")
    assert not api.audit(r)
    assert len(r["diagnostics"]["search"]["rounds"]) == 2
    assert main(["example", "spill"]) == 0
    assert main(["run", "--profile", "smoke", "--scenario", "base"]) == 0
    assert main(["run", "--seed", "-1"]) == 1
    with pytest.raises(ValueError):
        json.loads('{"fee":2,"fee":3}', object_pairs_hook=_unique)


def test_shared_information_and_independent_reuse(monkeypatch):
    slow, m, fs = trial._show_one("smoke", 19701, "slowdown", None)
    assert not m["reuse"]

    def deny(*args, **kwargs):
        pytest.fail("a second optimizer was run for an identical signal")

    monkeypatch.setattr(api, "decide", deny)
    cluster, mt, _ = trial._show_one("smoke", 19701, "cluster", slow)
    assert mt["reuse"] == 1
    trial._paired(cluster, slow, slow)
    assert market.digest(cluster["decisions"]) == market.digest(slow["decisions"])
    tamper = deepcopy(cluster)
    tamper["decisions"]["candidate"]["expected"] += 1
    with pytest.raises(ValueError):
        trial._paired(tamper, slow, slow)
    rows = analysis.flatten(slow, fs)
    assert len(rows) == 5 and rows[3]["policy"] == "screen"
    interim = {k: str(v) for k, v in mt.items()}
    case = ("smoke", 19701, "cluster")
    trial._check_timing(interim, case)
    with pytest.raises(ValueError):
        trial._check_timing(dict(interim, total_s="0.0"), case)


def test_aggregate_means_pairing_and_fees():
    x = [dict(profile="small", seed=s, scenario="base", input_hash=str(s),
              score=s - 19715, late_fee=1) for s in market.DEVELOPMENT]
    y = [dict(q, score=0, late_fee=0) for q in x]
    d = analysis.contrast(x, y)
    assert [d[k] for k in ("wins", "ties", "losses")] == [15, 1, 14]
    assert d["mean"] == mean(q["score"] for q in x) == .5
    assert analysis.contrast(x, y, waive="late_fee")["mean"] == 1.5
    with pytest.raises(ValueError):
        analysis.contrast(x, y[::-1])
    with pytest.raises(ValueError):
        analysis.contrast(x[:-1], y)
    with pytest.raises(ValueError):
        analysis.summarize([])


def test_in_memory_archive_and_case_identity():
    sample = api.run(19701, "base", "smoke")
    buf = io.BytesIO()
    case = ("smoke", 19701, "base")
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(trial._name(*case), market.encode(sample) + b"\n")
        z.writestr("smoke-19701-cluster.json", market.encode(sample) + b"\n")
    with zipfile.ZipFile(buf) as z:
        assert trial._read(z, case) == sample
        with pytest.raises(ValueError):
            trial._read(z, ("smoke", 19701, "cluster"))
        with pytest.raises(ValueError):
            trial._inventory(z)


def test_trace_rejects_altered_moves_and_claims():
    sample = api.example("spill")
    search = sample["diagnostics"]["search"]
    assert search["accepted"] == 1
    changes = search["rounds"][0]
    changes["move"][0][1] = [1, 0]
    assert api.audit(sample)
    sample = api.example("deadline")
    ref = sample["diagnostics"]["nominal"]
    ref["lp"] = "empty"
    assert api.audit(sample)
