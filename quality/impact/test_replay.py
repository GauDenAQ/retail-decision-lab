"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

from copy import deepcopy
import json
import math

import pytest

from quality.impact import replay as r


def small():
    moments = dict(conditional_sd_of_mean_k=132.71779738958264,
                   standardized_error=-0.4793915904166671,
                   mean_active_rows=59.04, max_identity_error_k=0.0)
    return dict(n=100, environments={k: dict(moment_check=moments.copy())
                                     for k in ("future", "shock", "null")},
                primary=dict(low=-94.41, high=-39.30), outcome="negative")


def future(obj):
    return obj["environments"]["future"]["moment_check"]


def test_pinned_inputs_and_outputs():
    seeds, files = r.references()
    assert len(seeds) == 100
    assert len(files[".jsonl"].splitlines()) == 100
    assert len(files[".csv"].splitlines()) == 1501
    assert r.compare_outputs(files, files) == []


@pytest.mark.parametrize("target", ["FREEZE.json", "allocate.py", "development.csv",
                                    "confirmation.csv", "confirmation.jsonl", "confirmation.json"])
def test_modified_original_rejected_before_regeneration(target, monkeypatch):
    read = r.lf

    def changed(path):
        raw = read(path)
        if path.name == target:
            if target == "confirmation.json":
                summary = json.loads(raw)
                v = future(summary)
                v[r.FIELDS[0]] = math.nextafter(v[r.FIELDS[0]], math.inf)
                return r.pretty(summary)  # Even an allowed field cannot change in the stored original.
            return raw + b" "
        return raw

    monkeypatch.setattr(r, "lf", changed)
    monkeypatch.setattr(r, "regenerate", lambda _: pytest.fail("experiment on invalid reference"))
    with pytest.raises(ValueError):
        r.check()


def test_mutation_detected_on_second_read(monkeypatch):
    # Simulate a local modification during regeneration without writing files.
    seeds, values = r.references()
    reads = iter(((seeds, values), (seeds, dict(values, extra=b"unexpected"))))
    monkeypatch.setattr(r, "references", lambda: next(reads))
    monkeypatch.setattr(r, "regenerate", lambda seen: values if seen == seeds else None)
    with pytest.raises(ValueError, match="during replay"):
        r.check()


@pytest.mark.parametrize("keys", [r.FIELDS, r.FIELDS[:1], r.FIELDS[1:]])
def test_adjacent_float_differences_are_explicit(keys):
    base = small()
    other = deepcopy(base)
    for name in keys:
        future(other)[name] = math.nextafter(future(other)[name], math.inf)
    changes = r.compare_summary(r.pretty(base), r.pretty(other))
    assert [x["path"] for x in changes] == ["environments.future.moment_check." + k for k in keys]
    for d in changes:
        assert 0 < d["absolute_delta"] == abs(d["reference"] - d["replay"]) <= 1e-12


def test_absolute_bound_zero_relative_tolerance():
    old = small()
    future(old)["standardized_error"] = 0.0
    other = deepcopy(old)
    future(other)["standardized_error"] = 1e-12
    assert len(r.compare_summary(r.pretty(old), r.pretty(other))) == 1
    future(other)["standardized_error"] = math.nextafter(1e-12, math.inf)
    with pytest.raises(ValueError):
        r.compare_summary(r.pretty(old), r.pretty(other))
    future(old)["conditional_sd_of_mean_k"] = 1e12
    new = deepcopy(old)
    future(new)["conditional_sd_of_mean_k"] = math.nextafter(1e12, 0.0)
    with pytest.raises(ValueError):
        r.compare_summary(r.pretty(old), r.pretty(new))


@pytest.mark.parametrize("value", [None, True, 0, "0.0", float("inf"), float("-inf"), float("nan")])
def test_bad_types_even_in_allowed_path(value):
    old = small()
    future(old)["standardized_error"] = 0.0
    new = deepcopy(old)
    future(new)["standardized_error"] = value
    # Use the permissive standard encoder to inject illegal non-finite JSON.
    raw = (json.dumps(new, sort_keys=True, indent=2) + "\n").encode()
    with pytest.raises(ValueError):
        r.compare_summary(r.pretty(old), raw)


@pytest.mark.parametrize("field", ["primary", "n", "shock", "null", "other", "sign", "extra",
                                   "missing", "wording", "spacing", "duplicate"])
def test_no_other_change_even_with_both_exceptions(field):
    before, after = small(), small()
    for key in r.FIELDS:
        future(after)[key] = math.nextafter(future(after)[key], 0.0)
    if field == "primary":
        after["primary"]["high"] = math.nextafter(after["primary"]["high"], math.inf)
    elif field == "n":
        after["n"] = 100.0
    elif field in ("shock", "null"):
        moment = after["environments"][field]["moment_check"]
        moment["standardized_error"] = math.nextafter(moment["standardized_error"], 0.0)
    elif field == "other":
        future(after)["mean_active_rows"] = math.nextafter(59.04, 0.0)
    elif field == "sign":
        future(after)["max_identity_error_k"] = -0.0
    elif field == "extra":
        after["standardized_error"] = 0.0
    elif field == "missing":
        del after["n"]
    elif field == "wording":
        after["outcome"] = "positive"
    raw = r.pretty(after)
    if field == "spacing":
        raw += b" "
    elif field == "duplicate":
        raw = raw.replace(b'"n": 100,', b'"n": 100, "n": 100,')
    with pytest.raises(ValueError):
        r.compare_summary(r.pretty(before), raw)


@pytest.mark.parametrize("ext", [".csv", ".jsonl"])
def test_logs_have_no_tolerance(ext):
    payload = {".json": r.pretty(small()), ".jsonl": b'{"a":1.0}\n', ".csv": b"a\n1.0\n"}
    changed = dict(payload)
    changed[ext] = payload[ext].replace(b"1.0", b"1.0000000000000002")
    with pytest.raises(ValueError, match="replayed confirmation"):
        r.compare_outputs(payload, changed)


def test_cli_no_write_or_extra_arguments(monkeypatch, capsys):
    monkeypatch.setattr(r, "check", lambda: pytest.fail("invalid command executed"))
    for args in ([], ["--write"], ["--che"], ["--check", "--check"], ["--check", "--out=x"]):
        assert r.main(args) == 1
        o = json.loads(capsys.readouterr().out)
        assert o["verified"] is False and o["notice"] == r.NOTICE
