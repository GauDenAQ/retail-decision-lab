"""End-to-end trials and failure behavior through the same public API."""

from copy import deepcopy
import json

import pytest

from . import engine
from .market import SCENARIO, canonical, stamp
from .statistics import describe, observations, summarize
from .trial import build, examine, one, plan, write_new


@pytest.fixture(scope="module")
def pair():
    return [build(s, "smoke", SCENARIO) for s in (3701, 3702)]


def test_data_round_trip(pair):
    for x in pair:
        obj = json.loads(canonical(x))
        examine(obj, obj["book"]["seed"], "smoke", SCENARIO, fresh=True)
        assert stamp(obj) == stamp(x)


def test_immutable_optimization_payload(monkeypatch, pair):
    p = pair[0]["book"]["original"]
    before = stamp(p)
    fn = engine.solve

    def mutate(d):
        r = fn(d)
        d["budget"] += 1
        return r

    monkeypatch.setattr(engine, "solve", mutate)
    with pytest.raises(ValueError, match="edited"):
        engine.checked(p)
    assert stamp(p) == before


def test_overwrite_refusal(tmp_path):
    path = tmp_path / "history" / "x.json"
    write_new(path, dict(n=5))
    with pytest.raises(FileExistsError):
        write_new(path, dict(n=6))
    assert json.loads(path.read_bytes()) == dict(n=5)
    with pytest.raises(ValueError, match="Plan commitment"):
        plan(path)


def test_resume(tmp_path):
    path = tmp_path / "one.json"
    first = one(path, 3701, "smoke", ["absence"], "test")
    assert first == one(path, 3701, "smoke", ["absence"], "test")
    with pytest.raises(ValueError):
        one(path, 3702, "smoke", ["absence"], "test")
    with pytest.raises(ValueError):
        one(path, 3701, "smoke", ["absence"], "changed")
    first["data"]["scenarios"]["absence"]["policy"]["ceiling"] += 1
    first["hash"] = stamp(first["data"])
    path.write_bytes(canonical(first))
    with pytest.raises(ValueError):
        one(path, 3701, "smoke", ["absence"], "test")


@pytest.mark.parametrize(
    "field", ["score", "realized", "friction", "gross", "withdrawn", "reserve", "spend", "usage"]
)
def test_settlement_tamper(pair, field):
    r = deepcopy(pair[1]["scenarios"]["combined"])
    cell = r["methods"]["candidate"]
    if field == "withdrawn":
        cell["changes"][field] += 1
    elif field == "usage":
        cell[field][0] += 1
    else:
        cell[field] += 1
    with pytest.raises(ValueError):
        engine.verify(pair[1]["book"], r)


def test_observations(pair):
    raw = [x for d in pair for x in observations(d)]
    out = summarize(raw, [3701, 3702])
    delta = []
    for d in pair:
        effects = []
        for r in d["scenarios"].values():
            selected = r["policy"]["reference"]
            effects.append(
                r["methods"]["candidate"]["realized"] - r["methods"][selected]["realized"]
            )
        delta.append(sum(effects) / 4)
    assert out["primary"]["n"] == 2
    assert out["primary"]["mean"] == sum(delta) / 2
    assert len(raw) == 48
    for corrupt in [raw[:-1], raw + [raw[-1]], [dict(raw[0], score=10**12)] + raw[1:]]:
        with pytest.raises(ValueError):
            summarize(corrupt, [3701, 3702])


def test_t_definition():
    x = describe([1, 2, 3], True)
    assert x["mean"] == 2 and x["sd"] == 1 and x["p10"] == pytest.approx(1.2)
    assert x["ci95"] == pytest.approx([-0.4841377, 4.4841377])
    assert x["p_two_sided"] == pytest.approx(0.0741799)
    assert describe([2, 2], True)["ci95"] is None
    assert describe([2, 2], True)["p_two_sided"] is None


def test_custom_controls_replay_on_larger_case():
    b = engine.prepare(3701, "small")
    r = engine.run(b, dict(pct=80, absent=[1], blocked=[]))
    engine.verify(b, r, resolve=True)
