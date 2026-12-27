"""Build one full three-branch replay and verify it from the seed without re-solving."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import time

from . import BUDGET, METHODS, N, NOTICE, OPTIONS, SCENES, UNIT, UNIT_K
from . import audit as reviewer
from . import world

ROOT = Path(__file__).resolve().parent
COHORT = "a209c3fd6792c661b4f087f42817cf7f57e1ab1e077e8339f6d30d6a09ba92bd"
TARIFF = [{"id": i, "package": k, "days": d, "cost_k": k*d}
          for i,(k,d) in enumerate(OPTIONS)]


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode()


def seeds(phase):
    if phase not in ("development", "evaluation"):
        raise ValueError("Unrecognized phase")
    data = (ROOT/"cohort.json").read_text(encoding="utf-8").encode()
    if sha256(data).hexdigest() != COHORT:
        raise ValueError("Seed cohort differs from the protocol")
    return tuple(json.loads(data)[phase])


def identify(seed):
    if type(seed) is not int:
        raise ValueError("Integer seed required")
    for k in ("development", "evaluation"):
        if seed in seeds(k):
            return k
    raise ValueError("Use a pre-assigned synthetic merchant seed")


def timing_add(log, key, start):
    if log is not None:
        log[key] = log.get(key, 0.) + time.perf_counter()-start


def make_record(seed, log=None):
    from . import allocator, books
    phase = identify(seed)
    start = time.perf_counter()
    x, hidden = world.prepare(seed)
    initial = x.digest()
    timing_add(log, "data_s", start)
    start = time.perf_counter()
    actions = allocator.plan(x)
    if initial != x.digest():
        raise RuntimeError("Input was modified")
    frozen = sha256(canonical(actions)).hexdigest()
    timing_add(log, "planning_s", start)
    start = time.perf_counter()
    branch = {}
    future = world.reveal(x, hidden)
    for label in SCENES:
        tape = world.scene(future, label)
        metrics, path, bound = books.score_options(x, tape, label, actions, BUDGET)
        branch[label] = dict(
            methods=metrics, perfect=list(bound),
            daily={m:{k:a.tolist() for k,a in series.items()} for m,series in path.items()})
    if frozen != sha256(canonical(actions)).hexdigest():
        raise RuntimeError("Plan changed after revelation")
    timing_add(log, "evaluation_s", start)
    return dict(notice=NOTICE, seed=seed, phase=phase, n=N, unit=UNIT, tariff=[dict(k) for k in TARIFF],
                budget_k=BUDGET*UNIT_K, input_hash=initial, actions_hash=frozen,
                choices={k:list(v) for k,v in actions.items()}, worlds=branch)


def audit(record):
    """Replay allowed information, cash and counterfactuals, without invoking make_record()."""
    require = reviewer.require
    try:
        require(type(record) is dict, "Record object expected")
        require(set(record) == {"notice","seed","phase","n","unit","tariff","budget_k","input_hash",
                               "actions_hash","choices","worlds"}, "Unexpected fields")
        seed = record["seed"]
        require(record["phase"] == identify(seed) and record["notice"] == NOTICE
                and record["unit"] == UNIT and type(record["n"]) is int and record["n"] == 320
                and type(record["budget_k"]) is int and record["budget_k"] == 2880
                and canonical(record["tariff"]) == canonical(TARIFF), "Metadata error")
        x, hidden = world.prepare(seed)
        require(record["input_hash"] == x.digest(), "Different history")
        picks = record["choices"]
        require(set(picks) == set(METHODS) and record["actions_hash"] == sha256(canonical(picks)).hexdigest(),
                "Plan hash or method error")
        reviewer.verify_choices(x, picks)
        require(set(record["worlds"]) == set(SCENES), "Incomplete study")
        raw = world.reveal(x, hidden)
        for name in SCENES:
            d = record["worlds"][name]
            require(set(d) == {"methods", "daily", "perfect"}, "Unexpected scene fields")
            reviewer.verify_scene(x, raw, name, picks, d["perfect"], d["methods"], d["daily"])
        return []
    except (ValueError, TypeError, ArithmeticError, IndexError, KeyError, AttributeError) as problem:
        return [str(problem)]


def run(seed, log=None):
    result = make_record(seed, log)
    start = time.perf_counter()
    errors = audit(result)
    if errors:
        raise ArithmeticError(f"Record rejected for {seed}: {errors}")
    timing_add(log, "audit_s", start)
    return result
