"""HTTP round trips with the actual synthetic worker, no browser or external service."""
from __future__ import annotations

from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from threading import Thread

import pytest

from . import server


@pytest.fixture(scope="module")
def request_local():
    """A dynamically allocated loopback port shared across successive user actions."""
    with ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as app:
        thread = Thread(target=app.serve_forever, args=(0.02,), daemon=True)
        thread.start()

        def send(path=server.API, recipe=None):
            client = HTTPConnection("127.0.0.1", app.server_port, timeout=95)
            try:
                headers = {"Sec-Fetch-Site": "same-origin"}
                if recipe is None:
                    client.request("GET", path, headers=headers)
                else:
                    headers.update({"Origin": f"http://127.0.0.1:{app.server_port}",
                                    "Content-Type": "application/json", "X-RDL-Request": "schedule"})
                    client.request("POST", path, body=json.dumps(recipe).encode("utf8"), headers=headers)
                res = client.getresponse()
                data = res.read()
                if res.status == 302:
                    return res.status, res.headers["Location"]
                assert res.headers["Cache-Control"] == "no-store"
                assert int(res.headers["Content-Length"]) == len(data)
                if path.startswith("/api/"):
                    assert res.headers.get_content_type() == "application/json"
                    return res.status, json.loads(data)
                return res.status, data.decode("utf8")
            finally:
                client.close()

        try:
            yield send
        finally:
            app.shutdown()
            thread.join(timeout=5)
            assert not thread.is_alive()


def samples(send):
    status, text = send("/scheduling/cases.js")
    assert status == 200
    return json.loads(text.split("globalThis.ScheduleCases = ", 1)[1].strip().removesuffix(";"))


def validate(view, recipe):
    assert set(view) == {"summary", "problem", "plans"}
    s, p = view["summary"], view["problem"]
    assert s["recipe"] == recipe
    assert s["unit"] == "đồng dự báo trong 30 ngày"
    assert s["disclaimer"] == "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
    assert p["budget"] == s["context"]["base_budget"] * recipe["budget_pct"] // 100
    assert len(view["plans"]) == 3
    offers = p["offers"]
    prior = {offers[j]["client"]: (j, w) for j, w in p["prior"]}
    blocked = set(p["blocked"])
    for key in ("v0", "v3", "screen"):
        rows, m = view["plans"][key], s["methods"][key]
        active = {offers[j]["client"]: (j, w) for j, w in rows}
        assert len(active) == len(rows) == m["contacts"]
        assert not blocked.intersection(active)
        penalty = 0
        for i, (j, w) in prior.items():
            if i in blocked:
                continue
            if i not in active:
                penalty += 600
            elif active[i][0] != j:
                penalty += 200
            elif active[i][1] != w:
                penalty += 50
        assert type(m["penalty"]) is int and m["penalty"] == penalty
        assert type(m["reserve"]) is int
        assert m["reserve"] == sum(offers[j]["reserve"] for j, _ in rows) <= p["budget"]
        assert type(m["score"]) is int
        assert sum(offers[j]["gain"] for j, _ in rows) - penalty == m["score"]
        assert m["usage"] == [sum(offers[j]["channel"] == k for j, _ in rows) for k in range(3)]
        assert all(x <= cap for x, cap in zip(m["usage"], p["capacity"], strict=True))
    d = s["decision"]
    assert d["score"] == max(m["score"] for m in s["methods"].values())
    assert d["upper"] == min(m["upper"] for m in s["methods"].values())
    assert d["upper"] - d["score"] == d["gap"] >= 0
    interrupted = "timeout" in s["signals"].values()
    assert s["exit_code"] == (7 if interrupted else 3 if d["gap"] or s["degraded"] else 0)
    return d


def test_open_page_and_reload_exchange(request_local):
    assert request_local("/scheduling") == (302, "/scheduling/?local=1")
    status, html = request_local("/scheduling/?local=1&sample=exchange")
    assert status == 200 and "Lập lại lịch liên hệ" in html
    sample = samples(request_local)["exchange"]
    original = sample["summary"]["recipe"]
    assert validate(sample, original)["score"] == 10_075_000
    reduced = dict(original, budget_pct=99)
    assert sample["summary"]["methods"]["v3"]["reserve"] - 101_000_000 * 99 // 100 == 1_010_000
    status, first = request_local(recipe=reduced)
    assert status == 200
    assert validate(first, reduced)["score"] == 5_200_001
    assert first["summary"]["problem_sha256"] != sample["summary"]["problem_sha256"]
    assert samples(request_local)["exchange"] == sample
    status, second = request_local(recipe=original)
    assert status == 200
    assert validate(second, original)["score"] == 10_075_000
    assert second["summary"]["problem_sha256"] == sample["summary"]["problem_sha256"]


def test_zero_second_sample_then_recompute(request_local):
    saved = samples(request_local)["open"]
    original = saved["summary"]["recipe"]
    code = saved["summary"]["exit_code"]
    assert code == 3 and original["seconds"] == 0
    assert validate(saved, original)["gap"] == 141
    for seconds in (0, 5):
        requested = dict(original, seconds=seconds)
        status, view = request_local(recipe=requested)
        assert status == 200
        d = validate(view, requested)
        assert view["summary"]["problem_sha256"] == saved["summary"]["problem_sha256"]
        # Independent DP proved this optimum. A time-limited run can leave a gap.
        assert d["score"] <= 1_400_954 <= d["upper"]
        if seconds == 0:
            assert view["summary"]["signals"]["screen"] in ("disabled", "screened", "timeout")
    assert samples(request_local)["open"] == saved


def test_no_feasible_contacts_retains_penalties(request_local):
    sample = samples(request_local)["combined"]
    recipe = dict(sample["summary"]["recipe"], capacity_pct=0, budget_pct=0)
    status, body = request_local(recipe=recipe)
    assert status == 200
    assert validate(body, recipe)["score"] == -9_000
    assert all(not rows for rows in body["plans"].values())
    for m in body["summary"]["methods"].values():
        assert m["changes"]["withdrawn"] == 3
        assert m["changes"]["dropped"] == 15 and m["penalty"] == 9_000


@pytest.mark.parametrize("updates", [
    {"budget_pct": None}, {"budget_pct": -1}, {"capacity_pct": 101}, {"seed": "13601"},
    {"seconds": 31}, {"seconds": 0.5}, {"profile": "standard"}, {"scenario": "open"},
    {"capacity_pct": True},
])
def test_invalid_edits(request_local, updates):
    recipe = dict(seed=13601, scenario="exchange", profile="smoke", budget_pct=100,
                  capacity_pct=100, seconds=0)
    status, body = request_local(recipe={**recipe, **updates})
    assert status == 400
    assert set(body) == {"error"} and body["error"]


def test_local_studies(request_local):
    status, workspace = request_local("/api/studio/status")
    assert status == 200
    for section, names in server.STATIC.items():
        url = "/" + section
        assert section in workspace["workspaces"]
        assert request_local(url) == (302, url + "/")
        for name in names:
            expected = (server.ROOT / "docs" / section / name).read_bytes().decode("utf8")
            assert request_local(url + "/" + name + "?v=1") == (200, expected)
            if name == "index.html":
                assert request_local(url + "/") == (200, expected)
        for bad in ("../app.js", "missing.pdf", "sub/app.js", "%2e%2e/index.html"):
            assert request_local(url + "/" + bad)[0] == 404
