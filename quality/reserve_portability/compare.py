"""Bind a native rerun to the ten archived development cases before testing it.

No trial files, no manifest rewriting and no tolerance in the trial engine.
"""
from __future__ import annotations

from functools import lru_cache
import gzip
from io import BytesIO
import math
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from research.reserve_trial import N, NOTICE, batch, generator, record, seal, solver
from studies.capital.api import make_world
from studies.capital.contract import fingerprint

DATA = Path(__file__).with_name("history.npz")
DRY = seal.HERE / "dry"
TAIL = "cb975b5581168402d18f801ca402c35e03c3eed098a6b740eeec97c728c03a48"
LIMIT = 1e-8  # thousand VND; one tenth of the original ledger tolerance
FIELDS = ("activity", "risk")


def require(valid, error):
    if not valid:
        raise ValueError(error)


def archived():
    previous = seal.stamp(seal.parse((DRY/"manifest.json").read_bytes()))
    rows = {}
    for i in range(1, 11):
        env = seal.parse(gzip.decompress(batch.path_for(DRY, i).read_bytes()))
        b = env["body"]
        require(b["seed"] == 4200+i and b["index"] == i and b["previous"] == previous
                and seal.stamp(b) == env["sha256"], "Archived chain")
        rows[b["seed"]] = env
        previous = env["sha256"]
    require(previous == TAIL, "Dry run changed")
    return rows


def values(seed):
    require(type(seed) is int and 4201 <= seed <= 4210, "Development cases only")
    w = make_world(N, seed)[0]
    return dict(w, old=w["limit"])


def export():
    """Recreate the binary witness only if all original feature digests match."""
    data = {"notice": NOTICE}

    for seed, env in archived().items():
        w = values(seed)
        require(fingerprint(w) == env["body"]["input_hash"], "Origin mismatch")
        for field in FIELDS:
            data[f"{field}_{seed}"] = w[field].astype("<f8")
    raw = BytesIO()
    np.savez_compressed(raw, **data)
    return raw.getvalue()


@lru_cache(maxsize=1)
def load():
    packed = DATA.read_bytes()
    require(seal.digest(packed) == DIGEST, "Input archive")
    with np.load(BytesIO(packed), allow_pickle=False) as file:
        require(file["notice"].item() == NOTICE and len(file.files) == 21, "Archive header")
        return {k: file[k] for k in file if k != "notice"}

DIGEST = "1bd447a3d591a8f5894a6c63d7417c2798ccc37d5cff62fdeb0accc6246f856a"


def check_inputs(seed, native, expected):
    raw = values(seed)
    require(fingerprint(raw) == native, "Population streams")
    original = dict(raw)
    report = {}
    for field in FIELDS:
        a = raw[field]
        b = load()[f"{field}_{seed}"]
        require(a.dtype == b.dtype == np.float64 and a.shape == b.shape == (N,), "Inputs")
        require(np.isfinite(a).all() and np.isfinite(b).all(), "Finite values")
        delta = np.abs(a-b)
        report[field] = (int(np.count_nonzero(delta)), float(np.max(delta)))
        require(report[field][1] <= 2e-15, field)
        original[field] = b
    require(fingerprint(original) == expected, "Other inputs or reference changed")
    return report


def compare(actual, expected, path=()):
    """Return changed continuous field count and maximum absolute deviation."""
    require(type(actual) is type(expected), f"Type differs at {path}")
    if isinstance(actual, dict):
        require(actual.keys() == expected.keys(), f"Keys differ at {path}")
        pairs = [(k, actual[k], v) for k, v in expected.items()]
    elif isinstance(actual, list):
        require(len(actual) == len(expected), f"Length differs at {path}")
        pairs = [(i, a, b) for i, (a,b) in enumerate(zip(actual, expected, strict=True))]
    elif isinstance(actual, float) and path[0] == "methods":
        diff = abs(actual-expected)
        require(math.isfinite(diff) and diff <= LIMIT, f"Cash differs at {path}")
        return (int(diff != 0), diff)

    elif (isinstance(actual, float) and len(path)==3 and path[0]=="plans"
          and path[2]=="upper_k"):
        delta = abs(actual-expected)
        require(math.isfinite(delta) and delta <= min(LIMIT, 8*math.ulp(expected)),
                f"Upper bound differs at {path}: {expected} vs {actual}")
        return (int(delta != 0), delta)
    else:
        require(actual == expected, f"Exact field differs at {path}: {str(expected)[:60]} vs {str(actual)[:60]}")
        return (0, 0.)
    count, maximum = 0, 0.
    for key, a, b in pairs:
        n, diff = compare(a,b,path+(key,))
        count += n
        maximum = max(maximum, diff)
    return count, maximum


def run(seed):
    """Solve native dry case, including all 43 plans and 5 baselines."""
    require(type(seed) is int and 4201 <= seed <= 4210, "Development cases only")
    saved = archived()[seed]["body"]
    with threadpool_limits(limits=1):
        b = record.create(seed, seed-4200, saved["previous"])
        data, tag = generator.prepare(seed)
        require(b["input_hash"] == tag, "Generation")
        # Both LP certificates must be feasible on the same native matrix.
        resources = solver.Resources(data)
        for plan,key in zip(saved["plans"],solver.KEYS,strict=True):
            resources.check(plan,key)
        summary = check_inputs(seed,b["input_hash"],saved["input_hash"])
        # Reference identity has its own raw comparison. Never rewrite the new
        # observation or pass a hybrid record to the trial itself.
        exclude = {"input_hash"}
        differences = compare({k:v for k,v in b.items() if k not in exclude},
                              {k:v for k,v in saved.items() if k not in exclude})
        env = dict(body=b, sha256=seal.stamp(b))
        require(not record.audit(env), "Native audit")
    return env, dict(seed=seed, history=summary, changed_k=differences[0], max_k=differences[1])


def main():
    print(NOTICE)
    failures = []
    for seed in range(4201,4211):
        try:
            print(run(seed)[1], flush=True)
        except ValueError as exc:
            failures.append(seed)
            print(seed, str(exc), flush=True)
    require(not failures, f"Development replay differs for {failures}")


if __name__ == "__main__":
    main()
