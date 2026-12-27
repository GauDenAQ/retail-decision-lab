"""Retrospective consistency checks for v1.1.0 artifacts, without claiming global optimality."""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import json
from math import fsum, isclose, isfinite
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    for _key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[_key] = "1"
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import lab  # noqa: F401  # same src path as the CLI

from extensions import runner
from retail_lab import engine, integrated
from retail_lab.world import make_world
from studies.verification.minute_ref import dispatch

NOTICE = engine.DISCLAIMER
PROJECTS = (*engine.IDS, *runner.IDS)
INVALID = (ArithmeticError, AttributeError, IndexError, KeyError, OSError, TypeError, ValueError)


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _finite(value):
    return type(value) in (int, float) and isfinite(value)


def _close(a, b):
    return _finite(a) and _finite(b) and isclose(a, b, rel_tol=1e-10, abs_tol=1e-7)


def _match(actual, expected, where):
    if isinstance(expected, dict):
        _require(type(actual) is dict and set(actual) == set(expected), f"{where}: keys")
        for key, value in expected.items():
            _match(actual[key], value, f"{where}.{key}")
    elif isinstance(expected, list):
        _require(type(actual) is list and len(actual) == len(expected), f"{where}: length")
        for i, item in enumerate(expected):
            _match(actual[i], item, f"{where}[{i}]")
    elif _finite(expected):
        _require(_close(actual, expected), f"{where}: expected {expected}, got {actual}")
    else:
        _require(type(actual) is type(expected) and actual == expected, f"{where}: value")


def _flat(plan):
    return all(row["threshold"] == 0 for row in plan["rows"])


def _claims(pid, plans):
    """All objectives are maximized. An upper bound must cover every comparable witness."""
    issues = []
    for name, plan in plans.items():
        obj, bound, gap = (plan.get(k) for k in ("objective", "bound", "gap"))
        # P06 best_flat is optimized only over policies without a threshold.
        flat = pid == "P06" and name == "best_flat"
        if flat and not _flat(plan):
            issues.append(f"{name}: nonflat policy")
        if not _finite(obj) or plan.get("status") not in engine.VALID:
            issues.append(f"{name}: objective or status")
            continue
        if gap is not None and (not _finite(gap) or gap < 0):
            issues.append(f"{name}: invalid gap")
        if bound is None:
            if gap is not None or plan["status"] == "OPTIMAL":
                issues.append(f"{name}: missing bound")
            continue
        if not _finite(bound):
            issues.append(f"{name}: nonfinite bound")
            continue
        if not (pid == "P11" and obj == 0 and gap is None and plan["status"] == "FEASIBLE"):
            denominator = max(abs(obj), 1.0 if pid == "P16" else 1e-9)
            if not _close(gap, max(0, bound - obj) / denominator):
                issues.append(f"{name}: inconsistent gap")
        if plan["status"] == "OPTIMAL" and (not _close(obj, bound) or not _close(gap, 0)):
            issues.append(f"{name}: open optimality gap")
        for other, witness in plans.items():
            if flat and not _flat(witness):
                continue
            value = witness["objective"]
            if value > bound and not _close(value, bound):
                issues.append(f"{name}: bound refuted by {other}")
            if plan["status"] == "OPTIMAL" and value > obj and not _close(value, obj):
                issues.append(f"{name}: optimal claim refuted by {other}")
    return issues


def compare(pid: str, data: dict, decisions: dict, cfg: dict) -> list[str]:
    """Run the original per-policy feasibility check before comparing objective claims."""
    if pid not in PROJECTS or not isinstance(decisions, dict) or not decisions:
        return ["unknown project or missing decisions"]
    check = import_module(f"projects.{pid}.audit").check
    errors = []
    valid = {}
    for key, plan in decisions.items():
        try:
            found = check(data, plan, cfg)
            if found:
                errors.extend(f"{key}: {message}" for message in found)
            elif not _finite(plan["objective"]):
                errors.append(f"{key}: invalid objective")
            else:
                valid[key] = plan
        except INVALID as exc:
            errors.append(f"{key}: malformed decision ({type(exc).__name__})")
    try:
        return errors + _claims(pid, valid)
    except INVALID as exc:
        return errors + [f"invalid claim metadata ({type(exc).__name__})"]


def _p09(data, plan, truth, stored):
    required = {i for i, u in enumerate(truth["u"]) if u < data["rework_pct"] / 100}
    trace = dispatch(data, plan["shifts"], plan["strategy"], required)
    digest = sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()
    _require(digest == stored["trace_sha256"], "P09: rework trace hash")
    _require(
        sorted(required.intersection(r["id"] for r in trace["rows"])) == trace["rework"],
        "P09: missing required rework",
    )
    _require(
        trace["on_time"] == stored["kpi"]
        and len(trace["queue"]) == stored["backlog"]
        and len(trace["rework"]) == stored["repeat_required"],
        "P09: rework metrics",
    )


def _project(path, meta):
    pid = meta["project"]
    _require(pid in PROJECTS, "unsupported project")
    model = import_module(f"projects.{pid}.model")
    cfg = engine.read(path / "config.json")
    methods = tuple(runner.names(model))
    _require(set(methods) == set(meta["decisions"]), "policy set")
    if pid in runner.IDS:
        proof = runner.audit(path)
    else:
        proof = engine.audit_files(path)
        command = meta["command"]
        _require(
            command[:8]
            == [
                "python",
                "lab.py",
                "run",
                pid,
                "--profile",
                meta["profile"],
                "--seed",
                str(meta["seed"]),
            ]
            and len(command) % 2 == 0
            and all(k == "--set" for k in command[8::2]),
            "command",
        )
        params = {}
        for argument in command[9::2]:
            key, value = argument.split("=", 1)
            _require(key not in params, "duplicate parameter")
            params[key] = float(value)
        _require(cfg == engine.config(model, meta["profile"], params), "unexpected configuration")
    _require(
        (path / "command.log").read_text("utf8").splitlines()
        == [" ".join(meta["command"]), "exit=0"],
        "command log",
    )
    _require(
        proof["violations"] == 0 and proof == engine.read(path / "validator.json"),
        "feasibility or validator mismatch",
    )
    _require(
        engine.digest((path / "config.json").read_bytes()) == meta["config_hash"], "config bytes"
    )
    _require(type(meta["n"]) is int and meta["n"] == cfg["n"], "population")
    world, truth = make_world(cfg["n"], meta["seed"])
    raw = model.generate(world, cfg)
    _require(engine.digest(engine.dump(raw)) == meta["data_hash"], "input regeneration")
    decisions = {name: engine.read(path / (name + ".json")) for name in methods}
    checks = compare(pid, engine.read(path / "input.json"), decisions, cfg)
    _require(not checks, str(checks))
    metrics = engine.read(path / "metrics.json")
    _require(
        metrics["unit"] == model.UNIT
        and metrics["project"] == pid
        and metrics["violations"] == 0
        and set(metrics["methods"]) == set(methods),
        "metrics",
    )
    scores = {}
    for name, plan in decisions.items():
        observed = metrics["methods"][name]
        replay = model.evaluate(raw, plan, deepcopy(truth), cfg)
        for key in ("status", "objective", "bound", "gap"):
            replay[key] = plan.get(key)
        replay["runtime_s"] = meta["timing_s"][name]
        replay = json.loads(engine.dump(replay))
        _match(observed, replay, name)
        if pid == "P09":
            _p09(raw, plan, truth, observed)
        scores[name] = replay["kpi"]
    difference = scores["solve"] - scores["baseline"]
    _match(metrics["delta"], difference, "delta")
    if pid in engine.IDS:
        baseline = scores["baseline"]
        _match(
            metrics["delta_pct"],
            100 * difference / baseline if baseline > 0 else None,
            "percentage",
        )
    return dict(
        project=pid,
        seed=meta["seed"],
        n=meta["n"],
        unit=model.UNIT,
        scores=scores,
        independent_queue_replay=pid == "P09",
        code_hash=meta["code_hash"],
        claims="NO_CONTRADICTION_FOUND",
        global_optimality_proven=False,
    )


def check_integrated(data, plan, truth):
    """Check the original plan and replay future settlement without integrated.settle."""
    errors = integrated.check(data, plan)
    if errors:
        return errors
    try:
        fees, reimbursements, receipts = [], [], []
        for row in plan["rows"]:
            offer = data["offers"][row["offer"]]
            i = row["id"]
            paid = offer["source"] == "P04" or truth["u"][i] < 0.60
            fees.append(offer["fee"])
            if paid:
                reimbursements.append(offer["cost"] - offer["fee"])
            receipts.append((offer["raw_net"] + offer["expected"]) * truth["demand"][i])
        spent = fsum(fees) + fsum(reimbursements)
        _require(spent <= plan["reserve"] + 1e-7, "spending above commitment")
        checks = dict(
            simulated_spend=spent,
            simulated_net=fsum(receipts) - spent,
            remaining_conflicts=0,
            peak_load=max(plan["minutes"], default=0) / 60,
            violations=0,
        )
        for key, expected in checks.items():
            if not _close(plan[key], expected):
                errors.append(f"{key}: recorded and recomputed values differ")
    except INVALID as exc:
        errors.append(f"invalid settlement: {exc}")
    return errors


def _integrated(path, meta):
    expected_hash = {pid: engine.code_hash(pid) for pid in ("P01", "P02", "P03", "P04", "P07")}
    _require(meta["code_hash"] == expected_hash, "integrated source")
    _require(meta["data_hash"] == engine.digest((path / "input.json").read_bytes()), "input hash")
    data = engine.read(path / "input.json")
    plans = engine.read(path / "decisions.json")
    metrics = engine.read(path / "metrics.json")
    _require(engine.read(path / "validator.json") == {"joint": [], "repaired": []}, "validator")
    n = data["n"]
    _require(n == engine.PROFILES[meta["profile"]] and n <= 10_000, "population")
    world, truth = make_world(n, meta["seed"])
    _require(
        data["consent"] == world["consent"].tolist() and data["recent"] == world["recent"].tolist(),
        "campaign eligibility",
    )
    cfg = {**integrated.DEFAULTS, **meta["params"]}
    _require(
        data["capacities"] == [int(n * cfg[k] / 100) for k in ("call_pct", "sms_pct", "app_pct")]
        and _close(data["budget"], n * cfg["budget_each"])
        and len(data["staff"]) == int(n * cfg["staff_pct"] / 100),
        "campaign resources",
    )
    for name in ("joint", "repaired"):
        plan = plans[name]
        issues = check_integrated(data, plan, truth)
        _require(not issues, str(issues))
        expected = {
            k: v for k, v in plan.items() if k not in {"rows", "minutes", "unscheduled", "attempts"}
        }
        _match(metrics[name], expected, name)
    raw = plans["independent"]
    indices = raw["indices"]
    _require(
        all(type(i) is int and 0 <= i < len(data["offers"]) for i in indices)
        and len(indices) == len(set(indices)),
        "independent proposals",
    )
    counts = Counter(data["offers"][i]["id"] for i in indices)
    conflicts = sum(v > 1 for v in counts.values())
    _require(
        raw["proposals"] == len(indices)
        and raw["distinct"] == len(counts)
        and raw["duplicates"] == conflicts
        and raw["feasible_comparator"] is False
        and _close(raw["conflict_rate"], conflicts / max(1, len(counts))),
        "conflict summary",
    )
    _match(metrics["independent"], {k: v for k, v in raw.items() if k != "indices"}, "independent")
    delta = plans["joint"]["net"] - plans["repaired"]["net"]
    choice = "joint" if delta >= 0 else "repaired"
    _require(metrics["preferred"] == plans["preferred"] == choice, "preferred")
    _match(metrics["preferred_net"], plans[choice]["net"], "preferred net")
    _match(metrics["delta"], delta, "forecast gap")
    return dict(
        project="integrated",
        seed=meta["seed"],
        n=n,
        preferred=choice,
        settlement="RECOMPUTED",
        unit="nghìn đồng / 30 ngày",
        scores={name: plans[name]["simulated_net"] for name in ("joint", "repaired")},
    )


def verify_folder(folder: str | Path) -> dict:
    """Read a single completed v1.1.0 run from disk. Return JSON data or raise ValueError."""
    try:
        path = Path(folder)
        meta = engine.read(path / "run_manifest.json")
        _require(
            meta["state"] == "VERIFIED" and meta["exit_code"] == 0 and meta["disclaimer"] == NOTICE,
            "incomplete evidence",
        )
        _require(type(meta["seed"]) is int and meta["seed"] >= 0, "invalid seed")
        if "project" not in meta and "params" in meta:
            result = _integrated(path, meta)
        else:
            result = _project(path, meta)
        return dict(disclaimer=NOTICE, verified=True, **result)
    except INVALID as exc:
        raise ValueError(str(exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        report = verify_folder(args.folder)
    except ValueError as exc:
        print(json.dumps(dict(disclaimer=NOTICE, verified=False, error=str(exc))))
        return 1
    print(json.dumps(report, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
