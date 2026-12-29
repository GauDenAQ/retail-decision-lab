"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""
from dataclasses import replace

import orjson
import pytest

from .read_window import (ARM, COUNT, MODES, OUT, START, audit_window, metrics, paired,
                          run, strict_trace)
from .world import CHANNELS, Document, Hidden, Query, Shift, Ticket


def tiny(arrival, *, before="A", after="A", published=190, event=185, cost=1,
         scope="A", channels=CHANNELS):
    doc = Document("M2", "M", "giờ hỗ trợ mây lam", scope, channels, published,
                   100, 360, None, ("Ngày thường. Mẫu D.", "Cuối tuần. Mẫu W."))
    q = Query("ght mây lam", "quầy", event, True, before)
    ticket = Ticket(arrival, arrival+55, 0, q)
    hidden = Hidden(doc.title, q.channel, event, after, True, cost)
    return Shift((doc,), (ticket,), (hidden,), ((doc.title, doc.start, doc.end, published,
                                                 channels, scope, doc.code, doc.parts),))


def checked(shift, method="rerank"):
    trace = orjson.loads(orjson.dumps(strict_trace(shift, method)))
    counts, _ = audit_window(shift, method, trace)
    result, _, _ = metrics(shift, trace)
    assert result["counts"]["new_during"] == result["counts"]["new_at_end"] == 0
    return trace, counts, result["counts"]


def test_publication_on_last_minute_requires_second_read():
    trace, c, m = checked(tiny(189))
    assert [r[6] for r in trace] == ["retry", "cite"]
    assert trace[0][7:9] == [None, None] and trace[0][10] == 190
    assert trace[-1][4:6] == [190, 191] and m["labor"] == 2
    assert c["retry_minutes"] == c["published"] == 1
    trace, c, _ = checked(tiny(190))
    assert len(trace) == 1 and c["retry"] == 0


def test_revoke_during_read_and_grant_at_last_minute():
    revoked, c, _ = checked(tiny(209, after="B"))
    assert revoked[-1][6] == "hold" and not any(r[7] for r in revoked)
    assert c["withdrawn"] == c["access_revoked"] == 1
    granted, c, _ = checked(tiny(209, before="B"))
    assert c["grant"] == 1 and granted[-1][5:7] == [211, "cite"]
    common, _, _ = checked(tiny(209, scope="*", after="B"))
    assert len(common) == 1 and common[0][6] == "cite"


def test_manual_review_changed_top_and_no_wait_for_future_publication():
    rows, c, _ = checked(tiny(205, after="B"), "manual3")
    assert rows[1][6] == "retry" and rows[1][9] == ["M2"]
    assert rows[2][1] == "review" and rows[2][9] == [] and c["retry_minutes"] == 4
    assert rows[-1][6] == "hold"
    rows, c, _ = checked(tiny(189, published=250))
    assert rows[-1][5:7] == [202, "hold"] and not c["retry"]
    rows, _, _ = checked(tiny(190, channels=("kiosk",)))
    assert rows[-1][6] == "hold"
    rows, _, _ = checked(tiny(190, event=99))
    assert rows[-1][6] == "hold"


def test_break_and_read_at_next_shift():
    trace, c, _ = checked(tiny(164, event=145, published=170, cost=2))
    assert trace[0][5] == 181 and trace[0][10] == 170
    assert c["retry_minutes"] == 2 and trace[-1][5] == 183
    trace, c, stats = checked(tiny(359, published=360))
    assert stats["carry_min"] == stats["carry"] == c["retry_minutes"] == 1


def test_retry_rejoins_queue_and_can_be_overtaken():
    s = tiny(189)
    urgent = replace(s.tickets[0], arrival=190, due=191)
    s = replace(s, tickets=(*s.tickets, urgent, urgent), hidden=s.hidden*3)
    trace, _, _ = checked(s)
    retry = [r for r in trace if r[0] == 0][-1]
    assert retry[2] == 190 and retry[4:6] == [191, 192]


def test_reject_instant_quote_and_uncharged_retry():
    s = tiny(189)
    rows, _, _ = checked(s)
    rows[0][6:9] = rows[1][6:9]
    with pytest.raises(ValueError):
        audit_window(s, "rerank", rows[:1])
    with pytest.raises(ValueError):
        audit_window(s, "rerank", rows[1:])


def test_development_replay():
    assert START == 310000 and COUNT*len(MODES) <= 1000
    case = paired(291001, "steady")["methods"]
    assert set(case) == set(ARM)
    assert case["rerank"]["window"]["counts"]["grant"] > 0
    assert case["rerank"]["base"]["counts"]["new_at_end"] > 0
    for arm in ARM:
        assert not case[arm]["window"]["counts"]["new_during"]


@pytest.mark.skipif(not (OUT/"summary.json").is_file(), reason="Chưa có kết quả đã khóa")
def test_saved_windows():
    report = run(OUT, verify=True)
    for mode in MODES:
        r = report["modes"][mode]
        assert r["shifts"] == COUNT
        for method in ARM:
            a = r["methods"][method]
            assert a["window"]["new_during"] == 0
            assert a["window"]["cite"]-a["base"]["cite"] == a["gained"]-a["lost"]
            assert a["window"]["timely"]-a["base"]["timely"] == a["gained_timely"]-a["lost_timely"]
