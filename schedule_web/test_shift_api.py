"""Integration checks for P07 scenarios and shared solver lifecycle."""
from copy import deepcopy
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from threading import Thread

import pytest

from . import server, shift

CASE = dict(profile="smoke", scenario="absence", seed=19701)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False).encode()


@pytest.mark.parametrize("attr,bad", [
    ("seed", -1), ("seed", 2**31), ("seed", True), ("seed", 42.0), ("seed", "42"),
    ("profile", None), ("profile", "gold"), ("profile", "large"), ("scenario", ["absence"]),
    ("scenario", "default"), ("horizon", 480),
])
def test_recipe_rejects_noncanonical(attr, bad):
    with pytest.raises(ValueError):
        shift.parse(encode({**CASE, attr:bad}))


def test_required_keys_and_seed_extremes():
    for key in CASE:
        with pytest.raises(ValueError):
            shift.parse(encode({k:v for k,v in CASE.items() if k != key}))
    for seed in (0, 2**31-1):
        obj = dict(CASE, seed=seed)
        assert shift.parse(encode(obj)) == obj
    with pytest.raises(ValueError):
        shift.parse(b'{"profile":"small","scenario":"base","seed":1,"seed":2}')


@pytest.fixture(scope="module")
def bundle():
    return shift.readback(shift.PATH.read_bytes())


def test_observation_pairs(bundle):
    assert sum(x["n"] for x in bundle.values()) == 919
    for size in ("small", "smoke"):
        l, r = (bundle[size+"-"+v] for v in ("slowdown", "cluster"))
        for key in ("input_hash", "decisions_hash", "decisions", "problem"):
            assert l[key] == r[key]
        assert l["methods"] != r["methods"]


def test_expected_is_not_realized(bundle):
    d = bundle["spill"]
    assert d["decisions"]["candidate"]["expected"] > d["decisions"]["p07"]["expected"]
    assert d["methods"]["candidate"]["score"] == 100_000
    assert d["methods"]["p07"]["score"] == 150_000


def test_broken_archive(bundle):
    with pytest.raises(ValueError):
        shift.readback(shift.PATH.read_bytes().rstrip())
    subset = dict(bundle)
    del subset["deadline"]
    with pytest.raises(ValueError):
        shift.validate(subset)
    subset = dict(bundle, locked=bundle["spill"])
    with pytest.raises(ValueError):
        shift.validate(subset)
    altered = deepcopy(bundle)
    altered["deadline"]["methods"]["baseline"]["items"][0]["net"] += 1
    with pytest.raises(ValueError):
        shift.validate(altered)


@pytest.fixture(scope="module")
def lab():
    with ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as http:
        runner = Thread(target=http.serve_forever, args=(0.05,), daemon=True)
        runner.start()
        host = f"127.0.0.1:{http.server_port}"

        def request(path=server.SHIFT, method="POST", body=None, job="shift"):
            client = HTTPConnection(host, timeout=100)
            try:
                fields = {"Origin": "http://"+host, "X-RDL-Request": job, "Content-Type": "application/json"}
                client.request(method, path, body=body, headers=fields)
                response = client.getresponse()
                return response.status, response.read()
            finally:
                client.close()
        try:
            yield request
        finally:
            http.shutdown()
            runner.join(timeout=2)


@pytest.mark.parametrize("section", ["scale", "roster", "replay"])
def test_offline_views_over_local_http(lab, section):
    status, body = lab("/api/studio/status", "GET")
    assert status == 200 and section in json.loads(body)["workspaces"]
    start = "/" + section
    assert lab(start, "GET")[0] == 302
    base = server.ROOT / "docs" / section
    for asset in ("", *server.STATIC[section]):
        status, body = lab(start + "/" + asset, "GET")
        assert status == 200 and body == (base / (asset or "index.html")).read_bytes()
    assert lab(start + "/build.py", "GET")[0] == 404


def test_downloads_and_discovery(lab):
    status, body = lab("/api/studio/status", "GET")
    assert status == 200 and "shift" in json.loads(body)["workspaces"]
    for asset in ("", *server.ASSETS):
        status, body = lab("/shift/"+asset, "GET")
        assert status == 200
        assert body == (shift.PATH.parent / (asset or "index.html")).read_bytes()


def test_public_appointment_comparison(lab):
    for asset in ("", *server.STATIC["appointments"]):
        status, body = lab("/appointments/"+asset, "GET")
        assert status == 200
        assert body == (server.ROOT/"docs"/"appointments"/(asset or "index.html")).read_bytes()


def test_solves_a_new_shift(lab):
    recipe = dict(CASE, seed=110682, scenario="cluster")
    status, body = lab(body=encode(recipe))
    assert status == 200
    data = json.loads(body)
    pair = shift.verify_result(data, recipe)
    assert list(sorted(pair)) == ["cluster", "slowdown"]
    assert pair["cluster"]["methods"] != pair["slowdown"]["methods"]
    assert not server.SOLVING.locked()


def test_shocks_solved_once(monkeypatch):
    from research.shift_assignment import api
    run = api.run
    calls = []

    def count(*args):
        calls.append(args)
        return run(*args)

    monkeypatch.setattr(api, "run", count)
    recipe = dict(CASE, scenario="slowdown")
    result = shift.coupled(**recipe)
    assert tuple(shift.verify_result(result, recipe)) == shift.PAIR
    assert calls == [(CASE["seed"], "slowdown", CASE["profile"])]
    assert tuple(shift.verify_result(shift.coupled(**CASE), CASE)) == ("absence",)


@pytest.mark.parametrize("key", ["problem", "decisions", "input_hash", "decisions_hash",
                                 "proof", "diagnostics", "scenario", "seed", "profile"])
def test_bad_shock_pair(bundle, key):
    pair = {s: deepcopy(bundle["smoke-"+s]) for s in shift.PAIR}
    result = dict(requested="cluster", records=pair)
    shift.verify_result(result)
    pair["slowdown"][key] = None
    with pytest.raises(ValueError):
        shift.verify_result(result, audit=False)


def test_missing_extra_and_inconsistent_packages(bundle):
    records = {s: bundle["smoke-"+s] for s in shift.SCENARIOS}
    for target, subset in (("cluster", ["cluster"]), ("absence", shift.SCENARIOS),
                           ("base", ["absence"]), ("absent", [])):
        with pytest.raises(ValueError):
            shift.verify_result(dict(requested=target, records={k:records[k] for k in subset}))
    bad = dict(requested="absence", records={"absence": deepcopy(records["absence"])})
    bad["records"]["absence"]["methods"]["p07"]["score"] += 1
    with pytest.raises(ValueError, match="failed audit"):
        shift.verify_result(bad)


def test_exclusive_slot(lab):
    assert server.SOLVING.acquire(False)
    try:
        assert lab(body=encode(CASE))[0] == 409
    finally:
        server.SOLVING.release()


def test_reject_invalid_and_reset(lab, monkeypatch):
    assert lab(body=encode(dict(CASE, seed=-1)))[0] == 400
    assert lab(body=encode(CASE), job="schedule")[0] == 403
    assert lab(method="GET")[0] == 405
    def fail(*args, **kwargs):
        raise ValueError("no result")
    monkeypatch.setattr(server, "compute", fail)
    assert lab(body=encode(CASE))[0] == 500
    assert not server.SOLVING.locked()
