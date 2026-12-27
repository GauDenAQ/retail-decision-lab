"""Browser projection and safe-integer policy, independent of Node or a web server."""
from __future__ import annotations

import json

import pytest

from scheduling_app import InvalidReport
from scheduling_app.rules import encode
from .build import FOLDER, _safe, main, project


def original():
    return json.loads((FOLDER.parent / "examples" / "combined" / "result.json").read_bytes())


def test_verified_projection_isolated_from_authoritative_data():
    record = original()
    saved = encode(record)
    view = project(record)
    assert set(view) == {"summary", "problem", "plans"}
    assert view["summary"] == record["summary"]
    assert view["problem"]["staff"][3]["minutes"] == 0
    assert record["payload"]["source"]["staff"][3]["minutes"] == 60
    assert view["plans"]["screen"] == record["payload"]["v0"]["rows"]
    assert set(view["plans"]) == {"v0", "v3", "screen"}
    view["problem"]["prior"][0][0] = 99
    view["plans"]["v0"][0][0] = 99
    view["summary"]["decision"]["score"] = 0
    assert encode(record) == saved


def test_projection_is_not_a_summary_passthrough():
    record = original()
    record["summary"]["decision"]["score"] += 1
    with pytest.raises(InvalidReport):
        project(record)
    record = original()
    del record["payload"]["v3_evidence"]
    with pytest.raises(InvalidReport):
        project(record)


def test_only_exact_json_numbers():
    _safe([2**53 - 1, -(2**53 - 1), "ok", True, None])
    for n in [2**53, -(2**53), 1.0, float("nan"), object()]:
        with pytest.raises(InvalidReport):
            _safe({"levels": [0, 1, {"amount": n}]})


def test_browser_bundle_matches_the_verified_examples():
    main(["--check"])
