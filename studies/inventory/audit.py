"""Read plain records. No planner, scoring function or optimizer is called."""

from math import isfinite

import numpy as np

from .spec import DAYS, METHODS, N, check_request, digest, instance, metadata


def demand(data: dict, rng: np.random.Generator, level: int) -> list[list[int]]:
    """Reconstruct P13 draws from public history and the isolated fourth RNG stream."""
    rates = []
    for row in data["history"]:
        full = [x for x in row if x >= 0]
        week = [x for x in row[-7:] if x >= 0]
        rates.append(0.75 * sum(full) / max(1, len(full)) + 0.25 * sum(week) / max(1, len(week)))
    profile = np.array([1.0, 0.82, 0.86, 0.97, 1.14, 1.24, 0.74] * 2)
    profile[3] *= 1.45
    profile /= profile.mean()
    common = rng.lognormal(-0.5 * 0.19**2, 0.19, size=DAYS)
    local = rng.lognormal(-0.5 * 0.14**2, 0.14, size=(len(rates), 1))
    intensity = np.array(rates)[:, None] * profile * common * local * level / 100
    return rng.poisson(intensity).tolist()


def _calendar(data: dict, rows: list) -> dict:
    if type(rows) is not list or len(rows) > data["visits"]:
        raise ValueError("invalid list or visit limit exceeded")
    caps = dict(zip(data["ids"], data["capacities"]))
    slots = {}
    previous = (-1, -1)
    for r in rows:
        if (type(r) is not dict or r.keys() != {"id", "day", "target"}
                or any(type(v) is not int for v in r.values())):
            raise ValueError("invalid appointment fields")
        i, t, target = r["id"], r["day"], r["target"]
        if i not in caps or not 0 <= t < len(data["forecast"][0]) or not 1 <= target <= caps[i]:
            raise ValueError("invalid id, day or capacity")
        if (i, t) in slots or (t, i) <= previous:
            raise ValueError("duplicate or unordered slot")
        slots[i, t] = target
        previous = (t, i)
    return slots


def ledger(data: dict, rows: list, requests: list) -> dict:
    """Independent machine-first scalar ledger, with no disposal or backorders."""
    slots = _calendar(data, rows)
    empty = idle = shortage = failures = gap = final = total = delivered = 0
    for j, i in enumerate(data["ids"]):
        stock = data["initial"][j]
        charged = served = 0
        for day, want in enumerate(requests[j]):
            total += want
            if (i, day) in slots:
                load = max(0, slots[i, day] - stock)
                charged += load
                stock += load
                empty += load == 0
            if not 0 <= stock <= data["capacities"][j]:
                raise ArithmeticError("capacity exceeded")
            paid = min(want, stock)
            served += paid
            stock -= paid
            if data["initial"][j] + charged != served + stock:
                raise ArithmeticError("inventory imbalance")
            failures += paid < want
            shortage += want - paid
            idle += stock
        gap += max(0, data["terminal"][j] - stock)
        final += stock
        delivered += charged
    transport = len(slots) * data["trip_cost"]
    holding = idle * data["holding"]
    lost = shortage * data["penalty"]
    terminal = gap * data["penalty"]
    if sum(data["initial"]) + delivered != total - shortage + final:
        raise ArithmeticError("fleet imbalance")
    return dict(
        score=float(-transport - holding - lost - terminal),
        trips=len(slots), empty_trips=empty, transport_k=transport, holding_k=holding,
        shortage_cost_k=lost, terminal_cost_k=terminal, terminal_shortfall_bundles=gap,
        demand_bundles=total, delivered_bundles=delivered, final_bundles=final,
        shortage_bundles=shortage, machine_days_short=failures, idle_bundle_days=idle,
        fill_rate=(total - shortage) / total if total else None,
    )


def _different(got, expected) -> bool:
    if type(expected) is float:
        return type(got) not in (float, int) or not isfinite(got) or got != expected
    return type(got) is not type(expected) or got != expected


def audit(record: dict) -> list[str]:
    """Check feasibility and every saved KPI. Does not certify optimality or authorship."""
    if type(record) is not dict:
        return ["record must be a dictionary"]
    seed, scenario = record.get("seed"), record.get("scenario")
    try:
        check_request(seed, scenario)
    except ValueError as e:
        return [str(e)]
    for table in ("decisions", "methods"):
        if type(record.get(table)) is not dict or set(record[table]) != set(METHODS):
            return [f"{table}: wrong methods"]
    data, truth = instance(seed)
    if (len(data["ids"]) != N or data["visits"] != 604 or data["trip_cost"] != 25
            or data["holding"] != 1 or data["penalty"] != 12):
        return ["unexpected P13 configuration"]
    errors = [k for k, v in metadata(seed, scenario, data).items()
              if k not in record or _different(record[k], v)]
    requests = demand(data, truth["rng"], 100 if scenario == "base" else 60)
    plans = record["decisions"]
    valid = set()
    for key in METHODS:
        rows = plans[key]
        try:
            expected = ledger(data, rows, requests)
            expected.update(violations=0, status="FEASIBLE", decision_hash=digest(rows),
                            forecast_score_k=int(ledger(data, rows, data["forecast"])["score"]))
            valid.add(key)
            saved = record["methods"][key]
            if type(saved) is not dict or set(saved) != set(expected):
                errors.append(f"{key}: incomplete or extra KPIs")
                continue
            for k, v in expected.items():
                if _different(saved[k], v):
                    errors.append(f"{key}.{k}")
        except (ValueError, ArithmeticError, TypeError, KeyError, IndexError) as e:
            errors.append(f"{key}: {e}")
    if {"baseline", "reference"} <= valid:
        caps = dict(zip(data["ids"], data["capacities"]))
        buffered = [{**r, "target": min(caps[r["id"]], r["target"] + 2)}
                    for r in plans["baseline"]]
        if plans["reference"] != buffered:
            errors.append("reference: invalid two-bundle rule")
    return errors
