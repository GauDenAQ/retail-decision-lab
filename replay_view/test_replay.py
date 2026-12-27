"""Independent checks of the offline snapshot, including deliberately altered fields."""
from copy import deepcopy
import json
import re
import pytest

from .build import RESULT, TARGET, extract, render, NOTICE


def test_self_contained_page():
    page = TARGET.read_bytes().replace(b"\r\n", b"\n")
    assert page == render()
    assert NOTICE in page.decode()
    assert b"fetch(" not in page and b"<script src" not in page
    d = json.loads(re.search(rb'application/json">([^<]+)</script>', page).group(1))
    assert {p:len(rows) for p,rows in d.items()} == {"P01":10, "P07":5, "P13":5}
    assert len([k for rows in d.values() for r in rows for k in r if k!="seed"]) == 60


@pytest.fixture(scope="module")
def data():
    return json.loads(RESULT.read_bytes())


@pytest.mark.parametrize("pid,key", [
    ("P07","gross_k"), ("P07","served"), ("P07","switches"),
    ("P13","terminal_cost_k"), ("P13","shortage_bundles"), ("P13","transport_k"),
    ("P01","contacts"), ("P01","shift_k"), ("P01","expected_gifts_k"),
])
def test_reject_altered_inputs(data, pid, key):
    copy = deepcopy(data)
    one = copy["projects"][pid]["cases"][-1]["methods"]["baseline"]
    one[key] += 10001 if key=="contacts" else 1
    with pytest.raises(ValueError):
        extract(copy)


@pytest.mark.parametrize("pid", ["P01", "P07", "P13"])
def test_reject_wrong_identity(data, pid):
    for key, replacement in (("decision_sha256",{}), ("input_sha256","0"*64), ("seed", 7)):
        copy = deepcopy(data)
        copy["projects"][pid]["cases"][0][key] = replacement
        with pytest.raises(ValueError):
            extract(copy)


@pytest.mark.parametrize("project,key,value", [
    ("P01", "contacts", 50), ("P01", "negative_net_contacts", 10001),
    ("P13", "machines_below_90pct", 181),
])
def test_reject_corrupt_operational_signals(data, project, key, value):
    copy = deepcopy(data)
    copy["projects"][project]["cases"][0]["methods"]["solve"][key] = value
    with pytest.raises(ValueError):
        extract(copy)


def test_pin_all_replay_inputs(tmp_path, data):
    other = deepcopy(data)
    m = other["projects"]["P01"]["cases"][0]["methods"]["solve"]
    m["negative_net_contacts"] += 1
    altered = tmp_path/"results.json"
    altered.write_text(json.dumps(other), encoding="utf8")
    with pytest.raises(ValueError, match="replay digest"):
        render(altered)
