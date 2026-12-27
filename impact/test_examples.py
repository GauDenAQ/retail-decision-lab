"""RDL-104. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

from hashlib import sha256
from itertools import product
import json
from math import fsum
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from . import examples as ex


METHODS = ("T", "R", "ratio", "risk", "none")
BUDGETS = (0, 4000, 52000, 768000, 1536000, 2304000, 3072000, 4608000, 6144000)
COST = (0, 4000, 12000)
CASES = ("future", "shock", "null")


def load(path):
    return json.loads(path.read_bytes())


@pytest.mark.parametrize("seed", [True, False, "8801", 8801.0, 8800, 8833, None, -1])
def test_only_public_integers(seed, monkeypatch):
    monkeypatch.setattr(ex.simulate, "history", lambda _: pytest.fail("bad seed reached fit"))
    monkeypatch.setattr(ex.simulate, "generate", lambda *_: pytest.fail("bad seed reached generator"))
    for function in (ex.generate, ex.prepare, ex.outcomes):
        with pytest.raises(ValueError):
            function(seed)


def test_no_reveal_during_preparation(monkeypatch):
    log = ex.simulate.reveal
    generator = ex.simulate.generate

    def guarded(x, state, case):
        assert x.day < 0
        return log(x, state, case)

    def hidden(seed, day):
        observed, latent = generator(seed, day)
        return observed, object() if day == 0 else latent

    monkeypatch.setattr(ex.simulate, "reveal", guarded)
    monkeypatch.setattr(ex.simulate, "generate", hidden)
    first = ex.prepare(8801)
    assert ex._same(load(ex.EXAMPLES / "8801.json"), first)
    monkeypatch.setattr(ex.simulate, "reveal", log)
    monkeypatch.setattr(ex.simulate, "generate", generator)
    monkeypatch.setattr(ex.simulate, "history", lambda _: pytest.fail("post reads training log"))
    after = ex.outcomes(8801)
    after["rows"][0]["future"][0] = -1.0
    assert ex._same(load(ex.EXAMPLES / "8801.json"), first)


def verify_schema(seed, before, after):
    assert set(before) == {"version", "notice", "seed", "budget", "rows"}
    assert set(after) == {"version", "notice", "seed", "rows"}
    assert type(before["budget"]) is int and before["budget"] == 3072000
    for obj in (before, after):
        assert obj["notice"] == "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
        assert type(obj["version"]) is int and obj["version"] == 1
        assert type(obj["seed"]) is int and obj["seed"] == seed
        assert type(obj["rows"]) is list and obj["rows"]
        json.dumps(obj, allow_nan=False)
    last = 40959
    for row, out in zip(before["rows"], after["rows"], strict=True):
        assert set(row) == {"id", "margin", "T", "R", "t", "r"}
        assert set(out) == {"id", "future", "shock", "null", "u"}
        assert type(row["id"]) is type(out["id"]) is int
        assert last < row["id"] == out["id"] <= 45055
        last = row["id"]
        assert type(row["margin"]) is float and 70000 <= row["margin"] <= 270000
        assert type(out["u"]) is float and 0 <= out["u"] < 1
        assert out["null"] == [out["future"][0]] * 3
        assert out["shock"][0] == out["future"][0]
        for p in (row["T"], row["R"], *(out[c] for c in CASES)):
            assert type(p) is list and len(p) == 3
            assert all(type(v) is float and 0 <= v <= 1 for v in p)
        for method in ("T", "R"):
            p = row[method]
            gains = row[method.lower()]
            assert all(type(v) is int for v in gains)
            assert gains == [round(row["margin"] * (p[a] - p[0]) - COST[a]) for a in (1, 2)]


def test_all_development_against_retained_reference():
    with ex.REFERENCE.open(encoding="utf-8") as stream:
        for seed, line in zip(range(8801, 8833), stream, strict=True):
            ref = json.loads(line)
            assert ref["seed"] == seed
            first, second = ex.generate(seed)
            verify_schema(seed, first, second)
            rows, truth = first["rows"], second["rows"]
            assert len(rows) == ref["inputs"]["n"]
            plans = ex._plans(rows, 3072000)
            for method, choice in plans.items():
                assert "".join(map(str, choice.tolist())) == ref["actions"][method]
                fees = sum(COST[a] for a in choice)
                for case in CASES:
                    obs = ref["environments"][case]["methods"][method]
                    results = [
                        (r["margin"], h[case][a], h[case][0], h["u"])
                        for r, h, a in zip(rows, truth, choice, strict=True)
                    ]
                    mean = fsum(v * (p - q) for v, p, q, _ in results) - fees
                    one = fsum(v * ((u < p) - (u < q)) for v, p, q, u in results) - fees
                    assert abs(mean - obs["score_k"] * 1000) <= 1e-5
                    assert abs(one - obs["realized_k"] * 1000) <= 1e-5
                    assert fees == obs["cost_k"] * 1000


def dp(rows, key, budgets):
    # Full Bellman table at max budget, then reconstruct 9 paths by checking equalities.
    table = np.zeros((len(rows) + 1, max(budgets) // 4000 + 1), dtype=np.int64)
    for i, r in enumerate(rows):
        a, b = r[key]
        old, new = table[i], table[i + 1]
        new[:] = old
        new[1:] = np.maximum(new[1:], old[:-1] + a)
        new[3:] = np.maximum(new[3:], old[:-3] + b)
    result = {}
    for budget in budgets:
        left = budget // 4000
        action = [0] * len(rows)
        for i in range(len(rows) - 1, -1, -1):
            value = table[i + 1, left]
            if value == table[i, left]:
                continue
            if left and value == table[i, left - 1] + rows[i][key][0]:
                left -= 1
                action[i] = 1
            else:
                assert left >= 3 and value == table[i, left - 3] + rows[i][key][1]
                left -= 3
                action[i] = 2
        result[budget] = action
    return result


def greedy(rows, budget, name):
    a = [0] * len(rows)
    if name == "risk":
        order = sorted(range(len(rows)), key=lambda i: (rows[i]["T"][0], rows[i]["id"]))
        for i in order[:budget // 4000]:
            a[i] = 1
    elif name == "ratio":
        order = sorted((-gain * (3 if arm == 1 else 1), i, arm)
                       for i, r in enumerate(rows) for arm, gain in enumerate(r["t"], 1) if gain > 0)
        for _, i, arm in order:
            if not a[i] and budget >= COST[arm]:
                a[i] = arm
                budget -= COST[arm]
    else:
        assert name == "none"
    return a


def test_every_golden_against_independent_optimization_and_scoring():
    golden = load(ex.HERE / "golden.json")
    assert [(v["seed"], v["budget"], v["method"]) for v in golden] == list(
        product((8801, 8802, 8803), BUDGETS, METHODS)
    )
    for seed in (8801, 8802, 8803):
        before = load(ex.EXAMPLES / f"{seed}.json")
        after = load(ex.EXAMPLES / f"{seed}-outcomes.json")
        verify_schema(seed, before, after)
        rows = before["rows"]
        opt = {name: dp(rows, name.lower(), BUDGETS) for name in ("T", "R")}
        for v in golden:
            if v["seed"] != seed:
                continue
            assert set(v) == {"seed", "budget", "method", "actions", "spend", "projection", "scores"}
            assert all(type(v[k]) is int for k in ("seed", "budget", "spend", "projection"))
            k, b = v["method"], v["budget"]
            a = opt[k][b] if k in opt else greedy(rows, b, k)
            assert v["actions"] == "".join(map(str, a))
            assert v["spend"] == sum(COST[i] for i in a) <= b
            key = "r" if k == "R" else "t"
            projected = sum([0, *r[key]][i] for r, i in zip(rows, a, strict=True))
            assert v["projection"] == projected
            assert set(v["scores"]) == set(CASES)
            for c in CASES:
                delta = sum(r["margin"] * (out[c][i] - out[c][0])
                            for r, out, i in zip(rows, after["rows"], a, strict=True))
                assert type(v["scores"][c]) is float
                assert abs(v["scores"][c] - delta + v["spend"]) <= 1e-5
            assert v["scores"]["null"] == -v["spend"]


def test_small_ties_exhaustive():
    rows = [dict(id=i, T=[.2, .3, .4], t=[1, 3], r=[0, 3]) for i in (1, 2, 3, 4, 5)]
    for budget in (0, 4000, 52000):
        available = [a for a in product(range(3), repeat=5) if sum(COST[x] for x in a) <= budget]
        for k in ("T", "R"):
            def order(a):
                net = sum([0, *r[k.lower()]][v] for r, v in zip(rows, a, strict=True))
                return -net, a[::-1]
            best = min(available, key=order)
            assert ex._plans(rows, budget)[k].tolist() == list(best)
            assert dp(rows, k.lower(), [budget])[budget] == list(best)


def test_cli_and_integrity(monkeypatch, capsys):
    with TemporaryDirectory(dir=ex.HERE) as tmp:
        monkeypatch.setattr(ex, "EXAMPLES", Path(tmp) / "examples")
        monkeypatch.setattr(ex, "HERE", Path(tmp))
        # Exercise real serialization once, including the source comparison.
        files = ex._build()
        monkeypatch.setattr(ex, "_build", lambda: files)

        def run(*args):
            status = ex.main(args)
            reply = json.loads(capsys.readouterr().out)
            assert reply["notice"] == ex.NOTICE and reply["verified"] == (status == 0)
            return status

        for args in ([], ["--write", "--check"], ["--write", "--write"], ["--seed=8804"]):
            assert run(*args) == 1
        assert run("--check") == 1
        assert not ex.EXAMPLES.exists()
        assert run("--write") == run("--check") == run("--write") == 0
        assert len(list(ex.EXAMPLES.glob("*.json"))) == 6
        first = ex.EXAMPLES / "8801.json"
        missing = ex.EXAMPLES / "8801-outcomes.json"
        missing.unlink()
        first.write_bytes(b"{}")
        assert run("--check") == run("--write") == 1
        assert not missing.exists() and first.read_bytes() == b"{}"
        first.write_bytes(files[first])
        assert run("--write") == 0
        (ex.EXAMPLES / "8804.json").write_bytes(b"{}")
        assert run("--check") == 1


def test_numeric_fallback_only_for_originals(monkeypatch):
    with TemporaryDirectory(dir=ex.HERE) as tmp:
        monkeypatch.setattr(ex, "EXAMPLES", Path(tmp))
        p = ex.EXAMPLES / "8801.json"
        original = ex._encode({"u": .5, "T": [.25], "t": [1]})
        p.write_bytes(original)
        monkeypatch.setattr(ex, "ORIGINAL", {p.name: sha256(original).hexdigest()})
        close = ex._encode({"u": .5, "T": [.25 + 1e-16], "t": [1]})
        assert ex._sync({p: close}, False) == [p.name]
        for field, val in (("u", .5 + 1e-16), ("T", [.251]), ("t", [True]), ("t", [2])):
            modified = ex._encode(dict(json.loads(original), **{field: val}))
            with pytest.raises(ValueError):
                ex._sync({p: modified}, False)
        p.write_bytes(close)
        with pytest.raises(ValueError):
            ex._sync({p: original}, False)
