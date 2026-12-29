"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

from dataclasses import replace

import orjson
import pytest

from . import MODES
from .__main__ import demo_docs
from .challenge import ARMS, START, one
from .direct import DIRECT, read
from .study import HERE, digest, load_blocks
from .world import Query

QUERY = Query("ght mây lam", "quầy", 185, True, "A")


@pytest.mark.parametrize("method", DIRECT)
def test_dict_rights_versions_and_conflicting_titles(method):
    docs = demo_docs()
    assert read(docs, QUERY, 191, method, "lookup")[1].code == "M2"
    for q, now in ((QUERY, 186), (replace(QUERY, group="B"), 191)):
        action, ref, _, _ = read(docs, q, now, method, "lookup")
        assert ref is None
        assert action == ("hold" if method == "dict_stop" else "review")
    assert read(docs, replace(QUERY, channel=None), 191, method, "lookup")[0] == "ask"
    assert read(docs, replace(QUERY, text="ght hoa tím"), 191, method, "lookup")[0] == "review"
    assert read(docs, replace(QUERY, text="màu hộp giấy mây lam"), 191,
                method, "lookup")[0] == "review"


def test_dict4_only_knows_extra_human_alias():
    q = replace(QUERY, text="giờ đèn sáng mây lam")
    assert read(demo_docs(), q, 191, "dict3", "lookup")[0] == "review"
    assert read(demo_docs(), q, 191, "dict4", "lookup")[0] == "cite"
    assert read(demo_docs(), q, 191, "dict3", "review")[-1] == ("M2",)


def test_stop_loses_citation_in_development_and_requires_reread():
    row = one(291040, "updates")
    assert 78 in row["paired"]["dict_stop"]["lost"]
    assert 78 in row["paired"]["dict_stop"]["lost_due"]
    assert [78, 209, 213] in row["paired"]["rerank"]["need_reread"]
    assert row == orjson.loads(orjson.dumps(row))
    for method in ARMS:
        paired = row["paired"][method]
        assert (paired["cited"] + len(paired["lost"]) - len(paired["gained"])
                == row["paired"]["rerank"]["cited"])
        assert paired["matching_due"] + len(paired["unmet_due"]) == paired["comparable"]


@pytest.mark.skipif(not (HERE / "dictionary" / "summary.json").is_file(),
                    reason="Chưa mở mẫu vòng 2")
@pytest.mark.parametrize("mode", MODES)
def test_dictionary_evidence(mode):
    out = HERE / "dictionary"
    report = orjson.loads((out / "summary.json").read_bytes())["modes"][mode]
    rows = load_blocks(out / (mode + ".jsonl.gz"))
    start = START + MODES.index(mode) * 1000
    assert [r["seed"] for r in rows] == list(range(start, start + 600))
    assert report["rows_sha256"] == digest(rows)
    assert rows[-1] == one(start + 599, mode)
    for key in ARMS:
        totals = report["arms"][key]["totals"]
        assert sum(r["runs"][key]["totals"]["labor"] for r in rows) == totals["labor"]
        assert sum(len(r["paired"][key]["lost"]) for r in rows) == report["arms"][key]["pairs"]["lost"]
