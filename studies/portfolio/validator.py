"""Replay feasibility, outcomes and dual upper bounds without importing the decision code."""

from math import ceil, floor, fsum, isfinite

import numpy as np

from . import factors, inputs

TOL = 1e-8
GAP = 0.025


def _check(ok, label):
    if not ok:
        raise ValueError(label)


def _number(value):
    _check(type(value) in (int, float) and isfinite(value), "expected finite numeric value")
    return float(value)


def _fields(value, expected):
    _check(type(value) is dict and set(value) == set(expected), "unexpected fields")


def _vector(seq, length):
    _check(type(seq) is list and len(seq) == length, "bad vector length")
    return np.asarray([_number(x) for x in seq])


def _group_rows(data):
    rows = []
    c = data["settings"]
    for axis, n, limit in ((0, 3, "product_max"), (2, 4, "region_max")):
        for group in range(n):
            rows.append(([float(k[axis] == group) for k in data["keys"]], c[limit]))
    rows.append(([-float(k[1] == 0) for k in data["keys"]], -c["min_short"]))
    B, h = zip(*rows)
    return (
        np.concatenate((np.asarray(B), data["loss"])),
        np.concatenate((h, np.full(len(data["loss"]), c["loss_limit"]))),
    )


def _feasible(data, w, B, h):
    _check(min(w) >= -TOL and max(w) <= data["settings"]["cell_max"] + TOL, "cell cap")
    _check(abs(fsum(w) - 1) <= TOL, "unbalanced")
    _check(max(np.sum(B * w, axis=1) - h) <= TOL, "group, liquidity or history")


def _value(data, w, matrix):
    """Descending fractional tail and net purchases, independently of the LP epigraph."""
    c = data["settings"]
    losses = np.sum(matrix * w, axis=1)
    descending = np.sort(losses)[::-1]
    mass = len(losses) * (1 - c["alpha"])
    count = floor(mass)
    tail = (fsum(descending[:count]) + (mass - count) * descending[count]) / mass
    turnover = fsum(max(x - y, 0) for x, y in zip(w, data["old"], strict=True))
    fee = c["fund"] * turnover * c["fee"] / 100
    risk = c["fund"] * tail
    penalty = c["penalty"] * risk
    cost = c["fund"] * fsum(losses) / len(losses)
    profit = c["fund"] * fsum(w * data["pre"]) - cost - fee
    return dict(
        score=profit - penalty,
        turnover=turnover,
        fee=fee,
        cvar=risk,
        profit=profit,
        penalty=penalty,
        mean_loss=cost,
        max_loss=c["fund"] * max(losses),
        breaches=int((losses > c["loss_limit"]).sum()),
        violations=0,
    )


def _sparse(entries, length):
    _check(type(entries) is list and len(entries) <= length, "bad sparse vector")
    result = np.zeros(length)
    for index, raw in entries:
        number = _number(raw)
        _check(type(index) is int and 0 <= index < length and result[index] == 0, "bad index")
        _check(number > 0, "non-positive entry")
        result[index] = number
    return result


def _tail_cut(data, matrix, anchor):
    c = data["settings"]
    m = len(matrix) * (1 - c["alpha"])
    s = ceil(m)
    ids = np.argsort(np.sum(matrix * anchor, axis=1), kind="stable")[::-1][:s]
    mass = np.ones(s)
    mass[-1] -= s - m
    tail = np.average(matrix[ids], axis=0, weights=mass)
    return c["fund"] * (data["pre"] - matrix.mean(axis=0) - c["penalty"] * tail)


def _bound(data, proof, B, h, linear, intercept, fee):
    """Any nonnegative row prices and equality price give a valid separable upper bound."""
    mu = _sparse(proof["mu"], len(h))
    nu = _number(proof["nu"])
    reduced = linear - np.dot(mu, B) - nu
    terms = (
        max(slope * x - fee * abs(x - old) for x in (0, old, data["settings"]["cell_max"]))
        for slope, old in zip(reduced, data["old"], strict=True)
    )
    upper = nu + fsum(mu * h) + fsum(terms) - intercept
    _check(abs(upper - _number(proof["upper"])) < 1e-6, "inconsistent dual price")
    return upper


def verify_proof(name, data, decision, fixed, regimes):
    """Return the verified absolute gap in the corresponding model's objective units."""
    _fields(decision, ("policy", "weights", "proof"))
    B, h = _group_rows(data)
    old = data["old"]
    w = _vector(decision["weights"], len(old))
    _feasible(data, w, B, h)
    c = data["settings"]
    proof = decision["proof"]
    identity = decision["policy"]
    fee = c["fund"] * c["fee"] / 200
    if name == "baseline":
        if max(B @ old - h) <= 1e-10 and max(old) <= c["cell_max"] + 1e-10:
            _check(
                identity == "equal" and proof is None and np.array_equal(w, old),
                "expected historical split",
            )
            return 0.0
        _check(identity == "l1_repair", "repair missing")
        _fields(proof, ("mu", "nu", "upper"))
        upper = _bound(data, proof, B, h, np.zeros(len(w)), 0, 1)
        gap = upper + fsum(abs(w - old))
        _check(-TOL <= gap <= TOL, "L1 repair not certified")
        return gap
    if name == "reference":
        _check(identity == "empirical_cvar", "unexpected reference")
        _fields(proof, ("mu", "nu", "upper", "tail"))
        L = data["loss"]
        q = _sparse(proof["tail"], len(L))
        cap = 1 / (len(L) * (1 - c["alpha"]))
        _check(abs(fsum(q) - 1) < 1e-10 and max(q) <= cap + 1e-10, "invalid tail mass")
        f = c["fund"] * (data["pre"] - L.mean(axis=0) - c["penalty"] * (q @ L))
        upper = _bound(data, proof, B, h, f, 0, fee)
        gap = upper - _value(data, w, L)["score"]
        _check(-1e-6 <= gap <= 1e-5, "reference bound")
        return gap

    _check(name == "candidate" and identity == "factor_robust", "unexpected candidate")
    _fields(proof, ("mu", "nu", "upper", "cuts"))
    cuts = proof["cuts"]
    _check(type(cuts) is list and 1 <= len(cuts) <= 200, "invalid cuts")
    comparator = [_value(data, fixed, L)["score"] for L in regimes]
    worst = min(_value(data, w, L)["score"] - v for L, v in zip(regimes, comparator, strict=True))
    _check(worst >= -1e-6, "candidate below feasible benchmark in fitted model")
    total = 0.0
    f = np.zeros_like(w)
    intercept = 0.0
    for idx, raw, row in cuts:
        _check(type(idx) is int and 0 <= idx < len(regimes), "bad regime")
        a = _number(raw)
        _check(a > 0, "negative cut")
        anchor = _vector(row, len(old))
        _feasible(data, anchor, B, h)
        f += a * _tail_cut(data, regimes[idx], anchor)
        intercept += a * comparator[idx]
        total += a
    _check(abs(total - 1) < 1e-9, "cut combination")
    upper = _bound(data, proof, B, h, f / total, intercept / total, fee)
    gap = upper - worst
    _check(-1e-6 <= gap <= GAP + 1e-6, "candidate bound")
    return gap


def _verify(record):
    _fields(
        record,
        (
            "seed",
            "scenario",
            "n",
            "test_n",
            "unit",
            "input_hash",
            "outcome_hash",
            "explanation",
            "methods",
            "decisions",
            "decisions_hash",
            "raw_equal_breaches",
            "repaired",
        ),
    )
    seed, scenario = record["seed"], record["scenario"]
    inputs.validate(seed, scenario)
    data = inputs.training(seed)
    test = inputs.future(seed, scenario, data["keys"])
    regimes = factors.regimes(data)
    decisions, methods = record["decisions"], record["methods"]
    _fields(decisions, inputs.NAMES)
    _fields(methods, inputs.NAMES)
    expected = dict(
        n=inputs.TRAIN_N,
        test_n=inputs.SCORE_N,
        unit=inputs.UNIT,
        explanation=inputs.EXPLANATION,
        input_hash=inputs.fingerprint(data),
        outcome_hash=inputs.fingerprint(test),
        decisions_hash=inputs.fingerprint(decisions),
        raw_equal_breaches=int(
            (data["loss"] @ data["old"] > data["settings"]["loss_limit"] + 1e-10).sum()
        ),
        repaired=decisions["baseline"]["policy"] == "l1_repair",
    )
    for k, x in expected.items():
        _check(type(record[k]) is type(x) and x == record[k], k)
    fixed = _vector(decisions["baseline"]["weights"], len(data["old"]))
    for name in inputs.NAMES:
        verify_proof(name, data, decisions[name], fixed, regimes)
        w = _vector(decisions[name]["weights"], len(fixed))
        reference = _value(data, w, test)
        reference["historical_score"] = _value(data, w, data["loss"])["score"]
        reference["fitted_min_gain"] = min(
            _value(data, w, L)["score"] - _value(data, fixed, L)["score"] for L in regimes
        )
        output = methods[name]
        _fields(output, reference)
        for k, x in reference.items():
            if type(x) is int:
                _check(type(output[k]) is int and output[k] == x, f"{name} {k}")
            else:
                _check(abs(_number(output[k]) - x) <= 1e-6, f"{name} {k}")


def audit(record: dict) -> list[str]:
    """Check a deserialized public record. Never invoke an optimizer."""
    try:
        _verify(record)
    except (ArithmeticError, IndexError, KeyError, TypeError, ValueError, AttributeError) as exc:
        return [str(exc) or "invalid portfolio record"]
    return []
