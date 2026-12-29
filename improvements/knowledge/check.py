"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

from dataclasses import replace
from hashlib import sha256

import numpy as np
import orjson
import pytest

from . import MODES, TEST
from .__main__ import demo_docs
from .audit import make_checker, score
from .schedule import dispatch, finish, simulate
from .search import bm25, pick, prepare, show
from .stats import bootstrap, compare, decision, distribution, draw_waits, p95, summarize
from .study import HERE, bundle, digest, load_blocks, read_lock, select
from .world import Hidden, Query, Shift, Ticket, generate

ASK = Query("ght mây lam", "quầy", 185, True, "A")


def ask(q=ASK, t=191, docs=None, method="rerank"):
    data = prepare(demo_docs() if docs is None else docs, q, t)
    action, doc, _, _ = pick(data, q, method, 80)
    return show(action, doc, q)


def test_clocks_access_channels_conflict_and_expiry():
    assert ask(t=186)[0] == ask(t=189)[0] == "review"
    assert ask(t=190) == ask() == ("cite", "M2", "Cuối tuần. Trực lúc 11h")
    assert ask(replace(ASK, group="B"))[0] == "review"
    assert ask(replace(ASK, weekend=False))[2].endswith("09h")
    assert ask(replace(ASK, event=179))[1] == "M1"
    assert ask(replace(ASK, event=180))[1] == "M2"
    assert ask(replace(ASK, text="ght hoa tím"))[0] == "review"
    assert ask(replace(ASK, event=360), 400)[0] == "review"
    for key in ("channel", "event", "weekend"):
        assert ask(replace(ASK, **{key: None}))[0] == "ask"
    blocked = replace(demo_docs()[1], channels=("kiosk",))
    assert ask(docs=[blocked])[0] == "review"


def test_hidden_version_does_not_change_ranking_or_display():
    source = demo_docs()
    changed = [replace(d, title="ght", parts=("X", "Y")) if d.code == "M2" else d
               for d in source]
    for method in ("rerank", "bm25", "first", "review", "catalog"):
        assert ask(t=186, method=method) == ask(t=186, docs=changed, method=method)
        qb = replace(ASK, group="B")
        assert ask(qb, method=method) == ask(qb, docs=changed, method=method)
        assert ask(method=method) == ask(docs=source[::-1], method=method)


def test_raw_ranking_loses_abbreviation_but_reordering_checks_topic():
    docs = [demo_docs()[1], replace(demo_docs()[2], title="lịch bảo trì mây lam", code="A")]
    q = replace(ASK, text="ght mây lam")
    assert bm25([], q.text) == []
    assert ask(q, docs=docs, method="bm25")[1] == "A"
    assert ask(q, docs=docs, method="first")[0] == "review"
    assert ask(q, docs=docs)[1] == "M2"
    q = replace(q, text="giờ đèn sáng mây lam")
    assert ask(q, docs=docs)[0] == "review"
    assert ask(q, docs=docs, method="review")[1] == "M2"


def test_calendar_break_limits_and_deadlines():
    assert finish(164, 1) == 165
    assert finish(164, 2) == 181
    assert finish(359, 8) == 367
    queue = [[(10, 2, 7, "lookup", False), (11, 1, 9, "lookup", False)]]
    assert dispatch(queue, [{0}], 165) == []
    assert dispatch(queue, [{0}], 180) == [(7, "lookup", False, 2, 0)]
    assert dispatch(queue, [set()], 181) == []


def miniature(arrival, query=ASK, after="A"):
    doc = demo_docs()[1]
    return Shift((doc,), (Ticket(arrival, arrival + 15, 0, query),),
                 (Hidden(doc.title, "quầy", 185, after, True, 1),),
                 ((doc.title, 180, 360, 190, ("quầy", "kiosk"), "A",
                   doc.code, doc.parts),))


def replay(shift, method="rerank", profile="base"):
    oracle = make_checker(shift)
    rows = simulate(shift, method, 80, profile, oracle)
    trace = orjson.loads(orjson.dumps(rows))
    return trace, score(shift, trace, profile, oracle)


def test_revoke_during_lookup_and_review():
    before = miniature(208, after="B")
    at = miniature(209, after="B")
    assert replay(before)[0][0][6] == "cite"
    assert replay(at)[0][-1][6] == "hold"
    assert replay(before, "manual3")[0][-1][6] == "hold"


def test_ask_again_carry_and_hidden_reply():
    shift = miniature(359, replace(ASK, event=None, channel=None))
    trace, result = replay(shift)
    assert [row[6] for row in trace] == ["ask", "cite"]
    assert result["waits"]["missing"] == [[1], [22]]
    assert result["totals"]["carry"] == result["totals"]["carry_min"] == 1
    assert result["totals"]["labor"] == 2
    changed = replace(shift, hidden=(replace(shift.hidden[0], event=100),))
    assert replay(changed)[0][0] == trace[0]


def test_reviewer_never_borrows_fourth_title():
    shift = miniature(196)
    trace, _ = replay(shift, "manual3")
    trace[-1][-1] = ["A", "B", "C", "D"]
    with pytest.raises(ValueError):
        score(shift, trace, "base", make_checker(shift))


def test_saved_bad_section_fails_even_after_repair():
    shift = miniature(191)
    trace, _ = replay(shift)
    original = trace[0]
    wrong = original.copy()
    wrong[8] = shift.docs[0].parts[0]
    repaired = [0, "repair", 192, 0, 192, 200, *original[6:]]
    report = score(shift, [wrong, repaired], "base", make_checker(shift))
    assert report["totals"]["labor"] == 9
    assert report["totals"]["incidents"] == report["totals"]["fixed"] == 1
    assert report["waits"]["complete"] == [[9], [9]]
    assert report["totals"]["covered"] == 0


@pytest.mark.parametrize("field,bad", [(3, 6), (4, 190), (5, 194), (7, "M1"), (8, "Bịa")])
def test_modified_json_rejected(field, bad):
    shift = miniature(191)
    trace, _ = replay(shift)
    trace[0][field] = bad
    with pytest.raises(ValueError):
        score(shift, trace, "base", make_checker(shift))


def test_same_staffing_and_coverage_floor():
    shift = generate(999970, "surge")
    old, primary = replay(shift, "manual3")
    blocked, refusal = replay(shift, "all")
    assert old == blocked
    old, refusal = summarize([primary]), summarize([refusal])
    assert old["auto_precision"] is None and old["coverage"] == 0
    assert compare(old, refusal)["saving"] == 0
    checks = decision(old, refusal, {"saving_lower": 0.051}, 0)["tests"]
    assert not any(checks[k] for k in ("wait", "sample", "benefit", "coverage"))
    assert compare({**old, "incident_shifts": 1}, refusal)["saving"] is None
    assert compare({**old, "totals": {"labor": 0}}, refusal)["saving"] is None


def test_control_and_threshold_frozen_before_confirmation():
    lock = read_lock()
    assert select(lock["summary"]) == ("manual3", 80)
    assert lock["summary"]["bm25"]["incident_shifts"] == 120
    assert lock["summary"]["rerank_40"]["totals"]["incidents"] == 5697
    broken = {k: {**v, "incident_shifts": 1} for k, v in lock["summary"].items()}
    with pytest.raises(ValueError):
        select(broken)


def test_cluster_sizes_and_perturbations():
    for mode in MODES:
        shift = generate(999971, mode)
        docs = shift.docs
        assert len(shift.tickets) == 120 and len(set(d.family for d in docs)) == 50
        assert len(set(d.code for d in docs)) == len(docs)
        assert all(2 <= sum(d.family == key for d in docs) <= 4 for key in {d.family for d in docs})
        assert sum(d.start <= 179 < d.end for d in docs) == 50
        assert sum(d.start == 180 for d in docs) == (10 if mode == "updates" else 0)
        if mode == "surge":
            assert sum(150 <= q.arrival < 180 for q in shift.tickets) == 48
        assert not set(d.family for d in generate(999972, mode).docs).intersection(
            d.family for d in docs)


def test_weighted_cluster_percentiles_against_explicit_rows():
    blocks = [[1] * 39 + [9], [2, 3, 4], [4] * 42 + [13] * 3]
    assert p95(blocks[0]) == 1 and p95([]) is None
    weights = np.array([[3, 0, 0], [1, 0, 2], [1, 1, 1], [0, 3, 0]], dtype=np.float32)
    actual = draw_waits(weights, distribution(blocks)).tolist()
    expected = [p95(sum((v * int(c) for v, c in zip(blocks, row)), [])) for row in weights]
    assert expected == actual
    first = replay(generate(999975, "steady"))[1]
    second = replay(generate(999976, "steady"))[1]
    tied = bootstrap([first, second], [first, second], "steady", repeats=64)
    assert tied["saving_lower"] == 0 and set(tied["wait_delta_upper"].values()) == {0}


def test_tiny_carry_and_sensitivity():
    shift = miniature(359)
    trace, check = replay(shift, "manual3")
    assert trace[-1][5] == 364 and check["totals"]["labor"] == 5
    assert replay(shift, "manual3", "review2")[0][-1][5] == 368
    assert replay(shift, "manual3", "repair2")[0] == trace
    raw = generate(999977, "updates")
    _, base = replay(raw, "bm25")
    _, twice = replay(raw, "bm25", "repair2")
    assert base["totals"]["incidents"] > 0
    assert twice["totals"]["repair_min"] > base["totals"]["repair_min"]


def test_replay_record_hash_and_audit():
    shift = generate(999981, "surge")
    trace, result = replay(shift)
    row = bundle(999981, "surge", read_lock())["runs"]["base"]["rerank"]
    assert row["totals"] == result["totals"]
    assert sha256(orjson.dumps(trace)).hexdigest() == row["trace_sha256"]


@pytest.mark.skipif(not (HERE / "evidence" / "summary.json").is_file(),
                    reason="Chưa mở bộ xác nhận")
@pytest.mark.parametrize("mode", MODES)
def test_evidence(mode):
    out = HERE / "evidence"
    report = orjson.loads((out / "summary.json").read_bytes())
    rows = load_blocks(out / (mode + ".jsonl.gz"))
    base = TEST + MODES.index(mode) * 1000
    assert [r["seed"] for r in rows] == list(range(base, base + 600))
    assert digest(rows) == report["modes"][mode]["rows_sha256"]
    assert rows[0] == bundle(base, mode, read_lock())
    for method in ("bm25", "manual3", "rerank", "first"):
        saved = report["modes"][mode]["base"]["methods"][method]
        assert summarize([r["runs"]["base"][method] for r in rows]) == saved
