"""Export the P10 public development examples without modifying the frozen research."""

from __future__ import annotations

import json
from hashlib import sha256
from math import fsum, isclose
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from threadpoolctl import threadpool_limits

from research.uplift import DEVELOPMENT, FEES, NOTICE, SCENES, allocate, learn, simulate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXAMPLES = ROOT / "docs" / "impact" / "examples"
REFERENCE = ROOT / "research" / "uplift" / "development.jsonl"
STATIC = (8801, 8802, 8803)
METHODS = ("T", "R", "ratio", "risk", "none")
BUDGETS = (0, 4_000, 52_000, 768_000, 1_536_000, 2_304_000, 3_072_000, 4_608_000, 6_144_000)
COST = tuple(1000 * k for k in FEES)
BASE = 3_072_000
# A different math library may change the last bits of a probability. Only
# these exact, originally reviewed bytes are eligible for the fallback.
ORIGINAL = {
    "8801-outcomes.json": "b1fd17f2b53629c1247ac200a6c1ea63514b3c4c7aa8082b6872aa8b5ff854c7",
    "8801.json": "891b0e079e0d4a8660627a6c1d1f0db8934697fb2be150009713e9baf7d6fd19",
    "8802-outcomes.json": "867c025699fa34e30b12ffff568376470d647b416a239d1e89b834c451d7b6a0",
    "8802.json": "560edabcd4c5b2ebfc33c2fe61127686eeadc640846835704ab9d5cee60ffc63",
    "8803-outcomes.json": "b2aeba945cc61bc6ba5a471f02018e0b33553e5a5a3f34cfc82243345052d6b4",
    "8803.json": "05f9c4baaf26d1b83439a1c7d9f423ca42461258c582870be9b0912608d98b92",
    "golden.json": "da8b21b90e9985deda2ddb4c82f6f7b918c975d968af2063c2bbe70c0a242ca5",
}


def _seed(seed):
    if type(seed) is not int or seed not in DEVELOPMENT or not 8801 <= seed <= 8832:
        raise ValueError("Expected a public development seed (8801..8832)")


def _input(x, fit):
    """Only eligible profiles and the prior fitted models enter this function."""
    x.check(0)
    if not np.all(np.diff(x.uid) > 0) or x.budget * 1000 != BASE:
        raise ValueError("Unexpected P10 order or budget")
    t, r = (fit.predict(x, name) for name in ("T", "R"))
    tv, rv = (allocate.to_vnd(allocate.gains(x, q), x.count) for q in (t, r))
    return [
        dict(id=int(uid), margin=float(m), T=p.tolist(), R=q.tolist(),
             t=a.tolist(), r=b.tolist())
        for uid, m, p, q, a, b in zip(x.uid, x.margin * 1000, t, r, tv, rv, strict=True)
    ]


def prepare(seed: int) -> dict:
    """Before submission. Discard the target simulator state without reading it."""
    _seed(seed)
    with threadpool_limits(limits=1):
        fitted = learn.fit(*simulate.history(seed))
        x = simulate.generate(seed, 0)[0]
        rows = _input(x, fitted)
    return dict(version=1, notice=NOTICE, seed=seed, budget=BASE, rows=rows)


def outcomes(seed: int) -> dict:
    """After submission. Regenerate only the target, with one common uniform per person."""
    _seed(seed)
    with threadpool_limits(limits=1):
        x, hidden = simulate.generate(seed, 0)
        truth = {case: simulate.reveal(x, hidden, case)[1] for case in SCENES}
        rows = [
            dict(id=int(uid), **{case: truth[case][i].tolist() for case in SCENES},
                 u=float(hidden.shared_u[i]))
            for i, uid in enumerate(x.uid)
        ]
    return dict(version=1, notice=NOTICE, seed=seed, rows=rows)


def generate(seed: int) -> tuple[dict, dict]:
    """Authoring interface. Return two independent JSON objects, never the combined pair to a learner."""
    before = prepare(seed)
    after = outcomes(seed)
    if [r["id"] for r in before["rows"]] != [r["id"] for r in after["rows"]]:
        raise ValueError("Unmatched P10 identities")
    return before, after


def _plans(rows, budget):
    """Replicate the frozen policy rules on public inputs alone. Budget is in VND."""
    if type(budget) is not int or budget not in BUDGETS:
        raise ValueError("Unexpected teaching budget")
    ids = np.array([r["id"] for r in rows], dtype=np.int64)
    x = SimpleNamespace(uid=ids, count=len(rows), budget=budget // 1000)
    # The integer scores define the objective. Converting them back to kVND
    # and using the original solver preserves their nearest-VND values.
    t, r = (np.asarray([v[key] for v in rows], dtype=np.float64) / 1000 for key in ("t", "r"))
    probabilities = np.asarray([v["T"] for v in rows], dtype=np.float64)
    return {
        "T": allocate.optimize(ids, t, x.budget)[0],
        "R": allocate.optimize(ids, r, x.budget)[0],
        "ratio": allocate.ratio(x, t),
        "risk": allocate.risk(x, probabilities),
        "none": np.zeros(x.count, dtype=np.int64),
    }


def _golden(before, after):
    rows = before["rows"]
    if before["seed"] != after["seed"] or [r["id"] for r in rows] != [r["id"] for r in after["rows"]]:
        raise ValueError("Mismatched outcomes")
    for budget in BUDGETS:
        policies = _plans(rows, budget)
        for method in METHODS:
            actions = policies[method].tolist()
            spend = sum(COST[a] for a in actions)
            if spend > budget:
                raise ValueError("Exceeded budget")
            gain = "r" if method == "R" else "t"
            projection = sum(row[gain][a - 1] for row, a in zip(rows, actions, strict=True) if a)
            scores = {
                case: fsum(row["margin"] * (truth[case][a] - truth[case][0]) - COST[a]
                           for row, truth, a in zip(rows, after["rows"], actions, strict=True))
                for case in SCENES
            }
            yield dict(seed=before["seed"], budget=budget, method=method,
                       actions="".join(map(str, actions)), spend=spend,
                       projection=projection, scores=scores)


def _verify_base(entries):
    """Read only the first three public development records, never use them to make decisions."""
    with REFERENCE.open(encoding="utf-8") as stream:
        for seed in STATIC:
            ref = json.loads(next(stream, "null"))
            if not ref or ref["seed"] != seed or ref["notice"] != NOTICE:
                raise ValueError("Wrong P10 development record")
            selected = [v for v in entries if v["seed"] == seed and v["budget"] == BASE]
            if [v["method"] for v in selected] != list(METHODS):
                raise ValueError("Missing comparator")
            for v in selected:
                method = v["method"]
                if v["actions"] != ref["actions"][method]:
                    raise ValueError("P10 policy mismatch")
                if method in ("T", "R") and v["projection"] != ref["opt_vnd"][method]:
                    raise ValueError("P10 objective mismatch")
                for case, score in v["scores"].items():
                    kpi = ref["environments"][case]["methods"][method]
                    if v["spend"] != 1000 * kpi["cost_k"] or not isclose(
                        score, 1000 * kpi["score_k"], rel_tol=0, abs_tol=1e-5
                    ):
                        raise ValueError("P10 cost or score mismatch")


def _encode(value):
    return (json.dumps(value, allow_nan=False, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def _build():
    files = {}
    entries = []
    for seed in STATIC:
        before, after = generate(seed)
        files[EXAMPLES / f"{seed}.json"] = _encode(before)
        files[EXAMPLES / f"{seed}-outcomes.json"] = _encode(after)
        entries.extend(_golden(before, after))
    _verify_base(entries)
    files[HERE / "golden.json"] = _encode(entries)
    return files


def _same(saved, current, key=""):
    if type(saved) is not type(current):
        return False
    if type(saved) is dict:
        return saved.keys() == current.keys() and all(
            _same(v, current[k], "score" if key == "scores" else k) for k, v in saved.items()
        )
    if type(saved) is list:
        return len(saved) == len(current) and all(
            _same(a, b, key) for a, b in zip(saved, current, strict=True)
        )
    if type(saved) is float and key != "u":
        # VND for margin and total scores, probabilities otherwise.
        tolerance = 1e-5 if key in ("margin", "score") else 5e-13
        return abs(saved - current) <= tolerance
    return saved == current


def _sync(files, write):
    """Check all destinations first. A write can only create missing files."""
    if EXAMPLES.resolve() != EXAMPLES:
        raise ValueError("Unexpected examples path")
    if EXAMPLES.exists() and any(p not in files for p in EXAMPLES.glob("*.json")):
        raise ValueError("Unexpected JSON fixture")
    missing = []
    portable = []
    for path, expected in files.items():
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError("Invalid destination: " + path.name)
        if not path.exists():
            if not write:
                raise ValueError("Missing file: " + path.name)
            missing.append(path)
        else:
            raw = path.read_bytes().replace(b"\r\n", b"\n")
            if raw != expected:
                if sha256(raw).hexdigest() != ORIGINAL.get(path.name) or not _same(
                    json.loads(raw), json.loads(expected)
                ):
                    raise ValueError("Different file: " + path.name)
                portable.append(path.name)
    for path in missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(files[path])
    if missing:
        return _sync(files, False)
    return portable


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    result = dict(notice=NOTICE, version=1)
    if args in (["--help"], ["-h"]):
        print(json.dumps(dict(result, usage="python -m impact.examples (--check | --write)")))
        return 0
    try:
        if args not in (["--write"], ["--check"]):
            raise ValueError("Use exactly one of --write and --check")
        with threadpool_limits(limits=1):
            files = _build()
            portable = _sync(files, args == ["--write"])
        result.update(verified=True, seeds=STATIC, files=len(files), numeric_only=portable,
                      golden=len(STATIC) * len(BUDGETS) * len(METHODS))
    except (OSError, ValueError, ArithmeticError, KeyError, TypeError, RuntimeError) as exc:
        result.update(verified=False, error=str(exc) if isinstance(exc, ValueError) else type(exc).__name__)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
