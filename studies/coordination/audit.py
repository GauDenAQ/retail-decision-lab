"""Independent post-decision ledger. No calls to the campaign builder or optimizer."""

import hashlib
import json
from math import isfinite, fsum, isclose

from retail_lab.world import make_world
from retail_lab import DISCLAIMER


def fingerprint(snapshot):
    canonical = json.dumps(
        snapshot, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf8")).hexdigest()


def _need(ok, msg):
    if not ok:
        raise ValueError(msg)


def _money(value):
    _need(
        type(value) in (int, float) and isfinite(value) and value >= 0, "invalid nonnegative value"
    )
    return value


def _same(x, y):
    return type(x) in (int, float) and isfinite(x) and isclose(x, y, rel_tol=1e-11, abs_tol=1e-7)


def _prices(snapshot, proof):
    """Maximize each worker's dual contribution by a minute-wise dynamic program."""
    funds, c0, c1, c2 = map(_money, proof["prices"])
    channel = (c0, c1, c2)
    slot = {}
    for region, product, price in proof["slots"]:
        _need(
            type(region) is int
            and region in range(4)
            and type(product) is int
            and product in range(3)
            and (region, product) not in slot,
            "slot",
        )
        slot[region, product] = _money(price)
    residual = {}
    for i, k, c, r, gain, expected, day, end in snapshot["offers"]:
        fee = (3, 0.7, 0.18)[c]
        cost = fee + (expected if k == 2 else expected * 5 / 3)
        adjusted = gain - fee - funds * cost - channel[c]
        if c == 0:
            adjusted -= slot.get((r, k), 0.0)
        residual[i] = max(residual.get(i, 0.0), adjusted)
    staff_values = []
    for w in snapshot["staff"]:
        price = [0.0]
        for t in range(1, w["minutes"] + 1):
            best = price[t - 1]
            for k in w["skills"]:
                length = 12 + 4 * k
                if length <= t:
                    best = max(best, price[t - length] + slot.get((w["region"], k), 0.0))
            price.append(best)
        staff_values.append(price[-1])
    return (
        funds * snapshot["budget"]
        + sum(z * q for z, q in zip(channel, snapshot["capacities"], strict=True))
        + fsum(residual.values())
        + fsum(staff_values)
    )


def _read_market(record):
    seed = record["seed"]
    case = record["scenario"]
    _need(type(seed) is int and 0 <= seed < 2**31 and case in ("base", "shift"), "unknown case")
    _need(record["n"] == 1000 and record["unit"] == "nghìn đồng / 30 ngày", "scale or unit")
    snapshot = record["market"]
    _need(record["input_hash"] == fingerprint(snapshot), "input hash")
    world, truth = make_world(1000, seed)
    _need(
        snapshot["consent"] == world["consent"].tolist()
        and snapshot["recent"] == world["recent"].tolist(),
        "permissions",
    )
    _need(snapshot["budget"] == 1650 and snapshot["capacities"] == [100, 150, 170], "limits")
    _need(
        snapshot["staff"]
        == [
            dict(region=j % 4, skills=[0, 1] if j % 3 == 1 else [0, 1, 2], minutes=60)
            for j in range(40 if case == "base" else 4)
        ],
        "staff roster",
    )
    seen = set()
    for i, k, c, r, gain, expected, day, end in snapshot["offers"]:
        _need(
            all(type(x) is int for x in (i, k, c, r, day, end))
            and i in range(1000)
            and k in (0, 1, 2)
            and c in (0, 1, 2)
            and r == int(world["region"][i]),
            "keys",
        )
        _need(
            snapshot["consent"][i] and snapshot["recent"][i] < 2 and 0 <= day < end <= 30, "policy"
        )
        _need((c == 0 or k != 2) and (c != 2 or world["digital"][i] >= 0.35), "channel")
        _money(gain)
        _money(expected)
        _need((i, k, c) not in seen, "duplicate proposal")
        seen.add((i, k, c))
    return snapshot, truth


def _ledger(snapshot, rows, truth):
    used = set()
    channels = [0] * 3
    loads = [0] * len(snapshot["staff"])
    gross, charges, reserve, forecast, nominal = [], [], [], [], []
    for index, agent in rows:
        _need(type(index) is int and 0 <= index < len(snapshot["offers"]), "offer index")
        i, k, c, r, value, expense, _, _ = snapshot["offers"][index]
        _need(i not in used, "duplicate client")
        used.add(i)
        channels[c] += 1
        fee = (3.0, 0.7, 0.18)[c]
        commitment = fee + expense / (1.0 if k == 2 else 0.6)
        if c == 0:
            _need(type(agent) is int and 0 <= agent < len(loads), "missing worker")
            s = snapshot["staff"][agent]
            _need(k in s["skills"] and r == s["region"], "skill mismatch")
            loads[agent] += 12 + 4 * k
        else:
            _need(agent is None, "unexpected worker")
        forecast.append(value - fee)
        nominal.append(expense + fee)
        reserve.append(commitment)
        charges.append(commitment if k == 2 or truth["u"][i] < 0.6 else fee)
        gross.append((value + expense) * truth["demand"][i])
    _need(
        max(loads) <= 60
        and all(q <= b for q, b in zip(channels, snapshot["capacities"], strict=True)),
        "resource",
    )
    _need(fsum(reserve) <= snapshot["budget"] + 1e-8, "commitment exceeds budget")
    return dict(
        score=fsum(gross) - fsum(charges),
        spend=fsum(charges),
        forecast=fsum(forecast),
        reserve=fsum(reserve),
        expected_cost=fsum(nominal),
        contacts=len(used),
        calls=channels[0],
        peak_load=max(loads) / 60,
        minutes=sum(loads),
        unfilled_capacity=60 * len(loads) - sum(loads),
        conflicts=0,
        violations=0,
    )


def audit(record: dict) -> list[str]:
    try:
        _need(
            record["disclaimer"] == DISCLAIMER
            and isinstance(record["explanation"], str)
            and record["explanation"].strip(),
            "missing notice or explanation",
        )
        d, truth = _read_market(record)
        scores, plans, proof = record["methods"], record["decisions"], record["certificate"]
        _need(
            set(scores) == set(plans) == {"baseline", "feedback", "reference", "candidate"},
            "incomplete comparison",
        )
        _need(
            record["comparator_hash"] == fingerprint([plans["baseline"], plans["feedback"]]),
            "comparator identity",
        )
        bound = _prices(d, proof)
        checks = {}
        for k in plans:
            checks[k] = _ledger(d, plans[k], truth)
            forecast = checks[k]["forecast"]
            _need(forecast <= bound + 1e-6, "inconsistent upper bound")
            if k == "candidate":
                checks[k].update(ceiling=bound, absolute_gap=max(0.0, bound - forecast))
            _need(scores[k].keys() == checks[k].keys(), "metrics")
            for field, value in checks[k].items():
                _need(_same(scores[k][field], value), f"{k} {field}")
        preferred = (
            "feedback"
            if checks["feedback"]["forecast"] >= checks["baseline"]["forecast"]
            else "baseline"
        )
        _need(plans["reference"] == plans[preferred], "incorrect reference")
        optimum = checks["candidate"]["forecast"]
        _need(optimum + 1e-7 >= checks["reference"]["forecast"], "bad forecast fallback")
        _need(proof["reason"] in ("solved", "limit", "disabled", "empty"), "solver reason")
        _need(
            type(proof["fallback"]) is bool
            and (not proof["fallback"] or plans["candidate"] == plans["reference"]),
            "bad fallback",
        )
        if proof["reported_bound"] is not None:
            _need(_money(proof["reported_bound"]) + 1e-6 >= optimum, "bad bound")
        if proof["reason"] == "solved":
            _need(
                proof["passes"][-1]["exit"] == 0 and _same(proof["reported_bound"], optimum),
                "invalid termination",
            )
        return []
    except (ValueError, ArithmeticError, TypeError, KeyError, IndexError, AttributeError) as exc:
        return [str(exc)[:150] or "invalid data"]
