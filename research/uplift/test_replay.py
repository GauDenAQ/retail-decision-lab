"""Regression tests for strict replay, paired rows and commitment handling.

Only synthetic fixtures in an isolated subdirectory. No confirmation batch access.
"""

from copy import deepcopy
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from . import DEVELOPMENT, METHODS, NOTICE, SCENES, api, study
from .analysis import describe, summarize, tabular
from .api import audit, canonical, fingerprint, run


@pytest.fixture(scope="module")
def records():
    return [run(8801), run(8802)]


def test_complete_record_and_common_decisions(records):
    a = records[0]
    audit(json.loads(canonical(a)))
    assert set(a["environments"]) == set(SCENES)
    assert set(a["actions"]) == set(METHODS)
    assert a["notice"] == NOTICE
    for name, act in a["actions"].items():
        assert len(act) == a["inputs"]["n"] and set(act) <= set("012")
        cost = 4 * act.count("1") + 12 * act.count("2")
        assert cost <= a["inputs"]["budget_k"]
        forecasts = []
        for env in a["environments"].values():
            q = env["methods"][name]
            assert q["cost_k"] == cost
            assert q["score_k"] <= env["truth_bound_k"] + 1e-8
            forecasts.append(q["forecast_k"])
        assert len(set(forecasts)) == 1
        null = a["environments"]["null"]["methods"][name]
        assert null["score_k"] == null["realized_k"] == -cost
        assert null["harmed"] == null["helped"] == null["lost"] == 0
        assert null["nonpositive"] == null["uncovered"] == null["contacts"]


@pytest.mark.parametrize(
    "text", ['{"seed":8802,"seed":8801}', '{"x":{"n":1,"n":1}}', '{"n":NaN}', '{"n":1e999}']
)
def test_posted_records_have_unambiguous_finite_fields(text):
    with pytest.raises(ValueError):
        api.parse_record(text)


@pytest.mark.parametrize("part", ["aipw", "decision", "weights", "phase"])
def test_replay_rejects_edits_even_after_rehash(records, part):
    a = deepcopy(records[0])
    if part == "aipw":
        a["environments"]["future"]["methods"]["R"]["aipw_k"] += 1.0
    elif part == "weights":
        a["fit"]["weights"]["T"]["8"][1][-1] += 0.1
    elif part == "phase":
        a["inputs"]["validation_log"]["last"] = 20
    else:
        a["actions"]["R"] = a["actions"]["none"]
    a["frozen_sha256"] = fingerprint(
        {k: a[k] for k in ("inputs", "fit", "actions", "opt_vnd", "forecasts_sha256")}
    )
    with pytest.raises(ValueError):
        audit(a)


def test_scoring_may_not_mutate_a_live_forecast(monkeypatch):
    original = api.assess

    def alter(plan, *args):
        value = original(plan, *args)
        plan.forecasts["T"][0, 1] *= 0.7
        return value

    monkeypatch.setattr(api, "assess", alter)
    with pytest.raises(ValueError, match="Scalar|record"):
        run(8802)


def test_paired_statistics_and_exact_cohort(records):
    d = describe([-1.0, 0.0, 1.0])
    assert d["sd"] == 1 and d["mean"] == 0
    assert d["high"] == pytest.approx(2.4841377117)
    assert d["low"] == -d["high"]
    assert d["wins"] == d["ties"] == d["losses"] == 1
    d = describe([1.0, 1.0, 1.0])
    assert d["high"] == d["low"] == 1
    rows = list(csv.DictReader(StringIO(tabular(records))))
    assert len(rows) == 2 * 3 * 5
    assert all(q["notice"] == NOTICE for q in rows)
    batch = summarize(records, "development", (8801, 8802))
    assert batch["outcome"] == "exploration"
    for phase in ("confirmation", "unrecognized"):
        with pytest.raises(ValueError):
            summarize(records, phase, (8801, 8802))
    with pytest.raises(ValueError):
        summarize(records, "development", (8801.0, 8802.0))
    totals = {int(row["seed"]): {} for row in rows}
    for row in rows:
        if row["environment"] == "future":
            totals[int(row["seed"])][row["method"]] = float(row["score_k"])
    assert batch["primary"]["mean"] == sum(q["R"] - q["T"] for q in totals.values()) / 2
    for ids in ((8801,), (8801, 8801), (8802, 8801)):
        with pytest.raises(ValueError):
            summarize(records, "development", ids)


def test_plan_parser_rejects_reused_and_malformed_seed_sets():
    # Format-only tiny values. No synthetic seed from this fixture is ever run.
    for bad in (
        [0] * 100,
        list(range(1, 100)),
        list(range(1, 100)) + [True],
        list(range(1, 100)) + [DEVELOPMENT[0]],
        list(range(1, 100)) + [2**32],
        list(range(1, 100)) + [1],
        list(range(1, 100)) + [125.0],
        {"seeds": []},
    ):
        raw = canonical(bad).encode()
        with pytest.raises(ValueError):
            study.parse_plan(raw, sha256(raw).hexdigest())
    raw = canonical(list(range(1, 101))).encode()
    assert study.parse_plan(raw, sha256(raw).hexdigest()) == tuple(range(1, 101))
    with pytest.raises(ValueError):
        study.parse_plan(raw + b"\n", sha256(raw).hexdigest())
    with pytest.raises(ValueError):
        run(1)


@pytest.fixture
def sandbox(monkeypatch):
    # Mock the committed metadata. Never touch a real freeze file.
    with TemporaryDirectory(dir=study.ROOT) as workspace:
        root = Path(workspace)
        monkeypatch.setattr(study, "ROOT", root)
        monkeypatch.setattr(study, "LOCK", root / "FREEZE.json")
        monkeypatch.setattr(study, "sources", lambda: {"fake.py": "a" * 64})
        outputs = {}
        for suffix in (".jsonl", ".csv"):
            p = root / ("development" + suffix)
            p.write_text("fake", encoding="utf-8")
            outputs[suffix] = study.sha_lf(p)
        details = dict(
            source_sha256=fingerprint(study.sources()),
            phase="development",
            n=len(DEVELOPMENT),
            outputs=outputs,
        )
        (root / "development.json").write_text(canonical(details), encoding="utf-8")
        yield root


def test_stale_freeze_fails_before_opening_any_plan(sandbox, monkeypatch):
    study.freeze("a" * 64)
    assert study.verify_freeze() == "a" * 64
    with pytest.raises(FileExistsError):
        study.freeze("b" * 64)
    with pytest.raises(ValueError):
        study.cohort("development", sandbox / "unused")
    monkeypatch.setattr(study, "sources", lambda: {"fake.py": "b" * 64})
    with pytest.raises(ValueError, match="stale"):
        study.cohort("confirmation", sandbox / "does-not-exist")


def test_corrupt_evidence_is_not_overwritten(sandbox):
    study.freeze("b" * 64)
    p = sandbox / "development.csv"
    p.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError):
        study.verify_freeze()
    with pytest.raises(ValueError):
        study._save("development", {".csv": "correct"}, True, {})
    assert p.read_text(encoding="utf-8") == "changed"


def test_changed_source_during_computation_is_detected_before_export(sandbox, monkeypatch, records):
    hashes = {"fake.py": "a" * 64}

    def altered(seed):
        hashes["fake.py"] = "b" * 64
        return records[seed - 8801]

    monkeypatch.setattr(study, "sources", lambda: hashes.copy())
    monkeypatch.setattr(study, "DEVELOPMENT", (8801, 8802))
    monkeypatch.setattr(study, "_experiment", altered)
    with pytest.raises(ValueError, match="changed"):
        study.batch("development", None, True)
    assert (sandbox / "development.csv").read_text(encoding="utf-8") == "fake"
