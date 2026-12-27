"""Focused tests on locked cases. The CLI covers all nine twice."""
from copy import deepcopy
import hashlib
import json
import math

import pytest

from research.stream_bound import KEYS, audit, trial
from . import guard, replay
from .diff import compare, encode

FIRST = KEYS[0]


@pytest.fixture(scope="module")
def line():
    return replay.locked_lines()[0]


def test_first_two_runs_and_three_certificates(line):
    row = replay.replay(FIRST, line)
    assert row["validated"] == 3
    assert row["observed_blocks"] == 4*7
    assert row["saved_sha256"] == hashlib.sha256(line).hexdigest()
    assert row["live_sha256"] == row["replay2_sha256"]
    assert row["exact"] == (row["saved_sha256"] == row["live_sha256"])


@pytest.mark.parametrize("target", ["latent", "scorer", "missing", "extra", "alias", "caught"])
def test_observation_barrier(target):
    stream = trial.stream
    before = (stream.model.evaluate, stream.build_block)

    def simulate():
        for start in range(0, 1000, 250):
            pair = stream.build_block(start, 250, 17, 50)
            if target == "latent":
                pair[1]
            if target == "alias":
                pair[False]
            if target == "scorer":
                stream.model.evaluate()
            if target == "caught":
                try:
                    pair[1]
                except ValueError:
                    pass
            if target == "extra":
                pair[0]
            if target != "missing":
                pair[0]

    with pytest.raises(ValueError):
        guard.guarded(FIRST, 1, simulate)
    assert before == (stream.model.evaluate, stream.build_block)


def test_refuse_an_unlisted_case_before_read(monkeypatch, line):
    def fail(*args, **kwargs):
        pytest.fail("read outside approved set")
    monkeypatch.setattr(trial.stream, "build_block", fail)
    with pytest.raises(ValueError):
        replay.replay((17, 1000, 251), line)


def test_cross_pass_and_cross_audit_input_drift(monkeypatch):
    original = trial.stream.build_block
    calls = 0

    def varied(*args, **kwargs):
        nonlocal calls
        calls += 1
        data = original(*args, **kwargs)[0]
        if calls > 4:
            data["consent"][0] = not data["consent"][0]
        return (data,)

    monkeypatch.setattr(trial.stream, "build_block", varied)
    with pytest.raises(ValueError, match="observed block drift"):
        guard.guarded(FIRST, 2, lambda: [trial.observed(i, 250, 17)
                                         for i in [0, 250, 500, 750]*2])


def test_strict_backend_and_byte_checks(line):
    original = audit.read(line.decode("utf8"))
    row = compare(original, original)
    row.update(deterministic=True, validated=3)
    records = [row]*9
    ok = dict(user_api="blas", internal_api="openblas", architecture="Haswell", num_threads=1)
    wrong = dict(ok, architecture="Nehalem")
    assert replay.classify(records, [ok, ok], True)["ok"]
    for libs in ([], [wrong], [ok, wrong], [dict(ok, internal_api="other")]):
        strict = replay.classify(records, libs, True)
        assert not strict["ok"] and strict["warning"]
        native = replay.classify(records, libs, False)
        assert native["ok"] and native["warning"]
    with pytest.raises(ValueError):
        replay.classify(records, [dict(ok, num_threads=2)], False)
    with pytest.raises(ValueError):
        replay.classify(records[:-1], [ok], False)
    new = deepcopy(original)
    new["v0_float_k"]["objective"] = math.nextafter(new["v0_float_k"]["objective"], 0)
    changed = compare(original, new)
    changed.update(deterministic=True, validated=3)
    records = [changed]+records[1:]
    native = replay.classify(records, [ok, ok], False)
    assert native["exact_cases"] == 8 and native["status"] == "NATIVE_DRIFT"
    assert native["ok"] and native["warning"]
    assert native["changed_picks"] == native["changed_gaps"] == 0
    strict = replay.classify(records, [ok, ok], True)
    assert not strict["ok"] and strict["status"] == "REFERENCE_MISMATCH"


def test_signed_and_membership_diffs_are_not_index_shifts(line):
    # Comparator unit test only. Neither synthetic mutation is a valid certificate.
    original = audit.read(line.decode("utf8"))
    new = deepcopy(original)
    block = new["blocks"][0]
    block["prices"]["shared"][3] += 4
    block["prices"]["nested"][3] -= 15
    index = block["picks"]["v0"].pop(0)
    new["prefix"]["gap_vnd"] -= 9
    new["bounds"]["shared"] -= 23
    result = compare(original, new)
    assert result["differences"]["prices"]["most_negative"]["delta"] == -15
    assert result["differences"]["prices"]["most_positive"]["delta"] == 4
    assert result["picks"]["v0"] == dict(removed=1, added=0, first_removed=dict(start=0, offer=index))
    assert result["prefix"]["delta"]["gap_vnd"] == -9
    assert result["bounds_delta_vnd"]["shared"] == -23
    assert audit.audit(new)


def test_do_not_relax_validation_of_a_live_result(line, monkeypatch):
    real = trial.run

    def changed(*args):
        obj = real(*args)
        obj["blocks"][0]["terms"]["nested"] -= 1
        return obj

    monkeypatch.setattr(trial, "run", changed)
    with pytest.raises(ValueError, match="dual residual"):
        replay.replay(FIRST, line)


def test_even_one_ulp_of_nondeterminism_fails(line, monkeypatch):
    real = trial.run
    calls = 0

    def changed(*args):
        nonlocal calls
        calls += 1
        obj = real(*args)
        if calls == 2:
            u = obj["v0_float_k"]
            u["objective"] = math.nextafter(u["objective"], 0)
        return obj

    monkeypatch.setattr(trial, "run", changed)
    with pytest.raises(ValueError, match="non-deterministic"):
        replay.replay(FIRST, line)


def test_manifest_and_archive_digest_pin(monkeypatch):
    for attr in ("MANIFEST", "ARCHIVE"):
        with monkeypatch.context() as m:
            m.setattr(replay, attr, "0"*64)
            for mode in (False, True):
                result = replay.diagnose(mode)
                assert result["status"] == "ERROR" and not result["ok"]
                assert not result["rows"] and "unexpected" in result["warning"]


def test_same_semantics_do_not_imply_same_bytes(line):
    raw = audit.read(line.decode("utf8"))
    reordered = json.loads(json.dumps(raw, sort_keys=True))
    assert audit.same(raw, reordered) and encode(raw) != encode(reordered)
    assert compare(raw, reordered)["differences"] == {"serialization": {"count": 1}}
