"""Small in-memory fixtures. The public confirmation archive is not required for these tests."""

from collections import Counter
from copy import deepcopy
from gzip import compress
from io import BytesIO
import json
from zipfile import ZipFile

import pytest

from .pilot import gates
from .replay import NOTICE, digest, object_hash, proof_check, read_record


def demo():
    market = dict(
        offers=[[0, 0, 1, 0, 4.7, 0.2, 0, 10]], capacities=[100, 150, 170], budget=1650, staff=[]
    )
    plans = dict(baseline=[], feedback=[[0, None]], reference=[[0, None]], candidate=[[0, None]])
    policy = {
        key: dict(violations=0, score=4 if plan else 0, forecast=4 if plan else 0)
        for key, plan in plans.items()
    }
    policy["candidate"].update(ceiling=4, absolute_gap=0)
    return dict(
        seed=37,
        n=1000,
        unit="nghìn đồng / 30 ngày",
        scenario="base",
        input_hash=object_hash(market),
        market=market,
        comparator_hash=object_hash([plans["baseline"], plans["feedback"]]),
        methods=policy,
        decisions=plans,
        certificate=dict(
            slots=[],
            prices=[0] * 4,
            reported_bound=4,
            reason="solved",
            fallback=False,
            passes=[dict(exit=0)],
        ),
    )


def package():
    record = demo()
    info = dict(study="coordination", code_hash="e" * 64, disclaimer=NOTICE)
    raw = json.dumps(
        dict(**info, record=record), sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()
    packed = compress(raw)
    keys = dict(**info, seed=37, scenario="base", file_hash=digest(packed), record_hash=digest(raw))
    timing = dict(solve_s=1.0, audit_s=0.8, peak_mib=60)
    manifest = dict(**keys, exit_code=0, status="VERIFIED", timing=timing)
    table = dict(
        **keys,
        **timing,
        n=1000,
        input_hash=record["input_hash"],
        candidate=4,
        reference=4,
        baseline=0,
    )
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        prefix = "coordination/records/37/base/"
        z.writestr(prefix + "run_manifest.json", json.dumps(manifest))
        z.writestr(prefix + "record.json.gz", packed)
    return buffer, table


@pytest.mark.parametrize(
    "key", ["file_hash", "record_hash", "candidate", "input_hash", "code_hash", "solve_s"]
)
def test_mismatched_table(key):
    stream, row = package()
    with ZipFile(stream) as archive:
        assert read_record(archive, row) == demo()
        with pytest.raises(ValueError):
            read_record(archive, {**row, key: 0})


@pytest.mark.parametrize(
    "key", ["reported_bound", "ceiling", "price", "fallback", "exit", "reference", "hash"]
)
def test_invalid_proof(key):
    record = demo()
    proof_check(record, Counter())
    cert = record["certificate"]
    if key == "reported_bound":
        cert[key] += 7e-7
    elif key == "ceiling":
        record["methods"]["candidate"]["ceiling"] += 1
    elif key == "price":
        cert["prices"][0] = -1
    elif key == "fallback":
        cert["fallback"] = True
        record["decisions"]["candidate"] = []
    elif key == "exit":
        cert["passes"][0]["exit"] = 1
    elif key == "hash":
        record["market"]["budget"] = 1600
    else:
        record["decisions"]["reference"] = []
    with pytest.raises(ValueError):
        proof_check(record, Counter())


def test_pilot_refuses_immature_data():
    trial = [
        dict(response=t, treated=t, block=i, observed=95, margin=100, q0=0.3, qa=0.4, group=i % 2)
        for i in range(24)
        for t in range(2)
    ]
    assert gates(trial)["lower95"] == [True, True]
    delayed = deepcopy(trial)
    delayed[0]["observed"] = 96
    with pytest.raises(ValueError, match="Late"):
        gates(delayed)
