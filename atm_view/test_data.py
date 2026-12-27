"""Generate machine-level golden values from the independent cash reconstruction."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from quality.contingent_review import audit, cash
from quality.early_review.review import requests

from . import data

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "sample.json"
COLUMNS = ["target", "opening", "loaded", "available", "demand", "served", "lost", "closing"]
TOTALS = ["trips", "empty_trips", "demand_bundles", "served_bundles", "shortage_bundles", "below90",
          "operating_k", "full_k", "met"]


def reference():
    """Only synthetic development episode 1 plus totals of the 32 archived episodes."""
    rows = audit.load()
    first = rows[0]
    profile, paths = requests(first["seed"], first["data"])
    groups, totals, cases = [], [], {}
    for scene in data.PATHS:
        ask = paths[scene]
        for name in data.NAMES:
            card = first["panels"][name][scene]
            visits = first["schedules"][card["decision_hash"]]
            _, (available, paid) = cash.execute(profile, visits, ask, fixed=name == "reference")
            end = available-paid
            initial = np.array(profile["initial"])[:,None]
            start = np.hstack((initial,end[:,:-1]))
            booked = cash.visits(profile, visits)
            matrix = np.stack((booked,start,available-start,available,ask,paid,ask-paid,end),axis=-1)
            groups.append(matrix.tolist())
            totals.append([sum(int(x["panels"][name][scene][k]) for x in rows) for k in TOTALS])
            if scene == "reversal" and name in (data.FOCUS, data.COMPARE):
                i = 65
                cases[name] = dict(
                    machine=i, capacity=profile["capacities"][i], opening=profile["initial"][i],
                    terminal=profile["terminal"][i], demand=int(ask[i].sum()), served=int(paid[i].sum()),
                    lost=int((ask[i]-paid[i]).sum()), days_short=int((ask[i]>paid[i]).sum()),
                    network_demand=card["demand_bundles"], network_served=card["served_bundles"],
                    days=matrix[i].tolist())
    def signed(array):
        return sha256(data.compact(array).encode("ascii")).hexdigest()
    return dict(version=data.VERSION, hash=data.PIN, notice=data.NOTICE, position=1, scene="reversal",
                machine=65, cases=cases, day_columns=COLUMNS, totals_columns=TOTALS,
                machine_days=23*3*180*14, schedules=23*3*32,
                day_ledger_sha256=signed(groups), panel_totals_sha256=signed(totals))


@pytest.fixture(scope="module")
def package():
    return data.documents()


def test_golden_machine_and_hashes():
    rebuilt = reference()
    assert json.loads(SAMPLE.read_bytes()) == rebuilt
    focus = rebuilt["cases"][data.FOCUS]
    assert focus["served"] == 57 and focus["demand"] == 77 and focus["days_short"] == 2
    assert focus["network_served"] == 11453 and focus["network_demand"] == 11683


def test_cross_verified_periods_and_methods(package):
    index, periods = package
    assert index["periods"] == len(periods) == 32 and index["machines"] == 180 and index["days"] == 14
    assert len(set(index["methods"])) == 23
    assert [(p["primary"],p["comparison"]) for p in index["pairs"]] == [
        (data.FOCUS, data.COMPARE), (data.FOCUS, "p180-w75-c0-s1"), (data.FOCUS, "p180-w75-c1-s0")]
    assert [index["summary"][s][data.FOCUS]["attained"] for s in data.PATHS] == [26,23,32]
    assert [index["summary"][s][data.COMPARE]["attained"] for s in data.PATHS] == [20,20,32]
    for position, entry in enumerate(periods,1):
        assert entry["position"] == position and entry["hash"] == data.PIN
        for scene, path in entry["scenes"].items():
            assert set(path["methods"]) == set(index["methods"])
            assert len(path["demand"]) == 180 and all(len(d)==14 for d in path["demand"])
            for name, item in path["methods"].items():
                assert 0 <= item["schedule"] < len(entry["schedules"])
                assert len(item["trace"]) == 4 and sum(x["used"] for x in item["trace"]) == item["score"]["trips"]
                assert all(x["group"] is None for x in item["trace"]) == (name in data.compare.CONTROL)
                assert (item["bound"] is not None) == (name in data.FACTOR)
                if scene == "shift":
                    high = entry["scenes"]["reversal"]["methods"][name]
                    assert item["trace"][:3] == high["trace"][:3]


def test_size_and_source_allowlist(package):
    scripts = data.encode(*package)
    assert len(scripts) == 33 and max(map(len,scripts.values())) < 1_000_000
    assert all(b"seed" not in v and b"http" not in v and b":\\" not in v for v in scripts.values())
    assert all(data.NOTICE.encode("utf-8") in v for v in scripts.values())


@pytest.mark.parametrize("key,wrong", [("position",2), ("hash","unknown"), ("version","old")])
def test_wrong_version_and_position(package,key,wrong):
    index, periods = package
    with pytest.raises(ValueError,match="Mixed file"):
        data.encode(index, [dict(periods[0], **{key:wrong}), *periods[1:]])


def test_refuse_modified_sources():
    with pytest.raises(ValueError, match="Changed"):
        data.pin("diagnostics.json","0"*64)


def test_tampered_ledger_cannot_be_exported():
    item = audit.load()[0]
    limits = data.pin("diagnostics.json",data.LIMIT_PIN)["records"][0]
    other = deepcopy(item)
    other["panels"][data.FOCUS]["base"]["operating_k"] -= 1
    with pytest.raises(ValueError, match="accounting"):
        data.period(other,1,limits)
    with pytest.raises(ValueError, match="positions"):
        data.period(item,2,limits)


def test_safe_output_and_readback(package, monkeypatch):
    monkeypatch.setattr(data, "documents", lambda: package)
    with TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        result = data.build(folder)
        assert result == data.build(folder,check=True)
        with pytest.raises(ValueError, match="empty"):
            data.build(folder)
        one = folder/"p01.js"
        one.write_bytes((folder/"p02.js").read_bytes())
        with pytest.raises(ValueError, match="p01.js"):
            data.build(folder,check=True)
        (folder/"extra").write_bytes(b"x")
        with pytest.raises(ValueError, match="extra"):
            data.build(folder,check=True)
